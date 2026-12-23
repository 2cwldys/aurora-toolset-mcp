@echo off
REM agent.cmd -- the local agent: talk to a model on this computer, and it builds in the toolset.
REM
REM   agent.cmd                   talk to it
REM   agent.cmd --setup           choose another size of model
REM   agent.cmd --model NAME      use another Ollama model for now
REM   agent.cmd --check           is everything there?
setlocal
title Aurora toolset agent
if not exist "%~dp0runtime\python.exe" (echo   Run setup.cmd first. & pause & exit /b 1)
"%~dp0runtime\python.exe" "%~dp0local_agent\agent.py" %*
if errorlevel 1 pause
