<!-- study: feature | 🛒 | Shops | Say who sells what, for which level and how dear. A click on them opens the shop, and one sentence changes it | shops, make_shop | shop_smithy.webp -->
# Shops

*"Hilda, a dwarven blacksmith with a red braid, who sells weapons and armor."* She stands at her anvil, and whoever clicks on her sees a shop full of blades, shields and mail that fit the level of your module. *"She also sells ten healing potions."* Now she has them, too.

<div align="center">
<img src="../../../../docs/images/shop_smithy.webp" alt="Hilda with a red braid and a leather apron stands with her hammer at the anvil, beside her the forge. The panel on the right says what she sells: weapons, armor, ten healing potions, for level 8" width="80%">
</div>

By hand a shop is a store object, a hundred things dragged into it one by one, five prices, a conversation, and a script that opens it. Here it is one sentence, and everything in it can be changed in the toolset afterwards.

## Say it like this

| You say | What comes of it |
|---|---|
| "a blacksmith who sells weapons and armor" | A shop for the smith who is there. Nobody there yet? Then the smith is made, too |
| "the innkeeper sells ale, wine and meat" | Whoever stands there already gets the shop |
| "she also sells ten healing potions" | They are added, ten in all |
| "the smith sells only axes" | Axes, in place of all that was there |
| "no longer sells scrolls", "but no magic" | Taken out again |
| "for level 8" | Better and dearer things, chosen anew |
| "20 percent cheaper", "at half price", "expensive" | What players pay |
| "buys only weapons", "buys everything but armor", "buys nothing" | What players can sell there |
| "has 500 gold", "buys stolen goods", "identifies things for 50 gold" | The rest of what a store of the game can do |
| "from 8 to 18", "only at night" | At other times they tell when to come back |
| "what is sold here?" | A list of every shop in the area. Nothing is changed |
| "close the shop" | It is gone, and the smith stays |

<details>
<summary><b>What can be sold?</b></summary>

- **Kinds:** weapons, armor, shields, helmets, clothes, ammunition, potions, scrolls, wands, rings, necklaces, jewelry, gems, food, drinks, books, instruments, torches, traps, tools for locks.
- **Plain things of every day**, which the game doesn't have and which are made on the way: bread, cheese, honey, eggs, fruit, vegetables, spices, mead, cider, flowers, candles, ropes, firewood, toys, silk, wool, linen, cloth, cow bells, apple pies, honey cakes, carpets, furs, pottery, perfume, ink and paper. *"A stall that sells honey, candles and toys"* needs no hak.
- **More exactly:** longswords, bows and arrows, healing potions, scrolls of fireball.
- **By name:** *"Longsword +2"*. Also your own things: *"Hilda also sells Frostbite"*, once you have made that sword.
- **With a word before it:** *"magic swords"*, *"ordinary armor"*, *"fine weapons"*, *"a dozen arrows"*, *"two of each"*.
- **"Everything"** is a bit of each for every day, as in a village store.

</details>

## Where the goods come from

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_shop_tall.svg">
  <img src="../../../../docs/images/flow_shop.svg" alt="You say who sells what. The goods are looked for in the game, the haks and your own module, and those that are too dear for the level of the area are left out. What remains goes into a store beside its keeper, and a player opens it with a click or a question. Say more, and the same store is changed" width="100%">
</picture>

- **Homemade:** some forty plain goods of our own, with a name, a line to read and a small price. You find them in the palette under *Homemade* and can change each of them.
- **From the palette:** the things of the game, of your haks, and those that you made. *"Weapons"* is what lies in the folders for weapons.
- **For the level.** The game has a table of how much a single thing may be worth for each level. A shop for level 3 has no sword that only somebody of level 12 could use. Plain things are always there, even full plate.
- **Nobody said a level?** Then it takes the one of the area, of the fights there, or of the other shops, and the answer says which.
- **How many?** Plain things, arrows, potions and scrolls never run out. Of each thing with powers there is one, so a magic sword that is sold is gone.

## Step by step

1. **First the place.** *"A small smithy with an anvil and a forge."*
2. **Then whoever keeps the shop,** with their looks and their goods in one sentence: *"Hilda, a dwarven blacksmith with a red braid in a leather apron who sells weapons and armor."*
3. **Read what is shown.** Nothing is made yet:
   ```
   Hilda sells 84 different things, for level 1 (nobody said one, and no area of this module is for a level yet):
   - weapons: 45, from Arrow for 1 gold to Longbow +1 for 831
   - armor: 39, from Tanarukk Battle Gloves for 2 gold to Full Plate for 2,250
   59 of these things never run out, of the others there is one each.
   Prices are 150 % of what a thing is worth. For what players bring it pays 35 %.
   A click on Hilda opens the shop.
   ```
4. **Change it as you like.** *"Hilda also sells ten healing potions, for level 8, and everything is 20 percent cheaper."*
   ```
   Hilda sells 100 different things now, for level 8 (as you said):
   - weapons: 56, from Arrow for 1 gold to Lesser Oathbow for 13,467
   - armor: 39, from Tanarukk Battle Gloves for 2 gold to Goblin Shield of Nulbish for 12,873
   - ten healing potions: 10 in all, 5 different ones, from Potion of Cure Light Wounds for 24 gold to Potion of Heal for 1,584
   59 of these things never run out, of the others there is only so much.
   Prices are 120 % of what a thing is worth. For what players bring it pays 35 %.
   A click on Hilda opens the shop.
   ```
5. **Say yes once,** for the smithy, Hilda and her shop together.
6. **Play it.** Click on her.

<div align="center">
<img src="../../../../docs/images/shop_bottle.webp" alt="Elira in a green robe stands behind her counter with scales and a candle on it, behind her shelves full of books" width="80%">
</div>

*"Elira, an elven alchemist in a green robe behind the counter, who sells healing potions, antidotes and scrolls of fireball, for level 3."* Each trade has its place: a merchant goes behind the counter, a smith to the anvil.

## What they say

- **One line of their own:** *"... says 'Come in, come in!'"* They say it over their head when a click opens the shop.
- **A whole conversation:** then a click begins the talk, as it must, and players get an answer more: *"Show me what you have."* That opens the shop. You wrote such an answer yourself, *"Show me your wares"*? Then yours does it, and none is added.
- **It doesn't matter what comes first.** A shop finds the conversation, and a conversation that is written later finds the shop.

## In the toolset

- The store stands where its keeper stands and is called `SHOP_HILDA`. Open it: all prices, all goods and what it won't buy are there, as if you had made it by hand.
- **What you put in or take out by hand stays so.** The next sentence about the shop leaves it alone, unless you ask for that very thing.
- **A store that you made yourself** is only added to. Its prices stay, until you say others.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "The game has no lamp oil, so nobody can buy that yet" | Nothing in the game, your haks or your module is called that | *"Make a flask of lamp oil"*, then *"Berta also sells lamp oil"* |
| "It wasn't said who sells that" | More than one keeps a shop there | *"The innkeeper sells ale"* |
| "Nobody in Smithy is called 'Berta'" | A name alone says nothing about how she looks | *"Berta, a stout innkeeper in blue, sells ale"* |
| Everything is too weak, or nobody can pay for it | The level was a guess. The answer says from what | *"for level 8"* |
| Nothing opens at a click | It is closed at that hour, or there is a fight | Come back by day. *"The shop is always open"* |
| The sword that was there is gone | Somebody bought it, and there was one | *"two of each"*, *"never runs out"* |
| "Potions at half price" made all of it cheaper | A store of the game has one price level for everything in it | Two keepers with a shop each |

## Small things

- *"Two merchants who sell ale"* keep one shop together.
- *"A fence who buys stolen goods, sells rings and is open only at night"*: all of that is one sentence.
- A guard who says *"The smith sells the best swords"* gets no shop. That is only talk.
- *"Half price"* is half of the usual 150 percent of what a thing is worth. *"At 75 percent"* says the same exactly.

## For agents

- **One call with the user's own words.** The looks of somebody new belong to `make_person`, and what they sell may stay in that sentence. The shop is made with them:

```python
make_person(who="Hilda, a dwarven blacksmith with a red braid in a leather apron who sells weapons and armor", area="Smithy")
```

- **About somebody who is there,** or for a shop alone:

```python
make_shop(area="Smithy", what="Hilda also sells ten healing potions, for level 8, and everything is 20 percent cheaper")
make_shop(area="Smithy", what="a merchant who sells ale and wine from 8 to 18")
```

- **Look before you guess.** This lists every shop there and changes nothing:

```python
make_shop(area="Smithy", what="what is sold here?")
```

- **Don't list goods yourself.** Give "weapons and armor" on as it was said: the tool knows the palette and the level. Only what the user named goes in by name.
- **Something is missing in the game?** The answer names it. Make it with `make_item`, then add it: "Hilda also sells" and its name.
- **A conversation** is written with `write_conversation` as always. The answer says when a line opens the shop. No script and no store is to be made by hand.
- **Tell the user** for which level the goods are and why, how many there are and at what price, and what the game doesn't have.
- `review_area` counts a shop as one demand of the wish: it is met when somebody there keeps one with these goods.

**A local agent** gets the tool by itself when the user speaks of a shop, a merchant or of selling something.
