<!-- wiki: 🦎 | Peoples with a body of their own | Lizardfolk that players can be: snout, scales, claws and a tail, in all armor of the game | Who lives there -->
# Peoples with a body of their own
`make_rule("a race of lizardfolk: green scales, a long tail, a snout, clawed feet, +2 strength")`. `preview` shows it first. Then `make_person("a lizardfolk ranger with a longbow")` makes somebody of it.

| Body | Called so | What it has |
|---|---|---|
| lizard | lizardfolk, lizard men, reptilians, saurians, "with the body of a lizard", "like lizardfolk" | 4 heads (spikes, horns, a frill, smooth), scales, plates on the belly, hands and feet with claws, a thick tail; men and women |

- **Colors:** the toolset's own fields. Scales take that of the skin, claws, horns and spikes that of the hair, eyes and frill that of the first tattoo: "blue scales, black hair, red eyes".
- **Somebody without a race:** `make_person("a guard in chainmail, with the body of a lizard")`. "with horns", "with a frill", "without a tail" choose. A crown fits above the eyes; hair and beards don't grow on such a head.
- **Armor, weapons, movements:** it has the bones of a human. So all armor fits, also what is made here, it holds everything where a human does, and has all movements of the game.
- **What can't be shown:** boots cover the claws, gloves the hands. A helmet takes the place of the whole head, so no snout looks out of it; one that leaves the face free shows the face of a human in the color of the scales. A closed one is right.
- **Players:** no table of the game can say that a race has a body. The script `rule_passive` gives it to them when they enter, gain a level, rest or come back, as `race_bodies.2da` in the hak says; until then they look like a human.
  Who rides keeps the body for riding. The game can't dye tails: a player gets one in the nearest of 8 colors, somebody made with `make_person` the exact one.
- **Size:** about 9 MB in the hak, of which players download about 3 MB. The answer says it.

## One more body
In the library `bodies`, one entry in `KINDS` of `races.py`: its words, heads, feet, hands, tail, what its hide is like, and the colors it has if nobody says any. A head is a list of cuts from the neck to the snout in `HEADS` of
`beastheads.py`, a foot or a hand a function in `FEET` or `HANDS`. Keep the joints of a human: with longer limbs the armor of the game gapes at knees and elbows.
