# Update 179: Learn from other modules, and take things over

2026-12-25 · follows [update 178](0178-helpers-can-draft-and-never-reach-your-module.md)

## What changed

- **Ask how another module does something.** Its .mod, .erf, .hak, .2da or .tlk goes into a store, and the agent finds things there by words and follows them from the door to its script.
- **Take over an area, a person, a thing or a script** with all it needs. Names that are taken in your module get new ones, and all that speaks of them follows.
- **You see it first.** The preview shows the area or the person, and says whose work it is and what it says about its use. What you add to it joins the same preview.
- **Somebody else's work needs your yes in any case,** also in fast mode, but only once for each source. Your own modules need none.
- **Clear the store whenever you like,** one thing or everything.

## What it does for you

What was solved once somewhere can be read, learned from or used again, without opening the other module.

## Good to know

- The files in the store are only read, never changed, and scripts in them are never run.
- Who fights the player over there does so here. Whose group leaves the player alone there never becomes hostile here. Scripts that turn people against the player are named.
- A script of the game that the other module had changed gets a name of its own, so nobody else in your module changes with it.
- Doors that lead to areas which stay behind are named. Journal entries aren't taken over yet.
- **Local agents** have the same store.

## Commits in it

- Engine: the store puts what is asked for first, reads areas without their tiles, and leaves our own line out
- Engine: an area, somebody or a thing of another module is taken over with all it needs, after the user's yes; taken names get new ones and all that speaks of them follows
- Engine: who fights the player in the module that something is taken from does so here too, whatever the group was made from, and the answer counts who went into which group
- Engine: whose group leaves the player alone in the other module never becomes hostile here, and scripts that turn people against him are named, whether they come along or stay behind
- Engine: a script that another module has under the name of one of the game's gets its own name when it is taken over, for it would count for everybody, and what is the same as the game's stays behind
- Engine: taking over says why a script of the game got another name, and names each script that still holds an old one
- Engine: what comes from another module, and what goes through the user's work, is shown first in any case
- Engine: taking over the work of somebody else needs one yes for each source, also without previews
- Engine: an area out of the store is shown as it will be made, and our own line in a file is no result to be told
