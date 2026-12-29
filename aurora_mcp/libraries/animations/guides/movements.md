<!-- wiki: 🔨 | Movements of your own | A smith who hammers, a maid who sweeps, a drunkard who waves, or a movement told moment by moment | Who lives there -->
# Movements of your own
The game lets people sit, drink, read and bend down. It has no smith who hammers and nobody who sweeps. `make_movement` brings such movements into the module, and people do them.

- **Somebody does it:** `make_movement("hammers", who="the smith")`. From then on he hammers for as long as nobody speaks to him or attacks him. Whoever worked at a thing stays at it: first `build_into(..., people=["Borin: a smith who works at the anvil"])`, then the movement.
- **What is there?** `make_movement()` lists all movements, how long each takes, and what belongs into the hands.
- **Slower, faster, with the other hand:** `make_movement("sweeps slowly", who="Berta")`, `make_movement("hammers twice as fast with the left hand", who="the smith")`.
- **Several people:** `who="Borin, the guards"`. **Several movements for scripts:** `make_movement("bows; yawns; waves")`, or `"all"`.
- **A movement of one's own**, moment by moment: `make_movement("salutes 0: right hand at the brow, right elbow out 80, looks up 5 1.5: right hand at the brow", who="the guards")`. From the last moment it goes back to the first one, in as much time as the step before took. If it ends as it began, it goes on from there. A CHECK line says what everybody would see: an arm that goes through the chest, a foot that slides, a jump. `make_movement()` says at its end how a pose is told.
- **Back to what they did before:** say it with `build_into`: "Borin works at the anvil".

## Both hands on the shaft for women, dwarves, gnomes and half-orcs, too
Only for whoever asks for it: `make_movement("chops, both hands on the shaft for women and dwarves, too")`, or without "for …" for all of them. Without these words nothing but the common file is made.

- **What it brings:** the game has a file of its own for each of these kinds of bodies, and the nearest file counts: `a_fa.mdl` for human, elf, halfling and gnome women, `a_da.mdl` for gnome, dwarf and half-orc men, `a_dfa.mdl` for dwarf and half-orc women. The hak gets a copy of those that are needed, with the movement for their arms behind all that the file has. The answer names each one, what it is a copy of, and who uses it. All three together make the hak about 5 MB larger.
- **Say this to the user before they say yes:** all women, dwarves, gnomes and half-orcs of the module use these files from then on, for all that they do, players and creatures alike, and so do monsters that are built like them, such as the medusa and the drow women. What the files had before stays as it is.
- **Another hak has such a file already**, a pack with new movements for instance: then that one is the base, and the answer says so. Put a newer version of the pack in later, and the copy is still of the old one: take it out and ask for it again.
- **Out again:** `make_movement("take both hands on the shaft out")`. The hak is as it was before, and the movements stay.
- **More movements later:** say the words again. They go into the same files.

## Poses in words
A moment is `SECONDS: a pose`. What isn't said stays as it was at the moment before.

- **Hands:** right hand at the mouth, both hands on the hips, left hand above the head 0.1 lower, right hand on the ground, or in meters from between the feet: right hand 0.2 right and 0.5 ahead and 1.1 up.
- **What they hold:** the hammer points up, the staff points down and ahead. "hold the shaft" lets both hands stay on it.
- **Back and head:** bends 20, leans left 5, twists right 10, looks down 20 and left 10. The numbers are degrees.
- **Legs:** feet apart, left foot ahead, kneels, kneels on both knees, crouches, stands.

Two to six moments are enough. The joints between the hand and the shoulder follow by themselves, and so do the knees.

## In a script
The answer names the number of each movement: `ActionPlayAnimation(63, 1.0, 10.0)` plays the first one for ten seconds. Those that go on again and again need the seconds, one that is done once has its own length.

## What belongs into the hands
A smith needs a hammer. If somebody's hand is empty, the answer says so, with the call that gives them one: `set_properties("smithy > BORIN", wears=["right hand: Light Hammer"])`. A broom of its own look comes from `make_thing("a broom")`.

## Good to know
- **Who can do it?** Everybody with the body of a player: humans, elves, dwarves, orcs, women and men. Monsters have bones of their own: for those see `guide("new_monsters")`.
- **Long robes:** the skirt of a robe has bones of its own, and those don't kneel along. Clothes with trousers look better for kneeling.
- **The second hand beside the shaft:** everybody gets the turns that were worked out for a man, and arms differ. Long shafts show it: with an axe, a shovel, a broom, a rod or a flute the left hand of a dwarf, a half-orc or a woman lies up to a hand's breadth or two beside it. Whoever wants it better says so: see below.
- **Where is it kept?** All of them stand in one file in the hak, `a_ba_custom.mdl`, in the places that the game keeps free for that: 41 to 70, then the lower ones. What another hak has in that file is copied and stays.
- **"… is in the hak … as a file for the game alone":** another hak brings that file in a form that can't be read back. Ask its maker for the text of it.
- **They walk instead:** whoever has a round to walk goes on walking. "Borin stands" with `build_into` ends the round.
