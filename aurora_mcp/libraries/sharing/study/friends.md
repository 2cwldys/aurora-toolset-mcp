<!-- study: feature | 🧝 | Play it with friends | Your friends join your server, and their game gets your haks by itself | play_with_friends | release_village.webp -->
# Play it with friends

You have built a village, with a hak or two of your own. Three friends want to walk through it with you tonight. They should not have to look for folders, unpack anything or ask which file goes where.

The game can do that. It is called **NWSync**: a friend picks your server in the list, their game sees what it lacks, gets it, and lets them in. All it needs is a folder with your packed files on some web space, and a server that knows the address.

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_friends_tall.svg">
  <img src="../../../../docs/images/flow_friends.svg" alt="Your sentence becomes a folder with packed files. You put it on your web space. Your server tells each friend's game the address, and the game gets what it lacks from there" width="100%">
</picture>

> [!IMPORTANT]
> **What is checked, and what isn't.** Our tests write such a folder and read every file of it back, and another program library for the game reads the list as well. **No server and no game has used one yet.** So let one friend try it before all of them come.

## Say it like this

| You say | What happens |
|---|---|
| "Let my friends play this" | The folder is written and read back. You are told, step by step, what is left for you |
| "My address is https://files.example.org/village" | The same, and the line for your server is ready to copy. The address is remembered |
| "My friend can't join" | The folder is looked over: is it whole, is it older than your haks? Then you are told what to try, in the right order |
| "With DeltaPatcher" | The other way, for those who don't want NWSync or can't get it to work |
| "Pack it, each of them plays alone" | No server at all: they get a `.zip`. See [Ready for others](../../../study/release.md) |

A module **without haks and without a `.tlk`** of its own needs none of this. Your friends just join.

## Step by step

<div align="center">
<img src="../../../../docs/images/release_village.webp" alt="A village square with a well, a bench, two cottages and an old woman, seen from above" width="80%">
</div>

**1. Save, and say:** *"Let my friends play this."* You get the folder `workspace/nwsync/NAME`:

| In it | What it is |
|---|---|
| `data/` | Each file of your haks once, packed. A picture that two haks share lies there only once |
| `manifests/` | Lists: which files belong together, and what each is called |
| `latest` | One line: the number of the newest list |

**2. Put it on web space.** Anything that simply hands out files will do. Everything goes there as it is, in this order: `data`, `manifests`, and `latest` at the end. Then nobody who comes in between gets a list whose files aren't there yet.

**3. Look at it.** Open `https://your address/latest` in a browser. It shows 40 letters and digits, the same as in the answer you got.

**4. Start the server** with the line from the answer. It looks like this:

```text
nwserver -module "village" -nwsyncurl https://files.example.org/village -nwsynchash 9b893cdf... -reloadwhenempty 0
```

The server has the module and its haks in its own folders, as always.

> [!WARNING]
> **`-reloadwhenempty 0` has to be there.** Otherwise the server loads its module anew as soon as the last player has left, and from then on no longer tells anybody where the files are. A friend who comes alone gets everything, comes back, and is turned away. The makers of Moonglow found that in the real game.
> In the server's `settings.tml` the same is called `reload-when-empty = false`, under `[server]`.

**5. Your friends join.** From outside of your network, the port 5121/udp has to be open in your router.

**After each change** of a hak: save, say it once more, send what is new, and start the server with the new number. Your friends get only what changed.

## The second way: DeltaPatcher

**NWSync comes first.** Your friends install nothing. But not everybody wants it, and not everybody gets it to work.

[DeltaPatcher](https://github.com/2cwldys/deltapatcher) is a program of its own that keeps a folder up to date. *"With DeltaPatcher"* lays out the files of your own haks in `workspace/development/NAME`, and tells you the four commands that make a release of it. Your friends open the file you give them, once, and choose their folder
"Neverwinter Nights". From then on each of your changes comes into its folder `development`, and the game takes what lies there before anything else.

- They get your haks once as a `.zip`, and only the changes this way. It isn't known whether the game lets somebody in who has the files but not the hak.
- What lies in `development` counts in **every** module. Whoever plays something else takes it out first.
- Your agent only prepares it. It starts nothing of DeltaPatcher unless you say so.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "The module needs x.hak, and that isn't on this computer" | Your friends would lack it, too. Nothing was made | Get the hak, or take it out of the module |
| `latest` shows something else in the browser, or nothing | The folder isn't there, lies one folder deeper, or an old one is still there | Send it again. `latest` lies directly under your address |
| `latest` is there, but `manifests/...` is not | Some web spaces refuse files without an ending | Allow them in its settings, or take another one |
| The first friend gets in. One who comes alone later does not | The server loaded its module anew and forgot the address | `-reloadwhenempty 0` |
| Nobody even sees the server | That isn't NWSync | The port 5121/udp in your router |
| A friend sees something else than you | The folder is older than your haks | *"My friend can't join"* says so. Make it anew |
| "x.tga has 70 MB" | The game takes no file over 64 MB this way | A smaller picture. A game before version 87 took only 15 MB |

## Small things

- **Haks of others:** the answer names them. On your web space everybody can get them, so ask their makers first.
- **Music, portraits and other files in your own folders** don't come along. The answer names them: put them into a hak.
- **Your words are read by all.** A mail address or the name of a folder in one of your tables or texts is named as well.
- Scripts that people can read (`.nss`) stay at home. Players don't need them.
- Older lists stay in the folder, so a server that is still running keeps working. If it grows too large, delete the whole folder and have it made anew.

## For agents

```python
save_module()
play_with_friends("let my friends play this")                       # writes and checks the folder
play_with_friends("my address is https://files.example.org/inn")    # the same, with the line for the server
play_with_friends("my friend can't join")                           # looks it over, changes nothing
play_with_friends("with DeltaPatcher")                              # only if the user wants the other way
```

- Tell the user **every** numbered step. Without `-reloadwhenempty 0` it fails for the second friend, and nobody finds out why.
- Nothing goes online and no server starts. Sending the folder is up to the user.
- "NOT TRIED" stands in the answer because it is true. Never say that it works before somebody has joined.
- `LOOK`, `Note` and "Not made with this tool" are for the user, too.
- "Give it to my friends" without a server: `make_release`. Somebody who **builds** along: `share_work`.
- How it is written: `aurora_mcp/nwsync.py`. `publish` writes, `faults` reads all of it back, `behind` says what has changed since.
