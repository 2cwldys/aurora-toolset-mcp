@echo off
REM test.cmd -- runs the tests. They use a pretend toolset and never touch the mouse or keyboard.
setlocal
cd /d "%~dp0"
if not exist runtime\python.exe (echo   Run setup.cmd first. & exit /b 1)
runtime\python.exe aurora_mcp\test_harness.py %* || exit /b 1
if not "%~1"=="" exit /b 0
runtime\python.exe aurora_mcp\test_preview.py || exit /b 1
runtime\python.exe aurora_mcp\test_switcher.py || exit /b 1
runtime\python.exe aurora_mcp\test_rehearsal.py || exit /b 1
runtime\python.exe aurora_mcp\test_progress.py || exit /b 1
runtime\python.exe aurora_mcp\test_drafts.py || exit /b 1
runtime\python.exe aurora_mcp\test_whole.py || exit /b 1
runtime\python.exe aurora_mcp\test_phone.py || exit /b 1
runtime\python.exe aurora_mcp\test_phonetags.py || exit /b 1
runtime\python.exe aurora_mcp\test_release.py || exit /b 1
runtime\python.exe aurora_mcp\test_viewpoint.py || exit /b 1
runtime\python.exe aurora_mcp\test_meant.py || exit /b 1
runtime\python.exe aurora_mcp\test_ontop.py || exit /b 1
runtime\python.exe aurora_mcp\test_roomsense.py || exit /b 1
runtime\python.exe aurora_mcp\test_layers.py || exit /b 1
runtime\python.exe aurora_mcp\test_shelf.py || exit /b 1
runtime\python.exe aurora_mcp\test_kept.py || exit /b 1
runtime\python.exe aurora_mcp\test_smallgame.py || exit /b 1
runtime\python.exe aurora_mcp\test_toolroom.py || exit /b 1
runtime\python.exe aurora_mcp\test_ownscripts.py || exit /b 1
runtime\python.exe aurora_mcp\test_pitfalls.py || exit /b 1
runtime\python.exe aurora_mcp\test_slips.py || exit /b 1
runtime\python.exe aurora_mcp\test_lookup.py || exit /b 1
runtime\python.exe aurora_mcp\test_worlds.py || exit /b 1
runtime\python.exe aurora_mcp\test_growing.py || exit /b 1
runtime\python.exe aurora_mcp\test_dyelayers.py || exit /b 1
runtime\python.exe aurora_mcp\test_bending.py || exit /b 1
runtime\python.exe aurora_mcp\test_easel.py || exit /b 1
runtime\python.exe aurora_mcp\test_footprint.py || exit /b 1
runtime\python.exe aurora_mcp\test_newmodule.py || exit /b 1
runtime\python.exe aurora_mcp\test_parcel.py || exit /b 1
runtime\python.exe aurora_mcp\test_takeover.py || exit /b 1
runtime\python.exe aurora_mcp\test_store.py || exit /b 1
runtime\python.exe aurora_mcp\test_linux.py || exit /b 1
runtime\python.exe aurora_mcp\test_turns.py || exit /b 1
runtime\python.exe workflow_harness\test_workflow_harness.py || exit /b 1
runtime\python.exe workflow_harness\test_patch_notes.py || exit /b 1
runtime\python.exe workflow_harness\test_tests_stay.py || exit /b 1
runtime\python.exe workflow_harness\test_leaks.py || exit /b 1
runtime\python.exe workflow_harness\test_what_changed.py || exit /b 1
runtime\python.exe workflow_harness\test_engine_rule.py || exit /b 1
runtime\python.exe workflow_harness\test_speed.py || exit /b 1
runtime\python.exe workflow_harness\test_old_stays.py || exit /b 1
REM GitHub has a job of its own for the docs
if not defined GITHUB_ACTIONS runtime\python.exe workflow_harness\test_docs.py || exit /b 1
for /d %%L in (aurora_mcp\libraries\*) do for %%T in (%%L\test_*.py) do runtime\python.exe %%T || exit /b 1
runtime\python.exe local_agent\test_agent.py || exit /b 1
runtime\python.exe window\test_window.py
exit /b %errorlevel%
