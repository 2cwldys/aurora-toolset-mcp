<!-- study: feature | 🤝 | Play it with friends | Test with your friends, with or without NWSync | make_release, show_in_game | scripts_bar.webp -->
# Play it with friends

**Test with your friends, with or without NWSync.** Your module plays on your computer. To walk through it together, your friends need the same files as you have.

<div align="center">
<img src="../../docs/images/scripts_bar.webp" alt="A tavern with barrels and a torch: the innkeeper in a white apron stands behind a long table with mugs and a bottle, another man behind him" width="90%">
</div>

There are two ways to bring them the files of your haks.

| Way | For whom | What your friends install |
|---|---|---|
| **NWSync**, recommended | Everybody who can use it | Nothing. It is built into the game |
| **DeltaPatcher** | Who doesn't want NWSync, or can't get it to work | DeltaPatcher, a program of its own |

## Say it like this

| You say | What happens |
|---|---|
| *"Make it ready for my friends."* | `make_release` writes a folder and a `.zip` with the module, its haks and a text that says where each goes |
| *"Show my haks in my running game."* | `show_in_game` puts the files of your haks loose into the folder `development` of your game |
| *"Take that away again."* | It takes away what it put there, and nothing else |

The first was tried on paper. The two about your running game are told as the tool describes itself.

## Step by step

### 1. Make sure it is whole

Say *"make it ready for my friends"* and read the answer. It names what is missing, broken or private. For a village with a lamp of its own it reads:

```
Ready: ...\releases\on_paper 1.0 and on_paper 1.0.zip (0.3 MB)
In it: modules/on_paper.mod, hak/my_lamps.hak, READ ME.txt
```

For one or two friends this `.zip` may be all you need: they copy its folders `modules` and `hak` into their folder `Neverwinter Nights`. [Ready for others](release.md) walks through it.

<div align="center">
<img src="../../docs/images/release_village.webp" alt="A village square with a well, a bench, two cottages and an old woman, seen from above" width="80%">
</div>

### 2. The first way: NWSync

NWSync is part of the game: the server tells your friend's game where the files are, the game fetches them before it joins, and there is nothing to install. It needs two things of you: a **server** (`nwserver`, the game's program for that) and a **web server** that holds a folder of files. Your module stays as it is: nothing in it names NWSync.

**Make the folder.** It holds every file of your haks once, a list of them, and a small file `latest` that names the newest list. A writer for this folder is being built into this project and is not in it yet. Other tools write one today, such as `nwn_nwsync_write`, or `mg nwsync MODULE FOLDER` of the [Moonglow toolset](https://github.com/jadzziaa/moonglow-toolset). One thing to watch: `nwn_nwsync_write` refuses a file over 15 MB.

**Put it on the web server,** in this order: the folder `data`, then `manifests`, and `latest` last. Otherwise somebody who joins in between misses files.

**Start your server with the address:**

```
nwserver -nwsyncurl https://your.address/nwsync
```

**Keep it from forgetting.** In `settings.tml` of the server, set `reload-when-empty = false` under `[server]`. By default a server loads its module anew when the last player leaves and then forgets NWSync: a friend who played alone comes back and is turned away. The makers of Moonglow saw this in the game, build 89.8193.37.

**Your friends** just join. Their game keeps what it fetched in its folder `nwsync`.

> This project has not tried any of this with a real server and a real game. It is what the findings of the Moonglow toolset and the sources of the Python library `nwn` say. Some web hosts may refuse files without an ending, and nobody knows whether a game that hosts by itself, without `nwserver`, can name an address at all.

### 3. The second way: DeltaPatcher

[DeltaPatcher](https://github.com/2cwldys/deltapatcher) publishes a folder. Your friends get what is in it, and later only what changed. It is a program of its own under the MIT License, for Windows, Linux and macOS.

**First give your friends the haks themselves,** once, as the `.zip` of step 1. Nobody knows whether the game lets somebody in who has a hak's files only in `development` and not the hak. Then bring each change through `development`.

**You, once:**

1. Get DeltaPatcher from [its releases page](https://github.com/2cwldys/deltapatcher/releases/latest).
2. Make an empty folder, the one you will publish. Say *"show my haks in my running game"*, and copy the files that this put into your folder `development` into the new one.
3. On DeltaPatcher's **Release** page choose that folder, give it a name and a version, and choose where your friends download it from: **This computer, to test**, **Your server (SSH)** or **A folder** of a web server. Click **Release**.
4. Give your friends the address, or a project file from the **Projects** page, **Export...**.
5. Say *"take that away again"*, so that your own game reads your haks as before.

**Each friend, once:** start DeltaPatcher, enter the address as *Source*, choose the folder `development` beside their folder `modules` as *Folder*, and click **Update**. With a project file, a double-click fills this in.

**After you change something:** release again with the same folder filled anew. Your friends click **Update**, and only what changed travels.

The module itself does not belong in `development`. Who plays it alone gets the `.mod` into their folder `modules`.

> Nobody has yet sent changes to a friend in this way, nobody has tried the game's models through DeltaPatcher's check of files, and whether a `.tlk` is found in `development` is not known either.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| A friend still sees the old look after an update | A look loads anew when the area does, a table (`.2da`) when the module does | Go out of the area and in again, or load the module anew |
| A friend's other modules or servers look changed | What lies in `development` wins over every module and every server | Take the files out of `development` when you are done |
| Your own game shows old things | Your own `development` still holds them | *"Take that away again"* |
| DeltaPatcher refuses a file | Its check of files found something, and says which file and why | Read the message. Nothing was published, and nothing changed |

## For agents

- **No tool of this project writes the NWSync folder yet.** Say so, and don't claim that friends can join until somebody has.
- **Offer NWSync first.** DeltaPatcher is the second way, for who doesn't want NWSync or can't get it to work.
- **Ask before `show_in_game("now")`:** it writes into the user's game folder. Call `show_in_game("off")` when they are done.
- **`make_release` needs a saved module:**

```python
save_module()
make_release(about="A village with a new lamp.")
```

- Report what the answer says is missing, and that somebody should try it in a clean game. Don't say that friends can join until somebody has.
- DeltaPatcher's own guides are in its folder `docs`, fetched with `git submodule update --init --depth 1 submodules/deltapatcher`. It can run as an MCP server of its own: `deltapatcher mcp`.
