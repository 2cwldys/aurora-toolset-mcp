@echo off
REM install_pictures.cmd -- gets the painter for image help into this folder: the program stable-diffusion.cpp and a picture model.
REM
REM   install_pictures.cmd                 looks at the graphics card, says how large it is, asks once, then downloads
REM   install_pictures.cmd --yes           the same without asking
REM   install_pictures.cmd --newer         looks for a newer painter now, tries it, and takes it only if it paints as well
REM   install_pictures.cmd --try "WORDS"   paints something, to see whether it works
REM   install_pictures.cmd --remove        deletes all of it again
REM
REM You don't have to run this: once you turn image help on, your agent fetches the painter by itself after your yes. Nothing is installed
REM into Windows: it all goes into local_agent\pictures. Your words and your pictures never leave this computer.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call setup.cmd --quiet || (pause & exit /b 1)
set "WHAT=--install"
echo %* | findstr /i /c:"--newer" /c:"--try" /c:"--remove" >nul && set "WHAT="
runtime\python.exe local_agent\pictures.py %WHAT% %*
set "RESULT=%errorlevel%"
echo %* | findstr /i /c:"--yes" >nul || pause
exit /b %RESULT%
