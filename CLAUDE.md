# Aurora toolset MCP

Read `docs/DEVELOPING.md` before changing anything: it has the owner's rules, how to test, and the pitfalls. `docs/STATUS.md` says
what is proven, `docs/HOW_IT_WORKS.md` how it is built. Keep these current.

- Every update gets a patch note, in the same commit: `runtime\python.exe patchnotes\notes.py new "Short title"`, then fill it in for people who
  use the tool. The note comes with the last commit that changes code, or after it: code that is newer than the newest
  note is in no note, and GitHub's check fails. `git config core.hooksPath .githooks` (once) lets git check that before every push.
- Tests: `test.cmd`. Wiki: `docs\make_wiki.cmd`.
- Stay in this project, the toolset and the user's Neverwinter Nights folder. Files to exchange go to `workspace`. Never write `permissions.txt`: only the user does.
- Try live changes only on the module `aurora_demo`. Ask before touching a running game or running `connect.cmd`.
