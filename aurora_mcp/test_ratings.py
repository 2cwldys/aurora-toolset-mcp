"""Tests of ratings.py with a made-up game: how hard somebody is and how many hit points they have. What the real game says is in the text at the top of that file"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from nwn import gff

import hakbox
import ratings

table = lambda columns, *rows: hakbox.Table(("2DA V2.0\n\n  " + columns + "\n" + "\n".join(f"{n} {row}" for n, row in enumerate(rows)) + "\n").encode())
TABLES = {"classes": table("Label HitDie PlayerClass SavingThrowTable MemorizesSpells", "Knight 10 1 SAVES 0", "Beast 12 0 SAVES 1", "Scholar 4 1 SAVES 0"),
          "saves": table("Level FortSave RefSave WillSave", *(f"{n} {n} {n // 2} {n // 2}" for n in range(1, 21))),
          "racialtypes": table("Label ConAdjust CRModifier", "Dwarf 2 1.0", "Monster 0 1.3", "Frail -2 1.0"), "feat": table("LABEL CRValue", *(f"feat{n} {1 if n == 1 else 0.5}" for n in range(764))),
          "spells": table("Label Innate", "light 0", "fireball 3"), "creaturespeed": table("Label 2DAName WALKRATE", "Player PLAYER 2.0", "Slow SLOW 1.0", *("x **** ****" for _ in range(5)), "Default DEFAULT 0"),
          "appearance": table("LABEL MOVERATE", "man PLAYER", "ooze SLOW"), "fractionalcr": table("Label Denominator Min", "1/2 2 0.40", "1/3 3 0.30", "1/4 4 0.20", "1/6 6 0.15", "1/8 8 -99999")}


def somebody(classes=((0, 1),), feats=(), **more):
    """A man of the first race with these levels. Whatever isn't said is as for everybody"""
    return {"ClassList": [{"Class": one, "ClassLevel": many} for one, many in classes], "FeatList": [{"Feat": one} for one in feats], "Race": 2, "WalkRate": 0, "HitPoints": 10, "NaturalAC": 0, **dict.fromkeys(ratings.SCORES, 10), **more}


class Ratings(unittest.TestCase):
    def setUp(self):
        self.rate = ratings.Ratings(TABLES.get, {"sword": 60000}.get)

    def test_hit_points(self):
        """The whole die at first for somebody whom a player could be, else the average for each level. Health counts for each level, and nobody has less than one for each. The toolset leaves Epic Toughness to the
        game: a badger of level 40 with four of these feats has no more than without"""
        for classes, more, hit in ((((0, 5),), {"Con": 18}, (32, 47)), (((1, 3),), {"Con": 12}, (19, 19)), (((0, 1), (2, 3)), {"Con": 12}, (17, 17)), (((2, 6),), {"Con": 4}, (16, 6)), (((0, 5),), {"feats": (ratings.TOUGH, 754, 755)}, (32, 32)), (((0, 5),), {}, (32, 27)),
                                   (((0, 5),), {"Race": 0, "Con": 10}, (32, 37))):
            self.assertEqual(self.rate.hit_points(somebody(classes, **more)), hit, (classes, more))
        self.assertEqual(self.rate.hit_points(somebody(), [(0, 2)]), (15, 13))  # with other levels than they have

    def test_what_levels_bring(self):
        """On a preview an ogre of level 10 had the hit points and the challenge of level 4, for only the toolset counted them"""
        beast = gff.Struct(4, **somebody([(1, 4)], HitPoints=26, CurrentHitPoints=26, MaxHitPoints=26, ChallengeRating=2.0, Con=14))
        self.assertIs(ratings.risen(beast, [(1, 10)], self.rate), beast)
        self.assertEqual([(int(one["Class"]), int(one["ClassLevel"])) for one in beast["ClassList"]], [(1, 10)])
        self.assertEqual([beast[name] for name in ratings.COUNTED], [65, 65, 75, 6])
        ratings.risen(beast, [(1, 10)], self.rate, (ratings.TOUGH,))  # a feat that they will get counts, and the toolset gives it
        self.assertEqual((beast["MaxHitPoints"], beast["FeatList"]), (85, []))

    def test_a_level_without_its_hit_points_is_seen(self):
        """An ogre whose level was only typed into the box passed as one of level 10"""
        self.assertIn("18 hit points without Constitution are those of level 3, and level 10 brings about 65", self.rate.too_few(somebody([(1, 10)], HitPoints=18)))
        for classes, points in (([(1, 10)], 60), ([(1, 10)], 50), ([(1, 2)], 2), ([], 1), ([(99, 5)], 24)):
            self.assertEqual(self.rate.too_few(somebody(classes, HitPoints=points)), "", (classes, points))

    def test_how_hard_somebody_is(self):
        """By BioWare's own sum, worked out by hand: (0.15 + 0.2 x 65 / 65 + 0.1 x 60 / 60 + 0.15) x 10 = 6. Of a feat with half a point nothing counts, and what somebody can do like a spell counts twice"""
        ten = somebody([(1, 10)], HitPoints=65)
        self.assertEqual(self.rate.challenge(ten), 6)
        for more, hard in (({"Race": 1}, 8), ({"NaturalAC": 20}, 8), ({"HitPoints": 130}, 8), ({"fortbonus": 20}, 7), ({"fortbonus": 21}, 8), ({"CRAdjust": -4}, 2), ({"feats": [1] * 20}, 8), ({"feats": [2] * 40}, 6), ({"WalkRate": 1}, 5), ({"WalkRate": 7, "Appearance_Type": 1}, 5),
                           ({"WalkRate": 7, "Appearance_Type": 0}, 6), ({"SpecAbilityList": [{"Spell": 1}] * 100}, 13)):
            self.assertEqual(self.rate.challenge(somebody([(1, 10)], **{"HitPoints": 65, **more})), hard, more)
        self.assertEqual(self.rate.challenge(ten, [(1, 5)], 32), 3)
        mage = somebody([(1, 10)], HitPoints=65)
        mage["ClassList"][0]["MemorizedList3"] = [{"Spell": 1}] * 50 + [{"Spell": 0}] * 20
        self.assertEqual(self.rate.challenge(mage), 8)
        mage["ClassList"][0] = {"Class": 1, "ClassLevel": 10, "KnownList3": mage["ClassList"][0]["MemorizedList3"]}
        self.assertEqual(self.rate.challenge(mage), 6)  # of somebody who prepares their spells only those count
        self.assertEqual(self.rate.challenge(somebody([(2, 10)], HitPoints=65), least=12), self.rate.challenge(ten))  # a lich has a die of twelve sides, though they were a scholar

    def test_what_somebody_wears_makes_them_harder(self):
        worn = lambda slot, **fields: gff.Struct(slot, **fields)
        for item, hard in ((worn(16, EquippedRes=gff.ResRef("sword")), 6.4), (worn(0x4000, EquippedRes=gff.ResRef("sword")), 6), (worn(16, Cost=gff.Dword(60000), AddCost=gff.Dword(30000)), 6.4)):  # claws are worth nothing, and what was added by hand is in the price
            self.assertEqual(self.rate.challenge(somebody([(1, 10)], HitPoints=65, Equip_ItemList=[item] * 5)), round(6 + (hard - 6) * 5), item)
        self.assertEqual(self.rate.challenge(somebody([(1, 10)], HitPoints=65, ItemList=[worn(0, InventoryRes=gff.ResRef("sword"))] * 5)), 6)  # they only carry them

    def test_the_weak_are_parts_of_one(self):
        """What is below one and a half is made a little less, and below one it is a half, a third, a fourth, a sixth or an eighth. Exactly a half goes down"""
        self.assertEqual([self.rate.rounded(number) for number in (2.6, 2.5, 1.6, 1.5, 1.4, 1.1, 1.0, 0.75, 0.66, 0.56, 0.51, 0.1)], [3, 2, 2, 1, 1, 1, 1 / 2, 1 / 2, 1 / 3, 1 / 4, 1 / 6, 1 / 8])
        self.assertEqual([self.rate.rounded(number, 2) for number in (0.5, 5.0)], [2, 7])

    def test_without_the_tables_nothing_fails(self):
        bare = ratings.Ratings({}.get)
        self.assertEqual((bare.hit_points(somebody([(0, 2)])), bare.challenge(somebody([(0, 2)])), bare.challenge({})), ((9, 9), 1, 0))


if __name__ == "__main__":
    unittest.main()
