# Update 628: People keep the name you give them, and do what you say

2026-12-30 · follows [update 627](0627-in-the-middle-on-the-shelf-behind-the-judge-things.md)

## What changed

- **A name may stand in front or behind.** *"Orla Finch: the mayor"*, *"the mayor Orla Finch"* and *"Orla Finch is the mayor"* are the same person now. *"The merchant Ada"* is called Ada, and no longer Merchant Ada.
- **A greeting is said in your words.** *"She greets everybody with 'Welcome to the fair!'"* is how her talk begins. Before, a line of ours was there.
- **Everyday work is understood.** Kneading dough, pouring beer, throwing dice, haggling, whistling, scratching one's head, lighting candles: 30 deeds that could be made were not heard in a longer wish.
- **Who is meant is found.** *"Two guards stand beside the judge"* finds the judge who is called Judge Harrow.

## What it does for you

Say *"Orla Finch: the mayor. She greets everybody with 'Welcome to the fair!' Berta kneads dough"* and talk to her in the preview.

## Good to know

- What somebody says may have a full stop or an exclamation mark in it. The sentence goes on behind it.
- **Local agents** `doing.understood` is the one reader of deeds, for whoever hears a wish as well as for whoever makes the person. `dialogs.sentence_ends` is the one that finds the end of a sentence
- **Pitfalls** ["Berta kneads dough" and "a boy whistles" could be made, and no wish heard them](../docs/PITFALLS.md)
- **Wiki** feature: [People with something to do](../aurora_mcp/libraries/life/study/life.md)

## Commits in it

- The merchant Ada is called Ada, and what hangs behind her waits for her
- Two guards beside the judge stand beside Judge Harrow
- A name may stand in front, a greeting keeps its words, and a wish hears each deed that can be made
<!-- together: names, greetings and deeds are heard by one and the same reader -->
