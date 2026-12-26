@echo off
REM setup_ollama.cmd -- gets only Ollama into local_agent\ollama, without a model. install_agent.cmd does this too, and more.
REM
REM   setup_ollama.cmd            download, check and unpack it, then see if it starts
REM   setup_ollama.cmd --quiet    don't wait for a key
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call "%~dp0..\setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe local_agent\agent.py --ollama
set "RESULT=%errorlevel%"
if /i not "%~1"=="--quiet" pause
exit /b %RESULT%
