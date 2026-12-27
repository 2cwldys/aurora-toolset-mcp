# Update 372: Take a barrel from the palette and put it down with the mouse

2026-12-27 · follows [update 371](0371-what-your-agent-shows-you-appears-in-your-own-tool.md)

## What changed

- **The toolset has a palette.** Press P, or choose "Palette" at the top left. It has people, placeables, doors, items, waypoints, merchants and sounds: those of the game, of your module and of its haks, in the folders you know from the Aurora toolset, with a search.
- **Each thing in it has a small picture**, taken of the very model that will stand in your area. The game has five things called "Barrel" in one folder, and now you see which one lies and which one stands. Things with the same name show their file names, too.
- **Put something down with the mouse.** Choose it, and it hangs at your mouse, as large as it will be. Each click puts one there. The keys `,` and `.` turn it, Esc empties your hand.
- **Move and turn what stands there.** Click it and drag it. The two buttons below the picture turn it, and so do the same keys.
- **Copy it.** Ctrl+D, or Ctrl+C and Ctrl+V, also into another area. The copy has the same name, lock, script and things in it.
- **Take it away** with Delete.
- **Each of these is one step for Undo**, however quickly you click.
- **An agent can take away and copy, too**, in every toolset and without one: `set_properties` with `{"Remove": true}` or `{"Copy To": "14, 8"}`. Before, it could only do so in the Aurora toolset itself.
- **It says what is left behind.** Take away a door that a trigger leads to, and you hear which trigger leads nowhere now.

## What it does for you

You can furnish a room by hand without the Aurora toolset, and let your agent do the rest in the same window.

## Good to know

- An encounter that you move or copy takes its spawn points along.
- A door goes into the nearest free doorway by itself. It can't be copied: take one from the palette.
- **Can't do it yet:** draw a trigger or an encounter, make a new blueprint, cut with Ctrl+X, choose several things at once.
- **Local agents** have the same two steps, in the same tool.
- **Not seen yet:** Linux.
- **For builders:** `pieces.py`, and `toolset/page/palette.js` and `hands.js`.
- **Pitfalls** in [the list](../docs/PITFALLS.md), each with a test, under "A toolset of our own".
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Engine: What stands in an area can be taken away, or put there once more, in every toolset and without one
- The toolset has a palette, and with the mouse one puts something there, moves it, turns it, copies it or takes it away
- In the palette of the toolset each thing has a small picture of what it really looks like
