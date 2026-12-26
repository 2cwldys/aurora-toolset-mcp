# Update 250: Your own models from Blender, step by step

2026-12-25 · follows [update 249](0249-on-the-phone-you-can-read-ask-to-see-and-hear.md)

## What changed

- **`sculpt`, a new tool:** say what a model is made of, one plain sentence each. *"Add a box called body, 1 x 0.6 x 0.5 m, black iron"*, *"add an x lattice on top of the lid, rusty iron"*, *"the lid opens at the back"*. Blender does it in the background without a window, and you see a picture with sizes and faults.
- **It goes on where you stopped:** the same name with new steps changes it, "undo" takes a step back, and `begin` takes a thing of the game to change.
- **Into the module as any other thing:** `make_thing("sculpted Iron Chest", next_to="the well")` is shown first and made after your yes.
- **Pictures as in the game:** light runs evenly over round sides, instead of stripes.
- **Armor and cloaks in a wish** are made a little faster, for no picture is drawn that nobody sees.

## What it does for you

You get models that no shelf has, without opening Blender.

## Good to know

- It needs Blender 4.2 or newer and rust-blender-mcp. If one is missing or too old, the answer says what to install. `make_thing` needs neither.
- A Blender that you have open is never touched. Beside a game nothing of it runs.
- A changed model of the game belongs to its makers: use it in your own module, don't give it on as your work.
- **Local agents** have the same tool and the same guide, `sculpting`.
- **Pitfalls** the faults of the first tries in Blender stand in [the list](../docs/PITFALLS.md) now: what one sees, why, and which test keeps it away.

<!-- together: the engine got a Blender of its own, and the library sculpting is the first that uses it -->

## Commits in it

- Armor and cloaks in a wish are made a little faster: no picture is drawn that nobody sees
- Engine: a Blender of its own without a window, that waits in line, ends after work and never touches the user's
- Engine: a Blender that is too old or doesn't start is named, with what the user can do
- Engine: a drawn picture can let the light run over round sides, as in the game
- Models of your own from Blender, by plain steps: add, cut, bend, twist, round, and change things of the game
- A gem or a stud on a round side of a sculpture touches it, and nothing small falls into what is hollow
- Trial runs of a library's wishes can place new things: their hak gets a name that the game takes
- Sculpting understands a small model better: a bent lamp post, a twisted round pillar, an X that is cut out, a statue to change
- Engine: Blender is started again when its bridge misses it the first time, instead of giving up for the whole wish
- Sculpting: a forgotten name is taken from what it begins with
