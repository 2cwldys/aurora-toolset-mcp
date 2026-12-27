<!-- wiki: 🛡️ | Armor of your own | Own shapes, whole sets, in every color of the toolset | Things to find -->
# Armor of your own, and whole sets
`make_thing("spiked black plate with a red skull on the chest")`. Each piece is a new model around the body, for men and women of all races, with an armor class, an icon and dyes. `preview` shows it first.
A game armor in other colors ("black full plate with gold trim") needs no new shape: `make_thing` or `wears` do that alone.

## What a sentence can say
| | |
|---|---|
| Kind (armor class) | plate 8, half plate 7, banded 6, breastplate 5, chain 5, scale 4, hide 3, studded 3, leather 2, padded 1, cloth or a robe 0 |
| Shoulders | round, layered, spiked, leaf, winged, fur, a lion's or other head |
| Sign, "on the chest", "on the left shoulder", "on the belt" | skull, lion, wolf, dragon, eagle, sun, moon, star, cross, tree, leaf, flame, snowflake, crown, sword, hammer, eye, rose, spider |
| More | spikes, studs, engraved, runes ("glowing green runes"), fur, chains, straps, pouches, ridges, "sleeveless" |
| Cloth over it | tabard, surcoat, loincloth, skirt, sash. They go along with the legs |
| Single pieces | "red breeches", "black boots", "brown bracers", "blue sleeves", "gold shoulders" |
| Helmet, always closed | "a great helm with horns", knight, mask; with plume, crest, horns, wings |

- **Only some pieces:** "only new shoulders: layered bronze, a lion's head on the left". The rest is a plain armor of the game.
- **Words not used** are named in the answer: say them another way.

## Colors: the six fields of the toolset
Nothing is painted in. Every part takes one of the six fields of the toolset's own color window, as the game's armor does: the same field and number look the same on both, and pieces of both mix.
| Field | On what | In a sentence |
|---|---|---|
| Metal 1, Metal 2 | plates, chain, scales; edges, signs, rivets | "black plate", "gold trim" |
| Cloth 1, Cloth 2 | tabard, breeches, robes; hems, borders, sash, painted signs | "red cloth", "cloth 2 dark red" |
| Leather 1, Leather 2 | belt, straps, leather armor; gloves, boots, bracers | "brown straps", "black boots" |

- "black plate with gold trim, red cloth, brown straps" sets four fields, the others fit by themselves. The answer names all that show, and says so if two colors want the same field ("silver trim (Metal 2 is gold already)").
- A sign takes Metal 2 or Cloth 2. If those are taken, it shares the field of a color that is near (silver on steel, painted lighter), or takes a free one, so that trim and cloth stay as you said.
- **Another color later is only a number:** `make_thing("swap the trim to silver", name="Spiked Black Plate")`, or `set_properties` with `"Metal 2"`, or the user in the toolset. No model is made again.
- What the user chose in the toolset stays when you change something else.
- Only the light of glowing runes has a color of its own. Tails, wings and heads with horns are different: see their guide.

## Robes and long coats
`make_thing("a long red coat, open in front, with gold trim")`, `"a ragged black robe with wide sleeves and silver runes"`, `"robe-like half plate, dark blue cloth"`. From the belt down it is one cloth that goes along
with the legs in walking, running and fighting, on all bodies. The upper part is made of the pieces above, so shoulders, signs and trims go with it.
| | |
|---|---|
| Cut | robe, gown or wide robe, long coat open in front, coat tails, knee-length |
| Hem and sleeves | ragged, pointed; wide sleeves |

- **Colors:** of cloth Cloth 1, of leather Leather 1, over metal armor always Cloth 1. Border and lining Cloth 2, the fine lines in it Metal 2. Trousers under a cloth coat are Leather 1 unless you name them.
- "a blue robe" alone is one of the game's. No tabard fits over a robe. **Later:** `make_thing("no coat", name="...")`.
- In a wide stride a shin may show beside the cloth, as with the game's robes.

## A cloak of its own cut
`make_thing("a ragged black cloak with a silver skull on the back and a fur collar")`. It hangs on the bones of the game's cloaks, so it swings in walking, running and fighting, on all bodies.
| | |
|---|---|
| Cut | long, short, knee-length, wide, split in two, a half cape over the left or right shoulder |
| Hem | straight, ragged, pointed, round, tapered |
| More | fur collar, high collar, mantle of feathers, hood laid back, border, runes, clasps, lining, any sign "on the back" |

- **Colors:** the cloth is Cloth 1, lining, collar and border Cloth 2, feathers and painted signs Leather 1, fur Leather 2, clasps Metal 1, chain, runes and metal signs Metal 2.
- "a red cloak with gold trim" or "a red hooded cloak" is one of the game's in other colors, which is quicker. "An own green cloak" makes a new one.
- **The toolset draws no cloaks on people,** the game does, and so does `preview`, in motion, too. A cloak hides wings. A tail stays, under the cloth.
- **Later:** `make_thing("no fur, a red lining", name="Ragged Black Cloak")`. On somebody: `make_person("a knight in plate, with a ragged red cloak with a gold dragon on the back")`.

## A set
`make_thing("the Frostguard set: heavy ice blue plate with runes, for a paladin")` makes suit, helmet, boots, gauntlets, belt and ring, and weapon, shield and cloak that fit the trade. All have an icon and
"Frostguard" in their names. They share colors and ornaments.
- **To wear it:** `make_person("a knight in the full Frostguard set")`. "with a flaming axe" behind it replaces only the weapon. Or `wears=[...]` with their codes.
- **One piece later:** `make_thing("a red plume", name="Frostguard Helmet")`. The others stay.
- **All together:** `name="Frostguard"` changes suit, helmet and the small pieces. Weapon, shield and cloak are changed by their own names.

## A whole outfit in one sentence
`make_person("a knight in silver plate with a winged helmet, a blue cloak, clawed gauntlets, boots with spurs, a belt with pouches, a ring with a ruby, an amulet like a sun, a longbow and blue arrows")` fills each place, and
each thing gets a picture of its own. `make_thing` with such a sentence makes the things alone.
| Thing | What a sentence can say of it, beside colors, "gold trim", leather or iron, and runes |
|---|---|
| gauntlets, gloves; boots | claws, spikes, fur; spurs, wings, spikes, fur |
| bracers; belt | a sign; pouches, bottles, chains, a sign on the buckle |
| ring; amulet | a stone, "signet ring with a lion"; a sign, a stone, beads, "on a leather cord" |

- **What others see:** the game has no model for these. Boots are seen as the shins and feet of what somebody wears on the body, gauntlets as its hands, bracers as its forearms, a belt as its belt. So the armor gets the same
  look there, and clothes of the game keep theirs and get only these pieces. Nobody sees a ring or an amulet. The answer says all that: pass it on.
- **Later:** `make_thing("black instead", name="Boots with Spurs")` changes the boots and the feet of the armor. `name="Aldric's outfit"` changes all of it.
- "black boots" or "white gloves" alone need no model: they are pieces of the game in that color. Another shirt later keeps the boots.
- **Made first, given later:** `make_thing("black boots with spurs", name="Boots of the Night")`, then `make_person("the Boots of the Night", name="Tom")` or `wears=["boots_night"]`: his clothes show them, too.
- **What does somebody wear?** `inspect_module("Aldric")`: each place with its thing, what it does, and what is empty. The user sees the same around them on the preview page, each thing with its picture: a click on one shows it alone.

## On somebody
`make_person("a dwarf in spiked black plate with a red skull on the chest and a longsword")`, or for somebody who is there `wears=["armor: spiked black plate"]`. Making it needs a few seconds.
For a shape that no word above has: a model of your own from Blender for any of these places, also for shields and weapons (guide `equipment_models`).
