@echo off
REM install_pictures.cmd -- gets the painter for image help: Stable Diffusion on this computer. Your local agent and Claude share it.
REM
REM   install_pictures.cmd                 says how large it is and where it comes from, asks once, then downloads
REM   install_pictures.cmd --yes           the same without asking
REM   install_pictures.cmd --newer         looks for a newer program now, tries it, and takes it only if it works as well
REM   install_pictures.cmd --try "WORDS"   paints something, to see whether it works
REM   install_pictures.cmd --remove        deletes all of it again
REM
REM It is the script of the same name in the folder tools, and the painter goes there, too, into tools\pictures: once for all agents.
call "%~dp0..\tools\install_pictures.cmd" %*
