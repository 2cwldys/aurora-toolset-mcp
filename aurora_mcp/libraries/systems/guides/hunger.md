<!-- wiki: 🍞 | Hunger and thirst | Players eat and drink, or they get weaker. How long it lasts is one sentence | Players who have to eat -->
# Hunger and thirst
**One call:** `make_system` with the user's own words. It works in every module, and needs no area:
```
make_system(what="players get hungry and thirsty: food lasts four hours and water three")
make_system(what="players have to eat every two hours, no thirst. Whoever starves dies")
```
Then somebody has to sell it: `make_shop(area="The Inn", what="the innkeeper also sells bread, hot meals and jugs of water")`.

## What can be said
- **How long it lasts:** "food lasts six hours", "players drink every 90 minutes", "hunger and thirst after two hours". It is real time in the game. Nothing said: four hours and three.
- **Only one of them:** "only hunger", "no thirst", "players need water, but no food".
- **Whether somebody dies of it:** "whoever starves dies", "nobody dies of it". Nothing said: nobody does.

Each later sentence changes what it names, and the rest stays. "How hungry do players get?" reads it back. "Take the hunger away" puts all back as it was.

## How it goes
1. Everybody begins full. While they play it gets less. Nobody gets hungry while they are not online.
2. Below half, all six abilities are 1 less. Below a quarter they are 2 less. Players read it when it changes, and not in between.
3. Whoever eats or drinks gets back what the thing gives, at most until they are full.
4. A well, a fountain or a water trough that stands in the module gives all the water one can drink. The next ones that are made do so after any sentence about hunger.
5. Whoever died for whatever reason comes back at least half full.
6. `-needs` in the chat says how one is. Nobody else hears it.

## What it is made of
- `au_needs` at OnHeartbeat, OnClientEnter, OnActivateItem and OnPlayerChat of the module, and at OnUsed of each well. What stood there before runs as well.
- The rules are variables of the module: `AU_NEEDS_FOOD` and `AU_NEEDS_WATER` in minutes, `AU_NEEDS_DIES`.
- Three items: `au_bread`, `au_meal`, `au_water`. Any other item is food with the variable `AU_FOOD` or `AU_DRINK` in percent, and the property *Cast Spell: Unique Power Self Only, Single Use*. A thing in an area is a well with `AU_DRINK`.
- The campaign database `au_needs` keeps how hungry each character is.

## When it goes wrong
- **"no shop sells any of it"**: players would only get weaker. Fill a shop, or put bread into chests.
- **Fish, meat and ale of the game do nothing**: they lack the property. Give a copy of them the property and the variable.
- **It goes too fast or too slowly**: say how long food lasts. Don't touch the clock of the game for it, as only real time counts.
- **"NOT DONE"** names what was not understood: make that with the other tools.
