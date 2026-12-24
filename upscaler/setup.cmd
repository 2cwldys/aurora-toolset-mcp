@echo off
REM setup.cmd -- downloads the texture upscaler, about 90 MB, into this folder. Run ..\setup.cmd first.
REM   setup.cmd            download, then wait for a key
REM   setup.cmd --quiet    don't wait for a key
setlocal
cd /d "%~dp0"
if not exist "..\runtime\python.exe" (echo   Run setup.cmd in the folder above first. & set "RC=1" & goto :end)
"..\runtime\python.exe" setup.py
set "RC=%ERRORLEVEL%"
:end
if /i not "%~1"=="--quiet" pause
exit /b %RC%
