import collections
import math
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

from nwn import gff

import test_harness as base
import paper
import test_rehearsal
import test_smallgame
import aurora_mcp
from creatures import text as in_words

import grading
import hoard
import module_check
import rising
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


def world():
    """For kept results: that game with a meadow, a chest, and its things in the palette"""
    import paper
    import test_smallgame
    from test_kept import MEADOW
    folders = {}
    for code, name, folder, _, _ in ITEMS:
        folders.setdefault(folder, []).append(gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef(code)))
    shelves = gff.List([gff.Struct(0, NAME=gff.CExoString(folder), LIST=gff.List(rows)) for folder, rows in folders.items()])
    things = {"itempalstd.itp": base.as_gff(gff.Struct(nothing, MAIN=shelves), b"ITP ")} | {f"{code}.uti": item(name, price) for code, name, _, price, _ in ITEMS}
    box = {"HasInventory": gff.Byte(1), "Useable": gff.Byte(1), "Static": gff.Byte(0), "OnOpen": gff.ResRef(""), "OnDeath": gff.ResRef("")}
    flat = b"beginwalkmeshgeom tmead_0\n  position 0 0 0\n  orientation 0 0 0 0\n  verts 4\n    -5 -5 0\n    5 -5 0\n    5 5 0\n    -5 5 0\n  faces 2\n    0 1 2 1 0 0 0 1\n    0 2 3 1 0 0 0 1\n"
    ground = {"tmead.set": MEADOW.encode(), "tmead_0.wok": flat, "surfacemat.2da": table("Label Walk", "Air 0", "Grass 1")}
    return paper.World(GAME | things | ground | test_smallgame.functions() | paper.prints("placeable", {"plc_chest1": "Chest"}, **box) | paper.prints("waypoint", {"nw_waypoint001": "Waypoint"}))


def keep():
    """For kept results: the keep of the small game, whose rooms are furnished, with the tables and the things of this one, and with chests that can be opened"""
    import test_smallgame
    small = test_smallgame.world()
    own = {name: data for name, data in world().files.items() if name.endswith((".2da", ".nss", ".uti")) and name not in ("surfacemat.2da", "classes.2da") or name == "itempalstd.itp"}
    boxes = {}
    for name in ("plc_chest1.utp", "plc_barrel.utp"):
        fields = load_gff(small.files[name])[0]
        boxes[name] = base.as_gff(gff.Struct(nothing, **{**fields, "LocName": text(name[4:-4].strip("1").title()), "HasInventory": gff.Byte(1), "Useable": gff.Byte(1), "Static": gff.Byte(0)}), b"UTP ")
    return small._replace(files=small.files | own | boxes)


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
        self.game, self.ground, self.every, self.order = dict(GAME), None, {}, ()
        self.yard = yardstick.Yard(get=self.game.get)
        self.root = gff.Struct(nothing, **{name: gff.List([]) for name in ("Creature List", "Placeable List", "Door List", "TriggerList", "Encounter List")})
        self.files = {"mine.are": base.as_gff(gff.Struct(nothing, Name=text("Old Mine"), Tag=gff.CExoString("mine"), Width=gff.Int(3), Height=gff.Int(3)), b"ARE ")}

    def saved(self):
        return self.files | {"mine.git": base.as_gff(self.root, b"GIT ")}

    def grade(self, what, seen_first=True):
        """As the tool does it, and the user says yes. What changes is saved"""
        with mock.patch.object(grading, "there", lambda *_: False):
            changed, scripts, said = grading.graded("Old Mine", rising.stepwise(what), self.saved(), (), seen_first, self.yard, ITEMS, (lambda code: self.ground) if self.ground else None, CREATURES, every=self.every,
                                                    order=self.order)
        if changed:
            self.root = load_gff(changed["mine.git"])[0]
        self.scripts = scripts
        return "\n".join(said)

    def told(self, what="how hard is it?"):
        return "\n".join(grading.measured("Old Mine", rising.stepwise(what), self.saved(), (), self.yard, self.every, self.order))


class Measures(Made):
    def test_whom_nobody_has_saved_in_the_toolset_yet_counts_with_their_levels(self):
        """Somebody who was just made still has the challenge of the commoner they were copied from, so a chief of level 8 was measured as one"""
        rate = yardstick.rated({}, self.yard)
        for cr, levels, hard in ((0.25, 8, 5), (4.0, 8, 4.0), (6.0, 8, 6.0), (2.0, 8, 5), (0.25, 3, 2), (0.25, 1, 0.25)):  # what is saved counts as long as it can be right
            self.assertEqual(yardstick.challenge(cr, {"ClassList": [{"Class": 0, "ClassLevel": levels}]}, rate), hard, (cr, levels))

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
        self.assertAlmostEqual(yardstick.rating(yardstick.Yard.fair(1, 1)), 0.42, 2)  # one person of the first level has a goblin or two, and nobody who is weaker than nothing

    def test_two_of_a_kind_are_two_steps(self):
        self.assertEqual([round(yardstick.at_once([yardstick.steps(cr)] * many), 6) for cr, many in ((3, 1), (3, 2), (3, 4), (0.5, 2), (0.25, 4))], [3, 5, 7, 1, 1])
        self.assertEqual([yardstick.rating(yardstick.steps(cr)) for cr in (0.25, 0.5, 1, 7)], [0.25, 0.5, 1, 7])
        self.assertEqual(yardstick.at_once([]), -math.inf)

    def test_who_stands_together_fights_together(self):
        """Four goblins by one fire were as easy as one of them, and twenty, too"""
        self.root["Creature List"] = gff.List([*(monster("Goblin", 0.25, x=5.0 + n, y=5.0) for n in range(4)), monster("Wolf", 1, x=60.0), monster("Wolf", 1, x=72.0), monster("Wolf", 1, x=84.0), monster("Cook", 9, group=2)])
        there = yardstick.fights(self.root, self.saved())
        self.assertEqual([([*one.foes], one.where, round(one.hard, 1)) for one in there], [([("Goblin", 0.25)] * 4, (6.5, 5.0), 1), ([("Wolf", 1.0)] * 3, (72.0, 5.0), 4.2)])  # each wolf hears the next one, though the last is far from the first
        self.root["Encounter List"] = gff.List([encounter("Orcs", 4, 6), encounter("Archers", 5), encounter("Nobody")])  # all of them at one spot
        there = yardstick.fights(self.root, self.saved())
        self.assertEqual((len(there), len(there[-1].calls), round(there[-1].hard, 1)), (3, 3, 10.2))
        self.assertIn("encounter Orcs and Archers and Nobody at 5, 5: challenge 4 to 6, 6 to 12 at once, as hard as one of 10.2", self.told())
        self.root["TriggerList"] = gff.List([placed("Ambush 2", 40.0, 5.0, VarTable=gff.List([gff.Struct(0, Name=gff.CExoString(yardstick.CALLS), Type=gff.Dword(2), Value=gff.Float(17.0))]))])
        self.assertIn("Ambush 2 at 40, 5: calls enemies, together as hard as one of 17", self.told())
        self.assertIn("Ambush 2 at 40, 5 is too strong for level 5", self.told("does it fit level 5?"))


class Sentences(unittest.TestCase):
    def test_one_room_of_a_place_that_gets_harder(self):
        """"Harder from room to room, level 3 to 8", said of one of six rooms, broke with KeyError: 1"""
        way = SimpleNamespace(meters=lambda x, y: x)
        some = rising.parts({0: 3, 5: 8}, {3: {(0, 0)}}, [3], way, (6, 1))
        self.assertEqual((some[0].level, some[-1].level), (3, 8))
        self.assertEqual(sum(len(part.tiles) for part in some), 6)

    def test_level_and_people(self):
        for said, level, party, asks in (("make this fit for a level 10 party", 10, 4, False), ("for one player of level 3", 3, 1, True), ("does it fit a party of six of 5th level?", 5, 6, True), ("levels 4 to 8, two players", 6, 2, True), ("loot for level 4", 4, 4, False),
                                         ("how hard is it?", 0, 4, True), ("", 0, 4, True), ("fit it for a level 7 character", 7, 1, False), ("make it fit for a level 5 party of three", 5, 3, False)):
            self.assertEqual(grading.understood(said)[:3], (level, party, asks), said)
        with self.assertRaisesRegex(ValueError, "Levels go from 1 to 40, not 99"):
            grading.understood("level 99")

    def test_words_for_a_level_that_rises(self):
        six = (1, 2, 3, 4, 5, 6)
        for said, wanted in (("make this harder from chamber to chamber, level 3 to 8", {0: 3, 5: 8}), ("each room harder than the one before, from level 3 to level 8", {0: 3, 5: 8}),
                             ("it shall get harder with every room, level 3-8", {0: 3, 5: 8}), ("the deeper one goes the harder it gets, level 3 to 8", {0: 3, 5: 8}), ("harder towards the end, level 3 to 8", {0: 3, 5: 8}),
                             ("from level 3 at the entrance to level 8 in room 6", {0: 3, 5: 8}), ("rising from level 3 to level 8", {0: 3, 5: 8}), ("gradually harder, level 3 to 8", {0: 3, 5: 8}),
                             ("easier from room to room, level 3 to 8", {0: 8, 5: 3}), ("harder from room to room, level 3 in room 1, level 5 in room 3 and level 10 in room 6", {0: 3, 2: 5, 5: 10}),
                             ("harder from room to room, room 1 is for level 3, room 6 for level 8", {0: 3, 5: 8}), ("harder from room to room up to level 8", {0: 4, 5: 8}),
                             ("harder from room to room, starting at level 3", {0: 3, 5: 6}), ("harder from room to room, for level 5", {0: 4, 5: 7}), ("harder room by room", {0: 3, 5: 6})):
            rise = rising.read(rising.stepwise(said), six, 4)
            self.assertEqual(rise.at, wanted, said)
            self.assertEqual(bool(rise.told), len(yardstick.levels_in(said)) < 2, said)
            self.assertNotRegex(rise.rest, r"\d|level|bit by bit", said)
        for said, rest in (("make this harder from room to room, level 3 to 8, and two traps in room 5", "make this harder, and two traps in room 5"),
                           ("better loot from room to room, from level 3 at the entrance to level 8 in room 6, and no gas", "better loot, and no gas"),
                           ("two chests in room 2, harder from room to room, level 3 to 8", "two chests in room 2, harder")):
            self.assertEqual(rising.read(rising.stepwise(said), six).rest, rest)
        for said in ("a trap in each room, level 5", "make this for level 3 to 8", "two traps in each chamber and better loot", "make the last chamber harder", "this for level 5, but room 6 for level 8",
                     "better loot in every room", "a patrol that goes from the first to the last chamber"):
            self.assertIsNone(rising.read(rising.stepwise(said), six), said)
        with self.assertRaisesRegex(ValueError, "from which level to which"):
            rising.read(rising.stepwise("harder from room to room"), six)
        self.assertEqual(rising.spread({0: 3, 5: 8}, 6), [3, 4, 5, 6, 7, 8])
        self.assertEqual(rising.spread({0: 3, 2: 5, 5: 10}, 6), [3, 4, 5, 7, 8, 10])
        self.assertEqual([grading.understood(f"make this {how}, level 5").rich for how in ("more dangerous", "richer", "less difficult", "poorer")], [0, 1, 0, -1])

    def test_a_local_model_gets_the_tool_for_such_wishes(self):
        words = re.compile(base.aurora_mcp.shelf.SHELF["levels"].words, re.I)
        for said in ("make the loot fit for a level 5 party, and the chest at the back is the best one", "three traps in the passages and one on a chest, for level 5, but no gas", "is this too hard for us?"):
            self.assertTrue(words.search(said), said)
            self.assertEqual(grading.understood(said).asks, said.endswith("?"))
        self.assertFalse(grading.understood("a box holds a doll").asks)  # without the word chest it was taken for a question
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
        self.assertIn("Old Mine: its fights suit 4 players of level 8.", self.told())  # the orcs, for the other fight is easier, and the farmer fights nobody
        said = self.told("does it fit level 5?")
        self.assertIn("suit 4 players of level 8. Measured for level 5:", said)
        for row in ("2 x Goblin, Ogre at 5, 5: challenge 1 to 5, together as hard as one of 6.2", "encounter Orcs at 5, 5: challenge 4 to 6, 2 to 4 at once, as hard as one of 8.2", "Chest at 5, 5: crown (900), put in by hand", "Barrel at 5, 5: the game's own treasure", "Box at 5, 5: filled by the script my_own",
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

    def test_a_watched_chest_gets_its_loot_and_is_watched_still(self):
        """A script in front that runs the old one first fills nothing. It was taken for one of the user's own, and the chest stayed empty"""
        crate = self.root["Placeable List"][1]
        crate["OnOpen"] = gff.ResRef("au_react")
        module_check.with_variables(crate, {"AU_NEXT_OPENED": "nw_o2_generallow"})
        with mock.patch.object(module_check, "CHAINS", [{"au_react": {"OnOpen": "AU_NEXT_OPENED"}}]):
            self.grade("make this fit for a level 5 party of four")
            crate = self.root["Placeable List"][1]
            self.assertEqual((str(crate["OnOpen"]), hoard.variable(crate, "AU_NEXT_OPENED"), str(crate["OnDeath"])), ("au_react", "au_loot", "au_loot"))
            self.assertIn("Nothing there is out of line", self.told("does it fit level 5?"))
            self.assertIn("Nothing had to change", self.grade("make it fit for a level 5 party"))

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

    def test_what_somebody_made_by_hand_is_named_or_stays(self):
        self.root["Placeable List"].extend([chest("Altar", 10.0, 5.0, ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("crown")), gff.Struct(1, InventoryRes=gff.ResRef("note"))])), chest("Lever box", 12.0, 5.0, OnOpen=gff.ResRef("my_own"))])
        of = lambda n: (len(self.root["Placeable List"][n].get("ItemList") or ()), str(self.root["Placeable List"][n]["OnOpen"]))
        for what, seen_first, why in (("fit it for level 5", False, "it holds things put in by hand"), ("fit it for level 5, but leave what I made by hand as it is", True, "it holds things put in by hand"),
                                      ("fit it for level 5. Don't touch the altar", True, "as the user wants it")):  # who wants no preview sees no table before it is done
            said = self.grade(what, seen_first)
            self.assertIn(f"Altar at 10, 5: stays, {why}", said)
            self.assertIn("Lever box at 12, 5: stays, it has the script my_own", said)
            self.assertEqual(("Made by hand, so they stay as they are: Altar at 10, 5." in said, "Tell the user" in said), ("holds" in why, False))
            self.assertEqual((of(5), of(6)), ((2, ""), (0, "my_own")))
        with self.assertRaisesRegex(ValueError, "Nothing in Old Mine is called 'throne', so it can't be left alone. There are: Altar, .*Nothing was changed"):
            self.grade("fit it for level 5, leave the throne alone")
        said = self.grade("fit it for level 5")
        self.assertIn("Altar at 10, 5: common: 1 of the common list, up to 5 gold; too dear, so taken out: Crown. What else is in it stays", said)
        self.assertIn('Tell the user: made by hand, and changed by this: Altar at 10, 5. Shall one stay? Say so in what: "leave the Altar as it is".', said)
        self.assertEqual((of(5), of(6)), ((1, "au_loot"), (0, "my_own")))  # the note is still there
        self.assertNotIn("Tell the user", self.grade("fit it for level 5"))

    def test_words_for_what_shall_stay(self):
        for said, left, hand, parts in (("fit it for level 5, but leave the altar and the lever box as they are", ("altar", "lever box"), None, 3), ("fit it for level 5 and don't touch the traps", ("traps",), None, 3),
                                        ("better loot, also in what was made by hand", (), True, 1), ("better loot, leave everything I placed alone", (), False, 1), ("traps that keep people out", (), None, 1)):
            wish = grading.understood(said)
            self.assertEqual((wish.spared, wish.hand, len(wish.parts), wish.asks), (left, hand, parts, False), said)
        self.root["TriggerList"] = gff.List([trap(2)])
        self.assertNotIn("Traps:", self.grade("fit it for level 5 and don't touch the traps"))
        self.assertIn("Old Trap", self.grade("fit it for level 5"))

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

    def test_the_best_loot_lies_by_the_chief(self):
        """It lay at the far end, whoever kept it: a dragon in the great hall slept beside an old barrel"""
        self.ground = Corridor()
        self.root["Door List"] = gff.List([placed("Gate", 1.0, 15.0, LinkedTo=gff.CExoString("OUT"))])
        here = lambda *who: self.root.update({"Creature List": gff.List(who), "Placeable List": gff.List([chest("Chest", 28.0, 25.0), chest("Coffer", 5.0, 27.0), chest("Barrel", 4.0, 28.0)])})
        for who, best in (((), "Chest"), ((monster("Goblin Chieftain", 3, x=3.0, y=26.0),), "Coffer"), ((monster("Goblin", 1, x=3.0, y=26.0),), "Chest"), ((monster("Goblin", 1, x=25.0, y=5.0), monster("Dragon", 9, x=3.0, y=26.0)), "Coffer"),
                          ((monster("Goblin", 4, x=25.0, y=5.0), monster("Ogre", 5, x=3.0, y=26.0)), "Chest"), ((monster("Old King", 5, group=2, x=3.0, y=26.0),), "Chest")):  # an ogre among such goblins keeps no treasure, and a friend has none to keep
            here(*who)
            self.grade("loot for level 5")
            self.assertEqual({name for name, kind in self.kinds().items() if kind == "best"}, {best}, [yardstick.name_of(one) for one in who])
        here(monster("Goblin Chieftain", 3, x=9.0, y=5.0))
        far = hoard.keeper(self.root, self.saved(), self.yard, ways.Ways(self.ground, [(1.0, 15.0)]))
        self.assertTrue(far(5, 5) < 6 and far(21, 5) > 25, "12 meters through the wall are 30 on foot")
        here(monster("Goblin Chieftain", 3, x=3.0, y=26.0))
        self.grade("loot for level 5, the chest at the back is the best one")  # what the user says counts more
        self.assertEqual(self.kinds()["Chest"], "best")
        self.grade("a trap on the chest, level 5")  # that one, and not the one that would be the best by itself
        self.assertEqual([yardstick.name_of(one) for one in self.root["Placeable List"] if int(one.get("TrapFlag", 0))], ["Chest"])

    def test_how_many_shall_have_something(self):
        for said, few in (("loot for level 5", (None, False)), ("loot for level 5, only in the ten best places", (10, True)), ("loot in the best ten, level 5", (10, False)), ("loot for level 5 in 10 of the coffins", (10, False)),
                          ("fill three of them, level 5", (3, False)), ("ten of the coffins get loot for level 5", (10, False)), ("loot for level 5, at most 12 containers", (12, True)), ("loot for level 5, but only in some of them", (0.2, True)),
                          ("not every coffin has something in it, loot for level 5", (0.2, True)), ("loot for level 5 in one in four", (0.25, False)), ("loot for level 5 in every fifth coffin", (0.2, False)),
                          ("loot for level 5 in half of them, the others stay empty", (0.5, True)), ("only one of the chests has loot for level 5", (1, True)),
                          ("better loot for level 5, two of the chests are locked", (None, False)), ("the two best items in the chest at the back, level 5", (None, False)), ("better loot in the first two chambers", (None, False)),
                          ("better loot and traps on three of the chests, level 5", (None, False)), ("two traps, only one on a chest, and loot for level 5", (None, False)), ("fill the chests again every other hour", (None, False)),
                          ("only better loot, no traps", (None, False)), ("loot for a party of ten, level 5", (None, False))):
            self.assertEqual(grading.understood(said).few, few, said)

    def test_only_some_of_them_have_loot(self):
        """Every one of sixty coffins had something in it, and nobody could say it otherwise"""
        things = lambda: self.root.update({"Placeable List": gff.List([*(chest("Coffin", 5.0 + 20 * (n // 10), 5.0 + n % 10, OnOpen=gff.ResRef("nw_o2_generallow"), OnDeath=gff.ResRef("nw_o2_generallow")) for n in range(40)),
                                                                       chest("Altar", 6.0, 6.0, OnOpen=gff.ResRef("my_own"))])})
        opens = lambda: collections.Counter((hoard.variable(one, "AU_LOOT"), str(one["OnOpen"])) for one in self.root["Placeable List"])
        things()
        said = self.grade("loot for level 5, only in the eight best places")
        self.assertEqual(opens(), {("best", "au_loot"): 1, ("good", "au_loot"): 2, ("common", "au_loot"): 5, ("", ""): 32, ("", "my_own"): 1}, "what the game puts into them is taken out, too, and what somebody made by hand is not")
        self.assertRegex(said, r"- 32 x Coffin at [\d,; ]+ and 28 more: empty")
        self.assertIn("32 of the 41 things that players can open in Old Mine are empty: Coffin. They look into each one, so tell the user.", said)
        full = collections.Counter(5 + 20 * ((int(yardstick.spot(one)[0]) - 5) // 20) for one in self.root["Placeable List"] if hoard.variable(one, "AU_LOOT"))
        self.assertEqual((len(full), max(full, key=full.get)), (4, 65), "something in each of the four heaps, and the most at the far end")
        self.assertIn('32 of the 41 things that players can open in Old Mine are empty: Coffin. They look into each one. Tell the user: "loot for level 5" fills them all, "loot for level 5, only in the ten best places" a few.',
                      self.told("does it fit level 5?"))
        self.assertIn("Nothing had to change", self.grade("loot for level 5, only in the eight best places"))
        self.grade("loot for level 5 in half of them")
        self.assertEqual((opens()["", ""], opens()["common", "au_loot"]), (20, 17))
        self.assertIn("Few places have so many. Would less do?", self.grade("loot for level 5"))
        self.assertEqual(opens()["", ""], 0)
        self.grade("loot for level 5, but not in every coffin")
        self.assertEqual((opens()["", ""], opens()["best", "au_loot"]), (32, 1))
        things()
        said = self.grade("loot for level 5 in three of the coffins")  # of the others nobody said a word
        self.assertEqual(opens(), {("best", "au_loot"): 1, ("good", "au_loot"): 1, ("common", "au_loot"): 1, ("", "nw_o2_generallow"): 37, ("", "my_own"): 1})
        self.assertRegex(said, r"- 37 x Coffin at .*: stays as it is")
        self.assertNotIn("empty", said)

    def test_a_few_empty_ones_are_no_matter(self):
        self.root["Placeable List"] = gff.List([chest("Crate", 5.0 * n, 5.0) for n in range(1, 5)])
        self.root["Creature List"] = gff.List([monster("Ogre", 5)])
        self.assertNotIn("They look into each one", self.told())
        self.root["Placeable List"].append(chest("Crate", 40.0, 5.0))
        self.assertIn("All 5 things that players can open in Old Mine are empty: Crate.", self.told())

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

    def spots(self):
        return [yardstick.spot(one) for one in self.root["TriggerList"]]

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

    def test_a_trap_that_somebody_set_by_hand_is_named_or_stays(self):
        self.root["TriggerList"] = gff.List([trap(2)])
        self.assertIn("Old Trap at 20, 20: stays, though its deadly spike trap doesn't fit: somebody made it by hand", self.grade("fit it for level 5", False))
        self.assertIn("Old Trap at 20, 20: its trap stays, as the user wants it", self.grade("remove the traps, but leave the old trap as it is. Level 5"))
        self.assertEqual(int(self.root["TriggerList"][0]["TrapType"]), 2)
        self.grade("two traps in the corridor, level 5")
        self.assertEqual([one.row == 2 for _, one in self.set()], [True, False, False])
        said = self.grade("fit it for level 5")
        self.assertIn("Old Trap at 20, 20: a minor spike trap instead", said)
        self.assertIn("Tell the user: made by hand, and changed by this: Old Trap at 20, 20", said)
        self.assertIn("its trap goes", self.grade("remove the traps, level 5"))
        self.assertEqual((self.set(), len(self.root["TriggerList"])), ([], 0))

    def test_the_deeper_the_harder(self):
        """And not where they come in: that keeps twice as much ground free there"""
        said = snares.read("six traps, never on the way in, and no gas")
        self.assertEqual(([order[:3] for order in said.orders], said.never, said.apart), ([(6, "", "way")], {"gas"}, 15.0))
        self.assertEqual(snares.read("six traps, no gas and not at the entrance")[1], {"gas"})
        said = self.grade("three traps, the deeper the harder, never on the way in, level 12")
        far = ways.Ways(self.ground, [(1.0, 15.0)])
        those = sorted((far.meters(*yardstick.spot(one)), self.yard.traps[int(one["TrapType"])].harm) for one in self.root["TriggerList"])
        self.assertGreater(len(those), 1, said)
        self.assertEqual([harm for _, harm in those], sorted(harm for _, harm in those), said)
        self.assertGreater(those[-1][1], those[0][1], said)
        self.assertGreater(those[0][0], 14)

    def test_what_is_not_possible_is_said(self):
        said = self.grade("four traps on the doors, level 5")
        self.assertEqual([name for name, _ in self.set()], ["Inner Door"])  # not the one that leads out of the area
        self.assertIn("NOT POSSIBLE: 3 more on a door", said)


class Rooms(Traps):
    """The same corridor, whose rooms have numbers: 1 in the west, 2 the corridor, 3 in the east"""
    def setUp(self):
        super().setUp()
        self.files |= {f"{code}.uti": item(name, price) for code, name, _, price, _ in ITEMS}
        self.every, self.order = {1: {(0, 0), (0, 1), (0, 2)}, 2: {(1, 1)}, 3: {(2, 0), (2, 1), (2, 2)}}, (1, 2, 3)
        self.root["Placeable List"].append(chest("Strongbox", 28.0, 5.0))

    def kinds(self):
        return {yardstick.name_of(one): (hoard.variable(one, "AU_LOOT"), hoard.variable(one, "AU_LEVEL")) for one in self.root["Placeable List"]}

    def test_traps_lie_in_the_room_that_is_meant(self):
        for said, there in (("two traps in room 3", lambda x, y: x > 20), ("a trap in room 2", lambda x, y: 10 < x < 20), ("a trap at the entrance of room 3", lambda x, y: 15 <= x < 20), ("a trap in front of room 3", lambda x, y: 15 <= x < 20),
                            ("two traps on the way to room 3", lambda x, y: 7 < x < 20), ("a trap before the chest in room 3", lambda x, y: x > 22 and math.dist((x, y), (28, 15)) < 5.1)):
            self.root["TriggerList"] = gff.List([])
            self.assertNotIn("NOT POSSIBLE", self.grade(f"{said}, level 5"), said)
            self.assertEqual((len(self.spots()), all(there(*spot) for spot in self.spots())), (2 if said.startswith("two") else 1, True), (said, self.spots()))
            before = self.saved()["mine.git"]
            self.grade(f"{said}, level 5")  # once more, it replaces the same ones
            self.assertEqual(self.saved()["mine.git"], before, said)

    def test_a_trap_in_each_room_and_two_spread_over_both(self):
        self.grade("a trap in room 1+2+3, level 5")
        self.assertEqual(sorted(int(x // 10) for x, _ in self.spots()), [0, 1, 2])
        self.grade("another two traps in room 1&3, level 5")
        self.assertEqual(sorted(int(x // 10) for x, _ in self.spots()), [0, 0, 1, 2, 2])
        self.grade("two traps in room 1, level 5")  # the others stay as they are
        self.assertEqual(sorted(int(x // 10) for x, _ in self.spots()), [0, 0, 1, 2, 2])
        self.assertIn("Old Mine, room 3:\nTraps:\n- 2 x The ground at", self.grade("remove the traps in room 3").replace("AU_TRAP", "The ground"))  # for that nobody has to name a level
        self.assertEqual(sorted(int(x // 10) for x, _ in self.spots()), [0, 0, 1])
        self.grade("no traps in room 1, but a trap in room 3 and one on the chest, level 5")
        self.assertEqual((sorted(int(x // 10) for x, _ in self.spots()), sorted(name for name, _ in self.set())), ([1, 2], ["AU_TRAP", "AU_TRAP", "Chest"]))

    def test_chests_and_doors_of_a_room(self):
        self.root["Placeable List"].append(chest("Coffer", 3.0, 25.0))
        self.grade("two traps in room 1 and one on the chest, level 5")  # the one that lies there, though a better one is in the east
        self.assertEqual([name for name, _ in self.set() if name != "AU_TRAP"], ["Coffer"])
        self.grade("remove the traps and put one on the chest at the back, level 5")
        self.assertEqual([name for name, _ in self.set()], ["Chest"])
        self.grade("trap the containers in room 3, level 5")  # all that are there, and nobody asked for more
        self.assertEqual([name for name, _ in self.set()], ["Chest", "Strongbox"])
        self.grade("a trap on the door of room 3, level 5")  # it stands between two rooms, and belongs to both
        self.assertEqual([name for name, _ in self.set()], ["Inner Door"])
        self.assertIn('NOT POSSIBLE: 1 on a door in room 1, for there is none. One on the ground where people come in: "a trap at the entrance of room 1"', self.grade("a trap on the door of room 1, level 5"))
        self.assertIn("NOT POSSIBLE: 1 on the ground before a chest in room 2, for there is none", self.grade("a trap before the chest in room 2, level 5"))

    def test_a_trap_before_every_chest(self):
        self.root["Placeable List"] = gff.List([chest("Coffer", 3.0, 25.0), chest("Chest", 28.0, 15.0), chest("Strongbox", 28.0, 5.0), chest("Crate", 18.0, 14.0)])
        said = self.grade("a trap before every chest, level 5")
        self.assertNotIn("NOT POSSIBLE", said)
        spots = self.spots()
        self.assertEqual([min(math.dist(spot, goal) for spot in spots) <= 5.5 for goal in ((3, 25), (28, 15), (28, 5), (20, 5))], [True] * 3 + [False], spots)  # a crate is no chest
        self.assertEqual(len(spots), 3)
        self.grade("remove the traps, and trap the chests, level 5")
        self.assertEqual(sorted(name for name, _ in self.set()), ["Chest", "Coffer", "Strongbox"])
        self.grade("a trap before every chest in room 3, level 5")
        self.assertEqual({int(x // 10) for x, _ in self.spots()}, {2})

    def test_a_trap_before_each_way_out(self):
        self.root["Door List"].append(placed("Back Gate", 29.0, 5.0, LinkedTo=gff.CExoString("YARD")))
        said = self.grade("a trap before each way out, level 5")
        self.assertNotIn("NOT POSSIBLE", said)
        for x, y in ((1.0, 15.0), (29.0, 5.0)):
            self.assertLessEqual(min(math.dist(spot, (x, y)) for spot in self.spots()), 10, self.spots())
        self.assertEqual(len(self.set()), 2)  # none at the door between two rooms

    def test_the_deeper_a_trap_the_harder_it_is_to_find(self):
        self.grade("three traps in the corridor, the deeper the harder, level 5")
        found = [int(one["TrapDetectDC"]) for one in sorted(self.root["TriggerList"], key=lambda one: yardstick.spot(one)[0])]
        self.assertEqual((len(found), sorted(set(found))), (3, found))

    def test_traps_are_spread_along_the_way(self):
        class Long:  # a corridor of 60 meters, 4 wide, with a narrow doorway after 50
            meters, wide = staticmethod(lambda x, y: x), staticmethod(lambda x, y: 3.0 if x == 50 else 4.0)
        spots = [(Long.wide(n, 0), 0, n, (float(n), 0.0), None) for n in range(8, 61)]
        first = lambda where, many: [some[0][2] for some in snares.shared_out(sorted(spots), snares.Order(many, "", where, "", False), many, Long)]
        self.assertEqual(first("way", 3), [17, 34, 50])  # each in the middle of its part, and the doorway counts more
        self.assertEqual((first("to", 1), first("entry", 2)), ([50], []))
        hall = [(12.0, 0, 70 + n, (70.0 + n, 0.0), None) for n in range(20)]
        self.assertEqual([some[0][2] for some in snares.shared_out(spots + hall, snares.Order(3, "", "way", "", False), 3, Long)], [17, 34, 50])  # a wide hall is no place where people have to pass

    def test_no_better_trap_of_its_kind(self):
        self.root["TriggerList"] = gff.List([trap(0)])
        self.root["TriggerList"][0] |= {"TrapDetectDC": gff.Byte(self.yard.traps[0].find), "DisarmDC": gff.Byte(self.yard.traps[0].undo)}
        said = self.grade("fit the traps for level 10")
        if "instead" not in said:
            self.assertNotIn("made by hand, and changed", said)

    def test_a_room_for_another_level_than_the_rest(self):
        said = self.grade("make this fit for level 5, but room 3 for level 8")
        self.assertEqual(self.kinds(), {"Barrel": ("common", "5"), "Chest": ("common", "8"), "Strongbox": ("best", "8")})
        self.assertIn("Old Mine, without room 3, for level 5:", said)
        self.assertIn("Old Mine, room 3, for level 8:", said)
        prices = lambda name: [yardstick.price_of(code, self.files, self.yard) for one in self.root["Placeable List"] if yardstick.name_of(one) == name for code in hoard.drawable(one, self.root)]
        self.assertTrue(max(prices("Barrel")) <= 500 < 600 < min(prices("Strongbox")) <= max(prices("Strongbox")) <= 800, prices("Strongbox"))
        self.assertEqual((hoard.variable(self.root, "AU_LEVEL"), bool(hoard.variable(self.root, "AU_LOOT_BEST_8"))), ("5", True))
        self.assertIn("Nothing there is out of line", self.told("does room 3 fit level 8?"))
        self.assertIn("Its room was made for level 8, other than the rest", self.told("does it fit level 5?"))
        before = self.saved()["mine.git"]
        self.assertIn("Nothing had to change", self.grade("make this fit for level 5, but room 3 for level 8"))
        self.assertEqual(self.saved()["mine.git"], before)
        self.grade("better loot in room 3, for level 5")  # as the rest: it needs no lists of its own any more
        self.assertEqual(({level for _, level in self.kinds().values()}, hoard.variable(self.root, "AU_LOOT_BEST_8")), ({"5"}, ""))

    def test_traps_on_the_way_to_a_room_of_another_level(self):
        """The way lies in the other rooms, so they are for the level of those. "One at the entrance" had lost the word trap, and room 3 all of its loot"""
        self.assertNotIn("NOT POSSIBLE", self.grade("make this fit for level 5, but room 3 for level 8. Two traps on the way to room 3, one at the entrance of room 2 and one before every chest in room 3"))
        self.assertEqual(sorted(int(x // 10) for x, _ in self.spots()), [0, 1, 1, 2, 2], self.spots())
        levels = {int(yardstick.spot(one)[0] // 10): hoard.variable(one, "AU_TRAP") for one in self.root["TriggerList"]}
        self.assertEqual(({levels[0], levels[1]}, {level for _, level in self.kinds().values()}), ({"5"}, {"5", "8"}))
        self.grade("remove the fire trap and the gas trap, level 5")
        self.assertEqual(self.spots(), [])

    def test_harder_from_room_to_room(self):
        said = self.grade("make this harder from room to room, level 3 to 8, and a trap in room 1+2+3")
        self.assertIn("Old Mine, by parts: room 1 level 3, room 2 level 6, room 3 level 8.", said)
        self.assertEqual({name: level for name, (_, level) in self.kinds().items()}, {"Barrel": "3", "Chest": "8", "Strongbox": "8"})
        self.assertEqual([kind for kind, _ in self.kinds().values()].count("best"), 1, "each room had a best one of its own")
        self.assertEqual({int(yardstick.spot(one)[0] // 10): hoard.variable(one, "AU_TRAP") for one in self.root["TriggerList"]}, {0: "3", 1: "6", 2: "8"})
        self.assertIn("Nothing to change in the chests of room 2.", self.grade("fill the chests, a trap in room 1+2+3"))  # nobody named a level, so each room keeps its own
        self.grade("fill the chests again after 10 minutes")
        self.assertEqual({(name, level) for name, (_, level) in self.kinds().items()}, {("Barrel", "3"), ("Chest", "8"), ("Strongbox", "8")})
        self.grade("better loot in room 3")
        self.assertEqual(self.kinds()["Chest"][1], "8")
        told = self.told("how hard is it?")
        self.assertIn("Old Mine, room 1: nobody there fights the player. Measured for 4 players of level 3", told)
        self.assertIn("Old Mine, room 3: nobody there fights the player. Measured for 4 players of level 8", told)
        self.grade("make this for level 5")
        self.assertEqual(({level for _, level in self.kinds().values()}, hoard.variable(self.root, rising.KEPT)), ({"5"}, ""))

    def test_a_room_keeps_its_level_when_nobody_names_one(self):
        """The last chamber was made for level 8, and one more wish for the whole mine, without a level, made it as easy as the rest"""
        self.grade("this for level 5, but room 3 for level 8")
        self.grade("fill the chests again after 10 minutes")
        self.assertEqual({name: level for name, (_, level) in self.kinds().items()}, {"Barrel": "5", "Chest": "8", "Strongbox": "8"})
        self.grade("two traps in room 3")
        self.assertEqual({hoard.variable(one, "AU_TRAP") for one in self.root["TriggerList"] if yardstick.spot(one)[0] > 20}, {"8"})

    def test_outside_it_goes_by_how_far_one_walks(self):
        self.every, self.order = {}, ()
        said = self.grade("harder towards the end, level 3 to 8")
        self.assertRegex(said, r"Old Mine, by parts: up to \d+ m from where people come in level 3, .*farther than \d+ m level 8\.")
        levels = {name: int(level) for name, (_, level) in self.kinds().items()}
        self.assertTrue(3 <= levels["Barrel"] < levels["Chest"] <= levels["Strongbox"] == 8, levels)
        self.grade("fill the chests again after 10 minutes")
        self.assertEqual({name: int(level) for name, (_, level) in self.kinds().items()}, levels)

    def test_how_hard_it_is_from_room_to_room(self):
        self.root["Creature List"] = gff.List([monster("Rat", 1, x=5.0, y=15.0), monster("Ogre", 7, x=25.0, y=15.0)])
        told = self.told("how hard is it from room to room?")
        self.assertRegex(told, r"(?s)room 1: its fights suit 4 players of level 1\..*room 3: its fights suit 4 players of level 7\..*Nobody fights the player in room 2\.")

    def test_how_hard_one_room_is(self):
        self.root["Creature List"] = gff.List([monster("Rat", 1, x=5.0, y=15.0), monster("Ogre", 7, x=25.0, y=15.0)])
        self.assertIn("Old Mine, room 3: its fights suit 4 players of level 7.", self.told("how hard is room 3?"))
        self.assertNotIn("Ogre", self.told("how hard is room 1?"))
        self.assertIn("Old Mine, room 2: nobody there fights the player. Measured for 4 players of level 7", self.told("how hard is room 2?"))  # as the area is
        with self.assertRaisesRegex(ValueError, "Old Mine has no room 9. Its rooms have the numbers 1, 2, 3. Nothing was changed"):
            self.told("how hard is room 9?")

    def test_a_room_stays_as_it_is(self):
        self.grade("fit it for level 5, but leave room 3 as it is")
        self.assertEqual(self.kinds(), {"Barrel": ("common", "5"), "Chest": ("", ""), "Strongbox": ("", "")})
        self.grade("loot for level 5, but not in room 1, and the chest in room 3 is the best one")
        self.assertEqual(self.kinds()["Chest"], ("best", "5"))
        with self.assertRaisesRegex(ValueError, "Room 2 has no container that players can open, so the best one can't be there"):
            self.grade("put the best loot into room 2, level 5")

    def test_encounters_of_one_room(self):
        self.files |= {f"{row['resref']}.utc": base.as_gff(gff.Struct(nothing, FactionID=gff.Word(1), Race=gff.Byte(0), Appearance_Type=gff.Word(n)), b"UTC ") for n, row in enumerate(CREATURES)}
        here, there = encounter("West", 16, 5), encounter("East", 16, 5)
        there["XPosition"] = gff.Float(25.0)
        self.root["Encounter List"] = gff.List([here, there])
        said = self.grade("make the monsters in room 3 fit for level 5")
        self.assertIn("East at 25, 5", said)
        self.assertNotIn("West", said)

    def test_words_for_rooms(self):
        """What a sentence is about: [(level, parts, rooms, rooms that it is not about)]"""
        every = {n: {(n, 0)} for n in range(1, 7)}
        both, all_ = {"loot", "traps"}, {"loot", "traps", "fights"}
        for said, meant in (
                ("make this fit for level 5 and put two traps in the hall", [(5, all_, (), ())]), ("make this fit for level 5 without traps", [(5, all_, (), ())]),
                ("this for level 5, but room 6 for level 8. Two traps on the way to room 6, one at the entrance of room 5 and one before every chest in room 3", [(5, all_, (), (6,)), (8, all_, (6,), ())]), ("better loot in room 6, for level 5", [(5, {"loot"}, (6,), ())]), ("room 6 for level 8 and a trap before every chest in room 6", [(8, all_, (6,), ())]), ("two traps in room 6 for level 8", [(8, {"traps"}, (), ())]),  # where they shall be stands in their orders
                
                ("this for level 5, but room 6 for level 8, and three traps there", [(5, all_, (), (6,)), (8, all_, (6,), ())]), ("loot for level 5 and traps for level 8", [(5, {"loot"}, (), ()), (8, {"traps"}, (), ())]),
                ("make this fit for level 5 and the traps for level 8", [(5, {"loot", "fights"}, (), ()), (8, {"traps"}, (), ())]), ("better loot everywhere except in room 6, level 5", [(5, {"loot"}, (), (6,))]),
                ("better loot and two traps in room 6, level 5", [(5, both, (6,), ())]), ("put better loot in room 3 and two traps in room 6, level 5", [(5, both, (3,), ())]), ("for level 5 and 3 traps in the hall", [(5, {"traps"}, (), ())]),
                ("make room 1&2&3&4&5&6 fit for level 5", [(5, all_, (), ())]), ("three traps in room 6 and better loot there, for level 8, and the rest for level 5", [(5, all_, (), (6,)), (8, both, (6,), ())])):
            self.assertEqual([(one.level, {*one.parts}, one.rooms, one.but) for _, one in grading.wishes(said, every, "Mine")], meant, said)
        whole = grading.wishes("this for level 5, but room 6 for level 8. Two traps on the way to room 6, one at the entrance of room 5 and two before every chest in room 3", every, "Mine")[0][0]
        self.assertEqual([(one.many, one.where, one.rooms) for one in snares.read(whole).orders], [(2, "to", (6,)), (1, "entry", (5,)), (snares.ALL, "before", (3,))], whole)
        for said, full in (("two traps in the hall, one at the door and 3 on the chests", "two traps in the hall, one trap at the door and 3 traps on the chests"), ("one chest in the hall and one at the door", None), ("a trap here, and one guard at the door", None), ("remove the traps and put one on the chest", "remove the traps and put one trap on the chest")):
            self.assertEqual(snares.in_full(said), full or said)
        for said, orders, never in (("2 traps in room 5 and 3 traps in the corridor", [(2, "way", (5,)), (3, "way", ())], set()), ("two traps in room 5 and 3 in room 2", [(2, "way", (5,)), (3, "way", (2,))], set()),
                                    ("in room 6 a trap", [(1, "way", (6,))], set()), ("two traps without gas in room 5", [(2, "way", (5,))], {"gas"}), ("add a trap to room 5", [(1, "way", (5,))], set()), ("traps, but no fire or gas", [(3, "way", ())], {"fire", "gas"}),
                                    ("two traps from room 2 to room 5", [(2, "way", (2, 5))], set()), ("trap the corridor to room 5", [(1, "to", (5,))], set())):
            found = snares.read(said)
            self.assertEqual(([(one.many, one.where, one.rooms) for one in found.orders], found.never), (orders, never), said)


class Fights(Made):
    def setUp(self):
        super().setUp()
        self.files |= {f"{row['resref']}.utc": base.as_gff(gff.Struct(nothing, FactionID=gff.Word(2 if row["resref"] == "friend" else 1), Race=gff.Byte(int(row["resref"] in ("fly", "wasp"))), Appearance_Type=gff.Word(n)), b"UTC ") for n, row in enumerate(CREATURES)}
        self.root["Encounter List"] = gff.List([encounter("Giants", 16, 5)])
        for who, code in zip(self.root["Encounter List"][0]["CreatureList"], ("storm", "ogre")):
            who["ResRef"] = gff.ResRef(code)

    def there(self):
        return [str(who["ResRef"]) for who in self.root["Encounter List"][0]["CreatureList"]]

    def test_an_encounter_gets_others_of_its_kind(self):
        self.assertIn("Giants at 5, 5: stays, though it doesn't fit (storm 16): somebody made it by hand", self.grade("make this fit for a level 5 party", False))
        self.assertEqual(self.there(), ["storm", "ogre"])  # the user doesn't see it before
        said = self.grade("make this fit for a level 5 party")
        self.assertIn("Giants at 5, 5: storm 16 out, Ogrillon 2 in", said)  # Friend fights nobody, 7 is too much, a wasp is no giant, and the king is somebody of the story
        self.assertIn("changed by this: Giants at 5, 5", said)
        self.assertEqual(self.there(), ["ogre", "ogrillon"])
        self.assertIn("Nothing there is out of line", self.told("does it fit level 5?"))
        before = self.saved()["mine.git"]
        self.assertIn("Nothing had to change", self.grade("make this fit for a level 5 party"))
        self.assertEqual(self.saved()["mine.git"], before)
        self.grade("stronger monsters, for level 12")  # it is ours now
        self.assertEqual(self.there(), ["hill", "fire"])
        self.assertIn("The encounter Giants is too strong for level 1", self.told("does it fit level 1?"))

    def test_six_at_once_are_weaker_ones(self):
        """Who comes goes by how many come: a list that is right for three would be a wall for eight"""
        one = self.root["Encounter List"][0]
        one["RecCreatures"], one["MaxCreatures"] = gff.Int(8), gff.Int(8)
        self.assertIn("Giants at 5, 5: storm 16 out, Ogrillon 2 in", self.grade("make this fit for a level 8 party"))  # Hill 7 would be right for three
        self.assertNotIn("too strong", self.told("does it fit level 8?"))
        one = self.root["Encounter List"][0]
        one["RecCreatures"], one["MaxCreatures"] = gff.Int(1), gff.Int(1)
        self.grade("stronger monsters, for level 8")
        self.assertEqual(self.there(), ["hill", "fire"])  # a single one may be stronger than the level

    def test_nobody_of_that_kind(self):
        self.root["Encounter List"][0]["CreatureList"] = gff.List([gff.Struct(0, ResRef=gff.ResRef("fly"), CR=gff.Float(0.25))])
        self.assertIn("nobody of that kind has a challenge of 7 to 13", self.grade("fit the encounters for level 12"))

    def test_who_stands_there_is_only_told(self):
        """Whoever stood there before may be somebody's own work. Who comes with a wish is in test_newcomers.py"""
        self.root["Creature List"] = gff.List([monster("Dragon", 20)])
        self.assertIn('- Dragon at 5, 5: stays, though too strong: as hard as one of 20, a fair fight is one of 5. Stood there before. To change them say "also the Dragon" in what', self.grade("make this fit for level 5"))
        self.assertIn("a fair fight is one of 5. As the user wants it", self.grade("make this fit for level 5, but leave the dragon as it is"))
        self.assertNotIn("VarTable", self.root["Creature List"][0])
        self.assertIn("a fair fight is one of 5. Nobody of that kind fits better", self.grade("make the monsters fit level 5"))  # a table for it isn't there
        self.assertEqual([(yardstick.name_of(one), float(one["ChallengeRating"])) for one in self.root["Creature List"]], [("Dragon", 20)])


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


class Shown(test_rehearsal.Stage):
    """Through the engine: what a wish for a level changes is part of one preview, and nothing is written before the user's yes"""
    def setUp(self):
        super().setUp()
        made = yardstick.Yard(get=GAME.get)
        self.enterContext(mock.patch.object(yardstick, "Yard", lambda *_, **__: made))
        self.enterContext(mock.patch.object(hoard, "of_the_palette", lambda *_: ITEMS))
        self.enterContext(mock.patch.object(snares, "blueprints", lambda *_: {}))
        files = {name: data for name, data in self.drv.check.files().items() if name not in ("area1.are", "area1.git", "module.ifo")}
        box = {"HasInventory": gff.Byte(1), "Useable": gff.Byte(1), "Static": gff.Byte(0)}
        files["chair.utp"] = base.as_gff(gff.Struct(nothing, TemplateResRef=gff.ResRef("chair"), Tag=gff.CExoString("CHEST"), LocName=text("Chest"), **box), b"UTP ")
        rows = gff.List([gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef(code)) for name, code in (("Barrel", "barrel"), ("Chest", "chair"))])
        files["placeablepalcus.itp"] = base.as_gff(base.struct(MAIN=rows), b"ITP ")
        yard = load_gff(self.drv.check.files()["area1.are"])[0]
        yard["Name"] = text("Old Yard")
        old = gff.Struct(nothing, **{"Placeable List": gff.List([chest("Altar", 15.0, 15.0, ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("crown"))])), chest("Barrel", 5.0, 5.0)])})
        files |= {"crown.uti": item("Crown", 900)} | {f"{code}.uti": item(name, price) for code, name, _, price, _ in ITEMS}
        base.write_mod(self.mod, files | {"area1.are": base.as_gff(yard, b"ARE "), "area1.git": base.as_gff(old, b"GIT ")})
        self.before = self.mod.read_bytes()

    def staged(self, code):
        with aurora_mcp.on_stage(aurora_mcp.wish) as stage:
            return load_gff(stage.check.files()[f"{code}.git"])[0]["Placeable List"]

    def test_an_area_with_chests_and_traps_is_one_preview_and_one_yes(self):
        self.fine("new_area", name="Goblin Camp", tileset="thill", width=4, height=4)
        self.fine("place", area="Goblin Camp", things=[{"what": "Chest", "x": 8 + 10 * n, "y": 15} for n in range(3)])
        said = self.fine("grade", area="Goblin Camp", what="loot for a level 5 party, and two traps on the chests, but no gas")
        self.assertIn("NOTHING WAS MADE YET. Preview 1, step 3: grade loot for a level 5 party, and two traps on the chests, but no gas (Goblin Camp).", said)
        self.assertIn("best: 1 of the best list", said)
        self.assertNotIn("Tell the user: made", said)  # all of it is new
        there = self.staged("goblincamp")
        self.assertEqual(sorted(hoard.variable(one, "AU_LOOT") for one in there), ["best", "common", "good"])
        self.assertEqual(sum(int(one.get("TrapFlag", 0)) for one in there), 2)
        said = self.fine("grade", area="Goblin Camp", what="does it fit level 5?")
        self.assertTrue(said.startswith("(As preview 1 shows it."), said)
        self.assertIn("Nothing there is out of line with that level", said)
        self.assertEqual(len(self.recipes.get(1)["steps"]), 3)
        self.untouched()
        done, meanwhile = self.made()
        with meanwhile:
            self.fine("make_it", user_said="yes")
        self.assertEqual(done, ["new_area", "Chest", "grade"])

    def test_a_chest_that_comes_later_gets_its_loot_too(self):
        """The engine's steps come first: what goes by what stands there is done once more behind them, and only for the same area"""
        played, joined = [], aurora_mcp.joined
        chests = lambda *xs: [{"what": "Chest", "x": x, "y": 15} for x in xs]
        with mock.patch.object(aurora_mcp, "joined", lambda one, name, *given, **more: played.append(name) or joined(one, name, *given, **more)):
            for name in ("Goblin Camp", "Wolf Camp"):
                self.fine("new_area", name=name, tileset="thill", width=4, height=4)
            self.fine("place", area="Goblin Camp", things=chests(8, 18))
            self.fine("grade", area="Goblin Camp", what="loot for a level 5 party")
            self.fine("place", area="Wolf Camp", things=chests(8))
            self.assertEqual(played, ["new_area", "new_area", "place", "grade", "place"])  # in the right order already, or elsewhere: nothing is played twice
            said = self.fine("place", area="Goblin Camp", things=chests(28))
            self.assertIn("Then done once more, for it goes by what stands there. grade loot for a level 5 party (Goblin Camp): ", said)
            self.assertTrue(all(hoard.variable(one, "AU_LOOT") for one in self.staged("goblincamp")) and len(self.staged("goblincamp")) == 3)
            self.assertEqual([name for name, _ in aurora_mcp.wish.steps], ["new_area", "new_area", "place", "place", "place", "grade"])
            self.assertTrue(self.call("place", area="Goblin Camp", things=[{"what": "Zeppelin", "x": 5, "y": 5}])[0])  # refused as ever, and the wish stays as it was
            self.assertEqual(len(aurora_mcp.wish.steps), 6)

    def test_an_area_that_is_there_is_changed_after_the_yes(self):
        self.assertIn("Which level", self.call("grade", area="Old Yard", what="make better loot")[1])
        said = self.fine("grade", area="Old Yard", what="make this fit for level 5")
        for words in ("NOTHING WAS MADE YET. Preview 1: 1. grade make this fit for level 5 (Old Yard).", "too dear, so taken out: Crown", "Tell the user: made by hand, and changed by this: Altar at 15, 15"):
            self.assertIn(words, said)
        self.assertIn("changed by this: Altar", self.on.area.call_args.kwargs["said"])
        self.untouched()
        self.fine("preview", number=1, drop="all")
        self.assertIn("Altar at 15, 15: stays, as the user wants it", self.fine("grade", area="Old Yard", what="make this fit for level 5, but leave the altar as it is"))
        self.untouched()

    def test_who_wants_no_preview_keeps_what_they_made(self):
        saved, files = [], self.drv.check.files()
        work = mock.Mock(plan=lambda: mock.Mock(**{"drv.check.files": lambda: files, "drv.check.kept": files, "entry": None}), ground=None, brought=lambda plan, *_: saved.append(plan.drv.check.kept["area1.git"]) or [])
        with mock.patch.object(aurora_mcp, "looks_first", lambda: False), mock.patch.object(aurora_mcp, "scripts_made", lambda scripts: []), mock.patch.object(aurora_mcp, "jobs", lambda: work):
            said = self.fine("grade", area="Old Yard", what="make this fit for level 5")
        self.assertIn("Made by hand, so they stay as they are: Altar at 15, 15. Does the user want those changed, too?", said)
        self.assertEqual([len(one.get("ItemList") or ()) for one in load_gff(saved[0])[0]["Placeable List"]], [1, 0])


class TooEarly(unittest.TestCase):
    """A tool of this library, called before the area is there, and its words in the hands of the engine"""
    def small(self, looks_first=True):
        """The small made-up game, which has a tileset for a castle, too"""
        game = test_smallgame.with_castles().with_files({name: data for name, data in GAME.items() if name.startswith(("traps", "t_", "itemvalue"))})
        return paper.opened(game, looks_first=looks_first)

    def test_an_area_that_is_not_there_is_made_by_the_engine_first(self):
        """A library's tool called too early hands on what isn't its own, and goes on with it: still one preview and one yes"""
        with self.small() as module:
            said = module.call("grade", area="Castle Library", what="loot for level 5")[0]
            self.assertIn("NOTHING WAS MADE YET. Preview 1: 1. new area Castle Library; 2. grade loot for level 5 (Castle Library).", said)
            self.assertIn("Castle Library was not there, so the engine made it first.", said)
            self.assertFalse([one for one in module.files() if one.endswith(".are")])
            said = module.call("grade", area="Castle Tower", what="loot for level 5")[0]  # a second one joins the same wish
            self.assertEqual([name for name, _ in aurora_mcp.wish.steps], ["new_area", "grade"] * 2, said)
            module.yes()
            self.assertEqual(sorted(one for one in module.files() if one.endswith(".are")), ["castlelibrary.are", "castletower.are"])

    def test_what_the_engine_cannot_use_goes_to_this_library(self):
        """Loot and traps in the words for a hall, or among the things to be placed: the same call does it, and says who"""
        for looks_first in (True, False):
            with self.subTest(looks_first), self.small(looks_first) as module:
                said = module.call("new_area", name="Castle Library", rooms="a library, loot for level 5, three zeppelins")[0]
                self.assertIn("Library levels took 'loot for level 5', with grade:\nCastle Library for level 5:", said)
                self.assertIn("LEFT OVER: 'three zeppelins'. No tool knows these words", said)
                self.assertNotIn("Not understood", said)
                said = module.call("place", area="Castle Library", things=[{"what": "Mushroom", "x": 15, "y": 15}, {"what": "two traps on the ground, level 6"}])[0]
                self.assertIn("Library levels took 'two traps on the ground, level 6', with grade:", said)
                self.assertNotIn("NOT PLACED", said)
                self.assertNotIn("Call place again", said)
                said = module.call("place", area="Castle Library", things=[{"what": "loot for level 7"}])[0]
                self.assertIn("Library levels took 'loot for level 7'", said)
                with self.assertRaises((ValueError, aurora_mcp.ToolError)) as no:  # it is known whose it is, and what is missing
                    module.call("place", area="Castle Library", things=[{"what": "better loot"}])
                self.assertRegex(str(no.exception), r"(?s)Nothing was placed.*LEFT OVER: 'better loot'\. grade\(area=\"Castle Library\", what=\"better loot\"\) would do it, but: which level")
                if looks_first:
                    self.assertEqual([name for name, _ in aurora_mcp.wish.steps if name != "grade"], ["new_area", "place"])
                    made = module.yes()[0]
                    self.assertNotIn("loot for level 5;", made)

    def test_which_words_are_for_this_library(self):
        """A level in the words for a place is about the place. In those for a person it is theirs"""
        library = aurora_mcp.shelf.SHELF["levels"]
        takes = library.tools[0].takes
        hall, person, room = (aurora_mcp.belongs(name, {"name": "Hall", "area": "Hall", "where": "last chamber"}) for name in ("new_area", "make_person", "furnish"))
        for pieces, where, what in ((["for level 5"], hall, "make this fit, for level 5"), (["harder from chamber to chamber", "level 3 to 8"], hall, "harder from chamber to chamber, level 3 to 8"), (["loot", "a trap in each chamber"], hall, "loot, a trap in each chamber"),
                                    (["loot for a level 5 party", "two traps"], hall, "make this fit, loot for a level 5 party, two traps"), (["a level 8 trap in the last chamber"], hall, "a level 8 trap in the last chamber"), (["better loot from room to room, level 3 to 8"], hall, "better loot from room to room, level 3 to 8"),
                                    (["for level 5"], person, None), (["harder from chamber to chamber"], person, None), (["loot for level 5"], room, "loot for level 5 in the last chamber"), (["a trap in the first room"], room, "a trap in the first room"),
                                    (["a duck"], hall, None), (["loot", "a duck"], hall, None), (["how hard is the loot"], hall, None), (["at the door of the treasure room"], person, None), (["a trap door"], hall, None), (["treasure"], person, None),
                                    (["loot in the chests"], person, "loot in the chests"), (["treasure in the treasure room"], hall, "treasure in the treasure room"), (["treasure"], hall, "treasure")):
            with self.subTest(pieces):
                self.assertEqual((takes(pieces, where) or {}).get("what"), what)

    def test_a_treasure_room_that_is_only_named_fills_no_chest(self):
        """"At the door of the treasure room" says where a guard stands. Every chest of the area was filled for it, and the guard stood at some other door"""
        with self.small() as module:
            module.call("new_area", name="Castle Library", rooms="a library, a treasure room with two chests, loot for level 5")
            for who, told in (("a guard at the door of the treasure room", r"'the treasure room' is room \d"), ("a treasure hunter", "'Treasure Hunter', blueprint treasure_hunter")):
                with self.subTest(who):
                    said = module.call("make_person", who=who, area="Castle Library")[0]
                    self.assertRegex(said, told)
                    self.assertNotIn("with grade", said)
            self.assertEqual(sorted(name for name, _ in aurora_mcp.wish.steps), ["grade", "make_person", "make_person", "new_area"])  # the one for level 5 that was asked for with the area

    def test_nothing_is_made_where_the_words_are_not_clear(self):
        with self.small() as module:
            module.call("grade", area="Castle Library", what="loot for level 5")
            for area, what in (("Xqzzy", "loot for level 5"), ("Castle Librari", "loot for level 5"), ("The Library", "loot for level 5"), ("Goblin Cave", "does it fit level 5?")):
                with self.subTest(area), self.assertRaises((ValueError, aurora_mcp.ToolError)) as no:  # what kind of place, or is another one meant, or it is only looked at
                    module.call("grade", area=area, what=what)
                self.assertIn(area, str(no.exception))
                self.assertIn("There are: Castle Library", str(no.exception))
                self.assertEqual([name for name, _ in aurora_mcp.wish.steps], ["new_area", "grade"])

    def test_without_a_preview_the_area_is_made_first_too(self):
        with self.small(looks_first=False) as module:
            self.assertIn("Castle Library was not there, so the engine made it first.", module.call("grade", area="Castle Library", what="loot for level 5")[0])
            with self.assertRaises((ValueError, aurora_mcp.ToolError)) as no:
                module.call("grade", area="Castle Tower", what="make better loot")
            self.assertIn("Castle Tower was not there, so the engine made it first. It stays; the rest was not done.", str(no.exception))
            self.assertEqual(sorted(one for one in module.files() if one.endswith(".are")), ["castlelibrary.are", "castletower.are"])


class Worth(unittest.TestCase):
    def test_the_additional_cost_is_not_counted_twice(self):
        """Each book of the game costs 7 gold, and 6 of that are its AddCost"""
        self.assertEqual([yardstick.worth(one) for one in ({"Cost": 7, "AddCost": 6}, {"Cost": 0, "AddCost": 6}, {"Cost": 7}, {})], [7, 6, 7, 0])


if __name__ == "__main__":
    unittest.main()
