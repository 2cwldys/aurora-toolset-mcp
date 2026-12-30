"""Tests of traps, loot and levels in a wish. The areas are made up, neither the game nor the toolset is needed"""
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff

import creatures
import demands
import shelf

shelf.load()
import spoils  # noqa: E402  the shelf knows where it stands
from demands import MISSING, THERE, WRONG  # noqa: E402


def chest(**own):
    return gff.Struct(9, LocName=creatures.text("Chest"), HasInventory=gff.Byte(1), Useable=gff.Byte(1), Static=gff.Byte(0),
                      VarTable=gff.List([gff.Struct(0, Name=gff.CExoString(name), Type=gff.Dword(3), Value=gff.CExoString(str(value))) for name, value in own.items()]))


def area(*chests, traps=0):
    root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
    root["Placeable List"] = gff.List([*chests])
    root["TriggerList"] = gff.List([gff.Struct(1, TrapFlag=gff.Byte(1)) for _ in range(traps)])
    gff.write(out, root, b"GIT ")
    return {"mine.git": out.getvalue()}


class Spoils(unittest.TestCase):
    def heard(self, wish):
        return [(one.words, one.kind, one.many) for one in demands.heard(wish) if one.kind in ("trap", "loot")]

    def states(self, wish, files):
        return [spoils.checks(one, files, ("mine",)) for one in spoils.hears(wish)]

    def test_the_words_for_it(self):
        self.assertEqual(self.heard("An old mine for a party of level 5. Six traps, and five chests with loot that fits, the best one at the end"),
                         [("for a party of level 5", "loot", 1), ("Six traps", "trap", 6), ("loot that fits", "loot", 1), ("the best one", "loot", 1)])
        self.assertEqual(self.heard("A cave for a level 5 party of four"), [("for a level 5 party of four", "loot", 1)])
        self.assertEqual(self.heard("a crypt without traps"), [("without traps", "trap", 0)])
        self.assertEqual(self.heard("a trap door"), [])

    def test_one_call_brings_all_of_it(self):
        self.assertEqual({one.how for one in spoils.hears("A mine. Six traps, the deeper the harder. It is for level 5.")}, {'grade(area="AREA", what="Six traps, the deeper the harder. It is for level 5.")'})

    def test_traps_are_counted(self):
        self.assertEqual(self.states("six traps", area(traps=6)), [(THERE, "")])
        self.assertEqual(self.states("six traps", area(traps=2)), [(MISSING, "2 of 6")])
        self.assertEqual(self.states("no traps", area(traps=2))[0][0], WRONG)
        self.assertEqual(self.states("two fire traps", area(traps=2)), [None])  # which kind they are, nobody can tell from here

    def test_an_item_of_their_own(self):
        """It has to be in the module, to have magic, and somebody has to have it"""
        self.assertEqual(self.heard("the best one with the ogre: a magic hammer of our own called Deepsong"), [("the best one", "loot", 1), ("a magic hammer of our own called Deepsong", "loot", 1)])
        self.assertEqual(self.heard("a smith with a hammer, a ring of candles"), [])
        def uti(*magic):
            out = io.BytesIO()
            gff.write(out, gff.Struct(0xFFFFFFFF, LocalizedName=creatures.text("Hammer Deepsong"), BaseItem=gff.Int(5), PropertiesList=gff.List([gff.Struct(0, PropertyName=gff.Word(one)) for one in magic])), b"UTI ")
            return {"deepsong.uti": out.getvalue()}
        filled = area(gff.Struct(9, LocName=creatures.text("Chest"), ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("deepsong"))])))
        with mock.patch.object(spoils.wardrobe, "base_items", lambda haks: {5: {"label": "warhammer"}}):
            for files, state in ((filled | uti(6), THERE), (filled | uti(), MISSING), (area(chest()) | uti(6), MISSING)):
                self.assertEqual(self.states("a magic hammer of our own", files)[0][0], state)

    def test_an_item_with_magic_has_a_call_that_is_ready(self):
        """The hint said "its name" and effects=[...]: whoever has to guess the words of an effect makes none"""
        how = lambda wish: next(one.how for one in demands.heard(wish) if one.kind == "loot")
        self.assertEqual(how("Among the bones glows a magic sword."), 'make_thing(what="a sword", name="Magic Sword", area="AREA"), then edit_blueprint(name="Magic Sword", kind="item", effects=[{"effect": "Enhancement Bonus", "value": "+1"}])')
        self.assertEqual(how("There lies a helmet that sees the invisible."), 'make_thing(what="a steel helmet", name="Helmet That Sees The Invisible", area="AREA"), then edit_blueprint(name="Helmet That Sees The Invisible", kind="item", effects=[{"effect": "True Seeing"}])')
        self.assertIn('{"effect": "Damage Resistance > Fire", "value": "Resist 10/-"}', how("There lies a shield against fire."))
        self.assertIn('make_thing(what="a hammer", name="Deepsong"', how("There lies a magic hammer of our own called Deepsong."))
        self.assertIn("make_thing(what=\"a ring\", name=\"its name\")", how("There lies a magic ring."))  # which make_thing can't lay down
        self.assertEqual(self.heard("two guards with shields against the wall"), [])

    def test_loot_and_its_level(self):
        good = area(chest(AU_LOOT="good", AU_LEVEL=5), chest(AU_LOOT="best", AU_LEVEL=5))
        self.assertEqual(self.states("loot for level 5, the best one at the end", good), [(THERE, "")] * 3)
        self.assertEqual(self.states("for level 8", good), [(WRONG, "made for level 5")])
        self.assertEqual([state for state, _ in self.states("loot for level 5, the best one at the end", area(chest()))], [MISSING] * 3)
        parts = lambda *those: self.states("for level 5", area(*(chest(AU_LOOT="good", AU_LEVEL=level) for level in those)))
        self.assertEqual(parts(4, 5, 6, 7), [(THERE, "")])  # harder from room to room, as it was wished: that is for level 5
        self.assertEqual((parts(5, 9), parts(6, 7)), ([(WRONG, "made for level 5, 9")], [(WRONG, "made for level 6, 7")]))

    def test_whoever_fights_there_shall_fit_the_level_too(self):
        """Without previews the goblins stay as the palette has them, for nobody can tell who is new. So the review says it, and with which words they are changed, too"""
        foe = lambda name, cr, x: gff.Struct(4, FirstName=creatures.text(name), FactionID=gff.Word(1), ChallengeRating=gff.Float(cr), XPosition=gff.Float(x), YPosition=gff.Float(5.0))
        root = demands.opened(area(chest(AU_LOOT="good", AU_LEVEL=5))["mine.git"])
        for crs, state, why in (((0.25, 0.25), WRONG, 'its fights suit level 1. To make them fit, too, say so in what: "also the Goblin and the Goblin Chief". Leave out whoever is the user\'s own work'), ((4.0, 6.0), THERE, "")):
            root["Creature List"] = gff.List([foe("Goblin", crs[0], 5.0), foe("Goblin Chief", crs[1], 60.0)])
            out = io.BytesIO()
            gff.write(out, root, b"GIT ")
            self.assertEqual(self.states("a mine for level 5", {"mine.git": out.getvalue()}), [(state, why)])
        root["Placeable List"] = gff.List([])
        out = io.BytesIO()
        gff.write(out, root, b"GIT ")
        self.assertEqual(self.states("a mine for level 9", {"mine.git": out.getvalue()})[0][0], MISSING)

    def test_the_only_fight_of_a_place_may_be_a_hard_one(self):
        """Three wolves and a bigger one, for level 3: grade found nothing to change, and the review called them wrong. So they were changed after all"""
        root = demands.opened(area()["mine.git"])
        def state(*heaps):
            root["Creature List"] = gff.List([gff.Struct(4, FirstName=creatures.text("Wolf"), FactionID=gff.Word(1), ChallengeRating=gff.Float(cr), XPosition=gff.Float(x), YPosition=gff.Float(5.0)) for x, crs in heaps for cr in crs])
            out = io.BytesIO()
            gff.write(out, root, b"GIT ")
            return self.states("a cave for level 3", {"mine.git": out.getvalue()})[0]
        self.assertEqual(state((5.0, (1.0, 1.0, 1.0, 3.0))), (THERE, ""))  # as hard as one of 5.6, and nothing needs a mark
        self.assertEqual(state((5.0, (1.0, 1.0, 1.0, 3.0)), (60.0, (1.0, 1.0, 1.0, 3.0)))[0], MISSING)  # twice so hard
        self.assertEqual(state((5.0, (9.0,)))[0], MISSING)
        self.assertEqual(state(), (MISSING, "nothing there was made for a level"))


if __name__ == "__main__":
    unittest.main()
