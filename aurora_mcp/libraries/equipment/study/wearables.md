<!-- study: feature | 🧣 | Cloaks, helmets, gloves, boots and belts | What a sentence makes of each, what one sees of it, and the two words that are not a helmet | none | eq_cloak.webp -->
# Cloaks, helmets, gloves, boots and belts

The small things that make somebody look like somebody. Some are models of their own on the body, others are only the hands, feet and belt of the armor under another name. How each can look is on [armor, coats and cloaks](armor.md). This page shows what a sentence really does.

<img src="../../../../docs/images/eq_cloak.webp" alt="Aldric seen from behind: a long blue cloak that falls to the feet, and the winged helmet above it" width="100%">

## Say it like this

| You want | Say | What happens |
|---|---|---|
| A cloak | *"a blue cloak"* | A cloak of the game in that color |
| A cloak with a sign | *"a white cloak with a red dragon on the back"* | A cloak of our own, with the sign on its back |
| A helmet | *"a great helm with horns"*, *"with a plume"*, *"a winged helmet"* | It takes the place of the whole head |
| A crown | *"a king in a purple robe with a crown"* | Another head with a crown on it, not a helmet |
| A hood | *"an archer in brown leather with a hood"* | A hooded head |
| Gloves and boots | *"black leather gloves"*, *"white gloves"*, *"blue boots"* | The hands and feet of the armor in that color |
| A belt | *"a belt with bottles"*, *"with pouches"* | The belt of the armor, with its own picture |

## Step by step

**1. Say them in the sentence of the person.** Or later, with their name.

```python
new_area(name="The Armory", tileset="City Interior 2")
make_person(who="Rolf: a soldier in chainmail with a great helm with a plume, black leather gloves, brown boots and a belt with bottles", area="The Armory")
make_person(who="Sven: a king in a purple robe with a crown", area="The Armory")
```

**2. Helmets are closed.** A helmet in this game is one model that replaces the whole head, hair and beard included, so it is always closed on all sides. Want to see a face, or wear a crown? Then it is a head, and the answer says `It has a crown of gold, which made the new head`.

<img src="../../../../docs/images/eq_crown.webp" alt="Sven on the preview page: a man in a long purple robe with a gold crown on his bare head" width="90%">

**3. A hood is a head, too.** Nothing lies in the head place, and the list of what they wear says so.

```python
make_person(who="Ivo: an archer in brown leather with a hood, a longbow and a quiver of arrows", area="The Armory")
inspect_module(name="Ivo")
```

<img src="../../../../docs/images/eq_bow.webp" alt="Ivo on the preview page: an archer in brown leather with a hood over his head and a bow at his side" width="90%">

**4. Cloaks swing** when somebody walks, and are drawn by the game and the preview. The toolset shows none on a person.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| The sign on the back looks like a bull's head where a dragon was asked | The dragon sign does not read as one on a cloak | Look on the preview page from behind before the yes, and ask for another sign |
| The picture of a white cloak in the list is black | The small picture is not dyed like the cloak | Judge the color on the figure |
| *"a red sash"* is not there | A sash is dropped without a note | Take a belt |
| Gloves and boots have no shape of their own | The game has no model for them | They are the hands and feet of the armor |
| Cloak and wings | The game hides wings under a cloak | Leave one of the two |

## For agents

- A helmet is a thing, a crown and a hood are heads: don't promise a crown in the inventory.
- After a cloak, turn the preview around (`preview` of the person) and look at the back.
- *"black boots"* without a model is a piece of the game in that color.
- Colors later: [colors on somebody who is there](dyes.md).
