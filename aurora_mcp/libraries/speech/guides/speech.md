<!-- wiki: 🗣️ | Voices | Conversations that are spoken aloud, each person with a voice that fits them | Who lives there -->
# Voices
`give_voice("the king and his servants")` speaks all that they say in their conversations. The user hears each line on the page first, with two other voices for each person.

- First the words, then the voice: `make_person("an old innkeeper who says 'Come in!'")` or `write_conversation`, then `give_voice("the innkeeper")`. "everybody" with `area` is a whole area in one call.
- You can't hear, the user can. So ask which one they like: "voice 2 for Marta", "Marta: older, hoarse", "the king sounds deeper". Each is a sentence for `who`, and several go into one call, one in each line.
- The voice stays with the person. After their words have changed call it again: only new lines are spoken. `verify` tools name lines that nobody has spoken yet.
- **How a line is said** stands in its text, as in the game's own: "[whispers] They are here." Also [shouts], [laughs], [sad], [tired], [angry], [slowly]. Or without a word of the text changed: `the guard whispers 'Halt!'`. It counts more than what is said of the whole voice: "Marta: tired" leaves her [laughs] a laugh. "Marta: slow" is only the pace.
- **What isn't read aloud:** brackets, *gestures*, and what only the game knows, such as <FirstName>. A greeting with the player's name is spoken without it, so better write "Good day, traveler!".
- A name that sounds wrong: `say Xvim as Zvim`, once for all.
- `Marta: silent` takes the voice away. A line that already has a sound of the user's own keeps it, unless they say "instead of their own".

## Plain or natural
At first the plain voice of the computer speaks. **Natural voices** are the user's choice, in English, on the user's computer. With a graphics card of NVIDIA of 6 GB or more they are lively ones with accents and moods, fetched once, 6.4 GB. Else smaller ones, 379 MB.

| The user | What you do |
|---|---|
| says yes on the page, or uses the switch **Natural voices** there | You hear of it with the next answer. Call `give_voice` again with the same words: they are fetched, and then everything is spoken with them |
| says "better voices", "it sounds like a machine" | Offer them once, with their size. After a yes: `prefer("natural voices", "on")`, then `give_voice` again |
| says "the plain ones", "turn them off" | `prefer("natural voices", "off")` |
| has lines that the plain voice spoke | `give_voice("everybody")` speaks them anew |

- **The same person later:** `give_voice("Grom")` and nothing else. Their first line is kept with them, and new lines go on in that voice. Every word about a voice makes a new one, so add none unless the user wants a change.
- **The user doesn't like it yet:** give on their words as they are, `Grom: with a Norwegian accent, tired of life`. The lively voices understand anything, and earlier words still count. Again and again, until they like it.
- *A game is running:* the lively voices wait until it is closed. Say so.
- *They are being fetched:* go on with something else, and call it again in a minute or two.
- *They aren't ready:* the answer says why. Tell the user in one sentence. The plain voice speaks meanwhile.
- After a no you never ask again.

What often goes wrong:
- *"Nobody with a conversation is called ..."*: the person has no conversation yet, or stands in another area.
- *The voices sound like a machine:* they are those that Windows or Linux has. Say so before the user wonders, and that there are natural ones. Nothing leaves the computer.
- *Players hear nothing:* the sounds are in the hak (`my_things`), and players need that one.
- Never promise the voice of a real person, an actor or one of the game's speakers: all voices here are made up.
