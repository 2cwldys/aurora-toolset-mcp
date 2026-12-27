<!-- wiki: ⚒️ | Equipment from Blender | A helmet, boots, a cloak, a shield or a sword of your own model, on every body | Things to find -->
# Equipment that you model yourself
For a shape that no sentence gives. `make_thing` makes much of it without Blender (guide `armor`), so try that first. Here the server gives you the place on the body, and takes care of all that comes after the shape: the bone,
the bodies of all peoples, men and women, the icon, the dyes, the hak and the blueprint.

## The way
1. `model_for_blender("a start for new boots")`, or `model_for_blender("the helmet of Sir Aldric")` for what somebody wears. The answer names the file, its objects, the limits, the materials, and the call that brings it back.
2. In Blender: import the file, model, export **all of it** as one `.glb` into the same folder. Its name is one word: `night_boots.glb`.
3. `make_thing("boots from night_boots.glb", name="Boots of the Night")` shows it, and makes it after the user's yes. Or at once on somebody: `make_person("Mira: a ranger with boots from night_boots.glb")`.
4. Look at the picture, and read LOOK: what is open, where the body shows through, what is too heavy. Mend it in Blender, export it again, and say the same call.

Later changes need no Blender: `make_thing("red instead", name="Boots of the Night")`.

## What there is
| Say | What comes back | Good to know |
|---|---|---|
| a helmet | closed around the whole head | An open one is refused. Behind a slit goes a dark plate |
| shoulders, a torso | a piece of the armor: "steel plate with a torso from lion.glb" | the rest of the suit comes from the words before it |
| boots, gloves, bracers, a belt | the item, and the pieces of the suit that one sees | one side is enough, the other is its mirror |
| a cloak | the item, and the cloth that moves with the body | one sheet around the shoulders, with room for the legs |
| black scale armor | all pieces at once | what goes over a joint is cut there |
| a small, large or tower shield | the outside to the front | what holds it goes back to the arm |
| a war hammer, a longsword, a staff | the thing in the hand, upright | the hand holds it at 0, 0, 0 |

A ring and an amulet have no model in the game, only an icon: `make_thing` makes that from words.

## What somebody holds
A fist of the game is one solid piece. What is thicker than the room in the smallest of them, just under 3 cm, shows on both sides of the fingers. So between z -0.05 and 0.05 a shaft with all that is wound around it is
under 3 cm thick; above and below the hand it may get thicker. A shaft that comes thicker is made thinner, and the answer says so. One that is a single piece with the head can't be: then you get a LOOK.
Look at it from close up, from the front and from behind.

## Colors
- **What one wears:** materials that are called `metal1`, `metal2`, `cloth1`, `cloth2`, `leather1`, `leather2` take these colors of the wearer. A word more gives a surface: `metal2 scales`, `leather1 fur`, `cloth1 feathers`.
  What the model leaves open shows the cloth under it, in a color that the model doesn't use.
- **Shields and weapons** have no dyes in the game. Call each material what it is: `dark iron`, `polished steel`, `bronze`, `old oak`, `dark red leather`, `ruby`. So a guard of gold and a pommel of silver are two
  materials. `glowing blue light` shines at night. A material with a picture keeps its picture.
- `as_before_...` is the picture that the thing has now. Leave that name, and it stays.

## The calls in Blender
With the server `blender` (rust-blender-mcp), tried:

```text
file(action="import", path="START.glb")
exec(...)                       the modeling. Objects body_, bone_, limit_ and color_ only help, and are left out by themselves
look(...)                       after each step, from the front and from behind
file(action="export", path=".../for_blender/night_boots.glb", options={"export_apply": True})
```

Or in Blender itself: File, Import, glTF, and File, Export, glTF with "Apply Modifiers". baku and every other program that reads and writes `.glb` in meters should do as well, but they were not tried.

## Rules
- Gloves: the game moves no fingers. A hand that comes open, and claws that hang down from a fist, are closed around the grip by themselves, and the answer says so. What shall stay straight is called `blade` or `spike`.
  Give each claw an object of its own, or at least no edge with the fist: one solid piece stays as it is, with a LOOK.
- 1 is 1 meter, z is up, people look to -y. Model it where the start has it: from there it is hung on its bone.
- Up to 1500 triangles for each piece, a cloak somewhat more. Small things are painted, not modeled.
- The game's own models belong to its makers: a start is there to compare and to change what somebody in this module wears. Build your shape new, and take no model from elsewhere without its licence.
