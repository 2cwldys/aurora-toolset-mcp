@echo off
REM make_wiki.cmd -- writes the wiki's pages into build\wiki. Nothing is published. Options: see make_wiki.py.
setlocal
cd /d "%~dp0.."
if not exist runtime\python.exe (echo   Run setup.cmd first. & exit /b 1)
if "%~1"=="" (runtime\python.exe docs\make_wiki.py --out build\wiki --clean) else (runtime\python.exe docs\make_wiki.py %*)
exit /b %errorlevel%
