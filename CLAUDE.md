# Aurora toolset MCP

Read `docs/DEVELOPING.md` before changing anything: it has the owner's rules, how to test, and the pitfalls. `docs/STATUS.md` says
what is proven, `docs/HOW_IT_WORKS.md` how it is built. Keep these current.

- Every update gets a patch note, in the same commit: `runtime\python.exe patchnotes\notes.py new "Short title"`, then fill it in for people who
  use the tool. GitHub checks it.
- Tests: `test.cmd`. Wiki: `docs\make_wiki.cmd`.
- Try live changes only on the module `aurora_demo`. Ask before touching a running game or running `connect.cmd`.
