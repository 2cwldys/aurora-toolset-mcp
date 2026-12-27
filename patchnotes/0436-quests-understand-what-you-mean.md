# Update 436: Quests understand what you mean

2026-12-27 · follows [update 435](0435-three-wiki-pages-shown-from-real-runs.md)

## What changed

- **"In the crypt" means your area *Old Crypt*,** if no other area ends so. Before, a quest wanted the whole name.
- **"Somebody lost a ring" asks who it is.** It made a person called *Somebody*.
- **A healing potion as a reward fits the level.** Beginners got the strongest one of the game.
- **The list in the preview says where the lost thing lies.** It said *LIES NOWHERE*, although it lay in its chest.

## What it does for you

You tell a quest as you would tell it to a friend, and what is unclear is asked before anything is made.

## Good to know

- With two crypts, say which one.
- Want a certain potion? Name it: *"a potion of heal"*.
- **Local agents** use the same call as before, `make_quest`.
- **Pitfalls** each with a test, in [the list](../aurora_mcp/guides/pitfalls.md).
- **Wiki** small: [Quests](../aurora_mcp/libraries/campaigns/study/quests.md), now with pictures of the village and the crypt

## Commits in it

- In the crypt means the Old Crypt, if no other area ends so
- Somebody lost a ring is asked who, instead of making a person called Somebody
- A healing potion as a reward fits the level, and is not the strongest one
- The list of quests in a preview says where what is lost lies, not LIES NOWHERE
- The page on quests shows the village and the crypt as the preview draws them
