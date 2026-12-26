<!-- study: system | 🗃️ | What a module is made of | Areas, blueprints, haks, tables and texts, and how each is read, written and checked | verify_field, verify_object, verify_script | flow_files.svg -->
# What a module is made of

A `.mod` file is a box with many small files in it. The server reads them to prove what was done, and writes some of them to save thousands of clicks.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_files_tall.svg">
  <img src="../../docs/images/flow_files.svg" alt="A planned area goes through handover.py to the Aurora toolset, which saves NAME_agent.mod, and module_check.py reads it. A hak of our own with tables, models and texts is used by the toolset" width="100%">
</picture>

| File | What is in it |
|---|---|
| `module.ifo` | The module's settings: its areas, where players begin, its haks, its scripts |
| `.are` | The ground of an area: tileset, tiles, light, weather |
| `.git` | What stands in the area: people, things, doors, triggers, waypoints |
| `.gic` | The maker's comments on them |
| `.utc` `.uti` `.utp` `.utd` | Blueprints of creatures, items, placeables, doors |
| `.ute` `.utm` `.uts` `.utt` `.utw` | Blueprints of encounters, stores, sounds, triggers, waypoints |
| `.dlg` | A conversation |
| `module.jrl` | The journal: each quest and what players read at each of its steps |
| `repute.fac` | The factions, and who likes or hates whom |
| `.nss` `.ncs` | A script, and the compiled script that the game runs |
| `.itp` | The lists of the palettes |

Beside the module lie **haks**, with models, pictures and `.2da` tables, and at most one **.tlk** with texts of its own.

## Why it is like that

The toolset is the program that knows what a sound module looks like, so it saves the module. Where clicking would take an hour, such as an area full of furniture, the files are written the way the toolset writes them and **handed to it**: to its own import, or into the folder where it has the open module unpacked. Only a module that nobody has open is written as a whole, and it is read back before it takes the old one's place.

## How it works

| Kind | Read by | Written by |
|---|---|---|
| Areas and blueprints | `module_check.py` | the toolset, from clicks or from `whole.py` and `handover.py` |
| Tables (`.2da`) | `hakbox.py` | into a hak of our own |
| Texts (`.tlk`) | `owntext.py` | the module's own `.tlk` |
| Haks | `hakbox.py` | only those that we made. A hak of somebody else is only read |

**Own texts** have numbers from 16777216 on, which is how a table points into the module's `.tlk` and not the game's. If your module uses somebody's `.tlk` already, ours begins as a copy of all its texts, and theirs stays as it is.

**Checks** read the saved file, not the screen:

- `verify_field` compares one saved value, such as the name of the script for when the module loads.
- `verify_object` looks whether something stands in an area, near a spot if you give one.
- `verify_script` looks whether the saved script is the one that was entered, and whether it was compiled.

```python
verify_field(resource="module.ifo", path="Mod_OnModLoad", expected="my_load")
verify_object(area="area001", match="INNKEEPER")
verify_script(name="my_load")
```

**Without the toolset.** `paper.py` runs the real tools on a module that is only files. That is how tests and this wiki's pictures are made. What only the toolset does, such as the spells of a class, is not there. Hit points and the challenge rating are worked out by its rules.

## Add to it

To read something new from a saved module, add it to `module_check.py`, which only reads. To write a new kind of file, first make the toolset save one by hand and compare field by field: `whole.py` holds the fields in the toolset's own order.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "is not in the saved module" | The script or area was not saved, or has another name | `save_module`, then look at the names it lists |
| "the compiled file may be stale" | The script changed and its compiled file did not | Compile again and read the compiler's message |
| "hasn't been saved yet" | A new module without a file | Make the first area, then save |
| A hak of others would have to change | They are only read | Give a new hak name, then `add_haks` it on top |

## For agents

- After a change, save and then check. "I clicked it" proves nothing.
- `inspect_module` lists what the latest save changed and all areas. With a file's name it shows that file.
- Never write into a hak that somebody else made.
