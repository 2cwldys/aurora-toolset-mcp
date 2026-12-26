<!-- wiki: 🎨 | Pictures before models | Some pictures of how it could look, painted on your own computer. You take one, and it is built after that | Things to find -->
# Pictures before models
`imagine("a dwarven war hammer with glowing blue runes")` paints three pictures on the user's own computer. They take one on the preview page, and you build after it: a weapon, armor, a thing, a creature, a building, a room, a landscape, a sign.

**It is the user's choice.** Image help is off until they turn it on. The preview page asks once in a talk, in a small card. You may ask once as well, in your own words, when something gets a look of its own.
After a no you never ask again, and go on without.

| The user | What you do |
|---|---|
| says yes on the page, or uses the switch **Image help** there | You hear of it with the next answer. Then `imagine` first, before each new look |
| says "turn image help on" | `prefer("image help", "on")` |
| says "no pictures", "turn it off" | `prefer("image help", "off")` |
| said no some time ago and now wants it | The same switch, the same words. A no is never for ever |
| wants it done quickly | In fast mode one picture is painted and taken without a question, only if image help is on already |

## The way
1. `imagine(what=...)` with ALL of the user's words for it. Don't make them shorter, and add nothing of your own.
   - `like`: what it goes by, for its build and proportions: `"Chest"` or another name of the game, an area of the open module, or a picture file of the user's.
   - `place`: where it belongs: the name of a tileset or words, `"Drow Interior"`, `"a snowy pass"`. Then stone, wood and light fit that place.
2. The user takes one, or presses **Paint others**. The tool waits for that. If they take longer, you hear of it later: then `imagine(take=2)`.
   Do they say in the chat what should be different? `imagine(what=..., different="a longer handle, no runes")`.
3. Read what the answer says about the picture. It is there for a model that sees nothing, too: how tall it is for its width, how wide each part of it is, its colors from top to bottom, and what to look for.
4. Build after it with `sculpt`, `make_thing`, `make_armor`, `make_monster`, `build_into` or `new_area`. First the largest shape with these proportions, then the parts, then the colors. Say in the words for that tool what the picture shows and the user's words don't.
5. Show what you built, and say what differs from the picture. A picture has thousands of details and a model of this game some hundred faces: name what you left out.

## What to know
- The picture is a sketch. Its text is never right, a hand may have six fingers, and it knows nothing of the rules of the game. The user's words come first, then the picture.
- The first time the painter is fetched, after the user's yes: say how large it is before.
- While a game runs nothing is painted, for a picture needs the whole graphics card.
- Nobody is painted naked, and no real person. A helmet always covers the whole face.
- Without a graphics card with 4 GB of its own nothing is painted here. A picture file of the user's works all the same: look at it and build after it.

What often goes wrong:
- *"image help is off":* that is no error. Ask once, or go on without.
- *The painter is being fetched:* go on with something else. Call it again in some minutes.
- *All three look alike or wrong:* the words say too little about the shape. Ask for one thing, such as "How long is its handle?", and give that as `different`.
