"""stubtest.py - exercise glm_call.py's stop-detection against a fake SSE stream.

No API call, no cost, no network beyond loopback. It exists because every branch it covers is a
way a stream stops SHORT while the report still READS as finished - the failure that cannot be
caught by looking at the output. Guessing a --budget that lands mid-answer is not reproducible;
this is. Run it from selftest.sh after any edit to the streaming loop.

Expected exit codes from glm_call.py:
    0 complete · 5 HTTP error · 6 transport / mid-stream stall · 7 no content
    8 truncated · 9 dead start (accepted, then sent nothing)
"""
import http.server, json, os, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))


def sse(*objs):
    return "".join("data: " + json.dumps(o) + "\n\n" for o in objs).encode()


def chunk(content=None, reasoning=None, finish=None):
    delta = {}
    if content is not None:
        delta["content"] = content
    if reasoning is not None:
        delta["reasoning"] = reasoning
    return {"choices": [{"delta": delta, "finish_reason": finish}]}


DONE = b"data: [DONE]\n\n"
OK = sse(chunk("all "), chunk("good", finish="stop")) + DONE

# name: (body, expected exit, text required in stdout, text required in stderr, mode, extra env)
# The exit code alone is not enough. A regression that assembles the answer wrongly - dropping a
# content delta, ordering them wrongly, swallowing the gateway's error text - still exits 0, and the
# suite would report green while the wrapper returned the wrong review. Assert on the output too.
CASES = {
    # name: (body, exit, stdout must contain, stderr must contain, mode, extra env, min wall secs)
    "complete with [DONE]":        (OK, 0, "all good", "", "", {}, 0),
    "complete, host omits [DONE]": (sse(chunk("all "), chunk("good", finish="stop")), 0, "all good", "", "", {}, 0),
    "content+reasoning same delta": (sse(chunk("kept", "thinking", finish="stop")) + DONE, 0, "kept", "1 reasoning chunks", "", {}, 0),
    "null delta on last chunk":    (sse(chunk("hi", finish="stop"), {"choices": [{"delta": None}]}) + DONE, 0, "hi", "", "", {}, 0),
    "cut off, no finish_reason":   (sse(chunk("half a find")), 8, "cut short", "", "", {}, 0),
    "hit max_tokens":              (sse(chunk("half a find", finish="length")) + DONE, 8, "max_tokens", "", "", {}, 0),
    "error mid-stream":            (sse(chunk("half a find"), {"error": {"message": "rate limited"}}) + DONE, 8, "TRUNCATED", "rate limited", "", {}, 0),
    "reasoning only, no content":  (sse(chunk(None, "thinking", finish="stop")) + DONE, 7, "", "no content", "", {}, 0),
    # Measured 2026-09-10: DeepSeek spent the whole budget reasoning and wrote nothing. Name the
    # budget, because "no content" read like a model fault and the fix is one flag.
    "reasoning filled the budget":  (sse(chunk(None, "thinking", finish="length")) + DONE, 7, "", "whole 131072-token budget", "", {}, 0),
    # Served in two TCP writes with a pause in the middle - see the handler below.
    "event split across reads":    (sse(chunk("REASSEMBLED", finish="stop")) + DONE, 0, "REASSEMBLED", "", "split", {}, 0),

    # --- the 2026-09-08 dead-start bug: a host accepts the job and streams NOTHING ---
    # Two real runs waited out the full 180s and 340s stall and died with no review, because one
    # timeout guarded both "never started" and "paused mid-answer". These three keep them apart.
    "dead start aborts at TTFB": (
        b"", 9, "", "never started", "stall_headers",
        {"GLM_TTFB": "2", "GLM_OR_PROVIDERS": "", "GLM_OR_ATTEMPTS": "1"}, 0),
    # The regression that must NOT happen: a mid-answer pause is not a dead start, and must keep
    # the LONG patience instead of inheriting the short first-byte deadline. TTFB 2s / STALL 8s,
    # so a missing socket re-arm (2s in force for the whole stream) ends the run far too early -
    # which the exit code alone cannot see. That is what min_wall is for.
    "mid-stream stall is not a dead start": (
        sse(chunk("half a find")), 6, "", "mid-answer stall", "stall_mid",
        {"GLM_TTFB": "2", "GLM_STALL": "8", "GLM_OR_PROVIDERS": "", "GLM_OR_ATTEMPTS": "1"}, 7),
    # OpenRouter will not fail over for us: allow_fallbacks only reroutes a host that ERRORS, and
    # a silent queue looks like success. So the client has to do it.
    # Measured 2026-09-10: a key spend limit returns 403 while the account still holds credit.
    # It must be NAMED, exit 5 at once, and never enter the retry loop - no host can fix it.
    "key spend limit is named, not retried": (
        b'{"error":{"message":"Key limit exceeded (total limit).","code":403}}', 5, "",
        "hit its spend limit", "http403",
        {"GLM_OR_PROVIDERS": "hosta,hostb", "GLM_OR_ATTEMPTS": "3"}, 0),
    # Measured 2026-09-10: a retry pinned to a host the ACCOUNT excludes (privacy settings) got a
    # 404 and killed the whole run. A pinned 404 must move on to the next host instead.
    "excluded pinned host moves to the next one": (
        OK, 0, "all good", "not available to this account", "stall_404_ok",
        {"GLM_TTFB": "2", "GLM_OR_PROVIDERS": "hosta,hostb", "GLM_OR_ATTEMPTS": "3"}, 0),
    "dead start fails over to the next host": (
        OK, 0, "all good", "attempt 2/2", "fail_then_ok",
        {"GLM_TTFB": "2", "GLM_OR_PROVIDERS": "hosta,hostb", "GLM_OR_ATTEMPTS": "2"}, 0),
}

state = {"body": b"", "mode": "", "n": 0}
lock = threading.Lock()


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        with lock:
            state["n"] += 1
            n = state["n"]
        mode, body = state["mode"], state["body"]
        if mode == "stall_404_ok" and n == 2:
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"error":{"message":"0 endpoints out of 1 requested are available matching your guardrail restrictions and data policy.","code":404}}')
            return
        if mode == "http403":
            self.send_response(403)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.wfile.flush()                      # headers must reach the client before we stall

        if mode == "stall_headers" or (mode in ("fail_then_ok", "stall_404_ok") and n == 1):
            time.sleep(5)                       # accepted the job, sends nothing - the real bug
            return
        if mode == "stall_mid":
            self.wfile.write(body)              # start the stream, THEN go quiet
            self.wfile.flush()
            time.sleep(12)                      # outlast STALL so the client, not the server, gives up
            return
        if mode == "split":
            # Cut one SSE event in half across two TCP writes, with a pause between, so the reader
            # genuinely gets two separate socket reads. A review claimed this drops the delta.
            # It does not: iterating an HTTPResponse calls readline(), which reassembles. This case
            # keeps that true - swap the loop to a raw .read() and it goes red.
            half = len(body) // 2
            self.wfile.write(body[:half])
            self.wfile.flush()
            time.sleep(0.3)
            self.wfile.write(body[half:])
            return
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass          # keep the test output clean


# Threading, not the single-threaded default: a case that stalls one request must not block the
# retry that the failover case depends on.
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/v1" % srv.server_address[1]

ctx = os.path.join(HERE, "stubtest.py")
fail = 0
for name, (body, want, want_out, want_err, mode, extra, min_wall) in CASES.items():
    with lock:
        state.update(body=body, mode=mode, n=0)
    env = dict(os.environ, GLM_PROMPT="x", GLM_CTX_FILE=ctx, GLM_MODEL="stub",
               GLM_EFFORT="", GLM_KEY="stub", GLM_BASE=base, GLM_STALL="10", GLM_BUDGET="0",
               GLM_TTFB="60", GLM_OR_PROVIDERS="", GLM_OR_ATTEMPTS="1")
    env.update(extra)
    w0 = time.time()
    r = subprocess.run([sys.executable, os.path.join(HERE, "glm_call.py")],
                       env=env, capture_output=True)
    wall = time.time() - w0
    so = r.stdout.decode("utf-8", "ignore")
    se = r.stderr.decode("utf-8", "ignore")
    if r.returncode != want:
        why = "exit %d, wanted %d" % (r.returncode, want)
    elif want_out and want_out not in so:
        why = "stdout is missing %r" % want_out
    elif want_err and want_err not in se:
        why = "stderr is missing %r" % want_err
    elif min_wall and wall < min_wall:
        why = "ended after %.1fs, needed to survive at least %ds" % (wall, min_wall)
    else:
        why = ""
    if not why:
        print("ok   stub: %s" % name)
    else:
        fail = 1
        print("FAIL stub: %s (%s)" % (name, why))
        print("     out: %s" % so.strip().replace("\n", " | ")[:160])
        print("     err: %s" % se.strip().replace("\n", " | ")[:160])
srv.shutdown()
sys.exit(fail)
