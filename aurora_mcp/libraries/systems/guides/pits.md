<!-- wiki: 🥊 | Fighting pits and duels | Players fight each other for a stake, others bet on them, and whoever dies is only beaten | A place for fights between players -->
# Fighting pits and duels
**One call:** `make_system` with the user's own words. The area has to be there, all else is made:
```
make_system(what="a fighting pit in the arena, one against one for 100 gold, and the audience can bet 50 gold")
make_system(what="a duel ring in Millbrook run by Captain Hale, two against two, no bets, for honor")
```
Players against players, not against monsters. For fights against monsters: guide `ambushes`, or a level of a dungeon.

## What can be said
- **Where:** "a fighting pit in the arena", "a gladiator pit in Millbrook". It lies on the largest open floor there, 8 to 20 m across. An area for it needs one large hall with an empty middle: `new_area`.
- **Who runs it:** "Grom is the pit master", "run by Captain Hale", "an old orc as pit master". Somebody who is there keeps what they had to say. Nothing said: a Pit Master is made beside the pit.
- **How many fight:** "one against one", "2v2", "up to three on each side", "all against all", "players choose how many fight". Nothing said: whoever signs up first chooses.
- **The stake:** "the stake is 200 gold", "they fight for nothing". The winners share what all have put in.
- **Bets:** "the audience can bet 50 gold", "bets of 20 gold", "nobody can bet". Nothing said: nobody can.
- **Time:** "others have two minutes to sign up", "a fight lasts at most 15 minutes". Nothing said: 60 seconds, and ten minutes.

Each later sentence changes what it names, and the rest stays. "How is the pit?" reads it back. "Take the pit away" puts all back as it was, and whoever ran it stays.

## What happens in a fight
1. Somebody signs up, others join on Red or on Blue, and who looks on bets. Nobody has paid yet.
2. When both sides are full, or the time is over, both are made equal, and the gold is taken. Nobody stands against them: no fight, and it costs nothing.
3. They stand across from each other for four seconds, and are enemies from then on, even if they were in one party.
4. Who dies is raised at once, healed, and stands beside the pit. No other script for death runs, nobody loses anything.
5. Who leaves the game, or is twice seen outside of the pit, is beaten. Who only looks on is put out of it.
6. The last side that stands shares the stakes. Those who bet on it share the bets. Both dead at once, or no end: each gets back what they put in.

## What it is made of
- `au_pit` in the talk and at OnHeartbeat of whoever runs it, and at OnPlayerDeath of the module, there in front of all others. `au_pit_if` decides which line is said. `au_pit_inc` names all variables.
- The rules are variables of that person: `AU_PIT_STAKE`, `AU_PIT_BET`, `AU_PIT_SIZE`, `AU_PIT_WAIT`, `AU_PIT_LAST`, `AU_PIT_ROOM`.
- Waypoints: `AU_PIT_MIDDLE`, `AU_PIT_1` to `AU_PIT_8` around it, and `AU_PIT_OUT`. Move them in the toolset where another spot is better.
- The area has *Player vs. Player* on *Full*, for the game knows no smaller place for it. Tell the user: players can hurt each other everywhere in it.
- How often somebody has won stays in the campaign database `au_pit`.

## When it goes wrong
- **"has no open floor for a pit"**: another area, or fewer things in the middle of this one.
- **"No area is called ..."**: make the area first, then say it again.
- **"NOT DONE"** names what was not understood, such as a dragon that watches: make that with the other tools.
- **A server that stops in the middle of a fight** has the stakes of that one fight taken, and nobody has won it.
