@echo off
REM setup.cmd -- makes Aurora MCP ready to use, from the files in this folder only.
REM
REM No internet, installed Python or administrator rights needed. Everything goes into runtime\ here.
REM Safe to run again: it rebuilds runtime\ from scratch.
REM
REM   setup.cmd            set up, then wait for a key
REM   setup.cmd --quiet    don't wait for a key
setlocal
cd /d "%~dp0"
set "PYZIP=python-3.13.17-embed-amd64.zip"
set "PYSUM=9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38"

echo --- checking the bundled Python
certutil -hashfile "vendor\%PYZIP%" SHA256 | findstr /i "%PYSUM%" >nul || (echo   vendor\%PYZIP% is missing or damaged. & goto :failed)

echo --- unpacking it into runtime
if exist runtime rmdir /s /q runtime
if exist runtime (echo   runtime is in use. Close Claude, then run this again. & goto :failed)
mkdir runtime || goto :failed
"%SystemRoot%\System32\tar.exe" -xf "vendor\%PYZIP%" -C runtime || goto :failed
(
	echo python313.zip
	echo .
	echo Lib\site-packages
	echo ..\aurora_mcp
	echo import site
) > runtime\python313._pth

echo --- installing the bundled packages
set "PYTHONPATH="
runtime\python.exe vendor\wheels\pip-26.3.1-py3-none-any.whl\pip install --quiet --no-index --no-deps --require-hashes --no-warn-script-location --disable-pip-version-check --find-links vendor\wheels --target runtime\Lib\site-packages -r vendor\requirements.lock || goto :failed

echo --- looking for Neverwinter Nights
runtime\python.exe aurora_mcp\aurora_mcp.py --check
if errorlevel 1 if /i not "%~1"=="--quiet" (runtime\python.exe aurora_mcp\find_game.py --ask && runtime\python.exe aurora_mcp\aurora_mcp.py --check)
if errorlevel 1 echo   Something is missing. See "If the game isn't found" in docs\SETUP.md.

echo.
echo   Done. Next: connect.cmd adds it to Claude Code. test.cmd runs the tests.
if /i not "%~1"=="--quiet" pause
exit /b 0

:failed
echo.
echo   Setup failed. Nothing outside this folder was changed.
if /i not "%~1"=="--quiet" pause
exit /b 1
