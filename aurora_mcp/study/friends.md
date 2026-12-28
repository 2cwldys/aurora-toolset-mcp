<!-- study: feature | 🤝 | Play it with friends | Your friends join your server, and their game gets your haks by itself. Or without NWSync | play_with_friends, make_release, show_in_game | scripts_bar.webp -->
# Play it with friends

**Test with your friends, with or without NWSync.** Your module plays on your computer. To walk through it together, your friends need the same files as you have.

<div align="center">
<img src="../../docs/images/scripts_bar.webp" alt="A tavern with barrels and a torch: the innkeeper in a white apron stands behind a long table with mugs and a bottle, another man behind him" width="90%">
</div>

There are two ways to bring them the files of your haks.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_friends_tall.svg">
  <img src="../../docs/images/flow_friends.svg" alt="Your sentence becomes a folder with packed files. You put it on your web space. Your server tells each friend's game the address, and the game gets what it lacks from there" width="100%">
</picture>

| Way | For whom | What your friends install |
|---|---|---|
| **NWSync**, recommended | Everybody who can use it | Nothing. It is built into the game |
| **DeltaPatcher** | Who doesn't want NWSync, or can't get it to work | DeltaPatcher, a program of its own |

## Say it like this

| You say | What happens |
|---|---|
| *"Let my friends play this."* | The folder for NWSync is written and read back, file by file. You are told, step by step, what is left for you |
| *"My address is https://files.example.org/village."* | The same, and the line that starts your server is ready to copy. The address is remembered |
| *"My friend can't join."* | The folder is looked over: is it whole, is it older than your haks? Then you are told what to try, in the right order |
| *"Clean it up."* | What only older lists needed goes from the folder, and you get the names of what can go on your web space, too |
| *"With DeltaPatcher."* | The files of your haks are laid out for the second way, and its four commands are named. None of them is run |
| *"Make it ready, each of them plays alone."* | `make_release` writes a folder and a `.zip` with the module, its haks and a text that says where each goes |
| *"Show my haks in my running game."* | `show_in_game` puts the files of your haks loose into the folder `development` of your game |
| *"Take that away again."* | It takes away what it put there, and nothing else |

A module **without haks and without a `.tlk`** of its own needs none of this. Your friends just join.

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

NWSync is part of the game: the server tells your friend's game where the files are, the game fetches them before it joins, and there is nothing to install. It needs two things of you: a **server** (`nwserver`, the game's program for that) and **web space** that hands out a folder of files. Your module stays as it is: nothing in it names NWSync.

**Make the folder.** Save, and say *"let my friends play this"*. You get `workspace/nwsync/NAME`:

| In it | What it is |
|---|---|
| `data/` | Each file of your haks once, packed. A picture that two haks share lies there only once |
| `manifests/` | Lists: which files belong together, and what each is called |
| `latest` | One line: the number of the newest list |

**Put it on the web space,** in this order: the folder `data`, then `manifests`, and `latest` last. Otherwise somebody who joins in between misses files.

**Look at it.** Open `https://your.address/latest` in a browser. It shows 40 letters and digits, the same as in the answer that you got.

**Start your server** with the line from the answer. The server has the module and its haks in its own folders, as always:

```
nwserver -module "village" -nwsyncurl https://your.address -nwsynchash 9b893cdf... -reloadwhenempty 0
```

> [!WARNING]
> **`-reloadwhenempty 0` has to be there,** or `reload-when-empty = false` under `[server]` in the server's `settings.tml`. By default a server loads its module anew when the last player leaves and then forgets NWSync: a friend who comes alone gets everything, comes back, and is turned away. The makers of Moonglow saw this in the game, build 89.8193.37.

**Your friends** just join. Their game keeps what it fetched in its folder `nwsync`. From outside of your network, the port 5121/udp has to be open in your router.

**After each change of a hak:** save, say it once more, send what is new, and start the server with the new number.

**It grows with every change,** for the older lists and their files stay: a server that still runs with an old number needs them. Say *"clean it up"* once your server was started with the new one. What only older lists named goes, and a text file beside the folder names what can go on your web space.

> [!TIP]
> Every file of the folder was read back before you got it, so it is whole. Whether your web space, your server and your router play along shows as soon as somebody joins: let one friend do that before all of them come.

### 3. The second way: DeltaPatcher

[DeltaPatcher](https://github.com/2cwldys/deltapatcher) publishes a folder. Your friends get what is in it, and later only what changed. It is a program of its own under the MIT License, for Windows, Linux and macOS.

**First give your friends the haks themselves,** once, as the `.zip` of step 1. The module asks for the haks by name, so each friend needs them. Then bring each change through `development`.

**You, once:**

1. Get DeltaPatcher from [its releases page](https://github.com/2cwldys/deltapatcher/releases/latest).
2. Say *"with DeltaPatcher"*. The files of your own haks are laid out in `workspace/development/NAME`, and the answer has the four commands that make a release of them, for whoever likes a command line.
3. Or in its window: on the **Release** page choose that folder, give it a name and a version, and choose where your friends download it from: **This computer, to test**, **Your server (SSH)** or **A folder** of a web server. Click **Release**.
4. Give your friends the address, or a project file from the **Projects** page, **Export...**.

**Each friend, once:** start DeltaPatcher, enter the address as *Source*, choose the folder `development` beside their folder `modules` as *Folder*, and click **Update**. With a project file, a double-click fills this in, and they choose the folder that the file names: with the commands from your agent it is `Neverwinter Nights`.

**After you change something:** say *"with DeltaPatcher"* again, then release the same folder with the next version. Your friends click **Update**, and only what changed travels.

The module itself does not belong in `development`. Who plays it alone gets the `.mod` into their folder `modules`.

**New texts of a `.tlk`** don't come along in this way. Pack the `.zip` anew for those.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "The module needs x.hak, and that isn't on this computer" | Your friends would lack it, too. Nothing was made | Get the hak, or take it out of the module |
| `latest` shows something else in the browser, or nothing | The folder isn't there, lies one folder deeper, or an old one is still there | Send it again. `latest` lies directly under your address |
| `latest` is there, but `manifests/...` is not | Some web spaces refuse files without an ending | Allow them in its settings, or take another one |
| The first friend gets in. One who comes alone later does not | The server loaded its module anew and forgot the address | `-reloadwhenempty 0` |
| Nobody even sees the server | That isn't NWSync | The port 5121/udp in your router |
| "x.tga has 70 MB" | The game takes no file over 64 MB this way, and before its version 87 none over 15 MB | A smaller picture |
| A friend still sees the old look after an update | A look loads anew when the area does, a table (`.2da`) when the module does | Go out of the area and in again, or load the module anew |
| A friend's other modules or servers look changed | What lies in `development` wins over every module and every server | Take the files out of `development` when you are done |
| Your own game shows old things | Your own `development` still holds them | *"Take that away again"* |
| DeltaPatcher refuses a file | Its check of files found something, and says which file and why | Read the message. Nothing was published, and nothing changed |

## Small things

- **Haks of others:** the answer names them. On your web space everybody can get them, so ask their makers first.
- **Music, portraits and other files in your own folders** don't come along. The answer names them: put them into a hak.
- **Your words are read by all.** A mail address or the name of a folder in one of your tables or texts is named as well.
- Older lists stay in the folder, so a server that is still running keeps working, until you say *"clean it up"*.
- **By hand** all of it is in our own toolset: [Play it with others](toolset.md#play-it-with-others).

## For agents

```python
save_module()
play_with_friends("let my friends play this")                       # writes and checks the folder
play_with_friends("my address is https://files.example.org/inn")    # the same, with the line for the server
play_with_friends("my friend can't join")                           # looks it over, changes nothing
play_with_friends("clean it up")                                    # takes away what only older lists named
play_with_friends("with DeltaPatcher")                              # only if the user wants the other way
```

- **Tell the user every numbered step.** Without `-reloadwhenempty 0` it fails for the second friend, and nobody finds out why.
- Nothing goes online and no server starts. Sending the folder is up to the user.
- Let one friend try it before all of them come, and say that friends can join once one has.
- **Offer NWSync first.** DeltaPatcher is the second way, for who doesn't want NWSync or can't get it to work.
- Somebody who **builds** along: `share_work`. How the folder is written: `aurora_mcp/nwsync.py`.
- **Ask before `show_in_game("now")`:** it writes into the user's game folder. Call `show_in_game("off")` when they are done.
- **`make_release` needs a saved module:**

```python
save_module()
make_release(about="A village with a new lamp.")
```

- Report what the answer says is missing, and that somebody should try it in a clean game. Don't say that friends can join until somebody has.
- DeltaPatcher's own guides are in its folder `docs`, fetched with `git submodule update --init --depth 1 submodules/deltapatcher`. It can run as an MCP server of its own: `deltapatcher mcp`.
