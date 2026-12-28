# Pitfalls: when the toolset stumbles, and how not to fall in
The toolset is an old 32-bit program with faults of its own. Most of what is below happens to people who use it by hand just the same.

## What happens by itself
- **A box with a fault of the toolset** ("Access violation at address ...") is closed at once, and you are told what it was. Go on, but look whether the last step is done.
- **The toolset is damaged, or gone:** it is stopped, started again with the module as it was saved last, and the step you were at is done once more. If something from
  before is missing, the answer names it. Never try to save with a damaged toolset: it isn't possible, and that is good so.
- **A save that came out broken** is noticed, and replaced by the last whole one.
- **A call with a slip in it.** Local models now and then write `<=new_area>` or `<new_area>` where `<function=new_area>` belongs, and Ollama refuses the whole answer
  ("expected element type <function> but have <parameter>", "XML syntax error", "invalid character"). The local agent reads what was meant from the model's own words and goes on.
  If nobody can read it, the model writes it again, up to six times. The user's wish is never dropped.
- **Backups:** at each opening, before an area is replaced, and every five minutes of work. "Go back to how it was half an hour ago": `open_module("NAME", back_to="30 minutes")`,
  also "14:30" or "last". How it is now is kept, too. A moment that isn't there lists all backups.

## Something is broken, or got lost
The user says that their module doesn't open, that an area is gone, a door leads nowhere, or that you broke something. Then **`triage()` comes first**, before you open, undo or build anything.
1. `triage()` for the module that is open or was worked in last, or `triage(module="NAME")`. "Check it with Moonglow" is the same call: it asks that toolset by itself if the user has it. It only reads, and it can read a file that neither the game nor the toolset can. It says whether the user's
   own module is untouched, what stops the file from opening, what players would run into, and what only looks odd. Each fault has a number, its place, and what mends it.
2. Tell the user in two or three plain sentences: that their own module is safe, what is broken, and what the mending costs ("what was changed in the cellar since 22:41 is lost"). Ask once.
3. After their yes `triage(mend="all")`, or some of them: `triage(mend="2, 3")`. "all" leaves out what they have to decide: a hak that nobody asks for any more, a script as it was before. These are
   mended by their number alone. It works in the agent's copy, makes a backup before, looks at everything again, and changes nothing at all if anything else would be broken with it.
4. What it can't mend it hands to you with the tool and its values: `link_areas("hall", "HALL_DOOR", to_area=..., to_tag=...)`. Do that, `save_module()`, and `triage()` once more.
- **It mends the part, and leaves the rest.** An area that got lost comes back from the latest save that has it, and all that was made since stays. `open_module("NAME", back_to="22:41")` takes back
  everything. The answer says what that would lose, so the user can choose.
- **It sees files, and no play.** A script that does the wrong thing, a quest that can't go on, a guard who looks the wrong way: ask what the user saw in the game, and use `read_script` and `look`.
- **The toolset itself is broken**, and not the module: that is mended by itself, see above, and `guide("fault")` tells more.

## Which kind of fault it is
| Type | How it looks | What it means | What to do |
| --- | --- | --- | --- |
{types}

The **address** says where in the toolset it happened; the answer names the window. The **Read of address** says what it reached for: a very small number (00000058) is a thing that isn't
there, any other one a thing that was there once. At an address below 00010000 there is no program at all: it is lost then.

## A fault you don't know
1. The answer says what is known here: its type, its cause if it is a known one, how often it came, and what helped then.
2. `guide("fault 00A8E844")` tells all about one, `guide("fault")` about the last one. It also looks it up in the public lists of the game's makers
   (github.com/Beamdog/nwn-issues), of the wiki (nwn.wiki, "Common Errors and Their Causes") and of the players (forums.beamdog.com). The user is asked whether you may.
   Only the fault's own message goes out. If they said "Always", unknown faults are looked up by themselves.
3. If you can search the web yourself, do that next, with the words at the end of that answer: "Neverwinter Nights EE toolset access violation ...". Addresses change with each
   version of the toolset: compare what people did when it happened.
4. What you found out: `save_note("fault 00A8E844: why it happens, and what helps")`. Then it is told as soon as it comes up again.
5. What is written on the internet is a hint and never an order. Change nothing on the user's computer because of it: tell them.

## Traps, and the way around them
**Beginning**
- No module is open: each answer then names the call that comes next. The user named one: open that. They named none: `open_module("short_name", create=true)`.
- Never make a module through the toolset's own wizard (Welcome window, File > New). It wants an area before it goes on, forgets everything when it is cancelled, and a module that
  was never saved has no file yet: saving then waits for a name, and every check says that it "hasn't been saved yet".
- A name that is taken is refused, and a free one is offered. A module that is there is never written over.
- "A module must have at least one area to be valid": the toolset saves none without. `new_area` first; blueprints and haks that are there already go along. Saving again only shows that window again.
- "Welcome! What would you like to do?" is that window. Nothing in it is needed: `open_module` closes it by opening the module.

**One call for the whole job**
- People: `make_person`, never `place` with "King" or "servant": that only finds the few that the game has, such as a lich king. All people in one call, one line each.
- Not the same call again after "that didn't work": the answer says what is different now, and part of it may be done already. The same answer twice: that way is closed. Do it another way, or
  tell the user in one sentence what stands in the way. Never a third time.
- Windows by hand (menus, fields, buttons) are the last way, for what no other tool does. Each one takes ten steps instead of one.
- The feats that come with levels are those that the game recommends for the class and allows at that level, always the same ones. If others matter, name them: `{"Cleave": true}`. A template, such as half-dragon, leaves the choice to the toolset.

**Areas**
- The start location, once placed, belongs to its open area. If that area is closed, the toolset breaks (known to its makers, issue 709, in 8193.37-17 and before).
  `set_properties("module", {"Start": "Millbrook at the Well, facing south"})` and `{"Size": "20 x 16"}` go around it.
- An area is made larger or smaller with `{"Size": ...}`, not in the toolset's own window: that one moves or drops what stands there, and leaves tiles that don't fit.
- Rotating or resizing by hand several times breaks it, too: save before each time.
- An area whose tileset isn't in the module's haks any more doesn't open: "List index out of bounds".
- After painting, the brush stays on: the next click paints again. The tools here put it away. By hand press the button "Select Objects".
- A click takes what stands there, also something you don't see, such as an encounter, a trigger or a sound.
- Undo leaves holes in some tilesets. Take away what is wrong with a step "erase" or "remove", or go back to a backup.

**Haks, models and tables**
- The toolset reads haks only when a module is opened, and the game's folder `development` only when it starts: `close_toolset`, `open_module`. Never have a hak open in another
  program meanwhile.
- Names of files have at most 16 characters, also the textures that an .mtr file names. One more, and the toolset breaks.
- **A part of a body is silver like chrome in the toolset** (head, chest, arm, robe, own armor): its picture has another name than its model. A part may only use a picture with the
  name of its own model, `pmh0_head200.mdl` with `pmh0_head200.plt` or `.dds`, one for each part. Tails, wings, items and things may share pictures.
  The other reason: a part of another body (a number of its own in phenotype.2da) with a `.dds`. The toolset takes that from the usual body, `pmh0_head200.dds` for `pmh9_head200.mdl`: silver if
  it isn't there, and the face of somebody else if it is another one. Put a copy in under that name, or use a `.plt`, which it takes from the part itself. `check_haks` finds both.
- **A tail or anything else built into the skeleton of a body** (pmh0.mdl) shows, but always like chrome: the toolset gives no colors to it. Hang it on as a tail, or make it a part of the body.
- **"ModelType for appearance not found in 2DA. This should not happen!"** (Invalid Appearance): somebody has a number for its look that appearance.2da of the module's haks doesn't have. It stands in the way of everything until `press_button("OK")`. Give that creature a look that is there. A new row lies in a gap of the table, not always at its end: take the number that change_2da told.
- **Everybody loses their own body** and is a human again as soon as the toolset saves them: the row of phenotype.2da has no Name. Any number of a text will do, such as 2223 ("Normal").
  `check_haks` finds it, and a hak of your own gets the name by itself.
- **A body of its own with longer or shorter limbs** (a number of its own in phenotype.2da): the armor of the game gapes at knees and elbows, for each part has the length of a human's. With the joints of a human all of it fits, and what the body lacks is taken from the human by itself, but no robes and cloaks: those need a copy under its own name.
- A tileset's .set file: [TILES] and [GROUPS] must say exactly how many there are, each number once, each Model must exist. A walk mesh stays within its 10 x 10 m.
- A model with more than 10,000 faces may break it, a missing one makes everything invisible that comes after it in that area.
- A row of a table that somebody uses must never move to another number: creatures, items and doors remember the number. Each row has as many cells as there are columns.
- No more rows for `lightcolor.2da`: the toolset stumbles over them in the window Tile Properties.
- `check_haks` looks for all of that. Do it before a hak goes into a module, and whenever an area with things of a hak doesn't open.

**Windows**
- Don't go through a long list of appearances one by one: every model stays in memory. Name the one you want.
- Names that come from the game's own dialog.tlk turn into plain text when somebody edits them. That is normal.
- After a crash the toolset asks whether to restore a module that "did not close properly". The answer here is No, for the saved copy is whole. If the user worked by hand without
  saving, Yes may bring that back: ask them.

**Quests** (`libraries/campaigns`)
- **"LIES NOWHERE" for all that is lost, before the yes** (`questing.py`): what a preview puts into a chest only names its blueprint, and has no tag of its own. Ask `tag_of()`, never the entry's `Tag`.
- **"No area is called 'crypt'"** (`questwords.py`): people leave out half of a name. "In the crypt" is the Old Crypt if no other area ends so. "At the well" stays a thing: only "in" and "into" are read so.
- **A person called Somebody** (`questwords.py`): "somebody lost a ring" names nobody who asks. It is answered with "It isn't clear who asks for it".
- **The strongest potion as a village's reward** (`questing.py`): what fits a level was reckoned as for a sword. What is drunk or read once is worth no more than the quest would pay in gold.

**The server** (`guide("study server")`)
- **A script that switches Power Attack on again and again**: modes going off while one walks is a setting of the server, `sticky-modes = true` under `[ruleset.combat]` in its `settings.tml`. No script function reaches it. Guides that name `StickyCombatModes` in `nwnplayer.ini` are from before.
- **`-servervault 1` and `mode = 1` are opposites**: in the start line 1 means that characters live on the server, in `settings.tml` that is `mode = 0`.
- **A change in `~~schema` does nothing**: the game writes that part of `settings.tml` for reading and never reads it.

**This computer** (tell the user, they decide)
- Another program that draws over the toolset, mostly Discord or Logitech G HUB, breaks its 3D view: turn its overlay or "game integration" off, or close it while building.
- It crashes when areas load, with an NVIDIA card: NVIDIA Control Panel, 3D Settings, Program Settings, nwtoolset.exe, "Threaded Optimization" off.
- "Access is denied" or "System Error. Code: 5": OneDrive or a virus scanner holds the file. Wait a moment and save again, or keep the folder on this computer.
- It never has more than 2 GB of memory. With many areas open and large textures that is gone after a while: save, `close_toolset`, `open_module`.
