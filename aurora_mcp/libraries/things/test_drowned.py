"""Tests of what stands in a drowned temple and by the water, of sizes in words, and of figures of stone. Neither the game nor the toolset is needed"""
import io
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)
from nwn import gff

import creatures
import demands
import shelf

shelf.load()
import footprint  # noqa: E402  the shelf knows where they stand
import glb  # noqa: E402
import maker  # noqa: E402
import wished  # noqa: E402
from PIL import Image  # noqa: E402
from demands import MISSING, THERE  # noqa: E402


def standing(*sentences):
    """An area with a thing of ours for each of these sentences"""
    root, files = gff.Struct(0xFFFFFFFF), {}
    rows = []
    for n, sentence in enumerate(sentences):
        one, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
        one["Comment"] = gff.CExoString(footprint.with_wish("", sentence))
        gff.write(out, one, b"UTP ")
        files[f"thing{n}.utp"] = out.getvalue()
        rows.append(gff.Struct(9, LocName=creatures.text(f"Number {n}"), Tag=gff.CExoString("X"), Appearance=gff.Dword(6), TemplateResRef=gff.ResRef(f"thing{n}")))
    root["Placeable List"] = gff.List(rows)
    out = io.BytesIO()
    gff.write(out, root, b"GIT ")
    return {**files, "mine.git": out.getvalue()}


class Drawn(base.WithToolset):
    def setUp(self):
        super().setUp()
        for one in self.materials()[:2]:  # gray noise for the pictures of the game, which GitHub doesn't have
            one.start()
            self.addCleanup(one.stop)


class Shapes(Drawn):
    def test_each_has_its_words(self):
        for words, shape in (("six cracked marble pillars", "cracked pillar"), ("an amphora", "amphora"), ("two amphorae", "amphora"), ("a pot", "pot"), ("fishing nets hung up to dry", "drying nets"), ("nets that hang to dry between two poles", "drying nets"),
                             ("skulls on poles", "skull pole"), ("a stake with a skull on top", "skull pole"), ("a black stone idol with the head of an octopus", "octopus idol"), ("a statue of a sea god with tentacles instead of a beard", "octopus idol"),
                             ("an idol", "idol"), ("a boardwalk over wet ground", "boardwalk"), ("a broken bridge", "broken bridge"), ("pink water lilies", "water lilies"), ("a golden crown", "crown"), ("a pillar", "pillar"), ("a post", "post")):
            wish = maker.understood(words)
            self.assertEqual((wish.shape, wish.unused), (shape, ""), words)

    def test_what_it_is_made_of_stays_and_lilies_bloom_in_their_color(self):
        self.assertEqual(maker.understood("a black stone idol with the head of an octopus").main, "black stone")
        for words in ("lilies on the water", "white lilies on the pond", "water lilies on the lake", "lily pads"):
            self.assertEqual(maker.understood(words).shape, "water lilies", words)
        self.assertEqual([one.words for one in wished.by_name("Fetch three swamp lilies. There are lilies on the water.")], ["lilies on the water"])  # it broke over the first, and heard neither
        lilies = maker.understood("pink water lilies")
        self.assertEqual((lilies.main, lilies.trim), ("", "pink porcelain"))
        self.assertEqual(maker.title_of(maker.understood("a black pearl")), "Black Pearl")

    def test_they_stand_on_the_ground_and_are_as_large_as_they_say(self):
        for name, over, under in (("cracked pillar", 3.3, 0.1), ("amphora", 1.15, 0.05), ("drying nets", 2.2, 0.3), ("skull pole", 2.4, 0.3), ("octopus idol", 2.4, 0.05), ("boardwalk", 0.5, 0.3), ("broken bridge", 1.6, 0.3), ("water lilies", 0.25, 0.05), ("crown", 0.2, 0.02)):
            low, high = glb.box(maker.made(f"a {name}")[0])
            self.assertTrue(-under <= low[2] <= 0.08 and high[2] <= over, (name, low, high))

    def test_a_shipwreck_a_garden_bed_and_ivy_on_a_pillar(self):
        for words, shape in (("a shipwreck", "shipwreck"), ("the wreck of an old ship", "shipwreck"), ("a stranded galleon", "shipwreck"), ("a boat", "boat"), ("2 herb beds", "garden bed"), ("a raised bed with cabbages", "garden bed"), ("a vegetable patch", "garden bed"),
                             ("a bed", "bed"), ("a pillar covered with ivy", "ivy pillar"), ("a stone column overgrown with vines", "ivy pillar"), ("a cracked pillar", "cracked pillar")):
            self.assertEqual(maker.understood(words).shape, shape, words)
        leaves = Image.effect_noise((64, 64), 40).convert("RGBA")
        self.enterContext(mock.patch.object(maker.shapebox.gamepictures, "opened", lambda name, haks=(): leaves))  # with a page of leaves that is made up
        for name, size in (("shipwreck", (5.6, 12.5, 6.0)), ("garden bed", (1.3, 2.6, 0.62)), ("ivy pillar", (1.1, 1.1, 3.6))):
            low, high = glb.box(maker.made(f"a {name}")[0])
            self.assertTrue((-0.95 if name == "shipwreck" else -0.35) <= low[2] <= 0.08, (name, low))  # the bow of the wreck lies deep
            for axis, much in enumerate(size):
                self.assertTrue(0.7 * much < high[axis] - low[axis] < 1.35 * much, (name, axis, low, high))

    def test_the_engine_hears_how_large_a_thing_will_be(self):
        """A shipwreck of 12 m took the first spot at the water and lay across the door of the lighthouse"""
        self.assertTrue(11 < shelf.broad("a shipwreck by the sea") < 14, shelf.broad("a shipwreck by the sea"))
        self.assertTrue(0 < shelf.broad("a box") < 2, shelf.broad("a box"))

    def test_a_boardwalk_is_as_long_as_it_shall_be(self):
        low, high = glb.box(maker.made("a boardwalk 8 m long")[0])
        self.assertTrue(7.8 < high[0] - low[0] < 8.3 and high[1] - low[1] < 2.2, (low, high))


class Sizes(Drawn):
    def test_a_size_in_words(self):
        for words, axis, meters in (("a statue 4 m high", 2, 4), ("a fountain three meters wide", 0, 3), ("a two-meter high cage", 2, 2), ("a red ball two and a half meters wide", 0, 2.5), ("a statue of a king twice as tall as a man", 2, 3.6),
                                    ("a stone as tall as a man", 2, 1.8), ("a pillar three times as high as a man", 2, 5.4), ("a waist-high wall", 2, 1.0), ("a marble statue ten feet tall", 2, 3.05)):
            self.assertAlmostEqual(maker.understood(words).size[axis], meters, 1, words)

    def test_a_statue_as_big_as_a_house_is_one(self):
        """The space before the size got lost, so nobody knew "a statue6 m high", and the wish got a house"""
        for words, meters in (("a statue as big as a house", 6), ("a statue as tall as a tower", 12), ("a statue of a king, as tall as a tree", 7)):
            self.assertAlmostEqual(maker.understood(words).size[2], meters, 1, words)
        self.assertIn("Nobody said whom it shows, so it is a king", (told := lambda words: maker.told_of(wish := maker.understood(words), maker.recipes.SHAPES[wish.shape], wish.size))("a statue as big as a house"))
        self.assertNotIn("Nobody said", told("a statue of a king 4 m high"))

    def test_what_stands_before_something_is_not_that(self):
        """Two statues before the well were a well"""
        for words, shape in (("two statues of kings before the well", "king statue"), ("a barrel before the well", "barrel"), ("a well", "well")):
            self.assertEqual(maker.understood(words).shape, shape, words)

    def test_a_statue_of_nobody_needs_a_size(self):
        """Without one the game has enough of them"""
        self.assertEqual([maker.understood(words).shape for words in ("a statue 4 m high", "a statue of a god, 3.6 m high", "two statues of a goddess 4 m high")], ["king statue", "king statue", "woman statue"])
        for words in ("a statue", "a statue of a god", "a statue of a griffin 4 m high"):
            with self.assertRaises(ValueError, msg=words):
                maker.understood(words)


class InAWish(Drawn):
    def setUp(self):
        super().setUp()
        for what, name, its in ((demands, "HEARS", [wished.hears]), (demands, "WHOLE", [wished.measured, wished.carved, wished.raised, wished.by_name]), (demands, "CHECKS", [wished.as_large, wished.checks])):
            here = mock.patch.object(what, name, its)
            here.start()
            self.addCleanup(here.stop)

    def asked(self, wish):
        return {one.words: (one.many, call[1] if (call := re.search(r'what="([^"]+)"', one.how)) else "") for one in demands.heard(wish) if one.kind == "thing" and not one.about}

    def states(self, wish, *there):
        return {one.words: one.state for one in demands.checked(demands.heard(wish), standing(*there), ("mine",)) if one.kind}

    def test_the_size_belongs_to_the_thing(self):
        """A man stood in the temple, twice as tall as whom the statue should be"""
        for wish, what, call in (("A statue 4 m high stands in the middle.", "A statue", "A statue 4 m high in the middle"), ("There is a statue of a god, twice as tall as a man.", "a statue of a god", "a statue of a god twice as tall as a man"),
                                 ("There is a fountain three meters wide.", "a fountain", "a fountain three meters wide"), ("There is a waist-high wall.", "a waist-high wall", "a waist-high wall")):
            self.assertEqual(self.asked(wish), {what: (1, call)}, wish)
        self.assertEqual(self.asked("There is a statue of an eagle as big as a house."), {"a statue of an eagle": (1, "a statue of an eagle")})  # no house
        self.assertEqual([one.state for one in demands.checked(wished.measured("a statue of an eagle as big as a house"), standing("a chest"), ("mine",)) if one.kind == "looks"], [demands.MISSING])
        for wish in ("An ogre three meters tall guards the door.", "The tower is 30 m high."):
            self.assertEqual(wished.measured(wish), [], wish)

    def test_the_size_is_looked_at(self):
        wish = "A pillar 5 m high stands in the middle."
        self.assertEqual(self.states(wish, "a pillar 5 m high")["5 m high"], THERE)
        self.assertEqual(self.states(wish, "a pillar")["5 m high"], MISSING)

    def test_what_nobody_else_knows_is_heard_anywhere(self):
        for wish, said in (("Six cracked pillars hold the roof.", {"Six cracked pillars": (6, "Six cracked pillars")}), ("Skulls on poles stand by the path.", {"Skulls on poles": (2, "2 Skulls on poles by the path")}), ("A shore with fishing nets hung up to dry.", {"fishing nets hung up to dry": (1, "fishing nets hung up to dry")}),
                           ("An idol with the head of an octopus.", {"An idol with the head of an octopus": (1, "An idol with the head of an octopus")}), ("A boardwalk leads over the wet ground.", {"A boardwalk": (1, "A boardwalk")}), ("Water lilies.", {"Water lilies": (1, "Water lilies")}),
                           ("A pillar of smoke rises.", {}), ("He is a pillar of the community.", {})):
            self.assertEqual(self.asked(wish), said, wish)
        self.assertEqual(self.states("Six cracked pillars hold the roof.", *["cracked pillar"] * 6)["Six cracked pillars"], THERE)
        self.assertEqual(self.states("Six cracked pillars hold the roof.", *["cracked pillar"] * 5)["Six cracked pillars"], MISSING)

    def test_a_pearl_and_its_pedestal_are_one_call(self):
        for wish, pearl, stand, call in (("A black pearl on a pedestal.", "A black pearl", "a pedestal", "A black pearl on a pedestal"), ("On a marble pedestal lies a golden crown.", "a golden crown", "a marble pedestal", "a golden crown on a marble pedestal")):
            self.assertEqual(self.asked(wish), {pearl: (1, call), stand: (1, call)}, wish)
            self.assertEqual({self.states(wish, call)[words] for words in (pearl, stand)}, {THERE}, wish)
            self.assertEqual({self.states(wish, "a pot")[words] for words in (pearl, stand)}, {MISSING}, wish)
        self.assertEqual(self.asked("A priest on a pedestal speaks."), {})

    def test_lions_of_stone_are_no_lions(self):
        """They were two lions that guarded the gate, and a king of bronze had climbed a pedestal"""
        for wish, what, many, call in (("Two stone lions stand before the gate.", "Two stone lions", 2, "2 statues of a lion, of stone, before the gate"), ("Two stone lions guard the gate.", "Two stone lions", 2, "2 statues of a lion, of stone, before the gate"),
                                       ("A gate, flanked by two stone lions.", "two stone lions", 2, "2 statues of a lion, of stone"), ("A marble angel weeps over the grave.", "A marble angel", 1, "a statue of an angel, of marble, before the grave"),
                                       ("A bronze king on a pedestal.", "A bronze king", 1, "a statue of a king, of bronze"), ("A granite knight watches over the square.", "A granite knight", 1, "a statue of a knight, of granite"),
                                       ("A square with a bronze horse.", "a bronze horse", 1, "a statue of a horse, of bronze"), ("A fountain with four stone dolphins.", "four stone dolphins", 4, "4 statues of a dolphin, of stone"), ("A square with a bronze eagle.", "a bronze eagle", 1, "a statue")):
            self.assertEqual(self.asked(wish).get(what), (many, call), wish)
        self.assertEqual(self.states("Two stone lions guard the gate.", *["2 statues of a lion, of stone, before the gate"] * 2)["Two stone lions"], THERE)
        for wish in ("A stone giant guards the bridge.", "A stone golem watches the door.", "A bronze dragon sleeps in the cave.", "A wood elf stands before the gate.", "A golden lion sleeps in the grass.", "An iron guard stands at the door.", "The Stone Lion inn is full.", "A stone lion tavern."):
            self.assertEqual(wished.carved(wish), [], wish)

    def test_nothing_of_it_is_left_over(self):
        for wish in ("Two stone lions guard the gate.", "A bronze king on a pedestal.", "Six cracked pillars hold the roof.", "A statue of a god, twice as tall as a man."):
            self.assertEqual([one.words for one in demands.heard(wish) if not one.kind], [], wish)


if __name__ == "__main__":
    unittest.main()
