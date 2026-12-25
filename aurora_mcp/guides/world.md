# The user's world: its palette
A module belongs to one world. What its user says about the whole of it is kept in the module's palette, and the tools take from it what a wish leaves open. So the tenth house still
belongs to the first, in this talk and in every later one. `open_module` tells what is known.

## Keep it, in their words
`world(says="...")` whenever they say something that counts for more than one thing. All of it in one sentence is fine: "a cold northern kingdom, guards wear black, no elves" becomes three lines.

| Part | Such as | What it decides |
|---|---|---|
| kind | "a cold northern kingdom", "pirates of the southern sea" | the tileset of new areas, how things are meant |
| areas | "large areas with winding roads", "deep pine forests" | size, ground |
| light | "always dusk and fog", "inside: warm candle light" | light and weather, outside and inside apart |
| looks | "dark oak, black iron, grey stone, deep red banners" | furniture, and what things are made of |
| people | "guards wear black and silver", "villagers are halflings", "nobles speak old-fashioned" | clothes, arms, race, looks, talk |
| monsters | "bandits on the roads, undead below the castle" | who is hostile |
| level | "for levels 3 to 6", "little magic" | how strong, what can be found |
| never | "no elves", "no bright colors" | a tool says so if a wish has it |

The part is found from the words; "looks: ..." says it outright. A new line about the same thing takes the place of the old one. "forget the guards", "forget everything" takes lines away.
`region="harbor"` counts only in areas with that word in their name, and comes before what counts everywhere.

- Never put a wish for ONE thing here ("make a guard in red"): that is what the other tools are for.
- Never invent lines. What you only guess, ask or leave out.
- They may change the file by hand. `world()` tells what stands there, and where the file is.

## At the beginning of something new
If nothing is known yet and they want more than one single thing, ask once, in one message: what kind of world is it, how shall it look, who lives there, what never belongs into it? Go on
with what they answer, and don't ask again. If they just want to begin, begin.

## While you work
- What a wish says itself always counts more than the palette. Don't repeat the palette in your calls: the tools read it themselves, and say in their answer what they took from it.
- What tools can't take by themselves is yours: names, talk, stories, which people belong into a scene, which monsters. Read the lines and stay with them.
- A NOTE says that something in the wish never belongs into this world. Did they ask for just that, just now? Then it is right. Otherwise change it.
- One palette doesn't mean one house ten times. Keep materials, colors and people, and vary plans, furniture, sizes, and what the people do.
- "It shall look like the harbor" or "in the style of the king's hall": look at that area first (`area_map`, `preview`), then keep in one line what makes its look.
