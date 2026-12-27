<!-- wiki: 🗝️ | The game's own scripts | Which of the game's thousands of tried scripts does it, where it hangs and what it needs there | Stories and scripts -->
# The game's own scripts
**Something shall happen in the game, or be asked first? Look before you write a script.** One call, with the user's own words:
```
look_up("the innkeeper opens his shop in the talk")
```
The game brings about 4,000 scripts that have worked for years. The answer names the one to three that fit: what it does, what it needs, and in brackets the call that hangs it up. Asking changes nothing.

1. **Take the call in the brackets.** Fill in what stands there in capitals or as "..": `"AREA > TAG"` is the thing, such as `"Red Lantern > STOOL"`, `NAME` the conversation, `".."` what is said. The scripts are in every game: there is nothing to write and nothing to compile.
   A script that reads a variable gets it in the same call:
```
set_properties("Red Lantern > TRAPDOOR", {"OnUsed": "nw_o2_trapdoor", "Useable": true, "Variable Destination": "WP_CELLAR"})
```
2. **Make what stands behind "Needs".** A waypoint with that tag, a thing of that name. Without it nothing happens, and the game doesn't say why.
3. **Tell the user what stands behind "But".** There the script ends, or there is an easier way.
4. **`save_module`, then ask them to try it.** That it hangs there, a check can see. That it does what they want, only the game shows.

## What the answer says
| It says | That means |
|---|---|
| "The same or nearly: ..." | These do it, too. The first is the best |
| "Of its kind: nw_t1_fireavgc (medium)" | The same, in another strength or for somebody else |
| "Ready in the palette: ..." | A blueprint has it already: `place` that one |
| "None of them can ..." | The game has nothing for it. The call in the brackets leads on, or write your own: `guide("scripts")` |
| "Nobody has described it by hand" | What it says was read from the code. `read_script` it first, and tell the user that it isn't tried |
| "Made for one place of the original story" | The tags in it belong there. Read it, and write your own like it |
| "its number is fixed" | It gives 100, and they want 25: read it, and write it anew under a name of your own |

## In a talk
A line has room for **one "if"**, which decides who sees it, and **one "do"**, which happens when it is said. A wish with both gets one call for both:
```
write_conversation("mira", [{"text": "Welcome! I am Mira. We haven't met before.", "if": "x0_d2_notmet", "do": "x0_d1_meet"}, {"text": "Good to see you again. Look around!", "do": "x0_d1_stor_open"}])
```
- The game shows the first line whose "if" is met. So lines with an "if" come first, and one without it comes last.
- Two scripts for "do"? The second one goes to the next line.
- What is said only once, or only at the first meeting, needs both: the "do" writes down that it was said. "Needs" names it, as `x0_d1_meet` here.

## On somebody
What creatures do by themselves, fighting too, are scripts at their events. A script that you hang there takes the place of the one that was there.
- **OnSpawn, OnDeath:** the ones that `look_up` names are made for that.
- **OnHeartbeat, OnPerception, OnConversation and the rest:** say what gets lost, or write one that calls both, see `guide("events")`.

## Say it in other words
- **Two or three wishes in one sentence** are answered one by one. More than three: ask again for the rest.
- **Not what you meant?** Say what happens, to whom and when: "a lever opens the nearest door" instead of "lever". The place in the module doesn't matter to it.
- **By its name:** `look_up("what does nw_c2_sitting do?")`. **To read the right one:** `read_script("a torch that burns only at night")` finds it and shows its code.
- **A word of the code:** `look_up("ActionSit", where="game")` shows every script that has it, to learn from.

## When it goes wrong
- **Nothing happens.** The event: does the thing have "Useable" on, for OnUsed? What it needs: is the tag spelled as "Needs" says, capitals too? Does another script hang there now?
- **It happens to everybody, or again and again.** The game's scripts for triggers often don't ask who comes. "But" says so, and "only once" in your question finds those that do.
- **The answer is about something else.** Then the game has no such script, or it is called differently. Don't hang up the nearest one: write it, `guide("scripts")`.
- **The game's scripts belong to their makers.** Call them by name as here. Don't copy them into something that others get.
