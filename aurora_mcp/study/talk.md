<!-- study: feature | 🗣️ | Conversations and voices | A whole talk in one go, with branches, scripts and a voice for each person that you hear on the page first | write_conversation, give_voice, conversations, speech | voices_study.webp -->
# Conversations and voices

A person who only stands there is scenery. Give them something to say, and a way to say it: the whole conversation in one go, with the player's choices and what happens then, and after it a voice that you can listen to before it goes in.

<div align="center">
<img src="../../docs/images/voices_study.webp" alt="A wizard's study on the preview page: an old wizard in a dark blue robe behind a desk with a candle and an open book, his young apprentice sweeping beside it, bookshelves and a map on the walls" width="100%">
</div>

This is The Seventh Stair, a wizard's study with Ysolde and Pip, the apprentice who broke a jar. Both were asked for in one sentence each. What follows is what they say.

## Say it like this

| You say | What happens |
|---|---|
| *"Ysolde warns about the third board. You can ask why it sings, hand over the star chart, or leave."* | A conversation with three choices and what follows each |
| *"When the player hands over the chart, Ysolde gives them 50 gold."* | A small script is made and hung on that line |
| *"Give Ysolde and Pip voices: Ysolde old and deep, Pip a child."* | Every line of theirs is spoken aloud, each in a voice that fits |
| *"Voice 2 for Ysolde"*, *"Ysolde sounds older"*, *"Pip: silent"* | Another of the voices offered, or a change to the one they have |
| *"Say Xvim as Zvim"* | A name that was read wrong is read right, once for all |
| *"everybody has something to say"* | Everyone who is silent in an area gets a short line that fits their trade |

## Step by step

**1. The talk.** You tell what it is about, and the agent writes it: what they say first, what the player can answer, what they say back. It appears on the page as a tree that reads much better than the toolset's own list.

<div align="center">
<img src="../../docs/images/voices_talk.webp" alt="Ysolde's conversation as a tree on the preview page: her warning, the player's three answers each with what follows, and a small mark on the gift line saying that it runs the script pay_fifty" width="80%">
</div>

Read the last line of the second branch. The small mark under it says `does pay_fifty`: when the player gets there, that script runs.

**2. What happens.** A line may do something (give gold, open a door, write the journal) or only show when something is true. The agent writes the script for that and compiles it first, because a conversation may only name scripts that exist.

**3. The voices.** A conversation can be read aloud, in a voice made on your computer. Ask for one and listen: each line has a play button, and two more voices stand beside the first.

<div align="center">
<img src="../../docs/images/voices_page.webp" alt="The voices page: for Ysolde and for Pip each line with its own play button, the way it is spoken written beside the name, and buttons to hear two other voices" width="80%">
</div>

Look at the names in that picture: *Ysolde, whispers*, *Ysolde, sad*, *Ysolde, cheerful*. Nobody said so twice. Words in square brackets, such as `[whispers]`, `[shouts]`, `[laughs]`, `[sad]` or `[tired]`, stand in the text as the game's own conversations have them. The brackets are not read out, and they tell how the line is meant. That stays so when you change the whole voice: *"Ysolde: older, deep, slow"* gives her another voice and pace, and the whisper is still a whisper.

**4. Say yes.** The voices go into your hak `my_things`; players need it to hear them.

## Plain or natural

At first the plain voice of your computer speaks. Everybody has that one, and it sounds like a machine. **Natural voices** come from [Qwen3-TTS](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign), a model that makes a voice from its description: with an accent, a temper and a mood. It needs a graphics card of NVIDIA with at least 6 GB. On any other computer [Kokoro](https://github.com/hexgrad/kokoro) speaks instead, smaller and calmer. This is the card there:

<div align="center">
<img src="../../docs/images/voices_offer.webp" alt="The preview page with a card at its side: Natural voices? They sound like people and are fetched once, 379 MB. Three buttons: Yes, fetch them, Not now, Don't ask again" width="80%">
</div>

| You | What happens |
|---|---|
| press **Yes, fetch them** | They come once, 6.4 GB, or 379 MB for the smaller ones, while you go on talking. Then the lines are spoken anew |
| press **Not now** | The plain voice speaks. In another talk the page may ask once more |
| press **Don't ask again** | It never asks again |
| change your mind | The switch **Natural voices** on the page, or say *"natural voices on"* |
| want them gone | *"natural voices off"*, and the plain voice speaks again. `tools\install_voices.cmd --remove` deletes them from your disk |

- **Everybody keeps their voice.** The first line that somebody says is kept with them in the module, as 2 to 4 KB of text. Each new line goes on from it. So the smith is still the smith a year later, for another agent and on another computer.
- **Say it until you like it.** *"Grom: with a Norwegian accent, and tired of life"*, then *"deeper"*, then *"another voice"*. These voices understand any words, and what you said before still counts.
- **A mood is acted.** `[whispers]`, `[angry]` or `[laughs]` in a line changes how it is spoken, and not only how loud.
- **A short wait at first.** Loading takes about half a minute. Then four lines at once, 19 seconds of talk, took 10 seconds here. While they speak a local model leaves the graphics card, and beside a running game they wait.
- **The smaller ones** are mixed from 27 voices, two for each person, and speak on the processor. They know no accents and hardly a mood.
- They only speak English. For a talk in another language turn them off.
- Everything happens on your computer. None of your lines is sent anywhere.

> [!TIP]
> Call the voices again after a conversation has changed. Only the new lines are spoken, and each person keeps their voice.

## Small tricks

A gesture, a whisper or a name that matters can have its own color. How, and in which colors: [Words in color](colors.md).

- **Gestures.** `*laughs*` or `*bows*` between stars are shown and done, and are not read aloud.
- **One line only:** *"the guard whispers 'Halt!'"*.
- **The player's name** is something that only the game knows, so it cannot be read. `Welcome, <FirstName>!` is spoken as "Welcome!". Better write "Good day, traveler!".
- **The same voice for good.** A voice stays with the person.
- A line that already has a sound of your own keeps it, unless you add *"instead of their own"*.

## When it goes wrong

| It happens | Why, and what to do |
|---|---|
| *"Nobody with a conversation is called ..."* | That person has no conversation yet, or stands in another area. Write the talk first |
| The voices sound like a machine | They are those that Windows or Linux has on your computer. Turn on the natural ones: see [Plain or natural](#plain-or-natural) |
| *"The speaker isn't ready"* | The answer says why: mostly no room on the disk, no internet, or a virus scanner that holds a new program back. The plain voice speaks meanwhile |
| Players hear nothing | The sounds are in the hak `my_things`. Players need that file |
| The greeting never changes | The first line whose condition is true is said. The line without a condition comes last |
| Somebody who is hostile never talks | Their faction attacks. Make them a Commoner, a Merchant or a Defender first. *PC* is no side for them: it is the players' own, and the game makes an enemy of anybody else in it |

## For agents

`guide("conversations")` for how lines, conditions, actions and the journal work, `guide("speech")` for voices.

```python
make_script(name="pay_fifty", code="void main()\n{\n    GiveGoldToCreature(GetPCSpeaker(), 50);\n}\n")
write_conversation(name="ysolde", speaker="Ysolde", lines=[{"text": "[whispers] Careful with the floor. The third board sings.", "replies": [
    {"text": "Why does it sing?", "replies": [{"text": "[sad] It remembers the last one who climbed seven stairs."}]},
    {"text": "Here is your lost star chart.", "replies": [{"text": "[laughs] The ravens had it, did they? Take this for your trouble.", "do": "pay_fifty"}]},
    {"text": "Another time."}]}])
give_voice(who="Ysolde: an old man, deep\nPip: a child, quick")
```

- **Compile before you hang.** `"do"` and `"if"` take the names of scripts that are there. A name that was made up does nothing, and nobody hears of it.
- After an NPC's line come the player's choices; after a player's line what the NPC says next.
- `speaker` is the name or tag of somebody who is placed: the talk is given to them.
- You cannot hear. Ask the user which voice they like.
- **Natural voices are the user's choice.** `tools\install_voices.cmd` or a yes on the page fetches those that fit the computer. The page offers them once in a talk; if somebody says *"it sounds like a machine"*, offer them once yourself, with their size. After a yes: `prefer("natural voices", "on")`, and `give_voice` with the same words again. After a no never again.
- **Somebody comes back for more lines of an old character?** Only call `give_voice` with their name. Say nothing about the voice, for each word about it makes another one. The kept first line does the rest.
- Voices are made up. Never promise the voice of a real person or of one of the game's speakers.
- After making, `verify` tools name lines that nobody has spoken yet, so check.
