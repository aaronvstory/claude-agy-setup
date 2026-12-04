@echo off
setlocal
rem agydsp for cmd / PowerShell on Windows: agy with permission prompts skipped, on the Google sign-in.
rem GEMINI_API_KEY is cleared so agy can never bill API credits. The sync puts Claude commands and skills into agy.
rem API-key mode ("modelProvider": "gemini" in settings.json, see AGY-SETUP.md): the key stays, read from the
rem user environment so a window opened before the switch works too.
findstr /c:"modelProvider" "%USERPROFILE%\.gemini\antigravity-cli\settings.json" >nul 2>&1
if errorlevel 1 (
  set "GEMINI_API_KEY="
) else (
  for /f "tokens=2,*" %%a in ('reg query HKCU\Environment /v GEMINI_API_KEY 2^>nul ^| findstr /i GEMINI_API_KEY') do set "GEMINI_API_KEY=%%b"
)
python "%USERPROFILE%\.claude\scripts\sync-agy.py" >nul 2>&1 || echo agydsp: sync-agy.py failed, starting with the last synced set 1>&2
set "AGY=%LOCALAPPDATA%\agy\bin\agy.exe"
if not exist "%AGY%" for %%I in (agy.exe) do set "AGY=%%~$PATH:I"
"%AGY%" --dangerously-skip-permissions %*
exit /b %ERRORLEVEL%
