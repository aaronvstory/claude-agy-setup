# Adds "Open with Claude Code" and "Open with Antigravity" to the Explorer right-click menu,
# on a folder and on the empty space inside a folder. HKCU only: no admin. Safe to re-run.
# Run:   powershell -ExecutionPolicy Bypass -File install.ps1
# Undo:  powershell -ExecutionPolicy Bypass -File uninstall.ps1
param(
  [string]$KeySuffix = '',   # for tests: puts the entries under other key names
  [switch]$Uninstall
)
$ErrorActionPreference = 'Stop'

$roots = @('HKCU:\Software\Classes\Directory\shell', 'HKCU:\Software\Classes\Directory\Background\shell')
$entries = @(
  @{ Key = "OpenWithClaudeCode$KeySuffix";  Label = 'Open with Claude Code' },
  @{ Key = "OpenWithAntigravity$KeySuffix"; Label = 'Open with Antigravity' }
)

if ($Uninstall) {
  foreach ($r in $roots) { foreach ($e in $entries) {
    $k = Join-Path $r $e.Key
    if (Test-Path -LiteralPath $k) { Remove-Item -LiteralPath $k -Recurse; Write-Host "Removed $k" }
  } }
  exit 0
}

function Find-Exe([string[]]$candidates, [string]$name) {
  foreach ($c in $candidates) { if ($c -and (Test-Path -LiteralPath $c)) { return $c } }
  $cmd = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($cmd) { return $cmd.Source }
  return $null
}

$claude = Find-Exe @("$env:USERPROFILE\.local\bin\claude.exe") 'claude'
$agydsp = Find-Exe @("$env:USERPROFILE\.local\bin\agydsp.cmd") 'agydsp.cmd'
$agyApp = "$env:LOCALAPPDATA\Programs\Antigravity\Antigravity.exe"   # desktop app; agy.exe has no icon
$wt     = Find-Exe @("$env:LOCALAPPDATA\Microsoft\WindowsApps\wt.exe") 'wt.exe'
$cmdExe = "$env:SystemRoot\System32\cmd.exe"

# cmd /k keeps the window open after the tool exits, so you can run it again.
# Windows Terminal: -d "%V\." because a bare "C:\" would end in \" and break the quoting.
function Get-LaunchLine([string]$exe, [string]$toolArgs) {
  if ($wt) { return "`"$wt`" -d `"%V\.`" `"$cmdExe`" /k `"$exe`" $toolArgs".TrimEnd() }
  return "`"$cmdExe`" /k cd /d `"%V`" && `"$exe`" $toolArgs".TrimEnd()
}

$plan = [ordered]@{}
if ($claude) {
  $icon = if ($claude -like '*.exe') { "`"$claude`",0" } else { "`"$cmdExe`",0" }
  $plan[$entries[0].Key] = @{ Label = $entries[0].Label; Icon = $icon; Cmd = (Get-LaunchLine $claude '--dangerously-skip-permissions') }
} else { Write-Warning 'Claude Code not found (claude.exe). Skipped "Open with Claude Code". Install it, then re-run.' }

if ($agydsp) {
  $icon = if (Test-Path -LiteralPath $agyApp) { "`"$agyApp`",0" } else { "`"$cmdExe`",0" }
  # agydsp clears GEMINI_API_KEY, syncs the Claude setup into agy and skips permission prompts.
  $plan[$entries[1].Key] = @{ Label = $entries[1].Label; Icon = $icon; Cmd = (Get-LaunchLine $agydsp '') }
} else { Write-Warning 'agydsp.cmd not found. Skipped "Open with Antigravity". Install it first (agy/AGY-SETUP.md section 2), then re-run.' }

foreach ($r in $roots) { foreach ($key in $plan.Keys) {
  $p = $plan[$key]
  $k = Join-Path $r $key
  New-Item -Path "$k\command" -Force | Out-Null
  Set-ItemProperty -LiteralPath $k -Name '(default)' -Value $p.Label
  Set-ItemProperty -LiteralPath $k -Name 'Icon' -Value $p.Icon
  Set-ItemProperty -LiteralPath "$k\command" -Name '(default)' -Value $p.Cmd
  Write-Host "Added $k"
} }
Write-Host ('Terminal: ' + $(if ($wt) { 'Windows Terminal' } else { 'console (Windows Terminal not found)' }))
Write-Host 'Windows 11: the entries are under "Show more options" (or Shift+right-click).'
