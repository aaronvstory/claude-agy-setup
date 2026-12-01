---
allowed-tools: [Write, Read, Bash, Edit, MCPSearch]
description: "Set up project-specific Serena MCP configuration in .mcp.json"
---

# /serena-setup — Project-Specific Serena Configuration

## 🎯 Purpose

Creates a `.mcp.json` file in the current project with Serena MCP server configured for this specific project.

## 🚀 Execution Steps

### STEP 1: Detect Current Project Path

```javascript
const projectPath = process.cwd();
console.log(`Setting up Serena for: ${projectPath}`);
```

### STEP 2: Convert Path to Windows Format

```javascript
// Convert forward slashes to backslashes for Windows
const windowsPath = projectPath.replace(/\//g, "\\\\");
```

### STEP 3: Create .mcp.json Configuration

Create or update `.mcp.json` in the project root with:

```json
{
  "mcpServers": {
    "serena": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/oraios/serena",
        "serena",
        "start-mcp-server",
        "--context",
        "ide-assistant",
        "--project",
        "${PROJECT_PATH}"
      ],
      "description": "Serena MCP server - semantic code intelligence for ${PROJECT_NAME}"
    }
  }
}
```

Replace:

- `${PROJECT_PATH}` with the detected Windows path
- `${PROJECT_NAME}` with the project folder name

### STEP 4: Verify Configuration

```bash
cat .mcp.json
```

### STEP 5: Display Next Steps

```markdown
✅ **Serena Configuration Created**

📁 **Location**: ${PROJECT_PATH}/.mcp.json
🔧 **Project**: ${PROJECT_PATH}
📚 **MCP Server**: serena (project-scoped)

## Next Steps:

1. **Restart Claude Code** to load the new project-level MCP configuration
2. **Run `/serena`** to activate Serena for this project
3. **Dashboard**: http://127.0.0.1:24282/dashboard/index.html

## How It Works:

- **Global Config** (`~/.claude.json`): Base Serena server (optional fallback)
- **Project Config** (`.mcp.json`): Project-specific Serena with `--project` flag
- **Priority**: Project config overrides global config

## Configuration Details:

The `.mcp.json` file:

- ✅ Can be committed to git for team sharing
- ✅ Supports environment variables: `\${VAR}` or `\${VAR:-default}`
- ✅ Overrides global configuration for this project
- ✅ Isolated per-project Serena instances

## Troubleshooting:

If Serena doesn't connect:

1. Check `.mcp.json` syntax is valid JSON
2. Restart Claude Code completely
3. Verify path has no special characters
4. Check `uvx` is installed: `uvx --version`
```

## 📋 Automation Checklist

- [x] Detect current project path
- [x] Create `.mcp.json` with correct configuration
- [x] Use proper Windows path format
- [x] Display confirmation and next steps
- [x] Provide troubleshooting guidance

## 🔍 Verification

After running this command:

1. `.mcp.json` should exist in project root
2. File should contain valid JSON
3. Path should match current directory
4. Restart Claude Code to apply changes

## ⚠️ Important Notes

- **One-time setup** per project
- **Restart required** after creating `.mcp.json`
- **Global fallback**: Global Serena config (if exists) used only if project config absent
- **Team sharing**: Safe to commit `.mcp.json` to version control
