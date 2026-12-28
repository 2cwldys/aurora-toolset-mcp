<!-- study: feature | 🗿 | Travel stones | Players find a stone once, and from then on they travel there in a moment. Where they stand, what it costs and how often, in a sentence | stones, make_system | stone_glade.webp -->
# Travel stones

*"Travel stones in Millbrook, the Old Mill and the Crypt."* The first way to the crypt stays an adventure. The tenth is only a walk, and nobody has to take it any more.

<div align="center">
<img src="../../../../docs/images/stone_glade.webp" alt="A clearing in the forest. A gray pillar with carved runes stands in it, and a ranger in green, a dwarf and another traveler look at it" width="80%">
</div>

A large world has a price: the way. Players love it once. With travel stones they still have to go each way once, and that is what makes finding a stone a small reward by itself.

## Say it like this

| You say | What happens |
|---|---|
| "travel stones in Millbrook, the Old Mill and the Crypt" | One stone in each, on open floor |
| "travel stones in every area" | One everywhere |
| "a travel stone in the Crypt, too" | One more, and the others stay |
| "no stone in the Crypt any more" | Only this one goes |
| "each journey costs 50 gold" | A price |
| "players can travel only once every 10 minutes" | A pause for each character |
| "everybody knows all stones from the beginning" | Nothing has to be found |
| "how are the travel stones?" | Where they stand, and the rules |
| "take the travel stones away" | All of it goes |

## How a player travels

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_stones_tall.svg">
  <img src="../../../../docs/images/flow_stones.svg" alt="A player finds a stone and touches it. From then on it is in their list. At any other stone they choose it, and stand beside it a moment later" width="100%">
</picture>

An example: Anna walks from Millbrook to the Old Mill and touches both stones. The crypt isn't in her list, for she was never there. Bert was, but not at the mill. If they want to go together, one of them has to walk once more, and that is how players begin to talk to each other.

## What has been thought of

- **A way out of each fight** would take the danger from your world. So a stone is silent while somebody fights.
- **The server starts again:** what was found is still found.
- **You give an area another title:** nobody loses anything, for the file name of the area counts.
- **You add a stone by hand:** copy one in the toolset into another area. It is in the lists at once, and no script has to be changed.
- **A computer that loads slowly:** the light at the arrival waits until the player is really there.
- **Whoever leads the game** knows all stones, pays nothing and never waits.

## Ideas for your world

- **Put the stone behind the danger**, not before it: at the end of the crypt it is a reward, at its door only a bus stop.
- **A price that hurts a little.** 50 gold is nothing for a hero, and much for a beginner, who then still sees the world on foot.
- **A stone that nobody told them about,** on an island or in the cellar of the villain.
- **A guard at the stone** who tells what happened on the other side.
- **Not everywhere.** Where no stone stands, the world stays large.

## Step by step

1. **Say where they stand.** Two at least, or nobody can travel.
2. **Look at the places.** Each stone takes the most open floor of its area. Move it in the toolset if you want it elsewhere.
3. **Say what it costs and how often**, if you want that.
4. **Say yes.**
5. **Try it in the game:** touch the first one, walk to the second, touch it, and travel back.

## In the toolset

- **The name in the list** is the name of the stone. Call it "The Drowned Temple" if the title of the area gives too much away.
- **Another look:** change its appearance, or give the tag `AU_STONE` and the script `au_stone` at *OnUsed* to any thing one can use, such as a portal or a boat.
- **The rules** are the variables `AU_STONE_COST`, `AU_STONE_WAIT` and `AU_STONE_ALL` of the module.

## When it goes wrong

- **"there is only one travel stone":** one alone leads nowhere. Name a second area.
- **A stone isn't in the list:** the player hasn't touched it yet, or its tag was changed. It has to be `AU_STONE`.
- **It can't be clicked:** *Useable* is off, or *Static* is on.
- **Two names for one area:** two stones stand there. One is enough.

## For agents

- One tool, `make_system`, and guide `stones` with all that can be said. The areas have to be there first, so call it last.
- Titles are heard as the user says them: "the mill" is the area Old Mill if no other has that word.
- For a door or a path from one area into the next use `link_areas`. Stones are for ways that one has gone before.
