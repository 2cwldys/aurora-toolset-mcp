<!-- wiki: 🖼️ | Portraits | Everybody has a portrait of their own face | Who lives there -->
# Portraits
Players see a portrait when they talk to somebody or look at them. `make_person` picks the one of the game's that fits best. One that shows somebody as they really look, with their own face, hair, clothes, armor and crown, is painted in about a second:

- For somebody who is there: `portrait("King Aldric")`, `portrait("the guards")`, `portrait("everybody in Royal Hall")`, `portrait("everybody")`.
- For somebody new, in the same sentence: `make_person("an old smith with a white beard, with a portrait of his own")`.
- From a picture of the user's: `portrait("King Aldric", picture="C:/pictures/king.png")`. As much of it as fits is taken, of a high one rather its upper part.

`how` says it otherwise: "closer", "to the waist", "whole body", "without helmet", "without cloak and weapons", "from the front", "looks to the right", "in profile", "on dark red". Without a word they show head and shoulders, look a
little to the side, and get a dark wall behind them in a color that is not one of theirs.

- Of a crowd each gets the picture of their own face, also the placed copies.
- Whoever has one and gets other clothes, hair or a crown later through `make_person` gets a new one by itself.
- Under a closed helmet nobody sees a face: `how="without helmet"` shows it.
- Each is about half a megabyte in the hak that players load. So for a large module ask whether really everybody shall have one, or only those with a name.
- They are drawn from the game's own models, so nobody else's picture is needed. A picture that the user gives must be one that they may use.
