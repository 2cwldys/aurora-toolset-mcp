@echo off
rem Runs setup.ps1 for this window only, without changing the PC's script policy.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
exit /b %ERRORLEVEL%
