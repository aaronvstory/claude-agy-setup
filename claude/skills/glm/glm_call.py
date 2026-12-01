"""glm_call.py - one streaming chat completion for the /glm reviewer.

Split out of glm-review.sh so neither file needs nested-heredoc quoting. Reads its input from the
environment: GLM_PROMPT, GLM_CTX_FILE, GLM_MODEL, GLM_EFFORT, GLM_KEY, GLM_BASE.

TWO BACKENDS, same wire format (both are OpenAI-compatible /chat/completions):

  apikeyfun    https://api.apikey.fun/v1        model glm-5.3-flash
  openrouter   https://openrouter.ai/api/v1     model z-ai/glm-5.3-flash

OpenRouter additionally accepts a `provider` block that pins WHICH host serves the request, which
matters far more than it looks: GLM-5.3-Flash spends most of its budget on reasoning tokens, so
wall clock is throughput-bound, and the cheapest hosts are the slowest ones. See GLM_OR_PROVIDERS
and GLM_OR_SORT below.

TIMEOUTS - TWO OF THEM, and the split is the whole point (measured 2026-09-08):

  GLM_TTFB  (default 60s)  how long to wait for the FIRST byte of the response body.
  GLM_STALL (default 180s) how long to tolerate silence AFTER the stream has started.

They used to be one number, and that cost a real review. `z-ai/glm-5.3-flash` runs on a SHARED
upstream pool. When that pool is saturated some hosts return a fast, loud 429 - but at least one
ACCEPTS the request and then queues it silently, sending nothing at all. With a single 180s
timeout that is indistinguishable from deep reasoning, so the wrapper waited out the full stall
and died with nothing: two runs, 181s and 341s, zero bytes, zero heartbeats, no review. Worse,
the error text advised raising GLM_STALL, which only buys a longer dead wait.

So: be IMPATIENT for the first byte, PATIENT once bytes flow, and FAIL OVER to another host when
the first byte never comes (see GLM_OR_ATTEMPTS). OpenRouter will not do that failover for us -
`allow_fallbacks` only reroutes a provider that ERRORS, and a silent queue looks like success.

GLM_BUDGET stays a separate absolute cap so a wedged stream cannot hang a review forever.
"""
import io, json, os, socket, sys, time, urllib.request, urllib.error

model = os.environ["GLM_MODEL"]
effort = os.environ.get("GLM_EFFORT", "")
base = os.environ["GLM_BASE"].rstrip("/")
ctx = io.open(os.environ["GLM_CTX_FILE"], encoding="utf-8", errors="replace").read()

is_or = "openrouter.ai" in base
stall = float(os.environ.get("GLM_STALL", "180"))
ttfb = float(os.environ.get("GLM_TTFB", "60"))
budget = float(os.environ.get("GLM_BUDGET", "0")) or None      # 0 / unset = no absolute cap
POOL = [p.strip() for p in os.environ.get("GLM_OR_PROVIDERS", "").split(",") if p.strip()]
# Where a RETRY may go. Wider than POOL on purpose: the model sits on a shared upstream pool
# that saturates as a UNIT, so retrying inside the same five fast hosts can find nowhere to go.
RETRY = [p.strip() for p in os.environ.get("GLM_OR_RETRY_POOL", "").split(",") if p.strip()] or POOL
attempts_max = max(1, int(os.environ.get("GLM_OR_ATTEMPTS", "3")))
min_credits = float(os.environ.get("GLM_MIN_CREDITS", "1"))

SYS = ("You are an adversarial senior code reviewer. Output ONLY a ranked list of findings. "
       "No preamble, no plan, no restatement of what the code does, no closing summary. "
       "Each finding: severity (CRITICAL/HIGH/MEDIUM/LOW), file:line, the concrete failure scenario, "
       "and the fix. You have the full source in front of you, so be decisive - never say you will "
       "verify something later. If a category is clean, say so in under ten words.")

# The completion budget covers REASONING too. 32000 suits glm. Measured 2026-09-10: DeepSeek V4.1
# Flash at effort high spent all 32000 on reasoning over a 62 KB diff and wrote nothing - so a
# reasoning-heavy leg must raise it (GLM_MAX_TOKENS / --max-tokens). DeepSeek allows 384000.
MAX_TOKENS = int(os.environ.get("GLM_MAX_TOKENS", "32000"))
run_t0 = time.time()


def note(msg):
    sys.stderr.write("glm-review: " + msg + "\n")
    sys.stderr.flush()


class DeadStart(Exception):
    """Accepted, then sent nothing. Retryable on a different host."""


class Busy(Exception):
    """Upstream 429 - the shared pool is saturated. Retryable, and OpenRouter says so itself."""


class Unavailable(Exception):
    """404 "0 endpoints" - the pinned host is excluded (account privacy, guardrails) or gone."""


def build_request(only, allow_fb):
    body = {
        "model": model,
        "stream": True,
        "max_tokens": MAX_TOKENS,
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": os.environ["GLM_PROMPT"] + "\n\n" + ctx},
        ],
    }
    # Honoured by both gateways, worth ~35% of wall clock. Do NOT add thinking={"type":"disabled"}
    # (silently ignored) or reasoning_effort="minimal" (rejected; only low/high/max). Measured.
    if effort:
        body["reasoning_effort"] = effort
    headers = {"Authorization": "Bearer " + os.environ["GLM_KEY"], "Content-Type": "application/json"}
    if is_or:
        # Ask for usage in the stream so cost and the serving provider land in the final chunk.
        body["usage"] = {"include": True}
        prov = {}
        if only:
            prov["only"] = list(only)
            # Pinning without this silently falls through to a host you did not choose, which makes
            # any A/B measurement meaningless.
            prov["allow_fallbacks"] = bool(allow_fb)
        sort = os.environ.get("GLM_OR_SORT", "").strip()
        if sort:
            prov["sort"] = sort
        if prov:
            body["provider"] = prov
        headers["HTTP-Referer"] = "https://localhost/glm-review"
        headers["X-OpenRouter-Title"] = "claude-code-glm-review"
    return urllib.request.Request(base + "/chat/completions",
                                  data=json.dumps(body).encode("utf-8"), headers=headers)


def rearm(resp, secs):
    """Raise the socket read timeout once the stream has actually started.

    urlopen's timeout is fixed when the connection opens, so being impatient for the FIRST byte
    and patient afterwards means reaching the socket itself. `_sock` is a private CPython detail,
    hence the guard: if that layout ever changes we keep the short timeout and say so, rather than
    crash or silently make a long mid-stream pause fatal without explanation.
    """
    try:
        resp.fp.raw._sock.settimeout(secs)
        return True
    except Exception:
        return False


def _is_timeout(e):
    """urllib wraps a socket timeout in URLError, so check the cause too."""
    if isinstance(e, (socket.timeout, TimeoutError)):
        return True
    return isinstance(getattr(e, "reason", None), (socket.timeout, TimeoutError))


def stream_once(only, allow_fb) -> dict:
    """One streaming request. Returns a result dict, or raises DeadStart / Busy."""
    t0 = time.time()
    out, rd, served_by, usage = [], 0, "", {}
    first_content = first_byte = None
    truncated, stream_err, finish_reason, saw_done = "", "", None, False
    last_beat = t0
    warned_rearm = False
    try:
        # timeout=ttfb covers connect AND the wait for the first byte. It is raised to `stall`
        # the moment anything arrives, so only the dead-start case is judged impatiently.
        with urllib.request.urlopen(build_request(only, allow_fb), timeout=ttfb) as r:
            for raw in r:
                now = time.time()
                if first_byte is None:
                    first_byte = now - t0
                    if not rearm(r, stall) and not warned_rearm:
                        warned_rearm = True
                        note("could not raise the read timeout past %.0fs - a long mid-stream "
                             "pause may end this run early" % ttfb)
                if not raw.strip():
                    continue
                if budget and now - t0 > budget:
                    truncated = "hit the %.0fs GLM_BUDGET cap" % budget
                    note("hit the %.0fs budget with %d answer chars so far - stopping"
                         % (budget, len("".join(out))))
                    break
                try:
                    payload = raw.decode("utf-8", "ignore").split("data:", 1)[1].strip()
                except IndexError:
                    continue
                if payload == "[DONE]":
                    saw_done = True
                    continue
                try:
                    obj = json.loads(payload)
                except Exception:
                    continue
                served_by = obj.get("provider") or served_by
                if obj.get("usage"):
                    usage = obj["usage"]
                # Some hosts stream an error EVENT (rate limit, upstream 5xx) instead of failing
                # the HTTP request. Parsed and dropped, that ends as a partial report, clean exit.
                if obj.get("error"):
                    stream_err = str(obj["error"])[:300]
                    note("the gateway sent an error mid-stream: " + stream_err)
                    continue
                fr = ((obj.get("choices") or [{}])[0] or {}).get("finish_reason")
                if fr:
                    finish_reason = fr
                # PARSE FIRST, then branch. A byte-level filter on the raw chunk looked cheaper but
                # dropped the WHOLE chunk, and hosts exist that stream content and reasoning in the
                # SAME delta - so findings vanished mid-report while the run still exited 0. The
                # same filter also ate the final usage chunk, losing cost and tok/s. One cause.
                # The `or {}` guards matter too: some gateways send choices:[{delta:null}] at the end.
                delta = ((obj.get("choices") or [{}])[0] or {}).get("delta") or {}
                if delta.get("reasoning_content") or delta.get("reasoning"):
                    rd += 1
                    if now - last_beat >= 30:
                        last_beat = now
                        note("thinking... %.0fs, %d reasoning chunks" % (now - t0, rd))
                c = delta.get("content")
                if c:
                    if first_content is None:
                        first_content = now - t0
                    out.append(c)
    except urllib.error.HTTPError as e:
        detail = (e.read() or b"")[:400].decode("utf-8", "ignore")
        if e.code == 429:
            raise Busy(detail)
        # Measured 2026-09-10: a retry pinned to DeepSeek's own host returned 404 "0 endpoints ...
        # Paid model training violation (account settings)". The ACCOUNT excludes that host. On a
        # pinned retry that means "try the next host", not "give up" - it used to kill the run.
        if e.code == 404 and "endpoints" in detail:
            raise Unavailable(detail)
        note("API HTTP %s: %s" % (e.code, detail))
        # Measured 2026-09-10: a spend limit on the key returns 403 "Key limit exceeded (total
        # limit)" while the account still holds credit. Name it plainly. It is not a timeout, not a
        # saturated pool, and a retry cannot fix it - every OpenRouter leg fails until it is raised.
        if e.code == 403 and "limit" in detail.lower():
            note("the OpenRouter key hit its spend limit. Raise it in the OpenRouter dashboard "
                 "(the URL is in the message above). Every OpenRouter leg fails until then.")
        sys.exit(5)
    except Exception as e:
        # A DEAD START is specifically "the host took the job and sent nothing" - a TIMEOUT with
        # no first byte. A refused connection, a DNS failure or a TLS error never got that far,
        # so they are hard transport errors: report them at once instead of pointlessly failing
        # over to another host that is equally unreachable.
        if first_byte is None:
            if _is_timeout(e):
                raise DeadStart("%.0fs: %s" % (time.time() - t0, e))
            note("request failed after %.0fs: %s" % (time.time() - t0, e))
            sys.exit(6)
        note("request failed after %.0fs: %s" % (time.time() - t0, e))
        note("the stream had started, so this is a genuine mid-answer stall - raise GLM_STALL "
             "(currently %.0fs) if this recurs" % stall)
        sys.exit(6)
    return dict(ans="".join(out).strip(), rd=rd, served_by=served_by, usage=usage,
                first_content=first_content, elapsed=time.time() - t0, truncated=truncated,
                stream_err=stream_err, finish_reason=finish_reason, saw_done=saw_done)


def check_credits():
    """One cheap GET so an approaching-empty balance never masquerades as a timeout.

    Best effort in every sense: a short timeout, and any failure at all is swallowed. Reporting
    the headroom in REVIEWS rather than dollars on purpose - dollars are the number that misleads
    (a balance can look small and still be a thousand reviews at flash prices).
    """
    try:
        req = urllib.request.Request(base + "/credits",
                                     headers={"Authorization": "Bearer " + os.environ["GLM_KEY"]})
        with urllib.request.urlopen(req, timeout=5) as r:
            d = json.load(r)["data"]
        left = float(d.get("total_credits", 0)) - float(d.get("total_usage", 0))
        if left < min_credits:
            note("OpenRouter balance $%.2f - about %d reviews left, top up at openrouter.ai/credits"
                 % (left, int(left / 0.005)))
    except Exception:
        pass


if is_or:
    check_credits()

# ATTEMPT 1 keeps today's behaviour exactly: the whole pool, sorted, fallbacks per env. Only a
# dead start or a 429 retries, and each retry PINS ONE host so a silent queuer cannot be handed
# the job twice. A dead start carries no `provider` field, so the guilty host is unknowable and
# walking the pool in order is the honest answer.
env_fb = os.environ.get("GLM_OR_FALLBACK", "0") == "1"
res = None
for i in range(1, attempts_max + 1):
    if i == 1:
        only, allow_fb = POOL, env_fb
    else:
        if not RETRY:
            break
        only, allow_fb = [RETRY[(i - 2) % len(RETRY)]], False
        note("attempt %d/%d, pinned to %s" % (i, attempts_max, only[0]))
    try:
        res = stream_once(only, allow_fb)
        break
    except DeadStart as e:
        note("no bytes at all after %s - the host accepted the job and never started" % e)
        if i == attempts_max or not RETRY:
            note("giving up after %d attempts. Do NOT raise GLM_STALL: nothing arrived, so a "
                 "longer wait only lengthens a dead wait." % i)
            sys.exit(9)
    except Unavailable as e:
        if i == 1 or i == attempts_max or not RETRY:
            note("no allowed host serves this request: %s" % e)
            note("check the privacy and guardrail settings at openrouter.ai/settings/privacy")
            sys.exit(5)
        note("%s is not available to this account (excluded or gone) - next host" % only[0])
    except Busy as e:
        note("upstream rate limit (429): %s" % e)
        if i == attempts_max or not RETRY:
            note("the shared pool is saturated. Retrying in a minute usually clears it.")
            sys.exit(5)
        time.sleep(2)

if res is None:
    note("no attempt produced a response")
    sys.exit(6)

ans, elapsed = res["ans"], res["elapsed"]
truncated = res["truncated"]

# Every way a stream can stop SHORT while still looking finished. Each of these once produced a
# half-written report that exited 0, which is the worst failure this tool has: it reads as complete.
# The finish_reason test comes first on purpose - a host that omits [DONE] but sends finish_reason
# "stop" is perfectly fine, and flagging it would be a false alarm worse than the bug.
if not truncated:
    if res["finish_reason"] == "length":
        truncated = "the model hit the %d max_tokens cap" % MAX_TOKENS
    elif res["stream_err"]:
        truncated = "the gateway sent an error mid-stream: " + res["stream_err"]
    elif res["finish_reason"] is None and not res["saw_done"]:
        truncated = "the stream ended with no finish_reason and no [DONE] - it was cut short"

# A silent no-op is the failure that matters: exit 0 with nothing said reads as "clean" and is not.
if not ans:
    if res["finish_reason"] == "length":
        # The budget ran out mid-reasoning. "No content" alone read like a model fault; it is a
        # budget we set, and the fix is one flag.
        note("the model spent the whole %d-token budget reasoning and wrote nothing (%.0fs). "
             "Raise --max-tokens for this model." % (MAX_TOKENS, elapsed))
    else:
        note("the model returned no content (%d reasoning chunks, %.0fs)" % (res["rd"], elapsed))
    sys.exit(7)

sys.stdout.write(ans + "\n")

# A budget cut leaves a half-written finding that reads exactly like a finished one. Say so
# in the OUTPUT and in the EXIT CODE, so neither a human nor a caller checking $? is fooled.
if truncated:
    print()
    print("[TRUNCATED: %s - this report is incomplete]" % truncated)

bits = ["%.0fs" % elapsed, "%d reasoning chunks" % res["rd"], "%d answer chars" % len(ans)]
if res["first_content"] is not None:
    bits.append("first content at %.0fs" % res["first_content"])
if res["served_by"]:
    bits.append("served by %s" % res["served_by"])
usage = res["usage"]
if usage:
    ct = usage.get("completion_tokens") or 0
    rt = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
    bits.append("%d prompt tokens" % (usage.get("prompt_tokens") or 0))
    bits.append("%d completion tokens (%d reasoning)" % (ct, rt))
    if ct and elapsed:
        bits.append("%.1f tok/s" % (ct / elapsed))
    if usage.get("cost") is not None:
        bits.append("$%.5f" % usage["cost"])
if time.time() - run_t0 > elapsed + 2:
    bits.append("%.0fs total incl. retries" % (time.time() - run_t0))
note(", ".join(bits))
sys.exit(8 if truncated else 0)
