<!-- wiki: 🚪 | Doors of your own | A door from a sentence: how it looks and opens, its lock, its key, its trap and what it says | The world -->
# Doors of your own
`make_door("the front door becomes a round green door with a brass knob, locked, and the innkeeper has the brass key", area="The Rusty Anchor")` finds that door, makes a new one as large as its doorway and hangs it there.
The user sees it on the page first, closed and open. One sentence is about one door; several doors are several lines, or sentences that each begin with "the door ..". Doors that are alike are one: "two locked iron doors", and the answer says if there are too few doorways.

- **Which door:** "the front door", "the door to the cellar" (an area, a room or its name), "the door of the mill", "the door between the hall and the crypt", "the north gate", "the door beside the well", "the door at 24, 15", "all doors".
  Without any of that it is the one by which players come in. If nothing fits, the answer lists the doors with their places: take one of these.
- **How it looks:** planks, panels, bars, a portcullis, iron plates (a vault door has a wheel), a slab of stone, a round door in a wall, a rolling stone, a curtain, a thicket of roots, a spider web, a veil of light,
  a bookcase, a cabinet, a mirror, a fireplace or a painting that hides a passage. Of what ("dark oak", "black iron", "marble"), with what ("gold trim", "iron bands", "runes that glow blue", "a barred window", "stained glass", a knocker, a ring,
  a knob, a wheel, a sign that says '..'), "double" for two leaves, "arched", "with a stone frame", and for a round door "in a wall of white plaster" (without it the wall beside the doorway goes on by itself: say nothing about it unless the user does).
- **How it opens:** to both sides on its hinges; or it slides aside, sinks into the ground, rises, falls open like a drawbridge. A curtain is drawn aside, a stone rolls, a web and a veil fade away.
- **Lock:** "locked", "locked, DC 25", "a very hard lock", "only its key opens it", "unlocked". **Key:** "the innkeeper has the brass key", "its key lies in the desk": it makes the key and gives it to them. They have to be there, in this area or another one.
- **Trap:** "trapped", "trapped with fire", "a deadly gas trap", "for level 7"; "no trap". A door holds one trap: of "two traps" the other one lies on the way to it, `grade(area, what="a trap on the way to the treasury, for level 3")`. **Words:** "it says 'Go away!' when it is locked" is read by whoever can't open it.
  "Nobody can break it", "200 hit points", "it stands open".
- **Words that leave the look out change only the rest:** "the front door is locked" keeps the old door. What its owner gave it stays: its name, its tag, its scripts and where it leads.
- **Which one:** "a locked iron door to the treasury" hangs before the treasury. Without such a word a door that shall be locked is the one farthest from where players come in, so that nobody is locked out.
- **What is behind it:** make_door builds nothing there. The answer writes out the call: `new_area(name="Wine Cellar", inside_of="The Rusty Anchor > NormalDoor at 55, 15", rooms="a wine cellar with barrels")`.
  A door to an area that is there already: `link_areas`.
- **A secret door with a room behind it:** `new_area(name="Library", rooms="a library, a hidden vault behind it")`, then `make_door("the door to the hidden vault is a secret door that looks like a bookcase", area="Library")`. It looks like a bookcase, a cabinet, a mirror, a fireplace, a painting or a barrel; "a secret red curtain" is a tapestry, "a secret stone slab that slides aside" a wall.
  With a corridor between them it hangs in the wall of the room before it. Who and what is in the secret room gets it as the place: `where="the hidden vault"`. A cave has no doorways: there a secret passage is a place below it.
- Without an area only the look is made: `make_door("Old Gate: a portcullis of black iron")`. It then stands under Custom in the palette of doors, and is as large as the usual doorway. The same name again changes it.

In the words for a new area it works, too: `rooms="a tavern and a kitchen. The front door is a round green door, locked"`.
`make_thing` makes no doors: they hang only in doorways, and `list_door_slots` shows where those are. A gate or an arch that stands free is a thing.

What often goes wrong:
- *The door has the old look in the game:* the new one is in the hak (`my_things`), and players need that one.
- *It is locked and nobody has the key:* say who has it, or it opens only with lock picks.
- *"Which door?"* A place with several free doorways: take one of the names or places of the answer.
- *No fire trap for level 3:* a kind of trap begins at some level. Without a level the weakest of that kind is taken, and the answer says which.
