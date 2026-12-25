# Update 127: A whole project without Claude, as a trial

2026-12-25 · follows [update 126](0126-horns-on-a-real-head.md)

## What changed

- **A trial builds a whole project in one talk.** The local model gets nine wishes, one after the other: a snowy village, the inside of its inn, a quest with a journal, a cave with an ogre, a chest, a sword of its own, a spell of its own, a look over everything, and a file for friends. No Claude takes part.
- **Each step is checked in the module itself**, not by what the model says about it.
- **People who sit are measured at their seat.** The file only holds the spot where they stand up, so two guests on one bench counted as standing in each other.
- **A trial ends as it should again.** Since update 122 it stopped with an error at the model's first answer.

## What it does for you

It shows how far you get with the local agent alone, from nothing to something you can give away. Where it gets stuck is what we mend next.

## Good to know

- The whole project takes about an hour, so it only runs when it is named: `local_agent\trials.py project --keep`.
- It hasn't been run yet. What came out will stand in a later note.
- **Local agents** are what this is for. It runs with any model that Ollama has.

## Commits in it

- A trial builds a whole project with the local model alone, from an empty module to a file for friends
- Trials measure people who sit at their seat, not where they stand up
- A trial no longer ends with an error when the model gives its first answer
