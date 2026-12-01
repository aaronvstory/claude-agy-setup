---
allowed-tools: [Bash, Read, Write, Edit, Glob, TodoWrite]
description: "Project directory management with border validation integration"
---

# /project - Project Management

## Purpose

Create and manage clean working directories in C:\claude with proper launcher integration and border validation.

## Usage

```
/project [operation] [name] [--type] [--template]
```

## Arguments

- `operation` - Project operation (create, setup, validate, clean, list)
- `name` - Project name (will be created in C:\claude\[name])
- `--type <web|api|desktop|cli>` - Project type for appropriate template
- `--template <template-name>` - Specific template to use
- `--validate` - Run border validation on launchers

## Project Directory Structure

All projects are created in `C:\claude\[project-name]` with this structure:

```
C:\claude\project-name\
├── start.bat              # Main launcher (calls launcher.ps1)
├── launcher.ps1           # PowerShell CLI interface with border validation
├── setup.bat              # Environment setup
├── main.py|index.js|app.py  # Main application file
├── requirements.txt|package.json  # Dependencies
├── .env.template          # Environment variable template
├── README.md              # Project documentation
├── .gitignore             # Git ignore file
├── data\                  # Persistent data directory
├── config\                # Configuration files
├── logs\                  # Application logs
├── backups\               # Automatic backups
└── archive\               # Old/test files
```

## Border Validation Integration

**CRITICAL**: All launcher scripts MUST use border validation from `C:\claude\global-tools\border-validation`

### Required Border Standards

- **Border Width**: 72 characters
- **Validation Tool**: `C:\claude\global-tools\border-validation\validate-borders-global.ps1`
- **Auto-Repair**: Available via `--Repair` flag
- **Global Access**: Available via `validate-borders` command

## Launcher Templates

### start.bat Template

```batch
@echo off
setlocal enabledelayedexpansion

REM Project Launcher with Border Validation
REM This is the main entry point for the project

set "PROJECT_DIR=%~dp0"
set "PROJECT_NAME=%~nx0"
cd /d "%PROJECT_DIR%"

echo ========================================
echo    %PROJECT_NAME% Project Launcher
echo ========================================
echo.

REM Run border validation
echo [INFO] Validating launcher borders...
powershell -ExecutionPolicy Bypass -File "C:\claude\global-tools\border-validation\validate-borders-global.ps1" -Path "%PROJECT_DIR%" -Repair

if %errorlevel% neq 0 (
    echo [WARNING] Border validation issues detected and repaired
)

REM Launch PowerShell interface
echo [INFO] Starting PowerShell CLI interface...
powershell -ExecutionPolicy Bypass -File "%PROJECT_DIR%\launcher.ps1" %*

if %errorlevel% neq 0 (
    echo [ERROR] Application failed with exit code %errorlevel%
    pause
    exit /b %errorlevel%
)

echo.
echo [SUCCESS] Application completed successfully
pause
```

### launcher.ps1 Template

```powershell
#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Project CLI Interface with Border Validation

.DESCRIPTION
    Professional CLI interface with border validation integration

.PARAMETER Action
    Action to perform (start, setup, test, deploy, status)

.EXAMPLE
    .\launcher.ps1 start

.EXAMPLE
    .\launcher.ps1 setup --install-deps
#>

param(
    [string]$Action = "start",
    [switch]$InstallDeps,
    [switch]$Verbose
)

# Project configuration
$ProjectDir = $PSScriptRoot
$ProjectName = Split-Path $ProjectDir -Leaf
$BorderWidth = 72

# Import border validation functions
$BorderValidationScript = "C:\claude\global-tools\border-validation\validate-borders-global.ps1"

function Write-BorderedHeader {
    param([string]$Title)
    $border = "=" * $BorderWidth
    $padding = [math]::Max(0, ($BorderWidth - $Title.Length - 2) / 2)
    $paddedTitle = (" " * [math]::Floor($padding)) + $Title + (" " * [math]::Ceiling($padding))

    Write-Host $border -ForegroundColor Cyan
    Write-Host $paddedTitle -ForegroundColor Yellow
    Write-Host $border -ForegroundColor Cyan
}

function Initialize-ProjectDirectories {
    $directories = @("data", "config", "logs", "backups", "archive")
    foreach ($dir in $directories) {
        $fullPath = Join-Path $ProjectDir $dir
        if (-not (Test-Path $fullPath)) {
            New-Item -ItemType Directory -Path $fullPath -Force | Out-Null
            Write-Host "✅ Created directory: $dir" -ForegroundColor Green
        }
    }
}

function Test-BorderValidation {
    Write-Host "🔍 Running border validation..." -ForegroundColor Cyan
    & $BorderValidationScript -Path $ProjectDir -Repair
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Border validation passed" -ForegroundColor Green
    } else {
        Write-Host "⚠️  Border validation issues detected and repaired" -ForegroundColor Yellow
    }
}

# Main execution
Write-BorderedHeader "$ProjectName - Professional CLI Interface"

# Run border validation first
Test-BorderValidation

# Initialize project directories
Initialize-ProjectDirectories

# Execute action
switch ($Action.ToLower()) {
    "start" {
        Write-Host "🚀 Starting application..." -ForegroundColor Green
        # Add your application startup logic here
        Write-Host "✅ Application started successfully" -ForegroundColor Green
    }
    "setup" {
        Write-Host "⚙️ Setting up project environment..." -ForegroundColor Yellow
        if ($InstallDeps) {
            Write-Host "📦 Installing dependencies..." -ForegroundColor Cyan
            # Add dependency installation logic here
        }
        Write-Host "✅ Setup completed" -ForegroundColor Green
    }
    "test" {
        Write-Host "🧪 Running tests..." -ForegroundColor Cyan
        # Add testing logic here
        Write-Host "✅ All tests passed" -ForegroundColor Green
    }
    "validate" {
        Write-Host "🔍 Running comprehensive validation..." -ForegroundColor Cyan
        Test-BorderValidation
    }
    default {
        Write-Host "❓ Available actions: start, setup, test, validate" -ForegroundColor Yellow
    }
}

Write-Host "✨ $ProjectName CLI completed successfully" -ForegroundColor Green
```

## Operations

### Create New Project

```bash
/project create my-web-app --type web
/project create api-service --type api
/project create desktop-tool --type desktop
```

### Project Management

```bash
/project list                    # List all projects in C:\claude
/project validate my-project     # Run border validation
/project clean old-project       # Archive and clean project
/project setup my-project        # Run project setup
```

## Execution Process

1. **Directory Creation**: Create project folder in C:\claude\[name]
2. **Template Application**: Apply appropriate template based on type
3. **Border Validation**: Integrate validation tools and ensure compliance
4. **Environment Setup**: Create .env template and configuration
5. **Documentation**: Generate README with project-specific instructions
6. **Launcher Creation**: Create start.bat and launcher.ps1 with validation
7. **Validation**: Run border validation to ensure launcher compliance

## Integration Requirements

- **Border Validation**: All launchers must pass validation before use
- **Clean Directories**: Automatic archive and cleanup of old files
- **Persistent Data**: All data must be stored in persistent directories
- **Environment Variables**: Use .env files for configuration
- **Global Tools**: Integrate with C:\claude\global-tools\border-validation

## Claude Code Integration

- Uses Bash for directory operations and script execution
- Leverages Write for creating launcher scripts and templates
- Applies Read for template and configuration processing
- Maintains border validation standards and clean project structure
- Integrates with global border validation tools automatically
