# Update 288: Your own swords, towers and monsters can be changed, and keep what they got

2026-12-25 · follows [update 287](0287-two-quick-saves-are-told-apart.md)

## What changed

- **What you made from a model can be changed as soon as it is in the module.** A sword, a suit of armor or a tower from Blender that was made before its hak was in the module had its blueprint only in that hak. There the toolset can't open it, and *"give the sword fire damage"* was answered with *"that is a standard item of the game"*. With `add_haks` the blueprint goes into the module itself now, among your own things in the palette.
- **A sword that got magic is sold and found with it.** The game looks into the haks before it looks into the module. So a merchant or a chest that came later had the sword as it was once made, without its magic. Now the hak lets go of the blueprint as soon as the module has it.
- **Made once more it stays the same thing.** *"Make the blade longer"* gave the sword another number, so everybody who had one kept the short blade, and its magic, its price and its scripts were gone. Now only what you ask for is new: its shape, its name, its colors. A coat that you took off is off.
- **The same for monsters.** A wolf that you make larger keeps its level, its talk, its scripts, and the portrait that was painted for it or that you gave it from a picture.
- **After your yes the new one is new in the game, too.** If a hak had an older blueprint of the same name, the toolset showed the new one and the game took the old one.
- **You are told when a hak gets in the way.** If one of the module's haks has a blueprint, a script or a conversation with the name of one in the module, you could change it as often as you liked, and in the game it stayed as it was. `check_haks` lists such files now, and `edit_blueprint` says it at once, with what to do.
- **Two different things never share a file name by accident.** A sword that got the name of a tower took its pictures away. That is refused now, with a word on what already has the name.
- **Fast mode is faster with models of your own.** Models, `add_haks` and `place` in one go open the module once less.

## What it does for you

Try a shape, give it magic, sell it, and change the shape as often as you like. Nothing you did to it in between is lost, and whoever carries it has the new one in hand.

## Good to know

- It takes no more openings than before: all blueprints come in with the one trip that `add_haks` makes anyway, at most with one import more, which takes seconds.
- If the module has a blueprint of that name that somebody changed since, that one stays, and the answer says so.
- Blueprints that lay in a hak before this update stay there, for other modules may count on them. `check_haks` names those that get in the way.
- That the game takes the hak's version first is what the wiki of the game says ([Content Load Order](https://nwn.wiki/display/NWN1/Content+Load+Order)). It wasn't tried in the game itself.
- **Local agents** need one step less: `edit_blueprint` finds by its name what they have just made.
- **Pitfalls** eight are written down in [the list](../docs/PITFALLS.md): the older blueprint in the hak that the game takes, the sword without its magic, the new number of a sword that is made once more, the larger wolf that lost its level, the change that nobody sees in the game, `add_haks` between other steps, the coat that was still there after "no coat", and a test on paper that stayed green because nobody holds a hak open there.

## Commits in it

- What is made anew after your yes is new in the game, too, not only in the toolset
- A sword, a suit or a tower of your own that is made once more keeps its magic, its price and its scripts
- In fast mode, a hak that is added between other steps costs no opening of its own
- What you made before its hak was in the module goes into the module itself, where it can be changed
- A monster of your own keeps its level, its talk and its portrait when you make it once more
- You are told when the game takes a file from a hak, whatever your module has
- A coat that you took off an armor of your own is off, when it is made once more
