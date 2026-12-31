<!-- study: feature | 🎬 | Cutscenes | A scene as in a film, from a few sentences: the camera flies and circles, people speak, walk and act, titles come out of the dark, and Esc ends it | cutscenes, make_cutscene | cutscene_throne.webp -->
# Cutscenes

*"When they enter for the first time, a cutscene: the screen fades in, the camera circles the altar, then it looks at the priest, who says 'You are too late.'"* That is the whole script. The camera finds its way, the priest speaks when it has arrived, and his words stand below the picture, as in a film.

![A crypt between two black bars. The camera goes once around a stone altar among coffins and stops before a priest, whose words stand below him with his name in gold above them](../../../../docs/images/cutscene_crypt.webp)

## Say it like this

| You say | What players see |
|---|---|
| "when they enter for the first time: a wide shot of the hall from above" | All of the hall, once for each player |
| "the camera slowly flies from the well to Orla" | A ride over the ground that sets off and comes to rest softly |
| "it circles the altar", "it flies half around the altar" | Once around it, or to its other side |
| "a close-up of Aldric", "from behind", "from 5 meters" | Only him, from where you say |
| "it zooms in on Orla, who weeps" | Nearer and nearer, and *(weeps)* below her |
| "Aldric: 'So you are the ones who slew the dragon?'" | His line, with his name above it. The camera comes near |
| "the guards salute, and the priest walks to the chest" | Both guards at once. The camera goes along with whoever walks away |
| "the words 'Three days later' stand in the middle of the screen" | A title that comes out of nothing and goes again |
| "lightning strikes the altar, a bell tolls, battle music plays" | Light, sounds, music |
| "fade to black" | The end. Nobody said it? Then it comes by itself |

Tell it in the order in which it happens. Each sentence is a moment. How long each one lasts, from which side a face is seen and where there is room for the camera, all of that is worked out, and you can say it if you want it otherwise.

![Four moments of one scene: a throne room from above, a ride along the carpet between fires, the king who speaks from his throne, and the whole throne as he laughs](../../../../docs/images/cutscene_throne.webp)

**Good to know:**
- Any player can end the scene with [Esc], and all are then where the scene would have left them. *"It can't be skipped"* forbids that.
- Meanwhile nobody sees or hurts the players. Afterwards they stand where they stood.
- A scene can begin when somebody enters, comes to the bridge, opens the chest, uses the lever, or when the ogre dies.
- *"Every time"* plays it again and again, *"once for ever"* only once, even after the game was loaded anew.

## The words on the screen

Lines and titles are large, with a soft dark edge, and they come and go. They are drawn from the letters of your own game and lie in a hak, `my_things`, which the answer names when it joins your module. Your players need it like every other hak.

You would rather have no hak? *"In plain letters"* takes the small letters that the game always has, above the heads of those who speak. And *"without black bars"* gives the whole screen to the picture.

![A small village: the camera flies past a guard to the mayor, who says that the well is dry and weeps. Then the camera rises, and the title Three days later stands over the grass](../../../../docs/images/cutscene_village.webp)

## Step by step

1. Have a place with people in it, or ask for all of it in one wish: *"A small village with a mayor named Orla, a guard and a well. If they use the well, a cutscene begins: ..."*
2. Say what starts the scene, and then what happens, one thing after the other. Three to eight moments are a good length.
3. The preview opens. On the right, under **Cutscenes**, stands your scene: press it, and it plays as players will see it, with nothing else on the screen. [Esc] or **End** leads back.
4. Something is too fast, too far away, or from the wrong side? Say that sentence again with *"slowly"*, *"from 3 meters"* or *"from the left"*. The scene is made anew.
5. Say yes, and walk in.

## When it goes wrong

- **It doesn't begin.** It has played already: a place shows its scene once to each player. *"Every time"* changes that.
- **"Not understood: ..."** The answer names the sentence. Say one thing in it, in simpler words. All others are there.
- **"... is nobody who could do that: it is a thing."** Tables don't bow. Say who it is, by the name that stands over them.
- **One doesn't see who speaks.** A pillar or a wall is between them and the camera. *"From the left"* or *"from 3 meters"* helps.
- **It takes too long.** Say *"for 3 seconds"* or *"quickly"* where it drags.

## For agents

- One call for a whole scene: `make_cutscene(area, what)`, with the user's words as they are. The answer lists each moment with its second. Read it, and look whether anything is "Not understood".
- In one sentence with the area it works, too: the words of the scene are no wish for furniture or people. *"A bench for the bride"* in a scene makes no bench: ask for it before.
- Nobody said what happens? Write it: a wide shot, somebody who speaks, a close look at what matters, the end. Then ask.
- "Which cutscenes are there?" lists them, "take the cutscene away" gives back what stood in the event before.
- A line of a talk can start one as well. That and all variables stand in [the guide](../guides/cutscenes.md). Single lines of text belong to [texts on the screen](../../messages/study/screen_texts.md), and what people do all day to [their life](../../life/study/life.md).
