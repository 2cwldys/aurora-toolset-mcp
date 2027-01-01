<!-- wiki: 🎭 | People with something to do | Kings on thrones, guards at doors, a jester who dances, and doors that lead nowhere | Who lives there -->
# People with something to do
**One call:** `make_person` with the user's own words. Each line is somebody, with looks, place and what they do:
```
make_person("""a king with a golden crown who sits on the throne
the queen
four noble guests who sit at the table and talk with each other
two guards in plate at the door
a jester who dances
a maid who sweeps between the table and the fireplace, at night sleeps in the bedroom""", area="royal_hall")
```
Everybody gets a place that makes sense in the room as it stands: a seat of their own, both sides of the door, behind the bar, at the forge, in a free corner. The tables that belong to the floor of a tileset's inns count as well: they are known by the seats around them. Nobody stands in a doorway or in a table.
They keep a natural distance, unless you say "crowded together". The answer names each place, and with "NOT as said" what didn't work: tell the user. Then `look` or `preview`.

## What can be said
- **Do:** sit, stand guard, patrol, dance, talk, fight for practice, drink, work, sweep, pray, worship, read, play music, beg, cheer, laugh, sway (whoever is drunk), rest on the floor, sleep, stand.
- **Each everyday deed is known by its own words, too:** "kneads dough", "pours beer", "throws dice", "haggles", "yawns", "scratches his head", "smokes a pipe", "stares into the fire", "hands out bread", "sets the table", "pumps the bellows", "keeps the peace", "is wounded". What isn't known is told in the answer.
- **What the game has no movement for,** such as hammering, digging or crossed arms, and sweeping that looks like it: first put them there as above, then `make_movement("hammers", who="Borin")`. They do it at the same place. See `guide("movements")`.
- **Outdoors by the name of the place:** "near the bridge", "at the camp", "at the watchtower", as the wish called them; the answer says which number that is. "stands apart" is some meters away from all others, "sits alone in the corner" takes the farthest free seat at a table, two who are said to stand
  before the same one stand side by side, "under an arch" is right below it, and musicians keep together.
- **Where:** "on the throne", "at the head of the table", "at the bar", "at the door", "in the corner", "on the left", "on the right side of the hall" (as one sees it who comes in and looks to its far end), "around the campfire", "next to the well", "between the table and the fireplace", or the name of anything that stands there. **In a room:** "in the last chamber", "in each cell", "in the kitchen", "in room 3". **In a village:** "on the bridge", "at the smithy" (a place of the plan by its name, there at the tool of their trade), "on the green" (the open middle between the houses). Things go there, too: "a well on the green".
- **Groups:** "six guards stand in a row at the wall" is one line of them. "One of them holds a book" or "wears a red cloak" stays with the others; who holds a book reads, or shows *turns a page*, for no hand of the game holds one. "Two nobles quarrel over the crown", "two dogs fight over a bone" stand close together.
- **Fights for practice:** "three orcs fight each other", "two squires train with wooden swords", "two boys wrestle", "a squire spars with the captain". Two and two (of five the last three together) stand face to face, strike with what they hold or with their fists, and step
  aside. Nobody is hurt, and no player is attacked. "Fights with the captain" lets the captain fight, too. A real fight is an encounter: `guide("encounters")`.
- **With each other:** "a sailor argues with a cook", "two girls dance with two boys" are both of them. "Talks with the captain" is the one who is there already or was named before; only if there is none, one is made.
- **In a cage:** "three prisoners sit in the cage": a closed cage becomes four sides of bars (`x0_cagewall`) and a lid (`x0_cagetop`) around them, where the floor has room for 2 x 2 m. Nine fit in. Who finds no room stands beside it, and the answer says so.
- **In a pen:** "four sheep in the pen", "two pigs in the pigsty": within its rails, each turned its own way. The pen has to stand there first: `make_thing(what="a sheep pen")`. Who finds no room stands beside it, and the answer says so.
- **Begging:** "begs for water", "begs for her life": they say it in words. Coins, food and alms are the held out hand alone.
- **What is only told:** "tells of the storm that sank his ship", "warns of the troll under the bridge": a talk (`write_conversation`). A storm in a tale changes no weather, and what was long ago is not built. The troll that still waits there is.
- **The dead:** "the king is dead", "a dead man lies in the street": on their back by day and night, without a word. The game counts them as alive: they can be attacked.
- **Animals:** "bleat", "moo", "neigh", "cluck", "meow", "purr" are shown now and then, with a sound where the game has one.
- **Walk:** "patrols the hall", "walks from the gate to the well and the inn", "patrols from the first chamber to the last", "patrols the whole keep". Outside from house to house, however far: "walks from the inn to the chapel", "patrols the village" passes them all. It makes waypoints WP_TAG_01, WP_TAG_02 ... Move them in the toolset to change the way. All stations are in one area.
- **Across:** "crosses the bridge" goes over it and back. "crosses the dunes", "roams the forest" is a walk around in open land, and whoever "leads them" goes along. Arms, swords and a line are not crossed this way.
- **Watch:** "ten villagers watch the hanging", "a boy watches the river" stand before it and look at it, several of them in a half circle. "Watches the gate", "watches over the child" guard it. "In silence" and "quietly" change nothing else.
- **Occasions:** "a wedding in a cathedral", "a funeral in a chapel", "a wedding on the village green", "a funeral in the graveyard", "a tavern with a feast", a trial, a ball, a coronation, a mass: the checklist of the wish has one `make_person` call for all who belong to it and are not told of in the wish, and one call for the coffin, the flowers or the long table.
- **In the water:** "two merchants soak in the water", "bathes in the pool" sit in the pool or tub that stands there, up to the chest. Make it first: `make_thing(what="a stone pool")`; in a bathhouse it goes into the bathing hall.
- **Brought and played with:** "brings towels", "fetches bandages" are at work, "a cat plays with a ball of wool" runs around, "a child plays with a doll" sits on the floor, "sleeps over his books" sleeps at the desk.
- **Led by others:** "a prisoner is led to the gallows by two guards" stands before the gallows, with the guards at both sides. "Looks over the wall" stands at the wall.
- **A group of different people:** "a caravan waits at the gate" is two merchants, two guards and three pack camels, "a circus troupe" a juggler, an acrobat and a jester, "an adventuring party" a fighter, a cleric, a wizard and a rogue. All of them do it.
- **In a theater:** "sits behind the last row", "stands before the first row" mean the rows of benches as they look at the stage. "fight with wooden swords on the stage" names the swords and the place.
- **In the shade** is at a wall, **"in the shade of the tree"** under it.
- **A circle:** "six soldiers sit in a circle around the campfire", "eleven cultists kneel in a half circle before the altar". All of them look at the middle.
- **On an altar or a table:** "a sailor lies on the altar" lies on top of it, if it is flat and 1.5 m long. One has room there.
- **Water:** "by the pond", "at the river bank", "washes clothes in the river" are its edge, on dry ground. "Stands in the stream" is in shallow water; ponds of the game are too deep, and the answer says so.
- **Woods:** "at the edge of the wood", "in the forest", "among the trees" are where the tiles show trees.
- **Only the night:** "sleeps in the hut at night" leaves the day as it was. A hut that is only a house on the map gets its inside first: `new_area(name="Tobin's Hut", inside_of="AREA > hut")`.
- **Day and night:** "stands at the forge by day, at night sleeps in the inn". The inn may be another area, if its name says so, and "at night sleeps in the Old Mill" is the area of that name. Both must be linked, for they walk there.
- **Say:** "*laughs*", "*bows*" between stars are shown and done. People of a group talk with each other in turn, with lines that fit their trade.
- **Answer a player:** the line "everybody has something to say" (or "do their dialogue") gives a short line to all in the area who have no conversation, by what they are, and not the same to all of a kind. Behind somebody ("two guards who talk to the player") it is for the people of this call only. A real conversation: `write_conversation`.
- **On a stage** of make_thing ("a stage", "a platform"): "the mayor stands on the stage". They stand on its boards near the front, and players talk to them from below, for nobody gets up or down. Whoever goes away at night, walks rounds or follows somebody stands before it, and the answer says so and how many have room.
- **Nothing said?** With an area but no spot, a trade gets what is usual: a king the throne, a guard the door, an innkeeper the bar, a smith the forge.
- **Somebody who is there already:** "the king sits on the throne", or name="King" and who="sits on the throne". What an earlier call made for them is cleared away. They go to a place that fits; "where he stands" leaves them there, turned as they are, and x and y put them there.
- **Players can sit, too:** the line "players can sit on the chairs" makes up to 60 of them usable.

## How they react
Also in a line of `make_person`, for somebody new or somebody who is there. Take the user's sentences as they are:
```
make_person("""The guard greets dwarves with 'Well met, cousin!', and women with 'My lady.'
The baker remembers the player: the second time she says 'You again!'
If somebody draws a weapon in the hall, the guards say 'Put that away!', and after ten seconds they attack.
The baker runs away and calls the guards when she is attacked or somebody steals.
Whoever steals from the baker is attacked by the guards
If somebody opens her chest, the baker yells 'Thief!'
At ten the guards change places
The dog follows whoever feeds it
When it rains they go inside
At noon they all come to the long table
The shop is open from eight to six""", area="market_hall")
```
"The guards" are those of a line before, or those who stand there, by their name or by what they were made as: "the baker" is Berta, a baker; "they all" is everybody in the area. More reactions of the same people are added, one with the same beginning takes the place of the old one.
- **When:** somebody comes near, leaves, comes back, draws a weapon, attacks, steals, opens the chest beside them, casts a spell on them, feeds them; it rains; they die; at an hour.
- **Whom:** race, class, "women", "evil", "of level 10 or more", "with a red cloak on", "with a letter", "members of the thieves guild", "thieves", "the king" (somebody who is there), everybody else.
- **What then:** say something, *bow*, salute, attack (after some seconds), call the guards, run away, follow, stop following.
- **What befalls somebody else:** "when someone attacks the merchant he yells", "whoever steals from the baker is attacked by the guards", "the guards protect the queen". The merchant yells, and the baker calls: whoever is a guard and hears it comes and fights, from up to 30 meters.
- **Change places:** "at ten the guards change places", "at 8 and at 20", "every two hours". Once a day is for twelve hours, else they stay so until the next time. Of three everybody moves on by one.
- **Remember:** until the game is closed, or "for ever" in the campaign database `au_react`. No player name and no key is kept.
- **Follow and lead:** "the squire follows the knight", "the old man leads the player to the crypt and waits when they fall behind". An area behind a door is found by its name.
- **Shop:** outside its hours the trader says so and opens no store. At night they go home if an area is called "The Baker's House".
- **Take away:** "the guard no longer greets dwarves", "the guard no longer reacts to anything".

"Not used" and "NOT as said" name what wasn't understood or isn't there, such as no store beside the trader: tell the user.

| Variable | Meaning |
|---|---|
| AU_REACT_1, AU_REACT_2 ..., AU_REACTS | "WHEN WHO \| what \| what", and how many: `sees dwarf \| Well met!`, `weapon \| Put that away! \| -> attacks after 10`, `attacked or robbed \| -> calls guard \| -> runs away`. The first that fits is done |
| AU_KEEP | 1: remembers for ever |
| AU_OPEN, AU_CLOSED, AU_SHOP | hours such as 8-18, what is said outside of them, the tag of the store that a click opens. Who has one line of their own says it with that |
| AU_HOURS_1, AU_DO_H1, AU_AT_H1 | from 12-14, what it does then, and where. AU_DO_R, AU_AT_R: while it rains |
| AU_FOOD | words of which one is in the name of what it eats |

The script `au_react` stands only in the events that are needed. A script of the user that stood there runs first and is kept in AU_NEXT_SEES, AU_NEXT_ATTACKED and so on.
- **Stealing** is what a player takes out of the pockets of this person. A chest counts if it was said ("if somebody opens her chest, ..."): the nearest one that opens gets the script in its OnOpen, and in AU_WATCH_1, AU_WATCH_2 ... the tags of those who watch it. Whoever they neither see nor hear gets away with it.
- **Feeding** is a click on the one who eats with food in the pack, or food that is dropped beside them.
- "Members of the thieves guild" have the variable `thieves_guild` set to 1 by a script of the user, or wear or carry something with that name.

## What it writes, and how to change it
Creature > Advanced > Variables. The script is `au_life` in OnHeartbeat; the one that was there before runs first (AU_NEXT).

| Variable | Meaning |
|---|---|
| AU_DO, AU_AT | what it does, and the tag of the seat, thing or waypoint for it |
| AU_DO_N, AU_AT_N | the same from dusk to dawn |
| AU_SAY_1, AU_SAY_2 ..., AU_SAYS | its lines, and how many |
| AU_GROUP, AU_EVERY | who talks with whom, and the seconds between two lines |
| AU_SOUND, AU_SOUNDS | the sound of the work without its number, and how many there are |

- Own scripts can change them while the game runs: `SetLocalString(oKing, "AU_DO", "dance");`
- Guards and patrols walk by the game's own rules (POST_TAG, WP_TAG_01), so each has a tag of its own: Guard_1, Guard_2.
- Who sits stays seated when spoken to: `au_talk` in OnConversation starts the conversation that is set, see guide conversations.
- A seat is Useable and not Static. A bench has one invisible seat for each person.
- "Update Instances" of a blueprint in the toolset can take the variables away from its placed copies. Then say once more what they do.

## Doors that lead nowhere
A new area's doors without a goal are Locked and need a key that doesn't exist, and `au_barred` says "Barred from the other side." The variable AU_TEXT holds the words.
`new_area(inside_of=...)` and `link_areas` unlock them. Doors that hung there before, or have a lock, key or script of their own, stay as they are.

## What only the game shows
The toolset moves nobody. Ask the user to look in the game: do they sit well on this chair, does the dance look right, does the patrol get past the table, do they come when they are called, does the dog find its way after you. Nothing happens while no player is near.
