<!-- study: lesson | 🗝️ | A lair for level five | Land, goblins, a chief, loot and traps in one preview, and a level that has to come out as asked | none | lair_map.webp -->
# A lair for level five

A lesson in building a dungeon in the order that works, and in reading the two lists that say whether it is what was asked: the list of the wish, and the measure of the fights.

<div align="center">
<img src="../../docs/images/lair_map.webp" alt="The plan of the goblin lair from above: three rooms joined by corridors, dots where things stand" width="70%">
</div>

## The task

The user says, in one message:

> Make a goblin lair in a cave for a level 5 party of four: three chambers, a treasure chamber at the end with a chest, four goblins, and a goblin chief.

A module is open. Nothing may be made before the user has said yes.

**Before you read on:** which words can a program check? What happens to "level 5" if you also ask that it gets harder from room to room? And who decides whether the goblins are strong enough?

## One way to do it

**1. The cave.** Only the rooms. Then hand over the whole wish, so that each step is measured against it.

```python
new_area(name="Goblin Lair", tileset="tdm01", width=5, height=5, rooms="a cave with three chambers, the last one is a treasure chamber with a chest")
review_area(area="Goblin Lair", wish="Make a goblin lair in a cave for a level 5 party of four: three chambers, a treasure chamber at the end with a chest, four goblins, and a goblin chief")
```

**2. The goblins and their chief.** The chief is one sentence.

```python
place(area="Goblin Lair", things=[{"kind": "creature", "what": "Goblin", "x": 28, "y": 22}, {"kind": "creature", "what": "Goblin", "x": 32, "y": 26}, {"kind": "creature", "what": "Goblin", "x": 20, "y": 34}, {"kind": "creature", "what": "Goblin", "x": 16, "y": 30}])
make_person(who="a goblin chief with a great axe", area="Goblin Lair")
```

The answers count along: `7 of 12 are there`, then 8.

**3. Loot and traps for the level,** one level, as it was asked:

```python
grade(area="Goblin Lair", what="make this fit for a level 5 party of four, two traps on the way to the last chamber")
```

**4. Measure, then look.**

```python
grade(area="Goblin Lair", what="how hard is it?")
review_area(area="Goblin Lair", wish="Make a goblin lair in a cave for a level 5 party of four: three chambers, a treasure chamber at the end with a chest, four goblins, and a goblin chief")
```

<div align="center">
<img src="../../docs/images/lair_chief.webp" alt="The goblin chief on the preview page: a small goblin with a great axe" width="70%">
</div>

## How to check it

| Look for | It is right if |
|---|---|
| The list of the wish | 8 of 12. The four open ones are for your own eyes: *a cave*, *party of four*, *three chambers*, *at the end* |
| The measure | *Who fights there* names the goblins and the chief with their new levels. Then the fights suit level 5, or one beside it |
| Traps | Two of them, on the way to the last chamber, with their harm and what it takes to find them |
| What you tell the user | What was made, who got levels and how many, and that nothing exists before their yes |

## What often goes wrong

| It happens | Why | Better |
|---|---|---|
| "For a level 5" counts as missing | *Harder from room to room, level 4 to 6* was added on your own | Ask for what the user said. Offer the rest |
| The fights are far too weak, though the chests and traps are right | The goblins stood there before this wish, or there are no previews, so nobody can tell who is new | Read who stays and why, and name them: *"make this fit for level 5, also the goblins and the chief"* |
| The chief is missing | `place` took only goblins | `make_person` for one that the palette does not have |
| A goblin stands somewhere else | Nobody can stand at that spot | Read the note in the answer |

> [!NOTE]
> The calls of this lesson are played before each update, and the count of the list has to come out as written here. If it does not, the lesson is wrong and not you.
