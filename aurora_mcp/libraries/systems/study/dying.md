<!-- study: feature | 🕯️ | When a player dies | Where they wake up, what it costs them, and a body that friends carry to the priest: one sentence for the whole module | dying, make_system | dying_temple.webp -->
# When a player dies

*"Players who die leave a body that others can carry to the priest, who raises them for 200 gold."* From then on a fight that goes wrong is no longer the end of the evening. It is the way back to the temple, with a friend over the shoulder.

<div align="center">
<img src="../../../../docs/images/dying_temple.webp" alt="A temple hall. The body of a player lies on the floor before the altar. A priest in white stands beside it, and a friend comes up between the pews" width="80%">
</div>

By hand that is a script at six events of the module, two blueprints, a waypoint, and the question who has thought of all that can go wrong: a friend who leaves the game with the body in the bag, or two who pick it up at once.

## Say it like this

| You say | What happens |
|---|---|
| "when players die, they wake up in the temple, for 10 % of their gold" | A place, and a price |
| "when a player dies they respawn at the altar in the chapel after 30 seconds" | They wait, then the button is there |
| "death costs 50 xp for each level, but never a level" | Experience instead of gold |
| "when players die they lose half of their gold" | They wake up where the game lets them |
| "players who die leave a body that others can carry to the priest, who raises them for 200 gold" | Friends can help, and that costs the dead nothing |
| "nobody can respawn by themselves, only the priest can raise them" | Without friends nobody comes back |
| "raising costs 500 gold" | Only this changes |
| "how is it when a player dies?" | The rules as they are now |
| "take the death system off" | All is as it was before |

## Two ways back

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_dying_tall.svg">
  <img src="../../../../docs/images/flow_dying.svg" alt="A player dies. Either they wait as long as you said, press Respawn, wake up where you said, and pay for it. Or a friend picks up the body and carries it to the priest, who raises them there for gold" width="100%">
</picture>

- **By themselves.** The window after death says what it costs and where they wake up, in words that fit your rules. Before the time is over it says how long, and has no button.
- **With help.** The body lies where they died. A friend uses it, and has 50 pounds more to carry. With it in the bag they talk to the priest, or use the altar. Whoever was dead stands there again, healed, and has paid nothing.
- **With a spell.** *Raise Dead* and *Resurrection* work on the player and on the body, and whoever has been raised needs no body: it is gone, wherever it was.

## What has been thought of

- **The friend leaves the game** with the body: it stays where the friend stood.
- **The body is dropped,** or thrown away: it lies there again.
- **Two pick it up at the same moment:** one of them has it.
- **The dead player leaves and comes back:** still dead, and the body is still where it was.
- **Not enough gold:** the priest says what it costs, and the body stays in the bag.
- **The dead player is not in the game** when the body is brought: the friend reads that, and keeps it.
- **Several bodies in one bag:** all are raised, each for its price.
- **Nobody loses a level,** unless you say "they can lose a level".

## Step by step

1. **Make the place first:** a temple, a priest in it, or an altar.
2. **Say your rule** in one sentence. The answer reads it back to you: where, when, how much, who.
3. **Change what you don't like.** Each sentence changes what it names, and the rest stays.
4. **Say yes.**
5. **Try it in the game.** Let a strong monster win. To try the body you need a second player.

## In the toolset

- **The spot where they wake up** is the waypoint `AU_WAKE`. Drag it wherever you like. It stays there when you change another rule.
- **The rules:** *Edit*, *Module Properties*, *Advanced*, *Variables*: `AU_DEATH_GOLD` is so many hundredths of their gold, `AU_DEATH_WAIT` so many seconds, `AU_DEATH_PRICE` what the priest wants. `AU_DEATH_SAYS` is what the dead read: write your own words there.
- **The script** is `au_death`. What stood at the same events before still runs, and first.
- **The body** is *Body*, in the folder *Miscellaneous* of your own placeables and of your own items. Give it another look if you like.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "Nobody and nothing is called ..." | The priest or the altar isn't there yet | Make it first, then say it again |
| "NOT DONE, not understood" | That part of your sentence is no rule that can be made | Say it another way, or ask for a script |
| It costs more than you said | A script of your module takes something, too. It still runs | Take that part out of it |
| Nobody can come back | "Nobody can respawn by themselves", and nobody is there who raises them | *"The priest raises them for 200 gold"*, or *"they can respawn again"* |
| The server was started again, and the bodies are gone | It keeps them as long as it runs | Nothing. Whoever comes back can play |

## Small things

- What the players carry stays with them. Nothing falls out of their bags.
- Whoever has been raised is healed, and free of poison, disease and curses.
- The look of the body is one that the game already has. Nobody needs a hak for it.

## For agents

- **One call with the user's own words:**

```python
make_system(what="when players die, they wake up in the temple, for 10 % of their gold")
make_system(what="players who die leave a body that others can carry to the priest, who raises them for 200 gold")
```

- **Ask and end** with the same tool:

```python
make_system(what="how is it when a player dies?")
make_system(what="take the death system off")
```

- **Read the answer back to the user.** It says where, when, for how much, and who raises them. A line that begins with NOT DONE goes to them as well.
- **"Permadeath" on a module for one player** ends the game with the first mistake. Say so before you make it.
- **A script of the module's own at Respawn** doesn't run as long as the rules are there. The answer names it: tell the user.
