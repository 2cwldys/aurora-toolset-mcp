# Update 279: A model that you change in Blender before your yes is shown again

2026-12-25 · follows [update 278](0278-somebody-in-own-armor-who-holds-a-sword-gets-both.md)

## What changed

- **You see the new shape before you say yes.** You look at the preview, change the model in Blender, save it under its old name, and ask again. The agent then calls the same tool with the same words, and that was refused as "step 1 of the preview, which is there already". Now the step is shown again, with what the file holds now. It counts for models, pictures and sounds of your own.
- **The same for the colors of your world.** Shown a stool, then "everything here is of dark oak and black iron": the stool is shown anew in dark oak.
- **People in own armor are made faster in fast mode.** Each piece was drawn from both sides before somebody wore it, and then only the person was shown. Those pictures are not drawn any more.
- **Own armor and all pictures of models are drawn faster.** They look the same to the dot: 119 pictures and 1737 blurs were compared with the old ones. A blur takes half the time now, a picture three quarters.

## What it does for you

You say yes to the shape that is really in the file. And in fast mode two people with a suit, a robe and a cloak of their own are there in 5 seconds instead of 8, measured in the small made-up game of our tests. When they are shown first, it takes nearly as long as before.

## Good to know

- What counts is the file that you name, and others of the same name beside it, such as the .bin and .png of a .gltf. A picture with another name beside a .gltf isn't noticed. Save the model once more after you changed only that.
- Tried on paper. Not tried with Blender or in the real toolset.
- **Local agents** need no new word for it: the same call again is right.
- **Pitfalls** three are written down in [the list](../docs/PITFALLS.md), with their tests.

<!-- together: all three are about what you see before your yes, and how long you wait for it -->

## Commits in it

- A model that you change in Blender before your yes is shown again
- People in own armor are made faster in fast mode: no picture is drawn that nobody sees
- Own armor and all pictures of models are drawn faster, and look the same to the dot
