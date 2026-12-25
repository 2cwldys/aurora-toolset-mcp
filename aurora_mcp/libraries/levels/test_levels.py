import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

from nwn import gff

import test_harness as base
from creatures import text as in_words

import grading
import yardstick

table = lambda columns, *rows: ("2DA V2.0\n\n  " + "  ".join(columns.split()) + "\n" + "\n".join(f"{n} {row}" for n, row in enumerate(rows)) + "\n").encode()
text = in_words
nothing = 0xFFFFFFFF


def item(name, cost, base_item=0, **more):
    return base.as_gff(gff.Struct(nothing, LocalizedName=text(name), Tag=gff.CExoString(name), Cost=gff.Dword(cost), AddCost=gff.Dword(0), BaseItem=gff.Int(base_item), Plot=gff.Byte(0), Cursed=gff.Byte(0),
                                  PropertiesList=gff.List([]), StackSize=gff.Word(1), **more), b"UTI ")


# A made-up game: level 1 to 10, a thing for 100 gold more with each. Its traps do what their scripts say, whatever they are called
GAME = {"itemvalue.2da": table("LABEL MAXSINGLEITEMVALUE", *(f"{n} {n * 100}" for n in range(1, 11))),
        "classes.2da": table("Label HitDie PlayerClass PreReqTable", "Knight 10 1 ****", "Scholar 4 1 ****", "Beast 12 0 ****", "Champion 30 1 CLS_PRES_X"),
        "traps.2da": table("Label TrapScript DetectDCMod DisarmDCMod", "MinorSpike t_spike 10 22", "MinorFire t_fire 14 26", "DeadlySpike t_bad 22 36", "StrongGas t_gas 12 24", "MinorNet t_net 10 22"),
        "t_spike.nss": b"void main() { Hurt(d6(2)); } // d20(9)", "t_fire.nss": b"void main() { int n = d6(8); int m = d4(); }", "t_bad.nss": b"void main() { Hurt(d6(20)); }",
        "t_gas.nss": b"void main() { Poison(); }", "t_net.nss": b"void main() { Slow(); }"}


def placed(name, x, y, **more):
    return gff.Struct(9, Tag=gff.CExoString(name.upper().replace(" ", "_")), LocName=text(name), X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(0.0), Bearing=gff.Float(0.0),
                      **{"Static": gff.Byte(0), "Useable": gff.Byte(1), **more})


def chest(name="Chest", x=5.0, y=5.0, **more):
    return placed(name, x, y, HasInventory=gff.Byte(1), **{"OnOpen": gff.ResRef(""), "OnDeath": gff.ResRef(""), **more})


def monster(name, cr, group=1, x=5.0, y=5.0):
    return gff.Struct(4, Tag=gff.CExoString(name), FirstName=text(name), ChallengeRating=gff.Float(float(cr)), FactionID=gff.Word(group), XPosition=gff.Float(x), YPosition=gff.Float(y), ZPosition=gff.Float(0.0))


def encounter(name, *crs):
    return gff.Struct(7, LocalizedName=text(name), Active=gff.Byte(1), RecCreatures=gff.Int(2), MaxCreatures=gff.Int(4), DifficultyIndex=gff.Int(2), XPosition=gff.Float(5.0), YPosition=gff.Float(5.0),
                      CreatureList=gff.List([gff.Struct(0, ResRef=gff.ResRef(f"foe{n}"), CR=gff.Float(float(cr)), Appearance=gff.Int(0), SingleSpawn=gff.Byte(0)) for n, cr in enumerate(crs)]))


class Made(unittest.TestCase):
    """An area in a made-up module of a made-up game"""
    def setUp(self):
        self.game = dict(GAME)
        self.yard = yardstick.Yard(get=self.game.get)
        self.root = gff.Struct(nothing, **{name: gff.List([]) for name in ("Creature List", "Placeable List", "Door List", "TriggerList", "Encounter List")})
        self.files = {"mine.are": base.as_gff(gff.Struct(nothing, Name=text("Old Mine"), Tag=gff.CExoString("mine")), b"ARE ")}

    def saved(self):
        return self.files | {"mine.git": base.as_gff(self.root, b"GIT ")}

    def told(self, what="how hard is it?"):
        return "\n".join(grading.measured("Old Mine", what, self.saved(), (), self.yard))


class Measures(Made):
    def test_what_the_tables_and_scripts_say_counts(self):
        self.assertEqual([self.yard.dearest(level) for level in (0, 1, 5, 10, 40)], [0, 100, 500, 1000, 1000])
        self.assertEqual([self.yard.level_of(price) for price in (0, 100, 101, 5000)], [1, 1, 2, yardstick.HIGHEST])
        self.assertEqual((self.yard.dice, self.yard.hit_points(1), self.yard.hit_points(5)), ([10, 4], 8.0, 28.0))  # nobody begins as a champion or a beast
        self.assertEqual([(trap.strength, trap.name, trap.harm) for trap in self.yard.traps.values()], [("minor", "spike", 7), ("minor", "fire", 28), ("deadly", "spike", 70), ("strong", "gas", 0), ("minor", "net", 0)])
        levels = [self.yard.level_of_trap(trap) for trap in self.yard.traps.values()]
        self.assertEqual(levels, [3, 11, 28, 11, 1])
        self.assertLessEqual(self.yard.traps[1].harm, self.yard.hit_points(11) / 2)
        self.assertGreater(self.yard.traps[1].harm, self.yard.hit_points(10) / 2)

    def test_a_table_that_is_nowhere_is_named(self):
        del self.game["itemvalue.2da"]
        with self.assertRaisesRegex(ValueError, "itemvalue.2da is neither"):
            self.yard.dearest(3)

    def test_who_is_alone_is_weaker(self):
        self.assertEqual([yardstick.Yard.meant_for(5, party) for party in (1, 4, 8)], [8, 5, 4])
        self.assertLess(yardstick.Yard.fair(5, 1), yardstick.Yard.fair(5, 4))


class Sentences(unittest.TestCase):
    def test_level_and_people(self):
        for said, level, party, asks in (("make this fit for a level 10 party", 10, 4, False), ("for one player of level 3", 3, 1, False), ("does it fit a party of six of 5th level?", 5, 6, True), ("levels 4 to 8, two players", 6, 2, False),
                                         ("how hard is it?", 0, 4, True), ("", 0, 4, True), ("fit it for a level 7 character", 7, 1, False), ("make it fit for a level 5 party of three", 5, 3, False)):
            self.assertEqual(grading.understood(said), (level, party, asks), said)
        with self.assertRaisesRegex(ValueError, "Levels go from 1 to 40, not 99"):
            grading.understood("level 99")

    def test_an_area_by_its_name(self):
        files = {f"{code}.are": base.as_gff(gff.Struct(nothing, Name=text(name)), b"ARE ") for code, name in (("mine", "Old Mine"), ("mine2", "Deep Mine"))}
        self.assertEqual([grading.area_called(name, files) for name in ("old mine", "mine2", "deep")], [("mine", "Old Mine"), ("mine2", "Deep Mine"), ("mine2", "Deep Mine")])
        for name in ("tower", "mine "[1:]):
            with self.assertRaisesRegex(ValueError, r"Old Mine \(mine\), Deep Mine \(mine2\)"):
                grading.area_called(name, files)


class Report(Made):
    def test_how_hard_it_is(self):
        self.root["Creature List"] = gff.List([monster("Goblin", 1), monster("Goblin", 1), monster("Ogre", 5), monster("Farmer", 20, group=2)])
        self.root["Encounter List"] = gff.List([encounter("Orcs", 4, 6)])
        self.root["Placeable List"] = gff.List([chest(ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("crown"))])), chest("Barrel", OnOpen=gff.ResRef("nw_o2_generallow")), chest("Fixed", Static=gff.Byte(1)),
                                                chest("Box", OnOpen=gff.ResRef("my_own"), TrapFlag=gff.Byte(1), TrapType=gff.Byte(2), TrapDetectDC=gff.Byte(22), DisarmDC=gff.Byte(36))])
        self.root["Door List"] = gff.List([placed("Gate", 1.0, 2.0, Locked=gff.Byte(1), OpenLockDC=gff.Byte(60))])
        self.files["crown.uti"] = item("Crown", 900)
        said = self.told()
        self.assertIn("Old Mine: its fights suit 4 players of level 5.", said)  # the ogre and the orcs, not the goblins, and the farmer fights nobody
        for row in ("2 x Goblin, challenge 1", "encounter Orcs at 5, 5: challenge 4 to 6, 2 to 4 at once", "Chest at 5, 5: crown (900), put in by hand", "Barrel at 5, 5: the game's own treasure", "Box at 5, 5: filled by the script my_own",
                    "Box at 5, 5: a deadly spike trap, 70 harm on average, to find 22, to undo 36", "crown is worth 900, the dearest for level 5 is 500", "Box at 5, 5: that trap is for level 28", "Gate at 1, 2: its lock needs 60, a good rogue of level 5 reaches 31"):
            self.assertIn(row, said)
        self.assertNotIn("Farmer", said)
        self.assertNotIn("Fixed", said)
        self.assertNotIn("crown is worth", self.told("does it fit level 9?"))
        self.assertIn("Measured for level 9", self.told("does it fit level 9?"))
        self.assertIn("The encounter Orcs is too strong for level 1", self.told("for level 1?"))

    def test_nobody_fights_there(self):
        self.assertIn("Say for which level it shall be", self.told())
        self.assertIn("nobody there fights the player. Measured for one player of level 3", self.told("is it right for one player of level 3?"))


class Tool(base.WithToolset):
    def test_grade_measures_the_open_module(self):
        bad, said, _ = self.call("grade", area="area1")
        self.assertFalse(bad, said)
        self.assertRegex(said, "Say for which level|its fights suit")


if __name__ == "__main__":
    unittest.main()
