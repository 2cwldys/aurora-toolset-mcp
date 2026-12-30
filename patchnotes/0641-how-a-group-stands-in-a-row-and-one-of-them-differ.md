# Update 641: How a group stands: in a row, and one of them different

2026-12-30 · follows [update 640](0640-left-and-right-in-a-room-and-the-place-may-come-fi.md)

## What changed

- **"Six guards stand in a row at the wall"** is one straight line now. It was a loose crowd, each at a spot of their own.
- **"Three monks kneel there, and one of them holds a book."** He kneels with the others and turns a page now and then. *"One of them wears a red cloak"* and *"one of them sleeps"* are heard as well.
- **"Mira sits at the bar, Jorin at the table"** are two people, and so are *"Mira wears a green dress, Jorin a blue coat"*. Before, there was one Mira Jorin.
- **"A barrel stands beside the bar"** no longer makes a man called Barrel.
- **The check measures it:** whether they stand on one line, at the wall, and whether so many of them do it.

## What it does for you

Say the whole scene in one go: *"The king is dead: he lies before the throne. Six guards stand in a row at the wall. Three monks kneel beside the king, and one of them holds a book."*

## Good to know

- No hand of the game holds a book, so one reads above his head that he turns a page.
- *"Between two of the bigger boys"* is heard, but nobody can be seated between two of one group yet. The answer says so.
- **Local agents** give the user's sentences to `make_person` in one call, and tell them each "NOT as said"
- **Pitfalls** ["In a row at the wall" was a loose crowd at the wall](../docs/PITFALLS.md), and more about pairs, parts of a group and names that are said again
- **Wiki** feature: [People with something to do](../aurora_mcp/libraries/life/study/life.md)

## Commits in it

- Who stands in a row stands on one line
- Who holds a book reads it, and a part of a group is heard
- Who sits between two others is heard and checked
- The second of a pair is somebody, and one of three may look different
- Two people with clothes of their own are two
- A barrel is nobody
- Who stands in the air is named as the name is written
- A name said again and the number of a part are not left over
- One of a group stays with the others, and "at the wall" is measured for people
- The wiki tells how a group stands, who is dead and what stands before the houses

<!-- together: who somebody is, what they do and what a wish asks of them are read from the same sentence -->
