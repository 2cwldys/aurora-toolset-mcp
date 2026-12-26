<!-- wiki: 🎞️ | Loading screens | While an area loads, players see a picture of that very place | The world -->
# Loading screens
While an area loads, players see a picture. Without a word it is one of the game's own for that kind of place. One of the area itself, with its own people, light and furniture, is painted in half a minute:

- `loading_screen("Royal Hall")`, `loading_screen("Royal Hall, Crypt")`, `loading_screen("everywhere")` for six areas at a time.
- With the area, in the same sentence: `new_area(name="Royal Hall", rooms="a hall with a throne, with a loading screen of its own by night")`.
- From a picture of the user's: `loading_screen("Royal Hall", picture="C:/pictures/hall.png")`. As much of it as fits is taken: it is three times as wide as high.
- One of the game's: `picture="Castle03"`, by its name in the toolset. `how="the game's own"` takes it back: any that fits.

`how` says it otherwise, also several with commas:

| Words | What they do |
| :-- | :-- |
| "of the throne", "of the well", "of room 2" | It looks there. Else it looks at whoever and whatever matters most in the largest room with people |
| "by night", "at dusk" | Its light, also where it is always day in the game. Inside it stays as it is: ask for "darker" |
| "without people", "with the monsters" | Who is in it. Enemies are left out, or the picture would give them away |
| "closer", "darker", "brighter" | |
| "like an old painting", "sepia", "black and white" | Its look |
| "with its name", "without frame" | The name of the area stands in it, in the game's own letters |

- **At the end:** make it when the area is done. While a wish is only shown, it is painted anew with everything that comes into the area later. After that nobody does it by themselves: `story()` tells which area looks different now than on its loading screen, with the call that paints it anew.
- **One for each area:** called once more, it takes the place of the one before.
- Each is about three quarters of a megabyte in the hak that players load. So of a large module paint only the places that matter, or ask.
- It doesn't come up in other areas: it has no tileset in `loadscreens.2da`, so the game never picks it at random.
- It is drawn from the game's own models, so nobody else's picture is needed. A picture that the user gives must be one that they may use.
