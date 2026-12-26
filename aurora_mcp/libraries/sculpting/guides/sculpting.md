<!-- wiki: 🗿 | Sculpting | Models made in Blender by plain steps, for what no ready shape is there | Things to find -->
# Sculpting: a model of your own, step by step

`make_thing` is quicker: use it for a chest, a table, an altar, also with patterns and writing. Where it would do, `sculpt` says so with the call. `sculpt` is for what it has no shape for: something bent, twisted, cut open, rounded, or a thing of the game that shall
look different. Blender works on this computer without a window. Nothing of the module changes until `make_thing` brings it in.

## The way
1. `sculpt(name="a black marble throne with gold trim and a skull on each armrest")`: all of the user's words for the thing, and no steps. They are made of these words, on the nearest thing of the game, which stays whole:
   what it is made of, what comes on it, what is gone or broken, how large it is. The answer calls it "Black Marble Throne". The nearest thing is one that is the same: for a tomb a sarcophagus, never a death knight. What the
   game has nothing like (an empty shelf, a wine rack, a stack of crates, a pile of coins, a bust, a crown) is built from plain shapes and things of the game, and the answer says so.
2. Look at the picture and read LEFT OUT: the game has no such thing, or the original no place for it that can be measured. Tell the user, and add nothing of your own instead. A thing with four fifths of the wish is good; something torn or extra is not.
3. With the place in the words ("a throne room with a black marble throne") it is brought into that area by the same call: IT IS BROUGHT INTO names it. Without one:
   `make_thing("sculpted Black Marble Throne", next_to="the well")` shows it in the area, and makes it after the user's yes.
4. Only if the user wants a change: `sculpt(name="Black Marble Throne", steps=["make the skull 1.2 times larger"])`. `"undo"` takes the last step back. NOT DONE and LOOK name what went wrong, with the step that mends it.

What such a wish can say:

| Words | What is made |
|---|---|
| of dark oak, black iron, a red and white tent | the material goes to what it is mostly made of. Bands, locks, holes and books stay as they are |
| tall, small, huge, round, twisted, leaning, bent, cracked, broken | its shape or size really changes. For a broken wagon the game has a ruin |
| with gold trim, brass corners, iron bands, moss | the original's own trim or bands, or fittings on its corners |
| with a candle and a book on it, a crystal on top, a skull on the rim | they stand on it, side by side, or on its edge |
| a cushion, a crown, a blue flame, green potions, a blanket | made of what such a thing is made of, in this color. A crown sits around a head and lies on a lid |
| tied with rope, on a tree stump | bands around all of it; the stump comes under it |
| a skull on each armrest, who holds a shield and a spear | on the two ledges beside the seat, in the hands of the figure |
| that holds three swords, with eight candles | so many, and what hung there before is gone |
| that lost a wheel, without its head | that piece is gone, and a cart leans to that side |
| with a wooden roof, a bucket (a well), iron plates (a wagon), an opening (an oven) | made for the place where such a thing has it |

A name alone ("Black Iron Chest") with steps for what is special works, too. Steps that build a body get the thing of the game instead, in this size and material; a lid, legs or a base that it has are not added again. "Statue of a wolf" takes the wolf of the game, in stone.

From the ground up, for what the game has nothing like, with `begin="from scratch"` or "from scratch" in the name: the largest piece first, then the others, each by the name of the piece it touches.

```
sculpt(name="Iron Chest", begin="from scratch", steps=[
  "add a box called body, 1 x 0.6 x 0.45 m, black iron",
  "add a box called lid on top of the body, 1.04 x 0.64 x 0.12 m, black iron",
  "round the edges of the lid by 2 cm",
  "add an x lattice on top of the lid, rusty iron, 3 cm high",
  "the lid opens at the back"])
```

## What a step can say
- **Size:** `1 x 0.6 x 0.45 m` is wide x deep x high. Or `0.4 m wide, 2 m high`, `0.3 m across`, `4 cm thick`. A person is 1.9 m high, a door 2.2 m, a chest 1 m wide.
- **Place:** `on top of`, `under`, `inside`, `around`, `behind`, `in front of`, `left of`, `right of` a piece; `on the front of`, `on the left side of` it; `under the corners of` it. Then `0.1 m up` or `0.2 m to the left` to
  correct. Or `at 0, -0.3, 1.2`: x to the right, y to the back, z up, for the middle of its foot. Without a place it stands on the ground in the middle.
- **An arch or a doorway** opens to the side that it is put on. From 1.6 m on it stands on the ground there, a smaller one stays in the wall as a window. `on the left side of` is the wall, `left of` is the ground beside it.
- **Material:** any that `make_thing` knows: black iron, birch wood, old oak, white marble, bricks, dark red leather, glowing blue light. `with studs`, `with runes` adds a pattern.
- **A thing of the game as a piece:** `add three swords on the front of the rack`, `add a spear in the right hand`, `add a skull on top of the back`, `add a ballista on top`. It comes as the game has it, in its own size and colors.
- **Several:** `four legs under the corners of`, `6 studs in a row across the front of`, `8 spikes in a circle around`.

| Step | Example |
|---|---|
| add | box, plate, cylinder, disc, cone, ball, dome, bowl, egg, vase, ring, tube, x lattice, grid, bars, frame, spike, roof, wedge, arch, stairs, star, heart, crescent, gem, crystal, horn, spiral, rock, wheel, crown, cushion, flame |
| a shape of your own | `a rod from 0,0,0 to 0,0,1.6 to 0,-0.4,2, 6 cm thick, brass`; `an outline 0,0 1,0 0.5,0.8, 10 cm thick` seen from the front; `a profile 0.3,0 0.1,0.2 0.4,0.6` (radius, height), turned around |
| cut | `cut a hole 0.2 m across through the front of the body`, `cut a doorway 0.8 m wide and 1.8 m high into the front of the wall`, `cut the ball out of the body` (another piece as the knife), `cut off the top 0.1 m of the vase` |
| hollow | `hollow out the vase, walls 3 cm, open on top` |
| form | `bend the horn 40 degrees to the left`, `twist the shaft 180 degrees`, `taper the top of the shaft to 60%`, `swell the shaft to 130%`, `round the edges of the lid by 2 cm`, `make the body round` (seen from above), `smooth the rock`, `make the rock rough by 3 cm` |
| place and size | `move the lid 0.1 m up`, `put the lid on top of the body`, `turn the lid 45 degrees`, `tilt the lid 20 degrees to the back`, `make the lid 0.8 m wide`, `make the lid 1.2 times larger` |
| more of it | `repeat the post 5 times to the right, 0.4 m apart`, `mirror the horn from left to right` |
| the rest | `paint the lid old oak`, `paint the bands brass` (also lock, wood, stone, cloth: what the original is made of), `add moss to the lid` (also rust, snow, blood, dirt), `add two cracks to the body` (dark, jagged grooves), `break a hole into the body` (boards are gone), `remove the lock`, `rename part2 to blade`, `make the top 0.2 m of the body its own piece called lid`, `simplify the rock to 400 triangles` |
| movement | `the lid opens at the back`, `the door opens at the left`, `the wheel turns around y` |

## Change a thing that is there
`sculpt(name="Broken Statue", steps=["cut off the head"])` takes a statue of the game that has a head of its own. `begin="?"` shows the three nearest things of the game with their measures and changes nothing. To choose
yourself, `begin` is a placeable by its name or blueprint, a model such as `plc_a02`, a .glb file in the folder workspace, or a sentence for `make_thing` ("an oak barrel"). It keeps its own pictures, and the answer names its pieces. A changed model of the game belongs to its makers: it is for your own module, not to be given on as your work.

## Pitfalls
- **One sentence, one step.** "add a box and round it" is two.
- **Round last:** cut first, then round, then make it rough. A rounded edge can't be cut as cleanly.
- **It looks at itself first:** a piece that was hidden inside another goes on top, and what lost its feet is set down; the answer says so. Without a size a piece is made for the side it lies on. The rest stands behind LOOK, with the step that mends it: two bodies in one another, a piece far larger than the rest, or an outline that has little of such a thing in the game. That is a question: what the user wants counts.
- **Floats:** a piece that touches nothing hangs in the air. LOOK names it. Put it on something, or move it 1 cm into it.
- **Thin things vanish:** less than 2 cm is not seen in the game.
- **Triangles:** 300 to 2000 are good, 5000 the most. Rough and smooth make many: use them on one piece.
- **A lid that opens** takes along what was put on it. Say it after everything lies on it.
- **NOT DONE** means that step, and those that the line names. Give them again, said another way. All else stays.
- **No Blender here?** The answer says what the user can install. Until then `make_thing` with `parts` does much of it, see guide('things').
