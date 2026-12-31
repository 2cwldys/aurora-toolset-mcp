<!-- study: feature | 👁️ | See it first | Walk through everything before it is made, change it, and only then say yes | preview, make_it, save_preview, clear_previews, look_at_tags, mobile_mode | oak_wish.webp -->
# See it first

You ask for something, and a page opens in your browser. It shows that thing as the game would show it: its textures, the light of the room, flames that move, people who sit, drink and play. Fly through it, walk up to somebody, pin a flag on a chair and write "another one here".

**Nothing of it is made yet.** Your module, your haks and the toolset are not touched until you say yes. If you say no, nothing has to be cleaned up.

This page tells what you see there, what you can say, and what to do when something is not as you meant it.

## What you see

The picture above is the page itself, with a tavern that somebody asked for in one sentence.

| Where | What it is |
|---|---|
| **Top left** | *Everything* opens a list of all that your module has. Below it stands what you look at: "Preview 1: nothing is made yet", "Made in `oak_agent.mod`" or "Live from `oak_agent.mod`" |
| **Right, above** | *What you asked for.* Each thing from your own words, with a tick if it was found in the files. A `!` says what is missing, a `?` is something that only your own eyes can judge |
| **Around a person** | *What they wear.* Each thing with its picture and its name, empty places in gray. A click shows it alone, and at the right stands what it does; an empty place says what you could ask for. In a small window they lie at the right, as in the game's own inventory |
| **Right, below** | *What it is.* The size and tileset of an area; race, class, clothes and portrait of a person; what an item can do |
| **Bottom** | The light, somebody beside it for size, turning, its bare shape, back to the start, following what is new, and tags |
| **The line below** | Write what should be different and press *Send*, or press *Make it* |

<div align="center">

<img src="../../docs/images/oak_barkeep.webp" alt="Behind the bar of a tavern stands a barkeep with red hair in a brown dress, in a light that marks her as new; on the bar are candles, a bottle and mugs, and in front of it stools" width="100%">

<sub>Whatever is new stands in a light for a few seconds, and one line names it: "New: Marta".</sub>

</div>

**Mouse:** drag with the left button to look around, with the right one to move, and turn the wheel to come closer to what is under the pointer.

**Movements:** whoever stands there alone can show all that they can do. Click *Walks* or *Falls*, pause it, drag the slider to a moment, or press *¼* for slow motion. If a model that you brought along moves in a way that everybody would see is wrong, that movement has an orange dot. Click it, and one sentence tells what it is. Click the sentence, and it stands still at that very moment. The game's own models have no dots, for nobody can mend them.

<div align="center">

<img src="../../docs/images/preview_movement.webp" alt="A sheep whose neck is twisted to one side; in the list of its movements Walks has an orange dot, and below stands: neck snaps 62 degrees and back at 0.50 s. One key there is wrong: take it out" width="100%">

<sub>A sheep of our own with one wrong key in its walk, put there on purpose. The click on the sentence stopped it where the neck is twisted.</sub>

</div>

**By night** an area under the open sky gets a little moonlight when you look at it from above, so that you can see what you say yes to. Fly down into it, or take the torch, and it is as dark as in the game.

**Keys:** `/` opens the list, `1` to `4` are the lights, `G` sets tags, `F` follows, `T` turns, `P` puts a person beside it, `W` shows the shape, `B` compares with how it was, `R` goes back to the start, and the space bar pauses a movement.

## Say it like this

You never have to ask for a preview. Whatever is new is shown first.

| You say | What happens |
|---|---|
| "Make a tavern with a barkeep and two dwarves" | The room appears, then the people, one after the other. All of it is **one** preview with **one** question at the end |
| "Marta should be older, and in green" | Only she changes. The version before stays in the corner, to compare |
| "Forget the hat", or *Leave out* in the list | That is no longer missing, and nobody brings it up again |
| "Take the ranger out again" | That step is gone, and all others stay |
| "Yes, make it like that", or the button *Make it* | Exactly what you saw is made, in the agent's copy of your module |
| "Forget it" | All of it is gone. Nothing was made, so nothing is left |
| "Show me the troll and the ogre side by side" | Also what the game or your module has already can be looked at |
| "Let me hear her voice first" | Voices, sounds and music come with a page where you play each one before your yes. A person who stands in the hall already gets the new voice only then |
| "Show me preview 2 again" | Earlier ones are kept, also from yesterday |

## Step by step

A whole example, from the first sentence to the yes.

1. **One sentence.** *"Make a cosy tavern called The Gilded Oak, with a barkeep in a brown dress, a bard with a green hat, two dwarves who drink at a table and a fire in the hearth."*
2. **The room is there after two or three seconds,** with a bar, a hearth, round tables, candles and torches. Then come Marta behind the bar, Finn who plays by the fire, and the dwarves.
3. **The list on the right says "8 of 10".** The green hat is missing: *Finn: wears none*. The fire has a question mark, for nobody but you can say whether it is cosy.
4. **You walk around.** The room looks a little bare in one corner. You press *Tag*, click the floor there and write: *a guard, looking at the door*.
5. **You say:** *"Do what my tag says, and forget the hat."* The guard comes, and the page shows the light around him.
6. **You press *Make it*.** The agent makes what you saw in `NAME_agent.mod`, and the page says so. Your own module is still as it was: that is a question of its own, after you have played the copy.

## Tags: point at what you mean

<div align="center">
<img src="../../docs/images/tags.jpg" alt="A hall on the preview page with four numbered flags: on the floor, on a bench, on a banner and on a wall" width="100%">
</div>

Press *Tag* and click a wall, a chair, a monster's arm or a spot on the ground. A flag with a number stays there, and you can write a few words on it. Then say *"put a statue at my 3rd tag"*, *"make tag 2 darker"* or *"do what my tags say"*. The flags stay when you look at the next version, and move along with what they are on.

## Everything in your module

<div align="center">
<img src="../../docs/images/oak_everything.webp" alt="The list Everything beside the tavern: a search, and tabs for areas, people, items, conversations, quests, scripts, shops, encounters, sounds, spells, races, tables and previews" width="100%">
</div>

*Everything*, or the key `/`, opens a list of all that is in the open module. One click shows it. That asks no agent and costs nothing, and it works while the agent builds something else. What was made last stands first, and the search goes through all tabs at once.

What is read has a page of text: a conversation is a tree with who speaks, a script shows where it hangs, a quest who writes each entry, and a shop its wares.

<div align="center">
<img src="../../docs/images/oak_talk.webp" alt="The conversation of Marta as a tree: she greets, the player has three answers, and below each stands what she says then" width="100%">
</div>

## Watch it being built

Leave the page open while the agent works. Whenever something was saved, it shows the area as it is now, and the camera goes to what is new. As soon as you turn the view yourself, it stays where you leave it.

<div align="center">
<img src="../../docs/images/live.gif" alt="The preview page while something is built: a nobleman and two guards appear in a king's dining hall, each in a light, and the camera turns towards them" width="100%">
</div>

## On your phone

Say *"I'm on my phone"*. Then no page opens at your PC. You get a picture after each change, and *"show me"* makes a page for the phone: turn the thing with a finger, tap its number to see what it is, and set tags there, too. It lasts until you say *"I'm back"*.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| No page opens | A game or a film fills your screen, so nothing may jump in front of it | The agent tells you the address of the page. Open it when you like |
| Something was made, and you never saw it | You said "quickly" or "fast mode"; or `preview: off` stands in `settings.txt`; or it was up to three things that the game has, such as a barrel | Say *"from now on show me everything first"*. How to go back: [Stay in control](control.md) |
| "8 of 10", but all is there | What nobody can check counts as not there. And a word may mean something else than you meant | Press *Leave out*, or say it with other words |
| Trees and stones stand elsewhere in the toolset | On empty ground the toolset deals them anew when the area is built | Ground, roads, houses, people and all that was placed are as you saw them |
| "LEFT OUT: step 4" after your yes | The toolset refused that step, and there was no other way | The agent says why. Ask for it once more in other words |
| A movement has an orange dot | A joint snaps out and back, trembles or turns the wrong way, or a loop doesn't close | Click the movement and read the sentence below. Say it to your agent, or mend that key in Blender |
| "Your agent is not there any more" | The talk was closed, or the program of the agent | What you see stays. Start a new talk and say *"show me preview 3 again"* |

## Small things

- [Our own toolset](toolset.md) is open? Then the page appears in there, over the area, with everything on it. Close that window, and it opens in the browser again.
- **Search** opens this wiki in the same window. Beside a wish in it stands *Say this*, beside a call *Ask for this*: both go into the box at the bottom, and you send them to your agent.
- *Don't open the browser* keeps only the address, *no preview page* takes page and question away for good. Both stand in `settings.txt` beside `setup.cmd`, and can be taken back there.
- Earlier versions wait in the corner. Click one to look at it again, and say so if you like it better.
- `Person` puts somebody of your size beside a thing. That is the quickest way to see that a door is too low.
- A preview is kept with its steps. If you say yes to it tomorrow, it is made tomorrow.

## For agents

The tools show what is new by themselves, so you call `preview` only for what else you want to see. The order that works:

1. **Go on with the whole wish as if it was there.** Each step joins the same preview. `preview`, `area_map`, `review_area` and the verify tools see the module as it will be.
2. **Give the user's words once,** so that they get their list, and you hear what is still missing:

```python
review_area(area="The Gilded Oak", wish="Make a cosy tavern called The Gilded Oak, with a barkeep in a brown dress, a bard with a green hat, two dwarves who drink at a table and a fire in the hearth")
```

3. **Look yourself** before you ask. This shows you the finished scene from where a player comes in, and opens no page for the user:

```python
preview(area="The Gilded Oak > way in")
```

4. **Ask once,** for all of it. Not after each step.
5. **After the yes:** their own words, never yours. The button on the page counts by itself.

```python
make_it(1, user_said="Yes, make it like that. Forget the hat.")
```

More of it:

```python
preview(number=1, drop="5")                       # takes step 5 out again, "2-4" or "all" work as well
preview(what="a troll\nan ogre")                  # two side by side
look_at_tags()                                    # what the user pinned, with meters, room and picture
look_at_tags(number=3)
save_preview(name="Gilded Oak, first try")
```

**Mistakes that were made here:** asking after every single step; writing "the user agrees" where the user has said nothing; calling the finished thing made while the answer still begins with `SHOWN ONLY`; and building past the preview with clicks in the toolset, because that seemed quicker. The user sees all of that, and is right to stop you.

**A local agent** does the same with the same calls. It hears after each step what is still missing from the wish and which call comes next: follow that line, it is made from the files and not from a guess.
