<!-- study: feature | 🧔 | Faces, hair and beards | Everybody in your module can have a face that nobody else has | faces | faces_people.webp -->
# Faces, hair and beards

The game has a few dozen heads for each race, and after ten villagers your players know them all. Describe a face, and somebody gets one that nobody else in the world has. For women and men, and for every race.

<img src="../../../../docs/images/faces_people.webp" alt="Six people in a row, each with a face and hair of their own" width="100%">

## Say it like this

| You want | Say |
|---|---|
| Somebody of their own | *"an innkeeper with a face of her own"* |
| A face you have in mind | *"a guard with a gaunt face, a hooked nose and thin lips"* |
| Hair | *"a clerk with red hair combed back"*, *"a maid with long blonde hair and bangs"* |
| A beard | *"a dwarf with a braided red beard"* |
| A wreath or a crown | *"a bride with a wreath of daisies on her head"*, *"a poet with a golden laurel wreath"* |
| To change one thing | *"give Marta fuller lips"* |
| To say how much | *"jaw +70%, nose -30%"* |
| Real skin | *"a guard with a realistic face"* |
| Somebody else | *"give the guard another face"* |

## Step by step

**1. Describe somebody.** What you don't mention is left to chance, so two guards with the same words are still two people.

```python
new_area(name="The Gilded Goose", tileset="City Interior 2")
make_person(who="an innkeeper named Marta with a round face, full lips and brown hair in a bun", area="The Gilded Goose")
```

**2. Look at the page.** It shows the head on the body it belongs to, in the colors of skin and hair. Turn it to the side: noses and chins are best seen there.

**3. Change what you don't like, one thing at a time.** The rest of the face stays.

```python
make_person(who="thinner eyebrows and a smaller nose", name="Marta")
```

**4. Try other hair.** These are ours, and each of them grows on every head:

<img src="../../../../docs/images/faces_hair.webp" alt="Hair combed back, parted, tousled, long, with bangs and as a bob cut, each from the front and from the side" width="100%">

**5. For a feast: a wreath.** Of daisies, roses, violets, sunflowers, laurel or flowers of all colors, with a color if you like: *"a wreath of white roses"*. It goes around the hair they have, and *"without her wreath"* takes it off again.

<img src="../../../../docs/images/faces_wreaths.webp" alt="Four people side by side: a woman with red hair and a wreath of daisies, a dwarf in a green coat with violets, a man in white with a golden laurel wreath, an elven lady in blue with white roses" width="100%">

**6. Children look like children.** They have large eyes low in a round face, a small nose and full cheeks. The game has two of them, a boy and a girl of one piece who are the same everywhere. These have a face each, for every people of the game, and clothes in the colors you say: a smock, or a shirt with trousers.

<img src="../../../../docs/images/faces_children.webp" alt="Seven children side by side on a village green, before a tree in bloom and a stone cross: a girl with blond braids in red, an elf boy in green, a dwarf boy with red hair in brown, a gnome girl with long blond hair in blue, a halfling boy in yellow, a half-elf girl with two dark braids in purple, a half-orc boy with black hair in gray" width="100%">

```python
make_person(who="an elf boy with brown hair in a green shirt", area="The Gilded Goose")
make_person(who="three children who laugh", area="The Gilded Goose")
```

*"The game's own girl"* brings the one that you know. A child takes one to two seconds, for its face is painted anew.

<details><summary><b>All words for a face</b></summary>

| | Words |
|---|---|
| The whole face | young, old, gaunt, narrow, broad, round, long, heart-shaped, sharp-edged, delicate, weathered, wrinkled |
| Mood | friendly, grim, sad |
| Eyes | big, small, narrow, slanted, deep-set, far apart, close together |
| Eyebrows | thick, thin, a heavy brow |
| Nose | big, small, hooked, broad, narrow |
| Mouth | full or thin lips, a wide or small mouth |
| Jaw and chin | a strong or narrow jaw; a pointed, strong or weak chin |
| Cheeks and forehead | high cheekbones, hollow cheeks; a high, low or sloping forehead |
| One eye | *"with one eye"*, *"a blind eye"*, *"an eye patch over her right eye"*: a black patch on a band, for men, women and children. Without a side it is the left eye |
| Children | *"a girl with braids"*, *"a gnome girl"*, *"a boy with an eye patch"*: a child's face of that people, and the hair that you say grows on it |
| Skin | freckles, stubble, scars, war paint, painted lips and eyelids |
| Ears | big, pointed |

</details>

<details><summary><b>All hair and beards</b></summary>

| | Words |
|---|---|
| Hair | long, long and wavy, with bangs, bob cut, parted, combed back, tousled, cropped, ponytail, braid, two braids, bun, topknot, mohawk, dreadlocks, bald |
| Beard | full, long, braided, forked in two braids, goatee, moustache, handlebar moustache, clean-shaven |

</details>

> [!NOTE]
> A new head goes into your own hak, and your players need that hak. There is room for 55 new heads for each race and sex.

## A face with real skin

Our own paint is simple. If you turn **image help** on, the painter of your computer (Stable Diffusion) paints the skin of each new face: pores, wrinkles, lips and eyes that look at you.

<img src="../../../../docs/images/faces_painted.webp" alt="Eight people of all peoples with painted faces, each from the front and from the side: a man with red hair, women, an elf, an old man with a white beard, a dwarf, a half-orc, a halfling" width="100%">

- **Turn it on** with the switch *Image help* on the preview page. The first time it fetches the painter, see [A picture first](../../pictures/study/pictures.md). A graphics card with 4 GB of memory of its own is needed.
- **It takes 13 to 25 seconds** for each new face. In fast mode your agent only does it if you say *"a realistic face"*.
- **The face stays.** Its skin lies in your hak, so somebody keeps it with other hair, and your friends see it without a painter.
- **Nobody real is painted.** The painter never hears your own words, only ours: *a dwarven man of about fifty, grim, with a broad nose*.

<details><summary><b>How a painting gets onto a head</b></summary>

1. **The painter sees our head from the front,** with the nose, eyes and mouth where they are, and paints a person over it. If its head has another shape, it has to try again.
2. **Each dot of the painting goes back to the place on the head that it shows.** The painted part ends before the ears and before the jaw, for there a painter puts the shadow, and likes to add a neck.
3. **Light and dark become those of the game's heads:** so many of a hundred dots are as dark, as gray and as light as on them. So the face goes with the neck and with every color of skin.
4. **The eyebrows get the color of the hair.** They are looked for from the forehead down, because the lids are just as dark.

</details>

## How a face comes about

Nothing of the game's own art is in these heads. What we took from it are measures: how high the eyes lie, how dark a cheek is beside a nose, how much lighter a strand of hair is than the one beside it.

1. **Your words become measures.** *"A hooked nose"* bends its ridge, *"gaunt"* takes away what lies over the cheekbones. There are more than thirty of them.
2. **Somebody comes of it.** One remembers people as *"the gaunt one with the hawk nose"*, so each new face starts as one of twelve sorts of people whose features belong together, one that fits your words. Chance changes it a little and may add stubble, freckles, rough skin or lines. Nobody in your module gets the same face twice, and who has one keeps it when you change a detail.
3. **A net is bent into that shape,** with most of its corners where the eyes, the nose and the mouth are.
4. **The skin is painted for that shape.** Light falls from above, as on the heads of the game, and the picture gets the same share of light and dark.
5. **Hair, beards, scars, crowns and wreaths grow on it** as on any other head.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| Somebody has a face of the game | The words told only a mood or a trade | Say one thing about the face, or *"a face of his own"* |
| The new hair is not there | A helmet or a hood hides the whole head | Take it off |
| The beard is much brighter than you like | Hair and beard share the one hair color of a person | Choose another hair color. *"A bright white beard"* leaves the shading away |

## For agents

- No tool of its own: put the words into `make_person`, as the user said them. For somebody who is there, name them.
- Let the user look before you go on. A face is a matter of taste, and *"another face"* costs seconds.
- One change for each call, so that the user sees what it did.

```python
make_person(who="another face with high cheekbones", name="Marta")
```
