@echo off
REM install_instruments.cmd -- gets real, recorded instruments for music from words into this folder: GeneralUser GS by S. Christian Collins, 32 MB.
REM
REM   install_instruments.cmd                 shows its licence, says how large it is and where it comes from, asks once, then downloads
REM   install_instruments.cmd --yes           the same without asking
REM   install_instruments.cmd --newer         looks for a newer file now, tries it, and takes it only if it plays everything
REM   install_instruments.cmd --try "WORDS"   makes half a minute of music from them, to see whether it works
REM   install_instruments.cmd --remove        deletes all of it again
REM
REM You don't have to run this: turn on Real instruments on the preview page, and your agent fetches them by itself after your yes.
REM Nothing is installed into Windows: it all goes into tools\instruments. Without it the instruments are computed.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call "%~dp0..\setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe tools\extras.py instruments %*
set "RESULT=%errorlevel%"
echo %* | findstr /i /c:"--yes" >nul || pause
exit /b %RESULT%
