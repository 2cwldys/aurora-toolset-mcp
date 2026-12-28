<!-- study: feature | 🏘️ | Persistent worlds | Homes for rent, chests that keep what is in them, ore to gather: the ready parts of your own module, set up from a sentence | persistent, use_ready_part | ready_home.webp -->
# Persistent worlds

*"The door of the mill becomes a home for rent, 500 gold, 7 days."* A module for a server often brings along parts that are ready: a door that players can rent, a chest that still has everything in it after a restart, a vein of ore. Each of them has scripts, and numbers that somebody has to set, and for that one has to read the scripts. `use_ready_part` reads them for you, says what each part is for, and sets it up.

| | A ready part of your module | Our own tools |
|---|---|---|
| Who made it | Whoever wrote the module that you began with | This project |
| What there is | What your module brings along | [Writs](../../writs/study/writs.md), [shops](../../shops/study/shops.md), [doors](../../doors/study/doors.md), [ambushes](../../encounters/study/ambushes.md) and more |
| Where it is saved | Where its own scripts save it | See each page |
| Say it with | This page | Their pages |

<div align="center">
<img src="../../../../docs/images/ready_home.webp" alt="The preview of a taproom: right of the door to a room stands the sign where players pay the rent for it, and beside the bar a chest that keeps what is in it" width="100%">
</div>

*A made-up module with a look of the game for each part. The door, the sign and the chest were set up with two sentences.*

## Say it like this

| You say | What happens |
|---|---|
| "What does this module have?" | The ready parts, sorted by what they are good for |
| "How do I make a home that players can rent?" | How that part works, and each setting with what it is for |
| "The door of the mill becomes a home for rent, 500 gold, 7 days" | The door gets scripts, lock and a number of its own. Its sign is put beside it, with the same number |
| "Put a storage chest beside the innkeeper, for up to 40 things" | A chest with a tag of its own, for its things are kept under that tag |
| "An ore vein beside the pond that gives iron ore, 40 %" | The part whose name fits best, with the item and the chance |
| "A passage beside the altar that leads to the well in Millbrook" | The way, and a spot beside the well where one comes out |
| "Make the area Old Crypt ready" | The scripts that most other areas have |
| "Look over what is set up" | What can't work, and why |

<details>
<summary><b>What else can be said in it?</b></summary>

- **Time:** *"7 days"* are what the scripts of that part count, and that is either real days or days of the game. The answer says which, and how long it is for a player. *"7 real days"* and *"7 days of the game"* are always what they say. With two minutes for an hour of the game, a week is over after 5.6 hours.
- **A setting by its own name:** *"Coins = 700"*, exactly as the scripts write it. The answer to "How do I ...?" names them.
- **Several:** *"three veins of tin"*. **A name:** *called "Harbor Row"*.
- **A place:** *"beside the well"*, *"at 30, 40"*, and the area with *"in Millbrook"*. *"The door at 63, 22"* takes that one.
- **The same door once more:** what you say changes, all else stays, also its number and its sign.

</details>

## How it goes

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_parts_tall.svg">
  <img src="../../../../docs/images/flow_parts.svg" alt="The scripts of your module are read, you say what shall be made of a part, it is set up with a number, a key and a sign, and looked over at the end" width="100%">
</picture>

The scripts of your module say what a number is for: one that is taken from the gold of a player is a price, one that is compared with a throw of the dice is a chance. So this works with a module that nobody here has ever seen. Where a script says nothing about a number, the answer tells you that, too.

For a module that is built with Gigaschatten there is more, see [Gigaschatten](../../gigaschatten/study/gigaschatten.md).

**Towns that players run,** with votes, taxes from store fronts, homes and goods, from one sentence: the settlement library, see [Settlements](settlements.md) and [Inside a settlement](settlements_inside.md).

**Houses that players build,** and a trade for builders that needs all other crafts: say *"six plots by the river where players can build houses"*. What comes of it stands in [Houses that players build](building.md).

**What a world of many years teaches:** crafting, land that sides claim, fines, hunger, and what players may add themselves. That is the part about [City of Winds](city_of_winds.md).

## Step by step

1. **Open your module** and ask *"what does this module have?"*.
2. **Build the place first:** the house, the inn, the mine.
3. **Ask how the part works** if you don't know it: *"how do I make a home that players can rent?"*.
4. **Say what shall be made of it.** Nothing is made yet: you read first what comes of it.
5. **Read each line with "STILL OPEN", "NOT SET" or "As its blueprint has it".** Nobody chose that value.
6. **Say yes once.**
7. **At the end:** *"look over what is set up"*.

**In the toolset** all of it is a plain door, a chest, a sign with variables, as if somebody had set it up by hand. It is tested with a made-up module and with a large one that people use.

## When it goes wrong

| It says | What helps |
|---|---|
| "This module has no ready part for ..." | It brings none along. The answer lists what there is. For much of it we have tools of our own, see the table above |
| "already runs the script ..." | Another script stands where this part needs its own. Say which of the two shall run |
| "leads nowhere" | A way without a goal: *"... that leads to the well in Millbrook"* |
| "No door hangs at ..." | It names the next one. Or say *"the door of the mill"* |
| A home without its sign, or the other way round | Say the sentence for the home once more: what is missing is put there |
| Two chests with the same things in them | They have the same tag. *"Look over what is set up"* names both |
| Nothing is said about a number | Its script came without the source. Whoever made the module knows it |

## For agents

```python
use_ready_part(what="what does this module have?")
use_ready_part(what="the door of the mill becomes a home for rent, 500 gold, 7 days")
use_ready_part(what="put a storage chest beside the innkeeper, for up to 40 things")
use_ready_part(what="look over what is set up")
```

- **Hand over the user's own words,** one part in each call. It is shown first, and made after their yes.
- **Tell them** each line with "STILL OPEN", "NOT SET" or "As its blueprint has it", and how long a time is for a player.
- **Never set the variables by hand** with `place` or `edit_blueprint` as long as this tool can do it: it also gives numbers and tags that nothing else has yet.
- `review_area` says for one area what `look over what is set up` says for all.
- The guide `persistent` has the rest.
