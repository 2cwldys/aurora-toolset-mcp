# Update 290: Your people speak aloud

2026-12-26 · follows [update 289](0289-a-crowd-a-family-or-a-whole-story-from-a-few-words.md)

## What changed

- **Give people a voice:** "give the king and his servants a voice", or "a tavern with an innkeeper who greets me aloud". Each person gets one that fits who they are: old or young, a dwarf, a giant, a child, a ghost.
- **You hear it first.** The page plays each line, and two other voices for each person. Only after your yes the sounds go into the module.
- **Change it with words:** "voice 2 for Marta", "Marta sounds older", "the king deeper", "the guard whispers 'Halt!'", "say Xvim as Zvim".
- **Only what is new is spoken again,** and a sound of your own is never replaced unless you say so.
- **The preview page plays conversations:** each line with a sound has a button, on the phone, too.

## What it does for you

Say who shall speak, and players hear your people instead of only reading them. All of it is made on your computer: nothing goes out, nothing is downloaded, and nothing costs anything.

## Good to know

- These are the voices that Windows brings along, on Linux those of espeak-ng. They are easy to understand and still sound like a machine.
- The speech recognition of Windows, if yours has one for English, listens to each voice and says when it is hard to understand.
- Greetings in passing have no sound yet. A whisper is only quieter, and the name of the player can't be spoken.
- What needs most of the graphics card has a line of its own now, one at a time: `limits.ini`, `[graphics card]`.
- **Local agents** use the same tool with the same words, `give_voice`, for a whole area in one call.
- **Pitfalls** A child spoke, and nobody understood a word: small voices have a limit now, and each new voice is listened to.

## Commits in it

- What people say in passing can have their own voice, too: a hook for the libraries that write such lines
- Give your people a voice: their conversations are spoken aloud, and you hear them before you say yes
- What needs most of the graphics card has a line of its own: one at a time
- A line of a conversation can have a sound, and the preview page plays it beside its words
