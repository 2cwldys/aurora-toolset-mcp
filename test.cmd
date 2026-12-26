@echo off
REM test.cmd -- runs the tests. They use a pretend toolset and never touch the mouse or keyboard. A new file with tests is found by itself.
setlocal
cd /d "%~dp0"
if not exist runtime\python.exe (echo   Run setup.cmd first. & exit /b 1)
runtime\python.exe workflow_harness\all_tests.py %*
exit /b %errorlevel%
