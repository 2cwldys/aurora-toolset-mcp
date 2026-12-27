# Update 378: Music from your words is played with real instruments

2026-12-27 · follows [update 377](0377-a-whole-quest-from-one-sentence.md)

## What changed

- **A fiddle is a fiddle now.** Music that is made from your words can be played with real, recorded instruments: harp, lute, flute, horns, organ, choir, drums. Until now every tone was computed, and it sounded like a small band in an old game.
- **They are one yes away.** Turn on *Real instruments* on the preview page, or double-click `tools\install_instruments.cmd`. 32 MB are fetched, once, and you read the licence first. They are GeneralUser GS by S. Christian Collins, free for any music, private or commercial.
- **The notes stay the same.** A tune that you know is the tune you know, only played by others. *"Without the recordings"* gives you the computed instruments again, for one tune or for good.
- **Like an old game:** *"a chiptune for the tavern"*, *"8-bit battle music"*. Three simple voices, noise for drums, and chords so fast that they sound like one tone.
- **Like an old tape:** *"dungeon synth for a ruined chapel"*. Slow and dark, with warm held tones and a long echo. These two are always computed, so you need nothing for them.
- **A SoundFont of your own** plays, too: put the file `.sf2` into the folder `workspace`, or name it.

## What it does for you

Music does more for a place than most things that one can see. Now a tavern has a band in it, and a chapel an organ, from one sentence.

## Good to know

- Not everything has a recording. A guitar with nylon strings is the lute, a fiddle is the hurdy-gurdy, and a gong is computed. The answer says so.
- It is faster, too: a minute and a half of music took 5 seconds here instead of 10.
- Tunes that are in your haks already stay as they are. Make them again if you want them with real instruments.
- `install_instruments.cmd --newer` looks for a newer file, and takes it only if it plays every instrument.
- [LICENSE.md](../LICENSE.md) now names the makers of all that can be fetched besides, also those of the painter and of the natural voices.
- **Local agents** can do all of it with the same tool, `make_music`.
- **Pitfalls** a word about the sound changed the tune; "dungeon synth" was music for a dungeon; one more field would have changed every tune that people have; a soft stroke stopped a whole tune; each file has other instruments that are too loud.
- **Wiki** feature: [Music for every place](../aurora_mcp/libraries/music/study/music.md)

## Commits in it

- A tune can sound like an old game or like an old tape: "a chiptune for the tavern", "dungeon synth for the crypt"
- A SoundFont can be read, and a tune can be played with its recorded instruments
- A script fetches recorded instruments for your music, and LICENSE.md names the makers of all that can be fetched
- Music from words is played with real instruments as soon as they are here, and the page offers them
