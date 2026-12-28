<!-- study: feature | ⚙️ | The settings of your server | Combat modes that stay on, passwords, levels, where characters live: every setting of the server, and which one wins | none | flow_server.svg -->
# The settings of your server

**What a module can't decide, the server does.** How many may join, whether players may fight each other, where characters live, and whether Power Attack stays on while one walks: none of this stands in the module. It stands in a file beside the server, `settings.tml`.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_server_tall.svg">
  <img src="../../docs/images/flow_server.svg" alt="The game's own value counts if nothing else is said. The file settings.tml comes before it, and what stands in the line that starts the server comes before both" width="100%">
</picture>

## Say it like this

| You say | What you get |
|---|---|
| *"Power Attack goes off whenever I walk. Can it stay on?"* | The one line for `settings.tml`, and where it goes |
| *"Which settings do I need for a persistent world?"* | The block from step 3, with a reason for each line |
| *"What is `one-party-only`?"* | What it does, what it is without you, and what it was called in `nwnplayer.ini` |
| *"Run my module for 20 players, no pvp, levels 1 to 20"* | A ready folder for a server on Linux: see [A server with NWNX](../libraries/nwnx/study/nwnx.md) |

Your agent tells you the lines. It does not change the file of a running server.

## Step by step

### 1. Find the file

`settings.tml` lies in the folder of the game in which `modules`, `hak` and `servervault` lie, too. The game and the server write it at their first start.

| System | Folder |
|---|---|
| Windows | `Documents\Neverwinter Nights`. With OneDrive: `OneDrive\Documents\Neverwinter Nights` |
| Linux | `~/.local/share/Neverwinter Nights` |
| macOS | `~/Library/Application Support/Neverwinter Nights` |
| Started with `-userdirectory` | The folder that is named there |

Stop the server, change the file with a text editor, start the server. **Don't send this file to anybody:** your passwords stand in it.

### 2. Write a setting

A setting such as `ruleset.combat.sticky-modes` has a section, which is all before the last dot, and a name:

```toml
[ruleset.combat]
sticky-modes = true
```

- Each section stands in the file **once**. If `[ruleset.combat]` is there already, change the line below it.
- `true` and `false` are written small, texts stand in `"`, numbers stand alone.
- At the end of the file lies a large part called `~~schema`. The game writes it for you to look things up, and never reads it. A change there does nothing.

### 3. Combat modes that stay on

<div align="center">
<img src="../../docs/images/items_knight.webp" alt="A knight in black and gold plate with a sword, standing in a ring of light before a door" width="70%">
</div>

Power Attack, Expertise, Flurry of Blows, Rapid Shot and the other modes go off as soon as somebody walks. That is how the game comes. Servers on which they stay on have no script for it: they switched on `ruleset.combat.sticky-modes`.

- **It is the server's.** A player who has it in their own file changes nothing on your server. For a game that somebody plays alone or hosts, the file of that computer counts.
- **While the game runs:** the player who plays alone or hosts presses `Ctrl+Shift+F12`, then **Config**, and finds it under `ruleset.combat`. So told by players on Steam.
- In older versions it was the line `StickyCombatModes=1` under `[Server Options]` in `nwnplayer.ini`. Many guides still say so.
- No script function, no 2da table and no word in the start line sets it.
- With NWNX a script can hear when a mode goes on or off: `NWNX_ON_COMBAT_MODE_ON` and `NWNX_ON_COMBAT_MODE_OFF`. You don't need them for this.

### 4. A start for a persistent world

These lines differ from what the game comes with. The rest can stay.

```toml
[ruleset]
item-level-restrictions = true   # as you like: costly things need a level

[ruleset.combat]
sticky-modes = true              # combat modes stay on

[server]
one-party-only = false           # strangers aren't in one party
reload-when-empty = false        # the world goes on when the last player leaves

[server.identity]
name = "Old Harbor"

[server.login]
max-players = 32
dm-password = "choose one"
admin-password = "choose another"

[server.vault]
mode = 0                         # characters live on the server, so nobody can change theirs at home
backup-server-characters = true
sticky-player-names = true       # nobody can take the name of another
```

- **`mode = 0` before the first player comes.** Later on, everybody would begin anew.
- `reload-when-empty = false` also keeps [NWSync](friends.md) alive.
- What players own is not kept by any of these lines. That is the work of scripts: [Persistent worlds](../libraries/persistent/study/persistent.md).

### 5. The line that starts the server

What stands here wins over the file:

```
nwserver -module "village" -maxclients 32 -servervault 1 -oneparty 0 -reloadwhenempty 0 -pvp 2
```

| Word | Same as |
|---|---|
| `-module "NAME"`, `-load NUMBER` | The module, or a saved game, to start with |
| `-servername`, `-publicserver`, `-gametype` | `server.identity`: `name`, `public`, `game-type` |
| `-maxclients`, `-playerpassword`, `-dmpassword`, `-adminpassword` | `server.login`: `max-players` and the passwords |
| `-minlevel`, `-maxlevel`, `-elc`, `-ilr`, `-difficulty` | `ruleset`: levels, `enforce-legal-characters`, `item-level-restrictions`, `difficulty` |
| `-servervault` | `server.vault.mode`, but **turned around**: `-servervault 1` is `mode = 0` |
| `-pvp`, `-oneparty`, `-pauseandplay`, `-reloadwhenempty`, `-autosaveinterval` | `server`: `pvp-mode`, `one-party-only`, `allow-player-pausing`, `reload-when-empty`, `autosave` |
| `-port` | `server.net.port` |
| `-nwsyncurl`, `-nwsynchash`, `-nwsyncpublishhaks` | [NWSync](friends.md). With an address and no number, the server gets the newest number itself |
| `-userdirectory`, `-noaliases`, `-cpu` | Another folder; without the places named in `nwn.ini`; which processor |

Other people on the computer may see the start line, with a password in it. Passwords are better in the file.

**In a container** the same words have other names: `NWN_MAXCLIENTS`, `NWN_SERVERVAULT`, `NWN_PVP` and so on. There is none for combat modes. They need the file.

### 6. While it runs

A server on Linux takes commands in its window. The wiki of the game names these:

| For | Commands |
|---|---|
| Looking | `status`, `clientinfo`, `help` |
| People | `say`, `kick`, `banip`, `bankey`, `banname`, `unbanip`, `unbankey`, `unbanname`, `listbans` |
| The module | `module`, `load`, `save`, `forcesave`, `export` (saves all characters), `exit`, `saveandexit` |
| Settings | `maxclients`, `minlevel`, `maxlevel`, `pauseandplay`, `elc`, `ilr`, `oneparty`, `difficulty`, `autosaveinterval`, `servername`, `playerpassword`, `dmpassword`, `adminpassword` |

## Every setting

Names, values and limits were read out of a game of October 2025. A star means that only the name tells what it does: try it before you count on it. The last column is the name in `nwnplayer.ini`, for older guides.

### Rules of the fight

| Setting | Without you | May be | What it does | In the old file |
|---|---|---|---|---|
| `ruleset.combat.sticky-modes` | false | true, false | Combat modes stay on when somebody moves | StickyCombatModes |
| `ruleset.combat.max-attack-bonus` | 20 | 0 to 255 | The most that magic may add to attack | AttackBonusLimit |
| `ruleset.combat.max-damage-bonus` | 100 | 0 to 255 | The most that magic may add to damage | DamageBonusLimit |
| `ruleset.combat.max-saving-throw-bonus` | 20 | 0 to 255 | The most that magic may add to a saving throw | SavingThrowBonusLimit |
| `ruleset.combat.max-ability-bonus` | 12 | 0 to 255 | The most that magic may add to Strength and the others | AbilityBonusLimit |
| `ruleset.combat.max-ability-penalty` | 30 | 0 to 255 | The most that magic may take from them | AbilityPenaltyLimit |
| `ruleset.combat.max-skill-bonus` | 50 | 0 to 255 | The most that magic may add to a skill | SkillBonusLimit |

### Rules and levels

| Setting | Without you | May be | What it does | In the old file |
|---|---|---|---|---|
| `ruleset.difficulty` | 1 | 1, 2, 3, 4 | 1 easy, 2 normal, 3 D&D hardcore, 4 very difficult | Difficulty Level |
| `ruleset.enforce-legal-characters` | true | true, false | Turns away characters that break the rules | Enforce Legal Characters |
| `ruleset.item-level-restrictions` | false | true, false | Costly items need a level before one can use them | ItemLevelRestrictions |
| `ruleset.min-character-level` | 1 | 1 to 40 | Lowest level that may join | MinCharLevel |
| `ruleset.max-character-level` | 40 | 1 to 40 | Highest level that may join | MaxCharLevel |
| `ruleset.validate-spells` | true | true, false | Checks the known spells of who joins * | Validate Spells |
| `ruleset.natural-ones-fail-saving-throws` | true | true, false | A rolled 1 always fails a saving throw | Saving Throw Automatic Failure On 1 |
| `ruleset.always-roll-max-hitpoints-on-levelup` | false | true, false | Full hit points at each new level | Max Hit Points |
| `ruleset.hide-hitpoints-gained-on-levelup` | false | true, false | Doesn't show how many hit points a new level gave | Hide Hit Points Gained |
| `ruleset.show-challenge-ratings` | true | true, false | Examining a creature tells how strong it is | Examine CR On Creatures |
| `ruleset.show-active-effects` | true | true, false | Examining a creature tells its effects | Examine Effects On Creatures |
| `ruleset.encounters.always-reset` | false | true, false | Encounters are always set back * | Always Reset Encounter Spawns |

### Name and list

| Setting | Without you | May be | What it does | In the old file |
|---|---|---|---|---|
| `server.identity.name` | "Server" | text | The name in the list of servers | Server Name |
| `server.identity.public` | true | true, false | Stands in the public list | GameSpy Enabled |
| `server.identity.game-type` | 0 | text | The number of its kind in that list | Game Type |
| `server.identity.game-region` | 0 | text | The number of its region in that list * | Game Region |

### Who gets in

| Setting | Without you | May be | What it does | In the old file |
|---|---|---|---|---|
| `server.login.max-players` | 6 | 1 to 255 | How many may be in at once | Max Players |
| `server.login.player-password` | "" | text | Players need it. Empty: none | PlayerPassword |
| `server.login.dm-password` | "" | text | Dungeon masters need it | DMPassword |
| `server.login.admin-password` | "" | text | For who runs the server from afar | ServerAdminPassword |
| `server.login.player-dm.enabled` | true | true, false | A player may become dungeon master with the password * |  |
| `masterserver.key-authentication.mode` | "always" | always, last-known, if-reachable | Is the player's key checked with Beamdog: `always`, `last-known` (what was known last counts when nobody answers), `if-reachable` |  |
| `masterserver.key-authentication.enforce-on-private-networks` | false | true, false | Checks it at home, too |  |

### Where characters live

| Setting | Without you | May be | What it does | In the old file |
|---|---|---|---|---|
| `server.vault.mode` | 1 | 0, 1 | 0: characters live on the server. 1: players bring their own | AllowLocalChars |
| `server.vault.by-player-name` | false | true, false | Folders of characters by the name of the player, not by their key | Server Vault By Player Name |
| `server.vault.sticky-player-names` | false | true, false | A player's name belongs to the key that used it first | Sticky Player Names |
| `server.vault.backup-server-characters` | false | true, false | Keeps a copy when a character is saved | BackupSavedChars |
| `server.vault.suppress-base` | false | true, false | Leaves out the vault that came with the game * | Suppress Base Servervault |

### How it plays

| Setting | Without you | May be | What it does | In the old file |
|---|---|---|---|---|
| `server.pvp-mode` | 1 | 0, 1, 2 | 0 none, 1 party, 2 full. Each area can say it for itself | PVP Setting |
| `server.one-party-only` | true | true, false | All players are in one party | One Party Only |
| `server.player-party-control` | false | true, false | Players may steer others of their party * |  |
| `server.allow-player-pausing` | false | true, false | Players may pause the game for all | PauseAndPlay |
| `server.disallow-shouting` | false | true, false | Nobody can shout to the whole server | Disallow Shouting |
| `server.reload-when-empty` | true | true, false | Loads the module anew when the last player leaves | Reload Module When Empty |
| `server.restore-spell-uses-on-login` | false | true, false | Spells that were used come back as they were at login * | Restore Spell Uses On Login |
| `server.show-player-join-messages` | true | true, false | Tells all when a player joins |  |
| `server.show-dm-join-messages` | true | true, false | Tells all when a dungeon master joins | ShowDMJoinedMessage |

### Saving and logs

| Setting | Without you | May be | What it does | In the old file |
|---|---|---|---|---|
| `server.autosave.enabled` | false | true, false | Saves the game by itself | Auto Save Interval |
| `server.autosave.interval` | 5 | 1 to 30 | Minutes between two of these | Auto Save Interval |
| `server.savegames-store-characters` | true | true, false | A saved game holds the characters, too | SaveCharsInSaveGame |
| `server.savegames-vault-characters-only` | false | true, false | Only characters from the vault may join a saved game * | VaultCharsOnly |
| `server.log.creature-deaths.enabled` | false | true, false | Writes each death of a creature | Death Logging |
| `server.log.debug-mode-sends-to-players.enabled` | true | true, false | In debug mode, players see its lines, too * |  |
| `server.log.rotation.enabled` | true | true, false | Begins a new log at each start and keeps older ones | RotateServerLog |
| `game.log.debug.assert` | false | true, false | More lines about faults inside the game |  |
| `game.log.debug.network` | false | true, false | More lines about the network |  |
| `game.log.debug.nui` | false | true, false | More lines about windows of scripts |  |
| `game.log.debug.scriptvm` | false | true, false | More lines about running scripts |  |
| `game.log.resman.lookup-failures.enabled` | false | true, false | Names each file that was looked for and not found |  |

### Network

| Setting | Without you | May be | What it does | In the old file |
|---|---|---|---|---|
| `server.net.port` | 5121 | 1 to 65535 | The UDP port. Open it in the router | Game Port |
| `server.net.accept-relayed-connections` | true | true, false | Lets players in through a relay when no direct way works | Network Relays Enabled |
| `net.udp.window.timeout` | 60000 | 30000 to 300000 | Milliseconds without a sign of life until a player counts as gone | Player Connection Timeout |
| `net.http.disk-cache.enabled` | true | true, false | Keeps what it got over HTTP |  |
| `net.http.disk-cache.compression.enabled` | true | true, false | Packs it |  |
| `net.http.disk-cache.size` | 100 | 10 to 1024 | How large that store may get |  |
| `net.http.max-concurrent-connections` | 20 | 1 to 100 | Connections at once | Max Concurrent Connections |
| `net.http.ssl.require` | false | true, false | Only takes safe connections |  |
| `net.http.ssl.cabundle` | "" | text | A file with certificates of one's own |  |
| `net.http.ssl.capath` | "" | text | A folder with such certificates |  |

### Scripts and databases

| Setting | Without you | May be | What it does | In the old file |
|---|---|---|---|---|
| `campaigndb.storage.compression.enabled` | true | true, false | Packs what scripts keep in the campaign database |  |
| `sqlite3.busy-timeout.milliseconds` | 3000 | 0 to 60000 | How long a database waits for another who writes |  |
| `sqlite3.trace.profile.enabled` | false | true, false | Writes slow questions to a database into the log |  |
| `sqlite3.trace.profile.threshold-msec` | 800 | 0 to 60000 | From how many milliseconds on one is slow |  |
| `sqlite3.trace.stmt.enabled` | false | true, false | Writes every question to a database into the log |  |
| `nwscript.debugger.enabled` | false | true, false | Lets the script debugger in |  |
| `nwscript.debugger.address` | "127.0.0.1" | text | Where the debugger runs | Debugger IP Address |
| `nwscript.debugger.port` | 5122 | 1 to 65535 | Its port | Debugger Port |
| `nwscript.nwnx.handler.abort-script-without-nwnx` | true | true, false | A script stops at an NWNX call when there is no NWNX |  |

### Speed and memory

| Setting | Without you | May be | What it does | In the old file |
|---|---|---|---|---|
| `server.tweaks.2da-engine-cache-size` | 11 | 1 to 1000 | Tables of the game kept in memory | 2DA Engine Cache Size |
| `server.tweaks.2da-user-cache-size` | 10 | 1 to 1000 | Tables that scripts read with Get2DAString, kept in memory | 2DA Cache Size |
| `server.tweaks.game-obj-update-interval` | 200000 | 0 to 500000 | Microseconds between two updates to a player. Less is smoother and costs more |  |
| `server.tweaks.game-obj-update-interval-loading` | 20000 | 0 to 500000 | The same while an area loads |  |
| `server.tweaks.game-object-cache-size` | 16 | 12 to 20 | Size of the store of objects | GameObjectCacheSize |
| `server.tweaks.message-limit` | 400 | 400 to 65535 | Size of one update to a player |  |
| `server.tweaks.message-limit-loading` | 2000 | 400 to 65535 | The same while an area loads |  |
| `server.tweaks.power-saving.clients-required-to-disable` | 1 | 0 to 255 | From so many players on, the server no longer rests between its rounds | Clients Required To Disable CPU Sleep |
| `server.tweaks.resman.max-memory-usage` | 0.125 | 0.01 to 0.8 | Part of the memory for files of the game: 0.125 is an eighth |  |
| `server.tweaks.threaded-timers-resolution` | 100 | 1 to 1000 | How finely its timers count |  |
| `server.tweaks.use-threaded-timers` | true | true, false | Timers of their own |  |
| `taskmanager.threadpool.max-size` | 0 | 0 to 128 | Threads for work on the side. 0: it decides itself | Max Threadpool Size |
| `taskmanager.threadpool.max-mutex-wait-time` | 5000 | 100 to 100000 | How long one waits for another | Max Thread Mutex Wait Time |
| `instrumentation.tracy.enabled` | false | true, false | For the profiler Tracy |  |
| `instrumentation.tracy.port` | 8086 | 1 to 65535 | Its port |  |

**Given up.** The game itself lists these names as things of the past: `server.experimental.enhanced-pathfinding`, everything under `nwsync`, `nwscript.log.script-execution.enabled`, `nwscript.vm.profiling.enabled`, `net.http.ssl.verify.ocsp-stapling`, `io.mmap`.

**Not here, though people look for it here:**

- What Power Attack or Expertise give and take, and how many classes a character may have: the table `ruleset.2da`, in a hak. See [Tables and rules](tables.md).
- Whether one may rest or fight in one place: the settings of that area.
- Experience, and how long an hour is: the settings of the module.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| Power Attack goes off when one walks | `sticky-modes` is `false`, as the game comes | Step 3, in the file of the **server** |
| It is `true` and still goes off | It was written into a player's file, into `~~schema`, or the server wasn't started anew | The file of the server, above `~~schema`, then a new start |
| A changed line does nothing | The start line says something else, and wins | Take that word out of the start line |
| After your change nothing from the file seems to count | Perhaps a section stands there twice, or a `"` is missing: such a file is no proper TOML | Mend it. Or put the file aside: the server writes a new one with what the game comes with |
| Players come with characters that are far too strong | They bring their own | `mode = 0` under `[server.vault]` |
| The world begins anew every night | The last player left | `reload-when-empty = false` |
| All strangers are in one party | The game comes so | `one-party-only = false` |

## For agents

```python
look_up("combat modes go off when I walk")
read_2da("ruleset")
```

- **Combat modes: don't write a script for it.** Give the two lines, say that they belong into the server's own `settings.tml`, and that the server has to be started anew.
- Ask first whether they run a server, host, or play alone: it decides whose file counts. On the server of somebody else, only its owner can do it.
- Never print or copy a whole `settings.tml`: passwords stand in it. Look for the one line.
- `-servervault 1` and `mode = 0` are the same. It is the one pair that is turned around.
- Don't promise what a star marks.
- Nobody has tried yet whether a `settings.tml` in the folder `home` that `nwnx_server` makes is taken by the server in its container. Say so if you suggest it.

Where this is from: the game itself (its list of settings and its program `nwserver`), the wiki of the game about [the server](https://nwn.wiki/spaces/NWN1/pages/38176432/NWServer) and [its options](https://nwn.wiki/spaces/NWN1/pages/38175230/Game+Options), players [on Steam](https://steamcommunity.com/app/704450/discussions/0/1708438218852693191/) about the combat modes, and [NWNX](https://github.com/nwnxee/unified) for its two events.
