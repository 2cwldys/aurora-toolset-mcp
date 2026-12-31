<!-- wiki: 🎬 | Cutscenes | The camera moves, people speak, walk and act, titles come and go, from a sentence | Who lives there -->
# Cutscenes
**One call:** `make_cutscene` with the user's own words: what starts it, then what happens, one after the other:
```
make_cutscene(area="Old Crypt", what="when they enter for the first time: the camera circles the altar, then it looks at the priest, who says 'You are too late.' He walks to the door. Fade to black.")
```
The answer lists each moment with its second, and names what it did not understand. New ones are shown first: under **Cutscenes** the preview page plays them as players see them. One yes for all.

- **The area first, with all who take part.** Or all in one wish: "a crypt with an altar and a priest. When they enter for the first time, a cutscene: ...".
- **Nobody said what happens?** Write it yourself: three to eight moments, 15 to 30 seconds. A wide shot, somebody who speaks, a close look at what matters, fade out. Then ask whether they like it.
- **No scene for what needs none:** one line on the screen is `screen_text`, somebody who calls out is `make_person`, a talk is `write_conversation`.

## What can be said
- **When:** "when they enter", "when they come to the bridge", "when they open the chest", "use the lever", "when the ogre dies", "when they leave". "For the first time", "every time", "once for ever". Said nothing: a talk or a script starts it, see below.
- **Camera:** "looks at", "circles", "flies from the well to Marta", "zooms in on", "zooms out", "rises over the village", "sinks down to", "follows the guard". "A wide shot of the hall", "a close-up of the king". "It" and "he" are whoever was named last.
- **How:** "from above", "from behind", "from the left", "from 5 meters", "slowly", "quickly", "half around", "for 6 seconds". Said nothing: as long as it takes, and people are seen from the front.
- **Speaking:** `who says "..."`, `Aldric: "..."`. The line waits until the camera is there and stays as long as one reads. The camera comes nearer to whoever speaks.
- **Doing:** walks or runs to somebody or something, turns to, bows, kneels, prays, laughs, cheers, salutes, waves, mocks, pleads, drinks, reads, casts a spell, looks around, falls, trembles, bends down, sits down, dances, yawns, shakes the head. "The guards salute" are all guards, "everybody cheers" all who are there. For weeps, sighs, nods, smiles, frowns, whistles, applauds the game has no movement: it stands on the screen as *(weeps)*, with the nearest movement.
- **Titles:** "the words 'The Dead King' appear in the middle of the screen", "at the top", "in gold". `\n` begins a new line.
- **Light, sound, effects:** "fade to black", "fades in", "lightning strikes", "the ground shakes", "smoke rises", "holy light falls on the altar", "a bell rings", "thunder", "a wolf howls", "battle music plays", "the music stops".
- **Name:** "a cutscene named 'The dead king': ...". Said again under the same name, or with the same beginning, it is made anew.

## The look of a film
Black bars above and below, lines above the lower bar with the speaker's name over them in gold, titles that come out of nothing and go again. "Without bars" leaves the bars away. "In plain letters" takes the game's own small ones over their heads and needs no hak.
The large letters lie in the hak `my_things`, drawn from the letters of the user's own game: the answer says when that hak comes to the module. Players need it as every other hak.

## Change it
"which cutscenes are there?" lists them. Say a scene again to change it. "take the cutscene away", "remove the cutscene 'The dead king'": what stood in those events before is there again.

## What it makes
The script `au_scene` in the event that starts it and in OnCutsceneAbort of the module, a number `AU_ACTOR` on whoever takes part, and variables of the area, which can be changed by hand in the toolset. What stood in an event before runs first (`AU_SCENE_NEXT_ENTER` and so on).

| Variable | Example |
|---|---|
| AU_SCENE_1 | `name=The dead king \| when=enter \| often=once \| lasts=24 \| many=7 \| bars=1 \| id=...` |
| AU_SCENE_1_1 | `do=shot \| from=0 \| for=6 \| at=12.5,30,0 \| high=1.4 \| way=90 \| far=8 \| pitch=70 \| to_way=450` |
| AU_SCENE_1_2 | `do=says \| from=6 \| for=3.5 \| who=2 \| name=The priest \| text=You are too late.` |

All fields stand at the top of `au_scene.nss`. [Esc] ends a scene for whoever presses it, and all are then where the scene would have left them; "it can't be skipped" forbids that. Meanwhile nobody sees or hurts the players.

**In a talk:** once the module has `au_scene`, a line of `write_conversation` starts a scene with `"do": "au_scene", "do_values": {"AU_SCENE": "The dead king"}`: its name or its number.

## When it goes wrong
- **"... is nobody who could do that":** it is a thing, or nobody of that name stands there. Make them first, or use the name that the answer lists.
- **"Not understood: ...":** say that piece in simpler words, one thing in each sentence. The rest is made.
- **Somebody walks through a table:** say where they go to instead of how far: "walks to the door".
- **A door or a wall hides who speaks:** name the side: "from the left", "from 3 meters".
