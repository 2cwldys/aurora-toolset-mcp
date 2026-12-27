# Update 409: Her mother's ring lies at the well, and the bandits have the amulet

2026-12-27 · follows [update 408](0408-a-skill-is-no-spell.md)

## What changed

- **A quest can say where in an area something is.** *"Marta has lost her ring at the well"* was refused, because no area is called "the well". Now the ring lies in a chest beside the well. It works with whatever stands there: a well, a bridge, a table, a house. *"At the well in Salt Harbor"* says both.
- **Somebody can have it.** *"Marta wants her husband's amulet back from the bandits"*: one of them carries it, and gives it up when they fall. If there are no bandits yet, three come, as enemies. Whoever was there before stays as they were, and you hear it if they are peaceful.
- **Her mother's ring is a ring.** The word "mother" alone made it a quest to bring the mother home, and Marta said: "My ring can't come back alone."

## What it does for you

You tell the story as you would tell it to a friend. Marta says it like that, too: "I have lost my mother's ring by the well in Salt Harbor."

## Good to know

- **How it was found:** by the journey page *An evening in Salt Harbor*, where the plain sentence didn't work.
- **Tried** on paper with the files of the game, and played through by our tests with the scripts of the quest. Nobody has played it in the running game.
- **Local agents** say the same sentence with `make_quest`.
- **Pitfalls** two are new in [the list](../docs/PITFALLS.md), under "The user's words".
- **Wiki** feature: [Quests](../aurora_mcp/libraries/campaigns/study/quests.md)

## Commits in it

- In a quest a thing can lie at the well, or the bandits have it
- In a quest a thing can lie at the well, or the bandits have it
