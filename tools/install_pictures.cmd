@echo off
REM install_pictures.cmd -- gets the painter for image help into this folder: a program that paints and a picture model, about 7 GB (5 GB for a smaller graphics card).
REM
REM   install_pictures.cmd                 says how large it is and where it comes from, asks once, then downloads
REM   install_pictures.cmd --yes           the same without asking
REM   install_pictures.cmd --newer         looks for a newer program now, tries it, and takes it only if it works as well
REM   install_pictures.cmd --try "WORDS"   paints something, to see whether it works
REM   install_pictures.cmd --remove        deletes all of it again
REM
REM You don't have to run this: turn on Image help on the preview page, and your agent fetches it by itself after your yes.
REM Nothing is installed into Windows: it all goes into tools\pictures. Your words and your pictures never leave this computer.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call "%~dp0..\setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe tools\extras.py pictures %*
set "RESULT=%errorlevel%"
echo %* | findstr /i /c:"--yes" >nul || pause
exit /b %RESULT%
