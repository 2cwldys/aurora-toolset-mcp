<!-- wiki: 🐲 | New monsters | A new body, colors, movements and sounds on the bones of one of the game | Who lives there -->
# Monsters, animals and people of your own
How to model in Blender, export and preview: guide `models`.

## Sheep, goats, pigs, cats, pigeons, camels, scorpions, frogs and octopuses are ready
The game has none. `make_monster(hak, code="sheep", name="Sheep")` without model and moves_like makes one with bones, body and movements of its own. The name says how it looks:
"Black Sheep", "Ram", "Lamb", "Billy Goat", "Black Pig", "Piglet", "Black Cat", "Ginger Cat", "Kitten", "White Dove", "Camel", "Pack Camel" with bags and a carpet, "Giant Scorpion", "Black Scorpion", "Green Frog", "Toad", "Giant Frog", "Octopus", "Giant Octopus", "Kraken". A camel lies down and chews. A scorpion fights: 1.5 m long, "Huge Scorpion" nearly twice that. A frog hops and is as small as one, "Giant Frog" is 1.2 m long. An octopus is 2.6 m wide with its arms and lashes with two of them, a kraken three times as large: put it into shallow water, it looks out of it. You need no call of your own for them: "six sheep graze on the hill" and "a black cat sits by the fire" in make_person make them along with it. With moves_like or model it is one on the bones of a donor, as below.

## A new body
1. Choose a creature of the game with a similar build, the donor: its bones and movements become those of the new one. Two legs and long arms: Troll, Ogre,
   Golem_Stone, Umberhulk. Four legs: Wolf, Bear_Dire, Boar. More: Spider_Giant, Dragon_Red, Bat.
   Without `moves_like` the nearest one is taken from its name, "Frost Wolf" from the wolf, and the answer says which.
2. `model_for_blender("Troll")` writes it with its bones. Import it: base_... is its body, the empties bone_... are where each bone begins.
3. Model the new one around it: same pose, same height, shoulders, elbows, hips and knees in the same places. Everything else is free: horns, a
   belly, fur, armor. Leave base_ and bone_ in the file or not, they are ignored.
4. `make_monster(hak, code, name, model, moves_like="Troll")`. No rigging is needed.
- **Soft bodies** are one closed skin: it bends as the creature's own skin does. A way that works: metaballs along the bones, made one mesh, then Decimate
  to 1000 to 2000 triangles. Give elbows and knees some rings of corners. Keep legs apart, else they stick together.
- **Hard pieces** (rock, bone, armor plates, horns, eyes, teeth): name the object after the bone it moves with: `face_g horns`, `torso_g shell`. It
  moves only with that bone. A golem is best made of such pieces, one for each base_ object.
- Materials with an emission shine: eyes, crystals, runes.
- `size` makes it larger or smaller with all its movements. So one model gives a whelp and a giant: two codes.
- The blueprint has the abilities, attacks and scripts of the creature. Change them with edit_blueprint, then verify_creature.
- The portrait shows the head: the bones with head, face, jaw, skull or neck in their names.
- Look at it beside the original, from the front. How it walks and fights only shows in the game: ask the user to look.
- Not possible yet: creatures that change their clothes. People who wear armor get a new armor instead (guide `models`).

## A creature of the game, repainted
Leave out `model`: then it is the donor's own body. `textures={"all": "#5a9ad0"}` gives it a color and keeps light and dark; `{"c_troll": "ice.png"}` puts
another picture in place of one. The answer lists its pictures. To paint on the old one: `model_for_blender` has it inside. Its flames and lights are left out.

## Movements of its own
**Study first:** `study_movements("Troll")` lists all, `study_movements("Troll", ["attack"])` tells one in full. What makes a movement good, in the game's own:
- It begins against its direction, then goes: a blow winds up for a third of its time, hits in the middle, and swings out.
- The body leads, the limbs follow a moment later: pelvis, torso, upper arm, forearm, hand. Not all at the same time.
- Weight: heavy ones are slow, bend more, and the hip sinks before a blow. Small ones are quick with small angles.
- One foot is always on the ground, except in a run. An idle breathes: 2 to 8 degrees in the torso, less in the head, arms a little later.
- In a walk the feet push back as far as WALKDIST in appearance.2da says. It is measured and set for you.
- CHECK lines in the answer name what sinks, floats or jerks, a joint that snaps out and back or trembles, a knee that bends the wrong way, a loop that doesn't close, and a blow that stands still
  in the middle. `study_movements("your_monster", ["walk"])` says the same of a creature that is there already. Correct it and make it again, with the same code: its body is new, and its level, talk, scripts and portrait stay.

All movements come from the donor. Only what you name becomes new: idle, walk, run, attack, bite, reach, ready, hurt, taunt, dodge, parry, knocked down, dying,
dead, spasm, cast, conjure, talk, or a name of the game such as ca1stab.
- **Quickest, the donor's changed:** `movements={"idle": {"seconds": 4, "bones": {"torso_g": [[0,0,0,0], [2,20,0,0], [4,0,0,0]], "neck_g": [0,0,25]}}}`. A row is
  time and degrees: nodding forward, leaning to its right, turning to its left. One row [x, y, z] holds for all the time. "lift": rows of time and meters
  move the whole body. "alone": true starts from the standing pose without the donor's movement.
- **In Blender:** `model_for_blender` has the bones as empties inside one another. Rotate the empties bone_..., one action for each movement, each pushed to
  an NLA track with the name of the movement: "walk", "taunt". Export with animations, mode NLA_TRACKS, and give it as `movements_file`. What has no keys
  does what it does in the donor's movement.
- The answer shows each new movement as a row of pictures. Look at it: feet on the ground, no arm through the belly, a blow that hits in the middle.
- **Compatible, or nothing is made:** the same bones as the donor, the same moment of the blow and the steps, loops that close, and every movement of the
  donor still there. Only idle, taunt and spasm may have another length; the game times the others.
- `seconds` for a calm idle: 3 to 6. Small angles (5 to 15) look alive, large ones like a puppet.

## Sounds of its own
`sounds={"attack": ["a.wav", "growl"], "hurt": "grunt", "death": "moan", "battlecry": "roar"}`. Also near death, select, hello, taunt. What is missing comes from
the donor; `"like": "Wolf"` takes another creature's. Voices made here: growl, roar, grunt, screech, hiss, moan, squeal, rumble (stone), chitter (insects).
They are deeper for a larger size, and different for each monster. You can't hear them: `find_sounds` lets the user listen, also to free ones from the internet, and its numbers go in
here, `{"attack": [14, "growl"]}`. Files: .wav or .mp3, 0.3 to 3 s, one channel is best, and only what the user may use.
