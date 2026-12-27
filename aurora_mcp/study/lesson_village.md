<!-- study: lesson | 🕳️ | A village with a secret below | A road, a well, four people, and a cellar under the house: a whole small wish, and what the checks say about it | none | lesson_wellby.webp -->
# A village with a secret below

([A harbor village in eight sentences](lesson_long_wish.md) is the longer one.) A lesson in putting several kinds of things into one preview: land, people, an inside behind a door, and another one below it. It also shows where a check ends, and where only somebody's own eyes help.

<div align="center">
<img src="../../docs/images/lesson_wellby.webp" alt="Wellby on the preview page: an old woman in a brown dress, a baker in a white apron and a child at a well, between a timbered house and a sandy road" width="100%">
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

The answer says where each thing is: `Well at tile (1, 1)`, `House 1 at tile (2, 2)`, and `A road from x 45, y 35 over x 15, y 35 to x 5, y 25`, from the east border to the west one. A word that no plan can draw stands after `LEFT OVER`. Here is none.

**2. The four people,** one sentence each:

```python
make_person(who="Harl, a smith in a leather apron who stands by the house", area="Wellby")
make_person(who="Bea, a baker in a white apron", area="Wellby", next_to="the well")
make_person(who="a child who plays", area="Wellby", next_to="the well")
make_person(who="Gran Oda, an old woman with gray hair in a brown dress", area="Wellby")
```

**3. The secret.** Behind the house is a home with stairs, and below them a cellar. `inside_of` makes each, with doors and links.

```python
new_area(name="Gran's House", inside_of="wellby > House 1", rooms="a kitchen, a bedroom, stairs down")
new_area(name="The Secret Cellar", inside_of="grans_house > Stairs Down", rooms="a storage room with a chest")
```

<div align="center">
<img src="../../docs/images/lesson_cellar.webp" alt="The cellar from above: barrels, crates and sacks on a plank floor, and on the right the list of what was asked for" width="100%">
</div>

The list on the right counts the whole preview, so it finds the chest in the cellar: today nine of twelve (the picture is from an earlier count, with one demand less). A small village with one house may not be what was meant, and whether something under a house is a secret is for the user.

**4. Look, and check the ways.**

```python
review_area(area="Wellby", wish="Make a small village with a road, a well and a house, where a smith, a baker, a child and an old woman live. Under the house there is a secret: a cellar with a chest.")
verify_transitions()
```

## How to check it

| Look for | It is right if |
|---|---|
| The list of the wish | 7 of 12. `review_area` of one area looks only there: the chest is in the cellar, so it is "missing" here. So are `a secret`, which the count takes for a thing, and `a small village`, of which it says `no area has this name` although Wellby is it. Don't follow the advice to make a second village. The cellar is for your own eyes |
| The links | `PASSED: 4 links.` From the village into the house and down into the cellar, and back |
| The road | It comes in at the east border, passes behind the house and leaves in the west |
| The people | Each stands in the village, nobody in a tree |
| What you tell the user | What was made, what the check could not find, and that nothing exists before their yes |

## What often goes wrong

| It happens | Why | Better |
|---|---|---|
| The road is drawn a second time with `shape_terrain` | The agent knows the tool and did not read the answer | The answer says where the road runs. Move it only if the user wants it elsewhere |
| "Mountains around it" is taken for granted | It was in the sentence | Rural has none. Read `LEFT OVER`, and tell the user before they look for them |
| The agent says the chest is missing | It asked only about the village | Look at the list of the whole preview, or check the cellar too |
| `a small village` is called done | The words were close enough | One house is one house. Say it, and ask whether more shall come |
| The inside of the house is described with rooms the user never said | The model likes to add | Keep to the words; what they didn't name comes by itself |
| Two houses, and `inside_of` refuses | There are two of one name | Say which, with `at` and a spot |

> [!NOTE]
> The calls of this lesson are played before each update, and the count of the list has to come out as written here. If it does not, the lesson is wrong and not you.
