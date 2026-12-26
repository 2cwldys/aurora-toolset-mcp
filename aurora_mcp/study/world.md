<!-- study: feature | 🌍 | The world you are building | Say once what your world is like, and every new area and person follows it | world | world_after.webp -->
# The world you are building

*"A cold northern kingdom, always dusk and fog. Villagers are dwarves, guards wear black and silver, there are no elves."* Say it once. From then on, what a wish leaves open is filled from those lines, in this talk and in later ones.

The same words, *"a village square with a well and two cottages"*, before and after:

<div align="center">
<img src="../../docs/images/world_before.webp" alt="Before: a green village square with a well and two cottages, woods around it" width="49%">
<img src="../../docs/images/world_after.webp" alt="After: the same words under snow, rosy in the light of dusk, with brown winter trees, a guard and villagers by the cottages" width="49%">
</div>

*The snow is rosy because this world has "always dusk".*

Before, it was green. After the world was told, the same sentence gave snow and the light of dusk and fog. And asked for *"a guard"*, one came in black with silver.

## Say it like this

| You say | What it decides |
|---|---|
| *"A cold northern kingdom"* | The tileset of new areas |
| *"Always dusk and fog"* | Light and weather |
| *"Villagers are dwarves"* | The race of new villagers |
| *"Guards wear black and silver"* | The clothes of new guards |
| *"No elves"* | A tool says so when a wish asks for one |
| *"Forget the elves"* | That line goes |

## Step by step

### 1. Tell it
```python
world(says="a cold northern kingdom, always dusk and fog, villagers are dwarves, guards wear black and silver, no elves")
```

Each part becomes a line. `world()` tells what is kept, and where the file is. You may change the file by hand.

### 2. Build as always
*"A village square with a well and two cottages"* now gives a winter tileset, the answer says why: *"the climate from 'a cold northern kingdom'; the light from 'always dusk and fog'"*.

### 3. Some places are different
`region="harbor"` makes a line count only in areas with *harbor* in their name, before what counts everywhere.

## When it goes wrong

- **The new villager is not a dwarf.** What a wish says itself counts more than the world: if you name another race, that one is made.
- **"In this world there is never 'elves'".** You asked for something the world excludes. The thing is still made: if that was not meant, ask for something else.
- **Old areas look as before.** The world changes what comes later. What is there stays.
- **A preview looks outdated.** It was shown before the world was told: ask to show it again.

## For agents

- `guide('world')`. Keep the user's own words with `world(says=...)` when they speak about the whole world. Never put a wish for one thing there, and never invent a line.
- Don't repeat the palette in your calls: the tools read it and say in their answer what they took.
- Ask once at the start of something large what kind of world it is. Then go on.
