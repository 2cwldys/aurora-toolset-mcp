<!-- study: feature | 💬 | Texts on the screen | A line that appears for a moment and goes away again: on the screen, over a head, in a small window, on black. You say it, the preview plays it | messages, screen_text | messages_four.webp -->
# Texts on the screen

*"When somebody comes into the crypt, 'You feel a cold breath.' appears at the top of the screen, in pale blue, once."* That is all you have to say. Players read it when they walk in, and a few seconds later it is gone. No window to click away, no script to write.

![Four texts on the preview page: a title in gold at the top of the screen, words over a head, a line at the bottom that also stands in the chat, and a torn page in a window](../../../../docs/images/messages_four.webp)

## Say it like this

| You say | What players see |
|---|---|
| "when somebody enters: 'You feel a cold breath.'" | At the top of the screen, a moment after the area is there, once for each player |
| "... 'The Drowned Bell' in gold fading to dark red, for 6 seconds" | A title that turns red before it goes |
| "when they open the chest, 'Empty...' floats over their head" | Over their own head, and as a line in the chat |
| "... not in the chat" | Only over their head |
| "a text at the bridge: 'The planks groan.'" | When they walk onto the bridge |
| "when the ogre dies: 'The mountain is silent again.' for the whole party" | Everybody of the party reads it, wherever in the area they stand |
| "a window titled 'A torn page' with 'Do not go down to the water.' when they use the desk" | A small window that stays until it is closed |
| "when they leave, the screen goes black with 'Three days later' for 6 seconds" | A new chapter |
| "'Somebody is watching you' in the upper right corner, only at night" | By day nothing comes |
| "make it gold", "let it stay for 10 seconds", "remove the text at the bridge" | The one that is there is changed, or gone |
| "which texts are there?" | A list. Nothing is changed |

Put into quotes what players shall read. Everything else is about when, where and how, in your own words. What isn't understood is mostly named in the answer, so read all of it.

**Three things to say in full:**
- *"for the whole party"*, *"for everybody in the area"* or *"for all players"*. A bare *"everybody"* is passed over without a word, and only the one who did it reads the text.
- *"in the middle of the screen"*. A bare *"in the middle"* can be taken for a place to walk to.
- *"make it gold"* changes the text that was made last. The answer does not name the color: look at the preview. With *"every time"* or *"all"* and no name, every text of the area is changed.

## The four ways, and when to take which

- **On the screen:** for the mood of a place, a hint, a title. It lies over everything, so keep it short. Six lines fit, and what is longer comes in a window by itself.
- **Over the head:** for what the hero thinks or notices: *"The lid is heavy."* The game writes it into the chat as well, so nobody misses it. Each word can have [its own color](../../../study/colors.md).
- **In a window:** for a letter, a page of a book, a riddle: something that one reads twice.
- **Only in the chat:** for what may be read later, or not at all.

![A torn page in a window with a title. It stays until it is closed](../../../../docs/images/messages_window.webp)

## Step by step

1. Have an area with something in it, or ask for one: *"an old crypt with a chest, an altar and two coffins"*.
2. *"When somebody enters, 'The Drowned Bell' appears at the top of the screen in gold, for six seconds."* The preview opens, and the text plays at once, where players will see it.
3. *"When they open the chest, 'It is cold as ice...' floats over their head."* It joins the same preview.
4. On the right the page lists all texts with a small arrow. Click one, and it plays again, with its color and for its time.
5. Something is wrong? Say it: *"the first one is too long, let it stay for four seconds"*. Only then say yes.
6. Walk in once in the game. The page draws the letters a little larger than the game may do on a big screen: how large they really are your game decides.

## When it goes wrong

- **It never comes.** It may have come already: a place says its text once to each player. *"Show the text at the chest every time"* changes that for one, *"show it every time"* for all of them. Did somebody put another script into the same event? *"Which texts are there?"* says so.
- **It comes a few seconds late.** Two texts for the same moment and the same place come one after the other. Give one of them another place, or say *"at once"*.
- **"What shall it say?"** The words for the players were not in quotes.
- **"Nothing is called the lamp."** The thing has to be there first. The answer lists what is.
- **"3 there are called chest."** It took the one that people pass first. Say *"each chest"*, or give the right one a name of its own.
- **A wolf ran in, and nothing came.** Only players read. What the wolf of a druid kills, the druid has killed.

## For agents

- One call for each text: `screen_text(area, what)`, with the user's words as they are. Write the text yourself if they only said what it is about.
- In one sentence with the area it works, too: `new_area(..., rooms="a crypt with a chest. When somebody opens the chest, 'Empty...' appears over their head")`. Name the thing: *"opens it"* is not understood there, the answer says `LEFT OVER`.
- What people *say* is no text for the screen: "a guard who shouts 'Halt!'" is `make_person`, a talk is `write_conversation`.
- The scripts and variables are in [the guide](../guides/messages.md). In the toolset everybody can change the variables by hand, and `screen_text` reads them again.
- Tell the user honestly: it was compiled and played through in a simulation, and seen on the preview page. In the running game they see it first.
