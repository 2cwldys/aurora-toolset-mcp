<!-- wiki: 💎 | Rare finds | Items with a name, a story and magic that fits the level, and the rarities of a server | What lies there -->
# Rare finds
**One call:** `make_finds` with the user's own words. How many, which things if they matter, how rare, for which level:
```
make_finds(what="five rare finds for level 8")
make_finds(what="a legendary longsword called Winterbrand, of frost, for level 12")
make_finds(what="the chests in the Old Crypt hand out three rare finds")
```
Each find has a name that nothing else in the module has, a text before it is identified, its story after that, magic that belongs together, and its rarity as the color of the name, as last line of the story and as a variable. It is shown first.
Tell the user the names, what each can do and what it is worth. Read them a story or two: that is what they asked for.

## What can be said
- **Which things:** "two epic rings and a rare shield", "three rare weapons", "jewelry". Nothing said: a bit of everything that is worn or wielded. Potions, scrolls and arrows get no rarity.
- **How rare:** "legendary", or any rarity of the module. "Rare finds" are of several rarities, "a rare ring" is one of the rarity Rare, and a single thing without such a word is at least that. "Mythic" or "one of a kind" is the best there is, "very rare" one better than Rare.
- **What its magic is about:** fire, frost, storm, poison, light and undead, death, blood, stone, wind, silence, charm, mind, nature, strength, luck, sea, sight, oath. "Against fire" and "for a wizard" say it, too. Two of them are fine: "of frost and poison". "Four rings, one for each element" are four about fire, frost, storm and poison. Nothing said: each find another one. "Of fire" burns and "against fire" protects. For a wizard, cleric, druid, bard, sorcerer, paladin or ranger there may be a spell more a day.
- **How strong:** by rarity and level. The rarer, the better the blade itself, and then its other magic is raised step by step until the find is worth its share of the dearest single item for that level (guide `loot`), by the game's own price. "+3", "+4 int" and "+5 hide" hold whatever they cost, and the answer says so if that is more than usual. It also says what had no room: poison on a rare dagger for level 9.
- **What it shall not be:** "ten rare finds, no weapons", "without fire", "no light". A price in gold is not used: say the level.
- **Several at once:** "three swords: one rare, one epic, one legendary", "two rare rings for level 3 and two for level 12".
- **Own words:** `called "The Third Door"`, `story: "..."`, `before it is identified: "..."`. Write them yourself if the user wants a certain tone or their own world in it, or says where a thing comes from ("that belonged to a dead king"): ours are good, but know nothing of it. The answer says which words of the user no story tells.

## Where players come upon them
- **Chests:** "the chests in the Old Crypt hand out three rare finds". In 25 of 100 cases one lies in a chest, besides what it holds anyway, and a rarer one less often. "One in ten", "10 %", "every chest", "again after 30 minutes". Each find comes only once, and where chests fill again once more after all were found. Up to ten containers do it, the best hiding places. "All containers" takes every one. The answer says how many finds that makes for whoever opens all of them: with three chests and 25 of 100 it is less than one.
- **For certain, in one chest:** "put a legendary ring for level 9 in a chest in the Old Crypt". That chest holds it, and no other find.
- **Several areas:** "the chests in the Old Crypt and the Deep Mine", "all chests everywhere". They share the finds. "Two rings in the chests of the crypt and an epic sword in the mine" gives each its own.
- **A shop:** "Hilda sells an epic ring". **One spot:** `place(area, [{"what": "Winterbrand", "x": 10, "y": 15}])`. **Somebody carries it:** `make_person(who="a knight with Winterbrand", ...)`.
- **A text on the screen**, if the user wants one: `screen_text(area="Old Crypt", what="when they open the chest: 'Something glitters.'")`, guide `messages`. It comes whenever that chest is opened, also if no find lies in it. Both stay on the chest.
- "No more rare finds in the chests of the Old Crypt" ends it. The finds stay in the palette.

## The rarities of a server
Without a word there are Common, Uncommon, Rare, Epic and Legendary. All of it can be another way:
```
make_finds(what="which rarities are there?")
make_finds(what="the rarities are Worn, Fine, Storied and Mythic")
make_finds(what="the rarity Legendary is gold, one in 200, from level 12")
make_finds(what="add a rarity Mythic: red, one in 500, from level 15")
make_finds(what="the rarity Epic is called Heroic")
make_finds(what="remove the rarity Uncommon")
make_finds(what="the rarities are normal again")
```
- Up to nine. All finds of the module go along: color, line, variable, and the lists of the chests.
- They stand in the variables of the module, `AU_RARITY_1` and so on, each one line: `100 in 1000, Rare, blue, from level 3, 45 % of the magic`. Whoever has the server can change them in the toolset, too.
- "From level 12" is for finds by chance. Who asks for a legendary ring for level 3 gets one, for level 3.

## What is there already
- "Winterbrand is epic", "Winterbrand: story: ...": it keeps its name, story and what its magic is about, and gets as strong as that rarity is. "Winterbrand for level 16", "make Winterbrand stronger", "Winterbrand is of fire", "rename Winterbrand to Summerbrand", "give Winterbrand another story", "all rings are epic".
- Only a sentence that is about an item changes it. "A ring to go with Winterbrand" is a new ring, and so is "an epic ring" where something is called Ring.
- Nothing is deleted here. In the toolset a right click on it in the palette does that.
- "Tag all items of the module for level 8" gives each weapon, armor and jewel of the module the rarity that its worth says. Its magic stays as it is.
- An item that somebody has in the bag already stays as it was.

## For scripts of a server
On each find: `AU_RARITY` (number, 1 is the plainest), `AU_RARITY_NAME`, `AU_LEVEL`. On an area `AU_RARE_1` to `_9` are the blueprints that wait there, by rarity. On a chest `AU_RARE` is the chance in 100 and `AU_RARE_AGAIN` the seconds. With `AU_RARE_OWN` 1 a chest has lists of its own, and holds all that stands in them. The script `au_rare` runs at OnOpen and OnDeath, and what stood there before runs first.

## When it goes wrong
- **"A find can't be ..."**: that kind of thing gets no magic here, or the palette has none of it. Say another one.
- **"Say in which area these chests stand"**: the module has several areas. Name one in the sentence, or give `area`.
- **Nobody finds anything.** It is chance: one chest in four. Say "every chest" to try it, and change it back.
- **After a restart** a server hands them all out anew. The game keeps what was found only as long as it runs, and in saved games.
