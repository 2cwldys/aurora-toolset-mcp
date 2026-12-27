<!-- study: feature | 📖 | The story of your module | What you wished and decided is written down, so the next talk goes on where this one ended | story, memory | flow_story.svg -->
# The story of your module

A talk ends and the agent forgets. The module's **story** does not: each wish is written into a small text file on your computer, with what came of it.

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../../../docs/images/flow_story_tall.svg">
<img src="../../../../docs/images/flow_story.svg" alt="A wish goes into the module's story file, and the next talk goes on from there" width="90%">
</picture>
</div>

## Say it like this

- *"Where were we?"*, *"What is left to do?"*
- *"Did we talk about the cellar?"*
- *"The cellar comes later."*
- *"Forget the cellar."*

## Step by step

### 1. Ask where you were
`story()` answers with all of it in short, and what is still open: people who say nothing, doors that lead nowhere yet. `story(ask="cellar")` gives only what is about these words.

<div align="center">
<img src="../../../../docs/images/story_table.webp" alt="Guests sit at a long table with plates, in a hall lit by braziers" width="50%">
</div>

### 2. Keep a decision

```python
story(keep="the cellar comes later")
```

It answers *"Kept for this module, also for later talks"*, and `story()` then shows it under **Decided**. `story(keep="forget the cellar")` takes it out again.

### 3. Read the file yourself
It lies at `workspace/projects/NAME.md`. You may change it, delete it, or write notes of your own into it: the agent finds those too.

```
### 2026-12-26 18:12 "an old mine with goblins, a chest and two traps"
- Old Mine, a new area: an old mine with three chambers
- traps, in Old Mine: two traps before the last chamber
- loot, in Old Mine: fill the chest for level 5
- a shop, in Smithy: Hilda sells weapons and armor
```

Traps, loot, a shop or an ambush stand there by their everyday names, so *"what did we do about the traps?"* finds them.

## When it goes wrong

- **The story is empty.** Nothing is written down of what was only shown to you, only of what was made.
- **The copy and the module have different stories.** They do not: both have one.
- **You told something about your whole world.** That belongs into `world`, and what you like in every module into `prefer`.

## For agents

- `story()` at the start of a talk on a module that exists. Ask before you make something that may be there already.
- For each larger wish, `story(keep="wish: ...")` with the user's own words: the next talk then knows why it is there.
- What you learned about the toolset goes into `save_note`, not into the story.
