<!-- wiki: 💬 | Texts on the screen | Texts that appear for a moment: on the screen, over a head, in a window | Who lives there -->
# Texts on the screen
**One call:** `screen_text` with the user's own words. What it says in quotes, when, where, how long, in which color, for whom:
```
screen_text(area="Old Crypt", what="when somebody enters: 'You feel a cold breath.' in pale blue at the top of the screen for 5 seconds, once")
```
The answer says what comes when, and names what it did not understand. New ones are shown first: the preview page plays each with a click, in its place, its color and for its time. One yes for all.

- **The area first.** The chest, the bridge or the ogre has to be there, or part of the same preview.
- **Or all in one sentence.** `new_area(name="Old Crypt", rooms="a crypt with a chest. When somebody opens it, 'Empty...' appears over their head")` makes both. "It" is the one thing there that can be opened, used or destroyed; with several the answer asks which.
- **Nobody said what it says?** Write it yourself, short, in the mood of the place, and put it into quotes. Without a text nothing is made.
- **A letter that tells of something:** first the thing, `make_thing(what="a letter", area="AREA", next_to="the bed", use="usable")`, then what one reads, `screen_text(area="AREA", what="When somebody uses the letter, a window shows 'It tells of a sunken treasure.'")`. What it tells of isn't built.
- **With buttons, a field or a picture?** That is a window of the module's own: guide('own_windows').
- **Several things one after the other, or a camera that moves?** That is `make_cutscene`: guide('cutscenes').
- **No text for what people say:** talks are `write_conversation`, what somebody calls out is `make_person` and the guide life. A sign or a book has a description.

## What can be said
- **When:** "when somebody enters", "when they leave", "when they come to the bridge" or "a text at the bridge", "in room 3", "when they use the lever", "open the chest", "destroy the crate", "when the ogre dies". Nothing said: when somebody enters the area. "3 seconds later" waits.
- **Where:** "at the top", "in the middle", "at the bottom", "in the upper left corner" of the screen; "over their head", "as a thought"; "in a window titled 'A letter'", which stays until it is closed; "on a black screen", for a new chapter; "only in the chat".
- **Over somebody else:** "'Welcome!' over Marta's head", "'Boo' floats over the ghost", "when they open the chest, 'Locked tight' floats over the chest". They say it: once, for everybody within 20 m, and always in the chat, too. Nothing said about when: when somebody comes near them. "Over her head" after "when they come to Marta" is Marta's. What is no person and no thing ("over the bridge") is a place. If they stand too far from where it begins, the answer says so.
- **Chat:** over a head it stands in the chat as well, as the game does it. "not in the chat", "also in the chat" change that.
- **How long:** "for 5 seconds". Nothing said: as long as it takes to read it. Over a head the game itself says how long.
- **Color:** "in gold", "in dark red", "#12ab9f", "in gold fading to red". On the screen a text has one color. Over a head and in the chat each word can have its own: `'<ice>Cold...</ice> and empty.'`, see guide('colors').
- **How often:** a place says it once to each player, a thing each time. "once", "every time", "once for ever" (also after the game was loaded again).
- **For whom:** whoever did it. "for the whole party", "to everybody" (all who are in the area), "for all players" (on the whole server). "Only at night", "only by day".
- **Lines:** `\n` begins a new one. Six lines of 60 letters fit at one place; what is longer comes in a window.

## Change it
"make it gold", "the text at the chest stays for 10 seconds", "change 'Empty...' to 'Only dust.'", "also show it in the chat", "remove the text at the bridge", "remove all texts". Without a name the one is meant that was made last, with "all texts" every one of the area. "which texts are there?" lists them and changes nothing.
Two texts at one place of the screen come one after the other. "at once" lets the new one take the place of the old one.

## What it makes
The script `au_show` in an event of the area, of a thing, a door or somebody, or of a trigger `AU_SHOW_1` on the ground, and a variable for each text, which can be changed in the toolset by hand:

| Variable | Example |
|---|---|
| AU_SHOWS | `1`: how many there are |
| AU_SHOW_1 | `when=enter \| how=screen \| at=top \| for=5 \| color=9fdcff \| often=once \| after=2 \| id=... \| text=You feel a cold breath.` The text comes last |
| `how=above \| over=MARTA` | over whoever has this tag, and not over the player |
| AU_SHOW_NEXT_ENTER, _USED, ... | the script that stood in that event before. It still runs, before the text |

**In a talk:** once the module has `au_show`, a line of `write_conversation` shows a text with `"do": "au_show", "do_values": {"AU_SHOW": "how=screen | at=top | for=5 | color=f0c458 | text=You have a new quest"}`.

## What is checked
Compiled with the game's own functions and played through in a simulation of the game's scripts: when it comes, for whom, how often, where, and that black goes away again. How large the letters are the game decides, and with it the size of the user's screen.
