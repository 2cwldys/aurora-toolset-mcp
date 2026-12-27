<!-- study: system | 🦴 | How a model comes onto the body | One shape from Blender, and two dozen bodies that wear it: the start, the look at what comes back, the bones, the colors and the fist | none | modeled_start.webp -->
# How a model comes onto the body

You model one pair of boots around one leg. In the game a halfling, a half-orc and an elven woman wear them. This page tells what happens between.

## Why it is like that

People in this game are put together from eighteen pieces: a chest, two shins, two hands and so on. Each hangs on a bone of its own and never bends. Every people, men and women have their own size, so the game wants a file for each of them. And colors are no paint: the picture of a piece is gray, and a number in it says which of the six colors of the wearer goes there.

Nobody wants to do that by hand for one pair of boots. So you model the shape once, at its place on a human man, and the rest is counted.

## How it works

<img src="../../../../docs/images/modeled_start.webp" alt="Three starts, each from four sides: plain boots with the naked leg beside them, a plain shield with the arm that carries it, and a plain war hammer with the hand around its grip" width="100%">

**1. The start.** `forge.begun` finds out which place the words mean, and whose thing. It writes a `.glb` with the thing itself and three kinds of helpers: `body_` is what is around it, `limit_` how far it usually goes, `color_` a cube for each color. Their names tell the way back to leave them out.

**2. The look at what comes back.** `forge.looked_over` reads the file and refuses what can't work: a wrong size, a place beside the body, a helmet that one can look into. Small holes are closed, and faces that look the wrong way are turned. What only you can decide comes as a line with LOOK.

**3. Into pieces.** A boot goes over the ankle, and the ankle bends. So it is cut there: what is above belongs to the shin, what is below to the foot. A side that you didn't model is the mirror of the other.

**4. Onto each body.** Every piece is moved to its joint and fitted to the naked piece of that body. A cloak is another matter: it is one skin over many bones, and each corner follows those that are near it.

**5. The colors.** `leather1 fur` means the first leather of the wearer with the surface of fur. All materials of a piece go onto one gray picture with the numbers of their colors. Where the model leaves the body open, one sees the cloth under it, in a color that the model doesn't use.

**6. What the hand holds.** `modelbox.fist` measures the room in every fist of the game, from the grip to the skin, and takes the smallest. It is 3.0 cm. `grips.held` makes a thicker shaft thinner, with what is wound around it, and leaves the head as it is. Shields and weapons have no dyes, so `grips.painted` paints each material as what it is called, with light along the edges.

**7. The rest is the usual way.** The icon is drawn from the model, the files go into your hak, and the item gets its blueprint. All of it is shown first and made after your yes.

## Add to it

- **Another place or a better limit:** one line in `SHAPES` of `slots.py`, with its rule in words. The start, the check and the answer read it from there.
- **Starts of another kind**, for wings or for a saddle, belong to a library of their own. It hangs a function on `modelbox.STARTS`, and `model_for_blender` asks it. See [One engine, many libraries](../../../study/engine.md).

## When it goes wrong

- **It fits the man and not the dwarf.** Look at both on the preview page. A piece that lies very near to the skin has no room for another chest: move it out by a centimeter.
- **A color is not the one from Blender.** On clothes the names of the materials count, and the item says which number each has. Change it with a word: *"metal 2 gold"*.
- **The file from Blender is gone.** The looked over model is kept on the computer where it was made, so colors and names can still be changed there. For another shape you need your own file.

## For agents

- The calls: guide `modeling`. The words: guide `armor`.
- The tests are `test_forge.py`, and `kept/from_blender.txt` keeps a whole way there and back.
