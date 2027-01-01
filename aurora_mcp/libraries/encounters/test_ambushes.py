"""Tests of the library encounters: what a sentence about an ambush means, who comes, and where they lie. The script is played in test_waves.py, the tool in test_foes.py"""
import math
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import ambushes  # noqa: E402
import lairs  # noqa: E402
import ways  # noqa: E402


def short(said):
    """Its groups as one line each: "4 bandits, behind the rocks, after 20" """
    return [", ".join(filter(None, [f"{group.many or ''} {group.who}{' (boss)' * group.boss}".strip(), group.where, f"{group.when} {group.seconds or group.what}".strip(), group.says and f'"{group.says}"'])) for group in said.groups]


WIKI = ("four bandits ambush the party at the bridge", "two archers behind the rocks", "six goblins, two of them from behind, the others from the front", "wolves from the left", "from the north",
        "from both sides", "three waves of undead, 20 seconds between them, then a boss", "when somebody opens the chest, two ghosts appear",
        "a spider every ten seconds until the nest is destroyed", "never more than five at once", "only at night, comes back every night", "whenever somebody crosses the bridge", "every time",
        "from ten at night to four in the morning", "from dusk till dawn", "the leader shouts 'Your money or your life!'", "for level 5", "for two players of level 3",
        "two wolves in each chamber")  # as its page in the wiki has them. GitHub does not run this test when only that page changes, so they stand here, too


class Words(unittest.TestCase):
    def test_who_comes_how_many_from_where_and_when(self):
        for words, place, groups in (
                ("an ambush at the bridge: four bandits, two archers behind the rocks", "at the bridge", ["4 bandits", "2 archers, behind the rocks"]),
                ("goblins and wolves behind the rocks", "", ["goblins, behind the rocks", "wolves, behind the rocks"]),
                ("3 wolves, 2 bandits from both sides at the gate", "at the gate", ["3 wolves, from both sides", "2 bandits, from both sides"]),
                ("three waves of undead, 20 seconds between them, then a boss", "", ["undead", "undead, after 20", "undead, after 20", "(boss), dead"]),
                ("the first wave is four goblins, the second two ogres", "", ["4 goblins", "2 ogres, dead"]),
                ("ten zombies rise from their graves at night, and a vampire comes when they are all dead", "", ["10 zombies, from their graves", "1 vampire, dead"]),
                ("three highwaymen at the gate, and reinforcements when they raise the alarm", "at the gate", ["3 highwaymen", "alarm"]),
                ("when somebody opens the chest, two ghouls come out of the coffins", "", ["2 ghouls, out of the coffins, used the chest"]),
                ("when the chest is destroyed, a ghost appears", "", ["1 ghost, broken the chest"]),
                ("skeletons that rise when someone takes the crown", "", ["skeletons, taken the crown"]),
                ("goblins and a wolf, only when somebody opens the chest", "", ["goblins, used the chest", "1 wolf"]),  # both of them wait for that
                ("an ambush by three highwaymen, the leader says \"Halt!\"", "", ["3 highwaymen, \"Halt!\""]),
                ("a dozen goblins with a goblin shaman and two worgs in the pass", "in the pass", ["12 goblins", "1 goblin shaman", "2 worgs"]),
                ("six bandits ambush anyone who opens the gate", "", ["6 bandits, used the gate"]), ("three wolves ambush whoever comes in", "", ["3 wolves"]), ("four bandits attack those who cross the bridge", "at the bridge", ["4 bandits"]),
                ("another one at the well: two ogres", "at the well", ["2 ogres"]), ("four goblins ambush the party on the way through", "", ["4 goblins"]), ("two wolves at 45, 30", "at 45, 30", ["2 wolves"]),
                ("a skeleton army in the crypt", "in the crypt", ["10 skeleton"]), ("20 in all: rats and spiders", "", ["10 rats", "10 spiders"]),
                ("two waves of undead in room 3, 20 seconds between them", "in room 3", ["undead", "undead, after 20"]), ("20 goblins in room 4, 3 wolves", "in room 4", ["20 goblins", "3 wolves"]),  # no spot at 3, 20
                ("two wolves (45, 30)", "at 45, 30", ["2 wolves"]), ("at x 45, y 30.5: two wolves", "at 45, 30.5", ["2 wolves"]), ("undead from 22 to 4, 20 goblins", "", ["undead", "20 goblins"]),
                ("four goblins at the chest in room 4", "at the chest in room 4", ["4 goblins"]), ("when somebody opens the chest in room 4, two zombies come", "", ["2 zombies, used the chest in room 4"]),
                ("two archers behind the crates in room 4", "in room 4", ["2 archers, behind the crates"]), ("three bandits at the way in", "at the entrance", ["3 bandits"]), ("an ambush on the way out: two ogres", "at the exit", ["2 ogres"])):
            said = ambushes.read(words)
            self.assertEqual((said.place, short(said), said.lost), (place, groups, ()), words)

    def test_as_people_say_it_first(self):
        """Each of these was misread: nobody came "at the gate by four wolves", a tough fight looked for somebody called tough, two waves were three, and "when the goblins are dead" waited for goblins that stood there already"""
        for words, groups, place, more in (
            ("an ambush at the gate by four wolves", ["4 wolves"], "at the gate", {}), ("an ambush in the second chamber by undead", ["undead"], "in the second chamber", {}), ("four goblins at the bridge at once", ["4 goblins"], "at the bridge", {}),
            ("a hard fight against goblins", ["goblins"], "", {"shift": 2}), ("a very tough ambush at the gate with four wolves", ["4 wolves"], "at the gate", {"shift": 2}), ("an easy ambush at the bridge", [], "at the bridge", {"shift": -2}),
            ("some undead at the graveyard, nothing too hard", ["3 undead"], "at the graveyard", {"shift": -2}), ("a boss fight in the last room: an ogre chief with 4 goblin guards", ["1 ogre (boss)", "4 goblin guards"], "in the last room", {}),
            *((words, ["4 goblins", "2 ogres, dead"], "", {}) for words in ("two waves: first four goblins, then two ogres", "in two waves: four goblins, then two ogres", "first wave four goblins, second wave two ogres", "the first wave is four goblins, the second two ogres")),
            ("two waves of goblins, then a boss", ["goblins", "goblins, dead", "(boss), dead"], "", {}), ("four goblins, and when the goblins are dead a mage comes", ["4 goblins", "1 mage, dead"], "", {}),
            ("four goblins, two archers, and when the goblins and the archers are dead an ogre comes", ["4 goblins", "2 archers", "1 ogre, dead"], "", {}), ("a dragon lands at the castle when the princess dies", ["1 dragon, dies the princess"], "at the castle", {}),
            ("bandits ambush the party on the bridge from both sides, three on each side", ["6 bandits, from both sides"], "on the bridge", {}), ("an ambush at the bridge from both sides", ["from both sides"], "at the bridge", {}),
            ("an ambush that only triggers once at the old well with 2 orcs", ["2 orcs"], "at the old well", {"again": 0}), ("once the party is at the gate, two orcs attack", ["2 orcs"], "at the gate", {}), ("three bandits pretend to sleep at the campfire", ["3 bandits"], "at the campfire", {})):
            said = ambushes.read(words)
            self.assertEqual((short(said), said.place, {name: value for name, value in said._asdict().items() if name not in ("groups", "place") and value != getattr(ambushes.Said(), name)}), (groups, place, more), words)
        before = ambushes.read("an ambush at the bridge: four goblins, two archers")
        self.assertEqual(short(ambushes.on_top(before, "from both sides, please")), ["4 goblins, from both sides", "2 archers, from both sides"])
        self.assertEqual(short(ambushes.on_top(before, "and when the goblins are dead a troll comes")), ["4 goblins", "2 archers", "1 troll, dead"])
        before = ambushes.read("four goblins at the bridge, and when all are dead a skeleton chieftain comes")
        self.assertEqual(short(ambushes.on_top(before, "and two wolves with him")), ["4 goblins", "1 skeleton (boss), dead", "2 wolves"])
        self.assertEqual(short(ambushes.on_top(before, "and two wolves")), ["4 goblins", "2 wolves", "1 skeleton (boss), dead"])

    def test_from_which_side_they_come(self):
        """The guide said "from behind", and "four goblins from behind" looked for somebody called "goblins from behind"; "from the left" was a thing that nobody had built"""
        for words, groups, place in (
            ("four goblins from behind", ["4 goblins, from behind"], ""), ("four goblins attack the party from behind at the bridge", ["4 goblins, from behind"], "at the bridge"), ("bandits sneak up behind them", ["bandits, from behind"], ""),
            ("when they are in the room, goblins close in from the rear", ["goblins, from behind"], ""), ("from behind, four goblins and two archers attack", ["4 goblins, from behind", "2 archers, from behind"], ""), ("goblins jump out in front of the party", ["goblins, from the front"], ""),
            ("4 archers on the left and 4 on the right", ["4 archers, from the left", "4, from the right"], ""), ("goblins from their left flank", ["goblins, from the left"], ""), ("a troll from the south-west and two ogres from the east", ["1 troll, from the southwest", "2 ogres, from the east"], ""),
            ("goblins on the left side of the road", ["goblins, from the left"], ""), ("goblins on the left side of the bridge", ["goblins, from the left"], "at the bridge"), ("two archers behind the rocks on the left", ["2 archers, behind the rocks from the left"], ""),
            *((words, ["wolves, from both sides"], "") for words in ("wolves from all directions", "wolves surround the party", "surround the party with wolves", "wolves from ahead and behind", "wolves from the front and the back", "wolves on both sides of the road", "wolves from north and south")),
            ("wolves on both sides of the bridge", ["wolves, from both sides"], "at the bridge"), ("an ambush at the bridge from both sides: four goblins, two archers", ["4 goblins, from both sides", "2 archers, from both sides"], "at the bridge"),
            # a place is a place, whatever it is called
            ("goblins from behind the rocks", ["goblins, from behind the rocks"], ""), ("four goblins from the east gate", ["4 goblins, from the east gate"], ""), ("an ambush at the back of the cave", [], "at the back of the cave"), ("an ambush at the right door", [], "at the right door"),
            ("four goblins, two archers behind them", ["4 goblins", "2 archers"], ""), ("goblins block the way to the crypt", ["goblins"], "on the way to the crypt"),
            # some of them
            ("four bandits at the bridge, two of them from behind", ["2 bandits", "2 bandits, from behind"], "at the bridge"), ("four bandits, two of them from behind, the others from the front", ["2 bandits, from behind", "2 bandits, from the front"], ""),
            ("six goblins: three from the left, three from the right", ["3 goblins, from the left", "3 goblins, from the right"], ""), ("six goblins, two from behind, the rest from the front", ["2 goblins, from behind", "4 goblins, from the front"], ""),
            ("four goblins, and two from behind", ["4 goblins", "2, from behind"], ""), ("two goblins, two of them from behind", ["2 goblins, from behind"], ""), ("goblins and wolves at the bridge, twenty of them", ["10 goblins", "10 wolves"], "at the bridge")):
            said = ambushes.read(words)
            self.assertEqual((short(said), said.place, said.lost), (groups, place, ()), words)
        self.assertEqual(ambushes.read("two spiders drop from above").lost, ("from above",))  # nobody here can do that, and that is said
        before = ambushes.read("four goblins at the bridge, two archers behind the rocks")
        for words, after in (("from behind", ["4 goblins, from behind", "2 archers, from behind"]), ("the archers come from the left", ["4 goblins", "2 archers, from the left"]), ("move the archers to the left", ["4 goblins", "2 archers, from the left"]),
                             ("the goblins attack from behind instead", ["4 goblins, from behind", "2 archers, behind the rocks"]), ("the archers stand on the left and the goblins on the right", ["4 goblins, from the right", "2 archers, from the left"]),
                             ("two more from behind", ["4 goblins", "2 archers, behind the rocks", "2 goblins, from behind"]), ("two of them from behind", ["2 goblins", "2 goblins, from behind", "2 archers, behind the rocks"]),
                             ("one of the archers should come from the right", ["4 goblins", "1 archers, behind the rocks", "1 archers, from the right"]),
                             ("two of the goblins come from behind, the others from the front", ["2 goblins, from the front", "2 goblins, from behind", "2 archers, from the front"])):
            self.assertEqual(short(ambushes.on_top(before, words)), after, words)
        for where, parts in (("behind the rocks from the left", ("behind the rocks", "from the left")), ("from behind the rocks", ("from behind the rocks", "")), ("from behind", ("", "from behind")), ("from the southeast", ("", "from the southeast")), ("", ("", ""))):
            self.assertEqual(ambushes.apart(where), parts)

    def test_every_time(self):
        """The guide said "every time", and "four goblins every time" looked for somebody called "goblins every time" """
        for words, groups, place, again in (
            ("four goblins at the bridge every time", ["4 goblins"], "at the bridge", 60), ("every time somebody walks by, four goblins attack", ["4 goblins"], "", 60), ("whenever the party crosses the bridge, two wolves attack", ["2 wolves"], "at the bridge", 60),
            ("each time somebody enters the crypt two ghouls rise", ["2 ghouls"], "in the crypt", 60), ("each time somebody opens the chest, two ghosts appear", ["2 ghosts, used the chest"], "", 60), ("it should happen every time", [], "", 60), ("it comes back every time", [], "", 60),
            ("goblins at the gate, always", ["goblins"], "at the gate", 60), ("it comes back after ten minutes every time", [], "", 600), ("three waves of goblins that get stronger each time", ["goblins", "goblins, dead", "goblins, dead"], "", None),
            ("in room 3 four goblins attack", ["4 goblins"], "in room 3", None), ("behind the three crates two rats wait", ["2 rats, behind the three crates"], "", None)):
            said = ambushes.read(words)
            self.assertEqual((short(said), said.place, said.again, said.lost), (groups, place, again, ()), words)

    def test_the_hours_of_a_clock(self):
        for words, only in (("from 22 to 4", "22-4"), ("from ten to four", "22-4"), ("from 10 pm to 4 am", "22-4"), ("from ten at night to four in the morning", "22-4"), ("between six and eight in the evening", "18-20"), ("from eight in the evening to ten", "20-22"),
                            ("from six in the evening until midnight", "18-0"), ("from midnight to three", "0-3"), ("from 8 to 12", "8-12"), ("from noon to five o'clock", "12-17"), ("from dusk till dawn", "night"), ("from dawn to dusk", "day"), ("between 9 am and 5 pm", "9-17")):
            said = ambushes.read(f"goblins at the gate {words}")
            self.assertEqual((short(said), said.place, said.only, said.lost), (["goblins"], "at the gate", only, ()), words)
        for words, groups, more in (("between two and four goblins at the gate", ["3 goblins"], {}), ("2-4 goblins at the gate", ["3 goblins"], {}), ("3 or 4 goblins at the gate", ["4 goblins"], {}), ("two to six wolves at the gate", ["4 wolves"], {}),
                                    ("a goblin every 10 to 20 seconds at the gate", ["1 goblin"], {"every": 15}), ("goblins at the gate for 2-4 players", ["goblins"], {"party": 3}), ("goblins at the gate for level 3-5", ["goblins"], {"level": 4}), ("goblins at the gate, easy", ["goblins"], {"shift": -2})):
            said = ambushes.read(words)
            self.assertEqual((short(said), said.place, {name: value for name, value in said._asdict().items() if name not in ("groups", "place") and value != getattr(ambushes.Said(), name)}), (groups, "at the gate", more), words)

    def test_each_example_of_the_guide_is_understood(self):
        """What a guide says one can say was not always tried. All that stands in quotes there is read here: nothing may be left over, and nobody may have a name that is none"""
        people = set("bandit bandits undead goblin goblins archer archers necromancer skeleton skeletons wolf wolves troll mage shaman spider ghost ghosts armor dragon chief".split())
        names = lambda said: {word for group in said.groups for word in group.who.lower().split()} - people
        guide = (HERE / "guides/ambushes.md").read_text("utf-8")
        part = lambda text, begins, ends: text.partition(begins)[2].partition(ends)[0]
        quoted = lambda text: re.findall(r'"([^"]+)"', text)
        for words in (*quoted(part(guide, "- **Where they wait", "## Change it")), *WIKI):
            said = ambushes.read(words) if ambushes.read(words) != ambushes.Said() else ambushes.read(f"four goblins attack, two wolves come {words}")  # "when somebody opens the chest" is a part of a sentence
            self.assertTrue(said not in (ambushes.Said(), ambushes.read("four goblins attack, two wolves come")) and not said.lost and not names(said), (words, said))
        before = ambushes.read("four goblins at the bridge, two archers behind the rocks, and when all are dead a mage comes, 20 seconds later their leader")
        changes = [words for words in quoted(part(guide, "## Change it", "Two changes in one sentence")) if words != "the zombie"]
        self.assertGreater(len(changes), 15)
        for words in changes:
            now = ambushes.on_top(before, words)
            self.assertTrue(now != before and not now.lost and not names(now), (words, now))

    def test_that_somebody_comes_is_nothing_new(self):
        """An ambush begins when somebody comes, so "when the party walks by" says nothing more. Where they come to is its place"""
        for words, place, who in (("four goblins at the bridge when the party walks by", "at the bridge", "4 goblins"), ("when players get close, two ogres", "", "2 ogres"), ("two thugs jump out when somebody passes by", "", "2 thugs"),
                                  ("goblins, triggered when a player comes along", "", "goblins"), ("an ambush for whoever comes by: four wolves", "", "4 wolves"), ("once the party is inside, three spiders drop from the ceiling", "", "3 spiders, from the ceiling"),
                                  ("when the party reaches the bridge, four bandits attack", "at the bridge", "4 bandits"), ("three wolves attack as soon as someone enters the clearing", "in the clearing", "3 wolves"),
                                  ("when somebody enters room 3, two orcs", "in room 3", "2 orcs"), ("if you come too close to the grave, a skeleton rises", "at the grave", "1 skeleton"), ("five orcs as soon as the players arrive at the camp", "at the camp", "5 orcs")):
            said = ambushes.read(words)
            self.assertEqual((said.place, short(said), said.lost), (place, [who], ()), words)
        self.assertEqual(short(ambushes.read("two guards, and when they are attacked, two more come")), ["2 guards", "2, alarm"])
        self.assertEqual(short(ambushes.read("when the party opens the gate, two orcs")), ["2 orcs, used the gate"])

    def test_what_they_call_and_what_only_has_a_name(self):
        for words, says in (("four goblins, the first one shouts 'Get them!'", "Get them!"), ("four bandits, the leader shouts 'Don't move, or I'll shoot!'", "Don't move, or I'll shoot!"), ("four bandits, one of them says ‘Your money!’", "Your money!"),
                            ("four thugs, the leader shouts at the party \"Die!\"", "Die!"), ("two archers behind the goblins' camp and three wolves from the hunters' hut", ""),
                            ("two waves of undead, then a boss, the first one shouts 'Die!'", "Die!"), ("four bandits, two archers behind the rocks, the first of them shouts 'Block the way out!'", "Block the way out!")):
            self.assertEqual([group.says for group in ambushes.read(words).groups][0], says, words)
        self.assertEqual([group.says for group in ambushes.read("four goblins with their chief, two archers behind the rocks, the leader shouts 'Get them!'").groups], ["", "Get them!", ""])
        self.assertEqual(ambushes.plain("two orcs at the way in, one shouts 'Block the way in!'"), "two orcs at the entrance, one shouts 'Block the way in!'")
        for words in ("an ambush at the 'Rusty Anchor': three thugs", "an ambush at \"Rusty Anchor\": three thugs"):  # nobody says that
            self.assertEqual((ambushes.read(words).place.removeprefix("at the ").removeprefix("at "), short(ambushes.read(words))), ("Rusty Anchor", ["3 thugs"]), words)

    def test_how_often_when_and_how_hard(self):
        for words, its in (("goblins that come back after ten minutes, never more than six", {"again": 600, "most": 6}), ("undead that never come back", {"again": 0}), ("bandits every night", {"again": -1, "only": "night"}),
                           ("wolves only at night, when it rains", {"only": "rain night"}), ("guards from 22 to 4 o'clock", {"only": "22-4"}), ("goblins every five minutes", {"again": 300}), ("5 kobolds, one time only", {"again": 0}),
                           ("a spider every ten seconds until the nest is destroyed, at most five", {"every": 10, "until": "the nest", "most": 5}), ("orcs for a party of 6 at level 4", {"party": 6, "level": 4}),
                           ("undead, never more than five at once", {"most": 5}), ("trolls, but easier", {"shift": -2}), ("the ambush is too easy", {"shift": 2}), ("orcs, each wave stronger", {"stronger": True})):
            said = ambushes.read(words)
            self.assertEqual({name: getattr(said, name) for name in its}, its, words)
            self.assertEqual(said.lost, (), words)
        with self.assertRaisesRegex(ValueError, "Levels go from 1 to 40, not 900"):
            ambushes.read("goblins for level 900")

    def test_what_nobody_understands_is_named(self):
        self.assertEqual(ambushes.read("two trolls who juggle with stones").lost, ("who juggle",))
        self.assertIn("so they don't fill up the whole road", ambushes.read("i need a limit so they don't fill up the whole road").lost)
        self.assertEqual(ambushes.read("remove the ambush at the bridge").gone, "the ambush at the bridge")
        self.assertEqual(ambushes.read("Please take the ambush at the bridge away.").gone, "the ambush at the bridge")

    def test_looks_are_no_place_and_no_second_foe(self):
        """ "In black leather" was a place where nothing stands, and "with one eye" another foe"""
        for words, who, lost in (("four goblins in red cloaks who ambush the party", "goblins", "in red cloaks"), ("two dwarf guards, level 5, in chainmail and red cloaks, who ambush the party", "dwarf guards", "in chainmail and red cloaks"),
                                 ("an old bandit with one eye who ambushes the party", "old bandit", "with one eye"), ("six peasants with pitchforks ambush us", "peasants", "with pitchforks"), ("a goblin nest in the corner", "goblin", "in the corner")):
            said = ambushes.read(words)
            self.assertEqual(([one.who for one in said.groups], said.place, said.lost), ([who], "", (lost,)), words)
        for words, place in (("four goblins in the black forest", "in the black forest"), ("two ogres at the white gate", "at the white gate"), ("three thugs in the armor shop", "in the armor shop")):
            self.assertEqual((ambushes.read(words).place, ambushes.read(words).lost), (place, ()), words)

    def test_a_conversation_about_one_ambush(self):
        """Each sentence goes on top of all before it, and nothing that was said is forgotten"""
        said, talk = None, ["four bandits at the bridge, two archers behind the rocks"]
        for words, groups, more in (("add two wolves to the ambush", ["4 bandits", "2 archers, behind the rocks", "2 wolves"], {}), ("and when all are dead a troll comes", ["4 bandits", "2 archers, behind the rocks", "2 wolves", "1 troll, dead"], {}),
                                    ("only at night", None, {"only": "night"}), ("it comes back after 5 minutes", None, {"again": 300, "only": "night"}), ("without the archers", ["4 bandits", "2 wolves", "1 troll, dead"], {}),
                                    ("make it six bandits", ["6 bandits", "2 wolves", "1 troll, dead"], {}), ("the wolves come from behind the inn", ["6 bandits", "2 wolves, from behind the inn", "1 troll, dead"], {}),
                                    ("the ambush is too hard", None, {"shift": -2}), ("still too hard", None, {"shift": -4}), ("move it to the way in", None, {"place": "at the entrance"}), ("move it to the chest", None, {"place": "at the chest"}), ("make it for level 6", None, {"level": 6, "place": "at the chest"})):
            talk.append(words)
            was, said = said, ambushes.all_of(talk)
            self.assertEqual(short(said), groups or short(was), words)
            self.assertEqual({name: getattr(said, name) for name in more}, more, words)
        for words, groups in (("make them goblin archers", ["4 goblins", "2 goblin archers, behind the rocks"]), ("the archers should be goblin archers", ["4 goblins", "2 goblin archers, behind the rocks"]), ("the goblins are skeletons", ["4 skeletons", "2 archers, behind the rocks"]),
                              ("make the archers stronger", ["4 goblins", "2 archers, behind the rocks"]), ("make them come back", ["4 goblins", "2 archers, behind the rocks"])):
            self.assertEqual(short(ambushes.all_of(["four goblins, two archers behind the rocks", words])), groups, words)
        with self.assertRaisesRegex(ValueError, "No dragons come in that ambush, only bandits, wolves, troll"):
            ambushes.all_of([*talk, "without the dragons"])

    def test_who_comes_from_where_and_when_can_be_changed(self):
        """Most of these sentences made a second ambush beside the first, for the tool knew only two forms of them"""
        goblins, archers, mage, captain = "4 goblins", "2 archers, behind the rocks", "1 skeleton mage, dead", "1 bandit (boss)"
        for first, rows in (
            ("four goblins at the bridge, two archers behind the rocks, and when all are dead a skeleton mage comes", (
                ("make them ghouls", ["4 ghouls", "2 ghouls, behind the rocks", "1 ghouls, dead"]), ("make them goblin archers", [goblins, "2 goblin archers, behind the rocks", mage]), ("make them six wolves", ["6 wolves"]),
                *((words, ["4 wolves", archers, mage]) for words in ("the goblins should be wolves", "could you make the goblins wolves?", "make the goblins into wolves", "I want the goblins to be wolves", "replace the goblins with wolves",
                                                                     "wolves instead of the goblins", "instead of the goblins, wolves", "the goblins at the bridge should be wolves", "the goblins of the first wave should be wolves")),
                *((words, [goblins, archers, "1 troll, dead"]) for words in ("the mage should be a troll", "change the mage to a troll", "make the mage a troll", "make him a troll", "that one should be a troll", "a troll instead of the mage")),
                ("make the goblin archers wolves", [goblins, "2 wolves, behind the rocks", mage]), ("swap the mage for two trolls", [goblins, archers, "2 trolls, dead"]), ("make it a troll and two wolves", ["1 troll", "2 wolves"]),
                ("the goblins and the archers should be wolves", ["4 wolves", "2 wolves, behind the rocks", mage]), ("replace the goblins and the archers with six wolves", ["6 wolves", mage]),
                ("one of the goblins should be a shaman", ["3 goblins", "1 shaman", archers, mage]), ("the second wave should be three ogres", [goblins, archers, "3 ogres, dead"]), ("the leader should be an ogre", [goblins, archers, mage, "1 ogre (boss)"]),
                *((words, ["6 goblins", archers, mage]) for words in ("make it six goblins", "the goblins should be six", "more goblins", "two more goblins")), ("only two goblins", ["2 goblins", archers, mage]), ("fewer goblins", ["2 goblins", archers, mage]),
                ("three archers instead of two", [goblins, "3 archers, behind the rocks", mage]), ("one archer less", [goblins, "1 archers, behind the rocks", mage]),
                ("the archers stand behind the crate", [goblins, "2 archers, behind the crate", mage]), ("move the archers to the altar", [goblins, "2 archers, to the altar", mage]), ("the mage comes from the chest", [goblins, archers, "1 skeleton mage, from the chest, dead"]),
                ("they come from both sides", ["4 goblins, from both sides", "2 archers, from both sides", "1 skeleton mage, from both sides, dead"]), ("make the first wave wait behind the crates", ["4 goblins, behind the crates", "2 archers, behind the crates", mage]),
                ("the mage comes when somebody opens the chest", [goblins, archers, "1 skeleton mage, used the chest"]), ("the archers come 20 seconds later", [goblins, "2 archers, behind the rocks, after 20", mage]),
                ("the goblins come when all are dead", [archers, "4 goblins, dead", mage]), ("the mage comes with them", [goblins, archers, "1 skeleton mage"]), ("the two archers come 20 seconds later, the mage at once", [goblins, "1 skeleton mage", "2 archers, behind the rocks, after 20"]), ("the second wave comes after a minute", [goblins, archers, "1 skeleton mage, after 60"]),
                ("the goblins should be wolves and the mage comes from the altar", ["4 wolves", archers, "1 skeleton mage, from the altar, dead"]), ("the goblins should be wolves, the archers ghouls", ["4 wolves", "2 ghouls, behind the rocks", mage]),
                ("make it harder and make the mage a troll", [goblins, archers, "1 troll, dead"]), ("the goblins shout 'Die, and the rest too!' and the mage should be a troll", ['4 goblins, "Die, and the rest too!"', archers, "1 troll, dead"]))),
            ("four bandits and a bandit captain at the bridge", (
                ("the bandits should be orcs", ["4 orcs", captain]), ("make them orcs", ["4 orcs", captain]), ("without the captain", ["4 bandits"]), ("without the leader", ["4 bandits"]), ("the captain should be an orc captain", ["4 bandits", "1 orc (boss)"]),
                ("the leader comes from the inn", ["4 bandits", "1 bandit (boss), from the inn"]), ("the leader should shout 'Die!'", ["4 bandits", '1 bandit (boss), "Die!"']))),
            ("three waves of four goblins at the gate", (
                ("make it six goblins", ["6 goblins", "6 goblins, dead", "6 goblins, dead"]), ("the goblins should be wolves", ["4 wolves", "4 wolves, dead", "4 wolves, dead"]), ("the last wave should be an ogre", ["4 goblins", "4 goblins, dead", "1 ogre, dead"]),
                ("without the second wave", ["4 goblins", "4 goblins, dead"]), ("the goblins come when somebody opens the gate", ["4 goblins, used the gate", "4 goblins, dead", "4 goblins, dead"]))),
            ("an ambush at the bridge", (("make them wolves", ["wolves"]), ("six wolves instead", ["6 wolves"]), ("they come from behind the rocks", ["from behind the rocks"]), ("the leader should be an ogre", ["", "1 ogre (boss)"])))):
            before = ambushes.read(first)
            for words, groups in rows:
                with self.subTest(words, first=first):
                    now = ambushes.on_top(before, words)
                    self.assertTrue(ambushes.about(before, words))
                    self.assertEqual((short(now), now.place, now.lost), (groups, before.place, ()))

    def test_what_is_no_word_about_those_who_come(self):
        before = ambushes.read("four goblins at the bridge, two archers behind the rocks, and when all are dead a skeleton mage comes")
        for words in ("four archers behind the crate", "a wave of wolves", "the goblins set up an ambush at the gate", "make four goblins and two wolves attack at the gate", "four goblins with two wolves", "the dragons should be wolves", "the third wave should be wolves", "at the gate four goblins attack"):
            self.assertFalse(ambushes.about(before, words), words)
        self.assertEqual([ambushes.nobody(words) for words in ("the dragons should be wolves", "a troll instead of the old witch", "make them wolves", "the archers stand at the gate")], ["dragons", "old witch", "", ""])
        for words, more in (("make it for level 6", {"level": 6}), ("make it hard", {"shift": 2}), ("make them very strong", {"shift": 2}), ("make it easy", {"shift": -2}), ("it should be at the altar", {"place": "at the altar"}), ("make it at the altar", {"place": "at the altar"}),
                            ("make it at night", {"only": "night"}), ("move it to the altar and only at night", {"place": "at the altar", "only": "night"}), ("make them come back", {"again": 600}), ("make it a trap", {}), ("the archers come first", {})):
            now = ambushes.on_top(before, words)
            self.assertEqual((short(now), {name: value for name, value in now._asdict().items() if name != "groups" and value != getattr(before, name)}), (short(before), more), words)
        with self.assertRaisesRegex(ValueError, "Who is \"that one\"\\? There come goblins, archers"):
            ambushes.on_top(ambushes.read("four goblins and two archers at the bridge"), "that one should be a troll")
        added = ambushes.on_top(before, "two more wolves")  # with the first ones, and not with the mage at the end
        self.assertEqual(short(added), ["4 goblins", "2 archers, behind the rocks", "2 wolves", "1 skeleton mage, dead"])


class Corridor:
    """30 x 30 m: a room in the west, a room in the east, and between them a corridor of 3 m at y = 15"""
    width, height, things = 3, 3, []

    def stands(self, x, y):
        return 0 < y < 30 and (0 < x < 10 or 20 < x < 30) or 10 <= x <= 20 and 13.5 < y < 16.5

    def up(self, x, y):
        return 0.5 if self.stands(x, y) else None

    def free(self, x, y, room=1.0):
        return self.stands(x, y)


class Lies(unittest.TestCase):
    """Where the strip lies that people walk into, and where the others wait"""
    BOXES = {"chest": (25.0, 25.0, 0.0, (-0.5, -0.3, 0.5, 0.3)), "crates": (23.0, 4.0, 0.0, (-1.0, -1.0, 1.0, 1.0)), "gate": (10.0, 15.0, 0.0, (-0.2, -1.5, 0.2, 1.5)), "moon": (99.0, 99.0, 0.0, (-1.0, -1.0, 1.0, 1.0))}

    def setUp(self):
        def things(name):
            name = lairs.ARTICLE.sub("", name)
            if name not in self.BOXES:
                raise ValueError(f"Nothing is called {name}")
            return [self.BOXES[name]]
        self.lairs = lairs.Lairs(ways.Ways(Corridor(), [(2.0, 15.0)]), things, {1: {(0, 0), (0, 1), (0, 2)}, 2: {(2, 0), (2, 1), (2, 2)}}, "The Two Halls")

    def test_the_strip_lies_across_the_narrow_part_of_the_way(self):
        for words in ("", "in the halls", "somewhere in the dungeon"):
            strip = self.lairs.strip(words)
            self.assertTrue(10 <= strip.x <= 21 and 14.5 <= strip.y <= 15.5, (words, strip))
        wide = max(y for _, y in strip.corners) - min(y for _, y in strip.corners)
        self.assertTrue(3 <= wide <= 5, wide)  # from wall to wall, and nobody gets past it
        gate = self.lairs.strip("at the gate")
        self.assertLess(math.dist(gate[:2], (10, 15)), 0.7)
        chest = self.lairs.strip("at the chest")
        self.assertLess(math.dist(chest[:2], (25, 25)), 3)
        inside = self.lairs.strip("in room 2")
        self.assertTrue(20 < inside.x < 26, inside)  # a few steps behind where one comes in
        for words, why in (("at the moon", "Nobody gets to that spot on foot"), ("in room 7", "There is no room 7"), ("at the fountain", "Nothing is called fountain")):
            with self.assertRaisesRegex(ValueError, why):
                self.lairs.strip(words)

    def test_they_wait_out_of_sight_and_not_on_each_other(self):
        strip = self.lairs.strip("at the gate")
        den = self.lairs.dens(strip, 6)
        self.assertTrue(den.hidden, den)
        self.assertIn("out of sight", den.told)
        for n, (x, y, z, turn) in enumerate(den.spots):
            self.assertTrue(Corridor().stands(x, y))
            self.assertEqual(z, 0.5)
            self.assertFalse(any(math.dist((x, y), other[:2]) < 2 for other in den.spots[:n]))
        crates = self.lairs.dens(self.lairs.strip("in room 2"), 2, "behind the crates")
        self.assertTrue(all(abs(x - 23) < 6 and y < 10 for x, y, *_ in crates.spots), crates)
        self.assertIn("behind the crates", crates.told)
        self.assertIn("nothing there is called the barn", self.lairs.dens(strip, 2, "behind the barn").told)

    def test_from_both_sides_is_from_two(self):
        den = self.lairs.dens(self.lairs.strip("at 15, 15"), 4, "from both sides")
        around = [math.degrees(math.atan2(y - 15, x - 15)) for x, y, *_ in den.spots]
        self.assertEqual(den.first, 2)
        for one in around[:2]:
            self.assertTrue(all(abs((one - other + 180) % 360 - 180) >= 80 for other in around[2:]), around)
        self.assertEqual([den.side(0), den.side(3)], [0, 1])

    def test_they_come_from_the_side_that_is_said(self):
        where = lambda place, said, many=4: self.lairs.dens(self.lairs.strip(place), many, said)
        for said, fits in (("from behind", lambda x, y: x < 12), ("from the west", lambda x, y: x < 12), ("from the front", lambda x, y: x > 18), ("from the east", lambda x, y: x > 18)):
            den = where("at 15, 15", said)  # in the corridor, which people enter from the west
            self.assertTrue(all(fits(x, y) for x, y, *_ in den.spots), (said, den.spots))
            self.assertTrue(den.told.startswith(f"{said}, ") and "no open ground" not in den.told, den.told)
        self.assertNotIn("in plain view", where("at 15, 15", "from behind").told)  # nobody looks there
        self.assertIn("there is no open ground to their left", where("at 15, 15", "from the left").told)
        room = self.lairs.strip("in room 2")
        for said, side in (("from the left", 1), ("from the right", -1)):
            self.assertTrue(all((y - room.y) * side > 2 for _, y, *_ in where("in room 2", said).spots), said)
        self.assertIn("behind the crates from the right", where("in room 2", "behind the crates from the right", 2).told)
        self.assertIn("no crates to their left", where("in room 2", "behind the crates from the left", 2).told)

    def test_what_lies_behind_the_wall_is_no_side(self):
        """A way that turns back: what is three meters to the left of it is reached around the corner, so whoever waits there comes from the front"""
        class Bend(Corridor):
            stands = staticmethod(lambda x, y: 0 < x < 28 and (4 < y < 8 or 11 < y < 15) or 24 < x < 28 and 4 < y < 15)
        bend = lairs.Lairs(ways.Ways(Bend(), [(1.0, 6.0)]), lambda name: [], {}, "The Bend")
        strip = bend.strip("at 20, 6")
        self.assertIn("there is no open ground to their left", bend.dens(strip, 2, "from the left").told)
        self.assertTrue(all(y > 11 or x > 24 for x, y, *_ in bend.dens(strip, 2, "from the front").spots))
        self.assertTrue(all(x < 15 and y < 8 for x, y, *_ in bend.dens(strip, 2, "from behind").spots))

    def test_a_part_of_the_area_by_the_compass(self):
        for words, fits in (("in the east", lambda x, y: x > 19), ("in the northern part of the dungeon", lambda x, y: y > 19), ("in the south-west", lambda x, y: x < 11 and y < 15)):
            strip = self.lairs.strip(words)
            self.assertTrue(fits(strip.x, strip.y) and strip.told == words, (words, strip))


if __name__ == "__main__":
    unittest.main()
