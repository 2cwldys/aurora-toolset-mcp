# Update 411: Rare finds with a name and a story

2026-12-27 · follows [update 410](0410-doors-from-a-sentence-round-and-green-a-portcullis.md)

<!-- together: a rare find is made by the one and sold by the other -->

## What changed

- **Say how many, and for which level.** *"Five rare finds for level 8"* makes five things that nobody has seen before. Each has a name that nothing else in your module has, a story of its own, a text for those who have not identified it yet, and magic that belongs together. The new tool is `make_finds`.
- **One of them exactly:** *"a legendary longsword called Winterbrand, of frost, for level 12"*. There are 18 things that the magic can be about, from fire and frost to the sea, luck or an oath. *"Of fire"* burns, *"against fire"* protects, *"for a wizard"* is understood, and *"+4 int"* or *"no weapons"* is done as you say it.
- **How rare it is can be seen:** the name has the color of its rarity, the last line of the story says it, and a variable tells it to the scripts of a server.
- **In chests, now and then:** *"the chests in the Old Crypt hand out three rare finds, one in ten"*. What a chest holds anyway is still there, and each find comes only once. Several areas can share them, and *"put a legendary ring for level 9 in a chest in the Old Crypt"* is for certain.
- **In a shop, or with somebody:** *"Hilda sells an epic ring"*, *"a knight with Winterbrand"*.
- **The rarities of your own server:** *"the rarities are Worn, Fine, Storied and Mythic"*, *"the rarity Legendary is gold, one in 200, from level 12"*. All finds go along, also those that lie in chests already.
- **What is there already:** *"Winterbrand is epic"* makes it as strong as that is, and *"give Winterbrand another story"* changes only that. *"Tag all items of the module for level 8"* gives your own items a rarity by what they are worth, and leaves their magic alone.
- **Your own words, if you like:** story: *"It was found twice, and nobody lost it."*
- **A shop knows your item called "The Star in the Pond".** A name that begins with "The" was not found before, and she got throwing stars.
- **The preview shows a sling.** 15 of the 16 slings of the game were drawn a meter away from where they belong, so a sling alone was an empty picture.
- **Names below things in the preview have their color,** as in the game, and one that found no room below its thing now stands above it. It was left out before.

## What it does for you

A single item like that is five or six properties by hand, a price to be checked against the level, two descriptions, and colors in signs that nobody can type. Then comes a script for the chests. Now it is one sentence, and all of it can be opened and changed in the toolset afterwards.

## Good to know

- **Nobody has opened such a chest in the running game yet.** The tests play its script on paper: the chance, the rarity, each find once, and again after the chests fill again. Say *"every chest"* to try it, and change it back afterwards.
- The rarer a blade, the better it strikes. Then its other magic is raised step by step, by the game's own price, up to a share of the dearest single item for that level: 10 percent for a common one, all of it for a legendary one. A legendary ring for level 3 is a good ring for level 3. What you say yourself is done, such as +3, and the answer says if it is more than usual.
- The names and stories were written for this program. Nothing is taken from a book, a game or a site. There are 28 stories, and those that your module has had already come last.
- Ten containers at most hand them out, the best hiding places. *"All containers"* takes every one.
- A server that is started again hands all of them out anew. Saved games keep what was found.
- Potions, scrolls, arrows and torches get no rarity.
- An item that a player has in the bag already stays as it was.
- **For people who write libraries:** `scenes.TELLS` is asked about items as well, so what a library knows about one stands beside its picture.
- **Local agents** have one more tool, and it takes the user's sentence as it is.
- **Pitfalls** eighteen new entries in [the list](../docs/PITFALLS.md).
- **Wiki** feature: [Rare finds](../aurora_mcp/libraries/rarities/study/rarities.md)

## Commits in it

- A sling is seen in the preview, and stands where it belongs
- Names in the preview's picture have their color, and none is left out below
- Rare finds from one sentence, each with a name, a story and magic for its level, and the rarities of a server
- Rare finds: "mythic", "one for each element" and where a thing comes from are understood, and nothing said is dropped
- The guide on rare finds says how a text on the screen goes with a chest
- Rare finds: each story fits its thing, denies itself nowhere, and people and places come again last
- A shop knows an item of yours whose name begins with "The", also with "in the" or "of the" in it
- Chests with finds: their own treasure keeps no find away, a deleted one takes no turn, and one chest can hold its own
- Rare finds do what the sentence says: several areas, one certain chest, "no weapons", "against fire", "stronger", "another story"
- Rare finds for several areas: one that the module doesn't have is told by its name, and "the crypt and the mine" is enough
- Rare finds: questions about one certain chest, several areas and what a find shall not be lead to their place in the guide
- "Add a rarity Mythic: red" no longer makes one called "add", and a find that isn't there is told by its name
- Rare finds: "the crypt" and "the mine" are the Old Crypt and the Deep Mine, so each gets the finds that were meant for it
