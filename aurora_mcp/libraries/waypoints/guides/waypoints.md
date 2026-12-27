<!-- wiki: 🧭 | Patrols and notes on the map | Who walks where, why a guard stands still, and what players read on the map | The world -->
# Who walks where, why a guard stands still, and notes on the map
People walk along waypoints that carry their tag. make_person writes those. This shows them, finds what is wrong with them, and makes the notes that players read when they open the map.

## Give somebody a way
- make_person(who="a skeleton guard who patrols from the first chamber to the last", area="Old Crypt"). Somebody who is there already gets one with the same call: "the cook patrols between the table and the door".
- Outside: "from the inn to the smithy and the well", "patrols the village" for a way past all houses. One spot: "stands guard at the door". By night: "by day he works at the forge, at night he patrols". See guide('life').

## See who walks where
- preview(area="Old Crypt > patrols") draws each way in a color of its own, along the ground where one can walk, with its stations in turn, how long it is and how long it takes. A light walks along it.
  Red is what is wrong: a cross for a waypoint that the game never finds, a broken line where no way leads. The user finds the same on the page, in the tab Patrols of Everything. Also what is only shown so far is in it.
- In a module of somebody else it is the quickest way to understand who belongs where.

## "Why doesn't the guard walk?"
review_area(area="oldcrypt", wish="why doesn't the guard walk?") answers for whoever is named: where they walk, and what is in the way. "Who patrols where?" tells all of them. Each fault has the call that puts it right. It finds:
- a number that is missing, WP_GUARD_01, 02, 04: the game counts up and stops at the gap. One digit instead of two, and no 01 at all, are the same fault
- nobody with that tag in the area, or one with other large and small letters
- no script that lets them walk: their OnSpawn has to call WalkWayPoints(), as nw_c2_default9 does
- stations for the night (WN_, NIGHT_) of somebody without the flag for them
- somebody who can't move at all, and stations to which no way leads
- a post that is never used, because there are stations, too
If none of it is so, say so, and what the files can't show: nobody walks who sees an enemy, fights or talks, and the game's own scripts rest while no player is in the area. The user has to look in the game.

## The rules of the game
Read in its script x0_i0_walkway. TAG is the tag of whoever walks.
- WP_TAG_01, WP_TAG_02 ...: they go to the nearest first, then on to the last, back to the first, and so on. A second of rest at each. Only one: they go there and stay.
- POST_TAG: one spot, if there is no WP_TAG_01. They come back to it after a fight.
- WN_TAG_01 ... and NIGHT_TAG: the same from dusk to dawn, with NW_FLAG_DAY_NIGHT_POSTING. Without stations for the night they stay where the day ended.
- They are looked up once, when somebody comes into being, and only in their own area. With the variable X2_SWITCH_CROSSAREA_WALKWAYPOINTS = 1 in the module they walk through several.
- X2_L_WAYPOINT_SETFACING = 1 in a waypoint turns whoever arrives the way it points. Without it they look where the last step led.
- That large and small letters count is likely, but nobody has tried it. Name both alike.

## Notes on the map
- make_thing(what='a map note "The Gilded Oak"', area="millbrook", next_to="the door of the inn"). It says letter by letter what stands in the quotation marks. Several are several lines. The place may stand in the sentence: 'a map note "Stairs down" in the last chamber'.
- It may also be a part of the words for new_area, furnish or make_person: rooms='a crypt with three chambers, and a map note "The old crypt" in the first chamber'. The note is made within the same call.
- Hidden at first: 'a hidden map note "Secret vault" in the last chamber'. The answer has the line for a script or a conversation that shows it. Four of ten notes in the game's own modules are like that.
- "Put notes on the map at the ways out": review_area(area="oldcrypt", wish="notes on the map at the ways out") names those that are there, and has a call for each way out without one.
- preview(area="Old Crypt > map notes") shows them where they lie. review_area with the user's wish says which of them are missing.
- Short is good: half of the game's own have ten letters or fewer, none more than 53. A place, not a sentence.
- Other words later: set_properties("oldcrypt > NOTE_SECRET_VAULT", {"Map Note Text": "The vault"}).
