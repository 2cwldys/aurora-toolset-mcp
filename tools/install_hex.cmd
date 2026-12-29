@echo off
REM install_hex.cmd -- gets Hex, about 35 MB: it writes down what you say, on this computer. Then you can speak in every box in which you would type a wish.
REM
REM   install_hex.cmd                      says how large it is and where it comes from, asks once, then downloads and opens its own setup
REM   install_hex.cmd --yes                the same without asking
REM   install_hex.cmd --newer              looks for a newer one now, and opens its setup if there is one
REM   install_hex.cmd --try ""             uses it once, to see whether it works
REM   install_hex.cmd --try D:\hello.wav   writes down what is said in this recording
REM   install_hex.cmd --remove             asks once, and opens the uninstaller of Hex
REM
REM Other than the rest in this folder Hex is a program for all of Windows, and its key works everywhere. At its first start it fetches its speech model itself, for English 731 MB. What you say never leaves this computer.
REM You don't have to run this: the microphone beside a box offers it once, and fetches it after your yes.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe call "%~dp0..\setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe tools\extras.py hex %*
set "RESULT=%errorlevel%"
echo %* | findstr /i /c:"--yes" >nul || pause
exit /b %RESULT%
