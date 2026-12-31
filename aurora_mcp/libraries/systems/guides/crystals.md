<!-- wiki: 💠 | Crystals that lead back | A crystal remembers a spot and takes its owner back there, once or again and again, for gold or for nothing, alone or with friends | Mark a spot and return to it -->
# Crystals that lead back
**One call:** `make_system` with the user's own words. It needs no area:
```
make_system(what="a crystal of return that remembers a spot and leads players back to it")
```
Then somebody has to sell it: `make_shop(area="The Inn", what="the innkeeper also sells crystals of return")`.

## What can be said
- **How often:** "it breaks after three journeys", "it leads back once", "the crystals never break". Nothing said: again and again.
- **What it costs:** "each way back costs 50 gold", "the way back costs nothing".
- **How often each player can:** "only once every 10 minutes", "once an hour", "at any time".
- **How long they stand still for it:** "they stand still for ten seconds", "at once". Nothing said: six seconds.
- **Who goes:** "friends come along", "friends stay behind". Nothing said: only the owner.
- **Where not:** "not in the Old Crypt", "nobody gets out of the Old Crypt with it", "the crystals work again in the Old Crypt".

Each later sentence changes what it names, and the rest stays. "How is it with the crystals?" reads it back. "Take the crystals away" ends it: those in the bags of players do nothing then.

## How it goes
1. Used on the ground, the crystal remembers where its owner stands. The first time it does so whatever it is used on.
2. Used on themselves, it leads them there from any area. They stand still for some seconds. Whoever moves, fights or dies meanwhile stays where they are and pays nothing.
3. The spot belongs to the crystal. It is there after a restart, and a friend who gets the crystal comes to the same spot.
4. With friends: those of the party who stand within five meters and don't fight.

## What it is made of
- `au_mark` at OnActivateItem of the module. What stood there before runs as well.
- The variables of the module that begin with `AU_MARK_`, and `AU_MARK` = -1 on an area in which the crystals do nothing. They are explained at the top of the script.
- The item `au_crystal`, in the palette under Miscellaneous. Another item with the tag `AU_CRYSTAL` and "Unique Power" on a target does the same.

## Which one is right
- **Travel stones** (guide `stones`) stand in the world, and each player has to find them. They are roads between towns.
- **A crystal** is carried, and players choose the spot themselves. It is the way home from a dungeon.

## When it goes wrong
- **Players leave a dungeon in the middle of it:** say in which area it shall not work. That also keeps them from marking a spot behind a locked door.
- **"finds no way to the spot":** the area was taken out of the module, or the crystals do nothing there now.
- **"NOT DONE"** names what was not understood: make that with the other tools.
