<!-- study: feature | 🚑 | Something is broken | A module that won't open, an area that is gone, a door to nowhere: what is wrong, what mends it, and what that costs | triage | triage_after.webp -->
# Something is broken

The power fails while a module is saved. A hak was deleted. Somebody renamed a door. Next morning the module won't open, or players stand in front of a door that does nothing.

Say so. You are told what is broken, how bad it is and what mending it costs, before anything is changed.

> [!NOTE]
> **Your own module is safe.** All work is done in a copy beside it, `NAME_agent.mod`. The first lines of the answer say whether your own file is still as it was when the copy was made.

<div align="center">
<table><tr>
<td width="50%"><img src="../../docs/images/triage_before.webp" alt="A large room seen from above: a bare wooden floor, two fireplaces, and a few chairs along the walls" width="100%"><br><sub>What was left of the chapel: a room with the fireplaces and chairs that belong to its walls. The file with all that stood in it was gone.</sub></td>
<td width="50%"><img src="../../docs/images/triage_after.webp" alt="The same room with a blue runner between rows of pews, banners, statues, an altar with candles and a priest in white" width="100%"><br><sub>Mended. All of it is back, to the last candle.</sub></td>
</tr></table>
</div>

## Say it like this

| You say | What happens |
|---|---|
| *My module doesn't open any more.* | It looks into the file, also where the game and the toolset give up |
| *Something is broken. What is it?* | The same for the module that is open, or was worked in last |
| *The cellar is gone!* | It looks for the cellar in the earlier saves |
| *The door in the hall leads nowhere.* | It says which door was meant, and where that one stood last |
| *Did you break anything?* | An honest list, also of what was broken in your own module before |
| *Check it with Moonglow, too.* | The same look, and what [another toolset](extras.md#let-moonglow-look-over-your-module) says to the same file |
| *Mend all of it.* | Everything that is safe. What you have to decide is asked |
| *Only the first two.* | Those two |
| *No. Go back to how it was at 22:41.* | All of it goes back, and you are told what that undoes |

## Step by step

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../docs/images/flow_broken_tall.svg">
<img src="../../docs/images/flow_broken.svg" alt="It looks, you are told, you say yes, it mends in a second file, looks again, and only then your copy is replaced" width="100%">
</picture>
</div>

**1. It looks, and changes nothing.** What it finds comes in this order:

| | For example |
|---|---|
| **What stops it from opening** | the file is cut off, an area lacks one of its files, a hak isn't installed, players begin in an area that isn't there |
| **What players would run into** | a door to nowhere, a script that doesn't compile, an encounter that calls a creature that is gone, a conversation without a beginning |
| **What only looks odd** | a palette that lists what is gone, a chest that is empty, a seam in the ground, a door that leads only one way, a name whose [color](colors.md) never ends |

**2. You are told.** The agent got this for the chapel above. A hak and a script were broken besides, all of it on purpose and right after it was saved, so an earlier save is no minute old:

```text
dawn_agent.mod, the agent's copy, in which all work is done, saved 2026-12-27 00:06:33 (0 minutes ago). CAN IT BE OPENED? NO: 2
  things below stop the game or the toolset.
THE USER'S OWN MODULE dawn.mod: UNTOUCHED, as it was when the copy was made.
WHAT STOPS IT FROM OPENING: 2
  1. chapelofthedawn.git is missing
     Mend: triage(mend="1"): it comes from the user's own module, saved 2026-12-27 00:06:33 (0 minutes ago). What was changed in
     it since then is lost
  2. Haks that aren't installed: stained_glass
     Mend: triage(mend="2"), by its number alone: stained_glass is no longer asked for, and what came from there is missing for
     good. Better: ask the user for the file, it belongs into the game's folder hak. install_custom_content(...) takes a download
WHAT PLAYERS WOULD RUN INTO: nothing that a look at its files can find
WHAT ONLY LOOKS ODD: 1
  3. bell.nss isn't compiled, and nothing asks for it, for it has a mistake: bell.nss(4): ERROR: NO SEMICOLON AFTER EXPRESSION
     Mend: read_script("bell") shows it, change_script("bell", ...) mends the line, compile_script("bell") tries it
OR ALL OF IT GOES BACK, which also undoes what is fine:
  open_module("dawn", back_to="2026-12-27 00:06:33"): as it was 0 minutes ago. That takes back the script bell
NEXT: tell the user in plain words what is broken, and what mending it costs. After their yes: triage(mend="all") mends 1.
By its number alone, for the user has to decide it: 2.
With the tools that are named, or by the user: 3.
```

**3. You say yes,** to all of it or to some.

**4. It is mended in a second file.** That one is looked at again from the beginning. Only if nothing in it is worse than before does it take the place of the copy. How it was is kept, too.

> [!TIP]
> **It mends the part and leaves the rest.** Going back to an earlier save undoes everything since then. This takes the one area that got lost out of the earlier save, and your evening's work stays.

## What it does for each kind

<details>
<summary><b>The file is cut off, or a part of it is damaged</b></summary>

Every part that is whole stays. A part that isn't comes from the latest save that has it whole. If the list of what stands in an area is broken, all that can still be read of it stays, thing by thing, and only
the broken list comes from the save. If there is no earlier save at all, an area without its list of things opens again, but empty: what stood in it can't be invented.
</details>

<details>
<summary><b>An area is gone</b></summary>

If the module still lists it and an earlier save has it, it comes back. If no save has it, it is taken off the list, so that the rest can be played. If it is there and only the list forgot it, it is put on
the list again.
</details>

<details>
<summary><b>A door leads nowhere</b></summary>

If the door on the other side got another name but still leads here, the two are joined again. Otherwise you are told where the missing door stood, and the agent asks where this one shall lead.
</details>

<details>
<summary><b>A script doesn't compile</b></summary>

If it only was never compiled, it is compiled. If it has a mistake, you get the line and the compiler's own words, and the agent mends that line with you. An earlier save may have a version that worked: it comes
back only if you say so, for what you changed since then would be lost.
</details>

<details>
<summary><b>A creature, chest or item has no blueprint any more</b></summary>

It comes back from an earlier save. If there is none but a guard of that kind still stands somewhere, the blueprint is made from that guard.
</details>

<details>
<summary><b>A hak is missing</b></summary>

That is for you: put the file into the game's folder `hak`, or say where it can be downloaded. Only if nobody has it any more can the module stop asking for it, and what came from there is missing for good.
</details>

## A second opinion

[Moonglow](https://github.com/jadzziaa/moonglow-toolset) is another toolset for the same modules, made by other people. It knows things that this check doesn't look for, and the other way round. If you have [fetched it](extras.md), it reads the same file each
time, without a window, and its lines stand below the others:

```text
MOONGLOW, another toolset, has read the same file: 2 hints. A hint may be meant so. These have no number: mend them with the
tool for that thing.
  Hint: the sound Whispers: Sound al_pl_whispers.wav is stereo, which the game does not play from a positional sound (make it
  mono, or the sound area-wide) (it stands at 15.06, 75.83 in oldcrypt)
  Hint: whispers.uts: Sound al_pl_whispers.wav is stereo, which the game does not play from a positional sound (make it mono, or
  the sound area-wide)
```

That is a real answer: a crypt that we had made whispered beside its tomb, and nobody would have heard it. Since then such a sound gets a [copy with one channel](../libraries/sounds/study/sounds.md).

You need neither it nor the Aurora toolset. It is 63 MB, and it only comes if you start `tools\install_moonglow.cmd` yourself. A large module with large haks may take it some minutes. Then the answer says that it still reads, and the next look has the
rest.

## When it goes wrong

| What you see | What to do |
|---|---|
| *MOONGLOW ... was asked, too. Moonglow couldn't look at it* | The reason stands behind it. All else in the answer counts without it |
| *Nothing was changed: with that, something else would be broken* | Mend the faults one by one, by their numbers. The one that is in the way shows itself |
| *... has the file open, and would write over what is mended* | Close the module in that program first |
| It finds nothing, and the game still stumbles | It reads files and can't play. Tell the agent what you saw and where you stood. A quest that can't go on is found by reading its scripts |
| Your own module is broken, too | Then it was so before the copy was made. The copy is mended. After you have played it, `update_original` puts it in the place of yours, with a backup |
| There is no earlier save | Backups begin when an agent first opens a module. Look for a copy of your own: a mail, a stick, the folder of a friend |

It was tried on modules that were broken on purpose, in some thirty ways. No mended module has been played in the running game yet, or opened in the real toolset.

## For agents

1. **`triage()` before all else** when the user says that something is broken, lost or won't open. Not `open_module`, no undo, no new area in place of the old one. `triage(module="dawn")` if none is open. It only reads.
2. **Tell it in plain words, and ask once.** Their own module first, then what is broken, then the price: "Your own module is untouched. The chapel has lost everything that stood in it. I can take it from 22:41;
   you would lose what we changed in the chapel since then. Shall I?"
3. **`triage(mend="all")`** after their yes, or `triage(mend="1, 3")`. A number means the fault that was told under it, also if the file has changed since. Without a look before, nothing is mended.
4. **"By its number alone"** stands where the user has to decide: ask about that one by itself.
5. **A fault with another tool** is yours: `link_areas("hall", "HALL_DOOR", to_area="cellar", to_tag="STAIRS")`, `change_script(...)`, `set_properties(...)`. Then `save_module()` and `triage()` again.
6. **"Check it with Moonglow"** is `triage()` as well: it asks Moonglow by itself where it is installed. If it isn't, the answer offers it once. Never start its script yourself. Its hints may be meant so, or be the game's own: say which of them
   matter.
7. **Report what the last look says,** and not more. "Nothing that a look at its files can find" doesn't mean that the module plays well.

A local model gets the tool as soon as the user says words such as *broken*, *won't open* or *leads nowhere*. The answer names each next call with its values, so a small model only has to copy it.

What it looks for is in `aurora_mcp/checkup.py`, what mends it in `aurora_mcp/triage.py`. A new kind of fault needs a sentence in the first and a row in `RULES` of the second; a test fails if one is without the other.

See also [What a module is made of](module_files.md) and [Ways and doors](ways.md).
