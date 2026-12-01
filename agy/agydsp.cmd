@echo off
setlocal
rem agydsp for cmd / PowerShell on Windows: agy with permission prompts skipped, on the Google sign-in.
rem GEMINI_API_KEY is cleared so agy can never bill API credits. The sync puts Claude commands and skills into agy.
set "GEMINI_API_KEY="
python "%USERPROFILE%\.claude\scripts\sync-agy.py" >nul 2>&1 || echo agydsp: sync-agy.py failed, starting with the last synced set 1>&2
set "AGY=%LOCALAPPDATA%\agy\bin\agy.exe"
if not exist "%AGY%" for %%I in (agy.exe) do set "AGY=%%~$PATH:I"
"%AGY%" --dangerously-skip-permissions %*
exit /b %ERRORLEVEL%
