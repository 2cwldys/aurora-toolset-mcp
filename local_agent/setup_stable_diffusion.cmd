@echo off
REM setup_stable_diffusion.cmd -- gets Stable Diffusion onto this computer, the painter for image help. Your local agent and Claude share it.
REM
REM   setup_stable_diffusion.cmd                 says how large it is and where it comes from, asks once, then downloads
REM   setup_stable_diffusion.cmd --yes           the same without asking
REM   setup_stable_diffusion.cmd --newer         looks for a newer program now, tries it, and takes it only if it works as well
REM   setup_stable_diffusion.cmd --try "WORDS"   paints something, to see whether it works
REM   setup_stable_diffusion.cmd --remove        deletes all of it again
REM
REM It does what tools\install_pictures.cmd does, and the painter goes into tools\pictures: once for all agents.
call "%~dp0..\tools\install_pictures.cmd" %*
