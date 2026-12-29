<!-- study: feature | 🔨 | Movements of your own | A smith who hammers, a maid who sweeps, a bouncer with crossed arms, and any movement that you can describe | movements, make_movement | movements_tavern.webp -->
# Movements of your own

In the game people can sit, drink, read and bend down. Nobody hammers, nobody sweeps, nobody digs. Here you say who does what, and they do it, all day long.

![A tavern in the evening: a maid sweeps the floor, a man plays the fiddle, a bouncer stands with crossed arms, a dwarf drinks, and an old cook waves](../../../../docs/images/movements_tavern.webp)

*Five sentences: "Berta sweeps", "Finn plays the fiddle", "Dorn crosses his arms", "Olaf drinks", "Marta waves".*

## Say it like this

| You say | What happens |
|---|---|
| "the smith hammers slowly" | The smith of your module hammers, a third slower than usual, at the anvil where he worked before |
| "Berta sweeps the floor, and the two farmers dig" | Two movements, three people |
| "the guard at the gate crosses his arms" | He stands there like somebody who lets nobody in |
| "hammer with the left hand" | The same movement, mirrored |
| "the guards salute: right hand at the brow, elbow out, look up a bit, hold it for a second and a half" | A movement that nobody had before, from your own words |
| "bring all of your movements into my module, I want them for my scripts" | All of them, each with its number for a script |
| "Helga chops wood, both hands on the shaft for dwarves, too" | The movement, and a version for the arms of dwarves |
| "take both hands on the shaft out" | Those versions are gone, and the movements stay |
| "which movements do you have?" | The whole list |

You see them move in the preview first. A yes brings them into your module.

![Seven people beside each other who hammer, dig, chop, saw, scrub the floor, knead and beat a drum](../../../../docs/images/movements_work.webp)

*Hammering, digging, chopping, sawing, scrubbing, kneading, drumming.*

## What there is

| Kind | Movements |
|---|---|
| Work | hammer, chop, saw, dig, sweep, scrub, wash, knead, stir, fish |
| Music | lute, flute, fiddle, drum |
| Quiet moments | think, read, write, warm one's hands, rock a child, drink, yawn |
| To others | wave, bow, point, cross one's arms, kneel, weep |

*Slowly*, *faster* and *twice as fast* change how long each takes.

## Step by step

1. **Somebody has to be there.** *"Put a smith named Borin into the smithy, he works at the anvil."*
2. **Give him what he needs:** *"a hammer in his right hand"*.
3. **Say what he does:** *"Borin hammers slowly"*. The preview shows him doing it. Turn him, come closer, look at his hands.
4. **Change it until you like it:** *"a bit faster"*, *"with the left hand"*.
5. **Yes.** Now it is in your module, and Borin hammers whenever he isn't spoken to.
6. **See it in his smithy:** *"show me the smithy"*. There he stands at his anvil and hammers. In our own toolset you can press *Play*, walk up to him and talk to him.

## A movement in your own words

A movement is two to six moments, and each moment is a pose, told as you would tell an actor. This is a salute:

```
salutes
0: right hand at the brow, right elbow out 80, looks up 5
1.5: right hand at the brow
```

You only say where the hands are, how the back bends, where somebody looks and how they stand. Shoulder, elbow, wrist, hip and knee follow by themselves, with the measures of the game's own bodies. If a hand can't reach the place that you named, you hear how many centimeters are missing. You also hear of an arm that goes through the chest and of a foot that slides. After the last moment they go back to the first one, and it begins again.

- **Hands:** at the mouth, at the brow, on the hips, on the knee, above the head, on the table, on the ground, and *0.1 higher* or *0.2 to the left* of any of these
- **What they hold:** *the hammer points up*, *hold the shaft* for both hands on one staff
- **Body:** *bends 20*, *twists left 10*, *looks down 15*, in degrees
- **Legs:** *feet apart*, *left foot ahead*, *kneels*, *crouches*

## When it goes wrong

| What you see | What helps |
|---|---|
| The hand hits beside the anvil | Move him a step closer: *"Borin stands 30 cm nearer to the anvil"*. He looks at whatever he works at |
| He swings an empty fist | *"Give Borin a light hammer in the right hand"* |
| He walks around instead | He has a round to walk, and that goes before. *"Borin stands at the anvil"* ends it |
| "The right hand can't reach so far, 12 cm are missing" | Bring the goal closer, or let him bend: *"bends 15"* |
| "A joint jerks at 0.40 s" | Too little time between two moments. Give the second one more |
| "The right arm goes through the trunk, 4 cm at the worst moment" | Lift the elbow, *"right elbow out 60"*, or bring the hand farther ahead |
| "The left foot slides, 11 cm at the worst moment" | One foot steps from one moment to the next. Say the same feet in both |
| "… as a file for the game alone" | Another hak brings the same file, and nobody can write into it. Its maker has the text of it |
| He should do what he did before | *"Borin works at the anvil"* |

## Good to know

- **Something for the hands.** A smith without a hammer looks odd. If the hand is empty, you are told, and how to fill it.
- **They stay polite.** Somebody who hammers stops when a player speaks to them or a fight begins, and goes on afterwards. By night they sleep if you said so before.
- **All peoples can do it:** humans, elves, dwarves, halflings, gnomes and half-orcs, women and men. A movement fits itself to their size. On a dwarf the second hand may lie a hand's breadth beside a long staff. Add "both hands on the shaft for women and dwarves, too" to your wish, and they get a version for their arms. It comes in files that all women, dwarves, gnomes and half-orcs of the module then use, and one sentence takes it out again.

  ![A dwarf woman who chops with an axe and one who digs with a long shaft. On the left her lower hand is a fist beside the shaft, on the right it holds the shaft](../../../../docs/images/movements_hands.webp)

  *Left: as everybody gets it. Right: with "both hands on the shaft".*
- **Monsters** have other bones and movements of their own, see [Monsters of your own](../../monsters/study/monsters.md).
- **Long robes** don't follow the knees. Trousers look better on somebody who kneels.
- **Players** can do them, too, by a script: an emote of your own, for example.

## For agents

`make_movement(what="hammers slowly", who="the smith")` shows it first, and `make_it` after the yes. Without `who` it only brings the movement along. `make_movement()` lists all of them. Several stand in one call with a `;` between them. The last one is done by `who`.

`make_movement(what="salutes 0: right hand at the brow, right elbow out 80 1.5: right hand at the brow", who="the guards")` is one of the user's own.

The answer names the number for a script, `ActionPlayAnimation(63, 1.0, 10.0)`. The guide is `guide("movements")`. All of them lie in one file of the hak, `a_ba_custom.mdl`, from which every body of a player borrows. What another hak has in that file stays in it.
