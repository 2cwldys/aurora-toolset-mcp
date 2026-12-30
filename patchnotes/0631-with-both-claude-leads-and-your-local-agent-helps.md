# Update 631: With "Both", Claude leads and your local agent helps

2026-12-30 · follows [update 630](0630-test-it-for-me-neverwinter-nights-goes-through-you.md)

## What changed

- **Both work together now.** If *Both* is chosen in our own toolset, Claude takes your words, does the difficult parts, gives the small, clear ones to your local model and looks at what comes of them. Before, whoever was quicker did all of it.
- **Nobody waits for nothing.** If Claude rests or doesn't come within a minute, your local agent does it alone.
- If you choose only one of them, that one does it, as before.

## What it does for you

Choose *Both* below the field where you write, and wish for something. The line above it says who has it.

## Good to know

- **Local agents** with `lead` in the user's message you lead: `helper` gives parts to the local model, and what it did is checked by you
- **Pitfalls** ["Both" meant that the quicker one did all of it, and that was nearly always the local agent](../docs/PITFALLS.md)
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- "Both" means that Claude leads, and the local agent helps
