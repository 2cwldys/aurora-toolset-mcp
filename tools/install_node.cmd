@echo off
REM install_node.cmd -- gets Node.js into this folder, about 36 MB. It runs the window of our own toolset (toolset.cmd), and only a computer without Node.js 22 or newer needs it.
REM
REM   install_node.cmd            says how large it is and where it comes from, asks once, then downloads
REM   install_node.cmd --yes      the same without asking
REM   install_node.cmd --newer    says which one is here. Another one comes with an update of this project
REM   install_node.cmd --try ""   starts it once, to see whether it runs
REM   install_node.cmd --remove   deletes all of it again
REM
REM You don't have to run this: toolset.cmd asks the same where there is no Node.js. Nothing is installed into Windows: it all goes into tools\node, and nothing else on your computer uses it.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call "%~dp0..\setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe tools\extras.py node %*
set "RESULT=%errorlevel%"
echo %* | findstr /i /c:"--yes" >nul || pause
exit /b %RESULT%
