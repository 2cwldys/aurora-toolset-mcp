@echo off
REM install_voices.cmd -- gets natural voices for conversations into this folder: a small model that speaks English and what it needs, about 380 MB.
REM
REM   install_voices.cmd                 says how large it is and where it comes from, asks once, then downloads
REM   install_voices.cmd --yes           the same without asking
REM   install_voices.cmd --newer         looks for a newer program now, tries it, and takes it only if it works as well
REM   install_voices.cmd --try "WORDS"   speaks them into a file, to see whether it works
REM   install_voices.cmd --remove        deletes all of it again
REM
REM You don't have to run this: turn on Natural voices on the preview page, and your agent fetches them by itself after your yes.
REM Nothing is installed into Windows: it all goes into tools\voices. What your people say never leaves this computer.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call "%~dp0..\setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe tools\extras.py voices %*
set "RESULT=%errorlevel%"
echo %* | findstr /i /c:"--yes" >nul || pause
exit /b %RESULT%
