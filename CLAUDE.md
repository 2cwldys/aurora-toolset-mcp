# Aurora toolset MCP

Read `docs/DEVELOPING.md` before changing anything: it has the owner's rules, how to test, and the pitfalls. `docs/CONTEXT.md` says in one page who does what: the user, Claude, the local
agent and its helper, engine and libraries. `docs/STATUS.md` says what is proven, `docs/HOW_IT_WORKS.md` how it is built. Keep these current.

- Each thing that is made gets a patch note of its own, which names its commits: `runtime\python.exe patchnotes\notes.py new "Short title" COMMIT ...`, then fill it in for people who
  use the tool. `notes.py look` shows which commit is in no note yet. One that is in none, or in two, is refused. `git config core.hooksPath .githooks` (once) lets git check that before every push.
- An MCP engine first, with libraries on top: the engine never imports what knows how to make things (rooms, people, clothes, monsters ..). See "Engine and libraries" in `docs/DEVELOPING.md`.
- Local agents can use everything that Claude can: a new tool also goes into `local_agent/toolbox.py`.
- Every push passes `runtime\python.exe workflow_harness\harness.py check`: the hook in `.githooks` runs it. Only for the trial branch `try/next` the search for what is private and the patch notes are enough. To `main` only with `ship`. A new kind of workflow error gets its line in `workflow_harness/causes.py`.
- Before you change a file, read what went wrong in it before: `runtime\python.exe patchnotes\notes.py pitfalls FILE ...`.
- Whatever you mend goes into the pitfalls, in the same commit: a line in `docs/PITFALLS.md`, and for agents that build a module in `aurora_mcp/guides/pitfalls.md` or `aurora_mcp/pitfalls.py`. The patch note names it
  in its line "Pitfalls", or says "none: " and why.
- What is learned or built lives in this repository, never only in a temporary folder: the code, a tool that Claude and local agents reach it by, tests, guide, pitfalls. Until all of that is here it is a draft, and is called one.
- A program that works the processor hard takes its turn: `turns.run` in `aurora_mcp/turns.py`. The numbers are in `limits.ini`, the owner's own in `limits.local.ini`.
- Whatever is achieved is explained in the wiki in the same update, with pictures, for people and as study material for agents: a page in `aurora_mcp/study`, or for something small a line on the page of its area. The patch note
  says where, in its line "Wiki". `runtime\python.exe aurora_mcp\study.py` says what is missing. See "Docs and wiki" in `docs/DEVELOPING.md`.
- Tests: `test.cmd`. Wiki: `docs\make_wiki.cmd`.
- Stay in this project, the toolset and the user's Neverwinter Nights folder. Files to exchange go to `workspace`. Never write `permissions.txt`: only the user does.
- Try live changes only on the module `aurora_demo`. Ask before touching a running game or running `connect.cmd`.
