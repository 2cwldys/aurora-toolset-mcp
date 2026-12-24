# Safety

```mermaid
flowchart LR
    Mine[("📦 Your module")] -- "is copied" --> Copy[("NAME_agent.mod")]
    Agent["🤖 The agent"] -- "builds in" --> Copy
    Copy --> Play{"🎮 You play it.<br>All fine?"}
    Play -- "not yet" --> Agent
    Play -- "yes" --> Backup["💾 Your module<br>is backed up"]
    Backup --> Done[("✅ Replaced<br>by the copy")]
    Done ~~~ Room[" "]
    style Room fill:none,stroke:none
```

- **Your original module is never opened in the toolset.** The agent works on the copy `NAME_agent.mod`, and that copy is backed up each time
  it is opened. The last 10 backups per module are kept in `aurora_mcp\agent_data\backups`.
- **Your original is replaced only after you tested the copy.** The agent asks whether you played it and all is fine. Your yes
  counts once, and only for the version it asked about. The version before goes to the same backups folder.
- **You can turn that question off:** put an empty file `dont_ask.txt` in the main folder, beside `setup.cmd`. Delete it to be
  asked again. Backups are still made, and it still asks if you changed the original yourself since the copy was made,
  because those changes would be lost.
- **Only the toolset gets its clicks and keys.** They are sent to that one program and nothing else.
- **Reconnecting** to a toolset that is already open is refused unless its title shows the `_agent` copy.
- **Pictures show only the toolset**, also when other windows cover it.
- **Ctrl+Alt+End stops it.** See [Using it](USING.md).
- **Questions are read, not clicked away.** If the toolset asks something, the agent gets the words and what they mean, and
  nothing else is done until it is answered. It is told to ask you before anything is overwritten or deleted.
- **Only its own leftovers are removed.** The toolset leaves `modules\tempN` folders behind. Those of the agent's sessions are
  removed, if everything in them was saved. Folders of your own sessions are never touched.
- **Nothing goes online.** The server makes no internet connections. The optional texture upscaler is downloaded once, by its own setup, after you agree;
  its files are checked, and it works without the internet from then on.

## What it changes in the running toolset
The toolset sometimes throws the mouse to the middle of the screen and pulls itself to the front. In the copy the agent starts,
a few Windows calls are replaced in memory so it can't. No file of the game is changed, and it is gone when the toolset closes.
See [How it works](HOW_IT_WORKS.md).

## Limits
- With Claude, your yes is passed on by Claude: the server can't hear you itself. The local agent asks you in its own window.
- A file dialog inside the toolset could still reach another module. The agent is told not to, but that is an instruction, not
  a lock. Keep backups of modules you care about.
- With `use_real_mouse` the agent takes over your mouse and keyboard instead. It only does so if you agreed. Then you can also
  stop it by pushing the mouse into a corner of the screen.
