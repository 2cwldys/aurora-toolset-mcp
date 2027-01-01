# Update 724: A cease-fire and war chests for a war over territories

2026-12-31 · follows [update 723](0723-each-word-of-a-sentence-goes-to-whom-it-belongs.md)

## What changed

- **Two sides can make a pause by themselves.** Somebody of one side offers a cease-fire at the herald, and somebody of the other agrees within five minutes. Then nobody is an enemy and no flag can be taken, for ten minutes or as long as you say.
- **Each side can have a war chest.** Its fighters put gold into it at the herald, and its territories bring some every hour. Those who win the war share out what lies in it.
- **If you allow it, each fighter may take some gold out of it once a day,** by the real clock. Everybody on their side reads who put gold in and who took some.
- **What lies in a chest outlives a restart.** A cease-fire ends with one.

## What it does for you

Say *"Each side has a shared war chest"*, *"Either side can offer a cease-fire of 20 minutes"* or *"Everybody may take 200 gold a day out of the war chest"* to a module that has a war. *"How is the war?"* reads it all back.

## Good to know

- A war that is there already gets its cease-fire the next time you change something about it. War chests come only if you ask for them.
- Territories bring gold only while somebody of that side is in the game, so a quiet night fills no chest.
- **Local agents** `make_system`, and guide('war')
- **Pitfalls** [A shared war chest that became a chest in the room, a reward that went the wrong way, and scripts compiled with the wrong list](../docs/PITFALLS.md)
- **Wiki** feature: [A war over territories](../aurora_mcp/libraries/systems/study/war.md)

## Commits in it

- Two sides at war can agree on a cease-fire, and each can have a war chest
