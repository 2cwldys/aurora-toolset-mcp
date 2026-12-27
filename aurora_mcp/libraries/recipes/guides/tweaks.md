<!-- wiki: 🎚️ | The game's own numbers | Stacks, prices, hit dice, experience: said in plain words, shown before it counts | Rules and magic -->
# The game's own numbers in plain words

`make_rule("arrows stack to 500")`. The user says what shall be different, in their own words, and nobody has to know a table. The same tool makes new spells, feats, classes and races: this is for what the game has
already. It is shown first with before and after, one yes makes it, and it goes into the user's own hak.

## What can be said
Give the user's sentence as it is. Several wishes in one sentence are one change: "arrows stack to 500, potions weigh nothing and wizards have a d6".
- **Items:** how many stack, weight, price, damage, critical hits, who may use them, size in the inventory, armor and shields.
- **Classes and races:** hit die, skill points, class skills, saves, alignment, who players can choose, abilities, feats at which level.
- **Feats and spells:** from which level, what they need, how often a day, who can cast them, nobody at all.
- **Everybody:** experience for monsters, for a level, level cap, multiclassing, how fast players, monks and creatures walk, resting, carrying, attacks of opportunity.

`make_rule("what can I change?")` gives an example for each. Less exact words work, too: "a bit cheaper", "twice as many", "like fighters". Slips are read right and named: *Read "arows" as Arrow*.

## Read the answer
- **Before and after** for each thing. Tell the user in their words, and what "Good to know" says if it matters to them.
- **"Not understood"**: that part was left out. Ask, or say it shorter. Never change a table by hand to make up for it without telling them.
- **NEXT**: no table can do this, and the line says what does. "Ogres look larger" is in the model, "Fireball does more damage" in its script, and "harder" is a matter of `grade`.
- **"only read"**: we know the column, and nobody has tried it in the game yet. Say so.
- **Checked in my_things.hak**: read back after it was written. Whether it plays as they like, only the game shows: say how to try it, the answer has a line for it.

## Later
- `make_rule("what have I changed so far?")` holds the hak against the game.
- `make_rule("arrows back to how they were")` takes back one thing, `make_rule("everything back to how it was")` all numbers. A line in the list of a class or race goes away again, too. Other new rows stay, because things in the module may use them: the answer names them.
- Another hak: `make_rule("arrows stack to 500", hak="my_rules")`.
- A hak of somebody else with the same table is only read. All of its rows come along, and the user's own hak goes above it, for only the highest one with a table counts. The answer says so before the yes.
- Everybody who plays needs the hak: `make_release` packs it. A module that runs already takes new numbers when it is loaded again.

## Any other cell
`study_2da("baseitems")` tells what a table and its columns mean, `change_2da` changes any cell. Do that if no recipe fits, and say to the user what you change and why.
A recipe is a few lines of text: whoever knows the table can add one, see `aurora_mcp/libraries/recipes/recipebook/README.md`.
