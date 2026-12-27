# Update 419: "Welcome!" floats over Marta's head

2026-12-27 · follows [update 418](0418-a-second-ambush-is-there-in-a-moment.md)

## What changed

- **A text over somebody else.** *"'Welcome, stranger!' floats over Marta's head"*, *"'Boo' floats over the ghost"*, *"when they open the chest, 'Locked tight' floats over the chest"*. Until now a text could only stand over the player's own head, and Marta was "not understood".
- **It comes by itself when somebody comes near them,** if you say no moment. *"When they come to Marta, 'Hello' floats over her head"* works too.
- **You read whether anybody will see it.** In the game they say it, so it is read within 20 meters. If Marta stands further away from where it begins, the answer says how far, and what to say instead.

## What it does for you

An innkeeper can call out to whoever comes in, and a statue can whisper, with one sentence and no talk to write.

## Good to know

- It comes once and not once for each player of a group, and it always stands in the chat as well.
- "Over the bridge" is still a place, and the text stands on the screen there.
- **Not tried yet:** the running game. The script was played through in a simulation, and the preview shows the text over them.
- **Local agents** use the same tool, `screen_text`.
- **Pitfalls** one is new in [the list](../docs/PITFALLS.md), under "The user's words".
- **Wiki** small: [Texts on the screen](../aurora_mcp/libraries/messages/study/screen_texts.md)

## Commits in it

- A text can float over a named person's head, over a ghost or over a chest
