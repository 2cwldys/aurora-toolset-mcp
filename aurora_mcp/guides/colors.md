# Text in color
What players read can have any color, in every place where the game shows text: talks, names, descriptions of people, items and things, the journal, and what a script says. Write it in words. The tools
turn it into the game's own signs when the file is written, and tell it in words again when you read it.

| You write | It is |
|---|---|
| `<red>Beware!</red>` | a color by its name: {color_names} |
| `<#ff8800>embers</#ff8800>`, `<#f80>embers</>` or `<rgb(255,136,0)>embers</rgb>` | any color at all |
| `<emote>*laughs*</emote>` | a style. It says what the text is, and has its color: {color_styles} |

- In a talk: `write_conversation(name="hilda", lines=[{"text": "<emote>*looks around*</emote> The <item>Moon Lantern</item> lies in the <place>Old Mine</place>. <whisper>Go by night.</whisper>"}])`
- A name: `make_thing(what="a longsword with blue runes", name="<magic>Blue Oath</magic>")`, `make_person(who="<gold>Hilda Ironbrow</gold>, a dwarven smith")`, `new_area(name="The <gold>Gilded</gold> Oak")`.
  From then on use it without its color, "Hilda Ironbrow": the tools know her by that. The color comes back by itself wherever her name is written. Tags and file names never have any.
- A description: `edit_blueprint("blue_oath", {"Description": "Forged in <fire>dragon fire</fire>."})`
- A script: `FloatingTextStringOnCreature("<warning>The bridge breaks!</warning>", oPC);` in `make_script`. Only texts between quotation marks are changed. A color that is only known while the game runs:
  `#include "x3_inc_string"` and `StringToRGBString("text", "700")`, three digits from 0 to 7 for red, green and blue.
- The game's own sign, `<c` with three letters and `>`, is taken as it is, to the letter, when the user gives you one. Never make one up yourself: some letters break the text.
- The game's own talks mark what the player does and what is tested: `<StartAction>[Ignore her]</Start>` is green, `<StartCheck>[Persuade]</Start>` red and `<StartHighlight>[Success]</Start>` blue. All
  three end with `</Start>`. For an answer with a test of a skill take the second one, as players know it.
- `<FirstName>`, `<CUSTOM100>` and what else the game puts in stay as they are, also inside of a color.

## In other languages
A name, a description, an entry of the journal and a line of a talk can say something else to who plays in German, French, Italian, Spanish, Polish, Korean, Chinese (simplified), Chinese (traditional)
or Japanese. Write the language behind the name of the setting:

- `set_properties("Tavern > BARREL", {"Name in German": "Fass", "Name in Polish": "Beczka"})`, also "Description in French" and so on. Blueprints: `edit_blueprint` with the same names.
- `set_properties("journal > RATS", {"Name in German": "Ratten im Keller", "10 in German": "Tötet die Ratten."})`
- `set_properties("conversation > hilda > 1.2", {"Text in German": "Nein."})`, and a whole talk at once: `set_properties("conversation > hilda", {"Read In (German)": "[1] Willkommen!\n[1.1] Ja."})`, by the
  numbers of its lines.
- "Name" alone are the main words, the English ones where there are any. Other languages stay as they are when you change those, so tell the user which translations don't fit any more.
- `""` takes a language away, `"none"` for an entry of the journal. "Text in German, to women" are other words for a woman who plays: Polish or French may need them.
- An error "the game has no letter" means: these words are in another language than you said. A tag, a comment and a script have no languages.
- Translate only what the user asked for, and show them a few lines before you do sixty.

## When
Color helps where it tells something: a gesture, a whisper, the one name that players should keep in mind, a danger. One or two in a line are enough. A whole talk in color is harder to read than none,
and a name in color says that somebody or something is special. The same thing has the same color everywhere: take the styles for that.

- `<whisper>` and `<shout>` are also spoken like that if the talk gets a voice, and what stands in `<emote>` isn't read aloud.
- The windows of the game are dark. Black, pure blue and dark green can't be read there: `<blue>` and `<green>` are light ones for that reason.
- The Aurora toolset shows the game's signs as they are, `<cþHH>Beware!</c>`. That is right so: only the game and the preview show the color.

## It goes wrong
- **The words `<red>` stand in the game:** the text went in by another program. `edit_blueprint` with the same text mends it.
- **A color ends too late:** each needs its end. If one is missing, it ends with the text.
- **It should have no color any more:** give the name or text once more within `<plain>` and `</plain>`.
