"""Tests of the library encounters: what a sentence about an ambush means, who comes, and where they lie. The script is played in test_waves.py, the tool in test_foes.py"""
import math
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


if __name__ == "__main__":
    unittest.main()
