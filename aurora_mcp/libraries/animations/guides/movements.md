<!-- wiki: 🔨 | Movements of your own | A smith who hammers, a maid who sweeps, a drunkard who waves, or a movement told moment by moment | Who lives there -->
# Movements of your own
The game lets people sit, drink, read and bend down. It has no smith who hammers and nobody who sweeps. `make_movement` brings such movements into the module, and people do them.

- **Somebody does it:** `make_movement("hammers", who="the smith")`. From then on he hammers for as long as nobody speaks to him or attacks him. Whoever worked at a thing stays at it: first `build_into(..., people=["Borin: a smith who works at the anvil"])`, then the movement.
- **What is there?** `make_movement()` lists all movements, how long each takes, and what belongs into the hands.
- **Slower, faster, with the other hand:** `make_movement("sweeps slowly", who="Berta")`, `make_movement("hammers twice as fast with the left hand", who="the smith")`.
- **Several people:** `who="Borin, the guards"`. **Several movements for scripts:** `make_movement("bows; yawns; waves")`, or `"all"`.
- **A movement of one's own**, moment by moment: `make_movement("salutes 0: right hand at the brow, right elbow out 80, looks up 5 1.5: right hand at the brow", who="the guards")`. From the last moment it goes back to the first one, in as much time as the step before took. If it ends as it began, it goes on from there. A CHECK line says what everybody would see: an arm that goes through the chest, a foot that slides, a jump. `make_movement()` says at its end how a pose is told.
- **Back to what they did before:** say it with `build_into`: "Borin works at the anvil".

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
- **Where is it kept?** All of them stand in one file in the hak, `a_ba_custom.mdl`, in the places that the game keeps free for that: 41 to 70, then the lower ones. What another hak has in that file is copied and stays.
- **"… is in the hak … as a file for the game alone":** another hak brings that file in a form that can't be read back. Ask its maker for the text of it.
- **They walk instead:** whoever has a round to walk goes on walking. "Borin stands" with `build_into` ends the round.
