# Update 398: A sound comes from its spot, and nobody stands in a wall

2026-12-27 · follows [update 397](0397-a-trigger-of-your-own-and-a-road-that-leads-to-ano.md)

## What changed

- **A sound that shall come from one spot is heard there.** The whisper beside a tomb was one of the game's few with two channels, and the game plays only those with one from a spot. Whichever has two gets a copy with one now, and the answer says so. If nobody here can read it, it is heard in the whole area, and you are told why.
- **Without a toolset nobody stays in a wall.** New ground comes under somebody, or a table ends up on their feet: they step to the nearest free spot, and the answer names them with both spots. The Aurora toolset has always done that, the editor for files only noticed it afterwards. Whoever stood there already when you opened your module stays where they are.
- **The check of a module names both:** sounds that can't come from their spot, and people whom nobody can reach.

## What it does for you

An old crypt whispers where the dead lie, and the king stands before his throne and not inside the wall behind it. Both were faults in modules that this program had made itself.

## Good to know

- **How it was found:** Moonglow, the other toolset, read our modules and named the sound. Counted afterwards in the game's own modules: 27,047 sounds with a spot have one channel, a single one has two. The people were found when 61 modules that we had made were looked at anew: a king and a trader stood in walls. Both places were made once more with the installed game, and neither our own check nor Moonglow finds anything in them now.
- **Not heard yet:** the copy with one channel in the running game.
- **Local agents** have both by themselves.
- **Pitfalls** two are new in [the list](../docs/PITFALLS.md): the sound with two channels, and people whom a wall came over. The first mend of that one passed its test and did nothing for the king, for a castle that is made whole takes another way into the file.
- **Wiki** feature: [Sounds](../aurora_mcp/libraries/sounds/study/sounds.md)

## Commits in it

- Without a toolset nobody stays in a wall: they are moved to the nearest free spot, and the answer says who
- Nobody stands in a wall either when a whole castle or market is made without a toolset
- A sound that comes from one spot has one channel, for the game plays no other from there
