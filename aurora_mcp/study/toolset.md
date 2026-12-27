<!-- study: feature | 🪟 | A toolset of our own | Open a module, look at it in 3D, change a chest or a guard, undo it, check it and hand it over. No Aurora, no other editor, and no agent needed | none | toolset_guard.webp -->
# A toolset of our own

Double-click `toolset.cmd`, and a window opens in which you look after your module by yourself. It needs the game and nothing else: no Aurora toolset, no second editor, and nobody to talk to. Behind its fields stand the same tools that your agent uses, so both of you do the same things in the same way.

<div align="center">
<img src="../../docs/images/toolset_guard.webp" alt="The window of the toolset. At the left everything in the module as a tree, with a search above it. In the middle a village in 3D, and a guard stands in a ring of light. At the right are the guard's settings: name, race, faction, conversation. Above: Undo, Redo, Check and Hand over" width="100%">
</div>

**It works in a copy.** Your module `Millbrook.mod` stays as it is. What you change goes into `Millbrook_agent.mod` beside it, until you hand it over with your own yes.

## Say it like this

Here you say nothing, you click. This is what is there today:

| You want to | You do |
|---|---|
| Open a module | Click it in the list. The one that you changed last is at the top |
| Begin a new one | Give it a name and say in a few words what its first place is: "Tavern: a bar, a kitchen, stairs down" |
| Find something | Type it into the search at the top left: a name, a tag, a kind such as "door" |
| Look at an area | Click it. Drag to turn, scroll to come closer, and click on whatever stands there |
| Change something | Choose it, and change its settings at the right. It is written at once. There is no Save button, because nothing is ever unsaved |
| Take it back | **Undo**, or Ctrl+Z. Ctrl+Y does it again. Up to 200 steps |
| Know what is wrong | **Check**, or F9 |
| Play it | **Hand over**, which says where it lies and what opens it |

The settings have the names and the tabs of the Aurora toolset's windows, so what you know from there counts here. Names of appearances, sounds, factions and scripts come as lists with a search, and next to a color you see the color itself.

## Step by step

A chest that stands open, and a guard who should be harder to beat.

1. **Open it.** Double-click `toolset.cmd` and click *The Drowned Bell* in the list. The place where players begin is in front of you.
2. **Find the chest.** Type `chest` into the search and click it. The camera goes there, and a ring of light shows which one it is.
3. **Lock it.** On the tab *Lock* tick *Locked*, and write 22 at *Open Lock DC*. Both are in the module now.
4. **Make the guard harder.** Click him in the picture. On the tab *Classes* write `Fighter 6`. Hit points, skills and feats follow by themselves.
5. **Changed your mind?** One click on **Undo**, and he is as he was.
6. **Check.** Below the picture you read what is wrong, and what is worth a look although it may be on purpose. A click on a line leads to the thing.

<div align="center">
<img src="../../docs/images/toolset_check.webp" alt="Below the picture of the tavern lies the panel Check. The toolset finds nothing wrong and names two things that may be on purpose: Jars is empty, and no script fills it. Moonglow finds nothing wrong either" width="100%">
</div>

7. **Hand over.** It says which file it is and how you open it, in the game, in Aurora or in Moonglow. If you want it under the module's own name, it asks once and names the file. The old one stays beside it.

## What it can't do yet

It is the first part of a larger thing, and what is missing isn't shown as a gray button. Today you can't do these with your own hand in this window:

- put something new into an area, move it with the mouse, or take it away. By numbers it moves: *Location* has X, Y and the direction,
- paint the ground, or make a second area,
- write conversations and scripts. You can read them here,
- change feats, spells and the powers of an item. They are shown, and a line says so.

Your agent can do all of that in the same module meanwhile. [The whole list](../../docs/TOOLSET_PARITY.md) names each thing that the Aurora toolset and Moonglow have, and whether it is here already.

## When it goes wrong

<details>
<summary><b>"The toolset runs with Node.js, and there is none on this computer"</b></summary>

It asks whether it may fetch it: 36 MB from nodejs.org, into the folder `tools\node`, and nothing is installed into Windows. If you say no, only this window stays closed. All the rest works without it.
</details>

<details>
<summary><b>"The game isn't there"</b></summary>

Areas, people and sounds come out of your own Neverwinter Nights: Enhanced Edition. If it lies in an unusual folder, the page shows the line that belongs into `settings.txt`.
</details>

<details>
<summary><b>"Another program has written this module since it was opened here"</b></summary>

An agent or another toolset saved the same file. Nothing is written over it. Click **Read it anew**, and go on with what is in it now. None of your steps is lost, because each was saved at once.
</details>

<details>
<summary><b>The window doesn't open</b></summary>

`toolset.cmd` says an address in its own window. Open that in any browser: it is the same page. The address only works on this computer, and only as long as the toolset runs.
</details>

## For agents

1. The window is a client of this server, like you. A change by hand is `set_properties` or `edit_blueprint` with the names that you use, and `open_module(NAME, back_to="undo")` and `back_to="redo"` are its two arrows. You can call those, too: they take back the last step of the editor for files, whoever made it.
2. It runs a server of its own. Is the user in that window, and you in the same module? Then say so before you change something. Their window notices what you wrote and offers to read it anew, and yours refuses to write over what they saved: close the module without its changes, open it again, and do the last step once more.
3. What a person changes there is made at once and not shown first. That holds only for the server that the window has started. In yours, preview comes first as always.
4. What the page shows, you can read as resources. Nothing is written by them:

```text
aurora://modules              which modules there are, and which one is open
aurora://module               the open one as a tree: areas and what is in them, blueprints, conversations, scripts, quests, factions
aurora://settings/thing:thedrownedbell%2Fplaceable%2F3      all settings of one thing by tabs, with their choices. %2F stands for /
aurora://check/own            what is wrong, each line with the key of the thing. check/moonglow asks the other toolset, if it is there
aurora://handover             where the module lies, and what opens it
```

5. A field that the page shows as text only (feats, spells, properties of an item) is changed with `edit_blueprint` or `make_item`.
