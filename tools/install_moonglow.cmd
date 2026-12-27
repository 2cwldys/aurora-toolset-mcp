@echo off
REM install_moonglow.cmd -- gets the Moonglow toolset into this folder: another toolset for the same modules, about 63 MB. It checks what was built.
REM
REM   install_moonglow.cmd                    says how large it is and where it comes from, asks once, then downloads
REM   install_moonglow.cmd --yes              the same without asking
REM   install_moonglow.cmd --newer            looks for a newer program now, tries it, and takes it only if it works as well
REM   install_moonglow.cmd --try MODULE.mod   checks this module and prints what it finds
REM   install_moonglow.cmd --remove           deletes all of it again
REM
REM You don't have to run this: ask your agent to check your module with Moonglow, and it fetches it by itself after your yes.
REM Nothing is installed into Windows: it all goes into tools\moonglow. Your modules never leave this computer, and Moonglow only reads them.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call "%~dp0..\setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe tools\extras.py moonglow %*
set "RESULT=%errorlevel%"
echo %* | findstr /i /c:"--yes" >nul || pause
exit /b %RESULT%
