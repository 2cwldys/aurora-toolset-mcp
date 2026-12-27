<!-- study: feature | 🗝️ | The game's own scripts | Say what shall happen. The game has about 4,000 scripts that have worked for years, and the one that fits is found and hung up | game_scripts, look_up, read_script | scripts_bar.webp -->
# The game's own scripts

*"The innkeeper opens his shop when somebody asks him."* Nobody has to write anything for that. The game brings about 4,000 scripts with it: small programs that its makers wrote for their own stories. They open shops, spring traps, fill chests and send a town home at night, and they have worked for years. Only finding the right one was hard, for they are called `x0_d1_stor_open` and the like. Now you say what shall happen, in your own words.

<div align="center">
<img src="../../../../docs/images/scripts_bar.webp" alt="A tavern with barrels and a torch: the innkeeper in a white apron stands behind a long table with mugs and a bottle, another man behind him" width="90%">
</div>

This is Bertil, behind the bar of the Red Lantern. Ask him what he sells and his shop opens, because a line of his talk does `x0_d1_stor_open`, a script that every copy of the game has already.

## One inn, seven wishes

| You say | The script | Where it hangs, and what it needs |
|---|---|---|
| "The innkeeper opens his shop in the talk" | `x0_d1_stor_open` | The line of his conversation after which it opens. A merchant's store has to be placed near him |
| "The players can sit on the stools" | `x2_plc_used_sit` | OnUsed of the stool |
| "An old man sits on this chair from the start" | `nw_c2_sitting` | OnSpawn of the old man. The chair has the tag `NW_CHAIR` |
| "The torch burns only at night" | `nw_o2_torchonoff` | OnHeartbeat of the torch |
| "The trap door leads down to the cellar" | `nw_o2_trapdoor` | OnUsed of the trap door. Its variable `Destination` holds the tag of the place where one arrives |
| "Treasure in the chest that fits the level" | `nw_o2_generalmed` | OnOpen and OnDeath of the chest |
| "Rats come out of the barrels" | `x2_am_makerat` | OnHeartbeat of a barrel |

You don't have to remember any of this. The answer says it each time, and your agent hangs the script up.

## Say it like this

| You say | What comes out |
|---|---|
| "everybody goes home at night" | The people of a place go home when it gets dark, and are back in the morning |
| "this line is only for elves" | A condition for the line. Dwarves, women, wizards, thieves, the stupid and the charming have theirs, too |
| "he says this only once" | A condition, and the script that remembers that he said it |
| "wake the skeletons when somebody steps here" | Bones that turn into a skeleton, a warrior or a chieftain |
| "a campfire that burns whoever stands in it" | A trap of fire, weak, medium, strong or deadly |
| "the monster blows up when it dies" | Two seconds after its death, and whoever is near gets hurt |
| "the guards attack me when I steal from this chest" | Whoever opens it has everybody of its faction against him |
| "heal the whole party" | Hit points for all, and curses, poison and disease are gone |
| "a guard walks his round" | Nothing to hang up: waypoints with the right names are enough, and the answer says which |
| "a dead man who can be searched" | A body with treasure in it, poor, medium or rich |

Long or short, with typing mistakes, as an order or as a story: say it as it comes. Two or three wishes in one sentence are answered one by one: *"he says it only once and gives me 100 gold"*.

## What happens then

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_game_scripts_tall.svg">
  <img src="../../../../docs/images/flow_game_scripts.svg" alt="Your wish is looked for among the about 4,000 scripts of the game. One that fits is hung up with what it needs. Only if the game has none, a new one is written and hung up" width="100%">
</picture>

More than 600 of these scripts were described by hand, those that builders use most, and each note was checked against the real script. What the others do is read from their code, on your own computer, when you ask for the first time. That takes a few seconds, once.

## Step by step

1. **Say what shall happen,** to whom and when: *"The trap door in the inn leads down to the cellar."*
2. **Read what was found.** The answer begins like this:
   ```
   the game's script nw_o2_trapdoor [set_properties("AREA > TAG", {"OnUsed": "nw_o2_trapdoor",
   "Useable": true, "Variable Destination": "WAYPOINT"})]: The first use opens it, the next one takes
   the player and all his companions down to another place. Needs: a waypoint, a door or a thing where
   they arrive: its tag stands in the variable Destination. Ready in the palette: Hidden Wall Door
   (nw_pl_hiddendr01), Hidden Trapdoor (nw_pl_hiddendr03).
   ```
   The part in square brackets is the call that does it. "Needs" is what has to be there besides. "But" says where a script ends, or what is easier. "Ready in the palette" are things that have it already.
3. **"Take it."** Your agent hangs it up and makes what it needs: a waypoint in the cellar, and the variable at the trap door.
4. **Say yes,** as to everything that is new.
5. **Play it.** Whether a script hangs in the right place, the agent can check. Whether it does what you had in mind, you see in the game.

Before you say yes to a talk, you can read it on the preview page. The script stands under the line that does it:

<div align="center">
<img src="../../../../docs/images/scripts_talk.webp" alt="The preview of the talk of Bertil. Under the line Have a look, then, a small mark says: does x0_d1_stor_open" width="80%">
</div>

## What the game doesn't have

Not everything is there, and then you are told so. *"A lever opens the door at the end of the hall"*:

```
None of them can open, close, lock or unlock a door or a chest from somewhere else. This leads to what a script of your own needs for it.
```

Then your agent writes one, as before. The same is true for a certain amount of experience, for a door that closes again by itself, for a key that somebody asks for, and for about fifty other wishes that people often have. Some of them need no script at all, and the answer says what does it instead: a door with a key, a trap from the palette, a creature of the faction Hostile.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| Nothing happens when I click on it | It can't be used, or it is "Static" | *"Make it usable"* |
| Nothing happens at all | What stands behind "Needs" is missing, or its tag is spelled differently | *"Check what the script at the trap door needs"* |
| It happens to everybody, not only to players | Some scripts for triggers don't ask who comes | *"Only for players, and only once"*, and one that does is looked for |
| He gives 100 gold, and I wanted 25 | The number is fixed in the script | *"Make one like it with 25"*: your agent reads it and writes a new one |
| It is something else than I meant | The words fit several | Say who does it and when: *"the player sits down when he clicks on it"* |
| "Nobody has described it by hand" | It was read from the code, and nobody has tried it | Try it before you rely on it |
| The creature has forgotten how to fight | A script was hung at one of the events that steer it | *"Give it back its usual scripts"* |

## For agents

- **Ask before you write a script,** one call with the user's own sentence. Don't cut it into words, and don't put `where` to it:

```python
look_up("the innkeeper opens his shop in the talk")
```

- **The call in the brackets is ready** except for what is in capitals and "..". For the inn above:

```python
set_properties("Red Lantern > STOOL", {"OnUsed": "x2_plc_used_sit", "Useable": True})
set_properties("Red Lantern > TRAPDOOR", {"OnUsed": "nw_o2_trapdoor", "Useable": True, "Variable Destination": "WP_CELLAR"})
write_conversation("innkeeper", [{"text": "Have a look, then.", "do": "x0_d1_stor_open"}])
```

- **Never invent the name of a script.** One that isn't there does nothing, and nobody says so.
- **Pass on "Needs" and "But"** in plain words. They are what the user would find out in the game otherwise.
- **"None of them can ..." is an answer, too.** Write the script with `make_script`, after the call in its brackets.
- **To see how the makers did it:** `read_script("a torch that burns only at night")` finds the script and shows it. It belongs to them: learn from it, and write your own.
- More in `guide("game_scripts")`.

**A local agent** needs nothing besides: `look_up` is always at hand, and the answer holds the whole call.
