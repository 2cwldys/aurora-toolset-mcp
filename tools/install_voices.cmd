@echo off
REM install_voices.cmd -- gets natural voices for conversations into this folder: lively ones with accents and moods, about 6.4 GB, for a graphics card of NVIDIA
REM with at least 6 GB of memory. On any other computer it takes smaller ones instead, about 380 MB. They speak English.
REM
REM   install_voices.cmd                 says how large it is and where it comes from, asks once, then downloads
REM   install_voices.cmd --yes           the same without asking
REM   install_voices.cmd --newer         looks for a newer program now, if they are the smaller ones: the others come with an update of this project
REM   install_voices.cmd --try "WORDS"   speaks them into a file. Also --try "an old witch with a cracked voice: Come in!"
REM   install_voices.cmd --remove        deletes all of it again
REM
REM You don't have to run this: turn on Natural voices on the preview page, and your agent fetches them by itself after your yes.
REM Nothing is installed into Windows: it all goes into tools\actors, or tools\voices for the smaller ones. What your people say never leaves this computer.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call "%~dp0..\setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe tools\extras.py actors %*
set "RESULT=%errorlevel%"
echo %* | findstr /i /c:"--yes" >nul || pause
exit /b %RESULT%
