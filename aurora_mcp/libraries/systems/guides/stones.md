<!-- wiki: 🗿 | Travel stones | Stones that players find once, and between which they travel from then on | stones -->
# Travel stones

Call `make_system` with the words of the user. It needs two areas at least.

## One call
`make_system(what="travel stones in Millbrook, the Old Mill and the Crypt")` puts a stone with runes on open floor in each of them. Whoever uses one chooses from a list where to go.

## What can be said
Each works in the first sentence and later by itself. Then only this changes.
- **Where:** "travel stones in Millbrook and the Old Mill", "travel stones in every area", "waystones in all areas except the Crypt", "a travel stone in the Crypt, too", "no stone in the Crypt any more".
- **Found first or not:** "players have to find each stone first", "everybody knows all stones from the beginning". Without a word they have to be found.
- **What it costs:** "each journey costs 50 gold", "travelling is free".
- **How often:** "players can travel only once every 10 minutes", "one can travel again after an hour", "they can travel at any time".

`make_system(what="how are the travel stones?")` reads it back. `make_system(what="take the travel stones away")` ends it. If they come back later, everybody still knows those they had found.

## How it goes
- The first touch counts as found, for this character and also after a restart.
- The list has nine stones on a page. The name in it is that of the stone, at first that of its area.
- Nobody can escape from a fight or a monster with a travel stone: it is silent while they fight.
- A dungeon master knows all of them, pays nothing and never waits.

## What it is made of
- Variables of the module: AU_STONE_COST in gold, AU_STONE_WAIT in minutes, AU_STONE_ALL = 1 if they needn't be found.
- A stone is anything one can use with the tag AU_STONE and the script `au_stone` at OnUsed. A copy in another area belongs to the others at once, so another look is only another model.
- What was found is kept in the campaign database `au_stone`, by the file name of the area. Another title changes nothing.
