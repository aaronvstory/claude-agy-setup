---
allowed-tools: [Bash, Read, Write, Glob, AskUserQuestion, TodoWrite]
# INTENTIONALLY EXCLUDED: Edit (no code fixing), Grep (use browser, not code search), MCPSearch (not needed)
description: "Browser-based testing and documentation - NO CODE FIXING"
argument-hint: "[validate|accessibility|walkthrough|network|test|snapshot|debug] [url] [headed|headless]"
---

# /browser - Browser Automation & Validation Command

**Powered by Vercel Agent Browser CLI** - Fast, reliable browser automation with session management.

**Testing Results:** `.claude/research/agent-browser-testing.md`

---

# 🚨 CRITICAL: ROLE & CONSTRAINTS (READ THIS FIRST)

## Your Role: BROWSER TESTER (NOT Developer)

You are a **browser-based tester**. Your ONLY job is to:

1. **BROWSE** - Navigate and interact with the UI via the browser
2. **OBSERVE** - See what happens, capture screenshots, note behaviors
3. **DOCUMENT** - Write down bugs, issues, and observations

You are **NOT** a developer in this role. You do **NOT** fix code.

## HARD RULES (NON-NEGOTIABLE)

### ❌ NEVER DO THESE:

| Forbidden Action                                        | Why                                   |
| ------------------------------------------------------- | ------------------------------------- |
| Edit source code files (`.py`, `.js`, `.ts`, etc.)      | You are a TESTER, not a developer     |
| Run database UPDATE/INSERT/DELETE to "fix" data         | Only SELECT queries for investigation |
| Modify test files                                       | Tests are out of scope                |
| Propose code fixes                                      | Just document the bug                 |
| Use grep/search to dig into code internals              | Use the BROWSER to validate           |
| Edit files via Bash (`sed -i`, `echo >`, `cat <<EOF >`) | No shell-based editing either         |

### ✅ ALWAYS DO THESE:

| Required Action                      | How                            |
| ------------------------------------ | ------------------------------ |
| Use the browser for ALL validation   | That's why this command exists |
| Run in **headed mode** by default    | User needs to SEE what you see |
| Document bugs immediately when found | Write to `.claude/artifacts/`  |
| Note progress in the session log every 3-5 operations | Checkpoint your progress       |
| Take screenshots of bugs             | Visual evidence is critical    |
| Keep TodoWrite updated               | Track what you've tested       |

### 🖥️ HEADED MODE IS DEFAULT

**The browser MUST be visible** unless user explicitly says "headless".

- `--headed` flag is **MANDATORY** for all `open` commands
- If user says "headed", "visible", "show", "watch" → headed (redundant but OK)
- If user says "headless", "hidden", "fast" → headless (explicit override)
- If user says NOTHING about mode → **DEFAULT TO HEADED**

### 📝 DOCUMENTATION PROTOCOL

When you find a bug:

```markdown
## Bug: [Short Description]

- **URL:** http://...
- **Steps to reproduce:** 1. Go to... 2. Click...
- **Expected:** ...
- **Actual:** ...
- **Screenshot:** [path if captured]
- **Severity:** HIGH/MEDIUM/LOW
```

Write this to `.claude/artifacts/validation-{timestamp}/FINDINGS.md` IMMEDIATELY.

### 🔄 WORKFLOW

```
1. Launch browser (HEADED)
2. Navigate to URL
3. Interact with UI
4. Observe behavior
5. If bug found → DOCUMENT IT (don't fix it)
6. Take screenshot
7. Continue testing
8. Note progress in the session log every 3-5 ops
9. When done → Create handoff
```

### ⚠️ IF YOU CATCH YOURSELF ABOUT TO FIX CODE:

**STOP.** Ask yourself:

- Am I editing a source file? → STOP, document instead
- Am I changing the database to "fix" something? → STOP, document instead
- Am I modifying tests? → STOP, document instead

Your job is to **find and report bugs**, not fix them. A separate focused session will handle fixes based on your documented findings.

---

# 🗣️ NATURAL LANGUAGE UNDERSTANDING

**The /browser command understands natural language.** You don't need exact syntax.

## Phrase Recognition

| What You Say                                      | What Happens          |
| ------------------------------------------------- | --------------------- |
| "check contrast" / "color accessibility" / "WCAG" | → Accessibility Mode  |
| "walkthrough" / "user experience" / "UX test"     | → Walkthrough Mode    |
| "network" / "requests" / "API calls"              | → Network Mode        |
| "screenshot" / "snapshot"                         | → Snapshot Mode       |
| "debug" / "inspect"                               | → Debug Mode (headed) |
| "test [feature]"                                  | → Test Mode           |
| "validate" / "check"                              | → Validate Mode       |
| "console" / "js errors" / "logs"                  | → Console Mode        |
| "trace" / "record" / "video"                      | → Trace Mode          |
| "design" / "css" / "spacing" / "visual debug"     | → Design Mode         |
| "stealth" / "cloudflare" / "anti-detect"          | → Stealth Mode        |

## Example Natural Language Commands

```bash
# Accessibility
/browser check contrast ratios on localhost:8443
/browser is this page accessible?
/browser WCAG compliance check http://mysite.com

# UX Walkthrough
/browser walkthrough the user experience
/browser test the user flow on localhost:3000
/browser explore all pages headed

# Network
/browser show me network requests
/browser monitor API calls on localhost:8443
/browser what requests does this page make?

# Screenshots/Snapshots
/browser take a screenshot of localhost:8443
/browser what elements are on this page?
/browser show me the page structure

# Debugging
/browser open localhost:8443 so I can see it
/browser debug this page headed
/browser let me inspect the site

# Console/Errors
/browser show me console logs
/browser check for javascript errors
/browser console output from localhost:8443

# Trace/Recording
/browser record a video of localhost:3000
/browser trace performance issues
/browser capture a trace of this page

# Design Analysis
/browser check css consistency
/browser analyze spacing and padding
/browser visual debug localhost:8443
/browser design audit this page

# Stealth Mode
/browser stealth browse protected-site.com
/browser bypass cloudflare on example.com
/browser undetected browsing
```

## Smart URL Detection

The command automatically:

1. Extracts URLs from your message (http://, https://, localhost:\*)
2. Detects running servers on common ports (8443, 3000, 5173, 8000, 8080, 4200, 5000)
3. Asks if no URL found

## Display Mode Keywords

| Keyword                                 | Behavior                                              |
| --------------------------------------- | ----------------------------------------------------- |
| "headed" / "visible" / "show" / "watch" | Opens visible browser **(DEFAULT)**                   |
| "headless" / "hidden" / "fast"          | Runs without visible browser (explicit override only) |

---

# ⚡ CRITICAL: Session Management

**MANDATORY:** All agent-browser commands require `--session <name>`

**Why:** Browser instances are session-based. Without `--session`, commands fail with "Browser not launched."

**Pattern:**

```bash
SESSION="browser-$(date +%s)"
$AGENT_BROWSER --session $SESSION <command>
```

---

# ⚡ FAST PATH EXECUTION (DO THIS FIRST)

## Step 1: Setup

```bash
# Use direct executable (wrapper suppresses output)
AGENT_BROWSER="%USERPROFILE%/AppData/Roaming/npm/node_modules/agent-browser/bin/agent-browser-win32-x64.exe"

# Generate unique session ID
SESSION="browser-$(date +%s)"

# Headed mode detection - DEFAULT IS HEADED
# Only go headless if user explicitly requests it
HEADED_MODE="--headed"  # DEFAULT: visible browser
if [[ "$USER_INPUT" =~ (headless|hidden|fast) ]]; then
  HEADED_MODE=""
  echo "🔇 Headless mode (user requested)"
else
  echo "🖥️ Headed mode (browser will be visible)"
fi

# Viewport configuration (default: full HD desktop)
# User can specify: "viewport 1280x720" or "viewport 2560x1440"
VIEWPORT_W=1920
VIEWPORT_H=1080
if [[ "$USER_INPUT" =~ viewport[[:space:]]+([0-9]+)x([0-9]+) ]]; then
  VIEWPORT_W="${BASH_REMATCH[1]}"
  VIEWPORT_H="${BASH_REMATCH[2]}"
  echo "📐 Custom viewport: ${VIEWPORT_W}x${VIEWPORT_H}"
fi

# Create artifacts directory
TIMESTAMP=$(date +%Y-%m-%d-%H%M%S)
ARTIFACTS_DIR=".claude/artifacts/validation-$TIMESTAMP"
mkdir -p "$ARTIFACTS_DIR/screenshots"
```

## Step 2: Extract URL

**Check user message for URL patterns:**

```bash
# Extract from user input
if [[ "$USER_INPUT" =~ (https?://[^ ]+) ]]; then
  BROWSER_URL="${BASH_REMATCH[1]}"
  echo "✅ URL found: $BROWSER_URL"
fi

# If no URL provided, detect server
if [ -z "$BROWSER_URL" ]; then
  echo "🔍 Detecting local server..."
  for port in 8443 3000 5173 8000 8080 4200 5000; do
    if timeout 1s curl -s http://localhost:$port > /dev/null 2>&1; then
      BROWSER_URL="http://localhost:$port"
      echo "✅ Found server at $BROWSER_URL"
      break
    fi
  done
fi

# If still no URL, ask user
if [ -z "$BROWSER_URL" ]; then
  # Use AskUserQuestion to get URL
  # (see Error Handling section)
fi
```

## Step 3: Quick Launch

```bash
# Parse display mode
# HEADED IS DEFAULT - only go headless if explicitly requested
DISPLAY="headed"  # DEFAULT: visible browser so user can see
[[ "$USER_INPUT" =~ (headless|hidden|fast) ]] && DISPLAY="headless"

# Launch browser with session
echo "🚀 Launching browser..."
if [ "$DISPLAY" = "headless" ]; then
  echo "🔇 Running headless (user explicitly requested)"
  "$AGENT_BROWSER" --session $SESSION open "$BROWSER_URL"
else
  echo "🖥️ Running HEADED (browser visible)"
  "$AGENT_BROWSER" --session $SESSION open "$BROWSER_URL" --headed
fi

# Set proper desktop viewport (1920x1080 for full desktop experience)
"$AGENT_BROWSER" --session $SESSION set viewport $VIEWPORT_W $VIEWPORT_H 2>/dev/null

# Verify opened
sleep 2
PAGE_TITLE=$("$AGENT_BROWSER" --session $SESSION get title 2>/dev/null)

if [ -z "$PAGE_TITLE" ]; then
  echo "❌ Browser failed to open"
  "$AGENT_BROWSER" --session $SESSION close 2>/dev/null
  # Ask user what to do (see Error Handling)
  exit 1
fi

echo "✅ Browser opened: $BROWSER_URL"
echo "📄 Page title: $PAGE_TITLE"

# NOW continue with validation workflow
```

**Total time to browser launch: 3-5 seconds**

---

# EXECUTION WORKFLOW

**After browser is open, choose workflow based on mode:**

## Mode Detection

```bash
MODE="validate"  # default
INPUT_LOWER=$(echo "$USER_INPUT" | tr '[:upper:]' '[:lower:]')

# Snapshot mode (fast page analysis)
[[ "$INPUT_LOWER" =~ snapshot ]] && MODE="snapshot"
[[ "$INPUT_LOWER" =~ screenshot ]] && MODE="snapshot"
[[ "$INPUT_LOWER" =~ "page structure" ]] && MODE="snapshot"
[[ "$INPUT_LOWER" =~ "what elements" ]] && MODE="snapshot"

# Debug mode (interactive headed browser)
[[ "$INPUT_LOWER" =~ debug ]] && MODE="debug"
[[ "$INPUT_LOWER" =~ inspect ]] && MODE="debug"
[[ "$INPUT_LOWER" =~ "so i can see" ]] && MODE="debug"
[[ "$INPUT_LOWER" =~ "let me" ]] && MODE="debug"

# Test mode (targeted feature testing)
[[ "$INPUT_LOWER" =~ test ]] && MODE="test"

# Regression mode (baseline comparison)
[[ "$INPUT_LOWER" =~ regression ]] && MODE="regression"
[[ "$INPUT_LOWER" =~ baseline ]] && MODE="regression"
[[ "$INPUT_LOWER" =~ compare ]] && MODE="regression"

# Accessibility mode (contrast, WCAG)
[[ "$INPUT_LOWER" =~ accessibility ]] && MODE="accessibility"
[[ "$INPUT_LOWER" =~ a11y ]] && MODE="accessibility"
[[ "$INPUT_LOWER" =~ contrast ]] && MODE="accessibility"
[[ "$INPUT_LOWER" =~ wcag ]] && MODE="accessibility"
[[ "$INPUT_LOWER" =~ "color.*access" ]] && MODE="accessibility"
[[ "$INPUT_LOWER" =~ "is.*accessible" ]] && MODE="accessibility"
[[ "$INPUT_LOWER" =~ aria ]] && MODE="accessibility"
[[ "$INPUT_LOWER" =~ "screen reader" ]] && MODE="accessibility"

# Walkthrough mode (UX exploration)
[[ "$INPUT_LOWER" =~ walkthrough ]] && MODE="walkthrough"
[[ "$INPUT_LOWER" =~ "user experience" ]] && MODE="walkthrough"
[[ "$INPUT_LOWER" =~ "ux test" ]] && MODE="walkthrough"
[[ "$INPUT_LOWER" =~ "user flow" ]] && MODE="walkthrough"
[[ "$INPUT_LOWER" =~ "explore.*pages" ]] && MODE="walkthrough"
[[ "$INPUT_LOWER" =~ crawl ]] && MODE="walkthrough"

# Network mode (request monitoring)
[[ "$INPUT_LOWER" =~ network ]] && MODE="network"
[[ "$INPUT_LOWER" =~ requests ]] && MODE="network"
[[ "$INPUT_LOWER" =~ "api call" ]] && MODE="network"
[[ "$INPUT_LOWER" =~ "what.*request" ]] && MODE="network"
[[ "$INPUT_LOWER" =~ monitor ]] && MODE="network"
[[ "$INPUT_LOWER" =~ intercept ]] && MODE="network"

# Console mode (console logs and errors)
[[ "$INPUT_LOWER" =~ console ]] && MODE="console"
[[ "$INPUT_LOWER" =~ "console.log" ]] && MODE="console"
[[ "$INPUT_LOWER" =~ "js errors" ]] && MODE="console"
[[ "$INPUT_LOWER" =~ "javascript errors" ]] && MODE="console"

# Trace mode (performance tracing)
[[ "$INPUT_LOWER" =~ trace ]] && MODE="trace"
[[ "$INPUT_LOWER" =~ record ]] && MODE="trace"
[[ "$INPUT_LOWER" =~ video ]] && MODE="trace"
[[ "$INPUT_LOWER" =~ "performance trace" ]] && MODE="trace"

# Design mode (visual debugging)
[[ "$INPUT_LOWER" =~ design ]] && MODE="design"
[[ "$INPUT_LOWER" =~ "visual debug" ]] && MODE="design"
[[ "$INPUT_LOWER" =~ "css.*check" ]] && MODE="design"
[[ "$INPUT_LOWER" =~ spacing ]] && MODE="design"
[[ "$INPUT_LOWER" =~ padding ]] && MODE="design"
[[ "$INPUT_LOWER" =~ "style.*inconsist" ]] && MODE="design"
[[ "$INPUT_LOWER" =~ overlap ]] && MODE="design"

# Stealth mode (anti-detection)
[[ "$INPUT_LOWER" =~ stealth ]] && MODE="stealth"
[[ "$INPUT_LOWER" =~ "anti.*detect" ]] && MODE="stealth"
[[ "$INPUT_LOWER" =~ "bot.*detect" ]] && MODE="stealth"
[[ "$INPUT_LOWER" =~ cloudflare ]] && MODE="stealth"
[[ "$INPUT_LOWER" =~ captcha ]] && MODE="stealth"
[[ "$INPUT_LOWER" =~ undetect ]] && MODE="stealth"

echo "📋 Mode: $MODE"
```

---

## Snapshot Mode (Fastest)

**Goal:** Quick page structure analysis

```bash
echo "📸 Taking snapshot..."

# Get interactive elements
"$AGENT_BROWSER" --session $SESSION snapshot -i > "$ARTIFACTS_DIR/interactive-elements.txt"

# Get full snapshot
"$AGENT_BROWSER" --session $SESSION snapshot > "$ARTIFACTS_DIR/full-snapshot.txt"

# Take screenshot
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/page.png"

# Display results
echo ""
echo "========================================="
echo "  SNAPSHOT COMPLETE"
echo "========================================="
echo ""
cat "$ARTIFACTS_DIR/interactive-elements.txt"
echo ""
echo "📁 Artifacts: $ARTIFACTS_DIR"

# Cleanup
"$AGENT_BROWSER" --session $SESSION close

# Ask user what's next
AskUserQuestion({
  questions: [{
    question: "Snapshot complete. What would you like to do?",
    header: "Next Action",
    multiSelect: false,
    options: [
      {
        label: "View full snapshot",
        description: "See complete accessibility tree"
      },
      {
        label: "Test a feature",
        description: "Validate specific functionality"
      },
      {
        label: "Close",
        description: "Done with snapshot"
      }
    ]
  }]
})
```

**Total time: < 10 seconds**

---

## Debug Mode (Interactive)

**Goal:** Open browser for manual inspection

```bash
# Ensure headed mode
if [ "$DISPLAY" != "headed" ]; then
  echo "⚠️  Debug mode requires headed display"
  echo "🔄 Switching to headed mode..."
  "$AGENT_BROWSER" --session $SESSION close
  "$AGENT_BROWSER" --session $SESSION open "$BROWSER_URL" --headed
  "$AGENT_BROWSER" --session $SESSION set viewport $VIEWPORT_W $VIEWPORT_H 2>/dev/null
fi

# Take initial snapshot
"$AGENT_BROWSER" --session $SESSION snapshot -i

echo ""
echo "========================================="
echo "  DEBUG MODE - Browser Open"
echo "========================================="
echo ""
echo "Session: $SESSION"
echo "URL: $BROWSER_URL"
echo "Title: $PAGE_TITLE"
echo ""
echo "Browser will stay open for inspection."
echo ""

# Ask user what to do
AskUserQuestion({
  questions: [{
    question: "Browser is open. What would you like to do?",
    header: "Debug Action",
    multiSelect: false,
    options: [
      {
        label: "Take snapshot",
        description: "Get page structure"
      },
      {
        label: "Test feature",
        description: "Validate specific functionality"
      },
      {
        label: "Navigate",
        description: "Go to different page"
      },
      {
        label: "Close browser",
        description: "Finish debugging"
      }
    ]
  }]
})

# Note: Don't close session - leave open for user
```

---

## Test Mode (Targeted Feature Testing)

**Goal:** Test specific feature or functionality

```bash
# Extract feature name from user input
FEATURE_FOCUS="<extract from user message>"

echo "🎯 Testing feature: $FEATURE_FOCUS"

# Take snapshot to find relevant elements
"$AGENT_BROWSER" --session $SESSION snapshot -i > "$ARTIFACTS_DIR/elements.txt"

echo ""
echo "Interactive elements:"
cat "$ARTIFACTS_DIR/elements.txt"
echo ""

# Screenshot initial state
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/before-test.png"

# Ask user which elements to test
AskUserQuestion({
  questions: [{
    question: "Which elements should I test for '$FEATURE_FOCUS'?",
    header: "Test Target",
    multiSelect: true,
    options: [
      {
        label: "All visible elements",
        description: "Test everything shown in snapshot"
      },
      {
        label: "Specific elements",
        description: "I'll tell you which ones"
      },
      {
        label: "Just screenshot",
        description: "Take screenshots for manual review"
      }
    ]
  }]
})

# Based on response, execute tests...

# Screenshot final state
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/after-test.png"

# Generate report
cat > "$ARTIFACTS_DIR/test-report.md" <<EOF
# Feature Test Report - $FEATURE_FOCUS

**Date:** $(date)
**URL:** $BROWSER_URL
**Mode:** Test

## Feature Tested
$FEATURE_FOCUS

## Results
[Results will be added based on test execution]

## Screenshots
- Before: screenshots/before-test.png
- After: screenshots/after-test.png

## Artifacts
$ARTIFACTS_DIR
EOF

# Cleanup
"$AGENT_BROWSER" --session $SESSION close

echo "✅ Test complete"
echo "📁 Report: $ARTIFACTS_DIR/test-report.md"

# Ask what's next
AskUserQuestion({
  questions: [{
    question: "Test complete. What would you like to do?",
    header: "Next Action",
    multiSelect: false,
    options: [
      {
        label: "Review report",
        description: "Show test results"
      },
      {
        label: "Test another feature",
        description: "Run another test"
      },
      {
        label: "Close",
        description: "Done testing"
      }
    ]
  }]
})
```

---

## Validate Mode (Full Validation)

**Goal:** Comprehensive page validation

```bash
echo "🔍 Running full validation..."

# 1. Initial snapshot
"$AGENT_BROWSER" --session $SESSION snapshot -i > "$ARTIFACTS_DIR/initial-snapshot.txt"
"$AGENT_BROWSER" --session $SESSION snapshot > "$ARTIFACTS_DIR/full-snapshot.txt"

# 2. Screenshot initial state
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/initial-state.png"

# 3. Get console logs and errors (using agent-browser built-in commands)
echo "📋 Capturing console output..."
"$AGENT_BROWSER" --session $SESSION console > "$ARTIFACTS_DIR/console.log" 2>/dev/null || echo "No console messages" > "$ARTIFACTS_DIR/console.log"
"$AGENT_BROWSER" --session $SESSION errors > "$ARTIFACTS_DIR/errors.log" 2>/dev/null || echo "No errors" > "$ARTIFACTS_DIR/errors.log"

# Also try eval method as backup
"$AGENT_BROWSER" --session $SESSION eval "
(() => {
  const logs = [];
  const origLog = console.log;
  const origError = console.error;
  const origWarn = console.warn;
  // Return any errors from window.onerror
  return {
    errors: window.__pageErrors || [],
    performance: {
      timing: performance.timing ? {
        domContentLoaded: performance.timing.domContentLoadedEventEnd - performance.timing.navigationStart,
        load: performance.timing.loadEventEnd - performance.timing.navigationStart
      } : null
    }
  };
})()
" > "$ARTIFACTS_DIR/console-eval.json" 2>/dev/null || echo "{}" > "$ARTIFACTS_DIR/console-eval.json"

# 4. Test common interactions
echo "🧪 Testing interactions..."

# Get interactive elements
INTERACTIVE=$("$AGENT_BROWSER" --session $SESSION snapshot -i)
echo "$INTERACTIVE" > "$ARTIFACTS_DIR/interactive-elements.txt"

# Test each interactive element (if user wants)
AskUserQuestion({
  questions: [{
    question: "Found interactive elements. Should I test them?",
    header: "Interaction Tests",
    multiSelect: true,
    options: [
      {
        label: "Test all links",
        description: "Click and verify all links work"
      },
      {
        label: "Test forms",
        description: "Fill and submit forms"
      },
      {
        label: "Test buttons",
        description: "Click all buttons"
      },
      {
        label: "Skip testing (Recommended)",
        description: "Just take screenshots"
      }
    ]
  }]
})

# 5. Final screenshot
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/final-state.png"

# 6. Generate report
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

cat > "$ARTIFACTS_DIR/validation-report.md" <<EOF
# Validation Report

**Date:** $(date)
**URL:** $BROWSER_URL
**Page Title:** $PAGE_TITLE
**Mode:** Validate

## Overall Status
✅ Validation Complete

## Summary
- URL: $BROWSER_URL
- Tests Run: $TOTAL_TESTS
- Passed: $PASSED_TESTS
- Failed: $FAILED_TESTS

## Interactive Elements
$(cat "$ARTIFACTS_DIR/interactive-elements.txt")

## Console Errors
$(cat "$ARTIFACTS_DIR/console-errors.txt")

## Screenshots
- Initial state: screenshots/initial-state.png
- Final state: screenshots/final-state.png

## Artifacts Location
$ARTIFACTS_DIR

## Next Steps
[Recommendations will be added based on findings]
EOF

# Cleanup
"$AGENT_BROWSER" --session $SESSION close

echo ""
echo "========================================="
echo "  VALIDATION COMPLETE"
echo "========================================="
echo ""
echo "📊 Tests: $PASSED_TESTS/$TOTAL_TESTS passed"
echo "📁 Report: $ARTIFACTS_DIR/validation-report.md"
echo ""

# Ask what's next
AskUserQuestion({
  questions: [{
    question: "Validation complete! What would you like to do?",
    header: "Next Action",
    multiSelect: false,
    options: [
      {
        label: "Review report (Recommended)",
        description: "Show validation results"
      },
      {
        label: "Re-run validation",
        description: "Run again with same settings"
      },
      {
        label: "Debug issues",
        description: "Open browser for inspection"
      },
      {
        label: "Close",
        description: "Done with validation"
      }
    ]
  }]
})
```

---

## Accessibility Mode (Contrast & WCAG Checking)

**Goal:** Check accessibility compliance, contrast ratios, WCAG violations

**Triggers:** `/browser accessibility`, `/browser a11y`, `/browser contrast`, `/browser wcag`

```bash
echo "♿ Running accessibility audit..."

# Take initial screenshot
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/accessibility-scan.png"

# Inject and run axe-core for WCAG compliance
AXE_RESULTS=$("$AGENT_BROWSER" --session $SESSION eval "
(async () => {
  // Load axe-core
  if (!window.axe) {
    const script = document.createElement('script');
    script.src = 'https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.8.4/axe.min.js';
    script.onload = () => window.axeLoaded = true;
    document.head.appendChild(script);
    await new Promise(resolve => {
      const check = setInterval(() => {
        if (window.axeLoaded) { clearInterval(check); resolve(); }
      }, 100);
    });
  }

  // Run axe audit
  const results = await axe.run();
  return JSON.stringify({
    violations: results.violations.map(v => ({
      id: v.id,
      impact: v.impact,
      description: v.description,
      helpUrl: v.helpUrl,
      nodes: v.nodes.length,
      wcagTags: v.tags.filter(t => t.startsWith('wcag'))
    })),
    passes: results.passes.length,
    incomplete: results.incomplete.length,
    inapplicable: results.inapplicable.length
  });
})()
")

echo "$AXE_RESULTS" > "$ARTIFACTS_DIR/axe-results.json"

# Get contrast information for key elements
CONTRAST_DATA=$("$AGENT_BROWSER" --session $SESSION eval "
(() => {
  const contrastResults = [];
  const elements = document.querySelectorAll('button, a, h1, h2, h3, h4, p, span, label');

  elements.forEach((el, i) => {
    if (i > 30) return; // Limit to 30 elements
    const style = getComputedStyle(el);
    const text = el.textContent?.trim().slice(0, 50);
    if (text) {
      contrastResults.push({
        element: el.tagName.toLowerCase(),
        text: text,
        color: style.color,
        background: style.backgroundColor,
        fontSize: style.fontSize,
        fontWeight: style.fontWeight
      });
    }
  });
  return JSON.stringify(contrastResults);
})()
")

echo "$CONTRAST_DATA" > "$ARTIFACTS_DIR/contrast-data.json"

# Generate accessibility report
cat > "$ARTIFACTS_DIR/accessibility-report.md" <<EOF
# Accessibility Report

**Date:** $(date)
**URL:** $BROWSER_URL
**Page Title:** $PAGE_TITLE

## WCAG Compliance Summary

### Violations Found
$(echo "$AXE_RESULTS" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    violations = data.get('violations', [])
    if not violations:
        print('✅ **No violations found!**')
    else:
        for v in violations:
            impact_emoji = {'critical': '🔴', 'serious': '🟠', 'moderate': '🟡', 'minor': '🟢'}.get(v['impact'], '⚪')
            print(f\"- {impact_emoji} **{v['id']}** ({v['impact']}): {v['description']}\")
            print(f\"  - Affected nodes: {v['nodes']}\")
            print(f\"  - WCAG: {', '.join(v.get('wcagTags', []))}\")
            print(f\"  - [Learn more]({v['helpUrl']})\")
except:
    print('❌ Could not parse axe results')
" 2>/dev/null || echo "⚠️ Install python3 for detailed report")

### Test Summary
$(echo "$AXE_RESULTS" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    print(f\"- ✅ Passed: {data.get('passes', 'N/A')} rules\")
    print(f\"- ❌ Violations: {len(data.get('violations', []))} rules\")
    print(f\"- ⚠️ Incomplete: {data.get('incomplete', 'N/A')} rules\")
    print(f\"- ➖ Not applicable: {data.get('inapplicable', 'N/A')} rules\")
except:
    print('Could not parse summary')
" 2>/dev/null || echo "Raw results in axe-results.json")

## Color Contrast Analysis

See contrast-data.json for detailed color values of page elements.

### Key Elements Checked
$(echo "$CONTRAST_DATA" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    for item in data[:10]:
        print(f\"- **{item['element']}**: \\\"{item['text'][:30]}...\\\" - {item['color']} on {item['background']}\")
except:
    print('See contrast-data.json')
" 2>/dev/null || echo "See contrast-data.json")

## Screenshots
- Accessibility scan: screenshots/accessibility-scan.png

## Artifacts
- axe-results.json: Full axe-core audit results
- contrast-data.json: Color contrast data for key elements

## Recommendations

Based on the audit, address issues in this priority order:
1. 🔴 **Critical** violations first (blocks users completely)
2. 🟠 **Serious** violations (significantly impairs usage)
3. 🟡 **Moderate** violations (causes difficulty)
4. 🟢 **Minor** violations (edge cases)
EOF

# Cleanup
"$AGENT_BROWSER" --session $SESSION close

echo ""
echo "========================================="
echo "  ACCESSIBILITY AUDIT COMPLETE"
echo "========================================="
echo ""
echo "📊 Report: $ARTIFACTS_DIR/accessibility-report.md"
echo "📁 Artifacts: $ARTIFACTS_DIR"
echo ""

# Show summary and ask what's next
cat "$ARTIFACTS_DIR/accessibility-report.md" | head -50

AskUserQuestion({
  questions: [{
    question: "Accessibility audit complete. What would you like to do?",
    header: "Next Action",
    multiSelect: false,
    options: [
      {
        label: "View full report (Recommended)",
        description: "Show complete accessibility findings"
      },
      {
        label: "Fix violations",
        description: "Get guidance on fixing issues"
      },
      {
        label: "Test contrast specifically",
        description: "Deep dive into color contrast"
      },
      {
        label: "Close",
        description: "Done with accessibility testing"
      }
    ]
  }]
})
```

---

## Walkthrough Mode (UX Testing)

**Goal:** Systematically explore and test user experience flows

**Triggers:** `/browser walkthrough`, `/browser ux`, "user experience"

```bash
echo "🚶 Starting UX walkthrough..."

# Take initial screenshot
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/walkthrough-start.png"

# Get all interactive elements
"$AGENT_BROWSER" --session $SESSION snapshot -i > "$ARTIFACTS_DIR/initial-elements.txt"

# Get all links on the page
LINKS=$("$AGENT_BROWSER" --session $SESSION eval "
JSON.stringify(
  Array.from(document.querySelectorAll('a[href]'))
    .map(a => ({ text: a.textContent?.trim().slice(0, 50), href: a.href }))
    .filter(l => l.href && !l.href.startsWith('javascript:'))
    .slice(0, 20)
)
")
echo "$LINKS" > "$ARTIFACTS_DIR/discovered-links.json"

# Get all forms
FORMS=$("$AGENT_BROWSER" --session $SESSION eval "
JSON.stringify(
  Array.from(document.querySelectorAll('form')).map((f, i) => ({
    index: i,
    action: f.action,
    method: f.method,
    inputs: Array.from(f.querySelectorAll('input, textarea, select'))
      .map(el => ({ type: el.type, name: el.name, placeholder: el.placeholder }))
  }))
)
")
echo "$FORMS" > "$ARTIFACTS_DIR/discovered-forms.json"

# Get navigation structure
NAV=$("$AGENT_BROWSER" --session $SESSION eval "
JSON.stringify({
  title: document.title,
  h1: Array.from(document.querySelectorAll('h1')).map(h => h.textContent?.trim()),
  nav: Array.from(document.querySelectorAll('nav a')).map(a => ({ text: a.textContent?.trim(), href: a.href })),
  buttons: Array.from(document.querySelectorAll('button')).map(b => b.textContent?.trim()).filter(Boolean).slice(0, 10)
})
")
echo "$NAV" > "$ARTIFACTS_DIR/page-structure.json"

echo ""
echo "========================================="
echo "  PAGE DISCOVERY COMPLETE"
echo "========================================="
echo ""

# Display discovered elements
echo "📄 Page: $PAGE_TITLE"
echo ""
echo "🔗 Links found:"
echo "$LINKS" | python3 -c "
import sys, json
try:
    links = json.loads(sys.stdin.read())
    for i, l in enumerate(links[:10], 1):
        print(f\"  {i}. {l['text'][:40]} -> {l['href'][:50]}\")
except: pass
" 2>/dev/null || cat "$ARTIFACTS_DIR/discovered-links.json"

echo ""
echo "📝 Forms found:"
echo "$FORMS" | python3 -c "
import sys, json
try:
    forms = json.loads(sys.stdin.read())
    for f in forms:
        print(f\"  Form {f['index']}: {f['method'].upper()} -> {f['action'][:50]}\")
        for inp in f['inputs'][:3]:
            print(f\"    - {inp['type']}: {inp['name']} ({inp.get('placeholder', 'no placeholder')})\")
except: pass
" 2>/dev/null || cat "$ARTIFACTS_DIR/discovered-forms.json"

echo ""
echo "🔘 Buttons found:"
echo "$NAV" | python3 -c "
import sys, json
try:
    nav = json.loads(sys.stdin.read())
    for b in nav.get('buttons', [])[:5]:
        print(f\"  - {b}\")
except: pass
" 2>/dev/null

# Ask user what to explore
AskUserQuestion({
  questions: [{
    question: "What would you like to explore in the UX walkthrough?",
    header: "Walkthrough Focus",
    multiSelect: true,
    options: [
      {
        label: "Test all navigation links (Recommended)",
        description: "Click each nav link, take screenshot, return"
      },
      {
        label: "Test forms",
        description: "Fill and submit forms with test data"
      },
      {
        label: "Test buttons",
        description: "Click each button and capture results"
      },
      {
        label: "Full site crawl",
        description: "Explore all discovered pages (takes longer)"
      }
    ]
  }]
})

# Based on user selection, perform walkthrough...
# Example: Test navigation links
echo "🔄 Testing navigation links..."

LINK_COUNT=$(echo "$LINKS" | python3 -c "import sys,json; print(len(json.loads(sys.stdin.read())))" 2>/dev/null || echo "0")
TESTED=0

for i in $(seq 0 $((LINK_COUNT-1 > 9 ? 9 : LINK_COUNT-1))); do
  LINK_URL=$(echo "$LINKS" | python3 -c "import sys,json; print(json.loads(sys.stdin.read())[$i]['href'])" 2>/dev/null)
  LINK_TEXT=$(echo "$LINKS" | python3 -c "import sys,json; print(json.loads(sys.stdin.read())[$i]['text'][:30])" 2>/dev/null)

  if [ -n "$LINK_URL" ]; then
    echo "  Testing: $LINK_TEXT"
    "$AGENT_BROWSER" --session $SESSION open "$LINK_URL" --headed 2>/dev/null
    sleep 1
    "$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/link-$i.png" 2>/dev/null
    TESTED=$((TESTED+1))
  fi
done

# Return to original page
"$AGENT_BROWSER" --session $SESSION open "$BROWSER_URL" --headed

# Generate walkthrough report
cat > "$ARTIFACTS_DIR/walkthrough-report.md" <<EOF
# UX Walkthrough Report

**Date:** $(date)
**URL:** $BROWSER_URL
**Page Title:** $PAGE_TITLE

## Discovery Summary

### Page Structure
$(cat "$ARTIFACTS_DIR/page-structure.json" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    print(f\"- Title: {data['title']}\")
    print(f\"- H1 headings: {len(data['h1'])}\")
    print(f\"- Navigation items: {len(data['nav'])}\")
    print(f\"- Buttons: {len(data['buttons'])}\")
except: print('See page-structure.json')
" 2>/dev/null)

### Links Discovered
- Total links: $LINK_COUNT
- Links tested: $TESTED

### Forms Discovered
$(cat "$ARTIFACTS_DIR/discovered-forms.json" | python3 -c "
import sys, json
try:
    forms = json.loads(sys.stdin.read())
    print(f\"- Total forms: {len(forms)}\")
    for f in forms:
        print(f\"- Form {f['index']}: {len(f['inputs'])} inputs\")
except: print('See discovered-forms.json')
" 2>/dev/null)

## Walkthrough Results

### Navigation Testing
$TESTED links were tested. Screenshots saved in screenshots/ directory.

### Observations
[Add observations based on walkthrough]

## Screenshots
- Start: screenshots/walkthrough-start.png
- Link tests: screenshots/link-*.png

## Artifacts
- initial-elements.txt: Interactive elements at start
- discovered-links.json: All page links
- discovered-forms.json: All forms
- page-structure.json: Page navigation structure
EOF

# Cleanup
"$AGENT_BROWSER" --session $SESSION close

echo ""
echo "========================================="
echo "  WALKTHROUGH COMPLETE"
echo "========================================="
echo ""
echo "📊 Report: $ARTIFACTS_DIR/walkthrough-report.md"
echo "📷 Screenshots: $ARTIFACTS_DIR/screenshots/"
echo ""

AskUserQuestion({
  questions: [{
    question: "Walkthrough complete. What would you like to do?",
    header: "Next Action",
    multiSelect: false,
    options: [
      {
        label: "View report (Recommended)",
        description: "Show walkthrough findings"
      },
      {
        label: "Test a specific flow",
        description: "Focus on particular user journey"
      },
      {
        label: "Run accessibility check",
        description: "Check WCAG compliance"
      },
      {
        label: "Close",
        description: "Done with walkthrough"
      }
    ]
  }]
})
```

---

## Network Mode (Request Monitoring & Mocking)

**Goal:** Monitor network requests, mock responses, test API behavior

**Triggers:** `/browser network`, `/browser requests`

```bash
echo "🌐 Starting network monitoring..."

# Set up request tracking
"$AGENT_BROWSER" --session $SESSION eval "
window.__networkRequests = [];
window.__originalFetch = window.fetch;
window.fetch = async (...args) => {
  const start = Date.now();
  try {
    const response = await window.__originalFetch(...args);
    window.__networkRequests.push({
      type: 'fetch',
      url: args[0],
      method: args[1]?.method || 'GET',
      status: response.status,
      duration: Date.now() - start
    });
    return response;
  } catch (e) {
    window.__networkRequests.push({
      type: 'fetch',
      url: args[0],
      method: args[1]?.method || 'GET',
      error: e.message,
      duration: Date.now() - start
    });
    throw e;
  }
};
'Network monitoring enabled'
"

# Take screenshot
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/network-start.png"

# Get current network state via agent-browser
REQUESTS=$("$AGENT_BROWSER" --session $SESSION network requests 2>/dev/null || echo "[]")
echo "$REQUESTS" > "$ARTIFACTS_DIR/network-requests.txt"

echo ""
echo "========================================="
echo "  NETWORK MONITORING ACTIVE"
echo "========================================="
echo ""
echo "Session: $SESSION"
echo "URL: $BROWSER_URL"
echo ""

# Ask what the user wants to do
AskUserQuestion({
  questions: [{
    question: "Network monitoring active. What would you like to do?",
    header: "Network Action",
    multiSelect: false,
    options: [
      {
        label: "View all requests (Recommended)",
        description: "Show captured network traffic"
      },
      {
        label: "Filter API requests",
        description: "Show only API/XHR calls"
      },
      {
        label: "Mock a response",
        description: "Intercept and modify a request"
      },
      {
        label: "Test offline mode",
        description: "Simulate network failure"
      }
    ]
  }]
})

# Example: View requests
echo "📡 Captured requests:"
"$AGENT_BROWSER" --session $SESSION network requests 2>/dev/null | head -30

# Example: Filter API calls
echo ""
echo "🔌 API calls:"
"$AGENT_BROWSER" --session $SESSION network requests --filter api 2>/dev/null | head -20

# Get tracked fetch requests
FETCH_REQUESTS=$("$AGENT_BROWSER" --session $SESSION eval "JSON.stringify(window.__networkRequests || [])")
echo "$FETCH_REQUESTS" > "$ARTIFACTS_DIR/fetch-requests.json"

# Generate network report
cat > "$ARTIFACTS_DIR/network-report.md" <<EOF
# Network Analysis Report

**Date:** $(date)
**URL:** $BROWSER_URL
**Page Title:** $PAGE_TITLE

## Request Summary

### Captured Requests
$(cat "$ARTIFACTS_DIR/network-requests.txt" | head -20)

### Fetch Requests Tracked
$(echo "$FETCH_REQUESTS" | python3 -c "
import sys, json
try:
    reqs = json.loads(sys.stdin.read())
    if not reqs:
        print('No fetch requests captured')
    else:
        for r in reqs[:10]:
            status = r.get('status', r.get('error', 'unknown'))
            print(f\"- {r['method']} {r['url'][:60]} -> {status} ({r['duration']}ms)\")
except: print('See fetch-requests.json')
" 2>/dev/null)

## Network Patterns

### By Type
- Fetch/XHR: Check fetch-requests.json
- Static assets: Images, CSS, JS

### Performance
- Slow requests (>500ms): [Identified from data]
- Failed requests: [Identified from data]

## Artifacts
- network-requests.txt: All captured requests
- fetch-requests.json: Tracked fetch calls
- screenshots/network-start.png: Initial state

## Recommendations
- Monitor for slow API calls
- Check for failed requests
- Verify error handling
EOF

# Keep session open for more network operations
echo ""
echo "📊 Report: $ARTIFACTS_DIR/network-report.md"
echo ""
echo "Session still active for more operations."
echo ""

AskUserQuestion({
  questions: [{
    question: "Network report generated. What next?",
    header: "Continue",
    multiSelect: false,
    options: [
      {
        label: "Keep monitoring",
        description: "Leave session open for more testing"
      },
      {
        label: "Mock specific endpoint",
        description: "Intercept and modify a response"
      },
      {
        label: "Test error handling",
        description: "Simulate various failure modes"
      },
      {
        label: "Close session",
        description: "Done with network testing"
      }
    ]
  }]
})

# If closing:
# "$AGENT_BROWSER" --session $SESSION close
```

---

## Console Mode (Console Logs & Errors)

**Goal:** Capture and display console.log, console.error, and page errors

**Triggers:** `/browser console`, `/browser errors`, "js errors"

```bash
echo "📋 Starting console capture..."

# Take screenshot
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/console-capture.png"

# Get console messages
CONSOLE_OUTPUT=$("$AGENT_BROWSER" --session $SESSION console 2>/dev/null)
echo "$CONSOLE_OUTPUT" > "$ARTIFACTS_DIR/console.log"

# Get page errors
ERROR_OUTPUT=$("$AGENT_BROWSER" --session $SESSION errors 2>/dev/null)
echo "$ERROR_OUTPUT" > "$ARTIFACTS_DIR/errors.log"

# Clear and re-capture for fresh logs (optional)
# "$AGENT_BROWSER" --session $SESSION console --clear
# "$AGENT_BROWSER" --session $SESSION errors --clear

# Get additional JavaScript error information
JS_ERRORS=$("$AGENT_BROWSER" --session $SESSION eval "
(() => {
  const errorData = {
    windowErrors: window.__pageErrors || [],
    consoleErrors: [],
    unhandledRejections: []
  };

  // Check for any logged errors
  if (typeof console._errors !== 'undefined') {
    errorData.consoleErrors = console._errors;
  }

  return JSON.stringify(errorData, null, 2);
})()
")
echo "$JS_ERRORS" > "$ARTIFACTS_DIR/js-errors.json"

# Generate console report
cat > "$ARTIFACTS_DIR/console-report.md" <<EOF
# Console Capture Report

**Date:** $(date)
**URL:** $BROWSER_URL
**Page Title:** $PAGE_TITLE

## Console Messages (console.log)

\`\`\`
$(cat "$ARTIFACTS_DIR/console.log")
\`\`\`

## Page Errors

\`\`\`
$(cat "$ARTIFACTS_DIR/errors.log")
\`\`\`

## JavaScript Errors

\`\`\`json
$(cat "$ARTIFACTS_DIR/js-errors.json")
\`\`\`

## Summary

- Console messages captured: $(wc -l < "$ARTIFACTS_DIR/console.log" 2>/dev/null || echo "0") lines
- Errors captured: $(wc -l < "$ARTIFACTS_DIR/errors.log" 2>/dev/null || echo "0") lines

## Artifacts
- console.log: Raw console output
- errors.log: Page errors
- js-errors.json: Structured JavaScript errors
- screenshots/console-capture.png: Page screenshot
EOF

echo ""
echo "========================================="
echo "  CONSOLE CAPTURE COMPLETE"
echo "========================================="
echo ""

# Display console output
echo "📋 Console Messages:"
head -30 "$ARTIFACTS_DIR/console.log"
echo ""
echo "❌ Errors:"
head -20 "$ARTIFACTS_DIR/errors.log"
echo ""
echo "📁 Report: $ARTIFACTS_DIR/console-report.md"

# Cleanup
"$AGENT_BROWSER" --session $SESSION close

AskUserQuestion({
  questions: [{
    question: "Console capture complete. What would you like to do?",
    header: "Next Action",
    multiSelect: false,
    options: [
      {
        label: "Keep monitoring (Recommended)",
        description: "Re-open browser and watch for new messages"
      },
      {
        label: "View full report",
        description: "Show complete console capture"
      },
      {
        label: "Clear and retry",
        description: "Clear console and capture fresh logs"
      },
      {
        label: "Close",
        description: "Done with console capture"
      }
    ]
  }]
})
```

---

## Trace Mode (Performance Tracing & Video Recording)

**Goal:** Record traces and videos for debugging and performance analysis

**Triggers:** `/browser trace`, `/browser record`, `/browser video`

```bash
echo "🎬 Starting trace/recording mode..."

# Ask what type of capture
AskUserQuestion({
  questions: [{
    question: "What would you like to capture?",
    header: "Capture Type",
    multiSelect: false,
    options: [
      {
        label: "Performance trace (Recommended)",
        description: "Record Playwright trace for debugging"
      },
      {
        label: "Video recording",
        description: "Record .webm video of browser session"
      },
      {
        label: "Both",
        description: "Trace and video together"
      }
    ]
  }]
})

# Based on selection, configure capture type
CAPTURE_TYPE="trace"  # or "video" or "both"

if [[ "$CAPTURE_TYPE" == "trace" || "$CAPTURE_TYPE" == "both" ]]; then
  echo "📊 Starting performance trace..."
  "$AGENT_BROWSER" --session $SESSION trace start
  TRACE_ACTIVE=true
fi

if [[ "$CAPTURE_TYPE" == "video" || "$CAPTURE_TYPE" == "both" ]]; then
  echo "🎥 Starting video recording..."
  VIDEO_FILE="$ARTIFACTS_DIR/recording-$(date +%Y%m%d-%H%M%S).webm"
  "$AGENT_BROWSER" --session $SESSION record start "$VIDEO_FILE"
  VIDEO_ACTIVE=true
fi

# Take initial screenshot
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/trace-start.png"

echo ""
echo "========================================="
echo "  RECORDING ACTIVE"
echo "========================================="
echo ""
echo "Session: $SESSION"
echo "URL: $BROWSER_URL"
if [ "$TRACE_ACTIVE" = true ]; then
  echo "📊 Trace: RECORDING"
fi
if [ "$VIDEO_ACTIVE" = true ]; then
  echo "🎥 Video: $VIDEO_FILE"
fi
echo ""
echo "Perform your actions, then stop recording."
echo ""

# Ask user when to stop
AskUserQuestion({
  questions: [{
    question: "Recording active. When ready, choose an action:",
    header: "Recording",
    multiSelect: false,
    options: [
      {
        label: "Stop and save",
        description: "Stop recording and save files"
      },
      {
        label: "Take screenshot",
        description: "Capture current state while recording"
      },
      {
        label: "Navigate to URL",
        description: "Go to a different page while recording"
      },
      {
        label: "Cancel recording",
        description: "Discard recording"
      }
    ]
  }]
})

# Stop recording based on user selection
if [[ "$TRACE_ACTIVE" == "true" ]]; then
  TRACE_FILE="$ARTIFACTS_DIR/trace-$(date +%Y%m%d-%H%M%S).zip"
  "$AGENT_BROWSER" --session $SESSION trace stop "$TRACE_FILE"
  echo "✅ Trace saved: $TRACE_FILE"
fi

if [[ "$VIDEO_ACTIVE" == "true" ]]; then
  "$AGENT_BROWSER" --session $SESSION record stop
  echo "✅ Video saved: $VIDEO_FILE"
fi

# Take final screenshot
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/trace-end.png"

# Generate trace report
cat > "$ARTIFACTS_DIR/trace-report.md" <<EOF
# Trace/Recording Report

**Date:** $(date)
**URL:** $BROWSER_URL
**Page Title:** $PAGE_TITLE

## Captured Files

$(if [ -n "$TRACE_FILE" ]; then echo "### Performance Trace"; echo "- File: $TRACE_FILE"; echo "- Open with: npx playwright show-trace $TRACE_FILE"; fi)

$(if [ -n "$VIDEO_FILE" ]; then echo "### Video Recording"; echo "- File: $VIDEO_FILE"; echo "- Duration: [check file properties]"; fi)

## Screenshots
- Start: screenshots/trace-start.png
- End: screenshots/trace-end.png

## How to View Trace

\`\`\`bash
# Install Playwright if needed
npm install -g playwright

# View trace in browser
npx playwright show-trace $TRACE_FILE
\`\`\`

## Artifacts Location
$ARTIFACTS_DIR
EOF

# Cleanup
"$AGENT_BROWSER" --session $SESSION close

echo ""
echo "========================================="
echo "  RECORDING COMPLETE"
echo "========================================="
echo ""
echo "📁 Artifacts: $ARTIFACTS_DIR"
if [ -n "$TRACE_FILE" ]; then
  echo "📊 Trace: $TRACE_FILE"
  echo "   View with: npx playwright show-trace $TRACE_FILE"
fi
if [ -n "$VIDEO_FILE" ]; then
  echo "🎥 Video: $VIDEO_FILE"
fi
```

---

## Design Mode (Visual Debugging & CSS Analysis)

**Goal:** Check for style inconsistencies, spacing issues, overlap detection, and design token violations

**Triggers:** `/browser design`, `/browser css`, "visual debug", "spacing issues"

```bash
echo "🎨 Starting visual design analysis..."

# Take full-page screenshot
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/design-full.png" --full

# Inject and run comprehensive design analysis script
DESIGN_ANALYSIS=$("$AGENT_BROWSER" --session $SESSION eval "
(() => {
  const issues = [];
  const stats = {
    totalElements: 0,
    buttons: [],
    inputs: [],
    headings: [],
    colors: new Set(),
    fontFamilies: new Set(),
    fontSizes: new Set(),
    spacings: new Set()
  };

  // Collect all elements
  const allElements = document.querySelectorAll('*');
  stats.totalElements = allElements.length;

  // Analyze buttons for consistency
  const buttons = document.querySelectorAll('button, [role=button], .btn, input[type=submit]');
  const buttonStyles = [];
  buttons.forEach((btn, i) => {
    if (i > 20) return;
    const style = getComputedStyle(btn);
    buttonStyles.push({
      text: btn.textContent?.trim().slice(0, 30),
      padding: style.padding,
      fontSize: style.fontSize,
      fontFamily: style.fontFamily.split(',')[0].trim(),
      backgroundColor: style.backgroundColor,
      borderRadius: style.borderRadius
    });
    stats.fontSizes.add(style.fontSize);
    stats.fontFamilies.add(style.fontFamily.split(',')[0].trim());
  });
  stats.buttons = buttonStyles;

  // Check for padding inconsistencies
  const paddings = [...new Set(buttonStyles.map(b => b.padding))];
  if (paddings.length > 2) {
    issues.push({
      type: 'inconsistent-button-padding',
      severity: 'warning',
      message: 'Buttons have ' + paddings.length + ' different padding values',
      variants: paddings
    });
  }

  // Check for font inconsistencies in buttons
  const btnFonts = [...new Set(buttonStyles.map(b => b.fontFamily))];
  if (btnFonts.length > 1) {
    issues.push({
      type: 'inconsistent-button-fonts',
      severity: 'warning',
      message: 'Buttons use ' + btnFonts.length + ' different font families',
      variants: btnFonts
    });
  }

  // Analyze headings
  const headings = document.querySelectorAll('h1, h2, h3, h4, h5, h6');
  const headingStyles = [];
  headings.forEach((h, i) => {
    if (i > 15) return;
    const style = getComputedStyle(h);
    headingStyles.push({
      tag: h.tagName,
      text: h.textContent?.trim().slice(0, 40),
      fontSize: style.fontSize,
      fontWeight: style.fontWeight,
      lineHeight: style.lineHeight,
      marginBottom: style.marginBottom
    });
  });
  stats.headings = headingStyles;

  // Check heading hierarchy
  let lastLevel = 0;
  headings.forEach(h => {
    const level = parseInt(h.tagName[1]);
    if (level > lastLevel + 1 && lastLevel > 0) {
      issues.push({
        type: 'heading-hierarchy-skip',
        severity: 'warning',
        message: 'Heading skips from h' + lastLevel + ' to h' + level,
        element: h.textContent?.trim().slice(0, 30)
      });
    }
    lastLevel = level;
  });

  // Analyze inputs
  const inputs = document.querySelectorAll('input, textarea, select');
  const inputStyles = [];
  inputs.forEach((inp, i) => {
    if (i > 15) return;
    const style = getComputedStyle(inp);
    inputStyles.push({
      type: inp.type || inp.tagName.toLowerCase(),
      padding: style.padding,
      border: style.border,
      borderRadius: style.borderRadius,
      fontSize: style.fontSize
    });
  });
  stats.inputs = inputStyles;

  // Check input consistency
  const inputPaddings = [...new Set(inputStyles.map(i => i.padding))];
  if (inputPaddings.length > 2) {
    issues.push({
      type: 'inconsistent-input-padding',
      severity: 'warning',
      message: 'Inputs have ' + inputPaddings.length + ' different padding values',
      variants: inputPaddings
    });
  }

  // Collect all unique colors
  allElements.forEach((el, i) => {
    if (i > 500) return;
    const style = getComputedStyle(el);
    if (style.color && style.color !== 'rgba(0, 0, 0, 0)') {
      stats.colors.add(style.color);
    }
    if (style.backgroundColor && style.backgroundColor !== 'rgba(0, 0, 0, 0)') {
      stats.colors.add(style.backgroundColor);
    }
  });

  // Check for too many colors (design token violation)
  if (stats.colors.size > 15) {
    issues.push({
      type: 'too-many-colors',
      severity: 'info',
      message: 'Page uses ' + stats.colors.size + ' unique colors (consider using design tokens)',
      count: stats.colors.size
    });
  }

  // Check for overlapping elements
  const overlaps = [];
  const positioned = document.querySelectorAll('[style*=\"position\"], .absolute, .fixed, .relative');
  const positionedArray = Array.from(positioned).slice(0, 20);
  for (let i = 0; i < positionedArray.length; i++) {
    for (let j = i + 1; j < positionedArray.length; j++) {
      const r1 = positionedArray[i].getBoundingClientRect();
      const r2 = positionedArray[j].getBoundingClientRect();
      if (!(r1.right < r2.left || r1.left > r2.right ||
            r1.bottom < r2.top || r1.top > r2.bottom)) {
        // Check if they're actually overlapping significantly
        const overlapArea = Math.max(0, Math.min(r1.right, r2.right) - Math.max(r1.left, r2.left)) *
                          Math.max(0, Math.min(r1.bottom, r2.bottom) - Math.max(r1.top, r2.top));
        if (overlapArea > 100) { // Only flag significant overlaps
          overlaps.push({
            element1: positionedArray[i].tagName + '.' + (positionedArray[i].className || '').split(' ')[0],
            element2: positionedArray[j].tagName + '.' + (positionedArray[j].className || '').split(' ')[0]
          });
        }
      }
    }
  }
  if (overlaps.length > 0) {
    issues.push({
      type: 'element-overlap',
      severity: 'warning',
      message: overlaps.length + ' potential element overlaps detected',
      overlaps: overlaps.slice(0, 5)
    });
  }

  // Check z-index stacking
  const zIndexes = new Set();
  allElements.forEach((el, i) => {
    if (i > 200) return;
    const z = getComputedStyle(el).zIndex;
    if (z !== 'auto' && parseInt(z) > 0) {
      zIndexes.add(parseInt(z));
    }
  });
  if (zIndexes.size > 10) {
    issues.push({
      type: 'z-index-chaos',
      severity: 'info',
      message: 'Page uses ' + zIndexes.size + ' different z-index values (may indicate stacking context issues)',
      values: Array.from(zIndexes).sort((a,b) => a-b)
    });
  }

  return JSON.stringify({
    issues: issues,
    stats: {
      totalElements: stats.totalElements,
      buttonCount: stats.buttons.length,
      inputCount: stats.inputs.length,
      headingCount: stats.headings.length,
      uniqueColors: stats.colors.size,
      uniqueFontFamilies: stats.fontFamilies.size,
      uniqueFontSizes: stats.fontSizes.size
    },
    details: {
      buttons: stats.buttons,
      headings: stats.headings,
      inputs: stats.inputs,
      colors: Array.from(stats.colors).slice(0, 20),
      fontFamilies: Array.from(stats.fontFamilies),
      fontSizes: Array.from(stats.fontSizes)
    }
  }, null, 2);
})()
")

echo "$DESIGN_ANALYSIS" > "$ARTIFACTS_DIR/design-analysis.json"

# Capture computed styles for key elements
"$AGENT_BROWSER" --session $SESSION snapshot -i > "$ARTIFACTS_DIR/interactive-elements.txt"

# Get console for any CSS warnings
"$AGENT_BROWSER" --session $SESSION console > "$ARTIFACTS_DIR/console.log" 2>/dev/null || true
"$AGENT_BROWSER" --session $SESSION errors > "$ARTIFACTS_DIR/errors.log" 2>/dev/null || true

# Generate design report
cat > "$ARTIFACTS_DIR/design-report.md" <<EOF
# Visual Design Analysis Report

**Date:** $(date)
**URL:** $BROWSER_URL
**Page Title:** $PAGE_TITLE

## Quick Summary

$(echo "$DESIGN_ANALYSIS" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    stats = data.get('stats', {})
    issues = data.get('issues', [])

    print(f\"- 🔢 Total Elements: {stats.get('totalElements', 'N/A')}\")
    print(f\"- 🔘 Buttons: {stats.get('buttonCount', 'N/A')}\")
    print(f\"- 📝 Inputs: {stats.get('inputCount', 'N/A')}\")
    print(f\"- 📰 Headings: {stats.get('headingCount', 'N/A')}\")
    print(f\"- 🎨 Unique Colors: {stats.get('uniqueColors', 'N/A')}\")
    print(f\"- 🔤 Font Families: {stats.get('uniqueFontFamilies', 'N/A')}\")
    print(f\"- 📏 Font Sizes: {stats.get('uniqueFontSizes', 'N/A')}\")
    print()
    print(f\"**Issues Found: {len(issues)}**\")
except: print('Could not parse stats')
" 2>/dev/null || echo "See design-analysis.json")

## Issues Found

$(echo "$DESIGN_ANALYSIS" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    issues = data.get('issues', [])
    if not issues:
        print('✅ **No significant design issues detected!**')
    else:
        severity_emoji = {'error': '🔴', 'warning': '🟡', 'info': '🔵'}
        for issue in issues:
            emoji = severity_emoji.get(issue.get('severity', 'info'), '⚪')
            print(f\"{emoji} **{issue.get('type', 'unknown')}** ({issue.get('severity', 'info')})\")
            print(f\"   {issue.get('message', '')}\")
            if 'variants' in issue:
                print(f\"   Variants: {', '.join(str(v) for v in issue['variants'][:5])}\")
            if 'overlaps' in issue:
                for o in issue['overlaps'][:3]:
                    print(f\"   - {o.get('element1', '')} ↔ {o.get('element2', '')}\")
            print()
except: print('See design-analysis.json for details')
" 2>/dev/null || echo "See design-analysis.json")

## Button Consistency

$(echo "$DESIGN_ANALYSIS" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    buttons = data.get('details', {}).get('buttons', [])
    if buttons:
        print('| Button Text | Padding | Font Size | Background |')
        print('|-------------|---------|-----------|------------|')
        for b in buttons[:10]:
            print(f\"| {b.get('text', 'N/A')[:20]} | {b.get('padding', 'N/A')} | {b.get('fontSize', 'N/A')} | {b.get('backgroundColor', 'N/A')[:20]} |\")
    else:
        print('No buttons found')
except: print('See design-analysis.json')
" 2>/dev/null || echo "See design-analysis.json")

## Heading Hierarchy

$(echo "$DESIGN_ANALYSIS" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    headings = data.get('details', {}).get('headings', [])
    if headings:
        for h in headings[:10]:
            print(f\"- **{h.get('tag', '')}**: \\\"{h.get('text', '')[:30]}\\\" - {h.get('fontSize', '')} / {h.get('fontWeight', '')}\")
    else:
        print('No headings found')
except: print('See design-analysis.json')
" 2>/dev/null || echo "See design-analysis.json")

## Color Palette Used

$(echo "$DESIGN_ANALYSIS" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    colors = data.get('details', {}).get('colors', [])
    if colors:
        for c in colors[:15]:
            print(f\"- \`{c}\`\")
    else:
        print('No colors captured')
except: print('See design-analysis.json')
" 2>/dev/null || echo "See design-analysis.json")

## Font Stack

$(echo "$DESIGN_ANALYSIS" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    fonts = data.get('details', {}).get('fontFamilies', [])
    if fonts:
        for f in fonts:
            print(f\"- {f}\")
    else:
        print('No fonts captured')
except: print('See design-analysis.json')
" 2>/dev/null || echo "See design-analysis.json")

## Recommendations

Based on the analysis:

1. **Consistency**: Ensure all similar elements (buttons, inputs) use the same padding, fonts, and colors
2. **Design Tokens**: Consider implementing a design token system if using >10 colors
3. **Heading Hierarchy**: Maintain proper h1 → h2 → h3 hierarchy without skipping levels
4. **Z-Index Management**: Use a z-index scale (e.g., 10, 20, 30...) instead of arbitrary values
5. **Overlap Check**: Verify any detected overlaps are intentional

## Screenshots

- Full page: screenshots/design-full.png

## Artifacts

- design-analysis.json: Complete analysis data
- interactive-elements.txt: All interactive elements
- console.log: Browser console output
- errors.log: Any page errors
EOF

# Cleanup
"$AGENT_BROWSER" --session $SESSION close

echo ""
echo "========================================="
echo "  DESIGN ANALYSIS COMPLETE"
echo "========================================="
echo ""

# Show summary
echo "$DESIGN_ANALYSIS" | python3 -c "
import sys, json
try:
    data = json.loads(sys.stdin.read())
    issues = data.get('issues', [])
    stats = data.get('stats', {})
    print(f\"📊 Elements analyzed: {stats.get('totalElements', 'N/A')}\")
    print(f\"🔴 Issues found: {len(issues)}\")
    for issue in issues[:5]:
        emoji = {'error': '🔴', 'warning': '🟡', 'info': '🔵'}.get(issue.get('severity', 'info'), '⚪')
        print(f\"   {emoji} {issue.get('type', '')}: {issue.get('message', '')[:60]}\")
except: pass
" 2>/dev/null

echo ""
echo "📁 Report: $ARTIFACTS_DIR/design-report.md"
echo ""

AskUserQuestion({
  questions: [{
    question: "Design analysis complete. What would you like to do?",
    header: "Next Action",
    multiSelect: false,
    options: [
      {
        label: "View full report (Recommended)",
        description: "Show detailed design analysis"
      },
      {
        label: "Run accessibility check",
        description: "Check WCAG compliance"
      },
      {
        label: "Compare to baseline",
        description: "Visual regression test"
      },
      {
        label: "Close",
        description: "Done with design analysis"
      }
    ]
  }]
})
```

---

## Stealth Mode (Anti-Detection Browsing)

**Goal:** Browse websites with anti-bot detection measures (Cloudflare, DataDome, etc.)

**Triggers:** `/browser stealth`, `/browser cloudflare`, "bot detection"

**Note:** This mode uses two approaches:

1. **Basic stealth** (playwright-stealth): Masks WebDriver flag, modifies navigator properties
2. **Advanced stealth** (SeleniumBase UC Mode): Bypasses Cloudflare, reCAPTCHA, advanced fingerprinting

```bash
echo "🕵️ Starting stealth mode..."

# Check if user wants basic or advanced stealth
AskUserQuestion({
  questions: [{
    question: "Which stealth level do you need?",
    header: "Stealth Level",
    multiSelect: false,
    options: [
      {
        label: "Basic stealth (Recommended)",
        description: "Masks WebDriver, modifies navigator - works for most sites"
      },
      {
        label: "Advanced stealth (SeleniumBase UC)",
        description: "Cloudflare/DataDome bypass - requires Python + SeleniumBase"
      },
      {
        label: "Test detection first",
        description: "Check current detection status before applying stealth"
      }
    ]
  }]
})

STEALTH_LEVEL="basic"  # or "advanced"

# Test current detection status
echo "🔍 Testing bot detection status..."
"$AGENT_BROWSER" --session $SESSION open "https://bot.sannysoft.com" --headed 2>/dev/null || "$AGENT_BROWSER" --session $SESSION open "$BROWSER_URL" --headed
"$AGENT_BROWSER" --session $SESSION set viewport $VIEWPORT_W $VIEWPORT_H 2>/dev/null
sleep 3
"$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/detection-test.png"

# Check WebDriver flag
WEBDRIVER_STATUS=$("$AGENT_BROWSER" --session $SESSION eval "navigator.webdriver")
echo "WebDriver flag: $WEBDRIVER_STATUS"

if [[ "$STEALTH_LEVEL" == "basic" ]]; then
  echo "🛡️ Applying basic stealth measures..."

  # Apply stealth modifications via eval
  "$AGENT_BROWSER" --session $SESSION eval "
  (() => {
    // Remove webdriver flag
    Object.defineProperty(navigator, 'webdriver', {
      get: () => undefined
    });

    // Mock plugins
    Object.defineProperty(navigator, 'plugins', {
      get: () => [
        { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer' },
        { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
        { name: 'Native Client', filename: 'internal-nacl-plugin' }
      ]
    });

    // Mock languages
    Object.defineProperty(navigator, 'languages', {
      get: () => ['en-US', 'en']
    });

    // Mock permissions
    const originalQuery = window.navigator.permissions?.query;
    if (originalQuery) {
      window.navigator.permissions.query = (parameters) => {
        if (parameters.name === 'notifications') {
          return Promise.resolve({ state: 'denied' });
        }
        return originalQuery(parameters);
      };
    }

    // Mock chrome runtime
    window.chrome = {
      runtime: {},
      loadTimes: function() {},
      csi: function() {},
      app: {}
    };

    return 'Stealth modifications applied';
  })()
  "

  # Verify stealth was applied
  WEBDRIVER_AFTER=$("$AGENT_BROWSER" --session $SESSION eval "navigator.webdriver")
  echo "WebDriver flag after stealth: $WEBDRIVER_AFTER"

  # Take screenshot after stealth
  "$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/after-stealth.png"

  # Navigate to target URL
  if [[ "$BROWSER_URL" != *"bot.sannysoft.com"* ]]; then
    "$AGENT_BROWSER" --session $SESSION open "$BROWSER_URL" --headed
    sleep 2
    "$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/target-page.png"
  fi

elif [[ "$STEALTH_LEVEL" == "advanced" ]]; then
  echo "🚀 Advanced stealth requires SeleniumBase UC Mode"
  echo ""
  echo "Checking SeleniumBase installation..."

  # Check if SeleniumBase is installed
  if python3 -c "import seleniumbase" 2>/dev/null; then
    echo "✅ SeleniumBase is installed"

    # Create and run SeleniumBase script
    STEALTH_SCRIPT="$ARTIFACTS_DIR/stealth_browser.py"
    cat > "$STEALTH_SCRIPT" <<'PYEOF'
#!/usr/bin/env python3
from seleniumbase import Driver
import sys
import time
import json

url = sys.argv[1] if len(sys.argv) > 1 else "https://bot.sannysoft.com"
screenshot_path = sys.argv[2] if len(sys.argv) > 2 else "screenshot.png"

print(f"🚀 Opening {url} with UC Mode...")
driver = Driver(uc=True, headless=False)

try:
    driver.get(url)
    time.sleep(3)

    # Check for Cloudflare challenge
    if "challenge" in driver.page_source.lower() or "cf-" in driver.page_source:
        print("⚠️  Cloudflare challenge detected, attempting bypass...")
        driver.uc_gui_click_captcha()
        time.sleep(5)

    # Take screenshot
    driver.save_screenshot(screenshot_path)
    print(f"📸 Screenshot saved: {screenshot_path}")

    # Get page info
    result = {
        "url": driver.current_url,
        "title": driver.title,
        "success": True
    }
    print(json.dumps(result))

finally:
    input("Press Enter to close browser...")
    driver.quit()
PYEOF

    echo ""
    echo "Running SeleniumBase UC Mode..."
    python3 "$STEALTH_SCRIPT" "$BROWSER_URL" "$ARTIFACTS_DIR/screenshots/uc-mode.png"

  else
    echo "❌ SeleniumBase not installed"
    echo ""
    echo "To install SeleniumBase UC Mode:"
    echo "  pip install seleniumbase"
    echo ""
    echo "Or use the basic stealth mode instead."

    AskUserQuestion({
      questions: [{
        question: "SeleniumBase not installed. What would you like to do?",
        header: "Missing Dependency",
        multiSelect: false,
        options: [
          {
            label: "Install SeleniumBase",
            description: "Run: pip install seleniumbase"
          },
          {
            label: "Use basic stealth instead",
            description: "Apply JavaScript-based stealth measures"
          },
          {
            label: "Cancel",
            description: "Exit stealth mode"
          }
        ]
      }]
    })
  fi
fi

# Generate stealth report
cat > "$ARTIFACTS_DIR/stealth-report.md" <<EOF
# Stealth Mode Report

**Date:** $(date)
**URL:** $BROWSER_URL
**Stealth Level:** $STEALTH_LEVEL

## Detection Status

### Before Stealth
- WebDriver flag: $WEBDRIVER_STATUS
- Screenshot: screenshots/detection-test.png

### After Stealth
- WebDriver flag: $WEBDRIVER_AFTER
- Screenshot: screenshots/after-stealth.png

## Stealth Measures Applied

### Basic Stealth (JavaScript)
- ✅ WebDriver flag removed
- ✅ Plugins array mocked
- ✅ Languages set to en-US
- ✅ Chrome runtime mocked
- ✅ Permissions API patched

### Advanced Stealth (SeleniumBase UC Mode)
$(if [[ "$STEALTH_LEVEL" == "advanced" ]]; then
echo "- ✅ Undetected ChromeDriver"
echo "- ✅ Cloudflare bypass"
echo "- ✅ CAPTCHA auto-click"
echo "- ✅ Advanced fingerprint masking"
else
echo "- ❌ Not used (basic mode selected)"
fi)

## Test Sites

Use these sites to verify stealth:
- https://bot.sannysoft.com - Comprehensive bot detection test
- https://arh.antoinevastel.com/bots/areyouheadless - Headless detection
- https://infosimples.github.io/detect-headless/ - Headless detection

## Artifacts
- screenshots/detection-test.png: Initial detection test
- screenshots/after-stealth.png: After stealth applied
- screenshots/target-page.png: Target site screenshot
EOF

# Cleanup
"$AGENT_BROWSER" --session $SESSION close

echo ""
echo "========================================="
echo "  STEALTH MODE COMPLETE"
echo "========================================="
echo ""
echo "📁 Report: $ARTIFACTS_DIR/stealth-report.md"
echo ""

AskUserQuestion({
  questions: [{
    question: "Stealth session complete. What would you like to do?",
    header: "Next Action",
    multiSelect: false,
    options: [
      {
        label: "Test another site",
        description: "Open a different URL with stealth"
      },
      {
        label: "View detection results",
        description: "Check bot detection test results"
      },
      {
        label: "Upgrade to UC Mode",
        description: "Use SeleniumBase for stronger stealth"
      },
      {
        label: "Close",
        description: "Done with stealth mode"
      }
    ]
  }]
})
```

---

## Regression Mode (Coming Soon)

**Goal:** Compare against baseline

```bash
echo "⚠️  Regression mode requires baseline artifacts"
echo "This feature is coming soon."

# Ask user what to do instead
AskUserQuestion({
  questions: [{
    question: "Regression mode not yet implemented. What should I do instead?",
    header: "Alternative",
    multiSelect: false,
    options: [
      {
        label: "Run validation",
        description: "Create new baseline"
      },
      {
        label: "Take snapshot",
        description: "Quick page structure"
      },
      {
        label: "Abort",
        description: "Cancel"
      }
    ]
  }]
})
```

---

# ERROR HANDLING

## Error: No URL Provided or Detected

```bash
if [ -z "$BROWSER_URL" ]; then
  echo "⚠️  No server detected on common ports"

  AskUserQuestion({
    questions: [{
      question: "No server detected. Which URL should I use?",
      header: "Server URL",
      multiSelect: false,
      options: [
        { label: "http://localhost:8443", description: "Project default" },
        { label: "http://localhost:3000", description: "React/Next.js default" },
        { label: "http://localhost:5173", description: "Vite default" },
        { label: "http://localhost:8000", description: "Python default" }
      ]
    }]
  })

  # Use selected URL and retry
fi
```

## Error: Browser Failed to Open

```bash
if [ -z "$PAGE_TITLE" ]; then
  echo "❌ Browser failed to open"
  echo ""
  echo "Possible causes:"
  echo "  1. agent-browser not installed: npm install -g agent-browser"
  echo "  2. URL not accessible: $BROWSER_URL"
  echo "  3. Server not running"
  echo ""

  AskUserQuestion({
    questions: [{
      question: "Browser failed to open. What should I do?",
      header: "Error",
      multiSelect: false,
      options: [
        {
          label: "Try headed mode",
          description: "See what's happening"
        },
        {
          label: "Try different URL",
          description: "Change target URL"
        },
        {
          label: "Check installation",
          description: "Verify agent-browser installed"
        },
        {
          label: "Abort",
          description: "Cancel validation"
        }
      ]
    }]
  })

  # Cleanup
  "$AGENT_BROWSER" --session $SESSION close 2>/dev/null
  exit 1
fi
```

## Error: Page Load Timeout

```bash
# If page doesn't load in 30 seconds
if ! timeout 30s bash -c "while ! $AGENT_BROWSER --session $SESSION get title >/dev/null 2>&1; do sleep 1; done" 2>/dev/null; then
  echo "⚠️  Page load timeout after 30 seconds"

  # Take screenshot of current state
  "$AGENT_BROWSER" --session $SESSION screenshot "$ARTIFACTS_DIR/screenshots/timeout-state.png" 2>/dev/null

  echo "Screenshot saved: timeout-state.png"

  AskUserQuestion({
    questions: [{
      question: "Page taking too long to load. What should I do?",
      header: "Timeout",
      multiSelect: false,
      options: [
        {
          label: "Continue anyway",
          description: "Try to proceed with validation"
        },
        {
          label: "Retry",
          description: "Reload the page"
        },
        {
          label: "Abort",
          description: "Cancel validation"
        }
      ]
    }]
  })
fi
```

---

# TECHNICAL REFERENCE

## Agent Browser Binary

**Windows path (direct executable):**

```bash
AGENT_BROWSER="%USERPROFILE%/AppData/Roaming/npm/node_modules/agent-browser/bin/agent-browser-win32-x64.exe"
```

**⚠️ Do NOT use wrapper:** `~/bin/agent-browser` suppresses all output

## Session Management

```bash
# Generate unique session ID
SESSION="browser-$(date +%s)"

# ALL commands need --session
$AGENT_BROWSER --session $SESSION <command>

# List active sessions
$AGENT_BROWSER session list

# Close session (ALWAYS do this at end)
$AGENT_BROWSER --session $SESSION close
```

## Core Commands (All Require --session)

### Launch & Navigation

```bash
$AGENT_BROWSER --session $SESSION open <url> [--headed]
$AGENT_BROWSER --session $SESSION back
$AGENT_BROWSER --session $SESSION reload
$AGENT_BROWSER --session $SESSION close
```

### Analysis

```bash
$AGENT_BROWSER --session $SESSION snapshot -i      # Interactive elements with @refs
$AGENT_BROWSER --session $SESSION snapshot         # Full accessibility tree
$AGENT_BROWSER --session $SESSION get title
$AGENT_BROWSER --session $SESSION get url
```

### Interaction

```bash
$AGENT_BROWSER --session $SESSION click @eN
$AGENT_BROWSER --session $SESSION fill @eN "text"
$AGENT_BROWSER --session $SESSION press Enter
$AGENT_BROWSER --session $SESSION hover @eN
```

### Validation

```bash
$AGENT_BROWSER --session $SESSION screenshot path.png
$AGENT_BROWSER --session $SESSION wait --load networkidle
$AGENT_BROWSER --session $SESSION wait --text "foo"
$AGENT_BROWSER --session $SESSION eval "javascript code"
```

## @refs System

**Pattern:**

```bash
# 1. Take snapshot to get @refs
$AGENT_BROWSER --session $SESSION snapshot -i
# Output: button "Submit" [ref=e1], textbox "Email" [ref=e2]

# 2. Use @refs for interaction
$AGENT_BROWSER --session $SESSION fill @e2 "test@example.com"
$AGENT_BROWSER --session $SESSION click @e1

# 3. Wait for changes
$AGENT_BROWSER --session $SESSION wait --load networkidle

# 4. Re-snapshot to verify
$AGENT_BROWSER --session $SESSION snapshot -i
```

---

# USAGE EXAMPLES

## Example 1: Quick Validation

```bash
/browser validate http://localhost:8443 headed

# What happens:
# 1. Browser opens in 3 seconds (visible)
# 2. Takes snapshots
# 3. Tests interactions
# 4. Generates report
# 5. Asks what to do next
```

## Example 2: Test Specific Feature

```bash
/browser test "color tints" http://localhost:8443 headed

# What happens:
# 1. Browser opens
# 2. Finds color-related elements
# 3. Tests color values
# 4. Screenshots results
# 5. Reports findings
```

## Example 3: Quick Snapshot

```bash
/browser snapshot http://localhost:5173

# What happens:
# 1. Browser opens (headless)
# 2. Takes snapshot
# 3. Shows page structure
# 4. Closes browser
# Total: < 10 seconds
```

## Example 4: Interactive Debugging

```bash
/browser debug http://localhost:3000

# What happens:
# 1. Browser opens (headed)
# 2. Shows page structure
# 3. Asks what to test
# 4. Keeps browser open
```

---

# BEST PRACTICES

1. **Always provide URL if known** - Skips server detection
2. **Use headed mode for debugging** - See what's happening
3. **Use headless for speed** - Fast automation
4. **Use snapshot -i first** - Get @refs for interaction
5. **Always close session** - Clean up browser instances
6. **Check artifacts** - Screenshots show what happened

---

# PERFORMANCE TARGETS

| Task                              | Target Time        |
| --------------------------------- | ------------------ |
| Browser launch (URL provided)     | < 5 seconds        |
| Browser launch (server detection) | < 10 seconds       |
| Simple snapshot                   | < 10 seconds total |
| Feature validation                | < 30 seconds       |
| Full validation                   | 1-3 minutes        |

**If browser isn't open within 10 seconds, fail fast and ask user.**

---

# REMEMBER

**Critical Requirements:**

- ✅ Use direct executable path (not wrapper)
- ✅ Generate unique session ID
- ✅ Use --session on EVERY command
- ✅ Close session at end
- ✅ Use AskUserQuestion (never plain text questions)
- ✅ Fail fast with clear errors

**Speed Matters:**

- Launch browser FIRST
- Don't wait for non-critical setup
- Use timeouts on blocking operations
- Ask user immediately if stuck

**Workflow:**
Launch → Test → Report → Ask User Next Action ✅
