<!-- wiki: 🛒 | Shops | Who sells what, for which level and at which price, from a sentence | Who lives there -->
# Shops
**One call:** `make_shop` with the user's own words. Who sells it, what, for which level, how dear:
```
make_shop(area="Smithy", what="a blacksmith who sells weapons and armor, for level 5, 20 percent cheaper")
```
If nobody there is a blacksmith yet, it makes one, as `make_person` would. It looks for the goods in the module, its haks and the game, takes what fits the level, lays them out so that none covers another, and sets the store beside its keeper. A click opens it. A new one is shown first.
Tell the user what the answer says: how many things and at what prices, for which level and why, and each "The game has no ..., so nobody can buy that".

- **Or in the sentence for the person.** `make_person(who="Hilda, a dwarven blacksmith with a red braid who sells weapons and armor", area="Smithy")` makes both. What somebody looks like belongs there.
- **The area first.** `new_area(rooms="a smithy with a blacksmith who sells weapons")` makes the room and names whoever is still missing: give these words to `make_person` or `make_shop`.
- **Several shops?** One call for each.
- **It looks before you do:** `make_shop(area="Smithy", what="what is sold here?")` lists every shop there, also those that somebody made by hand, and changes nothing.

## What can be said
- **What:** kinds (weapons, armor, shields, clothes, potions, scrolls, wands, rings, food, drinks, gems, books, ammunition, tools), more exactly (longswords, healing potions, scrolls of fireball, bows and arrows), a name ("Longsword +2"), "magic", "ordinary" or "fine" in front of it, "everything". A thing of your own from `make_item` by its name.
- **Plain goods that the game has none of** are made on the way, without a hak: bread, cheese, honey, milk, eggs, fruit, vegetables, soup, sausages, salt, spices, mead, cider, flowers, candles, lanterns, ropes, firewood, coal, toys, silk, cloth,
  carpets, furs, leather, pottery, perfume, ink, quills, paper. They lie in the palette under Homemade, cost a little and do nothing. "A stall that sells honey, candles and toys" works at once.
- **What not:** "but no scrolls", "no longer sells axes", "never sells magic".
- **How many:** "ten healing potions" are ten in all, "two of each". Not said: ordinary things and what one uses up never run out, of each thing with powers there is one.
- **The level:** "for level 5". Not said, in this order: as before, the level of the area, of its fights, of another shop there, of the rest of the module, and 1. It says how dear a thing with powers may be, as for the loot of a chest. Without powers it may cost 2,000 gold for any level. What the user calls by its name is there in any case, and the answer says so if it is too dear.
- **Prices:** "at half price", "20 percent cheaper", "cheap", "expensive", "at 120 percent". The usual 150 % of what a thing is worth is the measure for all of these. "Everything" costs that, not one thing: a store knows only one percentage.
- **What it buys:** "buys only weapons", "buys everything but armor", "buys nothing", "also buys stolen goods", "pays 50 percent", "has 500 gold", "pays at most 1000 gold for a thing", "identifies things for 50 gold".
- **When:** "from 8 to 18", "only at night", "by day", "always open".

## Change it
Say it about the one who is there: "he also sells ten healing potions" adds, "the smith sells only axes" puts these in place of all else, "no longer sells scrolls" takes out, "20 percent cheaper", "for level 8", "close the shop". "He", "she" and "the shop" mean the only keeper of the area. With several, name one: "the baker also sells ale".
- **What somebody put in or took out by hand stays so,** until the words ask for that very thing. A store that the user made is only added to, and its prices stay.
- **Closing** takes the store, its variables, its hours and our line in the conversation away. The blueprint stays in the palette.

## What it makes
- A store `SHOP_NAME` where its keeper stands, and its blueprint `shop_name` in the palette. All of it can be changed in the toolset: prices, goods, what it won't buy.
- **A click opens it** (`au_react`, guide `life`). Somebody with one line of their own, such as "Come in!", says it over their head then.
- **They have a conversation?** Then a click must begin that, so it gets an answer for players: "Show me what you have." (`au_shop`). If one of the user's own lines asks for the goods, that one opens the shop. A conversation that comes later gets it, too.

| Variable of the keeper | Meaning |
|---|---|
| AU_SELLS | what was said: "level 5 &#124; weapons &#124; armor &#124; no scrolls" |
| AU_LAID | what lies in the store because of that. All that differs from it was done by hand |
| AU_SHOP or AU_STORE | the tag of the store that a click opens, or a line of the conversation |

## When it goes wrong
- **"The game has no lamp oil".** Nothing in the module, its haks or the game is called that. `make_item` makes one, then "Berta also sells lamp oil". Is it called otherwise? `find_blueprints` shows it.
- **"It wasn't said who sells that".** Several are there: say the name.
- **"Nobody ... is called Berta".** A few words more, and she is made: "Berta, a stout innkeeper, sells ale".
- **All of it is too weak or too dear.** The level is a guess, and the answer says from what: "for level 8".
- **Nothing happens at a click.** Outside of its hours they say so. A dead or fighting keeper opens nothing.
- **A thing is sold out.** That is so for things with powers: "two of each", or "never runs out".
