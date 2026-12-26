# Update 311: Your own things keep what you gave them, in every module that has your hak

2026-12-26 · follows [update 310](0310-several-people-on-one-module-hand-over-your-part-t.md)

<!-- together: one thing for the user, what they made keeps what they gave it, and each part of it lives in another library -->

## What changed

- **A second module with your hak knows what is in it.** The shape of your tower lies in the hak, and its blueprint in the module it was made for. A second module had the one without the other, and only said that no placeable is called so. `add_haks` names now what is there, and one call brings it: `store("take", "my_things > Small Tower")`, or *"everything"*.
- **What you make from a sentence can be changed in the toolset.** A chest or a table had its blueprint in the hak, where the toolset can't open it. It goes into the module itself now, and keeps its lock, its script and its name when you change it with another sentence or give it another shape.
- **Change your mind before your yes.** *"No, of black iron"*: the thing is drawn again, by itself and where it stands. Before, only the words had changed, and the picture showed the old one.
- **A lock, a price or a script needs no look.** *"Lock the chest"* failed for chests, doors and merchants as long as new things were shown first. It works now. If the chest itself is only shown so far, the lock waits for the same yes.
- **What stands in an area goes along.** Make a chest or a wolf of your own once more, and those that already stand somewhere get the new name, the click and the inventory, too. What somebody changed there by hand stays, and you are told.
- **Changing one module doesn't secretly change another.** Two modules can share a hak. If your new tower would take the place of an older one that stands in another module, the answer says so, with its name and its module.
- **Also while no module is open** your own sword or tower is still the same one when it is made once more. It got a new number, and everybody who carried it kept the old blade.
- **A black sword that you took over from another module stays black** when it gets a glow.
- **A chest that is made once more without a lid** no longer tries to open.
- **It is called as you wrote it:** Witch's Kettle, and no longer Witch'S Kettle.
- **On a busy computer** the toolset sometimes shows its window for an import a moment later. The program saved too early then and said *"Not in the saved module as wanted"*. It waits for that window now.

## What it does for you

Make something once, use it in all of your modules, and change it as often as you like. It stays one thing, with everything you gave it.

## Good to know

- What lives in which hak is known for things made from this update on. Older ones are found in the module they were made for: `store` takes them from there.
- **Local agents** are told the exact call that brings a thing over, so they only have to repeat it.
- **Pitfalls** 14 new entries in [the list](../docs/PITFALLS.md), one for each fault above. In most of them a thing was known by its file, its number or its picture, and not by its name.
- **Wiki** feature: [Your own things](../aurora_mcp/libraries/things/study/own_things.md)

## Commits in it

- A second module with the same hak is told what lives in the first, and gets it with one call
- An own chest that is made once more without a lid no longer tries to open
- Made once more while no module is open, your own sword or tower is still the same one
- What you make from a sentence can be opened and changed in the toolset, and keeps its lock and its script
- A sculpted chest keeps its lock, its script and its name when it gets another shape
- You are told when a model of yours changes a thing in another module, too
- A black sword that you took over from another module stays black when it gets a glow
- What stands in an area goes along when you make a thing or a monster of your own once more
- What is made comes into the module on a busy computer, too, instead of "Not in the saved module as wanted"
- Chests, doors and merchants can be changed again while new things are shown first: a lock needs no look
- New things are called as you wrote it, also with an apostrophe: Witch's Kettle, not Witch'S Kettle
- "No, of black iron": a thing that you change before your yes is drawn again, also in the place where it stands
- The wiki explains your own things: made from a sentence, changed a week later, and taken along into another module
