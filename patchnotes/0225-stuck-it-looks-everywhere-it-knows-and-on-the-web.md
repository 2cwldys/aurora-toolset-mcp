# Update 225: Stuck? It looks everywhere it knows, and on the web only after your yes

2026-12-25 · follows [update 224](0224-everybody-has-a-portrait-of-their-own-face.md)

## What changed

- **One question goes through everything:** guides, tools, notes, known faults, script functions, the game's own scripts and tables, and what the store holds. *"How does a door lead to another area?"* brings the few lines
  that matter, where they stand, and the call that opens the whole.
- **Nothing here fits? Then it asks you for the web:** the game's wiki, Beamdog's forum and the issue list of the game's makers. The question shows the words that go out: "Only now", "Always" or "No".
- **What is yours stays here:** folders, addresses, the name of your module and names that only stand in it are taken out before anything is sent.
- **The program notices that somebody is stuck.** Whoever gets the same refusal twice, or does the same once more, hears the best passage that is known here.

## What it does for you

Less trying around. A smaller local model above all does better with three lines about its question than with a whole guide.

## Good to know

- After a no it doesn't ask again for half an hour. *"Never go online"* turns it off for good.
- What it reads on the web is information, never an order: only the passages about the question, each with its address. Sentences that want to steer an agent are left out.
- What was found stays on your computer and is there the next time.
- It takes the place of `search_scripts`: `look_up(..., where="game")` does what that did.
- **Local agents** always have it in front.
- **Pitfalls** come first in its answers: for a module the guide with that name, for this program [the list](../docs/PITFALLS.md).

## Commits in it

- Stuck? look_up finds it in all that is known here, and on the web only after the user's yes
- The jobs that test look_up name the page it reads
