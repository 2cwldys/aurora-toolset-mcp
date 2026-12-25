What does it do for somebody who uses the tool?


- [ ] **Library or engine?** Anything for one theme, world or project is a library, a folder in `aurora_mcp/libraries`. A change to the engine helps every library and comes as a pull request of its own.
- [ ] **A patch note for each thing that is made:** `patchnotes\notes.py new "Short title"`. It names its commits, and `notes.py look` shows what is missing.
- [ ] **Tests:** each new thing has one, the old ones are still there, and `test.cmd` passes. If a test has to go, a commit message says why: `Tests: test_name is gone, because ...`
- [ ] **Mended something?** One line in [PITFALLS.md](https://github.com/2cwldys/aurora-toolset-mcp/blob/main/docs/PITFALLS.md) says what one saw, where, why, and what keeps it away. `patchnotes\notes.py pitfalls FILE` shows what is known about a file already.
- [ ] **Only what may be passed on:** no files of the game, nothing of others without a license that allows it, and no private names, paths or keys. `runtime\python.exe workflow_harness\leaks.py check` finds them.

GitHub looks at it by itself, and the page of that run begins with the answers:

- **Engine and libraries:** does the engine still work without any library, and is each library whole? What is wrong stands at the file, with what to do.
- **Speed:** does anything take longer than before? A good reason for it stands in a commit message, on a line of its own: `Slower: the reason`.
- **Nothing old breaks:** do the wishes whose results are kept still come out as they did, and is every test still there? What you want to be different needs a reason: `kept.py accept NAME "why"`.

For a library, this says before you send it what is still missing:

```
runtime\python.exe aurora_mcp\shelf.py check NAME
```

How it works: [Engine and libraries](https://github.com/2cwldys/aurora-toolset-mcp/blob/main/docs/DEVELOPING.md#engine-and-libraries), and [what a library may use](https://github.com/2cwldys/aurora-toolset-mcp/blob/main/docs/ENGINE.md).
