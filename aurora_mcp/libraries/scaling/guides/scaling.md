<!-- wiki: 📏 | How large, how full, how far | The size of a place, what belongs in it for which level, and which level players reach | The world -->
# How large a place should be, what belongs in it, and how far a module leads
All of it is asked with grade. A question only looks: it changes nothing and needs no yes, and what is only shown so far counts, too. The numbers say what is usual in the game's own campaigns. The user's own
words always come first, and nobody has to do it like that.

## Before anything is built
grade("", "how large should a crypt for level 5 be?") tells how large such places are, how many rooms, fights, enemies, containers and traps they have, what a fair fight for that level is made of, and how dear
the best find may be. Ask it when the user names a place and a level but no size, and take the number in the middle: new_area(name="Old Crypt", tileset="", rooms="a crypt with six chambers").
- The kinds: crypt or tomb, cave or mine, castle or tower, ruins, dungeon or temple, town or village, house or inn, forest, road or field. Another one gets the numbers of all places that one fights through.
- Up to level 4 places are smaller: three rooms with a fight in each are enough.
- grade("", "what belongs in a village?"), grade("", "how many rooms does a mine have?"), grade("", "how many people should a town have?")
grade("", "how many areas do I need for levels 1 to 5?") tells level by level how many fair fights it takes, and in how many areas. Say how many play: "for two players", "for one player with a companion". Without
it there are four, and four share the experience, so they need far more than one.

## When it stands
grade("Old Crypt", "is it too empty?") lays the area beside others of its kind: few, usual or many of each thing, and what it lacks. "is it large enough?", "are there enough fights?" and "what is missing here?" are
the same question.
grade("Old Crypt", "how much experience does it give?") is for one area, grade("", "is my module enough for levels 1 to 5?") for all of them, and grade("", "how far do two players get?") asks without a goal.
- The areas are taken from the easiest to the hardest, each fight won once, and whoever comes to the next one has the level that they have by then. So the answer also says where it is too hard or too easy on the way.
- NOT ENOUGH comes with what would do, each of them alone: another XP Scale, experience for quests, or more fights. Tell the user all three and let them choose: set_properties("module", {"XP Scale": 40}) changes
  every fight of the module, also those that they made.
- What quests give is told apart: the journal only names it, and a script has to hand it out (GiveXPToCreature). If the user has none, offer one: guide('script_help').

## How it reckons
- xptable.2da of the game, or of the user's hak, has what an enemy of each challenge gives to a player of each level. That times the XP Scale of the module (10 is as in the table), and divided: two players get four
  fifths each of what one alone would, four get four sevenths.
- An encounter or an ambush counts with as many as it brings. Those that come again and again give more than is told here: the answer says how many do.
- With this the game's own campaigns lead to the levels that they are known to end with. It doesn't know what a player leaves out, or does twice.
- Fair fights are those of guide('levels'). Make an area fit first, then ask how far it leads: grade("Old Crypt", "make this fit for level 5").
