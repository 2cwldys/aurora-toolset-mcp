@echo off
REM window.cmd -- the local agent in a window of its own: your talk with it, and beside it the living preview.
REM
REM   window.cmd                  opens it
REM   window.cmd --model NAME     with another Ollama model for now
REM
REM It needs the local agent: run local_agent\install_agent.cmd once. local_agent\agent.cmd is the same talk in a console.
setlocal
cd /d "%~dp0"
if not exist runtime\pythonw.exe call setup.cmd --quiet || (pause & exit /b 1)
start "" runtime\pythonw.exe window\window.py %*
