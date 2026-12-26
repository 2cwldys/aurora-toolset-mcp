<!-- study: feature | 🎨 | Pictures before models | A few pictures of how it could look, painted on your own computer. You take one, and it is built after that | pictures, imagine | imagine_tower.webp -->
# Pictures before models

*"A watchtower of the elves"*: you see one in your mind, your agent thinks of another, and both of you find that out when it is built. With **image help** a few pictures are painted first. You take the one that comes closest, and the model is built after it.

<div align="center">
<img src="../../../../docs/images/imagine_tower.webp" alt="At the left a painted wooden tower with snow on its roof, four curved horns at its corners, pointed windows and doors, icicles and ivy. At the right the same tower as a model on a snowy clearing with trees around it: the snowy ledge, the arches, the doors and the four horns are there. An elf with a longbow and a white cloak stands before it" width="100%">
</div>

At the left the picture that was taken. At the right the tower that was built after it, on a snowy pass and with a guard. The ledge, the arches and the four horns came along. The ivy and the bent roof didn't: a picture has thousands of details, and a model of this game some hundred faces.

## It is your choice

Image help is **off until you turn it on**. When something is about to get a look of its own, the page asks once in a talk, in a small card at its side.

<div align="center">
<img src="../../../../docs/images/imagine_offer.webp" alt="The preview page with a tower in the middle and a small card at the left: Image help? Some pictures of a watchtower of the elves could be painted first, on your own computer. For the first time it fetches the painter: 7.2 GB. Three buttons: Yes, paint some, Not now, Don't ask again. At the top two switches: Image help, off, and Natural voices, off" width="100%">
</div>

| You | What happens |
|---|---|
| press **Yes, paint some** | The painter is fetched once, while you go on talking. From then on pictures come before each new look |
| press **Not now** | It is built without a picture. In another talk the page may ask once more |
| press **Don't ask again** | It never asks again |
| **change your mind later** | Use the switch **Image help** at the top of the page. It stays there, also after a no. Or say *"turn image help on"*, or write `image help: on` into `settings.txt` beside `setup.cmd` |
| want it off again | The same switch, or *"turn image help off"* |

## Say it like this

| You say | What you get |
|---|---|
| *"a dwarven war hammer with glowing blue runes"* | Three hammers from the side, whole, so that their parts can be measured |
| *"a watchtower of the elves on a snowy pass"* | Three towers from a corner, with stone, wood and light that fit that place |
| *"a tavern sign with a silver raven on dark oak"* | Three signs, straight from the front |
| *"a chest like the game's own, but of black iron with a skull"* | The build of the game's chest, in another dress |
| *"like this picture"*, with a file of yours | Its build and proportions, painted anew |
| *"the handle longer, no runes"* | New pictures with that changed |
| *"number 2"* | That one is taken |

It works for weapons, armor, things, creatures, buildings, rooms, landscapes and signs.

## Step by step

**1. Say what you want.** All your words count: material, age, color, size, who made it, where it stands.

**2. Take one.** The pictures stand side by side on the page. Press **Take this one**, or **Paint others**. Is something wrong with all of them? Write below what should be different.

<div align="center">
<img src="../../../../docs/images/imagine_choice.webp" alt="The preview page A watchtower of the elves with three painted towers side by side, each with a button Take this one. Below a line to write what should be different" width="100%">
</div>

**3. It is built after that.** First the largest shape with the proportions of the picture, then the parts, then the colors. Your agent shows both and says what it left out.

**4. Say yes.** As always nothing is in your module before that.

## What it paints

<div align="center">
<img src="../../../../docs/images/imagine_sheet.webp" alt="Nine painted pictures: three dark war hammers with glowing blue runes, three wooden signs with a silver raven, and three old sea chests with brass locks. On the chests there are little flowers where barnacles should be" width="100%">
</div>

### By something that the game has

*"Like the game's own, but .."* takes the build of a thing or a creature of the game, and gives it another dress. So it fits beside everything else in your module, and there is a model to begin with.

<div align="center">
<img src="../../../../docs/images/imagine_like.webp" alt="Above three things of the game: a wooden chest, a stone throne with horns, a gray wolf. Below what was painted after each: the same chest of black iron with a skull on its lid, the same throne of blue ice, and the wolf with glowing green eyes and moss on its back" width="100%">
</div>

Above what the game has, below what was painted after it: *"a chest of black iron with a skull on its lid"*, *"a throne of blue ice"*, *"a wolf with glowing green eyes and moss on its back"*.

### When it doesn't know a word

Look at the three chests of the sheet. *"Covered with barnacles"* was said, and it painted flowers: it knows that word badly. Then say what the thing looks like instead: *"small gray cones with a hole on top, no flowers"*.

- Three pictures take about half a minute on a graphics card with 16 GB. The first time in a while it takes a little longer.
- The style is that of the game: sturdy simple shapes with painted surfaces, nothing modern.
- Writing on a picture is never right, and a hand may have six fingers. A picture is a sketch, and your words count more.
- Nobody is painted naked, and a helmet always covers the whole face. Real people aren't painted either: your agent has to keep to that, for a program can't know every name.

## On your computer

The painter is [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) with the model FLUX.2 klein 4B. Both are free to use. Your words and the pictures never leave your computer.

| Memory of your graphics card | What is fetched, once |
|---|---|
| less than 4 GB | Nothing: it can't paint there, and you are never asked. A picture file of your own works all the same |
| 4 to 9 GB | 5.3 GB |
| 10 GB or more | 7.2 GB |

- **It never fights with your local agent** for the graphics card: before something is painted, the model that talks to you leaves the card, and with its next answer it is back. Several agents take turns.
- **While a game runs nothing is painted.**
- **It stays up to date:** once a week it looks for a newer painter, tries it beside the old one, and takes it only if it paints as well. `image updates: off` leaves it as it is.
- You can also fetch it by hand, try it, or delete it: [Things to fetch besides](../../../study/extras.md).

## When it goes wrong

| It happens | Why, and what to do |
|---|---|
| Nothing was asked, and no switch *Image help* does anything | Your graphics card has less than 4 GB of its own, or a game runs. Give your agent a picture file instead: *"build it like this picture"* |
| *"The painter isn't ready"* | The answer says why: mostly no room on the disk, no internet, or a virus scanner that holds a new program back. Everything else works meanwhile |
| All three look alike, or all are wrong | The words say little about the shape. Name one thing: *"with a long narrow head"*, *"three floors high"* |
| The model looks plainer than the picture | So it is meant. Ask for the one thing that you miss: *"add ivy at the corner"* |
| It takes minutes | Another agent paints or thinks on the same card, and yours waits for its turn |

## For agents

`guide("pictures")` before the first one.

```python
imagine(what="a watchtower of the elves", place="a snowy pass")        # three pictures, and the user takes one
imagine(what="a watchtower of the elves", different="no ivy, a stone foot")
imagine(what="a chest of black iron with a skull", like="Chest")       # the build of a thing of the game
imagine(take=2)                                                        # they said the number in the chat
sculpt(name="Elven Watchtower", begin="from scratch", steps=[
    "add a box called body, 2.4 x 2.4 x 3.8 m, cream birch wood", "taper the top of the body to 84%",
    "add an arch called door frame on the front of the body, 1.3 m wide, 2.5 m high, driftwood",
    "add a box called ledge on top of the body, 2.7 x 2.7 x 0.16 m, driftwood",
    "add a box called upper on top of the ledge, 1.8 x 1.8 x 2 m, cream birch wood",
    "add a pyramid called roof on top of the upper, 2.3 x 2.3 x 2.1 m, snow",
    "add four horns on the top corners of the upper, 0.34 m across, 2.3 m high, driftwood"])
```

- **Hand over the user's own words**, all of them. Add nothing, and leave nothing out.
- **`like` takes the exact name** of a thing or a creature of the game, an area of the open module, or a picture file of the user's. Of several with one name the plainest counts: `"Chest"` is the wooden one, and not the one in the sand.
- **You need no eyes for it.** The answer says in words how high the picture is for its width, how wide each part is, its colors from top to bottom, and what to look for. A local model builds after these lines.
- **Off is no error.** Then ask once in your own words, or go on without. After a no never again.
- First the largest piece, then what stands on it. For the tower above that were 22 plain steps and ten seconds.
- *"On the front of"* and *"on the right side of"* a wall: an arch turns there, leans as the wall does, and stands on the ground if somebody can walk through it. *"Left of"* and *"right of"* mean beside it.
- Then show it, and name what you left out. The user decides whether it is missing.
- In fast mode one picture is painted and taken without a question, and only if image help is on already.
