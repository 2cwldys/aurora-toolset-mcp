@echo off
REM toolset.cmd -- a toolset of our own, in a window: open a module, look at its areas in 3D, change what stands in them, undo it, check it, and hand it over.
REM
REM It needs the game, and nothing else: no Aurora toolset, no other editor and no agent. It works in a copy, so your own module stays as it is until you say so in its window.
REM It runs with Node.js 22 or newer. If there is none on this computer, it says here how large it is and where it comes from, and only fetches it after your yes.
setlocal
cd /d "%~dp0"
if not exist runtime\python.exe call "%~dp0setup.cmd" --quiet || (pause & exit /b 1)
runtime\python.exe -X utf8 toolset\start.py || (pause & exit /b 1)
