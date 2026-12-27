<!-- wiki: 💎 | Rare finds | Items with a name, a story and magic that fits the level, and the rarities of a server | What lies there -->
# Rare finds
**One call:** `make_finds` with the user's own words. How many, which things if they matter, how rare, for which level:
```
make_finds(what="five rare finds for level 8")
make_finds(what="a legendary longsword called Winterbrand, of frost, for level 12")
make_finds(what="the chests in the Old Crypt hand out three rare finds")
```
Each find has a name that no other item has, a text before it is identified, its story after that, magic that belongs together, and its rarity as the color of the name, as last line of the story and as a variable. It is shown first.
Tell the user the names, what each can do and what it is worth. Read them a story or two: that is what they asked for.

## What can be said
- **Which things:** "two epic rings and a rare shield", "three rare weapons", "jewelry". Nothing said: a bit of everything that is worn or wielded. Potions, scrolls and arrows get no rarity.
- **How rare:** "legendary", or any rarity of the module. "Rare finds" are of several rarities, "a rare ring" is one of the rarity Rare, and a single thing without such a word is at least that. "Mythic" or "one of a kind" is the best there is, "very rare" one better than Rare.
- **What its magic is about:** fire, frost, storm, poison, light and undead, death, blood, stone, wind, silence, charm, mind, nature, strength, luck, sea, sight, oath. "Against fire" and "for a wizard" say it, too. Two of them are fine: "of frost and poison". "Four rings, one for each element" are four about fire, frost, storm and poison. Nothing said: each find another one.
- **How strong:** by rarity and level. The effects are raised one by one until the find is worth its share of the dearest single item for that level (guide `loot`), by the game's own price. "+3" holds whatever it costs, and the answer says so if that is more than usual.
- **Own words:** `called "The Third Door"`, `story: "..."`, `before it is identified: "..."`. Write them yourself if the user wants a certain tone or their own world in it, or says where a thing comes from ("that belonged to a dead king"): ours are good, but know nothing of it. The answer says which words of the user no story tells.

## Where players come upon them
- **Chests:** "the chests in the Old Crypt hand out three rare finds". In 25 of 100 cases one lies in a chest, besides what it holds anyway, and a rarer one less often. "One in ten", "every chest", "again after 30 minutes". Each find comes only once, and where chests fill again once more after all were found. Up to ten containers do it, the best hiding places. "All containers" takes every one.
- **A shop:** "Hilda sells an epic ring". **One spot:** `place(area, [{"what": "Winterbrand", "x": 10, "y": 15}])`. **Somebody carries it:** `make_person(who="a knight with Winterbrand", ...)`.
- **A text on the screen**, if the user wants one: `screen_text(area="Old Crypt", what="when they open the chest: 'Something glitters.'")`, guide `messages`. It comes whenever that chest is opened, also if no find lies in it. Both stay on the chest.
- "No more rare finds in the chests of the Old Crypt" ends it. The finds stay in the palette.

## The rarities of a server
Without a word there are Common, Uncommon, Rare, Epic and Legendary. All of it can be another way:
```
make_finds(what="which rarities are there?")
make_finds(what="the rarities are Worn, Fine, Storied and Mythic")
make_finds(what="the rarity Legendary is purple, one in 200, from level 12")
make_finds(what="add a rarity Mythic: red, one in 500, from level 15")
make_finds(what="the rarity Epic is called Heroic")
make_finds(what="remove the rarity Uncommon")
```
- Up to nine. All finds of the module go along: color, line, variable, and the lists of the chests.
- They stand in the variables of the module, `AU_RARITY_1` and so on, each one line: `100 in 1000, Rare, blue, from level 3, 45 % of the magic`. Whoever has the server can change them in the toolset, too.
- "From level 12" is for finds by chance. Who asks for a legendary ring for level 3 gets one, for level 3.

## What is there already
- "Winterbrand is epic", "Winterbrand: story: ...": it keeps its name, story and what its magic is about, and gets as strong as that rarity is.
- "Tag all items of the module for level 8" gives each weapon, armor and jewel of the module the rarity that its worth says. Its magic stays as it is.
- An item that somebody has in the bag already stays as it was.

## For scripts of a server
On each find: `AU_RARITY` (number, 1 is the plainest), `AU_RARITY_NAME`, `AU_LEVEL`. On an area `AU_RARE_1` to `_9` are the blueprints that wait there, by rarity. On a chest `AU_RARE` is the chance in 100 and `AU_RARE_AGAIN` the seconds. The script `au_rare` runs at OnOpen and OnDeath, and what stood there before runs first.

## When it goes wrong
- **"A find can't be ..."**: that kind of thing gets no magic here, or the palette has none of it. Say another one.
- **"Say in which area these chests stand"**: the module has several areas. Name one in the sentence, or give `area`.
- **Nobody finds anything.** It is chance: one chest in four. Say "every chest" to try it, and change it back.
- **After a restart** a server hands them all out anew. The game keeps what was found only as long as it runs, and in saved games.
