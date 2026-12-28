<!-- study: feature | 🍞 | Hunger and thirst | Players eat and drink, or they get weaker. How long it lasts, and whether somebody dies of it, is one sentence | hunger, make_system | hunger_well.webp -->
# Hunger and thirst

*"Players get hungry and thirsty: food lasts four hours and water three."* From then on the innkeeper is somebody whom players need, the well in the square is more than a decoration, and a week in the desert is a plan and not a walk.

<div align="center">
<img src="../../../../docs/images/hunger_well.webp" alt="A village green with a stone well. A ranger in green, a dwarf and another traveler stand around it, and a cook in a white apron" width="80%">
</div>

Hunger is quickly said and slowly built. A clock for each player, what is left over a restart, effects that go away again and take no other with them, bread that can be eaten, a word for the chat, and messages that don't fill the screen every six seconds.

## Say it like this

| You say | What happens |
|---|---|
| "players get hungry and thirsty: food lasts four hours and water three" | All of it, with bread, a hot meal and a jug of water |
| "players have to eat every two hours, no thirst" | Only hunger |
| "whoever starves dies" | Nobody does until you say so |
| "food lasts six hours" | Only this changes |
| "how hungry do players get?" | The rules as they are now |
| "take the hunger away" | All is as it was before |
| "the innkeeper also sells bread, hot meals and jugs of water" | Where they buy it |

## A day of a player

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_hunger_tall.svg">
  <img src="../../../../docs/images/flow_hunger.svg" alt="A player begins full. While they play it gets less. Below half they are a little weaker, below a quarter weaker still. They eat or drink from a well, and are well again" width="100%">
</picture>

- **It gets less** while they play. Whoever is away for a week comes back as hungry as they left.
- **Below half** all six abilities are 1 less, and the player reads it once: "You get weaker: it is time to eat and drink."
- **Below a quarter** it is 2.
- **Nothing left** is as bad as that, and no worse, if you haven't said that somebody starves.
- **They eat.** Bread fills a quarter, a hot meal more than half. A well quenches all thirst for nothing.

An example with your numbers: food lasts 240 minutes. After two hours a player is at 50 %, and a little later they read that they get weaker. One loaf brings them back to 74 %, and that is good for another hour before it begins again.

## What has been thought of

- **The clock of the game** runs faster than ours, and jumps when somebody rests or when you set it. Here only real time counts.
- **A server that restarts:** once a minute it is written down how hungry each character is.
- **Somebody with nothing left** who leaves and comes back still has nothing. It isn't a free meal.
- **A spell that heals weakness** takes it away for a few seconds. Only food helps for good.
- **Blessings and curses** of others stay: only the effect of hunger is taken off.
- **Whoever died** comes back at least half full, or they would starve again on the way to the inn.
- **Whoever leads the game** is never hungry.

## Ideas for your world

- **A desert or a deep mine** in which no well stands. The way through it is then a question of how many jugs somebody carries.
- **A cook who is somebody.** Let the only cook of the village be a player's friend, or their enemy.
- **Food of your own:** a feast that fills everything, berries that give five percent, seawater that nobody should drink.
- **Gentle numbers.** Players come to play and not to eat. Start with long times and nobody who dies, and ask them after a week.

## Step by step

1. **Say how long it lasts.** The answer reads it back to you.
2. **Let somebody sell it:** an innkeeper, a cook, a market.
3. **Put a well where people meet.** Each one that stands there already gives water at once. After a new one say any sentence about hunger again.
4. **Say yes.**
5. **Try it in the game:** say "food lasts four minutes" for a test, watch it, eat something, and set it back.

## In the toolset

- **The rules** are variables of the module: `AU_NEEDS_FOOD` and `AU_NEEDS_WATER` in minutes, `AU_NEEDS_DIES`.
- **Food of your own** is any item with the variable `AU_FOOD` or `AU_DRINK`, a whole number in percent, and the property *Cast Spell: Unique Power Self Only* with *Single Use*. Without the property nobody can use it.
- **A well** is any thing with the variable `AU_DRINK` and `au_needs` at *OnUsed*.

## When it goes wrong

- **"no shop sells any of it":** players would only get weaker. Let somebody sell it before they come.
- **Players eat fish or drink ale, and nothing happens:** the things of the game don't have the property. Make a copy that has it.
- **Nothing gets less:** another script stands at *OnHeartbeat* of the module. Ask what is wrong with the module, and it is named.
- **Players complain that it fills the chat:** it says something only when it changes. If you read it more often, another script of yours does it, too.

## For agents

- One tool, `make_system`, and guide `hunger` with all that can be said. It needs no area.
- Afterwards ask who sells it, and use `make_shop`. The answer says so when nobody does.
- "A hungry wolf" or "a tavern with food" is no rule: only words about players who get hungry make one.
- For dying in general it is the same tool: "when players die, they wake up in the temple". Both work beside each other.
