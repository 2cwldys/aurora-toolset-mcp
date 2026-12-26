<!-- wiki: 🎻 | Music of your own | A tune composed from a sentence, for an area by day, by night or in a fight | The world -->
# Music of your own
`make_music("a merry tavern dance with a fiddle and a drum", area="Old Inn")` composes a tune, plays it, and the area has it. The user listens to it on the page first.

- **Several at once:** `"by day a merry dance, by night a quiet lute, and war drums in a fight"`, or one tune in each line. Without such words a tune plays by day and by night.
- **What the words can say:** a place or a scene (tavern, temple, crypt, forest, desert, harbor, court, village, battle, chase, funeral), how it sounds (sad, merry, slow, fast, quiet), who plays
  (lute, harp, flute, recorder, fiddle, horns, choir, organ, bagpipe, hurdy-gurdy, chimes, drums), who doesn't ("without drums"), who plays alone ("a flute alone"), and how long ("two minutes long").
- You can't hear it, the user can. So ask what they think, and change it with a word for the same area: "another one", "slower by night", "sadder, with a flute". The same words always give the same tune.
- **The place helps** where the words say no kind of music: "a lute" is a dance in a tavern, quiet there by night, and dark in a crypt.
- **A file of the user's:** its whole path, `"C:/music/inn.mp3, by night"`, or only its name if it lies in the folder `workspace`. .mp3 and .wav work. An .mp3 stays as it is if the game can play it.
- `area="everywhere"`, or several names with commas. "without a pause" lets it begin again at once, "with a pause of 2 minutes" leaves silence between.
- `make_music("the game's own, a tavern", area="Old Inn")` takes it back.

Is one of the game's pieces enough? Then `shape_terrain` with a `mood` step does it, as in "quiet tavern music", and players need no hak for it.

What often goes wrong:
- *Players hear nothing:* the tunes are in the hak (`my_things`), and players need that one. A tune of a minute and a half has about a megabyte and a half.
- *It takes a while:* a minute and a half of music is played in about ten seconds, the first time only.
- *"I want the song from that film":* tunes here are new ones from words. Somebody else's music comes only as a file of the user's. If they give the module to others, they need the right to share it. Say so once.
- Nobody sings words: a choir sings vowels.
