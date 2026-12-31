# Update 690: Models in .fbx and .obj, and a page to paint on

2026-12-31 · follows [update 689](0689-giant-rats-are-rats-and-gray-braids-are-hair.md)

## What changed

- **An `.fbx` or `.obj` goes everywhere a `.glb` goes:** placeables, items, tiles, repairs. It stands as it was modeled, with its pictures and with what hangs on what.
- **SMAK reads them,** the Studio Model Agent Kit. It is optional, about 13 MB, and nothing of it is copied. Without it everything else works as before.
- **A model without a picture gets a page to paint on,** with every face of it. Paint it, put it beside the model, and the model wears it.
- **The answer says what stayed behind:** bones, movements, more layouts. It also says when a picture was guessed.

## What it does for you

Put `dovecote.obj` into the folder `workspace` and say *"Make a placeable of dovecote.obj, called Dovecote."* The page shows one from the plain page to the village.

## Good to know

- It needs Node.js 18 or newer.
- An `.obj` says no unit. If it is far too large, say how high it shall be.
- At most 3000 triangles are laid on a page.
- **Local agents** `make_placeable`, `make_item`, `repair_model`, `build_into` and `make_tileset` take these files. If SMAK is missing, give the user the command from the answer
- **Pitfalls** [A page was painted, and the repaired model asks for one again](../docs/PITFALLS.md), and more about axes, units and pictures
- **Wiki** feature: [Your own things](../aurora_mcp/libraries/things/study/own_things.md)

## Commits in it

- A painted model isn't asked for a page once more
- The page of your own things: .fbx, .obj, and a page to paint on
