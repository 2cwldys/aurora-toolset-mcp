# Update 430: Copy a whole area or a blueprint in the toolset, and take it away

2026-12-27 · follows [update 429](0429-check-in-the-toolset-says-how-to-mend-it-and-does.md)

## What changed

- **A whole area once more.** Choose an area and press "Copy", or Ctrl+D. Give it a name, and it is there with everything that stands in the first one, and with the same ground, light and music.
- **An area can go.** "Take away", or Delete, asks first and says how much goes with it. Undo brings all of it back.
- **The same for blueprints.** Another one like it under a new name, or away with it. Whoever was made after it stays where they stand.
- **Your agent can do it, too:** `set_properties("Old Mill", {"Copy To": "New Mill"})`, and `{"Remove": true}` for an area or a blueprint.

## What it does for you

A second house, cave or street starts from one that you like already, and what you tried out is gone with one key.

## Good to know

- What leads into the first area goes on leading there. Doors and waypoints of the second one get tags of their own, so nobody ends up in the wrong place. It says which doors lead out of the new one, and that nothing leads in yet.
- The last area can't be taken away, and not the one where players begin: say first where they shall begin instead.
- If something else led into an area that is gone, or still asks for a blueprint, you read who that is.
- Blueprints of triggers and encounters can't be copied or taken away yet.
- **For builders:** `area_like`, `area_gone` and `blueprint_gone` in `aurora_mcp/pieces.py`, `toolset/page/acts.js`.
- **Local agents** do it with `set_properties`, as above.
- **Pitfalls** none: it is new, and nothing had gone wrong.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Engine: A whole area can be copied under a new name or taken away, and so can a blueprint, both to be undone
- Areas and blueprints are copied and taken away by hand in the toolset: two buttons above their settings, Ctrl+D and Delete
