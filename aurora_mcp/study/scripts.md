<!-- study: system | 📜 | Scripts, written and checked | What a door says when the key is missing: written, compiled with the game's own compiler, set on its event and read back | make_script, write_script, change_script, compile_script, scripts, nwscript, recipes, events, script_help, web | flow_scripts.svg -->
# Scripts, written and checked

Doors that ask for a key, chests that fill again, a guard who comes back: that is NWScript. You say what should happen, the agent writes it.

## Why it is like that

A script that compiles is not yet a script that works. It only runs when it is set on an **event**, such as a door's *failed to open*. And only the game tells whether it does what you meant. So the steps are kept apart: write, compile, attach, check, and then you try it.

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../docs/images/flow_scripts_tall.svg">
<img src="../../docs/images/flow_scripts.svg" alt="From your wish to a script: it is written, the compiler checks it, a wrong line is mended and compiled again, then it is set on an event and read back" width="100%">
</div>

## How it works

**Look first.** The game has thousands of scripts that have worked for years. Say what shall happen, and one that does it already is named, with the call that hangs it up:

```python
look_up("the merchant opens his shop in the talk")
```

Only what the game has nothing for has to be written.

**Write.** `make_script` puts in all of the code, compiles, saves and compares.

```python
make_script("rc_door_fail", """void main() { object oPC = GetClickingObject();
    if (GetItemPossessedBy(oPC, "KEY_CRYPT") == OBJECT_INVALID)
        { FloatingTextStringOnCreature("The door needs an iron key.", oPC, FALSE); return; }
    SetLocked(OBJECT_SELF, FALSE); ActionOpenDoor(OBJECT_SELF); }""")
```

**When somebody walks there.** *"The ghost speaks when a player comes up to the altar"* takes a piece of ground, a trigger. Nobody sees it in the game, and the page shows it as a low fence of light.

```python
place("Crypt", [{"kind": "trigger", "what": "Ghost at the altar", "next_to": "Altar", "size": [6, 4], "tag": "T_ALTAR"}])
set_properties("Crypt > T_ALTAR", {"OnEnter": "ghost_speaks"})
```

**When it does not compile,** the answer shows the line, the code around it and the likely cause. A missing `;` is reported one line too low, and the compiler shows only the first error. Change only what is wrong:

```python
change_script("rc_bad", [{"old": "GetClickingObject()\n", "new": "GetClickingObject();\n"}])
compile_script("rc_bad")
```

Below stands where to read more: the guide `nwscript` and its page of the wiki. Does the same script fail the same way a second time, the answer brings one thing more: a note of yours about that message, a known pitfall, or what to look at next.

**Never guess a name.** `look_up` answers from the user's own game, so the names fit their version. A wrong name gives the right ones: *"CreateObjekt"* answers with `CreateObject`.

```python
look_up("make a creature sit", where="functions")
```

**Read the game's own.** `read_script("nw_c2_default7")` shows what happens when a creature dies. The game's files are never changed: your module gets its own version.

## Add to it

Ready recipes, compiled with the game's compiler, are in `guide('recipes')`: a chest that fills again, a door with a key, a party that must be gathered, a creature that comes back. None of them has been run in a game. `guide('events')` lists every event with its field and what you may call there. `save_note("script TOPIC: ...")` keeps on your computer what you checked, and `look_up` finds it from then on.

## When it goes wrong

- **Nothing happens in the game.** The script is not on an event. Set it in the object's properties.
- **A spawned thing is missing without any error.** A wrong blueprint name gives nothing back: test it.
- **The creature stands around after a change.** The default scripts are the creature's mind. Call them from your own with `ExecuteScript`, don't just replace them.
- **A name with more than 16 characters.** Script names have at most 16, in small letters.

## For agents

- `guide('scripts')`, `guide('nwscript')`, `guide('events')`. Ask `look_up` before you write a function from memory.
- Compiling only proves that it is valid. Say that it has to be tried.
- Don't copy long parts of the game's scripts into other projects: call them or write your own.
- More to read online is in `guide('web')`. Opening a page needs the user's yes.
