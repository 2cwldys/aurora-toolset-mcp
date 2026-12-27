# Update 379: Texts that appear on the screen for a moment

2026-12-27 · follows [update 378](0378-music-from-your-words-is-played-with-real-instrume.md)

## What changed

- **Say what players shall read, and when,** and it appears for a moment: *"when somebody enters the crypt, 'You feel a cold breath.' at the top of the screen in pale blue, once"*. `screen_text` makes it, changes it and takes it away again.
- **Five ways:** on the screen, over a head, in a small window, on a black screen for a new chapter, or only in the chat. Whether it stands in the chat as well is up to you.
- **Nine moments:** when somebody enters or leaves, walks onto a spot, uses, opens or destroys a thing, opens a door, or when somebody dies. For one player, the party, the area or everybody, once or each time, by day or by night.
- **The preview plays it.** On the right all texts are listed. A click on one shows it in its place, its color and for its time.
- **It works in the sentence with the area, too:** *"a hall with a chest. When somebody opens it, 'Empty...' appears over their head"*.
- **What was there before still runs.** A script that hung on the chest already is kept and comes first.
- **Everything stands in variables** that can be read and changed by hand in either toolset, and a line of a talk can show a text as well.

## What it does for you

The small things that make a place feel alive no longer take a script: a title when one comes into the city, a thought at a locked lid, a letter to read. You say it once, watch it on the page, and say yes.

## Good to know

- **Local agents** have one tool with one sentence for it. What it doesn't understand is named, so a small model can ask again.
- **More tools fit in.** What an agent reads about all tools in every talk is kept short. For the newest ones there was no room left, so at the very end the short texts leave out what the form of a tool says anyway.
- **Pitfalls** four new entries in [the list](../docs/PITFALLS.md): two scripts that call each other for ever, a torch that was taken for the chest, a color that changed another text, and what somebody shouts.
- **Not seen yet:** the texts were compiled with the game's own functions, played through in a simulation of its scripts, and looked at on the preview page. In the running game nobody has looked at them so far, so how large the letters are on your screen you will see first.
- **Wiki** feature: [Texts on the screen](../aurora_mcp/libraries/messages/study/screen_texts.md), and [the guide](../aurora_mcp/libraries/messages/guides/messages.md) for agents

## Commits in it

- Texts that appear on the screen for a moment: the library messages
- Libraries find room for more tools: at the very end the texts leave out what the arguments say anyway
- The page and the guide on screen texts say what comes out: name the thing, and say for whom in full
- Texts on the screen: for everybody, in the middle, "it", every time, and the answer names the color
- "A crypt with a chest. When somebody opens it" means the chest, and guide and page say how it is now
- The library for texts on the screen says that it uses "levels", so that one is opened first
