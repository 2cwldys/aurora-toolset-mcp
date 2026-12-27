# Update 412: Skills of your own

2026-12-27 · follows [update 411](0411-rare-finds-with-a-name-and-a-story.md)

## What changed
- "A skill called Herbalism that druids and rangers can learn, based on wisdom" makes a skill: its row, its text, a small picture, and its line in the skill table of each class. "Two points for all others" and "for all but wizards" work, too.
- What is called a skill never becomes a spell any more.
- Persons get ranks from the sentence: "a level 6 druid with 8 ranks in Herbalism", "a smith, skilled in Lore". That works for the game's own skills as well.
- Two scripts come along: `skill_check` for a line of a talk, and `skill_use` for a thing that somebody tries a skill on.

## What it does for you
A skill is only a number until something asks for it. Now the talk, the flowers in the woods, the feat and the ring can ask for yours, and all of it is made from words.

## Good to know
- **Pages:** the list on the preview page shows your own skills, and who can learn them.
- **Local agents** use the same tool, `make_rule`, and the same guide, `rules`.
- **Pitfalls** those of this work are new in [the list](../docs/PITFALLS.md), each with its test.
- **Not tried yet:** the running game. What characters that exist already see of a new skill is not known here: test it with one of them before players do.
- **Wiki** feature: [Spells, classes and races of your own](../aurora_mcp/libraries/rules/study/rules.md)

## Commits in it

- Skills of your own: "a skill called Herbalism for druids and rangers", and who and what uses it
