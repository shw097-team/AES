@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0claude-seat2.ps1" %*
exit /b %ERRORLEVEL%
