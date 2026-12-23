@echo off
REM install_agent.cmd -- gets what the local agent needs: Ollama, which runs the model, and a model that fits this computer.
REM
REM   install_agent.cmd                 looks at the graphics card, advises a size and asks before each download
REM   install_agent.cmd NAME            another model from ollama.com that can use tools
REM
REM This is the only part of the project that needs the internet, and only once.
setlocal
cd /d "%~dp0"
if not exist runtime\python.exe (echo   Run setup.cmd first. & pause & exit /b 1)

call :find
if defined OLLAMA goto :running
echo   Ollama isn't installed. It is a free program that runs models on your own computer: https://ollama.com
choice /c YN /m "  Install it now with winget"
if errorlevel 2 (echo   Nothing was installed. & pause & exit /b 1)
winget install --id Ollama.Ollama --exact --source winget
call :find
if not defined OLLAMA (echo   Ollama wasn't found after installing. Open a new window and run this again. & pause & exit /b 1)

:running
REM Any ollama command starts its service if that isn't running yet.
"%OLLAMA%" list >nul 2>nul
if "%~1"=="" (runtime\python.exe local_agent\agent.py --setup) else (runtime\python.exe local_agent\agent.py --setup --model "%~1")
pause
exit /b

:find
set "OLLAMA="
for /f "delims=" %%O in ('where ollama.exe 2^>nul') do if not defined OLLAMA set "OLLAMA=%%O"
if not defined OLLAMA if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" set "OLLAMA=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
exit /b 0
