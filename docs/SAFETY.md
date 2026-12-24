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
- **Only the toolset gets its clicks and keys.** They are sent to that one program, with its popups and menus, and nothing else. A window of
  another program is refused.
- **Only some folders are open to it.** See below.
- **Reconnecting** to a toolset that is already open is refused unless its title shows the `_agent` copy.
- **Pictures show only the toolset**, also when other windows cover it.
- **Ctrl+Alt+End stops it.** See [Using it](USING.md).
- **Questions are read, not clicked away.** If the toolset asks something, the agent gets the words and what they mean, and
  nothing else is done until it is answered. It is told to ask you before anything is overwritten or deleted.
- **Only its own leftovers are removed.** The toolset leaves `modules\tempN` folders behind. Those of the agent's sessions are
  removed, if everything in them was saved. Folders of your own sessions are never touched.
- **The preview page is only for you.** Only programs on this computer can reach it, and only with its address, which has a long secret in it, new each time. Another web page can
  neither read it nor press its button. It loads nothing from the internet and can't change your module: "Make it" only tells the agent. It ends with the agent, and
  old previews are deleted after two weeks.
- **Nothing goes online.** The server makes no internet connections. The optional texture upscaler is downloaded once, by its own setup, after you agree;
  its files are checked, and it works without the internet from then on.

## Where it may go

| Place | Opens files | Saves files |
|---|---|---|
| This project, with its submodules, tools and `workspace` | yes | yes |
| Your Neverwinter Nights folder: modules, haks, music, portraits and so on | yes | yes |
| The folder where the game is installed | yes | no |
| Everything else | only after your yes | only after your yes |

If it needs another folder, you see a question with the full path, and three answers:

- **Only now:** this file, until Claude or the local agent closes.
- **Always this folder:** noted in `permissions.txt`, in the main folder beside `setup.cmd`.
- **No:** nothing is opened, and the agent is told not to try another way.

The question goes from the server to you. The agent doesn't see it and can't answer it. If your program can't show such questions, the server
refuses, and says which line would allow it.

`permissions.txt` is a plain list that you can open and change at any time. Git never uploads it. Each line has `read` or `write`, and a folder:

```text
read  D:\my models
write D:\my modules
```

Delete a line to take it back. It counts from the next step on.

**The easy way:** put files into the `workspace` folder. The agent may use everything there without asking, by its name alone.

## What it changes in the running toolset
The toolset sometimes throws the mouse to the middle of the screen and pulls itself to the front. In the copy the agent starts,
a few Windows calls are replaced in memory so it can't. No file of the game is changed, and it is gone when the toolset closes.
See [How it works](HOW_IT_WORKS.md).

## Limits
- With Claude, your yes is passed on by Claude: the server can't hear you itself. The local agent asks you in its own window.
- Open and Save windows of the toolset can only be finished through the check above. All modules in your modules folder are inside what is
  allowed, though. The agent is told to leave the others alone, but that is an instruction, not a lock. Keep backups of modules you care about.
- This is about the server's own tools. Claude Code can also open files and run commands by itself, and asks you as you have set it there.
- With `use_real_mouse` the agent takes over your mouse and keyboard instead. It only does so if you agreed. Then you can also
  stop it by pushing the mouse into a corner of the screen.
