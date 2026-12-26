# Update 315: A tune of its own for every place

2026-12-26 · follows [update 314](0314-you-hear-a-new-voice-before-you-say-yes.md)

## What changed

- **Say how a place should sound, and it gets a tune that nobody has heard before.** *"A merry tavern dance with a fiddle and a drum"*, *"slow organ music for the crypt"*, *"a waltz for the haunted manor"*. It is composed and played on your own computer, from nothing but your words. Nothing is downloaded, and nobody's song is taken.
- **By day, by night and in a fight, all in one sentence.** *"By day a merry dance, by night a quiet lute, and war drums in a fight"* gives three tunes, each for its time.
- **You hear it first.** A page opens where you listen to each tune, and you see its notes: gold is the melody, green the chords, copper the bass, violet the drums. A bright line goes along while it plays. Nothing is made before your yes.
- **Change it with a word.** *"Slower by night"*, *"another one"*, *"with a flute"*, *"without drums"*. The same words always give the same tune, so you can go back to one that you liked.
- **The place helps.** *"A lute"* is a dance in an inn, a quiet song there by night, something dark in a crypt, and music of the desert in a bazaar.
- **It can be a part of a longer wish:** *"a small tavern with an innkeeper and merry music of its own, played by a fiddle and a drum"*. What the mood of a new area says about its own music goes to the new library, and the rest, such as candle light, stays what it was.
- **Your own files, too:** put `inn.mp3` or a `.wav` into the folder `workspace` and say *"play inn.mp3 in the Old Inn by night"*.
- **On the page for what is read and heard,** long words at the top no longer lie under the first line of the list.

## What it does for you

The game has 137 pieces of music, and whoever has played it for a while knows them by heart. Now each inn, crypt and harbor of yours can have its own. You don't need to know anything about music for it: say what kind of place it is and who plays, listen, and say what should be different.

## Good to know

- The tunes are played by instruments that the program makes of numbers. They sound like a small band in an old game, and nobody sings words. For a real orchestra give a file of your own.
- Players need your hak to hear them: about 1.5 MB for a tune of a minute and a half. The first time each tune takes about ten seconds.
- *"Tavern music"* still chooses one of the game's pieces, for which nobody needs a hak. *"Of its own"*, or the name of an instrument, makes a new one. *"The game's own again, a tavern"* takes it back.
- For somebody else's music you need the right to share it as soon as you give the module to others.
- "Everywhere" gives a tune to all areas, and several names with commas to these.
- **Local agents** can do all of it with the same tool, `make_music`, and hear of it as soon as a wish says a word about music.
- **Pitfalls** an area was not made because its mood was only its own music; three times of the day in one sentence became one tune; a quiet harp was to be built as a thing; a tune that somebody had liked became another one in their crypt; war drums made a battle of a song of dwarves; "play inn.mp3" gave a dance for an inn; the texts of all tools were too long after one more library; the second line of a wish lay under the first tune.
- **Wiki** feature: [Music for every place](../aurora_mcp/libraries/music/study/music.md)

## Commits in it

- One sentence can mean several areas: "everywhere", or some names with commas
- The texts of the tools are cut closer where they are too long, so one more library fits in
- The mood of an area may ask for what a library makes, such as "torchlight and sad harp music"
- What you listen to on the page shows its notes, and long words at the top no longer cover it
- A library can bring its own page of the wiki, and its tests don't open that page
- Every place gets a tune of its own, composed from your words, for the day, the night and a fight
