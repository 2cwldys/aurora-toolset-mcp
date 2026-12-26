@echo off
REM window.cmd -- the local agent in a window of its own: your talk with it, and beside it the living preview.
REM
REM   window.cmd                  opens it
REM   window.cmd --model NAME     with another Ollama model for now
REM
REM The first time it asks which model it shall be, and gets it. local_agent\agent.cmd is the same talk in a console.
setlocal
cd /d "%~dp0"
if not exist runtime\pythonw.exe call "%~dp0setup.cmd" --quiet || (pause & exit /b 1)
start "" runtime\pythonw.exe window\window.py %*
