# Update 204: Your local model helps Claude

2026-12-25 · follows [update 203](0203-a-whole-wish-is-played-on-github-too-in-a-small-ma.md)

## What changed

- **Claude can give small jobs to your local model:** people for a finished tavern, a search through all blueprints, lines for those who are silent. Claude goes on with the larger part meanwhile.
- **Only if you want it.** "Let the local model help" holds for this talk, "always let the local model help" for good. "Stop the helper" ends it.
- **All it makes is a draft,** in the same preview as the rest and only in the area that it was given. Nothing gets into your module before your yes.
- **What it did is told by the program, not by the model:** which steps it made, what was refused, and which of your words did nothing.
- **Ideas:** "ask the local model for three ideas for the smugglers' cave". Four roles think one after the other, and the best three stay, each with a reason. Names and rumors come as a list.

## What it does for you

You save credits, and two work on your module at the same time: *"Make a tavern with its innkeeper and what she says. Let the local model fill it with guests."*

What it can and can't do stands in [Claude and your local model together](../docs/USING.md#claude-and-your-local-model-together), and who does what in the whole project in [docs/CONTEXT.md](../docs/CONTEXT.md).

## Good to know

- You need [the local agent](../docs/LOCAL_AGENT.md) for it, and its model.
- Tried with `qwen3.5:9b` on a card with 16 GB: four sailors with words of their own took 41 seconds, a search 9, three ideas 8, ten names 2.
- It is a small model. Claude looks at all it makes, and its ideas are suggestions.
- Never beside a game: it needs your graphics card. It leaves the card ten minutes after its last job, or as soon as a game starts.
- **For makers of libraries:** `bench.server`, `shelf.NEWS` and a `start` line that only counts at times stand in [docs/ENGINE.md](../docs/ENGINE.md). The guide of a new library takes its room from the libraries now, and no longer from the engine.
- **Local agents** can ask their own model for ideas, too, with `think_tank`.

## Commits in it

- Helper: your local model does small jobs for Claude, and thinks along
- Engine: what a library needs that lets a local model work for the user's agent
- Engine: a new library's guide takes its room from the libraries, not from the engine
- Docs: Claude and your local model together, and what was proven of it
