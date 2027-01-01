# Update 742: Weddings, funerals and a bathhouse

2027-01-01 · follows [update 741](0741-herds-hangings-and-bees.md)

## What changed

- **An occasion in one word.** *"A wedding in a cathedral"* brings a bride and a groom before the altar, a priest, eight guests in the pews and flowers. The same goes for a funeral, a feast, a trial, a masked ball, a coronation and a mass. Whoever you tell of yourself comes only once.
- **A bathhouse.** It has a bathing hall and a changing room. A pool goes into the hall, and *"two merchants soak in the water"* sit in it up to the chest.
- **Somebody unseen.** *"Something growls in the dark behind the boulder"* is heard now and then, and nobody is made for it.
- **Mines.** *"A mine with rails"* has them in its tunnels, and miners hack at the rock wall and no longer at the air in the middle.
- **Before the altar.** A coffin or a chest *"before the altar"* stands in front of it. It used to end up in a corner.
- **Small scenes:** a ghost drifts between the graves, an apprentice mops up a puddle, a cat plays with a ball of wool, a wizard sleeps over his books, a servant brings towels.
- **32 more words for people,** among them rival, moneylender, rat catcher, missionary, cartographer and gunsmith.

## What it does for you

Short wishes come out as whole scenes, also with a local agent alone.

## Good to know

- A window of a room is no place yet: a telescope *"at the window"* stands where there is room.
- The game has no movement for swimming: bathers sit.
- **Local agents** `new_area(name="Chapel", rooms="a chapel")`, `make_thing(what="an oak coffin before the altar", area="AREA")`, `make_person(who="two merchants soak in the water", area="AREA")`
- **Pitfalls** [A word for an occasion names people](../docs/PITFALLS.md)
- **Wiki** feature: [People with something to do](../aurora_mcp/libraries/life/study/life.md)

## Commits in it

- A wedding in one word brings its people, and a bathhouse has bathers
