<!-- study: system | 🏗️ | One engine, many libraries | The engine knows how to build. The libraries know what. Why it is like that, and how yours gets a place beside them | guide, start | -->
# One engine, many libraries

There are two kinds of knowledge in this project, and they are kept apart.

**The engine knows how to build.** It drives the Aurora toolset without your mouse, reads and writes the game's files, makes backups, asks for permission, shows everything first, and checks afterwards what really stands in the module. It has never heard of a tavern or a goblin.

**The libraries know what to build.** One knows how a tavern is furnished, another what a dwarf wears, a third how a wolf sounds. Each is a folder of its own, with its own words, tables, guide and tests.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_engine_tall.svg">
  <img src="../../docs/images/flow_engine.svg" alt="A shelf with a book for each library: rooms, people, equipment, weapons, things, monsters, tilesets, sounds, and an empty one for yours. All stand on the engine, which has the toolset, files, backups, safety, preview and checks" width="100%">
</picture>

When you say *"a tavern with a dwarf who sings"*, the engine makes the area, `rooms` puts the bar and the tables in, `people` makes the dwarf, `equipment` dresses him, `life` lets him sing, and `speech` lends him a voice. You never have to know any of these names.

## Why it is like that

- **Nothing old breaks when something new comes.** A library can't change the engine or another library. If yours has a fault, it is left out, everything else goes on working, and the agent says why.
- **Everybody can bring something.** A theme, a world, a project of your own: that is one folder. Nothing else has to be touched, and nobody has to understand the whole.
- **What the engine learns, all of them can do.** Since it shows things before they are made, every library does. Since it speaks to local models, every library does that, too.
- **Small models don't drown.** A library's tools only stand in front when somebody says one of its words. Twenty libraries cost a small model hardly more than two.

The engine is always first. If a library needs something that others could use as well, it goes into the engine, as a hook, and never the other way round. A test holds that: no file of the engine imports a library.

## How it works

| Step | What happens |
|---|---|
| 1. You say something | The words of your sentence decide which libraries are asked. "Loot" calls `levels`, "horns" calls `bodies` |
| 2. Each takes what it understands | `equipment` takes "in a brown dress" out of the sentence and hands the rest on. What nobody understood is told: *Not used: 'green hat'* |
| 3. It is made on a stage | That is a copy of your module in memory. All tools see it as if it was there, and your module knows nothing of it |
| 4. You see it | The engine draws it on the [preview page](previewer.md) |
| 5. You say yes | The engine makes it, in the agent's copy of your module. A step that the toolset refuses is tried another way |
| 6. It is checked | The engine reads the saved module and compares it with what was wanted. Only then it says "done" |

**A hook** is a place in the engine where a library hangs itself up. When an area was made, the engine calls everybody who hangs at `jobs.MORE`, and `villages` puts its cottages around the well. The engine doesn't know who they are. [All hooks](../../docs/ENGINE.md#hooks-where-a-library-hangs-itself-up) stand in a table, each with an example.

**Who is there?** These are the libraries of today:

| What for | Libraries |
|---|---|
| Places | `rooms`, `villages`, `tilesets`, `levels`, `scaling`, `waypoints`, `loading` |
| People and creatures | `people`, `equipment`, `bodies`, `life`, `speech`, `portraits`, `monsters` |
| Things | `things`, `weapons`, `sculpting`, `textures`, `sounds` |
| Rules and scripts | `rules`, `recipes`, `scripts`, `nwnx` |
| The work itself | `wishes` compares your words with what was made, `memory` keeps what was decided, `helper` gives small jobs to a local model |

## Add to it

You don't have to be a programmer. An agent can write a library with you, and these two commands tell it and you what is still missing:

```
runtime\python.exe aurora_mcp\shelf.py new lanterns      makes one that works at once, with a tool, a guide, tests and a draft of its wiki page
runtime\python.exe aurora_mcp\shelf.py check lanterns    says in plain words what it still lacks
```

1. **Say what it is for in one sentence.** "Lanterns that go on at dusk." If you need two sentences, it may be two libraries.
2. **Write what people will say.** Ten sentences, as a player or a builder would say them. They become the words that call for it, and the tests.
3. **Take what is there.** Colors, materials, models, places in a room, the preview: the engine lends all of that. The table of what it lends is in [The engine, and what a library may use](../../docs/ENGINE.md#what-the-server-lends-bench).
4. **Let it show itself.** New things are drawn by themselves. For a light or a sound your library says how it is shown.
5. **Keep one result for each tool.** From then on everybody notices if it comes out differently.
6. **Send it,** if you like: [A pull request that gets in](pull_requests.md). Or keep it for yourself: [Make it your own](your_own.md).

## Small things

- **[No library knows which program has your module open.](editors.md)** It says what shall be in the module, and one small part of the engine does that in the Aurora toolset: the only part that knows buttons and windows. So another toolset can be added as a library, too, and all the others work with it from the first day. What such a program has to be able to do stands in one table: [Editors](../../docs/ENGINE.md#editors).
- **Whether a module comes back whole is measured.** A module that is made here has to open in every toolset, and to come out of it as it went in. One command compares both files, field by field and to the last bit, and says in words what is lost, changed or new: `runtime\python.exe aurora_mcp\roundtrip.py BEFORE.mod AFTER.mod --toolset aurora`. With one file alone it goes through our own hands: it is opened as files, each one is taken apart and packed again, and saved. All 22 modules that come with the game went that way. They hold 52,563 files, 11,495 of them were taken apart, and not one field in them was another one afterwards.
- **What others found out is at hand, too.** The makers of [Moonglow](https://github.com/jadzziaa/moonglow-toolset), another toolset for the same modules, wrote down how the game really behaves, and how they checked it. Fetch it once, see [other people's projects](../../submodules#moonglow-for-what-its-makers-found-out), and ask: *"What does Moonglow say about haks over 2 GB?"* An agent asks with `look_up("haks over 2 GB", where="moonglow")`. A plain `look_up` finds it, too.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| `guide('start')` says that the library lanterns has a fault and was left out | The reason stands right behind it. Everything else goes on working | `shelf.py check lanterns` says where |
| Two libraries want the same words | Both understand "a lantern of steel" | Neither takes it, and you are asked. Make the words of yours narrower |
| A tool of yours says that the area isn't there | You called something of the engine too early | `bench.first("new_area", name=...)`: the engine makes it first, within the same call |
| The check "Engine and libraries" is red at a file of the engine | It imports a library: the knowledge went to the wrong side | Hang it up in a hook, or hand it over as an argument |
| It worked, and was gone after the yes | It left something behind on the stage, or took dice | Give the same each time. What is made is what was shown |

## For agents

- `guide("who")` says which library does what, made from what they say about themselves. It is always right, and this page may be a day behind.
- Don't look for "the right library". Call the tool of the engine or the one that `guide('start')` names, with the whole sentence: what the one can't use, goes to the one that can.
- Reading the project's own code to change it? First [What a library may use](../../docs/ENGINE.md), then the library `nwnx`: it is small and whole.
- Ask one thing before you write a file: *would another library want this, too?* Yes: engine, as a pull request of its own. No: library.
- Never copy a function out of the engine because it is nearly right. Say what is missing, and let the engine learn it.
