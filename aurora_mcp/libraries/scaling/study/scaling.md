<!-- study: feature | 📏 | How large, how full, how far | How large a place should be, what belongs in it for which level, and which level your players reach | scaling | scaling_crypts.webp -->
# How large a place should be, what belongs in it, and how far it leads

A crypt for level 3 and one for level 8 are not the same crypt with other monsters. The second one is larger, has more rooms, more fights and more to find. And ten areas full of goblins may still not bring anybody to level 3. Ask before you build, and ask again when it stands: a question changes nothing.

<div align="center">
<img src="../../../../docs/images/scaling_crypts.webp" alt="Two crypts from above at the same scale. For level 3: 6 by 6 tiles with three rooms. For level 8: 9 by 9 tiles with six rooms, more than twice the ground" width="100%">
</div>

## Say it like this

| You say | What you learn |
|---|---|
| *"How large should a crypt for level 5 be?"* | Tiles, rooms, fights, enemies, containers and traps, as the game's own crypts have them, and what a fair fight is made of |
| *"What belongs in a village?"* | People with something to say, doors that lead somewhere, and few fights |
| *"How many areas do I need for levels 1 to 5?"* | Level by level: how many fights, in how many areas |
| *"Is the Old Crypt too empty?"* | Your area beside others of its kind: few, usual or many of each thing |
| *"How much experience does the Old Crypt give?"* | What each player gets there, and how much of a level that is |
| *"Is my module enough for levels 1 to 5?"* | Every area in its order, the level that players come with, and where it ends |
| *"How far do two players get?"* | The same without a goal. Four share the experience, so two get further |

## Step by step

### 1. Ask before you build
```python
grade("", "how large should a crypt for level 8 be?")
```

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../../../docs/images/flow_sizes_tall.svg">
<img src="../../../../docs/images/flow_sizes.svg" alt="Bars for eight kinds of places in the game's own campaigns. In the middle, houses are 3 tiles a side, castles and ruins 8, crypts 9, caves 10, dungeons, forests and towns 12. Most have six to eight fights, towns two" width="100%">
</picture>
</div>

All of these were counted in the campaigns that come with the game: 532 areas. Take the number in the middle if you have no wish of your own. Up to level 4 places are smaller there: three rooms with a fight in each.

**It is what is usual, and no rule.** An empty hall with one old knight in it can be the best place of your module.

### 2. Build it, and compare
```python
new_area(name="Old Crypt", tileset="", rooms="a crypt with six chambers")
grade("Old Crypt", "is it too empty?")
```

The answer goes through it piece by piece: *9 x 9 tiles: usual, mostly 7 to 10 a side. 1 fight: few, mostly 3 to 11.* Then it says what would help: *It is rather empty: 5 more fights, about one for each room, with something to find behind them, would make it like the others.*

It counts what can be opened, too. In the game's own places that is one thing in five, and there is something in it. Players open every coffin once they find that one can be opened.

### 3. Make it fit the level
```python
grade("Old Crypt", "make this fit for level 8, two traps on the way to the last chamber")
```

That is a page of its own: [Fights, loot and traps that fit a level](../../levels/study/levels.md).

### 4. Ask how far it leads
```python
grade("", "is my module enough for levels 1 to 3?")
```

This is a small module of two areas, for four players:

| Area | Fights | Each of them gets | They come with |
|:--|--:|--:|:--|
| Goblin Cave | 2 | 159 | level 1 |
| Old Crypt | 3 | 271 | level 1 |
| **At the end** | **5** | **430** | **level 1** |

Level 3 begins with 3,000. So the answer says NOT ENOUGH, and what would do, each of them alone: *XP Scale 70 instead of 10*, *quests that give each of them 2,570 more*, or *about 60 more fights that are fair for them*. A little of each is often best. You choose, and the agent does it.

It says as well where it is **too hard on the way**: somebody of level 1 in a cave for level 4 will not be glad.

## How it reckons

- **Experience for a kill** stands in the game's table `xptable.2da`: a row for the player's level, a column for how strong the enemy is. If your hak has its own table, that one counts.
- **The XP Scale** of the module multiplies it. 10 is as in the table. It is a slider in the module's properties, from 0 to 200.
- **A party shares.** Two players get four fifths each of what one alone would get, four players four sevenths. A companion takes a share, too.
- **The easiest area comes first.** Players who learned something in the first one get a little less for the same goblins in the next.

How the game divides the experience isn't written down anywhere by its makers. Players found it out by trying, and wrote it into [their wiki](https://nwn.fandom.com/wiki/Experience_point). It was checked here with the game's own campaigns: worked out like this, they lead one player with a companion from level 1 to 2, 8, 13, 15 and 16 at the ends of their chapters, as they are known to.

## When it goes wrong

- **"Which place?"** You asked for a size and named neither an area nor a kind of place. *"How large should a cave be?"*
- **It ends far too low.** Look at the XP Scale first. At 10 the game's own first chapter needs 250 fights to bring four players to level 7. Its later campaigns have a higher one, from 15 up to 150, and you may, too. Or give experience for quests.
- **It says that quests can give more, and players get nothing.** The journal only names what a quest is worth. A script has to hand it out: ask the agent for one.
- **Players are further than it says.** Somebody fought where enemies come again and again, or did a quest twice. Each fight is counted once here.
- **It calls your village rather quiet.** Three of four in the game have five people or more with something to say. Yours may be abandoned: then it is right as it is.

## For agents

- `guide('scaling')` before you plan several areas. All of it goes through `grade`: an area by its name, or `""` for the whole module or for a place that isn't there yet.
- These questions change nothing and need no yes. What is only shown so far counts.
- When the user names a place and a level but no size, ask for the usual size first, and build with the number in the middle. Tell them the number, in one sentence.
- Never raise the XP Scale by yourself: it changes every fight of the module, also those that the user made. Name the three ways, and let them choose.
- An order stays an order, also in the form of a question: *"can you make it harder, up to level 8?"* changes the area, after a yes.
