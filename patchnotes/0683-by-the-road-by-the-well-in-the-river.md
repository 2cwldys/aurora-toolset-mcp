# Update 683: By the road, by the well, in the river

2026-12-31 · follows [update 682](0682-people-practice-with-swords-and-two-who-do-somethi.md)

## What changed

- **"Two wolves wait by the path", "a cart stands by the road", "an altar by the lake"** stand there. Before, they stood anywhere in the grass.
- **"A guard walks along the road"** goes from one of its ends to the other.
- **"A bench by the well"** is beside the well of the village. It stood 8 m away, for that well is a part of the ground.
- **"In the river", "in the stream", "in the lake"** is in the water. It was a room that doesn't exist.
- **The check measures it,** from the road, the water and the well themselves.

## What it does for you

Say *"A road. Two wolves and a bandit wait by the path, and a hay cart stands by the road."* No meters are needed.

## Good to know

- The answer names the spot, so somebody can be put there with x and y as well.
- **Local agents** the place stays in the sentence: `furnish(what="a bench by the well")`, `make_thing(what="an altar by the path")`, `make_person(who="two wolves wait by the path")`
- **Pitfalls** ["By the path" and "in the water" were heard by nobody](../docs/PITFALLS.md), and more about wells, roads and people beside them
- **Wiki** none: the page "People with something to do" got its lines about the road with the update before this one

## Commits in it

- By the path, in the water, and the third is empty
- By the well is beside it, and make_thing knows a path
- A cart by the road stands by the road, whoever heard of the cart
- By the path is a place, for things and for people

<!-- together: the ground is asked by things, by furniture and by people -->
