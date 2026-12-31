"""Tests of the animals of our own: sheep, goats, pigs, cats, pigeons, camels, scorpions, frogs and octopuses with bones, bodies and movements that are made here"""
import io
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402,F401  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402,F401
import creatures  # noqa: E402
import farmyard  # noqa: E402
import motionsense  # noqa: E402
import moves  # noqa: E402
import nearest  # noqa: E402
import paper  # noqa: E402
import skeletons  # noqa: E402
import test_smallgame  # noqa: E402
from hakbox import Table, all_files  # noqa: E402
from module_check import load_gff  # noqa: E402

KINDS = tuple(farmyard.KINDS.values())
ASKED = """ca1slashl ca1slashr ca1stab cappear ccastout ccastoutlp ccloseh cclosel cconjure1 ccturnr ccwalkb ccwalkf ccwalkl ccwalkr cdamagel cdamager cdamages cdead cdisappear cdisappearlp cdodgelr cdodges cgetmid
cgetmidlp cguptokdb cgustandb chturnl chturnr ckdbck ckdbckdie ckdbckdmg ckdbckps cparryl cparryr cpause1 creach creadyl creadyr crun cspasm ctaunt cwalk""".split()  # what the game calls for in an animal
LIES = {"ckdbck", "ckdbckps", "ckdbckdmg", "ckdbckdie", "cdead", "cguptokdb", "cgustandb"}


class Words(unittest.TestCase):
    def test_who_is_meant(self):
        for words, name in (("six sheep graze on the hill", "Sheep"), ("a boy herds two goats", "Goat"), ("a flock of white doves", "Pigeon"), ("a ram with curled horns", "Sheep"), ("a goat among sheep", "Sheep"),
                            ("pigs", "Pig"), ("a fat sow", "Pig"), ("three sows", "Pig"), ("a black piglet", "Pig"), ("Sow", "Pig"), ("a herd of swine", "Pig"), ("a farmer sows wheat", None), ("a farmer sows", None), ("the farmers sow barley", None),
                            ("a roast pig", None), ("a pig on a spit", None), ("a pig farmer", None), ("a pigsty", None), ("a pig sty", None), ("a guinea pig", None), ("a swineherd", None),
                            ("a stray cat", "Cat"), ("the innkeeper's cat", "Cat"), ("two kittens", "Cat"), ("a house cat", "Cat"), ("Black Tomcat", "Cat"), ("cats and dogs", "Cat"), ("a crag cat", None), ("a big cat", None), ("a wildcat", None), ("a wild cat", None),
                            ("a cat burglar", None), ("a polecat", None), ("The Black Cat Inn", None), ("a statue with cat eyes", None), ("a cat o' nine tails", None), ("a cattle herd", None), ("a werecat", None),
                            ("a sheep dog", None), ("two pack camels", "Camel"), ("dromedaries", "Camel"), ("a camel driver", None), ("a camel saddle", None), ("a camel caravan", None),
                            ("a giant scorpion", "Scorpion"), ("black scorpions", "Scorpion"), ("a scorpion hunter", None), ("scorpion venom", None), ("goat cheese", None), ("a sheep's skin", None), ("a shepherd", None), ("a man with a goatee", None), ("a kid", None), ("two frogs", "Frog"), ("a giant toad", "Frog"), ("a frog pond", None), ("frog legs", None), ("a giant octopus", "Octopus"), ("the kraken", "Octopus"), ("a beast with many tentacles", "Octopus"), ("something with tentacles", "Octopus"), ("an octopus idol", None), ("squid ink", None), ("a roast lamb stew", None), ("", None)):
            self.assertEqual(getattr(farmyard.kind_of(words), "name", None), name, words)

    def test_who_is_still_missing(self):
        """A coat that is named makes another one, and who is there already isn't made again"""
        self.assertEqual(farmyard.wanted("two black goats and a goat beside three sheep and a sheep dog"), [("black_goat", "Black Goat"), ("goat", "Goat"), ("sheep", "Sheep")])
        self.assertEqual(farmyard.wanted("three sheep and a lamb", {"Sheep", "Deer"}), [("lamb", "Lamb")])
        self.assertEqual(farmyard.wanted("a sow with four piglets, and two black pigs"), [("sow", "Sow"), ("piglet", "Piglet"), ("black_pig", "Black Pig")])
        self.assertEqual(farmyard.wanted("two pack camels, a camel and a giant scorpion"), [("pack_camel", "Pack Camel"), ("camel", "Camel"), ("giant_scorp", "Giant Scorpion")])
        self.assertEqual(farmyard.wanted("a huge black scorpion and a huge black sheep"), [("huge_black", "Huge Black Scorpion"), ("black_sheep", "Black Sheep")])  # "huge" was lost behind the color
        self.assertEqual(farmyard.wanted("a giant green frog"), [("giant_green", "Giant Green Frog")])
        self.assertEqual(farmyard.wanted("a black cat and two kittens by the fire"), [("black_cat", "Black Cat"), ("kitten", "Kitten")])
        for wish in ("a farmer who sells goats", "a cook who roasts a lamb", "a merchant trades in fine black sheep", "the wolf that takes a lamb every night", "a farmer lost three sheep"):  # on the counter, on the plate, or gone
            self.assertEqual(farmyard.wanted(wish), [], wish)
        for wish in ("a trader with a goat", "a farmer sells cheese next to a goat", "a cook roasts a boar and a goat watches", "a lost goat"):
            self.assertEqual(farmyard.wanted(wish), [("goat", "Goat")], wish)
        for wish in ("an inn called The Green Frog", "an idol with the head of an octopus", "a painting of a black cat", "fried squid on the table"):  # a name, a part or a picture of one
            self.assertEqual(farmyard.wanted(wish), [], wish)
        self.assertEqual(farmyard.wanted("Green frogs and a kraken"), [("green_frog", "Green Frog"), ("kraken", "Kraken")])
        self.assertIn(farmyard.wanted, nearest.BRINGS)

    def test_the_refusal_names_the_way(self):
        for word, code in (("sheep", "sheep"), ("goats", "goat"), ("pigeon", "pigeon"), ("pigs", "pig"), ("piglets", "pig"), ("cats", "cat"), ("kittens", "cat"), ("camels", "camel"), ("scorpion", "scorpion"), ("frogs", "frog"), ("toad", "frog"), ("squid", "octopus")):
            said = nearest.in_words(nearest.gap_of(word, gaps=nearest.ANIMALS))
            self.assertIn(f'code="{code}"', said)
            self.assertEqual(farmyard.kind_of(code), farmyard.kind_of(word))


class Movements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ready = [(kind, farmyard.skeleton(kind), {move.name: move for move in farmyard.movements(kind)}) for kind in KINDS]

    def at(self, bones, move, time):
        """{bone: where it is} at this moment"""
        return {name: spot for name, (spot, _) in moves.places_at(bones, move, time).items()}

    def test_all_that_the_game_calls_for_is_there(self):
        for kind, bones, every in self.ready:
            self.assertEqual(sorted(every), sorted(ASKED), kind.name)
            self.assertTrue({bone for move in every.values() for bone in (*move.turns, *move.places)} <= {bone.name for bone in bones}, kind.name)
            for name in ("ca1slashl", "ca1slashr", "ca1stab", "ccloseh", "cclosel", "creach"):
                self.assertEqual(every[name].events, [(0.5, "hit")], f"{kind.name} {name}")

    def test_what_goes_on_ends_as_it_began(self):
        for kind, bones, every in self.ready:
            for name in ("cpause1", "cwalk", "crun", "ccwalkb", "ccwalkl", "creadyr", "ckdbckps", "cdead"):
                first, last = (self.at(bones, every[name], time) for time in (0, every[name].long))
                far = max(math.dist(first[bone], last[bone]) for bone in first)
                self.assertLess(far, 0.03 * kind.head[2], f"{kind.name} {name}")

    def test_nothing_snaps_trembles_or_stands_still(self):
        """A sheep that turned its head stood there like one of stone until it turned back"""
        for kind, bones, every in self.ready:
            self.assertEqual([f"{kind.name} {name}: {one.said}" for name, move in every.items() for one in motionsense.faults(bones, move)], [])

    def test_no_foot_goes_into_the_ground(self):
        for kind, bones, every in self.ready:
            if not kind.legs:
                continue  # see test_pond.py
            rest = {name: leg.hip[2] - leg.upper - leg.lower for name, leg in kind.legs.items()}
            for name, move in every.items():
                if name in LIES:
                    continue
                for n in range(17):
                    now = self.at(bones, move, move.long * n / 16)
                    lowest = min(now[f"{leg}_foot"][2] - rest[leg] for leg in rest)
                    self.assertGreater(lowest, -0.03 * kind.head[2], f"{kind.name} {name} {n}")

    def test_a_foot_on_the_ground_goes_back_as_fast_as_the_body_goes_on(self):
        """Else it slides. A pigeon takes a few steps less than that, or its legs would whirl"""
        for kind, bones, every in self.ready:
            if not kind.legs:
                continue  # one hops, and one glides
            walk, name = every["cwalk"], next(iter(kind.legs))
            if kind.by:  # its eight legs begin at eight moments
                now = [self.at(bones, walk, walk.long * n / 24) for n in range(24)]
                back = [(a[f"{leg}_foot"][1] - b[f"{leg}_foot"][1]) / (walk.long / 24) for a, b in zip(now, now[1:]) for leg in kind.legs if max(abs(a[f"{leg}_foot"][2]), abs(b[f"{leg}_foot"][2])) < 0.004]
                self.assertGreater(len(back), 80)
                for pace in back:
                    self.assertAlmostEqual(pace, kind.step / walk.long, delta=0.3 * kind.step / walk.long)
                continue
            begins, times = kind.legs[name].begins * walk.long, [walk.long * part for part in (0.1, 0.3, 0.5)]
            spots = [self.at(bones, walk, (begins + time) % walk.long)[f"{name}_foot"][1] for time in times]
            pace = (spots[0] - spots[2]) / (times[2] - times[0])
            self.assertAlmostEqual(pace, kind.step / walk.long, delta=0.12 * kind.step / walk.long, msg=kind.name)

    def test_it_eats_from_the_ground_and_lies_when_it_is_dead(self):
        for kind, bones, every in self.ready:
            idle = every["cpause1"]
            if kind.sits or kind.by:
                continue
            heads = [self.at(bones, idle, idle.long * n / 40)["head"][2] for n in range(41)]
            self.assertLess(min(heads), 0.62 * max(heads), kind.name)
            self.assertLess(self.at(bones, every["cdead"], 0.5)["head"][2], 0.45 * kind.head[2], kind.name)

    def test_a_cat_sits_and_washes(self):
        """Its hocks were six centimeters below the ground: whoever sits has the knees behind up before it. All four paws stand, and one of them comes up to its mouth"""
        kind, bones, every = next(one for one in self.ready if one[0].sits)
        rest, idle = {name: leg.hip[2] - leg.upper - leg.lower for name, leg in kind.legs.items()}, every["cpause1"]
        sits, licks, walks = self.at(bones, idle, 0), self.at(bones, idle, 1.8), self.at(bones, every["cwalk"], 0)
        for leg in rest:
            self.assertAlmostEqual(sits[f"{leg}_foot"][2], rest[leg], delta=0.004, msg=leg)
            self.assertGreater(sits[f"{leg}_lower"][2], sits[f"{leg}_foot"][2] + 0.02, leg)
        self.assertGreater(sits["bl_lower"][1], sits["bl_upper"][1])  # the knee is before the hip
        self.assertGreater(sits["head"][2] - sits["bl_upper"][2], 1.4 * (walks["head"][2] - walks["bl_upper"][2]))
        self.assertLess(sits["tail_end"][2], 0.4 * walks["tail_end"][2])  # it lies, and stands up when it walks
        self.assertLess(math.dist(licks["fr_foot"], licks["head"]), 0.6 * math.dist(sits["fr_foot"], sits["head"]))

    def test_a_camel_folds_its_legs_and_lies_down(self):
        """It walks as no other of them does: both legs of a side go together"""
        kind, bones, every = next(one for one in self.ready if one[0].name == "Camel")
        idle, walk = every["cpause1"], every["cwalk"]
        heights = [self.at(bones, idle, idle.long * n / 52)["bl_upper"][2] for n in range(53)]
        self.assertLess(min(heights), 0.45 * max(heights))
        self.assertAlmostEqual(heights[0], heights[-1], 3)  # it is up again when it begins anew
        down, asleep = self.at(bones, every["ckdbckps"], 0.5), self.at(bones, every["cdead"], 0.5)  # the game has one movement for "dead" and "asleep": it lay on its side with stiff legs
        self.assertGreater(down["head"][2], 3 * asleep["head"][2])
        self.assertGreater(asleep["head"][1], down["head"][1] + 0.5)  # its neck lies stretched out before it
        for foot in ("fl_foot", "fr_foot", "bl_foot", "br_foot"):
            self.assertLess(asleep[foot][2], 0.1, foot)
        for time in (0.1, 0.4, 0.8):
            now = self.at(bones, walk, time * walk.long)
            along = {leg: now[f"{leg}_foot"][1] - leg_.hip[1] for leg, leg_ in kind.legs.items()}
            self.assertLess(abs(along["fl"] - along["bl"]), 0.35 * kind.step, time)

    def test_a_scorpion_stings_over_its_head(self):
        """The sting hit the ground under its own body. On its feet all eight of them stand, and a dead one lies on its back"""
        _, bones, every = next(one for one in self.ready if one[0].name == "Scorpion")
        rests, stings, dead = self.at(bones, every["cpause1"], 0), self.at(bones, every["ca1stab"], 0.5), self.at(bones, every["cdead"], 0.5)
        feet = [name for name in rests if name.endswith("_foot")]
        self.assertEqual(len(feet), 8)
        for foot in feet:
            self.assertLess(abs(rests[foot][2]), 0.05, foot)
        self.assertGreater(stings["tail7"][1] + 0.2, stings["head"][1] + 0.1)  # its sting is that far before the last joint
        self.assertGreater(stings["tail7"][1] - rests["tail7"][1], 0.3)
        self.assertGreater(min(dead[foot][2] for foot in feet), dead["body"][2])


class Made(unittest.TestCase):
    def test_a_pack_camel_and_its_driver(self):
        """Whoever drives, sells or hunts animals was one of them: "a goat herder" was a goat"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=6, height=6, rooms="an empty hall")
            for who in ("two pack camels", "a camel driver", "a goat", "a goat herder"):
                module.call("make_person", who=who, area="Hall")
            there = [(creatures.called(one), int(one["Race"])) for one in load_gff(module.files()["hall.git"])[0]["Creature List"]]
            self.assertEqual([name for name, _ in there], ["Pack Camel", "Pack Camel", "Camel Driver", "Goat", "Goat Herder"])
            self.assertEqual([race == farmyard.ANIMAL for _, race in there], [True, True, False, True, False])
            self.assertIn("a vermin", str(module.call("make_monster", hak="my_things", code="scorpion", name="Giant Scorpion")[0]))  # the small game has no row for them in racialtypes.2da
            self.assertEqual(int(load_gff(module.files().get("scorpion.utc") or all_files("my_things")["scorpion.utc"])[0]["Race"]), farmyard.VERMIN)

    def test_a_flock_stands_in_the_module(self):
        """The words that were refused before mean them once they are there: animals, without clothes, trade or talk"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=6, height=6, rooms="an empty hall")
            self.assertRegex(str(nearest.gap_of("sheep", gaps=nearest.ANIMALS)), r'The game has no sheep.*make_monster\(hak="my_things", code="sheep", name="Sheep"\)')
            for code, name in (("sheep", "Sheep"), ("lamb", "Black Lamb")):
                said = str(module.call("make_monster", hak="my_things", code=code, name=name)[0])
                self.assertIn("one of our own", said)
            module.call("make_person", who="a flock of six sheep grazes in the hall", area="Hall")
            files = module.files()
            flock = load_gff(files["hall.git"])[0]["Creature List"]
            self.assertEqual([(creatures.called(one), int(one["Race"]), str(one.get("Conversation") or "")) for one in flock], [("Sheep", farmyard.ANIMAL, "")] * 6)
            hak = all_files("my_things")
            table = Table(hak["appearance.2da"])
            row = dict(zip(table.columns, table.rows[int(flock[0]["Appearance_Type"])]))
            self.assertEqual((row["RACE"], row["MODELTYPE"], float(row["WALKDIST"])), ("sheep", "S", 0.8))
            large, small = (skeletons.written(hak[f"{code}.mdl"].decode("latin1"))[0] for code in ("sheep", "lamb"))
            self.assertEqual([bone.name for bone in small if bone.name.endswith("_foot")], [bone.name for bone in large if bone.name.endswith("_foot")])
            tall = [max(math.dist((0, 0, 0), bone.here) for bone in bones) for bones in (large, small)]
            self.assertAlmostEqual(tall[1] / tall[0], 0.6, 2)
            self.assertEqual(sorted(moves.found_in("sheep", None, hak)), sorted(ASKED))

    def test_whoever_herds_goats_brings_them_along(self):
        """Nobody has made a goat yet: it comes with the boy, in one preview and with one yes"""
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=6, height=6, rooms="an empty hall")
            module.yes()
            self.assertRegex(str(module.call("make_person", who="a boy herds two goats", area="Hall")[0]), r"SHOWN ONLY[\s\S]*'Goat'")
            self.assertFalse(module.haks())
            module.yes()
            self.assertEqual([creatures.called(one) for one in load_gff(module.files()["hall.git"])[0]["Creature List"]], ["Child", "Goat", "Goat"])
            self.assertIn("goat.mdl", all_files("my_things"))

    def test_pigs_in_a_farmyard_are_alive(self):
        """They were a thing to be modeled. One of ours roots in the earth, and a small one is much smaller than a sow"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=6, height=6, rooms="an empty hall")
            self.assertIn("roots in the earth", str(module.call("make_monster", hak="my_things", code="pig", name="Pig")[0]))
            module.call("make_person", who="three pink pigs", area="Hall")
            self.assertEqual([(creatures.called(one), int(one["Race"])) for one in load_gff(module.files()["hall.git"])[0]["Creature List"]], [("Pink Pig", farmyard.ANIMAL)] * 3)
            tall = [farmyard.animal(farmyard.KINDS["Pig"], words).size for words in ("a sow", "a piglet")]  # as long as the made-up game is open: its skin is a picture of the game
        self.assertEqual(tall, [1.0, 0.42])

    def test_a_cat_is_there_and_looks_as_it_is_called(self):
        """It was refused, with a cougar as the nearest"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=6, height=6, rooms="an empty hall")
            module.call("make_person", who="a black cat and two kittens", area="Hall")
            self.assertEqual(sorted((creatures.called(one), int(one["Race"])) for one in load_gff(module.files()["hall.git"])[0]["Creature List"]), [("Black Cat", farmyard.ANIMAL)] + [("Kitten", farmyard.ANIMAL)] * 2)
            tabby, black, small = (farmyard.animal(farmyard.KINDS["Cat"], words) for words in ("a stray cat", "a black cat", "a kitten"))
        self.assertEqual([tabby.size, small.size], [1.0, 0.55])
        self.assertGreater(sum(len(part.faces) for part in tabby.parts), sum(len(part.faces) for part in black.parts))  # the stripes

    def test_whoever_names_a_donor_gets_its_bones(self):
        """The way of before stays: a sheep of somebody's own, on the bones of a deer"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
            said = str(module.call("make_monster", hak="my_things", code="sheep", name="Sheep", moves_like="Wolf")[0])
            self.assertIn("It moves like", said)


if __name__ == "__main__":
    unittest.main()
