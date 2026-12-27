# Update 459: Give somebody a sword, a feat or an ability with a click

2026-12-27 · follows [update 458](0458-the-list-of-what-works-without-a-toolset-is-whole.md)

## What changed

- **Inventory** has a line for each place on the body. A click shows what fits there, from the game, your haks and your own items, with a search. A cross takes it off.
- **Feats and Spells**: feats and special abilities are added from a list and taken away with a click. An ability that is added again works once more a day.
- **Properties** of an item: *Add* asks for the power first and then how strong it is, and shows only what this kind of item can have.
- **Mended:** for a person who stood in an area already, a feat, their strength, their side or their race was answered with *Set and saved*, and nothing of it was in the file. It is now. Whoever gets a weapon also gets the feat that they need for it, and the answer says what they hold.

## What it does for you

You arm a guard or make a magic sword with the mouse alone, without knowing a single name or number.

## Good to know

- The spells of somebody who casts still follow from their class, and the backpack isn't in the window yet. Your agent does both.
- Tried with a real mouse in a browser, in a small made-up game. Not yet looked at in the running game.
- **Local agents** use the same lists through `set_properties` and `edit_blueprint`, see *For agents* on the wiki page.
- **Pitfalls** one is new in [the list](../docs/PITFALLS.md): "Set and saved: Cleave", and nobody had it.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Feats, clothes, weapons and the powers of an item are chosen from lists by hand
