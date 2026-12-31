"""Tests of what a wish says of the way through a place. The areas are made up and have no ground, so every way is straight: neither the game nor the toolset is needed"""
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
import palette
import shelf
import ways

shelf.load()
import depths  # noqa: E402  the shelf knows where it stands
import yardstick
from demands import MISSING, THERE, WRONG  # noqa: E402

BEASTS = [{"resref": f"nw_{name.lower()}", "path": ["Humanoids", name], "tab": "Standard"} for name in ("Goblin", "Ogre", "Shaman")]
TRAPS = {0: yardstick.Trap(0, "spike", "minor", 7, 10, 10), 1: yardstick.Trap(1, "fire", "strong", 28, 12, 12), 2: yardstick.Trap(2, "frost", "deadly", 70, 14, 14)}


def packed(root, kind):
    out = io.BytesIO()
    gff.write(out, root, kind)
    return out.getvalue()


def level(folk=(), traps=(), tag="up", to=""):
    root = gff.Struct(0xFFFFFFFF)
    root["Creature List"] = gff.List([gff.Struct(4, FirstName=creatures.text(name), Tag=gff.CExoString(name), XPosition=gff.Float(x), YPosition=gff.Float(5.0)) for name, x in folk])
    root["TriggerList"] = gff.List([gff.Struct(1, TrapFlag=gff.Byte(1), TrapType=gff.Byte(row), XPosition=gff.Float(x), YPosition=gff.Float(5.0)) for row, x in traps])
    root["Door List"] = gff.List([gff.Struct(8, Tag=gff.CExoString(tag), LinkedTo=gff.CExoString(to), X=gff.Float(0.0), Y=gff.Float(5.0))])
    return packed(root, b"GIT ")


def module(rest=True, **levels):
    """They come in at the west side of "mine" """
    start = gff.Struct(0xFFFFFFFF, Mod_Entry_Area=gff.ResRef("mine"), Mod_Entry_X=gff.Float(0.0), Mod_Entry_Y=gff.Float(5.0))
    return {"module.ifo": packed(start, b"IFO "), **{f"{name}.are": packed(gff.Struct(0xFFFFFFFF, NoRest=gff.Byte(not rest), Tileset=gff.ResRef("none")), b"ARE ") for name in levels}, **{f"{name}.git": data for name, data in levels.items()}}


class Depths(unittest.TestCase):
    def setUp(self):
        for owner, name, made_up in ((yardstick.Yard, "traps", TRAPS), (yardstick.Yard, "dice", [10, 4]), (palette, "rows", lambda kind, files, haks=(): BEASTS if kind == "creature" else [])):
            self.enterContext(mock.patch.object(owner, name, made_up))

    def heard(self, wish):
        return [(one.words, one.kind, one.many, one.about) for one in demands.heard(wish) if depths.checks(one, {}, ())]

    def states(self, wish, files):
        return [depths.checks(one, files, ("mine", "zdeep"))[0] for one in demands.heard(wish) if depths.checks(one, {}, ())]

    def test_the_statue_stands_there_and_not_what_it_shows(self):
        """"A statue of a lion stands at the far end": it was looked for as "of a lion", and nothing is called so"""
        self.assertEqual([(one.words, one.about) for one in demands.heard("A mine. A statue of a lion stands at the far end.") if one.kind == "way"], [("at the far end", "A statue")])

    def test_the_words_for_it(self):
        self.assertEqual(self.heard("The entrance with a cart, four goblins, the last with a shaman, and at the end an ogre. Six traps, the deeper the harder, never on the way in. A place where one can rest"),
                         [("The entrance", "way", 1, ""), ("the last", "doing", 1, "a shaman"), ("at the end", "doing", 1, "an ogre"), ("the deeper the harder", "trap", 1, ""), ("never on the way in", "trap", 1, ""), ("where one can rest", "area", 1, "")])
        self.assertEqual(self.heard("An ogre at the end. The players can not rest"), [("at the end", "doing", 1, "An ogre"), ("The players can not rest", "area", 0, "")])
        self.assertEqual(self.heard("Two guards at the entrance, an ogre at the end of the table, the entrance hall"), [])

    def test_who_waits_at_the_end(self):
        wish = "an ogre at the end"
        self.assertEqual(self.states(wish, module(mine=level([("Goblin", 40), ("Ogre", 38)]))), [THERE])
        self.assertEqual(self.states(wish, module(mine=level([("Goblin", 40), ("Ogre", 5)]))), [WRONG])
        self.assertEqual(self.states(wish, module(mine=level([("Goblin", 40)]))), [MISSING])
        below = level([("Goblin", 20)], tag="down", to="up")
        self.assertEqual(self.states(wish, module(mine=level([("Ogre", 40)], to="down"), zdeep=below)), [WRONG])  # it goes on below
        self.assertEqual(self.states("four goblins, the last with a shaman", module(mine=level([("Goblin", 10), ("Goblin", 30), ("Shaman", 28)]))), [THERE])
        self.assertEqual(self.states("four goblins, the last with a shaman", module(mine=level([("Goblin", 10), ("Goblin", 30), ("Shaman", 8)]))), [WRONG])

    def test_what_stands_at_the_end(self):
        """"at the end" was heard of people only, so of a treasure chamber there a bare "end" was left that nobody could check"""
        chest = lambda x: packed(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([gff.Struct(4, FirstName=creatures.text("Goblin"), XPosition=gff.Float(40.0), YPosition=gff.Float(5.0))]),
                                 "Placeable List": gff.List([gff.Struct(9, LocName=creatures.text("Chest"), Tag=gff.CExoString("CHEST"), X=gff.Float(x), Y=gff.Float(5.0))]),
                                 "Door List": gff.List([gff.Struct(8, Tag=gff.CExoString("up"), LinkedTo=gff.CExoString(""), X=gff.Float(0.0), Y=gff.Float(5.0))])}), b"GIT ")
        for wish in ("a cave, a treasure chamber at the end with a chest", "a chest at the end", "at the end stands a chest"):
            self.assertEqual(self.heard(wish), [("at the end", "way", 1, "a chest")], wish)
            self.assertEqual([self.states(wish, module(mine=chest(x))) for x in (38.0, 5.0)], [[THERE], [WRONG]], wish)

    def test_traps_get_harder(self):
        wish = "three traps, the deeper the harder"
        self.assertEqual(self.states(wish, module(mine=level(traps=[(2, 30), (0, 10), (1, 20)]))), [THERE])
        self.assertEqual(self.states(wish, module(mine=level(traps=[(0, 30), (2, 10), (1, 20)]))), [WRONG])
        self.assertEqual(self.states(wish, module(mine=level(traps=[(1, 30), (1, 10)]))), [WRONG])  # all alike
        self.assertEqual(self.states(wish, module(mine=level(traps=[(2, 30)], to="down"), zdeep=level(traps=[(0, 10)], tag="down", to="up"))), [WRONG])  # a level deeper is deeper, however near its stairs
        self.assertEqual(self.states(wish, module(mine=level())), [MISSING])

    def test_no_trap_where_they_come_in(self):
        self.assertEqual([self.states("traps, but never on the way in", module(mine=level(traps=[(0, x)]))) for x in (3, 20)], [[WRONG], [THERE]])

    def test_the_entrance_and_a_rest(self):
        self.assertEqual(self.states("the entrance", module(mine=level())), [THERE])
        self.assertEqual([self.states("a shrine where one can rest", module(rest, mine=level())) for rest in (True, False)], [[THERE], [WRONG]])

    def test_areas_in_the_order_in_which_one_comes_to_them(self):
        files = module(zdeep=level(tag="down", to="up"), mine=level(to="down"), alone=level(tag="far"))
        self.assertEqual(ways.before(files), {"mine": 0, "zdeep": 1})
        self.assertEqual(ways.before({}), {})


if __name__ == "__main__":
    unittest.main()
