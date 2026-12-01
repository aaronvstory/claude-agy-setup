---
description: Disable all MCPs except desktop-commander and serena for this project
---

Please edit the `.claude.json` file for the current project and add this to the project's configuration:

```json
"disabledMcpServers": [
  "memory",
  "github",
  "puppeteer",
  "brave-search",
  "sequential-thinking",
  "exa",
  "context7",
  "perplexity",
  "codex-subagent",
  "supabase",
  "chrome-devtools",
  "chrome-devtools-existing",
  "shadcn-ui"
]
```

This will disable all MCPs except:

- **desktop-commander** (file system operations)
- **serena** (semantic code intelligence)

After editing, the settings take effect immediately - no restart needed.
