# Update 429: "Check" in the toolset says how to mend it, and does it

2026-12-27 · follows [update 428](0428-color-in-names-and-texts-with-a-click.md)

## What changed

- **"Check" tells what an agent would tell you.** What stops the module from opening stands first, then what players would run into, then what only looks odd. A click on a line still leads to the thing.
- **"Mend it" stands below what can be mended.** Two people on one spot: one of them takes a step aside. Somebody in a wall comes out of it. The toolset looks again afterwards, so you see that it is gone.
- **One button for all that loses nothing.** If something would be lost by a mend, it asks first and says what.
- **Undo takes a mend back like any other step,** and all steps before it, too. They were lost after a mend before, also after one by an agent.
- **What is there twice is named once for each.** Two empty chests were each said to be empty "2 times".

## What it does for you

You can put a broken module in order without an agent, and see beforehand what each mend does.

## Good to know

- What has no button needs you, or an agent. For a missing script the line says who asks for it, and a click leads there. In the list of scripts you can choose "(none)" now.
- Moonglow's look at the module stands below ours if it is here, without buttons.
- **Local agents** have nothing new to learn, `triage` is what stands behind the buttons.
- **For builders:** `for_people` in `aurora_mcp/triage.py`, `toolset/page/check.js`.
- **Pitfalls** each with a test, in [the list](../docs/PITFALLS.md) under "A toolset of our own".
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Engine: The check of the toolset has the words of triage, and after a mend all steps before it can still be undone
- Check in the toolset says what is broken, what players would run into and what only looks odd, and "Mend it" puts it right as one step
