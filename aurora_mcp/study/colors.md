<!-- study: feature | 🌈 | Words in color | A gesture in lavender, a warning in red, a name in gold: written in plain words, seen by players in every text of the game | colors | colortext_talk.webp -->
# Words in color

*"\*wipes her hands\* Mind the forge, stranger."* In a book you see at once what is spoken and what is only a gesture. In the game you can, too: every text that players read can have colors. You write them in words, and the tools turn them into what the game wants. Looking for colors of cloth and hair: that is [colors on somebody who is there](../libraries/equipment/study/dyes.md).

<div align="center">
<img src="../../docs/images/colortext_talk.webp" alt="The preview page: Hilda Ironbrow's talk, with her gesture in lavender, the item she speaks of in gold and the place in green" width="100%">
</div>

## Say it like this

| You say | You get |
|---|---|
| *"Hilda nods and warns the player about the fire, the warning in red"* | A line with a gesture and a red word |
| *"Her name shall be golden"* | Hilda Ironbrow in gold, above her head and in her talk |
| *"Name the sword Blue Oath, in a magic color"* | An item that stands out in the inventory |
| *"Let the ghost whisper, in gray"* | The style for a whisper. If the talk gets a voice, the ghost whispers there, too |
| *"I made this color on a web page: `<cþHH>`"* | Exactly that color. The game's own signs are taken to the letter |
| *"Take the color off her name"* | A plain name again |

## Colors and styles

A **color** says how a text looks. A **style** says what it is: a gesture, a warning, the name of a place. Take styles where you can, for then all places in your world have the same green and all warnings the same red.

<div align="center">
<img src="../../docs/images/colortext_chart.webp" alt="A chart: twenty colors with their names, from red to black, and sixteen styles with an example each, such as emote, whisper, warning, quest, place and item" width="100%">
</div>

None of these is what you want? Any other goes by its number: `<#ff8800>embers</#ff8800>`, as on any web page.

## Step by step

### 1. A talk

```python
write_conversation(name="hilda_talk", speaker="Hilda Ironbrow", lines=[
    {"text": "<emote>*wipes her hands*</emote> Mind the <fire>forge</fire>, stranger. Have you seen my <item>Moon Lantern</item>?",
     "replies": [{"text": "Where did you lose it?"}, {"text": "<emote>*shakes head*</emote> No."}]}])
```

If Hilda is new, too, the page shows her talk to you before anything is made, each line as players will see it, and waits for your yes. For somebody who is in your module already it is written at once. You read it on the page under *Everything*.

### 2. A name

```python
make_person(who="<gold>Hilda Ironbrow</gold>, a dwarven smith", area="The Gilded Oak")
make_thing(what="a longsword with blue runes", name="<magic>Blue Oath</magic>")
```

<div align="center">
<img src="../../docs/images/colortext_name.webp" alt="Hilda Ironbrow on the preview page, a dwarven innkeeper in a white apron, her name above in gold" width="49%">
<img src="../../docs/images/colortext_sword.webp" alt="The longsword Blue Oath with glowing blue runes, its name above in violet" width="49%">
</div>

From then on just say "Hilda Ironbrow" and "Blue Oath". The tools know them by that, and the color stays, also when you change something about them later.

### 3. A description, a sign, a journal

```python
edit_blueprint("blue_oath", {"Description": "Forged in <fire>dragon fire</fire>, cooled in <ice>winter's breath</ice>."})
```

### 4. What a script says

```c
FloatingTextStringOnCreature("<warning>The bridge breaks!</warning>", oPC);
```

Only texts between quotation marks are changed. The rest of the script stays as you wrote it.

### 5. As the game's own talks do it

Its talks have three marks of their own, and players know them: `<StartAction>[Ignore her]</Start>` is green for what the player does, `<StartCheck>[Persuade]</Start>` is red for a test of a skill, and `<StartHighlight>[Success]</Start>` is blue. The original campaigns use the first more than 1,300 times and the second more than 2,100 times. Both the preview and the tools here know all three.

## What the game wants

The game knows no names for colors. It wants the letters `<c`, then three letters, then `>`, and `</c>` where the color ends. The *number* of each of the three letters says how much red, green and blue there is: `þ` is number 254 and a space is 32, so `<cþ  >` is a strong red.

That is hard to write by hand, for some letters break the text: a quotation mark ends it in a script, `>` ends the sign too early, and what lies below 32 can't be typed. The tools know which letters are safe and take the nearest one. Above 32 a color is never off by more than one or two steps of 255, which no eye can see.

## When it goes wrong

- **The toolset shows `<cþHH>Beware!</c>`.** That is right. The Aurora toolset shows the signs, the game shows the color.
- **`<red>` stands in the game as a word.** The text was typed into another program. Give it once more to a tool here.
- **Everything behind the word is red, too.** The end is missing: `</red>`.
- **It can't be read.** The windows of the game are dark. Take light colors: `<blue>` and `<green>` here are light for that reason.
- **Too much of it.** One or two colors in a line help. With five of them nothing stands out any more.

## For agents

- `guide('colors')` has all names. Write words, never the game's letters by yourself. A sign that the user gives you goes in as it is.
- Say names without their color when you look for somebody. Answers tell you colors in words, `<gold>Hilda</gold>`, so what you read can be written again as it is.
- `<emote>` isn't read aloud, `<whisper>` and `<shout>` are spoken like that.
- Don't color a talk unasked from top to bottom. A gesture in `<emote>` and the one name that matters are enough.
