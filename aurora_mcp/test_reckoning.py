"""Tests of what the toolset reckons out by itself, and here is reckoned without it: reckoning.py. The game isn't needed: its rules are a few small tables. Where it is installed, what its own makers wrote into
their items counts, too"""
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402

import itemeffects  # noqa: E402
import levels  # noqa: E402
import paper  # noqa: E402
import ratings  # noqa: E402
import reckoning  # noqa: E402
import terrain  # noqa: E402
import test_smallgame  # noqa: E402
import whole  # noqa: E402
from module_check import load_gff  # noqa: E402
from test_smallgame import table  # noqa: E402

RULES = {  # two classes, one that fights and one that has spells, and all that says what comes with their levels
    "classes": table("Label Name HitDie AttackBonusTable FeatsTable SavingThrowTable SkillsTable BonusFeatsTable SkillPointBase SpellGainTable SpellKnownTable PlayerClass MemorizesSpells SpellTableColumn SpellcastingAbil Package Arcane MaxLevel",
                     "Fighter 1 10 a1 cls_feat saves cls_skill **** 2 **** **** 1 0 **** **** 0 0 0", "Wizard 1 4 a2 cls_feat saves cls_skill **** 2 gains **** 1 1 Wiz_Sorc INT 1 1 0", "Bard 1 6 a2 cls_feat saves cls_skill **** 4 sings knows 1 0 Bard CHA 2 1 0"),
    "saves": table("FortSave RefSave WillSave", *(f"{n // 2 + 2} {n // 3} {n // 3}" for n in range(1, 21))),
    "packages": table("Label ClassID Attribute SkillPref2DA FeatPref2DA SpellPref2DA Domain1 Domain2", "Fighter 0 STR likes **** **** **** ****", "Wizard 1 INT likes **** wishes **** ****", "Bard 2 CHA likes **** wishes **** ****"),
    "likes": table("SkillIndex Label", "0 Hide", "1 Ride"), "wishes": table("SpellIndex Label", "1 Ray", "2 Light", "3 Fire", "0 Acid"),
    "spells": table("Label Name Innate Wiz_Sorc Bard", "Acid 1 2 2 2", "Ray 1 0 0 0", "Light 1 0 0 0", "Fire 1 1 1 1"),
    "gains": table("SpellLevel0 SpellLevel1 SpellLevel2", "3 1 ****", "4 2 ****", "4 2 1"), "sings": table("SpellLevel0 SpellLevel1", "2 ****", "3 0", "3 1"), "knows": table("SpellLevel0 SpellLevel1", "2 ****", "2 1", "2 1"),
    "racialtypes": table("Label Name IntAdjust ConAdjust CRModifier ExtraSkillPointsPerLevel FirstLevelSkillPointsMultiplier", *(f"R{n} 1 0 {2 if n == 0 else 0} 1 {int(n == 6)} 4" for n in range(8))),
    "creaturespeed": table("Label Name 2DAName WALKRATE RUNRATE", "PC **** PLAYER 2.00 4.00", "Slow **** SLOW 1.00 2.00", "Fast **** FAST 3.00 6.00", "Normal **** NORM 2.00 4.00", "Default **** DEFAULT 0.00 0.00"),
    "appearance": table("LABEL MOVERATE", "Man NORM", "Slug SLOW"), "fractionalcr": table("Label DisplayStrRef Denominator Min", "Half **** 2 0.375", "Quarter **** 4 0.17", "Eighth **** 8 -99"),
    "feat": table("LABEL FEAT CRValue", *(f"F{n} 1 {1 if n else 3}" for n in range(45))),
    "baseitems": table("Name ModelType BaseCost ItemMultiplier Stacking", "1 0 15 2 1", "1 3 1 1 1", "1 0 1 1 99", "1 0 0 1 1"), "armor": table("ACBONUS COST", "0 1", "1 5", "2 10"), "parts_chest": table("COSTMODIFIER ACBONUS", "0 0.00", "0 2.00"),
    "itempropdef": table("Name SubTypeResRef Cost CostTableResRef Param1ResRef", "1 **** 0.9 2 ****", "1 colds 0 2 ****", *["1 **** 0 **** ****"] * 13, "1 iprp_spells 0 3 ****", "1 **** -1 0 ****"), "colds": table("Name Cost", "1 0.5", "1 2"),
    "iprp_costtable": table("Name Label", "**** none", "iprp_a a", "iprp_melee melee", "iprp_chargecost charges"), "iprp_melee": table("Name Cost", "1 0", "1 1", "1 2"),
    "iprp_spells": table("Name Cost", "1 100", "1 300", "1 20"), "iprp_chargecost": table("Name Cost", "**** 0", "1 1", "1 0.5", "1 0.4")}
WORLD = test_smallgame.world().with_files({f"{name}.2da": data for name, data in RULES.items()})


def somebody(**more):
    return gff.Struct(0xFFFFFFFF, **{"Race": gff.Byte(6), "Appearance_Type": gff.Word(0), **{key: gff.Byte(10) for key in levels.SCORES}, "HitPoints": gff.Short(0), "NaturalAC": gff.Byte(0), "SkillPoints": gff.Word(0),
                                     "ClassList": gff.List([gff.Struct(2, Class=gff.Int(0), ClassLevel=gff.Short(1))]), "SkillList": gff.List([gff.Struct(0, Rank=gff.Byte(0))] * 2), "FeatList": gff.List(), **more})


def does(what, about=0, much=0):
    return gff.Struct(0, PropertyName=gff.Word(what), Subtype=gff.Word(about), CostValue=gff.Word(much))


def danger(book, one, find=lambda file: None):
    book.finish(it := gff.Struct(one.struct_id, **one), find)
    return float(it["ChallengeRating"])


class Reckoned(unittest.TestCase):
    def setUp(self):
        self.enterContext(paper.opened(WORLD))
        self.book = reckoning.Book()

    def test_levels_bring_what_the_wizard_of_the_toolset_brings(self):
        one = somebody(Int=gff.Byte(14))
        self.book.climb(one, types.SimpleNamespace(levels=[("Fighter", 0, 4)]))
        # half a die and a half for each new level, five points for skills (two of the class, two for a clever head, one of the race), and no skill is higher than the level and 3. Ride is none of this class
        self.assertEqual((int(one["HitPoints"]), int(one["Str"]), [int(row["Rank"]) for row in one["SkillList"]], int(one["SkillPoints"])), (3 * 11 // 2, 11, [7, 0], 3 * 5 - 7))
        self.assertEqual([(int(row["Class"]), int(row["ClassLevel"])) for row in one["ClassList"]], [(0, 4)])

    def test_who_prepares_spells_has_as_many_as_a_day_brings_and_others_know_them(self):
        wizard = somebody(Int=gff.Byte(14), ClassList=gff.List([gff.Struct(2, Class=gff.Int(1), ClassLevel=gff.Short(3))]))
        those = lambda got: {name: [int(one["Spell"]) for one in rows] for name, rows in got.items()}
        self.assertEqual(those(self.book.spells(wizard["ClassList"][0], wizard)), {"MemorizedList0": [1, 1, 1, 2], "MemorizedList1": [3, 3, 3], "MemorizedList2": [0, 0]})  # one more of each of the first two for a clever head
        bard = somebody(ClassList=gff.List([gff.Struct(2, Class=gff.Int(2), ClassLevel=gff.Short(2), KnownList0=gff.List([gff.Struct(3, Spell=gff.Word(2))]))]))
        self.assertEqual(those(self.book.spells(bard["ClassList"][0], bard)), {"KnownList0": [1, 2], "KnownList1": [3]})  # what they know already stays

    def test_hit_points_and_the_challenge_come_from_all_that_is_set(self):
        one = somebody(HitPoints=gff.Short(20), Con=gff.Byte(14), ClassList=gff.List([gff.Struct(2, Class=gff.Int(0), ClassLevel=gff.Short(4))]))
        self.book.finish(one, lambda file: None)
        self.assertEqual((int(one["MaxHitPoints"]), float(one["ChallengeRating"])), (28, 2.0))
        one["FeatList"] = gff.List([gff.Struct(1, Feat=gff.Word(levels.TOUGH))])
        self.book.finish(one, lambda file: None)
        self.assertEqual(int(one["MaxHitPoints"]), 32)
        dwarf = somebody(HitPoints=gff.Short(20), Race=gff.Byte(0), Con=gff.Byte(14), CRAdjust=gff.Int(3), ClassList=one["ClassList"])
        self.book.finish(dwarf, lambda file: None)
        self.assertEqual((int(dwarf["MaxHitPoints"]), float(dwarf["ChallengeRating"])), (32, 5.0))  # what the race adds counts, and what the maker of the module puts on top
        weak = somebody(HitPoints=gff.Short(3))
        self.book.finish(weak, lambda file: None)
        self.assertEqual((float(weak["ChallengeRating"]), int(weak["HitPoints"])), (0.25, 3))
        nobody = somebody(HitPoints=gff.Short(0), ClassList=one["ClassList"])
        self.book.finish(nobody, lambda file: None)
        self.assertEqual((int(nobody["HitPoints"]), int(nobody["CurrentHitPoints"])), (4, 4), "One for each level is the least, and people of level 1 had none")

    def test_who_is_fast_is_more_dangerous(self):
        """Their own speed counts, and only one that says "Default", or none at all, leaves it to how they look"""
        for more, part in ({}, 1), ({"Appearance_Type": gff.Word(1)}, 0.5), ({"WalkRate": gff.Int(2)}, 1.5), ({"WalkRate": gff.Int(4), "Appearance_Type": gff.Word(1)}, 0.5), ({"Appearance_Type": gff.Word(7)}, 0):
            with self.subTest(more=more):
                self.assertEqual(self.book.rate.walks(somebody(**more)), part)
        self.assertGreater(*(danger(self.book, somebody(HitPoints=gff.Short(9), WalkRate=gff.Int(n))) for n in (2, 1)))

    def test_what_somebody_wears_makes_them_more_dangerous(self):
        dear = gff.Struct(4, BaseItem=gff.Int(0), AddCost=gff.Dword(900000))
        one = somebody(HitPoints=gff.Short(20), ClassList=gff.List([gff.Struct(2, Class=gff.Int(0), ClassLevel=gff.Short(4))]), Equip_ItemList=gff.List([gff.Struct(4, EquippedRes=gff.ResRef("dear"))]))
        self.assertGreater(danger(self.book, one, {"dear.uti": dear}.get), danger(self.book, one))
        one["Equip_ItemList"] = gff.List([gff.Struct(ratings.CLAWS, EquippedRes=gff.ResRef("dear"))])
        self.assertEqual(danger(self.book, one, {"dear.uti": dear}.get), danger(self.book, one), "A claw counts as if somebody could buy it")

    def test_a_price_comes_from_what_an_item_is_and_does(self):
        item = lambda base, *effects, **more: gff.Struct(0, BaseItem=gff.Int(base), PropertiesList=gff.List(effects), **more)
        for one, price in ((item(0), 30), (item(1, ArmorPart_Torso=gff.Byte(1)), 10), (item(0, does(0, much=2)), (15 + 3240) * 2 - 2), (item(0, does(0, much=1), does(1, 1, 1)), (15 + 8410) * 2), (item(2, StackSize=gff.Word(50)), 50),
                           (item(0, does(16)), 0), (item(0, AddCost=gff.Dword(70)), 100), (item(3, does(15, 1, 1), does(15, 0, 1)), 375), (item(3, does(15, 0, 1), does(15, 1, 1)), 350), (item(3, does(15, 1, 2), Charges=gff.Byte(25)), 75), (item(99), 0)):
            with self.subTest(one=dict(one)):
                self.assertEqual(self.book.price(one), price)
        reckoning.priced(one := item(0), self.book)
        self.assertEqual((type(one["Cost"]), int(one["Cost"])), (gff.Dword, 30))


class TheGame(unittest.TestCase):
    def setUp(self):
        try:
            terrain.found_file("nw_wswls001.uti", ())
        except (ValueError, OSError):
            self.skipTest("the game isn't here")

    def test_the_items_of_the_game_cost_what_the_toolset_wrote_into_them(self):
        book, base = reckoning.Book(), terrain.game_files()
        for name in ("nw_wswls001", "nw_wswmls002", "nw_aarcl007", "nw_it_mpotion001", "nw_wammar009", "nw_it_mring001", "nw_maarcl055"):
            if f"{name}.uti" in base:
                with self.subTest(name=name):
                    one = load_gff(base[f"{name}.uti"])[0]
                    self.assertEqual(book.price(one), int(one["Cost"]))

    def test_a_sword_of_ones_own_costs_what_the_toolset_made_of_it(self):
        """Seen there: it was two pieces of gold less than here. 0.9 is no number that a table can keep exactly, and what is worked out of it must not be rounded on the way"""
        blade, book = load_gff(terrain.found_file("nw_wswls001.uti", ())[0])[0], reckoning.Book()
        itemeffects.Effects(blade, book).changed([{"effect": "Enhancement Bonus", "value": "+1"}, {"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}], [])
        blade["AddCost"] = gff.Dword(151)
        self.assertEqual(book.price(blade), 10759)

    def test_whoever_is_in_the_game_is_found_as_dangerous_as_the_toolset_found_them(self):
        book, find = reckoning.Book(), whole.finder({}, ())
        for name in ("nw_goblina", "nw_wolf", "nw_ogre01"):
            one = load_gff(terrain.found_file(f"{name}.utc", ())[0])[0]
            with self.subTest(name=name):
                self.assertAlmostEqual(danger(book, one, find), float(one["ChallengeRating"]), delta=1)


if __name__ == "__main__":
    unittest.main()
