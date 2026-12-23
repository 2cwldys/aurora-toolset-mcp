@echo off
REM connect.cmd -- adds Aurora MCP to Claude Code for your user account. Start a new Claude session afterwards.
REM
REM   connect.cmd            add it
REM   connect.cmd --remove   take it out again
setlocal
cd /d "%~dp0"
if not exist runtime\python.exe (echo   Run setup.cmd first. & pause & exit /b 1)
set "CLAUDE="
for /f "delims=" %%C in ('where claude.exe 2^>nul') do if not defined CLAUDE set "CLAUDE=%%C"
if not defined CLAUDE if exist "%USERPROFILE%\.local\bin\claude.exe" set "CLAUDE=%USERPROFILE%\.local\bin\claude.exe"
REM The VS Code extension carries its own copy; take the newest.
if not defined CLAUDE for /f "delims=" %%D in ('dir /b /ad /o-d "%USERPROFILE%\.vscode\extensions\anthropic.claude-code-*" 2^>nul') do if not defined CLAUDE if exist "%USERPROFILE%\.vscode\extensions\%%D\resources\native-binary\claude.exe" set "CLAUDE=%USERPROFILE%\.vscode\extensions\%%D\resources\native-binary\claude.exe"
if not defined CLAUDE (echo   Claude Code was not found. README.md shows how to add it by hand. & pause & exit /b 1)
if /i "%~1"=="--remove" ("%CLAUDE%" mcp remove --scope user aurora) else ("%CLAUDE%" mcp add --scope user aurora -- "%~dp0runtime\python.exe" "%~dp0aurora_mcp\aurora_mcp.py")
pause
