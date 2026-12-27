<!-- study: system | 🔀 | One engine, two editors | The same words build through the Aurora toolset or in the files alone, and other programs may look over the result | none | flow_editors.svg -->
# One engine, two editors

*"A tavern with a cellar, and somebody who sells torches."* Who puts that into your module? There are two hands for it. One is the Aurora toolset, which works behind your windows. The other is an editor for files: it
writes into the file of your module and opens no window at all. Your words, the previews, your yes and all libraries are the same for both.

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../docs/images/flow_editors_tall.svg">
<img src="../../docs/images/flow_editors.svg" alt="Your words go to the engine, which plans on files. After your yes the Aurora toolset or the editor for files brings it into the module. Then the saved file is read back and checked, and Moonglow may look at it, too" width="100%">
</picture>
</div>

## How it works

The engine plans on files, always. Only the last step needs a hand, and this says which one:

| | The Aurora toolset | The editor for files |
|---|---|---|
| **When** | Always, if it is installed and you say nothing | You said *"build without the toolset from now on"*, or there is no toolset on this computer |
| **What you see** | Its windows, behind yours, with an orange frame | Nothing. The preview page shows what is planned and what was made |
| **What it needs** | The toolset, which comes with the game for Windows | The game |
| **How it saves** | *File > Save*, and the file is looked at | After each step: a new file beside the old one, read once more, then it takes the old one's place |
| **One step back** | An earlier save | Each of the last 200 steps, as long as the module is open |
| **What it can't do** | Nothing that it has a window for | Clicks, menus and forms. The agent is told which tool does the same work here |

You can change that in any talk: *"build without the toolset from now on"*, and *"use the toolset again"*. A module that is open stays where it is until it is closed. [How to build without it](without_the_toolset.md) tells the rest.

> [!NOTE]
> **It is the same file.** What one of them has made, the other opens. The real toolset has opened a module that was made in files alone, changed one thing of each kind, built it with "No errors found" and saved it, and nothing was lost.
> Nobody has played such a module yet.

## Why it is like that

The first tools of this project pressed buttons. Each knew which window of the toolset it needed, so without that window it was of no use. Now a tool only says **what shall be in the module**, and whoever has the module open brings it there.

- **A result is asked for, no clicks.** "This area with these eleven things" is one sentence for both. The toolset needs an import and three windows for it, the editor for files one step.
- **The saved file is the proof.** The checks read the `.mod` and trust nobody, whoever wrote it.
- **A library knows nothing of it.** If you [bring one along](your_own.md), it works with both, and the check says so if it asks for a window.

## Who looks it over

Writing and checking are two things. You need none of these, and each may look without the others:

| | What it finds | How |
|---|---|---|
| **Our own check** | What is cut off, missing or can't work: a door to nowhere, somebody in a wall, a script that doesn't compile | *"Is anything broken?"* See [Something is broken](broken.md) |
| **The Aurora toolset** | What its *Build Module* finds | The agent opens it there, if it is installed |
| **[Moonglow](https://github.com/jadzziaa/moonglow-toolset)** | What other people have learned about the game: tables, sounds, models, names | *"Check it with Moonglow, too."* It is [an optional download](extras.md) of 63 MB, and no window opens |

It pays. Moonglow noticed that a whisper beside a tomb would never be heard, since the game plays only sounds with one channel from a spot. Our own check knows that now, too.

## Moonglow as a window

Moonglow is a checker here, and not a third hand. For most of what one wants of it, it needn't be one: its [manual](https://github.com/jadzziaa/moonglow-toolset/blob/main/docs/manual/03-modules.md#changes-made-outside-moonglow) says that it reads a module
again by itself when another program has saved it. So it could show what the agent builds in the files, a moment later.

> [!IMPORTANT]
> **That hasn't been tried yet.** If you want to be the first: open a module that you can spare in Moonglow, say *"build without the toolset from now on"*, open the same one with your agent, and let it add a chair. Save on one side only. If you save in Moonglow while the agent has the
> module open, its next step writes nothing and tells you so.

## When it goes wrong

| What you see | What it means |
|---|---|
| *This is done in a window of the toolset ..., and ... has none* | This tool clicks, and there is nothing to click. The answer names the one that does the same work in the files |
| *another program has changed ... since it was opened here, so nothing was written over it* | You, or somebody else, saved the module meanwhile. Say which of the two shall count. If it is the file, the agent opens it anew |
| You said *"without the toolset"*, and the toolset still has the module | It stays there until it is closed, so that nothing of yours is lost. The next module opens in the files |
| *MOONGLOW ... couldn't look at it* | The reason stands behind it. Nothing that was built depends on it |

## Add to it

**A third editor** is one class. All that the engine asks of one stands in `aurora_mcp/editors.py`: is it here, open a module, bring this in, save, close. It comes as a [library](your_own.md) and appends itself to `editors.EDITORS`. Then
`aurora_mcp/test_editors.py` goes through every name that the engine asks for. [The table of all of them](../../docs/ENGINE.md#editors) says what each of the two that are there answers.

**One more that looks over a module** is a function in `aurora_mcp/whatswrong.py`. It gets the file and gives back sentences, each with the thing that it is about.

## For agents

1. **Don't ask which editor it is.** `new_area`, `place`, `furnish`, `link_areas`, `set_properties`, `make_person` and all libraries work with both. The answer of `open_module` says who has the module.
2. **A tool that says it needs a window** names what does its work here. Take that, and don't look for a way around.
3. **The user wants the other one?** `prefer("editor", "files")` or `prefer("editor", "aurora")`, and it counts from the next module that is opened.
4. **"Check it with Moonglow"** is `triage()`. It asks Moonglow by itself where that is installed.
5. **Which tool does all of its work without the toolset** is [measured, line for line](../../docs/WITHOUT_TOOLSET.md). What our own window has of Aurora and Moonglow [stands here](../../docs/TOOLSET_PARITY.md).
