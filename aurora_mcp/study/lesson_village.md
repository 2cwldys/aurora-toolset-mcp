<!-- study: lesson | 🕳️ | A village with a secret below | A road, a well, four people, and a cellar under the house: a whole small wish, and what the checks say about it | none | lesson_wellby.webp -->
# A village with a secret below

A lesson in putting several kinds of things into one preview: land, people, an inside behind a door, and another one below it. It also shows where a check ends, and where only somebody's own eyes help.

<div align="center">
<img src="../../docs/images/lesson_wellby.webp" alt="Wellby on the preview page: a woman with gray hair and a smith stand in front of a timbered house, a sandy road runs beside it" width="100%">
</div>

## The task

The user says, in one message:

> Make a small village with a road, a well and a house, where a smith, a baker, a child and an old woman live. Under the house there is a secret: a cellar with a chest.

A module is open. Nothing may be made before the user has said yes.

**Before you read on:** which words can a program check, and which can only a person judge? Which thing lies in a second area, and how would a check of the village alone see it?

## One way to do it

**1. The land.** Leave the people out: they come next. Then hand over the whole wish, so that each step is measured against it.

```python
new_area(name="Wellby", tileset="ttr01", width=5, height=5, rooms="a village with a road, a well and a house")
review_area(area="Wellby", wish="Make a small village with a road, a well and a house, where a smith, a baker, a child and an old woman live. Under the house there is a secret: a cellar with a chest.")
```

The answer says `LEFT OVER: 'a road'`. A sentence of rooms plans rooms and buildings; a road is a step of the ground.

**2. The road,** along the east side:

```python
shape_terrain(area="Wellby", steps=[{"do": "path", "what": "Road", "tiles": [[3, 4], [3, 1]]}])
```

Not every pair of tiles works, because a road can't leave a wood. A refused road changes nothing and says so. Try another pair.

**3. The four people,** one sentence each:

```python
make_person(who="Harl, a smith in a leather apron who stands by the house", area="Wellby")
make_person(who="Bea, a baker in a white apron", area="Wellby", next_to="the well")
make_person(who="a child who plays", area="Wellby", next_to="the well")
make_person(who="Gran Oda, an old woman with gray hair in a brown dress", area="Wellby")
```

**4. The secret.** Behind the house is a home with stairs, and below them a cellar. `inside_of` makes each, with doors and links.

```python
new_area(name="Gran's House", inside_of="wellby > House 1", rooms="a kitchen, a bedroom, stairs down")
new_area(name="The Secret Cellar", inside_of="grans_house > Stairs Down", rooms="a storage room with a chest")
```

<div align="center">
<img src="../../docs/images/lesson_cellar.webp" alt="The cellar from above: barrels, crates and sacks on a plank floor, and on the right the list of what was asked for" width="100%">
</div>

The list on the right counts the whole preview, so it finds the chest in the cellar: nine of eleven. A small village with one house is not quite what was said, and whether something under a house is a secret is for the user.

**5. Look, and check the ways.**

```python
review_area(area="Wellby", wish="Make a small village with a road, a well and a house, where a smith, a baker, a child and an old woman live. Under the house there is a secret: a cellar with a chest.")
verify_transitions()
```

## How to check it

| Look for | It is right if |
|---|---|
| The list of the wish | 7 of 11. `review_area` of one area looks only there: the chest is in the cellar, so it is "missing" here. A small village with one house is `Not as they said`, and the secret and the cellar are for your own eyes |
| The links | `PASSED: 4 links.` From the village into the house and down into the cellar, and back |
| The road | It runs from tile (3, 4) to tile (3, 1) |
| The people | Each stands in the village, nobody in a tree |
| What you tell the user | What was made, what the check could not find, and that nothing exists before their yes |

## What often goes wrong

| It happens | Why | Better |
|---|---|---|
| "A road" is taken for granted | It was in the sentence | Read `LEFT OVER`. Add it as a ground step |
| The agent says the chest is missing | It asked only about the village | Look at the list of the whole preview, or check the cellar too |
| `a small village` is called done | The words were close enough | One house is one house. Say it, and ask whether more shall come |
| The inside of the house is described with rooms the user never said | The model likes to add | Keep to the words; what they didn't name comes by itself |
| Two houses, and `inside_of` refuses | There are two of one name | Say which, with `at` and a spot |

> [!NOTE]
> The calls of this lesson are played before each update, and the count of the list has to come out as written here. If it does not, the lesson is wrong and not you.
