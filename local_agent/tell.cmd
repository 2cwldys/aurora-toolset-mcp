@echo off
REM tell.cmd -- tell Claude something while it is working in the toolset, without stopping it.
REM
REM   tell.cmd                         type messages, one per line
REM   tell.cmd make the pond larger    leave one message
setlocal
if not exist "%~dp0..\runtime\python.exe" (echo   Run setup.cmd first. & pause & exit /b 1)
"%~dp0..\runtime\python.exe" "%~dp0..\aurora_mcp\inbox.py" %*
