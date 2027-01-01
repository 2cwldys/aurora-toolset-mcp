<!-- wiki: ⚖️ | Areas for a level | Fights, chests and traps that fit who plays | The world -->
# Areas that fit a level
grade(area, "how hard is it?") reads the saved area and measures it. With a level it says what doesn't fit: grade("Old Mine", "does it fit a party of four of level 5?").
Measuring needs no yes, and finds what is only shown so far. What changes something joins the open preview: new_area with a cave, place with three chests, grade with loot and traps for level 5, one
preview, one yes.
- One character: "for one player of level 3". Without a number of people it is a party of four. Without a level it takes the one that the area's own monsters are for, and says so. If nobody there
  fights, name a level.
- Fights: whoever stands within 15 m of one another fights together, and an encounter counts with as many as it brings. Twice as many are two more: two of challenge 3 are as hard as one of 5, four as one of
  7. A fight as high as the level is fair for four. 4 more is a boss, 4 less is called weak. An ambush that waits for a trigger counts, too.
- Finds: itemvalue.2da names the dearest single thing for each level: 5,000 gold at level 5, 19,500 at level 10.
- Traps: the harm comes from the trap's own script. The weakest people of that level shall survive two of them, and a rogue who learned it can find and undo them. "Minor" says little: a
  minor electrical trap does 28 on average, a strong frost trap 13.
- Locks: what a rogue of that level opens if they take their time.

## Rooms
All of it also for one room or some of them: "make this fit for level 5, but the last chamber for level 8", "better loot in the treasury", "three traps in the first two chambers", "how hard is the last chamber?".
- A room is its number from new_area, or what people say: the first, the last two, the largest, the northern one, each chamber, the kitchen. The answer tells which numbers were meant.
- One that isn't there: nothing is changed, and the answer lists the rooms that are. Ask the user which one they mean.
- "in each chamber" is so many in each, "in the kitchen and the last chamber" is spread over both. "but leave the chapel as it is" and "but not in room 2" keep a room out of it.
- **Harder from room to room:** "harder from chamber to chamber, level 3 to 8", "the deeper one goes, the harder it gets, up to level 8", "better loot from room to room", "easier bit by bit". Each room gets
  a level of its own, as one comes to them from the way in: for its chests, its traps and its fights. Outside it goes by how far one walks. If only one level is named, the answer says from which to which it
  goes: tell the user.
- A room keeps its level: "one more trap in each chamber" later takes the one that the room was made for, unless you name another.
- In the words for a new area it works as well: new_area(rooms="a mine with five chambers, harder from chamber to chamber, level 3 to 8, a trap in each of them").
- A room for another level has lists of its own (AU_LOOT_GOOD_8), and its containers know their level (AU_LEVEL 8). Graded like the rest again, those lists go.

## Loot
grade(area, "make this fit for a level 5 party of four") or "better loot, for level 5, the chest at the back is the best one, fill it again after 20 minutes".
- One chest by its words: grade(area, "a locked chest holds gold, gems and a letter that says that the mill burns tonight; the miller has the key"), or "a chest beside the troll holds a magic sword called Frostbite". No level is needed for that.
- Small things go in by their plain names: "a chest holds three wolf hides, a loaf of bread, two healing potions and twenty arrows". What the game has is taken, all else gets the name from your words and the picture of what comes closest; the answer says which. A barrel, a crate, a box, a desk, a cupboard, a trunk and a sarcophagus hold things in the same way, and "a crate beside the fire holds .." means that one.
- What somebody has on them: grade(area, "Gorbag has the key of the cage and a cursed axe on them"). It stays behind when they fall. The key locks what it is for (a door, a chest, a cage with people in it), and the answer says so if nothing of that name is there.
- The area gets three lists, common, good and best, of the game's own things: none dearer than its level allows, the best ones above what somebody two levels lower may have. Each container that
  players can open draws from one of them when it is opened or smashed (script au_loot). The better ones lie beside the chief, or whoever is much stronger than the rest, else far from the entrance, behind
  a lock, and rather in a chest than in a barrel. One best, one good one for two players, small things in all others. "richer", "poorer", "only once".
- For fewer of them: "loot for level 5, only in the ten best places", "in one in five", "not in every coffin". The best places come first, and each part of the area gets something. With "only" or "not every"
  the others are empty then, also of the game's own treasure. Players look into each one, so tell the user how many are empty: the answer says it.
- The answer is a table of all containers and what becomes of them. In one that holds things put in by hand too dear ones are taken out, by name, the others stay, and the list comes on top. One with
  a script of its own always stays.
- They change the lists by hand: right click on the area, Properties, Variables: AU_LOOT_GOOD and so on, blueprints with a space between two.
- Graded once more for the same level, nothing changes.

## Traps
grade(area, "three traps in the corridor and one on the chest, for level 5, no gas"), "a fire trap before the treasure", "trap every door", "another trap in the hall", "remove the traps".
- On chests and doors they are settings, on the ground triggers across the way that people have to take, where it is narrowest. Several are spread along that way. Never within 7 m of the entrance, and
  never on a door that leads out.
- "six traps, the deeper the harder, never on the way in": the worst ones lie farthest from the entrance, and 15 m around it stay free. On several levels grade each, the deeper one for a higher level.
- With rooms: "in the last chamber", "at the entrance of room 5", "on the way to room 5", "before every chest" (two chests side by side share one), "no traps in room 1, but one in room 3".
- Said once more, a sentence replaces the traps that grade set before, unless it says "another" or "more". Those that somebody else set stay. "fit the traps for level 5" exchanges the ones that don't
  fit, of the same kind if there is one.
- "make this fit for level 5" sets no new ones. A kind that is too strong for the level is refused, and the answer says from which level on it fits.

## Fights
"make this fit for level 5" and "stronger monsters, for level 8" look at everybody who fights the player.
- **Who came with the same wish** gets levels until the fight is fair, or somebody stronger of the same sort from the palette takes the place: a Goblin becomes a Goblin Elite. Whoever bears a weapon
  learns to fight, a wolf gets more of its own. A leader gets a fight that is a little harder. Put them in before or after grade, as you like: in one wish it is done once more behind them.
- **Who stood there before** stays, and the answer names them: they may be the user's own work. "make this fit for level 5, also the goblins and the chief" changes them, too. Without previews each call is
  a wish of its own and nobody can tell who is new, so name in what whom you have just placed.
- A level that somebody was given by name stays ("a level 3 goblin"), and so does "leave the chief as it is".
- Encounters: whoever in a list is far too weak or too strong makes room for others of the same race who fight players, first from the same folder of the palette.

## What the user made by hand
"Tell the user: made by hand, and changed by this" names all of it, before anything is made: read it to them. What they want left alone goes into the same call: "make this fit for level 5, but leave the
altar as it is", "don't touch the traps", "leave what I made by hand as it is". Do they want no previews, it stays, unless they say "also what was made by hand".

All of it counts with your own haks: another itemvalue.2da, other traps, other classes. These numbers say what is likely, not how it plays: ask the user to try the fight.
