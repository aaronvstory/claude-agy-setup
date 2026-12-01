---
allowed-tools: [Read, Grep, Glob, Bash, Edit, Write, Task]
description: "Intelligently organize projects: archive clutter, consolidate redundant files, verify usage. Single comprehensive plan, minimal back-and-forth."
---

# /organize - Intelligent Project Organization

## Core Philosophy

**One comprehensive plan, one approval, done.** No back-and-forth. No "possibly unused - needs checking". Verify everything FIRST, present complete plan, user approves, execute.

## Usage

```bash
/organize                    # Full analysis + cleanup (DEFAULT)
/organize --deep             # Include restructure analysis
/organize --report           # Report only, no changes
```

---

## 🔴 MANDATORY: PROACTIVE ANALYSIS PHASE

**BEFORE presenting ANY plan to user, you MUST complete ALL of these analyses:**

### Step 1: Remove nul file (Windows bug)

```bash
rm -f nul 2>&1
```

### Step 2: Generate inventory

```bash
mkdir -p "misc/organize-$(date +%Y-%m-%d)"
pwsh -NoLogo -NoProfile -Command "& '%USERPROFILE%\.claude\commands\contextListFolders.ps1' -Path '.' -Depth 2 -Exclude 'node_modules','dist','build','.git','.cache','__pycache__','.venv','target' -Output None -OutCsv 'misc/organize-$(date +%Y-%m-%d)/inventory.csv' -OutTree 'misc/organize-$(date +%Y-%m-%d)/tree.txt'"
```

### Step 3: Identify PRIMARY launcher (if multiple exist)

```bash
# Look for launchers
ls -la *.bat *.ps1 *.sh 2>/dev/null

# If multiple launchers exist, identify which is PRIMARY by checking:
# 1. Which one calls others (primary) vs which are standalone
# 2. Which has most functionality (menu, multiple modes)
# 3. Ask user which is primary if unclear
```

**Consolidation Rule**: If `launch.bat` or similar unified launcher exists with multiple modes, ALL single-purpose launchers are REDUNDANT.

### Step 4: Identify README consolidation opportunities

```bash
# Find all README-like files
ls -la README* *.md | grep -i readme
ls -la *GUIDE*.md *LAUNCH*.md 2>/dev/null
```

**Consolidation Rule**: Project should have ONE `README.md`. All others should be:

- Merged into README.md if content is valuable
- Archived if content is outdated or redundant

### Step 5: Verify usage of EVERY file before flagging

**CRITICAL**: Never say "possibly unused" - VERIFY IT.

```bash
# For any file you want to archive, VERIFY it's not referenced:
grep -r "filename" . --include="*.js" --include="*.ts" --include="*.json" --include="*.md" 2>/dev/null

# Check package.json for references
grep "filename" package.json 2>/dev/null

# Check imports/requires
grep -r "require.*filename\|import.*filename" . --include="*.js" --include="*.ts" 2>/dev/null
```

**If file IS referenced**: DO NOT archive it. Note it as ESSENTIAL.
**If file is NOT referenced**: Safe to archive.

### Step 6: Identify clutter patterns

**DEFINITE CLUTTER** (safe to archive without asking):

- `*.chatreplay.json` - Chat exports
- `*-chat-export-*.md` - Chat exports
- `kilo_code_task_*.md` - Old task files
- `*.polished.backup.*` - Backup files
- `*.backup.*` - Backup files
- `Untitled-*.ps1`, `Untitled-*.js` - Unnamed scripts
- `plan.md`, `plan-*.md` (if >30 days old) - Old planning docs
- `wrapping-up-*.md` - Old PR/wrap-up docs
- `test-*.html` (standalone test files, not in tests/)

**REQUIRES VERIFICATION** (grep for usage first):

- `server-*.js` - May be imported by other files
- `*-helper.js`, `*-utils.js` - May be imported
- Custom scripts - Check if referenced in package.json or other scripts

**NEVER ARCHIVE** (absolute blacklist):

- `.yoyo/` - Version control snapshots
- `.git/`, `.svn/`, `.hg/` - Version control
- `node_modules/`, `.venv/`, `target/` - Dependencies
- `CLAUDE.md`, `GEMINI.md`, `AGENTS.md` - AI instructions
- `.env`, `.env.*` - Environment configs
- `package.json`, `package-lock.json` - Project configs
- Active IDE caches (`.history/`, `.genkit/`, `.serena/`, `.taskmaster/`, `.kilocode/`) - Keep for active projects

---

## 📋 COMPREHENSIVE PLAN FORMAT

**After completing ALL analysis, present ONE plan like this:**

```
## 📊 PROJECT ANALYSIS COMPLETE

**Root:** 37 files, 17 folders
**Project Type:** Node.js/Electron

---

### 🔴 CONSOLIDATION OPPORTUNITIES

**READMEs (3 → 1):**
| File | Action | Reason |
|------|--------|--------|
| README.md | KEEP (primary) | Main readme |
| README-ELECTRON.md | ARCHIVE → merge content | Outdated, references old launchers |
| LAUNCH-GUIDE.md | ARCHIVE | Redundant, launch.bat has menu |

**Launchers (6 → 2):**
| File | Action | Reason |
|------|--------|--------|
| launch.bat | KEEP (primary) | Unified launcher with all modes |
| launcher.ps1 | KEEP | Backend for launch.bat |
| start-electron.bat | ARCHIVE | Redundant (launch.bat option 1) |
| start-image-manipulator.bat | ARCHIVE | Redundant (launch.bat option 2) |
| build-electron.bat | ARCHIVE | Redundant (launch.bat option 4) |
| cleanup.bat | ARCHIVE | DANGEROUS (uses taskkill /f /im node.exe) |

---

### 🗂️ FILES TO ARCHIVE

**Planning/Chat Exports (9 files) → archive/planning_docs/:**
- copilot_all_prompts_2025-11-13.chatreplay.json - Chat export
- DETAILED-FEEDBACK-AND-PLAN.md - Old planning doc (32KB, >30 days)
- kilo_code_task_nov-10-2025.md - Old task file (255KB)
- plan.md - Old planning doc
- wrapping-up-phase2-pr.md - Old PR doc
- wrapping-up-phase2-2-pr.md - Old PR doc

**Backup Files (4 files) → archive/backup_files/:**
- server.polished.backup.js - Old server backup
- public/index.polished.backup.html - Old HTML backup
- public/style.polished.backup.css - Old CSS backup

**Test/Junk Files (2 files) → archive/misc/:**
- Untitled-1.ps1 - Unnamed script
- test-hover-delay.html - Standalone test file

---

### ✅ VERIFIED AS USED (keeping)

- server-ocr.js - ✅ USED by ocr-provider.js: `require('../../../server-ocr')`
- server.js - ✅ Main entry point
- electron-main.js - ✅ Electron entry

---

### 📁 ORGANIZATION (move to better location)

- screenshots/ → docs/screenshots/ (proper location for docs)

---

### 📝 UPDATES NEEDED

- README.md: Update to reference launch.bat as primary launcher

---

### 📊 RESULT

| Metric | Before | After |
|--------|--------|-------|
| Files in root | 37 | 20 |
| READMEs | 3 | 1 |
| Launchers | 6 | 2 |

**Proceed? (y/n)**
```

---

## EXECUTION (After User Approval)

### Step 1: Create archive structure

```bash
mkdir -p archive/planning_docs archive/backup_files archive/old_launchers archive/old_docs archive/misc
```

### Step 2: Archive files (NEVER delete)

```bash
mv "file.md" archive/planning_docs/
```

### Step 3: Update README.md if consolidating

- Merge valuable content from archived READMEs
- Update references to use primary launcher

### Step 4: Update cleanup.md manifest

Log all operations for reversibility.

### Step 5: Run tests to verify nothing broke

```bash
npm test 2>&1 | head -20
```

### Step 6: Generate post-cleanup inventory

```bash
pwsh -NoLogo -NoProfile -Command "& '%USERPROFILE%\.claude\commands\contextListFolders.ps1' -Path '.' -Depth 1 -Exclude 'node_modules','dist','.git','archive','misc' -Output None -OutCsv 'misc/organize-$(date +%Y-%m-%d)/inventory-after.csv'"
```

### Step 7: Report results

```
## ✅ CLEANUP COMPLETE

**Results:**
| Metric | Before | After | Change |
|--------|--------|-------|--------|
| Files in root | 37 | 20 | -17 |
| READMEs | 3 | 1 | Consolidated |
| Launchers | 6 | 2 | Consolidated |

**Archived to:** archive/ (gitignored, reversible)
**Manifest:** cleanup.md updated
**Tests:** All passing ✅
```

---

## 🚫 NEVER TOUCH (Absolute Blacklist)

- `.yoyo/` - User's version control snapshots (CRITICAL)
- `.git/`, `.svn/`, `.hg/` - Version control
- `node_modules/`, `.venv/`, `target/`, `.cargo/` - Dependencies
- `CLAUDE.md`, `GEMINI.md`, `AGENTS.md` - AI instructions
- `.env`, `.env.*` - Environment configs
- `package.json`, `package-lock.json`, `*.config.js` - Project configs
- `.vscode/`, `.idea/` - IDE settings
- `dist/`, `build/`, `out/` - Build outputs

## 🔒 IDE/Tool Caches (Keep by Default)

For ACTIVE projects, keep these caches:

- `.history/` - VS Code local history
- `.genkit/` - Genkit runtime
- `.serena/` - Serena MCP cache
- `.taskmaster/` - Task master data
- `.kilocode/` - Kilo code config

**Only archive if user explicitly requests** or project is being archived.

---

## 🔑 KEY RULES

1. **VERIFY before flagging** - grep for usage, check imports, check package.json
2. **ONE comprehensive plan** - All analysis done upfront, presented together
3. **NEVER say "possibly unused"** - Either verified used OR verified unused
4. **CONSOLIDATE proactively** - Look for multiple READMEs, launchers, docs
5. **ARCHIVE, never delete** - Everything goes to archive/, reversible
6. **Keep IDE caches** for active projects unless explicitly requested
7. **Run tests** after cleanup to verify nothing broke
8. **Update manifest** - Log everything to cleanup.md

---

## Common Consolidation Patterns

### Multiple READMEs

```
README.md + README-ELECTRON.md + LAUNCH-GUIDE.md
→ Single README.md with sections for each topic
→ Archive others to archive/old_docs/
```

### Multiple Launchers

```
launch.bat (unified, has menu) + start-*.bat + build-*.bat
→ Keep launch.bat as primary
→ Archive others to archive/old_launchers/
```

### Backup Files

```
*.backup.*, *.polished.backup.*, _backup_*
→ Archive to archive/backup_files/
```

### Planning Docs

```
plan.md, *-pr.md, *-task-*.md, DETAILED-*.md
→ Archive to archive/planning_docs/ if >30 days old
```

---

## .gitignore Requirements

Ensure these are in .gitignore:

```gitignore
# Organize outputs
misc/
archive/

# IDE caches (keep locally)
.history/
.genkit/
.serena/
.taskmaster/
.kilocode/
```
