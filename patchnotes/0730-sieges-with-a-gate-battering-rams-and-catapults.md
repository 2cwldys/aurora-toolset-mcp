# Update 730: Sieges with a gate, battering rams and catapults

2027-01-01 · follows [update 729](0729-players-found-their-own-towns.md)

## What changed

- **A gate before the flag:** as long as it stands, nobody takes the place. Under the open sky it is a great gate between two towers, in a hall a low one with a fence on each side.
- **Battering rams and catapults:** the herald of each side sells them out of the war chest. They go into the bag, stand where you use them, and strike as long as one of their side is beside them. The others can break them or drive the crew away.
- **Guards for hire** stand around the flag and hold it for their side. Who holds the place can have a broken gate rebuilt.
- **It is all there after a restart,** as broken as it was, and a cease-fire holds for engines and guards as well.
- **The two sides can stand first in the sentence:** *"The Lions and the Wolves fight a war over the fort"*. Before, that put a lion and a wolf into the fort.

## What it does for you

A war is no longer won by whoever runs to the flag first. Both sides have a plan to make: who pays, who guards the ram, who comes from behind.

## Good to know

- A war without a siege stays exactly as it was. Say *"with a gate that has to be broken"* to a war that is there already, and it gets one.
- The price of each engine, of the guards and of a new gate can be said in the same sentence.
- **Local agents** `make_system`, and guide('war')
- **Pitfalls** [The gate of a war stood with its back to the attackers](../docs/PITFALLS.md)
- **Wiki** feature: [A war over territories](../aurora_mcp/libraries/systems/study/war.md)

## Commits in it

- Sieges: gates, rams and catapults, and hired guards in a war over territories
- The two sides can stand before the war: the Lions and the Wolves fight a war over the fort
- The gate of a siege is a gatehouse now, and a new town stands around its stone
