<!-- wiki: 🏹 | Ambushes | Ambushes, nests and waves of enemies from a sentence | Who lives there -->
# Ambushes, nests and waves
**One call:** `make_encounter` with the user's own words. Who, how many, where from, when, how often:
```
make_encounter(area="Old Mine", what="an ambush in the second chamber: four goblins, two goblin archers behind the crates, the first one shouts 'Get them!', and when all are dead a goblin chief comes")
```
It finds the spot where players have to pass and how wide the way is, finds places out of sight for the enemies, picks who comes from the module, its haks and the game, and measures the fight. New ones are shown first: one yes for all.
Tell the user what the answer says: where it begins, who comes, how hard it is, and each "nobody is called", "too far from there" or "in plain view". It has no players in it yet, so ask them to try the fight.
On the preview page those who would come are **pale**, also behind rocks and walls, each group with the words when it comes. They aren't there, so no other tool finds them: one more `make_encounter` changes them.

- **The area first.** Rooms, chests and crates have to be there, or part of the same preview.
- **Or all in one sentence.** `new_area(name="Old Mine", rooms="three chambers, a chest in the last one, four goblins ambush the party in the second one")` makes both, and so do the words of `furnish`, `place` and `make_person`. LEFT OVER in the answer names an ambush that could not be made, and why. `review_area` counts it as one demand of the wish.
- **Several?** One call for each. "another ambush in the last chamber: ..." adds one; without "another", words about the same place change the one that is there. "two wolves in each chamber" makes one in each.
- **How they look** is for `make_person`: "a bandit in black leather who ambushes travellers" is somebody of his own. Make him first, without an area, then here by his name.

## What can be said
- **Who:** any name in the module or the game, or a kind: bandits, undead, goblin archers, a necromancer, "their leader", "a boss". Nobody said how many? Then so many as fit the level. "2-4 wolves" are three.
- **Where they wait:** "at the bridge", "at the gate", "in the last chamber", "on the way to the crypt", "in the middle of the graveyard", "in the north of the forest". Not said: where the way through the area is narrowest.
- **Where they come from:** "behind the rocks", "from the coffins", "from both sides", "from behind", "from the left", "from the north", "six goblins, two of them from behind, the others from the front". Left and behind are as players see it who come from where the area begins. Not said: out of sight, 8 to 28 m on foot. Until a nest, a portal or a grave is gone: out of it.
- **When:** at once when a player walks in ("when the party reaches the bridge" is that, and names the place), "when somebody opens the chest", "when the chest is destroyed", "when the guard dies", "when they raise the alarm", "after 20 seconds", "when all are dead".
- **What wakes:** "a ghost wakes when somebody takes the crown", "the two suits of armor come to life when somebody takes the sword", "the stone dragon wakes when somebody opens the chest", "a skeleton climbs out of the coffin when somebody opens it". Place the thing first, then say this. A statue or a suit of armor is gone when its creature stands there, one each, and who was of stone stays gray.
  *Takes* means it: the thief has the crown in the pack, and its pedestal is empty. With "comes back after ten minutes" it lies there again. The crown is a blueprint of its own without magic, named in the answer: `edit_blueprint` gives it some. Nobody takes an altar along: that is *touches* or *uses*.
- **Waves:** "three waves of undead, 20 seconds between them, then a boss", "each wave is stronger", "a spider every ten seconds until the nest is destroyed", "never more than five at once".
- **How often:** once, unless they say "comes back after ten minutes", "every time" or "whenever somebody walks by" (a minute after the last one is dead), "every night". "Only at night", "only when it rains", "from ten to four", "from 10 pm to 4 am".
- **How hard:** "for level 5", "for two players of level 3", "easy", "harder". Not said: the level that the monsters there are for.
- **What they call:** "the leader shouts 'Your money or your life!'".

## Change it
Say it the same way, about the one that is there: "make it harder", "add two wolves to the ambush", "without the archers", "move the ambush to the chest", "only at night".
- **Others instead:** "the goblins should be skeletons", "make them wolves", "a troll instead of the mage", "one of them should be a shaman", "make it six bandits", "only two goblins". They come from where and when those came.
- **From elsewhere, or at another time:** "the archers stand behind the crate", "the leader comes from the altar", "two of them from behind", "the second wave comes when somebody opens the chest", "the mage comes with them".

Call them as the user did or as the answer does: undead who came out as skeletons and a zombie are "the zombie", too. Two changes in one sentence are fine, "another ambush" makes a new one.
"which are there?" lists them, also those that somebody made by hand, and changes nothing. "remove the ambush at the bridge", "remove all ambushes" only take away our own.

## What it makes
- **All come at once, and nothing else was said:** encounters of the game, as the toolset makes them, one for each kind of enemy: change them there. `au_ambush` in OnEntered sends them to whoever came in. The game itself chooses how many of the list come, by who plays.
- **Waves, a time of day, something that calls them, words that they shout, a limit** or people who are no enemies by themselves: a trigger `AU_AMBUSH_1` with waypoints `AU_AMBUSH_1_A`, `AU_AMBUSH_1_B` where they come from, and the script `au_ambush`. Move them in the toolset to change the places.

| Variable of the trigger | Meaning |
|---|---|
| AU_GROUPS | how many groups |
| AU_WHO_1, AU_FROM_1 | "nw_goblina*4 nw_wolf*2", and the tag of the waypoints |
| AU_WHEN_1 | nothing: at once. `dead`: when all before are. `after 20`: seconds later. `alarm`: when one of them fights. `rung`: when the thing calls that has AU_RINGS. `dies TAG`: when that creature is dead |
| AU_SAYS_1 | what the first of them calls |
| AU_AGAIN, AU_MOST, AU_EVERY, AU_UNTIL, AU_ONLY | seconds until it begins anew, never more at once, seconds from one to the next, until this thing is gone, "night" or "22-4" |
| AU_HARD | how hard the fight is, for `grade`: the script doesn't need it |

A chest or door that calls them keeps what it did before: its own script runs first.

## When it goes wrong
- **"Nobody ... is called kraken".** `find_blueprints` shows who there is; `make_monster` or `make_person` makes one, then say it again with that name.
- **"Nobody among them is called archer".** The game has goblins, but no goblin archer. `make_person(who="a goblin archer with a short bow and arrows")` makes one, without an area. Then here: "make them goblin archers".
- **"in plain view".** Nothing there hides them: place rocks or crates first (`furnish`, `place`), or name another spot.
- **It never begins.** Is the module's hour right ("only at night")? An ambush begins for players only: not for a creature of the module, and one with waves not for a dungeon master.
- **The fight is too hard or too easy.** Its number is a first guess, see `guide("encounters")`: "make it easier" takes two levels away, "for level 5" says it exactly.
