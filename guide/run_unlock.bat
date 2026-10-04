@echo off
REM ============================================================
REM  ZTE MF253V (Mezon) band unlock - launcher
REM  Runs unlock_mf253v.ps1 with an execution-policy bypass.
REM  Just double-click this file.
REM
REM  To revert instead of unlock, run from a terminal:
REM     run_unlock.bat -Revert
REM ============================================================
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0unlock_mf253v.ps1" %*
echo.
pause
