# Update 671: A palisade, a cart full of hay, an awning, and who sits at the organ

2026-12-30 · follows [update 670](0670-statues-of-knights-kings-queens-angels-and-lions.md)

## What changed

- **A palisade** of pointed logs, 2.8 m high. It goes around a garden or a camp and leaves a gap to come in.
- **What lies in it stays in it:** *"a cart full of hay"*, *"two barrels of cider"*, *"a sack of flour"* are one thing each. In a long wish they were a cart and a heap of hay, or a barrel and a word that nobody knew.
- **A sunshade** of palm leaves and **an awning** of cloth, plain or striped. One stands and sits below them.
- **An organ, a piano and a tall clock go to a wall** and look into the room. *"An old man plays the organ"* seats him on its bench, at the keys.
- **A thing stands where the wish says:** *"an organ stands beside the altar"*, *"the market cross stands in the middle"*.

## What it does for you

Say *"A farmyard with a well. A cart full of hay stands beside the well, and two barrels of cider stand in the corner."*

## Good to know

- The game has no sound of an organ or a piano. Choose the music of the area for it.
- **Local agents** one `make_thing` for a thing with what is in it and where it stands: `make_thing(what="a cart full of hay beside the well", area=...)`. All 168 shapes stand in `guide("things")`
- **Pitfalls** ["A cart with hay" was a cart and a heap of hay beside it](../docs/PITFALLS.md), and more about carts, awnings and organs
- **Wiki** feature: [Your own things](../aurora_mcp/libraries/things/study/own_things.md)

## Commits in it

- An organ stands at the wall, and who plays it sits at the keys
- A palisade of pointed logs, a cart with hay, and a barrel of beer
- An organ, a piano, a market cross and a palisade are heard anywhere in a wish
- A sunshade of palm leaves and an awning of cloth
- The page about own things shows a palisade, a sunshade and who plays the organ
- What lies in a cart stays in it, and a thing stands where the wish says

<!-- together: the same things are made by things, set up by rooms and used by people -->
