<!-- study: feature | 🎚️ | House rules in plain words | Arrows that stack to 500, wizards with a d6, half of the experience: said in a sentence, shown before it counts | tweaks | tweaks_arrows.webp -->
# House rules in plain words

How many arrows lie in a stack, what a longsword costs, how fast a goblin runs: all of it stands in the tables of the game. You need not know a single one of them. Say what shall be different, and look at it before it counts.

<div align="center">
<img src="../../../../docs/images/tweaks_arrows.webp" alt="The preview page: the pictures of an arrow, a bolt and a bullet, below each what it was, 99 in one stack, and what it will be, 500 in one stack. Then two potions that weigh 0.1 pounds and will weigh nothing, and what is good to know" width="100%">
</div>

## Say it like this

| You say | What changes |
|---|---|
| *"Arrows stack to 500"* | The stack of arrows, and nothing else |
| *"Potions weigh nothing, and a longsword costs 10 gold"* | Two things, one yes |
| *"Small shields can be used by everybody"* | They need no feat any more |
| *"Wizards have a d6, fighters get 4 skill points a level"* | Two classes |
| *"No experience penalty for more than one class"* | All classes |
| *"Half of the experience up to level 10"* | What monsters give, for these ten levels only |
| *"Fireball only from level 7"* | The spell moves to a higher spell level, for all who can cast it |
| *"Nobody can take the feat Devastating Critical"* | It is gone from the list when a level is gained |
| *"Goblins walk faster"* | Every goblin, also those who stand in your module already |

Your own words are fine, long or short, also with a slip in them. "A bit cheaper", "twice as many" and "like fighters" work, too. *"What can I change?"* tells an example for everything that can be said.

## Step by step

### 1. Say it
```python
make_rule("arrows, bolts and bullets stack to 500 and potions weigh nothing")
```

The answer has what it was and what it will be, in plain words:

> How many lie in one stack (baseitems.2da):
> - Arrow, Bolt, Bullet: 99 in one stack -> 500 in one stack

Below it stands what goes along with it. For arrows: what lies in your module keeps its number, and how to fill the quivers of a shop. Nothing is written yet.

### 2. Look at it, and say yes
The preview page shows the same with pictures, here for *"let the long sword do d10 and small shields can be used by everybody"*. If a word was not understood, it says so, and nothing was done for that word.

<div align="center">
<img src="../../../../docs/images/tweaks_weapons.webp" alt="The preview page for two wishes in one sentence: a longsword whose damage goes from 1d8 to 1d10, and a small shield that needs Shield Proficiency now and can be used by everybody then, with what is good to know below" width="100%">
</div>

After your yes it goes into a hak of your own, `my_things.hak`, on top of the others. The program reads the hak once more and compares it with what you were told.

### 3. Try it
Load the module anew and look. The answer says how one sees this one: *lay one full stack on the other*.

### 4. Change your mind
- *"What have I changed so far?"* holds your hak against the game and lists every number that is another.
- *"Arrows back to how they were"* takes back one thing. *"Everything back to how it was"* takes back all numbers. What you made new, such as a class or a spell, stays.

## What no table can do
Some wishes sound like a number and are none. Then you hear why, and what does it instead:

| You say | What helps |
|---|---|
| *"Ogres look a little larger"* | How large it is drawn stands in the model. A single one can be made larger, and a new kind can be made in any size |
| *"Fireball does more damage"* | That is in its script. A spell of your own like it, or the script changed for this module |
| *"Make my game harder"* | [Fights that fit a level](../../levels/study/levels.md) |
| *"The days are longer"* | A setting of the module |

## When it goes wrong

- **"Not understood"**. That part was left out. Say it in a short sentence of its own: *"Halberds weigh 8 pounds."*
- **"Exactly 15 isn't possible"**. Some tables take whole numbers only, or multiply them. You get what comes nearest, and are told.
- **It is refused with bounds.** *"Arrows stack to 60000"*: the largest stack of the game itself has 50,000, and nobody knows what comes after that. Nothing was changed.
- **Another hak has the same table.** The game takes only the highest one, whole. So all rows of the other hak are taken along into yours, and yours goes on top. The hak of somebody else is never changed.
- **It works for you, but not for your players.** They need the hak: a release packs it.
- **"Only read"** in the answer: we know where the number stands, but have not seen in the game what it does. Try it before you count on it.

## For agents

- `guide('tweaks')`. Give `make_rule` the user's own sentence, whole. Don't cut it into calls: several wishes in it are one change with one yes.
- A new spell, feat, skill, class or race begins with its name and a colon. Then it is not a number of the game: `guide('rules')`.
- Say before and after in the user's words. Read them the line *Not understood* if there is one.
- No recipe fits? `study_2da` explains a table, `change_2da` changes any cell. A new recipe is a few lines of text: `aurora_mcp/libraries/recipes/recipebook/README.md`.
- Never claim that it plays well: only the game shows that.
