# Update 594: People hammer, sweep, dig and play the fiddle: a library of movements that the game doesn't have

2026-12-29 · follows [update 593](0593-the-camera-stays-with-you-while-your-agent-builds.md)

## What changed

- **There is a library of movements now.** Say *"the smith hammers slowly"* or *"Berta sweeps"*, and they do it, all day long. The game itself has no movement for that: people only bent down.
- **27 movements to begin with:** hammer, chop, saw, dig, sweep, scrub, wash, knead, stir, fish, lute, flute, fiddle, drum, think, read, write, warm one's hands, rock a child, drink, yawn, wave, bow, point, cross one's arms, kneel and weep.
- **Your own movement, from your own words.** Tell two to six moments, such as *"right hand at the brow, elbow out"*, and your guards salute. Shoulders, elbows, wrists and knees follow by themselves.

## What it does for you

A village looks alive when its people work with their hands. Until now one needed Blender for that, and a day of time.

## Good to know

- Say *"a smith who hammers at the anvil"* as before: your agent is told right away how the real movement goes.
- *Slowly*, *faster* and *with the left hand* change a movement.
- You see it in the preview before anything is made.
- Every movement has a number for your scripts, for an emote of your players for example.
- If somebody has nothing in the hand for it, you are told, and how to change that.
- All peoples that players can be can do them, women and men.
- *Slowly*, *faster* and *with the left hand* change a movement.
- You see it in the preview before anything is made.
- Every movement has a number for your scripts, for an emote of your players for example.
- If somebody has nothing in the hand for it, you are told, and how to change that.
- All peoples that players can be can do them, women and men.
- **Local agents** `make_movement(what="hammers", who="the smith")`. First put them where they work with `make_person`, then give them the movement: they stay at their place. `make_movement()` lists all, and guide("movements") tells how a pose is said
- **Pitfalls** [A blow between two pictures of a movement never arrived, and the numbers of the game's own movements make a jump](../docs/PITFALLS.md#people-and-their-things)
- **Wiki** feature: [Movements of your own](../aurora_mcp/libraries/animations/study/own_movements.md), with two clips

## Commits in it

- Movements that the game doesn't have: people hammer, sweep, dig and wave
- Movements of your own: the wiki page with two clips, a kept result, and a tool that films what the preview shows
- A movement of one's own begins again without a jump, and what everybody would see of it is told
- Whoever is made to hammer, sweep or play hears of the real movement at once
