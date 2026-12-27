# Update 426: When a player dies

2026-12-27 · follows [update 425](0425-persistent-worlds-and-gigaschatten.md)

## What changed

- **Say what happens when a player dies, and it counts in the whole module.** *"When players die, they wake up in the temple, for 10 % of their gold."* The new tool is `make_system`. The answer reads the rule back to you: where, after how long, for how much, and who can help.
- **A price as you like it:** *"100 gold"*, *"half of their gold"*, *"50 xp per level"*, *"5 % of their xp"*. Nobody loses a level by it, unless you say *"they can lose a level"*.
- **A body that friends can carry.** *"Players who die leave a body that others can carry to the priest, who raises them for 200 gold."* It lies where they died. A friend picks it up and brings it to the priest, or to an altar. That costs the dead nothing.
- **Only with help:** *"nobody can respawn by themselves"*. The answer says what that means.
- **In the middle of a wish, too:** *"a chapel where players wake up when they die"*, or *"a hall with an altar. When players die, they wake up at the altar and lose 10 % of their gold"*.
- **Change one thing, and the rest stays:** *"raising costs 500 gold"*, *"they respawn at once"*, *"no body any more"*. *"How is it when a player dies?"* tells you the rules, also those of a module that has none of ours.
- **Take it off again,** and all is as it was: *"take the death system off"*. What stood at those events before runs all the time, and first. Only a script of your own for Respawn waits until then, and the answer names it.

## What it does for you

By hand this is a script at six events of the module, two blueprints and a waypoint, and the things that go wrong on a server: a friend who leaves the game with the body in the bag, two who pick it up at once, a dead player who logs out and comes back. All of that has been thought of and is tested on paper with two players.

## Good to know

- **Nobody has died of it in the running game yet.** The tests play the finished script on paper. Try it with a strong monster, and with a second player for the body.
- The spot where they wake up is the waypoint `AU_WAKE`. Drag it wherever you like, it stays there when you change another rule.
- The rules are variables of the module, `AU_DEATH_GOLD` and so on, and count at once. The words that the dead read are among them, so you can write your own.
- A rule for one area alone can't be made this way, and the answer says so.
- A server that is started again has forgotten who was dead.
- *"Nobody can respawn"* in a module for one player ends the game with the first mistake.
- **For people who write libraries:** the library is called `systems`, and what counts in a whole module belongs there. A test for words in a whole wish should ask `demands.heard`, for a fault in a library's own ear is told nowhere.
- **Local agents** use the same tool, `make_system`, with your sentence as it is.
- **Pitfalls** six new entries in [the list](../docs/PITFALLS.md).
- **Wiki** feature: [When a player dies](../aurora_mcp/libraries/systems/study/dying.md)

## Commits in it

- When a player dies: where they wake up, what it costs, and a body that friends carry to the priest, from one sentence
