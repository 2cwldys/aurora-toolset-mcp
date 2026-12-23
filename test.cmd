@echo off
REM test.cmd -- runs the tests. They use a pretend toolset and never touch the mouse or keyboard.
setlocal
cd /d "%~dp0"
if not exist runtime\python.exe (echo   Run setup.cmd first. & exit /b 1)
runtime\python.exe aurora_mcp\test_harness.py %* || exit /b 1
if "%~1"=="" runtime\python.exe local_agent\test_agent.py
exit /b %errorlevel%
