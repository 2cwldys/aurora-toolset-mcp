# Update 281: An area gets a loading screen of its own

2026-12-25 · follows [update 280](0280-after-a-mend-only-what-was-red-is-checked-again.md)

## What changed

- **Players see your own hall while it loads.** *"Give the Royal Hall a loading screen of its own"* paints one from the area itself, in the game's own frame and letters.
- **You say how it looks:** *"of the throne, by night"*, *"at dusk, like an old painting"*, *"closer, without people, with its name"*.
- **You see it before anything is made.** Say *"rather at dusk"*, and the new one takes the place of the one before.
- **It works at once with a new area, too:** *"a hall with a throne, with a loading screen of its own by night"*. A picture of yours and those of the game work as well.
- **Enemies are left out** unless you want them. They shall be a surprise.

## What it does for you

Your module has its own face from the first moment on. When the area looks different later, the agent can tell you which loading screen shows it as it was.

## Good to know

- Players need your hak for it, about three quarters of a megabyte for each area.
- "The game's own again" takes it back.
- Tried on paper and with the preview page. Not tried in the real toolset or in the running game yet.
- It is a new tool, `loading_screen`: start a new session, then your agent knows it.
- **Local agents** have the same tool and the same guide. The engine lends every library two things for it: a picture of an area as somebody sees it who stands in it, and a preview that is a picture itself.
- **Pitfalls** four are written down in [the list](../docs/PITFALLS.md), with their tests: a 0 that the toolset adds when it saves, a filter that mixes colors nobody painted, a picture that was lost on the way to the phone, and "rather at dusk" that would have been one more step.

## Commits in it

- A library can take a picture of an area as somebody sees it who stands in it, and a preview can be a picture itself
- Of what an area has only one, the last wish takes the place of the one before
- An area gets a loading screen of its own, painted from the area itself
