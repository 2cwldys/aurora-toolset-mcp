<!-- study: feature | 🧭 | Patrols and the map | See who walks where, find out why a guard stands still, and put notes on the map that players open | waypoints | patrols.webp -->
# Patrols, and notes on the map

A guard who walks his rounds makes a place alive. In the game that hangs on small things: a flag on the ground for each station, a name that is written exactly right, a script that says "go". One wrong digit, and he stands still for ever, and nothing tells you why. Here you see all ways at a glance, and what is wrong with them says so itself.

<div align="center">
<img src="../../../../docs/images/patrols.webp" alt="A crypt from above. An orange line leads a ghoul through a long hall into two more chambers, with the numbers 2 and 3 at its stations. A green line leads a skeleton guard from the large chamber to a station 2. A blue spot is the post of a cultist. A red cross says that a station of the guard is never found" width="100%">
</div>

*"Show me the patrols of the Old Crypt."* Each one has a color of their own, and a light walks along the way as they would. **Red is what is wrong:** the guard was meant to go on into the last chamber on the right. But that flag has the number 04, and there is no 03. So he turns back one room before it.

## Say it like this

| You say | What comes of it |
|---|---|
| *"A skeleton guard who patrols from the first chamber to the last"* | Somebody who walks there and back, through the doors, around the coffins |
| *"The cook patrols between the table and the door"* | The cook who is there already gets a way |
| *"A guard who patrols from the inn to the smithy and the well"* | A way through the village, however far apart they are |
| *"A guard who patrols the village"* | A way past all houses, always on to the nearest one |
| *"Two guards at the gate"* | A post for each: they come back to it after a fight |
| *"By day he works at the forge, at night he patrols"* | Two ways of life, by the game's clock |
| *"Show me who walks where"* | The picture above, for any module, also for one of somebody else |
| *"Why doesn't the guard walk?"* | What the files say about him, and how to put it right |
| *"A note on the map at the door of the inn that says 'The Gilded Oak'"* | A pin with these words on the map that players open |
| *"A hidden note 'Secret vault' in the last chamber"* | One that nobody sees until a script or a conversation shows it |
| *"Put notes on the map at all ways out"* | One for each door that leads into another area, with the name of that area |
| *"A crypt with three chambers, and a map note 'The old crypt' in the first one"* | Both from one sentence. The note may stand in the words for a place, its furniture or its people |

## Step by step

### 1. Give somebody a way
```python
make_person(who="a skeleton guard who patrols from the first chamber to the last", area="Old Crypt")
```
The answer says how many stations the way has. They are waypoints, small flags that only you see. Each has the guard's own name in it, `WP_SKELETON_GUARD_1_01`, `02` and so on, for that is how the game finds them.

### 2. See where it leads
```python
preview(area="Old Crypt > patrols")
```
> Skeleton Guard walks from WP_SKELETON_GUARD_1_01 to 02 and back, 43 m each way, about 25 seconds

On the page you find the same without asking anybody: the list **Everything** has a tab **Patrols**, with every area in which somebody walks. One click draws it.

<div align="center">
<img src="../../../../docs/images/patrols_village.webp" alt="A village from above. An orange line leads from the inn on the left around a large wood to three houses and the smithy on the right, and back to the chapel in front, with the numbers 2 to 6 at its stations. A blue line is the shorter way of a priest between the chapel and the inn" width="100%">
</div>

*"A town guard who patrols the village."* The way follows the ground on which people can walk, so you see at once when it leads around half of the forest.

### 3. Ask when something is wrong
```python
review_area(area="oldcrypt", wish="why does the skeleton guard turn back so early?")
```
> Skeleton Guard walks from WP_SKELETON_GUARD_1_01 to 02 and back, 43 m each way, about 25 seconds
>
> IMPORTANT: Skeleton Guard: WP_SKELETON_GUARD_1_04 is never found: there is no WP_SKELETON_GUARD_1_03, and the game counts up only until one is missing. The walk ends at WP_SKELETON_GUARD_1_02. Put right with set_properties('oldcrypt > WP_SKELETON_GUARD_1_04', {'Tag': 'WP_SKELETON_GUARD_1_03'}).

Say yes, and your agent makes that call. `review_area` looks for all of this also when nobody asks, whenever an area is looked over.

### 4. Write on the map
```python
make_thing(what='a map note "The long hall" in the first chamber\na hidden map note "Secret vault" in the last chamber', area="Old Crypt")
```
Players open their map with **M** and see the pins. What stands in the quotation marks is written there letter by letter.

<div align="center">
<img src="../../../../docs/images/map_notes.webp" alt="The same crypt with three pins: The long hall, Stairs up, and Secret vault, which is hidden at first" width="100%">
</div>

A hidden one comes to light when a script says so. The answer has the line for it:
```c
SetMapPinEnabled(GetWaypointByTag("NOTE_SECRET_VAULT"), TRUE);
```
Tell your agent when that shall be: *"when the old monk tells them of the vault"*.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| *"WP_GUARD_04 is never found"* | 03 is missing. The game counts up from 01 and stops at the first gap | The calls that the answer names: 04 becomes 03 |
| *"the game looks for WP_GUARD_01, with two digits"* | Somebody wrote `WP_GUARD_1` | The same |
| *"nothing lets it walk"* | The script in OnSpawn doesn't say so. That is often so with creatures from other modules | `nw_c2_default9` in OnSpawn, or one line in the script that is there. The answer has both |
| *"nobody here has the tag GUARD"* | The flags are for somebody who isn't there, or whose tag is written in small letters | Give both the same name. It is fine if a script brings them later |
| *"no way leads on foot"* | A wall, a cliff or a river lies between two stations | Another station, or a bridge |
| *"never used: the game looks for them only if ... has the flag"* | Flags for the night, but nobody told the guard that he has a night | Say it to `make_person`: *"at night he patrols the hall"* |
| All is right, and he stands still | He sees an enemy, fights or talks | Look in the game who is near him |
| He seems to have stood still while you were away | The game's own scripts rest while no player is in the area, and go on when somebody comes | Nothing: it saves the server work |
| The note isn't on the map | It is hidden at first, or the player hasn't been in that corner yet | Play it once with a new character |

## Small things

- Whoever has several stations goes to **the nearest one first**, then on to the last, and back.
- Two people with the same tag walk the same way, one behind the other. `make_person` gives each a tag of their own.
- The light on the page walks as fast as somebody who walks normally, and rests a second at each station, as the game has it.
- In the campaigns that come with the game four of ten notes are hidden at first, and most lie a few steps from a door.
- Even there a few guards stand still for ever: of 274 people with stations of their own, about five have no script that begins the walk.

## What is still to come

Nobody has walked these ways in the running game yet to compare them. How somebody gets around a table there is up to the game. And a way through several areas is read and checked, but not made yet.

## For agents

- **A patrol is made by `make_person`,** in the user's own words. This library shows and checks it. `guide("waypoints")` has the rules of the game's script, all in one place.
- **After a patrol was made,** `preview(area="AREA > patrols")` is the proof: tell the user how long it is and that a way leads there.
- **"Why doesn't X walk?"** goes to `review_area(area, wish)` in those very words. First comes the answer about X, then each fault with the call that puts it right. Show the user what you will do, and do it after their yes.
- What is called *likely* there is likely, and no more. Don't tell the user that it is certain.
- **A map note** is one line for `make_thing`. Take the user's words into quotation marks as they are, and say the place outside of them: `'a map note "The Gilded Oak" at the door of the inn'`.
- *"At all ways out"*: `review_area(area, wish="notes on the map at the ways out")` has a call for each that has none. Give all of them, and it is one preview.

**A local agent** gets this by itself when the user speaks of patrols, waypoints, posts or notes on the map.
