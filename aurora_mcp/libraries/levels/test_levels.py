import collections
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

from nwn import gff

import test_harness as base
from creatures import text as in_words

import grading
import hoard
import snares
import ways
import yardstick
from module_check import load_gff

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


# (blueprint, name, folder, price, powers): in each folder one for 20, 45, 70 ... 995 gold
ITEMS = sorted(((f"{folder[:3].lower()}_{price}", f"{folder} {price}", folder, price, folder not in ("Potions", "Gems")) for folder in ("Swords", "Armor", "Rings", "Potions", "Gems") for price in range(20, 1000, 25)), key=lambda one: one[3])


CREATURES = [{"path": ["Giants", name], "resref": name.lower(), "tab": "Standard", "cr": float(cr)} for name, cr in (("Ogrillon", 2), ("Ogre", 5), ("Hill", 7), ("Fire", 11), ("Storm", 16), ("Friend", 6))]
CREATURES += [{"path": ["Story", "King of Giants"], "resref": "king", "tab": "Custom", "cr": 5.5}, {"path": ["Giants", "Wasp"], "resref": "wasp", "tab": "Standard", "cr": 5.0}, {"path": ["Bugs", "Fly"], "resref": "fly", "tab": "Standard", "cr": 0.25}]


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
        self.game, self.ground = dict(GAME), None
        self.yard = yardstick.Yard(get=self.game.get)
        self.root = gff.Struct(nothing, **{name: gff.List([]) for name in ("Creature List", "Placeable List", "Door List", "TriggerList", "Encounter List")})
        self.files = {"mine.are": base.as_gff(gff.Struct(nothing, Name=text("Old Mine"), Tag=gff.CExoString("mine")), b"ARE ")}

    def saved(self):
        return self.files | {"mine.git": base.as_gff(self.root, b"GIT ")}

    def grade(self, what, sure=False):
        """As the tool does it. What changes is saved"""
        with mock.patch.object(grading, "there", lambda *_: False):
            changed, scripts, said = grading.graded("Old Mine", what, self.saved(), (), "made-up", sure, self.yard, ITEMS, (lambda code: self.ground) if self.ground else None, CREATURES)
        if changed:
            self.root = load_gff(changed["mine.git"])[0]
        self.scripts = scripts
        return "\n".join(said)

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
        for said, level, party, asks in (("make this fit for a level 10 party", 10, 4, False), ("for one player of level 3", 3, 1, True), ("does it fit a party of six of 5th level?", 5, 6, True), ("levels 4 to 8, two players", 6, 2, True), ("loot for level 4", 4, 4, False),
                                         ("how hard is it?", 0, 4, True), ("", 0, 4, True), ("fit it for a level 7 character", 7, 1, False), ("make it fit for a level 5 party of three", 5, 3, False)):
            self.assertEqual(grading.understood(said)[:3], (level, party, asks), said)
        with self.assertRaisesRegex(ValueError, "Levels go from 1 to 40, not 99"):
            grading.understood("level 99")

    def test_a_local_model_gets_the_tool_for_such_wishes(self):
        words = re.compile(base.aurora_mcp.shelf.SHELF["levels"].words, re.I)
        for said in ("make the loot fit for a level 5 party, and the chest at the back is the best one", "three traps in the passages and one on a chest, for level 5, but no gas", "is this too hard for us?"):
            self.assertTrue(words.search(said), said)
            self.assertEqual(grading.understood(said).asks, said.endswith("?"))
        self.assertFalse(words.search("a red cloak for the king"))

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


class Loot(Made):
    """An area of level 5 gets loot of level 5"""
    def setUp(self):
        super().setUp()
        self.files |= {f"{code}.uti": item(name, price) for code, name, _, price, _ in ITEMS} | {"crown.uti": item("Crown", 900), "note.uti": item("Note", 0)}
        self.root["Placeable List"] = gff.List([chest("Barrel", 5.0, 5.0), chest("Crate", 20.0, 5.0, OnOpen=gff.ResRef("nw_o2_generallow")), chest("Chest", 40.0, 5.0, Locked=gff.Byte(1), OpenLockDC=gff.Byte(20)),
                                                chest("Strongbox", 30.0, 5.0), placed("Statue", 50.0, 5.0)])
        self.root["Door List"] = gff.List([placed("Gate", 1.0, 5.0, LinkedTo=gff.CExoString("OUT"))])
        grading.SEEN.clear()

    def kinds(self):
        return {yardstick.name_of(one): hoard.variable(one, "AU_LOOT") for one in self.root["Placeable List"]}

    def worth(self, name):
        """What each thing costs that the script can draw for a container, read from the saved area"""
        entry = next(one for one in self.root["Placeable List"] if yardstick.name_of(one) == name)
        return sorted(yardstick.price_of(code, self.files, self.yard) for code in hoard.drawable(entry, self.root))

    def test_level_5_gets_loot_of_level_5(self):
        said = self.grade("make this fit for a level 5 party of four")
        self.assertEqual(self.kinds(), {"Barrel": "common", "Crate": "common", "Chest": "best", "Strongbox": "good", "Statue": ""})
        for name in ("Barrel", "Crate", "Chest", "Strongbox"):
            self.assertLessEqual(max(self.worth(name)), 500)
        self.assertGreaterEqual(sum(price > 300 for price in self.worth("Strongbox")), len(self.worth("Strongbox")) / 2)
        best = [yardstick.price_of(code, self.files, self.yard) for code in hoard.variable(self.root, "AU_LOOT_BEST").split()]
        self.assertEqual((len(best), min(best) > 300), (8, True))
        items = [(f"thing{n}", f"Thing {n}", f"Folder {n % 5}", 5 * n, True) for n in range(1, 101)]
        for seed in range(30):
            lists = hoard.lists(items, self.yard, 5, seed)
            self.assertGreaterEqual(min(one[3] for one in lists["best"]), max(one[3] for one in lists["good"]), seed)
        crate = self.root["Placeable List"][1]
        self.assertEqual((str(crate["OnOpen"]), str(crate["OnDeath"])), ("au_loot", "au_loot"))
        self.assertIn("Chest at 40, 5: best: 1 of the best list, up to 30 gold", said)
        self.assertIn("Nothing there is out of line", self.told("does it fit level 5?"))
        self.assertEqual(list(self.scripts), ["au_loot"])
        found = int(re.search(r"together: things worth about ([\d,]+) gold", said)[1].replace(",", ""))
        self.assertTrue(700 < found < 1000, found)  # one of the best, one good thing and two small ones
        self.assertNotIn("VarTable", self.root["Placeable List"][4])

    def test_loot_of_level_10_is_wrong_for_level_5_and_the_other_way(self):
        self.grade("fit it for level 10")
        self.assertRegex(self.told("does it fit level 5?"), r"Chest at 40, 5: \d+ of \d+ things that may lie in it are too dear for level 5: \w+ is worth \d+, the limit is 500")
        self.assertIn("Nothing there is out of line", self.told("does it fit level 10?"))
        self.grade("fit it for level 5")
        self.assertRegex(self.told("does it fit level 10?"), "Chest at 40, 5: poor for level 10")

    def test_what_fits_stays_as_it_is(self):
        self.grade("fit it for level 5, fill it again after 20 minutes")
        before = self.saved()["mine.git"]
        self.assertIn("Nothing had to change", self.grade("make it fit for a level 5 party"))
        self.assertEqual((self.saved()["mine.git"], self.scripts), (before, {}))
        self.assertIn("again after 20 minutes", self.grade("fit it for level 6"))  # which nobody took back
        self.assertNotIn("again after", self.grade("fit it for level 7, only once"))

    def test_what_somebody_made_by_hand_stays_until_the_user_has_seen_it(self):
        self.root["Placeable List"].extend([chest("Altar", 10.0, 5.0, ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("crown")), gff.Struct(1, InventoryRes=gff.ResRef("note"))])), chest("Lever box", 12.0, 5.0, OnOpen=gff.ResRef("my_own"))])
        of = lambda n: (len(self.root["Placeable List"][n].get("ItemList") or ()), str(self.root["Placeable List"][n]["OnOpen"]))
        said = self.grade("fit it for level 5", sure=True)  # it is not in a table yet, whatever an agent says
        self.assertIn("Altar at 10, 5: stays, it holds things put in by hand", said)
        self.assertIn("1 made by hand stay as they are. Show the user this table", said)
        self.assertEqual((of(5), of(6)), ((2, ""), (0, "my_own")))
        self.assertIn("stays, it has the script my_own", self.grade("fit it for level 5"))
        said = self.grade("fit it for level 5", sure=True)
        self.assertIn("Altar at 10, 5: common: 1 of the common list, up to 5 gold; 1 things too dear were taken out", said)
        self.assertEqual((of(5), of(6)), ((1, "au_loot"), (0, "my_own")))  # the note is still there

    def test_without_a_level(self):
        with self.assertRaisesRegex(ValueError, "Which level.*for level 5.*Nothing was changed"):
            self.grade("make better loot")
        self.root["Creature List"] = gff.List([monster("Ogre", 5)])
        self.assertIn("level 5, which is what its own monsters are for: they suit 4 players of level 5", self.grade("make better loot"))

    def test_the_one_that_is_named_is_the_best(self):
        self.grade("loot for level 5, the crate at the back is the best one")
        self.assertEqual(self.kinds()["Crate"], "best")
        self.assertEqual([*self.kinds().values()].count("best"), 1)
        self.grade("put the best loot into the strongbox, level 5")
        self.assertEqual({name for name, kind in self.kinds().items() if kind == "best"}, {"Strongbox"})

    def test_a_house_full_of_chests_makes_nobody_rich(self):
        self.root["Placeable List"].extend(chest("Chest", 2.0 * n, 9.0) for n in range(30))
        self.grade("loot for a level 5 party of four")
        self.assertEqual(collections.Counter(self.kinds_of_all()), {"best": 1, "good": 2, "common": 31})
        self.grade("richer loot for level 5")
        self.assertEqual({hoard.variable(one, "AU_LOOT_MANY") for one in self.root["Placeable List"][:4]}, {"2"})

    def kinds_of_all(self):
        return [kind for one in self.root["Placeable List"] if (kind := hoard.variable(one, "AU_LOOT"))]

    def test_times(self):
        for said, again in (("fill it again after 20 minutes", 1200), ("refill every hour", 3600), ("loot that comes back after half an hour", 1800), ("refill the chests", 1200), ("better loot", None), ("fill them only once", 0)):
            self.assertEqual(grading.understood(said).again, again, said)

    def test_the_script_draws_from_the_lists_that_are_written(self):
        code = hoard.CODE.read_text("utf-8")
        self.assertLessEqual({"AU_LOOT", "AU_LOOT_MANY", "AU_LOOT_GOLD", "AU_LOOT_AGAIN"}, set(re.findall(r'"(\w+)"', code)))
        self.assertIn('GetLocalString(GetArea(oSelf), "AU_LOOT_" + sKind)', code)


def trap(row, x=20.0, y=20.0, **more):
    corners = gff.List([gff.Struct(3, PointX=gff.Float(a), PointY=gff.Float(b), PointZ=gff.Float(0.0)) for a, b in ((0, 0), (1, 0), (1, 1))])
    return gff.Struct(1, Tag=gff.CExoString("OLD"), LocalizedName=text("Old Trap"), Type=gff.Int(2), TrapFlag=gff.Byte(1), TrapType=gff.Byte(row), TrapDetectDC=gff.Byte(10), DisarmDC=gff.Byte(22), XPosition=gff.Float(x), YPosition=gff.Float(y),
                      ZPosition=gff.Float(0.0), Geometry=corners, **more)


class Corridor:
    """30 x 30 m: a room in the west, a room in the east, and between them a corridor of 3 m at y = 15"""
    width, height = 3, 3

    def stands(self, x, y):
        return 0 < y < 30 and (0 < x < 10 or 20 < x < 30) or 10 <= x <= 20 and 13.5 < y < 16.5

    def up(self, x, y):
        return 0.5


class Traps(Made):
    def setUp(self):
        super().setUp()
        self.ground = Corridor()
        self.root["Door List"] = gff.List([placed("Gate", 1.0, 15.0, LinkedTo=gff.CExoString("OUT")), placed("Inner Door", 20.0, 15.0, LinkedTo=gff.CExoString(""))])
        self.root["Placeable List"] = gff.List([chest("Barrel", 5.0, 5.0), chest("Chest", 28.0, 15.0)])
        grading.SEEN.clear()

    def set(self):
        """[(where, the trap)] of all that is trapped in the saved area"""
        return [(yardstick.name_of(one), self.yard.traps[int(one["TrapType"])]) for key in ("TriggerList", "Door List", "Placeable List") for one in self.root[key] if int(one.get("TrapFlag", 0))]

    def test_words(self):
        for said, orders, never, gone in (
                ("three traps in the corridor and one on the chest, for level 5, no gas", [(3, "", "way"), (1, "", "chest")], {"gas"}, False), ("trap the chest", [(1, "", "chest")], set(), False),
                ("two fire traps before the treasure", [(2, "fire", "before")], set(), False), ("a poisoned dart trap on every door", [(99, "gas", "door")], set(), False), ("traps for level 5", [(3, "", "way")], set(), False),
                ("remove the traps", [], set(), True), ("no traps", [], set(), True), ("make the traps fit for level 5", [], set(), False), ("put the traps in the hall", [(3, "", "way")], set(), False), ("put the best loot in the crate and 2 lightning traps on the chests", [(2, "electrical", "chest")], set(), False)):
            found = snares.read(said)
            self.assertEqual(([order[:3] for order in found[0]], found[1], found[2]), (orders, never, gone), said)
        self.assertEqual([sorted(grading.understood(said).parts) for said in ("two traps, one on the chest, level 5", "better loot and a trap in the hall", "make it fit for level 5")], [["traps"], ["loot", "traps"], ["fights", "loot", "traps"]])

    def test_traps_for_level_5_wait_where_people_pass(self):
        said = self.grade("three traps in the corridor and one on the chest, for level 5, no spikes")
        self.assertEqual(sorted(name for name, _ in self.set()), ["AU_TRAP", "AU_TRAP", "AU_TRAP", "Chest"], said)
        for _, one in self.set():
            self.assertLessEqual(one.harm, self.yard.hit_points(5) / 2)
            self.assertLessEqual(one.undo, self.yard.skill(5))
            self.assertNotEqual(one.name, "spike")
        for one in self.root["TriggerList"]:
            x, y = yardstick.spot(one)
            self.assertTrue(8 <= x <= 22 and 13 <= y <= 17, (x, y))  # in the corridor, and not where they come in
            across = [float(corner["PointY"]) for corner in one["Geometry"]]
            self.assertGreaterEqual(max(across) - min(across), 2)  # nobody walks around it
            self.assertAlmostEqual(float(one["ZPosition"]), 0.5)
        self.assertNotIn("AU_LOOT", str(self.root))  # nobody spoke of loot
        self.assertIn("Nothing there is out of line", self.told("does it fit level 5?"))
        before = self.saved()["mine.git"]
        self.assertIn("Nothing had to change", self.grade("fit the traps for level 5"))
        self.grade("three traps in the corridor and one on the chest, for level 5, no spikes")
        self.assertEqual(self.saved()["mine.git"], before)  # said once more, it is not twice as many
        self.grade("another trap on the barrel, level 5")
        self.assertEqual(len(self.set()), 5)

    def test_a_trap_of_level_10_is_wrong_for_level_5_and_the_other_way(self):
        self.root["Placeable List"][1] |= {"TrapFlag": gff.Byte(1), "TrapType": gff.Byte(2), "TrapDetectDC": gff.Byte(22), "DisarmDC": gff.Byte(36), "VarTable": trap(0) and gff.List([gff.Struct(0, Name=gff.CExoString("AU_TRAP"), Type=gff.Dword(1), Value=gff.Int(30))])}
        self.assertIn("Chest at 28, 15: that trap is for level 28", self.told("does it fit level 5?"))
        self.assertIn("a minor spike trap instead of the deadly spike one", self.grade("fit the traps for level 5"))
        self.assertIn("Nothing there is out of line", self.told("does it fit level 5?"))
        said = self.told("does it fit level 10?")  # it isn't too hard, and yet no trap for them
        self.assertRegex(said, "a minor spike trap, 7 harm on average, to find 10, to undo 22: weak for level 10")
        self.assertIn("Nothing there is too hard for that level, but what is called weak was made for a lower one", said)
        with self.assertRaisesRegex(ValueError, "No fire trap is for level 5: the weakest one, minor fire, begins at level 11.*Nothing was changed"):
            self.grade("a fire trap on the chest, level 5")

    def test_a_trap_that_somebody_set_by_hand_stays_until_the_user_has_seen_it(self):
        self.root["TriggerList"] = gff.List([trap(2)])
        self.assertIn("Old Trap at 20, 20: stays, though its deadly spike trap doesn't fit", self.grade("fit it for level 5", sure=True))
        self.assertEqual(int(self.root["TriggerList"][0]["TrapType"]), 2)
        self.grade("two traps in the corridor, level 5")
        self.assertEqual([one.row == 2 for _, one in self.set()], [True, False, False])
        self.assertIn("Old Trap at 20, 20: a minor spike trap instead", self.grade("fit it for level 5", sure=True))
        self.assertIn("its trap goes", self.grade("remove the traps, level 5"))
        self.assertEqual((self.set(), len(self.root["TriggerList"])), ([], 0))

    def test_what_is_not_possible_is_said(self):
        said = self.grade("four traps on the doors, level 5")
        self.assertEqual([name for name, _ in self.set()], ["Inner Door"])  # not the one that leads out of the area
        self.assertIn("NOT POSSIBLE: 3 more on a door", said)


class Fights(Made):
    def setUp(self):
        super().setUp()
        self.files |= {f"{row['resref']}.utc": base.as_gff(gff.Struct(nothing, FactionID=gff.Word(2 if row["resref"] == "friend" else 1), Race=gff.Byte(int(row["resref"] in ("fly", "wasp"))), Appearance_Type=gff.Word(n)), b"UTC ") for n, row in enumerate(CREATURES)}
        self.root["Encounter List"] = gff.List([encounter("Giants", 16, 5)])
        for who, code in zip(self.root["Encounter List"][0]["CreatureList"], ("storm", "ogre")):
            who["ResRef"] = gff.ResRef(code)
        grading.SEEN.clear()

    def there(self):
        return [str(who["ResRef"]) for who in self.root["Encounter List"][0]["CreatureList"]]

    def test_an_encounter_gets_others_of_its_kind(self):
        said = self.grade("make this fit for a level 5 party", sure=True)
        self.assertIn("Giants at 5, 5: stays. With sure=true: storm 16 out, Ogrillon 2 in", said)  # Friend fights nobody, 7 is too much, a wasp is no giant, and the king is somebody of the story
        self.assertEqual(self.there(), ["storm", "ogre"])  # the user hasn't seen it before
        self.grade("make this fit for a level 5 party", sure=True)
        self.assertEqual(self.there(), ["ogre", "ogrillon"])
        self.assertIn("Nothing there is out of line", self.told("does it fit level 5?"))
        before = self.saved()["mine.git"]
        self.assertIn("Nothing had to change", self.grade("make this fit for a level 5 party"))
        self.assertEqual(self.saved()["mine.git"], before)
        self.grade("stronger monsters, for level 12")  # it is ours now
        self.assertEqual(self.there(), ["hill", "fire"])
        self.assertIn("The encounter Giants is too strong for level 1", self.told("does it fit level 1?"))

    def test_nobody_of_that_kind(self):
        self.root["Encounter List"][0]["CreatureList"] = gff.List([gff.Struct(0, ResRef=gff.ResRef("fly"), CR=gff.Float(0.25))])
        self.assertIn("nobody of that kind has a challenge of 7 to 13", self.grade("fit the encounters for level 12"))

    def test_who_stands_there_is_only_told(self):
        self.root["Creature List"] = gff.List([monster("Dragon", 20)])
        before = [*self.root["Creature List"]]
        self.assertIn("isn't changed. Out of line with level 5: Dragon (20)", self.grade("make the monsters fit level 5"))
        self.assertEqual(self.root["Creature List"], before)


class Roads(unittest.TestCase):
    def test_how_far_something_is_on_foot(self):
        """A wall across the area with a gap in the north: what lies behind it is far, though it is near"""
        class Ground:
            width, height = 3, 3
            def stands(self, x, y):
                return 0 < x < 30 and 0 < y < 30 and not (14 < x < 16 and y < 25)
        them = ways.Ways(Ground(), [(5.0, 5.0)])
        self.assertLess(them.meters(12, 5), 8)
        self.assertGreater(them.meters(18, 5), 40)
        self.assertGreater(them.wide(5, 5), them.wide(15, 27))
        way = them.way(18, 5)
        self.assertLess(ways.math.dist(way[0], (5, 5)), 3)
        self.assertTrue(any(y > 25 for _, y in way))
        self.assertEqual(ways.Ways(None, [(0.0, 0.0)]).meters(3, 4), 5)


class Tool(base.WithToolset):
    def test_grade_measures_the_open_module(self):
        bad, said, _ = self.call("grade", area="area1")
        self.assertFalse(bad, said)
        self.assertRegex(said, "Say for which level|its fights suit")


if __name__ == "__main__":
    unittest.main()
