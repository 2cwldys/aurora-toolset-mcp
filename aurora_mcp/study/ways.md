<!-- study: feature | 🚪 | Ways and doors | What lies behind a door: a house, a cellar below it, both ways linked and checked | link_areas, transitions, list_door_slots, verify_transitions | ways_village.webp -->
# Ways and doors

A door that leads nowhere is a disappointment. Say what is behind it, and the inside is made, both doors are hung and linked, and each leads back.

<div align="center">
<img src="../../docs/images/ways_village.webp" alt="A village from above: a timbered house with a chimney and its front door, a second house behind it, a well with a bench, a ring of trees" width="100%">
</div>

This is Ironford. Behind the door of the house in front lies the miller's house, and a stair inside it leads down to a cellar. All of it was said in three short sentences.

## Say it like this

| You say | What you get |
|---|---|
| *"Behind the house is the miller's home: a kitchen, a bedroom and stairs down"* | The inside, with both doors, linked |
| *"Below the stairs is a cellar"* | A third area behind the stair, linked too |
| *"Link the two road ends of the forest and the village"* | Two triggers or doors that are there, joined both ways |
| *"Where can a door stand here?"* | The exact spots that the buildings and walls have for one |
| *"Do all doors lead somewhere?"* | A check of every link, and of the way back |

## Step by step

**1. Say what is behind.** Name the door by its building. If there are several of one name, the answer lists them and you say which.

**2. The inside is made.** It gets the tileset that fits (a house gets a house inside), its rooms, the mood and the door back.

<div align="center">
<img src="../../docs/images/ways_inside.webp" alt="The miller's house from above with its roof off: rooms with plank floors and beams, a kitchen, a bedroom, lamps at the walls" width="100%">
</div>

**3. Go down.** The stair inside leads on. Say what is below, and it is made the same way. This is the stair as a player sees it, and behind it lies a cellar with two storage rooms:

<div align="center">
<img src="../../docs/images/ways_stairs.webp" alt="Seen as a player sees it: a figure walks along a plank floor between wooden railings toward the stair in a house" width="90%">
</div>

**4. Say yes.** Until then nothing exists.

**5. Check.** The check lists every link. In this run it answered `PASSED: 4 links.`:

```
from_area      tag                          to_tag                       to_area
ironford       ironford_to_millershouse     millershouse_to_ironford     millershouse
millershouse   millershouse_to_thecellar    thecellar_to_millershouse    thecellar
millershouse   millershouse_to_ironford     ironford_to_millershouse     ironford
thecellar      thecellar_to_millershouse    millershouse_to_thecellar    millershouse
```

> [!NOTE]
> **Doors that lead nowhere yet** are not left open. They are locked and say *"Barred from the other side."* when a player tries them. Making what is behind, or linking the door, unlocks it.

## Two areas that exist already

When both places are there, you only have to join them. Put a door into each, or draw a trigger across the path where a road leaves the map, give each a tag of its own, and ask to link them. Players arrive beside a trigger and not in it, so they are not sent straight back.

## When it goes wrong

| It happens | Why, and what to do |
|---|---|
| *"ironford has several: House 1 at 2, 1; House 1 at 2, 2. Say which"* | Two doors of one name. Add the spot: *"House 1 at 2, 1"*. Nothing was made |
| A link fails | Two objects have the same tag. Give each its own |
| A player comes back at once | The arrival point lies inside the trigger. The check names it; move it towards the middle of the area |
| A one-way door is reported | Only right if you asked for one |
| A doorway is blocked by furniture | Nothing can tell that for sure. Walk it in the game, or say it is untested |

## For agents

`guide("transitions")`. For what lies behind, `inside_of` does the whole job:

```python
new_area(name="Millers House", inside_of="ironford > House 1 at 25, 15", rooms="a kitchen, a bedroom, stairs down")
new_area(name="The Cellar", inside_of="millers_house > Stairs Down")
verify_transitions()
```

- `inside_of` is `"AREA > what"`: a building, a cave mouth, a stair. Tileset, size, rooms and link come with it; what you give yourself counts more.
- Numbers after `at` are tiles or meters.
- For two areas that are there: `link_areas(area, tag, to_area, to_tag)`. Both placed, saved, and with unique tags.
- `list_door_slots` wants a saved area.
- Never report a link without `verify_transitions`.
