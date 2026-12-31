"""Tests of what lies in one chest because somebody said so. The palette and the area are made up, neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff

import creatures
import demands
import ready
import shelf

shelf.load()
import stash  # noqa: E402  the shelf knows where it stands
from demands import MISSING, THERE  # noqa: E402

text = creatures.text


def item(name, *magic):
    return stash.written(gff.Struct(0xFFFFFFFF, LocalizedName=text(name), BaseItem=gff.Int(1), StackSize=gff.Word(1), PropertiesList=gff.List([gff.Struct(0, PropertyName=gff.Word(one)) for one in magic])))


GAME = {"nw_it_gold001.uti": item("Gold Piece"), "book.uti": item("Old Book"), "sword.uti": item("Longsword"), "sword1.uti": item("Longsword +1", 6), "ruby.uti": item("Ruby")}
PALETTE = [("ruby", "Ruby", "Miscellaneous > Gems", 20, False), ("sword", "Longsword", "Weapons > Longswords", 30, False), ("sword1", "Longsword +1", "Weapons > Longswords", 90, True)]


class Yard:
    prices = (100, 200)

    def __init__(self, haks):
        self.get = GAME.get

    def dearest(self, level):
        return 100 * level


def chest(name="Chest", x=0.0, **more):
    return gff.Struct(9, LocName=text(name), Tag=gff.CExoString(name), HasInventory=gff.Byte(1), Useable=gff.Byte(1), Static=gff.Byte(0), X=gff.Float(x), Y=gff.Float(0.0), **more)


def somebody(name, x=0.0):
    return gff.Struct(4, FirstName=text(name), Tag=gff.CExoString(name.upper()), XPosition=gff.Float(x), YPosition=gff.Float(0.0))


class Stash(unittest.TestCase):
    def setUp(self):
        for where, name, value in ((stash.yardstick, "Yard", Yard), (stash.hoard, "of_the_palette", lambda haks: PALETTE), (stash.palette, "rows", lambda *_: [{"tab": "Standard", "path": ["Books", "Old Book"], "resref": "book"}])):
            self.enterContext(mock.patch.object(where, name, value))
        self.root = gff.Struct(0xFFFFFFFF, **{"Placeable List": gff.List([chest(x=2.0), chest("Strongbox", 30.0)]), "Creature List": gff.List([somebody("Mill Reeve"), somebody("Cave Troll", 29.0)]),
                                              "Door List": gff.List([])})

    def put(self, what):
        return stash.Stash(what).put(self.root, "mill", "Mill", {}, (), 2)

    def test_what_is_said_is_taken_out_of_the_sentence(self):
        said = stash.Stash("a locked chest holds gold and a letter that says that the mill burns tonight; the reeve has the key, for level 5")
        self.assertEqual((len(said.holds), len(said.keys), said.rest), (1, 1, "for level 5"))
        for what in ("make this fit for a level 5 party, the chest at the back is the best one", "better loot", "three traps in the first chamber and one on the chest, no gas", "how hard is it?", "fill the chests again after 20 minutes"):
            self.assertFalse(stash.Stash(what), what)  # that is for the level
            self.assertEqual(stash.Stash(what).rest, what)

    def test_a_locked_chest_its_letter_and_its_key(self):
        new, told = self.put("a locked strongbox holds gold, gems and a letter that says that the mill burns tonight; the reeve has the key")
        box, reeve = self.root["Placeable List"][1], self.root["Creature List"][0]
        self.assertEqual((int(box["Locked"]), str(box["KeyName"]), str(stash.load_gff(new[f"{reeve['ItemList'][0]['InventoryRes']}.uti"])[0]["Tag"])), (1, "KEY_MILL", "KEY_MILL"))
        names = [str(one["InventoryRes"]) for one in box["ItemList"]]
        self.assertEqual(names, ["gold_mill", "ruby", "letter_mill"])
        letter = stash.load_gff(new["letter_mill.uti"])[0]
        self.assertIn("the mill burns tonight", next(iter(letter["Description"].entries.values())))
        self.assertIn("Mill Reeve has the key", "\n".join(told))
        self.assertNotIn("ItemList", self.root["Placeable List"][0])

    def test_a_weapon_with_a_name_lies_beside_whom_was_named(self):
        new, _ = self.put("a chest beside the troll holds a magic sword called Frostbite")
        self.assertEqual([str(one["InventoryRes"]) for one in self.root["Placeable List"][1]["ItemList"]], ["frostbite"])
        fields = stash.load_gff(new["frostbite.uti"])[0]
        self.assertEqual((creatures.called(fields), len(fields["PropertiesList"])), ("Frostbite", 1))

    def test_said_twice_it_lies_there_once(self):
        for _ in range(2):
            self.put("a chest beside the troll holds a magic sword called Frostbite")
        self.assertEqual(len(self.root["Placeable List"][1]["ItemList"]), 1)

    def test_what_is_missing_is_said(self):
        for what, why in (("a locked chest holds gold; the bishop has the key", "Nobody in Mill is called 'bishop'"), ("a chest holds a magic trumpet called Doom", "no trumpet"), ("a chest beside the king holds gold", "'king'")):
            with self.assertRaisesRegex(ValueError, f"(?s){why}.*Nothing was changed"):
                self.put(what)
        self.root["Placeable List"] = gff.List([])
        with self.assertRaisesRegex(ValueError, "has no chest"):
            self.put("a chest holds gold")

    def test_the_hardest_trap_to_find(self):
        trap = lambda x, hard: gff.Struct(1, Tag=gff.CExoString("trap"), TrapFlag=gff.Byte(1), TrapDetectDC=gff.Byte(hard), XPosition=gff.Float(x), YPosition=gff.Float(0.0))
        door = lambda name, x: gff.Struct(8, Tag=gff.CExoString(name), X=gff.Float(x), Y=gff.Float(0.0))
        self.root["TriggerList"], self.root["Door List"] = gff.List([trap(1.0, 20), trap(50.0, 15)]), gff.List([door("mill_to_yard", 0.0), door("mill_to_secretwayout", 52.0)])
        said = stash.Stash("a trap before each way out, for level 4, and the one before the secret way out is the hardest to find")
        self.assertEqual(said.rest, "a trap before each way out, for level 4")
        said.after(self.root, "Mill")
        self.assertEqual([int(one["TrapDetectDC"]) for one in self.root["TriggerList"]], [20, 25])
        self.root["TriggerList"].pop()
        with self.assertRaisesRegex(ValueError, "Mill has no trap at 'secret way out'"):  # one at the other end of the area is not the one that was meant
            said.after(self.root, "Mill")

    # ---- in a wish
    def calls(self, wish, kind):
        return [call for one in demands.heard(wish) if one.kind == kind for call in ready.calls(one.how)]

    def test_a_wish_gets_the_whole_call(self):
        wish = "A locked strongbox with gold and a note that says that the bridge burns tonight. A robber captain leads them. A bound miller tells the player where the key is."
        self.assertIn(("grade", {"area": "AREA", "what": "a locked strongbox holds gold and a note that says that the bridge burns tonight; the robber captain has the key"}), self.calls(wish, "loot"))
        calls = self.calls("In a cellar a chest beside the troll holds a magic sword called Frostbite.", "loot")
        self.assertEqual([(tool, given["what"]) for tool, given in calls], [("furnish", "a chest"), ("grade", "a chest beside the troll holds a magic sword called Frostbite")])

    def test_a_chest_holds_something_and_somebody_has_the_key(self):
        """"A locked chest holds 200 gold, and the miller has the key" was the sentence that grade asks for, and in a wish nobody heard it"""
        wish = "A mill. A miller stands at the door. A locked chest holds 200 gold, and the miller has the key."
        gold, key = (next(one for one in demands.heard(wish) if one.kind == "loot" and one.words == words) for words in ("200 gold", "miller has the key"))
        self.assertIn(("grade", {"area": "AREA", "what": "a locked chest holds 200 gold; the miller has the key"}), ready.calls(gold.how))
        self.assertEqual(ready.calls(gold.how)[0], ready.calls(key.how)[0])
        self.root["Creature List"] = gff.List([somebody("Old Miller", 3)])
        out = lambda new=(): {"mill.git": stash.written(self.root, b"GIT ")} | dict(new)
        self.assertEqual(stash.checks(key, out(), ("mill",))[0], MISSING)
        new, _ = self.put("a locked chest holds 200 gold; the miller has the key")
        self.assertEqual([stash.checks(one, out(new), ("mill",))[0] for one in (gold, key)], [THERE, THERE])

    def test_each_level_gets_only_its_own_traps(self):
        wish = "A cellar with two levels for level 6. On the first level lie two traps in the corridor. On the second level lie five traps before the chests."
        some = [demands.Demand(words, "trap", many, start=wish.index(words), place=place, how=f'grade(area="AREA", what="{wish}")') for words, many, place in (("two traps", 2, "Cellar"), ("five traps", 5, "Cellar, Second Level"))]
        first, second = (one.how for one in stash.each_its_own(wish, some, " for level 6"))
        self.assertTrue("two traps" in first and "five traps" not in first, first)
        self.assertTrue("five traps" in second and "two traps" not in second, second)
        self.assertIn("level 6", second)

    def test_whether_it_came_true(self):
        wish = "A strongbox with gold and a note that says that the bridge burns tonight."
        one = next(one for one in demands.heard(wish) if one.kind == "loot")
        out = lambda: {"mill.git": stash.written(self.root, b"GIT ")}
        self.assertEqual(stash.checks(one, out(), ("mill",))[0], MISSING)
        new, _ = self.put("a strongbox holds gold and a note that says that the bridge burns tonight")
        self.assertEqual(stash.checks(one, out() | new, ("mill",))[0], THERE)


    def test_what_lies_on_the_ground_is_there(self):
        """"Among the bones glows a magic sword": it lay there, the review looked only into chests, and each round made it once more"""
        one = next(one for one in demands.heard("Among the bones glows a magic sword.") if one.kind == "loot")
        out = lambda: {"mill.git": stash.written(self.root, b"GIT ")}
        self.assertEqual(stash.checks(one, out(), ("mill",))[0], MISSING)
        self.root["List"] = gff.List([gff.Struct(0, TemplateResRef=gff.ResRef("magic_sword"), LocalizedName=creatures.text("Magic Sword"), BaseItem=gff.Int(1))])
        self.assertEqual(stash.checks(one, out(), ("mill",))[0], THERE)

    def test_a_trap_without_a_level_has_a_second_try(self):
        how = next(one.how for one in demands.heard("A cellar with a chest. A trap lies before it.") if one.kind == "trap")
        self.assertEqual([call[1]["what"].endswith("for level 3") for line in how.split("\n") for call in ready.calls(line)], [False, True])


    def test_what_lies_in_a_chest_is_heard_in_other_orders_too(self):
        for wish, what in (("In a locked chest lie a golden ring and 200 gold.", "a locked chest holds a golden ring and 200 gold"), ("A yard with a chest in the corner, which holds a map.", "a chest holds a map"),
                           ("In the cellar two rats live, and the broken blade lies in a chest behind the barrels.", "a chest holds the broken blade"), ("A silver ring and a letter are hidden in a locked chest.", "a locked chest holds a silver ring and a letter")):
            self.assertTrue([one for one in demands.heard(wish) if one.kind == "loot" and what in one.how], wish)
        self.assertFalse([one for one in demands.heard("A knight with a sword is in a chest.") if one.kind == "loot"])

    def test_a_chest_is_no_chest_of_drawers(self):
        """"The blade lies in a chest" stood in the drawers beside two chests, for they were the last thing in the area that is called a chest"""
        self.root["Placeable List"] = gff.List([chest(x=2.0), chest("Chest of Drawers", 9.0)])
        self.put("a chest holds the broken blade")
        self.assertEqual([len(one.get("ItemList") or ()) for one in self.root["Placeable List"]], [1, 0])
        self.root["Placeable List"] = gff.List([chest("Chest of Drawers", 9.0)])
        self.put("a chest holds the broken blade")
        self.assertEqual(len(self.root["Placeable List"][0]["ItemList"]), 1)

    def test_a_blade_is_a_sword_and_a_key_fits_what_is_locked(self):
        """The palette has no blade by that name, and "the key lies in a chest" put nothing there"""
        made = stash.Stash("a chest holds the broken blade and the key")
        blade, key = [*stash.re.finditer(stash.THINGS, made.holds[0]["list"], stash.re.I)]
        with mock.patch.object(stash.hoard, "of_the_palette", lambda haks: PALETTE), mock.patch.object(stash.yardstick, "Yard", lambda haks: mock.Mock(get=GAME.get)):
            self.assertEqual(made.thing(blade, "den", {}, (), 3)[1], "Broken Blade, like Longsword")
            things, told = made.thing(key, "den", {}, (), 3)
        self.assertEqual((things[0][0], told, str(stash.load_gff(things[0][1])[0]["Tag"])), ("key_den", "the key", "KEY_DEN"))

    def test_a_ring_gets_the_name_of_the_wish_and_gold_its_number(self):
        with mock.patch.object(stash.hoard, "of_the_palette", lambda haks: PALETTE):
            made = stash.Stash("a chest holds a silver sword and 200 gold")
            one, gold = [*stash.re.finditer(stash.THINGS, made.holds[0]["list"], stash.re.I)]
            with mock.patch.object(stash.yardstick, "Yard", lambda haks: mock.Mock(get=GAME.get)):
                things, told = made.thing(one, "den", {}, (), 3)
                coins, _ = made.thing(gold, "den", {}, (), 3)
        self.assertEqual((things[0][0], told), ("silver_sword", "Silver Sword, like Longsword"))
        self.assertEqual(int(stash.load_gff(coins[0][1])[0]["StackSize"]), 200)


if __name__ == "__main__":
    unittest.main()
