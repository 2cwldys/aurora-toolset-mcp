# Update 576: A voice of one's own stays, and words are put right exactly

2026-12-28 · follows [update 575](0575-the-slider-window-always-shows-the-face.md)

## What changed

- **Whoever has a voice set of their own keeps it** when their people get one: *"the race of dwarves: deep and slow"* gives it to all dwarves but Marta, who has hers. The answer names her, and how she gets the voice of her people, too, if you want that.
- **A capital letter can be put right:** *"tavern: Tavern"* changes the texts. Before, the word was only noted as right.
- **Several words at once don't get in each other's way:** *"tavren is tavern, tavern is inn"* makes a tavern of the one and an inn of the other.
- **A battle cry may stand in the round quotes of a phone,** also with a ; in it.

## What it does for you

What you say is done as you said it, and what makes no sense is refused with the reason, instead of ending up in the texts of your module.

## Good to know

- Only a word can be the right one. To take a word out, change that text itself.
- A line for a voice that says nothing, such as `hello: ""`, is refused, too. Leave it out, and they say one of ours.
- **Local agents** `set_properties(what="spelling", values={"Tavren": "Tavern", "Zvim": true})`: a word, or `true` without quotes for one that is right as it is. `false`, numbers and an empty text are refused, and then nothing is changed
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "People and their things": "false" stood in the texts of a module, two words both became the second one, a line was parted at its ";", and somebody lost the voice that was made for them
- **Wiki** none: mended faults, and the pages tell it as it works now

## Commits in it

- A voice of one's own stays when the race gets one, and only words are put right by the speller
