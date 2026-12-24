# Aurora toolset MCP

Read `docs/DEVELOPING.md` before changing anything: it has the owner's rules, how to test, and the pitfalls. `docs/STATUS.md` says
what is proven, `docs/HOW_IT_WORKS.md` how it is built. Keep these current.

- Every update gets a patch note, in the same commit: `runtime\python.exe patchnotes\notes.py new "Short title"`, then fill it in for people who
  use the tool. GitHub checks every push: no push with changed code and without a note. Run `runtime\python.exe patchnotes\notes.py check --base origin/main`
  before you push.
- Tests: `test.cmd`. Wiki: `docs\make_wiki.cmd`.
- Try live changes only on the module `aurora_demo`. Ask before touching a running game or running `connect.cmd`.
