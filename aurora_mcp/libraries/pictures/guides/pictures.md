<!-- wiki: 🎨 | Pictures before models | Some pictures of how it could look, painted on your own computer. You change one by words until it is right, and it is built after that | Things to find -->
# Pictures before models
`imagine("a dwarven war hammer with glowing blue runes")` paints three pictures on the user's own computer. On the preview page they take one, or have one changed by their own words, as often as they like. **A weapon or a shield is
then built after that very picture by itself**, with its outline, its proportions and its paint. A house is built after its picture, too: it is painted from the front, and `make_tileset` with the same house in its sentence takes that picture by itself. All else you build after it: armor, a thing, a creature, a room, a landscape, a sign.

**It is the user's choice.** Image help is off until they turn it on. The preview page asks once in a talk, in a small card. You may ask once as well, in your own words, when something gets a look of its own.
After a no you never ask again, and go on without.

| The user | What you do |
|---|---|
| says yes on the page, or uses the switch **Image help** there | You hear of it with the next answer. Then `imagine` first, before each new look |
| says "turn image help on" | `prefer("image help", "on")` |
| says "no pictures", "turn it off" | `prefer("image help", "off")` |
| said no some time ago and now wants it | The same switch, the same words. A no is never for ever |
| wants it done quickly | In fast mode one picture is painted and taken without a question, only if image help is on already. It is a step like all others there, see "All of it in one call" |

## The way
1. `imagine(what=...)` with ALL of the user's words for it. Don't make them shorter, and add nothing of your own.
   - `like`: what it goes by, for its build and proportions: `"Chest"` or another name of the game, an area of the open module, or a picture file of the user's.
   - `place`: where it belongs: the name of a tileset or words, `"Drow Interior"`, `"a snowy pass"`. Then stone, wood and light fit that place.
2. On the page the user takes one, writes what shall be different and presses **Change this one**, or presses **Paint others**. The tool waits for that and does it, round after round. If they take longer, you hear of it later, with the call to make.
   Do they say it in the chat instead?

   | They say | You call |
   |---|---|
   | "the second one" | `imagine(take=2)` |
   | "number 2, but the runes in red" | `imagine(take=2, different="the runes in red")`: exactly that picture is changed |
   | "a much bigger head and a longer handle" | the same with `different="a much bigger head and a longer handle"`. Sizes of a part are done at once and exactly, without the painter |
   | "a head like that of a dragon" | the same. The old head is taken out first, and another one is painted there |
   | "none of them, I want a curved blade" | `imagine(what=..., different="a curved blade")`: others are painted |
   | "change my picture: a blue gem in the pommel" | `imagine(what=..., like="sword.png", different="a blue gem in the pommel")` |
3. Read what the answer says about the picture. It is there for a model that sees nothing, too: how tall it is for its width, how wide each part of it is, its colors from top to bottom, and what to look for.
4. **A weapon or a shield:** `make_thing(["a dwarven war hammer with glowing blue runes"])`, with the user's words. It takes the picture by itself. What shines on it shines in the dark, too. Its damage and its grip are those of the
   game's own of that kind. So is its length, unless they had its blade or its handle made longer, or say it: "a longsword 1.3 m long".
   - What shall be bigger, longer or thicker on the finished model is one more `make_thing` about it: `"a much bigger head"`, with its name.
   - Colors, gems and ornaments are those of the picture. The answer says NOT DONE for them, and the call that changes the picture first.
   - A picture file of the user's: `make_thing(["a war hammer like hammer.png"])`, for one in the folder `workspace` of this project. One that lies elsewhere has to be named with its whole path, and in a folder that you may read. No painter is needed for that.
   - "Without the picture" in the words gives one of the game's own shapes.
5. **What a floor, a wall or a road is made of:** `imagine("a floor of old gray cobbles with moss")`, `imagine("walls of rough sandstone")`, `imagine("lava")`. It is painted flat and goes on at its edges. The page shows each one three times three, as it
   will lie there. The answer names the call for `make_tileset` and `change_tileset`. For the ground take one that is the same all over: a flower or a big stone comes again every 5 m.
6. **All else** you build after it with `sculpt`, `make_thing`, `make_armor`, `make_monster`, `build_into` or `new_area`. First the largest shape with these proportions, then the parts, then the colors. Say in the words for that tool what the
   picture shows and the user's words don't.
7. Look at the picture and the model side by side, and **say what differs before the user does**. The page shows both for a weapon. Never call it the same if you haven't compared them.

## All of it in one call
In fast mode `imagine` may stand in `do_steps`, right before what is built after it. Give it the same words:
`do_steps([{"tool": "new_area", ...}, {"tool": "make_person", ...}, {"tool": "imagine", "what": "a dwarven war hammer with glowing blue runes"}, {"tool": "make_thing", "what": "a dwarven war hammer with glowing blue runes"}])`.
The painter begins at once and works while the areas and the people are made, so put those first. Several pictures in one call are painted one after the other. With `like` it waits for its turn, for what it goes by may only come there with a step before it.
At the normal pace it stays a call of its own, for the user takes one of three.

## What to know
- The picture is a sketch. Its text is never right, a hand may have six fingers, and it knows nothing of the rules of the game. The user's words come first, then the picture.
- A picture shows one side. How deep a weapon is follows from its kind: a shaft is round, a hammer's head a block, an axe's a wedge, a blade has a ridge. Its back has the paint of its front, that of a shield plain boards.
- Its metal mirrors the world a little, as the game's own does; its grip and its shaft don't. "Of stone", "of bone", "wooden" or "rusty" in the user's words: nothing mirrors. Sides that were painted in the shade are lightened, or the game's light would make them black.
- The first time the painter is fetched, after the user's yes: say how large it is before.
- While a game runs nothing is painted, for a picture needs the whole graphics card.
- Nobody is painted naked, and no real person. A helmet always covers the whole face.
- Without a graphics card with 4 GB of its own nothing is painted here. A picture file of the user's works all the same: a weapon or a shield is built after it by itself, for all else look at it.

What often goes wrong:
- *"image help is off":* that is no error. Ask once, or go on without.
- *The painter is being fetched:* go on with something else. Call it again in some minutes.
- *All three look alike or wrong:* the words say too little about the shape. Ask for one thing, such as "How long is its handle?", and give that as `different`.
- *The change went to another part* ("a blue gem in the pommel", and it is in the guard): one of the new pictures had that part taken out before it was painted. Look at all of them.
- *The model has a hole or a ragged edge:* the picture had a shadow, or something of the color of its ground. Have it changed once with `different="a plain background without a shadow"`.
