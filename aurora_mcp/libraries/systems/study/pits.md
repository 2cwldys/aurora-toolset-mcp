<!-- study: feature | 🥊 | Fighting pits and duels | Players fight each other for a stake, others bet on them, and whoever dies is only beaten: one sentence for a whole pit | pits, make_system | pit_fight.webp -->
# Fighting pits and duels

*"A fighting pit in the arena, one against one for 100 gold, and the audience can bet 50 gold."* Two players step up, the others put their gold on one of them, and four seconds later the whole hall holds its breath.

<div align="center">
<img src="../../../../docs/images/pit_fight.webp" alt="An old arena hall. A woman in red with sword and shield stands across from a dwarf in blue with an axe. Townsfolk look on from all sides" width="80%">
</div>

Players love to try their strength on each other, and hate to lose their things over it. In a pit nobody loses anything but the stake. By hand it is a talk with a dozen conditions, a clock, two lists of players, a script where players die, and all the ways in which a fight never ends: somebody leaves the game, runs away, or both fall at once.

## Say it like this

| You say | What happens |
|---|---|
| "a fighting pit in the arena, one against one for 100 gold, and the audience can bet 50 gold" | All of it, with a pit master beside the pit |
| "a duel ring in Millbrook run by Captain Hale, two against two, no bets, for honor" | Somebody of your own runs it, and nobody pays |
| "players can duel each other in the arena, all against all for 50 gold" | Up to eight, and the last one who stands wins |
| "the stake is 200 gold" | Only this changes |
| "others have two minutes to sign up" | More time until it begins |
| "a fight lasts at most five minutes" | After that nobody has won |
| "how is the pit?" | The rules as they are now |
| "take the pit away" | All is as it was before |

## How a fight goes

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_pit_tall.svg">
  <img src="../../../../docs/images/flow_pit.svg" alt="Two players sign up, others bet on them, then it begins and all pay, they fight until one side stands, and the winners share all of it. Who dies is only beaten and can sign up again" width="100%">
</picture>

- **Signing up.** Whoever comes first says how many fight, unless you have said it. The others join on Red or on Blue. Everybody in the hall reads who stands against whom.
- **Bets.** Who looks on puts their gold on Red or on Blue, once each. Who fights can't bet.
- **It begins** when both sides are full, or when the time is over. Only now everybody pays.
- **The fight.** They stand across from each other. Friends of one party who fight against each other leave it first, for the game lets nobody hurt their own party.
- **The end.** The last side that stands shares the stakes, and those who bet on it share the bets.

A small sum, so that you can see that no gold is made: Kara and Dorn each put in 100 gold. Three others bet 50 gold each, two on Kara and one on Dorn. Kara wins and gets 200. The two who believed in her share 150, so each of them gets 75.

## What has been thought of

- **Nobody stands against them:** no fight, and it costs nobody anything.
- **Three have come for two against two:** the last one looks on, for free.
- **Somebody has spent the gold meanwhile,** or has left the hall: they aren't in it.
- **A fighter leaves the game,** or runs from the pit: warned once, then beaten.
- **Both fall at the same moment,** or nobody wins in ten minutes: each gets back what they put in.
- **A friend walks into the pit** to help: they find themselves beside it.
- **Poison that still works** when it is over is taken away with the wounds.
- **Your rules for death** don't count in there. A body, a price, a priest: all of that is for the world outside.

## Ideas for your world

- **A ladder.** The game keeps how often somebody has won, in the campaign database `au_pit`. Let a herald in the tavern greet whoever has won ten times: that is a line in a talk with a condition of its own.
- **A second pit** in another area, with a higher stake. Each has its own master and its own rules.
- **A tournament evening.** Set the time to sign up to five minutes, and announce it.
- **Two sides at war** who meet on neutral ground: a pit is the one place where they may fight without a siege.

## Step by step

1. **Make the place first:** "a large old arena hall with an empty middle, torches and banners". The pit takes the largest open floor, 8 to 20 meters across.
2. **Say your pit** in one sentence. The answer reads it back to you: where, who, how many, how much.
3. **Change what you don't like.** Each sentence changes what it names.
4. **Say yes.**
5. **Try it in the game with a friend.** Alone you can sign up, and read after a minute that nobody stands against you.

## In the toolset

- **The rules** are variables of whoever runs the pit: `AU_PIT_STAKE`, `AU_PIT_BET`, `AU_PIT_SIZE` (0: they choose, 9: all against all), `AU_PIT_WAIT` in seconds, `AU_PIT_LAST` in minutes.
- **The spots** are waypoints: `AU_PIT_MIDDLE`, `AU_PIT_1` to `AU_PIT_8` where the fighters begin, `AU_PIT_OUT` for whoever comes out. Drag them where you like. `AU_PIT_ROOM` is how many meters the pit reaches from its middle.
- **The area** has *Player vs. Player* on *Full*. The game has no smaller place for that, so players can hurt each other everywhere in it. Give the pit an area of its own if you don't want that.

## When it goes wrong

- **"has no open floor for a pit":** something stands in the middle. Take it away, or say another area.
- **Players can't hurt each other:** somebody has set *Player vs. Player* of the area back. Ask what is wrong with the module, and it is named.
- **Who dies in the pit is dead like anywhere else:** a script of your own was put in front at OnPlayerDeath. Say any sentence about the pit once more, such as "the stake is 100 gold", and the pit is asked first again.
- **The server stopped in the middle of a fight:** the stakes of that one fight are gone. Before it begins nobody has paid.

## For agents

- One tool, `make_system`, and guide `pits` with all that can be said. It is the same tool as for death, so name the pit: "the stake is 200 gold" is enough only when there is one already.
- The area first. In a wish for a new place the pit may stand in the same sentence: "a stone hall with a fighting pit where players fight each other for 100 gold".
- "An orc camp with a fighting pit" is a place and no rule: only words about players, stakes, bets or duels make one.
- Tell the user that *Player vs. Player* is on in the whole area.
- For fights against monsters take `make_encounter`. This one is for players against each other.
