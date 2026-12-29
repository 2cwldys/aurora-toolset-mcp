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

## Voice sets: what they call and cry out
A voice set is all that somebody says beside their conversation: battle cries, "heal me", hello, yes and no, a curse. `give_voice` makes one, too, and the user hears some of its lines on the page first.

- **A voice for players to choose** when they make a character: `voice set "Brunhild" for players: a gruff dwarf woman`. Without "man" or "woman" it becomes two, one for each. The same name again changes it: `voice set "Brunhild": deeper`.
- **A voice for a whole race:** `the race of frost dwarves: deep, slow`. All of the module who belong to it get it at once, and everybody who is made later has it by themselves, also in what they say in conversations. Players find it in their list. `the race of frost dwarves, players too: deep` gives it to every player of that race when they enter, whatever they chose: only if the user wants that.
- **The battle cries of one person** in the voice they talk with: `a voice set for Marta`.
- **Words of their own:** one line for each place, below the set: `battle cry: "For the deep halls!", "Stone and steel!"` or `hello: "[whispers] Who is there?"`. All other places get lines that are here already. Write some that fit the character, that is what makes a set worth having.
- Sounds of their own in the same way, without quotes: `laugh: C:/my/laugh.wav`.
- The places are: battle cry, attack, taunt, help, heal me, enemies, flee, guard me, hold, grunt, pain, near death, death, poisoned, spell failed, no effect, follow me, look here, group up, move over, pick the lock, search, sneak, can do, can't do, done, overloaded, ready, hello, yes, no, stop, rest, bored, goodbye, thanks, laugh, curse, cheer, may I speak, good idea, bad idea, threat.
- Grunts, pain and laughter can't be spoken. They are those of a voice of the game that fits.
- *Players need* the hak and the `.tlk` for it: `make_release` packs both.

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
