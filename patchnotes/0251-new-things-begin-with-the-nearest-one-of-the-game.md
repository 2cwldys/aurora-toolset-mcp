# Update 251: New things begin with the nearest one of the game

2026-12-25 · follows [update 250](0250-your-own-models-from-blender-step-by-step.md)

## What changed

- **`sculpt` needs fewer words:** *"Black Iron Chest"* with *"add an x lattice on top of the lid, rusty iron"* takes the game's chest, makes it of black iron, lays the lattice over its arched lid and lets it open. One call instead of seven steps.
- **The original is a start, not a rule.** It gives size, pieces and thickness. What you ask for decides the shape.
- **What is added fits the side it lies on,** also if you say neither its size nor its place.
- **It looks at its own work before you see it:** a piece whose place you didn't name goes on top if it would be hidden inside, and what lost its feet is set down on the ground. Two bodies in the same place are named.
- **`begin="?"`** shows the three nearest things of the game with their measures and one picture.
- **New monsters find the creature they move like:** "Frost Wolf" takes the wolf's bones, "Goblin King" the goblin's. A creature you name always wins.
- **New tilesets** are told beside the game's nearest one: height and thickness of its walls, triangles of a usual tile.
- **Armor and weapons from your own model** are compared with the game's. You are asked when a longsword is 3 m long, and it stays as you made it.
- **Creatures as an example** are whole and stand as they rest in the game: the wolf has its paws, and the dragon no longer lies on its belly.
- **Pictures of models:** a stone statue shows its shape and no longer noise, and what glows has a halo.

## What it does for you

Things of your own look as if they belonged to the game, in size and in build, also when a small model makes them.

## Good to know

- The program reads the models from your own game when they are needed and keeps only their measures, on your computer.
- A changed model of the game belongs to its makers: use it in your own module, don't give it on as your work.
- **Local agents** gain the most: they say what is special, and the program does the rest.
- **Pitfalls** more lines in [the list](../docs/PITFALLS.md): what changing the game's own models showed, grain in pictures, the shafts of a wagon, and sizes of rooms and armor.

<!-- together: the engine knows the game's own models, and each library that makes something begins with them -->

## Commits in it

- Engine: the game's own models as a reference: which come nearest to a wish, how large they are and of what pieces
- Engine: of the game's things that are equally near to a wish the plainest comes first
- Sculpting begins by itself with the nearest thing of the game, and you only say what shall be different
- Engine: pictures of models show the shape of a stone statue instead of its grain, and a lamp glows
- Engine: finds the creature of the game that is nearest to a wish such as Frost Wolf
- A new monster finds the creature it moves like by itself, from its name
- Engine: says how high and thick the walls of a tileset are and how many triangles its tiles have
- A new tileset is told beside the nearest one of the game: height and thickness of walls, triangles
- Engine: armor from your own model is compared with the game's pieces, and far larger or smaller ones are asked about
- After sculpting the agent goes on to the area by itself, and the shafts of a wagon can be laid down
- Engine: a weapon from your own model is asked about when it is far longer or shorter than the game's
- The shafts of a wagon stay fixed to it when they are laid down
- Engine: icons that take the colors of an armor show only the dyes that it wears
- The same wish for a sculpture on another day begins anew, and a missing lid is named with the step that adds it
- A sculpture begins with the game's own model by itself, also when its first step builds a body
- What is added to a sculpture fits the side it lies on, also when nobody said its size or its place
- A sculpture looks at itself before it is shown: it mends what is hidden or hangs, and names bodies in one another
- Engine: the book of the game's models has whole creatures, standing as they rest in the game
