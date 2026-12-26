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

What often goes wrong:
- *"Nobody with a conversation is called ..."*: the person has no conversation yet, or stands in another area.
- *The voices sound like a machine:* they are those that Windows or Linux has, and speak English only if the computer has no other. Say so before the user wonders. Nothing leaves the computer.
- *Players hear nothing:* the sounds are in the hak (`my_things`), and players need that one.
- Never promise the voice of a real person, an actor or one of the game's speakers: all voices here are made up.
