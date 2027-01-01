@echo off
REM install_nim.cmd -- gets the language Nim into this folder, about 108 MB, and builds nasher and the programs of neverwinter.nim with it.
REM
REM   install_nim.cmd                          says how large it is and where it comes from, asks once, then downloads and builds
REM   install_nim.cmd --yes                    the same without asking
REM   install_nim.cmd --try "nasher --version" starts one of the programs. An update of its submodule is built first
REM   install_nim.cmd --newer                  says that updates come with this project: Dependabot looks for them each day
REM   install_nim.cmd --remove                 deletes all of it again
REM
REM You don't have to run this: ask your agent to use nasher, and it fetches all of it by itself after your yes.
REM Nothing is installed into Windows: it all goes into tools\nim. Your PATH and your own settings of nasher stay as they are.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call "%~dp0..\setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe tools\extras.py nim %*
set "RESULT=%errorlevel%"
echo %* | findstr /i /c:"--yes" >nul || pause
exit /b %RESULT%
