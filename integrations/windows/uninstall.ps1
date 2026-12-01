# Removes only the right-click entries that install.ps1 added. Nothing else is touched.
# Run:  powershell -ExecutionPolicy Bypass -File uninstall.ps1
param([string]$KeySuffix = '')
& (Join-Path $PSScriptRoot 'install.ps1') -Uninstall -KeySuffix $KeySuffix
