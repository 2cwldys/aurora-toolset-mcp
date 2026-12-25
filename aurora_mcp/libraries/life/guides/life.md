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
Everybody gets a place that makes sense in the room as it stands: a seat of their own, both sides of the door, behind the bar, at the forge, in a free corner. Nobody stands in a doorway or in a table.
They keep a natural distance, unless you say "crowded together". The answer names each place, and with "NOT as said" what didn't work: tell the user. Then `look` or `preview`.

## What can be said
- **Do:** sit, stand guard, patrol, dance, talk, drink, work, sweep, pray, worship, read, play music, beg, cheer, laugh, sway (whoever is drunk), rest on the floor, sleep, stand.
- **Where:** "on the throne", "at the head of the table", "at the bar", "at the door", "in the corner", "around the campfire", "next to the well", "between the table and the fireplace", or the name of anything that stands there. **In a room:** "in the last chamber", "in each cell", "in the kitchen", "in room 3".
- **Walk:** "patrols the hall", "walks from the gate to the well and the inn", "patrols from the first chamber to the last", "patrols the whole keep". It makes waypoints WP_TAG_01, WP_TAG_02 ... Move them in the toolset to change the way. All stations are in one area.
- **Day and night:** "stands at the forge by day, at night sleeps in the inn". The inn may be another area, if its name says so. Both must be linked, for they walk there.
- **Say:** "*laughs*", "*bows*" between stars are shown and done. People of a group talk with each other in turn, with lines that fit their trade.
- **Answer a player:** the line "everybody has something to say" (or "do their dialogue") gives a short line to all in the area who have no conversation, by what they are, and not the same to all of a kind. Behind somebody ("two guards who talk to the player") it is for the people of this call only. A real conversation: `write_conversation`.
- **Nothing said?** With an area but no spot, a trade gets what is usual: a king the throne, a guard the door, an innkeeper the bar, a smith the forge.
- **Somebody who is there already:** "the king sits on the throne", or name="King" and who="sits on the throne". What an earlier call made for them is cleared away.
- **Players can sit, too:** the line "players can sit on the chairs" makes up to 60 of them usable.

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
The toolset moves nobody. Ask the user to look in the game: do they sit well on this chair, does the dance look right, does the patrol get past the table. Nothing happens while no player is near.
