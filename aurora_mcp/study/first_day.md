<!-- study: journey | 🚪 | I just downloaded it. What do I see first? | From the folder on your disk to the first thing that stands in your module: what opens, what it says, and what to click or say | none | drowned_bell.webp -->
# I just downloaded it. What do I see first?

A folder with a lot in it. You don't have to read it. There are two ways in, and you can take both: **you say what you want**, or **you open a window and click**.

<div align="center">
<img src="../../docs/images/drowned_bell.webp" alt="The preview page: a tavern called The Drowned Bell with a long table and lanterns. A woman in a long dress and a man in armor stand in rings of light because they are new. Below, a line to write what should be different, and the button Make it" width="100%">
</div>

## Before you begin

You need Windows and your own Neverwinter Nights: Enhanced Edition. The Aurora toolset is used where it is there, and modules are built without it where it isn't. Python is in the folder already. Setting up needs no internet and no administrator rights.

## 1. Set it up, once

Double-click **`setup.cmd`**. A black window opens and says what it does: it checks the Python that came along, unpacks it into the folder `runtime`, installs the packages that came along, and looks for your game. At the end you read `Done`. Nothing outside this folder was changed.

If it can't find your game, it asks you where it is. [More about that](../../docs/SETUP.md#if-the-game-isnt-found).

## 2. The way with words

Double-click **`connect.cmd`**, which adds it to Claude Code, and start a new Claude session. Then ask for something:

```text
A tavern by the harbor, with a woman behind the bar and a guard at the door.
```

**A page opens in your browser.** It shows the tavern with the things of your own game. Nothing of it is made yet. Fly through it and write what should be different, or press **Make it**.

<div align="center">
<img src="../../docs/images/oak_barkeep.webp" alt="Behind the bar of a tavern stands a barkeep with red hair in a brown dress, in a light that marks her as new; on the bar are candles, a bottle and mugs, and in front of it stools" width="100%">
</div>

You need no module for it: a new one is made. Do you want one of your own? Say its name. It is opened as a copy, `NAME_agent.mod`, and your own file stays as it is.

[All about that page](previewer.md). No Claude account? [The local agent](../libraries/helper/study/helper.md) runs on your own computer.

## 3. The way with your hands

Double-click **`toolset.cmd`**. It needs no agent. If Node.js isn't on your computer, it says how large it is and fetches it only after your yes.

The first thing you see is **your modules**, the one that you changed last at the top, and below *A new module*: a name, and a few words for its first place. Click one, and it stands there as a tree at the left, in 3D in the middle, and the settings of what you choose at the right.

<div align="center">
<img src="../../docs/images/toolset_guard.webp" alt="The window of the toolset. At the top the menus File, Edit, View, Make, Tools, Play and Help, below them a bar with big buttons, at the left everything in the module as a tree. In the middle a tavern with its walls cut off: Marta Reed in a green dress stands in a golden ring before the kegs, among tables and stools. At the right are her settings: name, tag, race and gender, and buttons to hear her voice, to give her a quest or to shape her face" width="100%">
</div>

**Stuck?** Choose **Help > How do I ...?** at the top and type a word, such as `tavern`. The pages that fit are named while you type. In the preview page the same button is called **Search**.

[All about that window](toolset.md).

## 4. Keep it, or take it back

- **Undo**, or say it: *"take the last step back"*.
- **Ctrl+Alt+End** stops the agent at once, from any program.
- **Play it.** By hand: **Hand over**, then **Play it in the game**. Neverwinter Nights starts with your module. With words: say when you are happy, and only then your own module is replaced, with a backup beside it.

## What you can ask for next

Anything that stands below [What can be built](../../README.md). A small taste: armor and weapons that you [model in Blender](../libraries/equipment/study/slot_by_slot.md), which everybody in your module can wear.

<div align="center">
<img src="../../docs/images/modeled_worn.webp" alt="An elven woman from the front and from behind in steel plate with a long blue cloak and a round shield, and a dwarf in leather armor with a heavy stone hammer" width="100%">
</div>

## Where to go from here

| You want to | Read |
|---|---|
| Build a whole evening at an inn, step by step | [An inn](inn.md) |
| Know what you can say and see | [See it first](previewer.md) |
| Change things by hand | [A toolset of our own](toolset.md) |
| Build with no Aurora toolset | [Build without the toolset](without_the_toolset.md) |

## For agents

1. A first request needs no setup from the user beyond `setup.cmd` and `connect.cmd`. Call `guide("start")` first.
2. Show before you make: the preview is the answer to a new wish, and `make_it` comes after their yes.
3. What the user sees in their first minute is not proven by you unless you looked at it. Say what was checked.
