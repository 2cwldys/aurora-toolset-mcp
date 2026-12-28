@echo off
REM setup_hex.cmd -- gets Hex onto this computer: it writes down what you say, so you can speak to your local agent. Claude and our own toolset use the same one.
REM
REM   setup_hex.cmd                      says how large it is and where it comes from, asks once, then downloads and opens its own setup
REM   setup_hex.cmd --yes                the same without asking
REM   setup_hex.cmd --newer              looks for a newer one now, and opens its setup if there is one
REM   setup_hex.cmd --try D:\hello.wav   writes down what is said in this recording
REM   setup_hex.cmd --remove             says how Windows takes it away again
REM
REM It does what tools\install_hex.cmd does.
call "%~dp0..\tools\install_hex.cmd" %*
