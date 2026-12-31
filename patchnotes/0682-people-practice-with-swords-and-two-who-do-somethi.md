# Update 682: People practice with swords, and two who do something together both do it

2026-12-31 · follows [update 681](0681-a-library-that-breaks-is-named.md)

## What changed

- **"Two squires spar with each other", "four guards practice with spears", "two boys wrestle"**: they stand face to face in pairs, strike with what they hold or with their fists, and step aside. Nobody is hurt, and players are left alone.
- **Each pair has room of its own,** also before a house. Of five, the last three fight together.
- **"Two girls dance with two boys", "a cook argues with a merchant about the price of onions"**: both sides do it and turn to each other. Before, the merchant went to work.
- **"With the captain"** is the captain who stands there already, and no second one.

## What it does for you

Say *"Four guards practice with spears. Two squires spar with each other, and two boys wrestle."* The page has a picture of it.

## Good to know

- *Practice*, *spar*, *train* and *wrestle* all mean such a fight.
- **Local agents** `make_person(who="two squires spar with each other", area=...)`, one line for each group. The weapon belongs into the same line
- **Pitfalls** [Who fights for practice strikes by a movement that takes another one's place](../docs/PITFALLS.md), and more about two who do something together
- **Wiki** feature: [People with something to do](../aurora_mcp/libraries/life/study/life.md)

## Commits in it

- People fight each other for practice, and two who do something together both do it
- What two people do together is heard whole
- The page of life: fights for practice, and people by the road

<!-- together: two who do something together are heard by the wish and moved by the people -->
