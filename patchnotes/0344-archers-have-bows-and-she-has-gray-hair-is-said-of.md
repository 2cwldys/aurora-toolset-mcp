# Update 344: Archers have bows, and "she has gray hair" is said of Marta

2026-12-26 · follows [update 343](0343-everybody-looks-to-where-players-come-from-and-sta.md)

## What changed

- **An archer of any people has a bow.** A goblin archer came with a morningstar and a gnoll archer with a battleaxe. The small get a short bow, for a longbow is too large for them.
- **"She", "he" and "they" are whoever fits.** *"Marta behind the bar, two dwarves at a table. She has gray hair."* gave one dwarf the gray hair.
- **"Marta, a stout barkeep, stands behind the bar"** stays one person, whatever follows. *"Marta, a baker and a widow"* is one as well, and *"Marta, a baker and a wolf"* are two.
- **Whoever attacks everybody is hostile.** *"A necromancer who attacks everybody"* was a commoner, and players could walk past him. *"Attacks on sight"* and *"hostile to players"* do the same.
- **"A guard reads a book"** is a guard. The line was refused as a thing, because it ends in one.
- **A halfling man has a man's voice.** One set of the game is called *Halfling, Female* and stands among those of the men.
- **"Marta, a stout cook in a green apron"** can be asked for as a preview like that.

## What it does for you

You write about people as in a story, with names, *she* and *they*, and each word lands on the right one.

## Good to know

- *"Attacks everybody who draws a weapon"* is a way to react and no enemy, as before.
- If *"she"* could be two women, it is the one told of last.
- **Local agents** use the same sentence with `make_person`.
- **Pitfalls** in [People and their things](../docs/PITFALLS.md) and [The user's words](../docs/PITFALLS.md): what a creature of the game has in its hand already, a voice under the wrong number, and who a sentence goes on about.
- **Wiki** feature: [People](../aurora_mcp/libraries/people/study/people.md)

## Commits in it

- A man no longer gets a woman's voice, as halfling men could
- An archer of any people has a bow: goblins, gnolls and ogres as well, and a halfling a short one
- "Marta, a stout cook in a green apron" can be previewed like that: a name before a comma is somebody
- "She has gray hair" is said of Marta, not of the two dwarves, and "Marta, a barkeep" stays one person
- Whoever attacks everybody, or attacks on sight, is hostile from the start
- "A guard reads a book" and "a guard polishes his sword" are somebody, and no longer refused as a thing
