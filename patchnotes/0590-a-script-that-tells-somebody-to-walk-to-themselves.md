# Update 590: A script that tells somebody to walk to themselves is noticed

2026-12-29 · follows [update 589](0589-freeze-the-world-while-you-play-and-build-in-peace.md)

## What changed

- **A hint when a command goes to the wrong one.** In `AssignCommand(oCook, ActionMoveToObject(OBJECT_SELF))` OBJECT_SELF is the cook by the time it runs, so the cook walks to themselves and nothing happens. `make_script`, `compile_script` and `verify_script` now say so, with the line and how to mend it.

## What it does for you

You ring the bell and the cook doesn't come, though the script compiles without an error. Now you read why before you start the game.

## Good to know

- It speaks only where the command makes no sense for anybody. Among the 4,144 scripts of the game that is so in five.
- **Local agents** The line stands in the answer of the three tools: put `object oMe = OBJECT_SELF;` before it, and `oMe` in it
- **Pitfalls** none: nothing of ours was broken
- **Wiki** none: the answer says it where it is needed

## Commits in it

- A script that tells somebody to walk to themselves is noticed
