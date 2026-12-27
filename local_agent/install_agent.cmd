@echo off
REM install_agent.cmd -- gets everything the local agent needs into this folder: Ollama, which runs the model, and a model.
REM
REM   install_agent.cmd                 looks at the graphics card, advises a size, asks once, then downloads
REM   install_agent.cmd --yes           the same without asking, with the advised size
REM   install_agent.cmd --model NAME    another model from ollama.com that can use tools
REM   install_agent.cmd --remove        deletes Ollama and its models again
REM
REM Nothing is installed into Windows: it all goes into local_agent\ollama. This is the only part that needs the internet, and only
REM once. Afterwards the whole folder can be copied to another computer.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call "%~dp0..\setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe local_agent\agent.py --install %*
set "RESULT=%errorlevel%"
echo %* | findstr /i /c:"--yes" >nul || pause
exit /b %RESULT%
