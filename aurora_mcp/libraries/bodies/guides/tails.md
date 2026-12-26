<!-- wiki: 🐉 | Tails, wings and horns | In the colors of skin and hair, with movements of their own | Who lives there -->
# Tails, wings and horns
`make_person("a red skinned tiefling with a long forked tail with a black tip and ram horns")`. No tool of its own is needed: the words stand in the sentence about somebody. `preview` shows them first.

The game's own devil tail is brown on everybody. So a tiefling gets a new one, painted in just the color of its skin, and what sits on it in that of the hair. It moves along when they walk, fight, sit or fall.
| | Forms | Without a color |
|---|---|---|
| Tail | spade, whip, forked, spiked, ridged, scaled, short; cat, fox, wolf | skin; spade, points, spikes and ridge like the hair; fur like the hair |
| Wings | dragon, bat, demon, angel, bird, butterfly | skin; those with feathers and the butterfly's as in the game |
| Horns | ram, straight, swept, bull, stubs, broken | bone |

- **Size and color:** "a long red tail with a black tip", "a small tail", "wings in the color of her hair", "horns in the color of his tattoos", "ebony ram horns".
- **For somebody who is there:** `make_person("give the guard a spiked tail")`, or `make_person("a cat's tail", name="Old Marta")`. Their own things stay as they are.
- **The game's:** "the game's devil tail", "the game's demon wings".
- **Another skin or hair later:** `make_person("green skin", name="Vex")` brings tail, wings and horns in the new color along. `edit_blueprint` and the toolset's own window change only the body and
  its head: on tails and wings the toolset shows none of its dyes, so these are pictures painted in the wearer's colors. A head with horns takes the dyes, if the horns have the color of skin, hair or
  tattoos. With horns of bone or in a color of their own the head is painted, too.
- Horns make a new head in the user's hak (number 200 and up): the face of this person, with horns. Everybody with the same face and horns takes the same head. Only "horned" chooses a head of the game that has horns.
- Under a cloak the tail hangs close to the legs. Dwarves, gnomes and halflings get a smaller one.
- They need the hak in the module, as other new things do. Only people whose body is made of parts can have them, not a wolf or a dragon.
