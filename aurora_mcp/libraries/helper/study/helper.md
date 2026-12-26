<!-- study: feature | 🤝 | A helper of your own | Your local model does small jobs for Claude without costing credits, and offers ideas | helper, think_tank | flow_helper.svg -->
# A helper of your own

If you build with Claude and have a local model on your computer, the small jobs can go to the local one. It runs on your graphics card and costs no credits. It is **off until you say yes**, and it never runs beside a running game.

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../../../docs/images/flow_helper_tall.svg">
<img src="../../../../docs/images/flow_helper.svg" alt="Claude gives a small job to the local model, which makes a draft that you look at" width="100%">
</picture>
</div>

## Say it like this

- *"Yes, let the local model help."*
- *"Give me three ideas for the smugglers' cave."*
- *"What could go wrong in this quest?"*

## Step by step

### 1. Give it one job
In whole sentences, with one area of its own. It sees nothing of your talk, so the task says who, what, where, how many and what stays.

```python
helper(task="Four drunken sailors in blue shirts at the round tables, one of them asleep. "
            "Leave Old Bess as she is.", area="The Rusty Anchor")
```

It answers at once, and Claude goes on with its own part. `helper(1)` waits for it, `helper()` lists all jobs, `helper(1, stop=true)` ends one.

### 2. Judge the draft
Everything it makes is a draft beside your own steps: nothing is in the module before you say yes to all of it. Look with `preview`, ask for a change with `helper(1, task="...")`, or drop steps. Wrong twice: do it yourself.

### 3. Ask for ideas

```python
think_tank("three ideas for the smugglers' cave", area="Smugglers' Cave")
```

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../../../docs/images/flow_thinktank_tall.svg">
<img src="../../../../docs/images/flow_thinktank.svg" alt="Four short rounds with four roles give the best three ideas, from which you pick" width="100%">
</picture>
</div>

It takes up to a minute. It sees your world and the area that you name, and nothing else. What never belongs into your world is left out.

## When it goes wrong

- **"The user hasn't said yet that you may use the local model."** That is the guard: ask, and give your words. `prefer("helper", "on")` keeps the yes.
- **It can't do something.** Plans, windows of the toolset, scripts of your own and your yes are not its work: they are refused.
- **It says more than it did.** Count what the answer says that it made.

## For agents

- `guide('helper')` first. Ask the user before the first job, once.
- Ideas are suggestions: take what fits, and tell the user what came from their local model.
- A local agent has `think_tank` with its own model, and needs no `helper`: it is the helper itself.
