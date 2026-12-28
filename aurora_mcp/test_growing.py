"""Tests of a finished area made larger or smaller, with all that is in it, and of the start location that comes along. Without the game, a toolset or a window"""
import random
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files
from nwn import gff

import find_game  # noqa: F401
import asking
import growing
import jobs
import land
import plans
import tilebook
from module_check import load_gff
from terrain import Tileset

HILLS = Tileset(base.hill_set())
GRASS, ROAD, HILL = 0, 30, 2  # tiles of the made-up set: a road from west to east, and ground that is one step higher in the northwest
LIT = {"Tile_MainLight1": 5, "Tile_SrcLight1": 3}


def area(width, height, tiles=None, things=None, points=None):
    """The three files of a small area. tiles: {(x, y): (number, turns)}. things: {name of a list: [(tag, x, y)]}"""
    tiles = tiles or {}
    are = base.struct(Tag=gff.CExoString("Home"), Name=gff.CExoString("Home"), Tileset=gff.ResRef("thill"), Width=gff.Int(width), Height=gff.Int(height), Tile_List=gff.List([
        gff.Struct(1, Tile_ID=gff.Int(tiles.get((x, y), (GRASS, 0))[0]), Tile_Orientation=gff.Int(tiles.get((x, y), (GRASS, 0))[1]), Tile_Height=gff.Int(0),
                   **{name: gff.Byte(number) for name, number in LIT.items()}) for y in range(height) for x in range(width)]))
    lists = {}
    for name, rows in (things or {}).items():
        keys = ("X", "Y") if name in ("Door List", "Placeable List") else ("XPosition", "YPosition")
        lists[name] = gff.List([gff.Struct(4, Tag=gff.CExoString(tag), **{keys[0]: gff.Float(x), keys[1]: gff.Float(y)}, **((points or {}).get(tag, {}))) for tag, x, y in rows])
    notes = {name: gff.List([gff.Struct(4, Comment=gff.CExoString(tag)) for tag, *_ in rows]) for name, rows in (things or {}).items()}
    return {"home.are": base.as_gff(are, b"ARE "), "home.git": base.as_gff(base.struct(**lists), b"GIT "), "home.gic": base.as_gff(base.struct(**notes), b"GIC ")}


def hill_models():
    """{name: bytes} of the tiles of that set, each corner as high as it is, so a hill looks like one"""
    out = {}
    for number, text in re.findall(r"\[TILE(\d+)\]\n(.+?)(?=\n\[|\Z)", base.hill_set().decode(), re.S):
        high = {name: 5 * int(up) for name, up in re.findall(r"(\w+)Height=(\d)", text)}
        verts = [f"    {x} {y} {high[name]}" for x, y, name in ((-5, -5, "BottomLeft"), (5, -5, "BottomRight"), (5, 5, "TopRight"), (-5, 5, "TopLeft"))]
        out[f"m{number}.mdl"] = "\n".join((
            f"newmodel m{number}", f"beginmodelgeom m{number}", f"node dummy m{number}", "  parent NULL", "endnode", "node trimesh floor", f"  parent m{number}", "  bitmap meadow", "  render 1",
            "  verts 4", *verts, "  tverts 4", "    0 0 0", "    1 0 0", "    1 1 0", "    0 1 0", "  faces 2", "    0 1 2 1 0 1 2 1", "    0 2 3 1 0 2 3 1", "endnode", f"endmodelgeom m{number}", f"donemodel m{number}", "")).encode()
    return out


def grown(files, words):
    old = land.Land(files["home.are"], HILLS)
    return old, *growing.grown(files, "home", old, words)


class Heights(unittest.TestCase):
    def test_the_heights_of_an_area_are_a_table_with_the_north_first(self):
        """Where a building stands the ground can't change, so its corners are named"""
        hut = next(iter(HILLS.group_tiles))[0]
        said = asking.heights(area(4, 3, {(0, 2): (HILL, 0), (3, 0): (hut, 0)})["home.are"], HILLS)
        self.assertEqual(said["rows"], [[1, 0, 0, 0, 0], [0, 0, 0, 0, 0], [0, 0, 0, 0, 0], [0, 0, 0, 0, 0]])
        self.assertEqual((said["step"], {one for line in said["ground"] for one in line}), (5, {"Grass"}))
        self.assertEqual([one[:2] for one in said["stands"]], [[3, 0], [3, 1], [4, 0], [4, 1]])
        self.assertEqual({one[2] for one in said["stands"]}, {"Hut"})


class Growing(unittest.TestCase):
    def test_sizes_are_understood(self):
        for words, wanted in (("20 x 16", (20, 16, (0, 0))), ("20x16, the old ground in the northeast", (20, 16, (10, 8))), ("20 by 16, old ground in the middle", (20, 16, (5, 4))),
                              ("4 more in the west, 2 in the north", (14, 10, (4, 0))), ("two more in the south and 3 in the east", (13, 10, (0, 2))), ("3 more on every side", (16, 14, (3, 3))),
                              ("5 less in the north", (10, 3, (0, 0))), ("2 less in the west", (8, 8, (-2, 0))), ("12 x 12, the old part in the south west", (12, 12, (0, 4)[:1] + (0,)))):
            self.assertEqual(growing.understood(words, 10, 8), wanted, words)
        for words in ("larger", "", "much bigger please"):
            with self.assertRaisesRegex(ValueError, "How large"):
                growing.understood(words, 10, 8)

    def test_the_old_ground_stays_and_the_new_goes_on_from_it(self):
        files = area(4, 3, {**{(x, 1): (ROAD, 0) for x in range(4)}, (0, 2): (HILL, 0)})
        old, made, new, at, said = grown(files, "8 x 7, the old ground in the middle")
        self.assertEqual((new.size, at), ((8, 7), (2, 2)))
        self.assertEqual([one for one in new.missing()], [])
        rows, before = load_gff(made["home.are"])[0]["Tile_List"], load_gff(files["home.are"])[0]["Tile_List"]
        self.assertEqual(len(rows), 56)
        for x, y in old.tiles():
            self.assertEqual(dict(rows[(y + 2) * 8 + x + 2]), dict(before[y * 4 + x]), (x, y))
        there = land.Land(made["home.are"], HILLS)
        self.assertEqual([x for x in range(8) if "road" in there.edges_of(x, 3)], list(range(8)))  # to both borders
        self.assertRegex(" ".join(said), "goes on from tile .2, 3. to the west.*goes on from tile .5, 3. to the east|goes on from tile .5, 3. to the east.*goes on from tile .2, 3. to the west")
        self.assertEqual({int(row[name]) for row in rows for name in LIT}, {3, 5})  # the new tiles are lit like the old ones
        self.assertEqual(growing.grown(files, "home", old, "8 x 7, the old ground in the middle")[0], made)  # the same again

    def test_a_turn_is_understood(self):
        for words, wanted in (("turned to the left", 1), ("turned right", 3), ("rotate it a quarter clockwise", 3), ("a quarter counterclockwise", 1), ("turned around", 2), ("turned 90", 1), ("turned 270 degrees", 3), ("turned 90 degrees clockwise", 3),
                              ("20 x 16", None), ("4 more in the west", None), ("8 x 7, the old ground in the middle", None)):
            self.assertEqual(growing.quarters(words), wanted, words)
        for words, why in (("turned 45", "90, 180 or 270"), ("turned", "Which way")):
            with self.assertRaisesRegex(ValueError, why):
                growing.quarters(words)

    def test_the_whole_area_turns_with_all_that_is_in_it(self):
        points = {"FIGHT": {"SpawnPointList": gff.List([gff.Struct(5, X=gff.Float(3), Y=gff.Float(4), Orientation=gff.Float(0))]), "Geometry": gff.List([gff.Struct(1, X=gff.Float(0), Y=gff.Float(0)), gff.Struct(1, X=gff.Float(4), Y=gff.Float(1))])},
                  "GATE": {"Bearing": gff.Float(0)}, "GUARD": {"XOrientation": gff.Float(0), "YOrientation": gff.Float(1)}}
        files = area(4, 3, {**{(x, 1): (ROAD, 0) for x in range(4)}, (0, 2): (HILL, 0)}, {"Creature List": [("GUARD", 5, 6)], "Door List": [("GATE", 10, 5)], "Encounter List": [("FIGHT", 12, 12)]}, points)
        old = land.Land(files["home.are"], HILLS)
        made, new, goes, said = growing.turned(files, "home", old, 1)
        self.assertEqual((new.size, new.missing()), ((3, 4), []))
        self.assertEqual(new.corner, {(3 - y, x): what for (x, y), what in old.corner.items()}, "each corner has the ground that it had")
        self.assertEqual([y for y in range(4) if "road" in new.edges_of(1, y)], [0, 1, 2, 3])  # from west to east, and now from south to north
        git = load_gff(made["home.git"])[0]
        guard, gate, fight = (git[name][0] for name in ("Creature List", "Door List", "Encounter List"))
        near = lambda thing, *names: [round(float(thing[name]), 2) for name in names]
        self.assertEqual((near(guard, "XPosition", "YPosition", "XOrientation", "YOrientation"), near(gate, "X", "Y", "Bearing")), ([24, 5, -1, 0], [25, 10, 1.57]))
        self.assertEqual((near(fight, "XPosition", "YPosition"), near(fight["Geometry"][1], "X", "Y"), near(fight["SpawnPointList"][0], "X", "Y", "Orientation")), ([18, 12], [-1, 4], [26, 3, 1.57]))
        self.assertEqual(goes(5, 6, 350), (24, 5, 80))
        self.assertIn("What was in the north is in the west now", said[0])
        self.assertEqual({int(row[name]) for row in load_gff(made["home.are"])[0]["Tile_List"] for name in LIT}, {3, 5}, "each tile keeps its lamps")

    def test_four_quarters_are_the_same_area(self):
        files = area(4, 3, {**{(x, 1): (ROAD, 0) for x in range(4)}, (0, 2): (HILL, 0)}, {"Creature List": [("GUARD", 5, 6)], "Placeable List": [("CHEST", 10, 5)]}, {"CHEST": {"Bearing": gff.Float(1)}})
        for steps in ((1, 1, 1, 1), (2, 2), (1, 3), (3, 2, 3)):
            now = files
            for times in steps:
                now = growing.turned(now, "home", land.Land(now["home.are"], HILLS), times)[0]
            with self.subTest(steps):
                self.assertEqual(growing.compared(files, now, "home"), [])

    def test_everything_moves_along(self):
        points = {"FIGHT": {"SpawnPointList": gff.List([gff.Struct(5, X=gff.Float(3), Y=gff.Float(4))]), "Geometry": gff.List([gff.Struct(1, X=gff.Float(0), Y=gff.Float(0)), gff.Struct(1, X=gff.Float(5), Y=gff.Float(5))])}}
        files = area(4, 3, things={"Creature List": [("GUARD", 5, 6)], "Door List": [("GATE", 10, 5)], "Encounter List": [("FIGHT", 12, 12)]}, points=points)
        _, made, _, at, said = grown(files, "3 more in the west, 2 in the south")
        git = load_gff(made["home.git"])[0]
        spots = {str(row["Tag"]): tuple(float(row[key]) for key in growing.spot_keys(row)) for rows in git.values() if isinstance(rows, list) for row in rows}
        self.assertEqual((at, spots), ((3, 2), {"GUARD": (35, 26), "GATE": (40, 25), "FIGHT": (42, 32)}))
        fight = git["Encounter List"][0]
        self.assertEqual(([float(v) for v in fight["SpawnPointList"][0].values()], [float(v) for v in fight["Geometry"][1].values()]), ([33, 24], [5, 5]))  # an outline is counted from its object
        self.assertIn("30 m to the east and 20 m to the north of where it was", said[0])
        for part in ("1 creature", "1 door", "1 encounter"):
            self.assertIn(part, said[0])
        self.assertEqual(growing.compared(made, made, "home"), [])

    def test_smaller_only_if_nothing_gets_lost(self):
        hut = HILLS.group_tiles[0][0], 0
        files = area(6, 4, {(4, 1): hut}, {"Creature List": [("NEAR", 5, 5), ("FAR", 38, 35)], "Placeable List": [("BOX", 12, 12)]})
        with self.assertRaisesRegex(ValueError, "Outside of the new border would lie: creature FAR at 38, 35.*ask the user"):
            grown(files, "1 less in the north")
        _, made, new, _, said = grown(files, "1 less in the north, drop what lies outside")
        self.assertEqual((new.size, [str(row["Tag"]) for row in load_gff(made["home.git"])[0]["Creature List"]]), ((6, 3), ["NEAR"]))
        self.assertEqual([str(row["Comment"]) for row in load_gff(made["home.gic"])[0]["Creature List"]], ["NEAR"])  # the comments keep the order of the objects
        self.assertIn("Gone, for they lay outside: FAR", said)
        self.assertEqual(grown(area(6, 4, {(4, 1): hut}), "5 x 4")[2].size, (5, 4))
        gate = area(6, 4)
        with mock.patch.object(growing, "buildings", lambda *_: [{"name": "Inn", "covers": [(4, 1), (5, 1)]}]), self.assertRaisesRegex(ValueError, "cut through Inn"):
            grown(gate, "5 x 4")

    def test_what_cannot_be(self):
        files = area(4, 3)
        for words, why in (("4 x 3", "is 4 x 3 tiles already"), ("40 x 3", "2 to 32"), ("1 x 3", "2 to 32"), ("2 less in the west, 2 less in the east", "2 to 32"), ("nicer", "How large")):
            with self.assertRaisesRegex(ValueError, why):
                grown(files, words)

    def test_scripts_with_fixed_places_are_named(self):
        files = {**area(4, 3), "walk.nss": b"void main()\n{\n    // Vector(1.0, 2.0, 0.0) is old\n    location l = Location(OBJECT_SELF, Vector(12.5, 7.0, 0.0), 0.0);\n    vector v = Vector(x, y, 0.0);\n}\n"}
        self.assertEqual([line[:11] for line in growing.fixed_spots(files)], ["walk line 4"])
        self.assertIn("add 20 to x and 0 to y: walk line 4", grown(files, "2 more in the west")[4][-1])
        self.assertNotIn("walk", " ".join(grown(files, "2 more in the east")[4]))  # nothing moves then

    def test_what_was_saved_is_compared(self):
        files = area(4, 3, things={"Creature List": [("GUARD", 5, 6)]})
        other = area(4, 3, {(1, 1): (GRASS, 2)}, {"Creature List": [("GUARD", 5, 9)]})
        told = growing.compared(files, other, "home")
        self.assertEqual(len(told), 2)
        self.assertRegex(" ".join(told), "tile .*Tile_Orientation is '2', not '0'.*creature GUARD at .5.0, 6.0.: YPosition is '9.0', not '6.0'|creature.*tile")
        self.assertIn("0 creatures, not 1", growing.compared(files, area(4, 3, things={"Creature List": []}), "home"))

    def test_every_kind_of_ground_of_the_game_goes_on(self):
        try:
            names = sorted(tilebook.originals())
        except Exception:
            self.skipTest("the game isn't here")
        deal, tried = random.Random(3), 0
        for name in names:
            tileset, areas = tilebook.load(name), tilebook.original(name)
            for one in areas[:: max(1, len(areas) // 2)][:2]:
                old = land.Land(tilebook.parts(one)[0], tileset)
                east, west, north, south = (deal.choice((0, 1, 3)) for _ in range(4))
                wide, high = min(32, old.width + east + west), min(32, old.height + north + south)
                new, _ = growing.ground(old, wide, high, (min(west, wide - old.width), min(south, high - old.height)))
                self.assertEqual([spot for spot, _ in new.missing() if spot not in new.looks], [], one["file"])
                tried += 1
        self.assertGreater(tried, 30)


class Planned(unittest.TestCase):
    """The same in a plan, which is what a preview shows: nothing of it needs the toolset"""
    def test_an_area_grows_in_a_plan(self):
        plan = plans.Plan(area(3, 3, things={"Placeable List": [("BOX", 5, 5)]}), (), lambda name: HILLS)
        said = plan.shape("home", [{"do": "size", "what": "2 more in the west"}, {"do": "raise", "box": [0, 1, 1, 2]}])
        self.assertRegex(said[0], "OK, as planned: Home has 5 x 3 tiles, before 3 x 3")
        self.assertNotIn("saved", " ".join(said).lower())
        files = plan.drv.check.files()
        self.assertEqual((load_gff(files["home.are"])[0]["Width"], load_gff(files["home.git"])[0]["Placeable List"][0]["X"]), (5, 25))


class Beginning(unittest.TestCase):
    """Where players begin"""
    def begin(self, words, free=True):
        work, did = jobs.Jobs.__new__(jobs.Jobs), []
        work.area = lambda name: {"Millbrook Village": "millbrook"}[name]
        work.ground = lambda area: SimpleNamespace(free=lambda x, y: free, beside=lambda thing: [(thing[0] + 2, thing[1])], nearest=lambda x, y, reach: (x + 1, y))
        work.land, work.shown = lambda area: SimpleNamespace(size=(8, 8)), lambda area: "Millbrook Village"
        work.meant = lambda area, name, x, y: {"Well": (20, 30)}[name]
        work.bearing = lambda area, kind, words, spot: {"north": 0.0, "south": 180.0, "90": 90.0}[words]
        work.start_at, work.saved = lambda *spot: did.append(spot), lambda: did.append("saved")
        work.start_in = lambda area: did[0][1:]
        said = work.start(words)
        return did, said

    def test_it_is_said_like_people_say_it(self):
        for words, wanted in (("Millbrook Village at 40, 12, facing south", (40, 12, 180.0)), ("Millbrook Village at the Well", (22, 30, 0.0)), ("Millbrook Village at Well, facing 90", (22, 30, 90.0)),
                              ("Millbrook Village at (40.5, 12)", (40.5, 12, 0.0)), ("Millbrook Village at 40, 12, south", (40, 12, 180.0)),
                              ("Millbrook Village > Well", (22, 30, 0.0)), ("Millbrook Village", (41, 40, 0.0)), ("in Millbrook Village, facing south", (41, 40, 180.0))):
            did, said = self.begin(words)
            self.assertEqual(did, [("millbrook", *wanted), "saved"], words)
            self.assertIn("Players begin in Millbrook Village", said[0])
        with self.assertRaisesRegex(ValueError, "Where"):
            self.begin("")
        with self.assertRaisesRegex(ValueError, "Nobody can stand"):
            self.begin("Millbrook Village at 40, 12", free=False)


class TakenIn(unittest.TestCase):
    """The order in which an area is replaced, so that the toolset doesn't stumble"""
    def order(self, tabs, start=None, others=("cave", "keep"), lost=False, moved=True):
        did, tabs, size = [], list(tabs), {"home": 9, "cave": 4, "keep": 6}
        entry = {"at": start}

        def do(name, **data):
            did.append((name, *data.values()))
            tabs.remove(data["tab"])
        drv = SimpleNamespace(module=Path("m"), log_file=Path("x/y"), replaced=set(), areas=lambda: ["home", *others], view=1, start_lost=lambda: lost and "anew" not in did,
                              check=SimpleNamespace(fields=lambda file, field: size[file[:-4]]), show_area=lambda area: (did.append(("show", area)), area in tabs or tabs.append(area)))
        work = jobs.Jobs.__new__(jobs.Jobs)
        work.drv, work.desk = drv, SimpleNamespace(area_tabs=lambda areas: (list(tabs), tabs[-1] if tabs else None))
        work.do, work.waiting, work.saved = do, lambda: None, lambda: did.append("saved")
        work.ground = lambda area: SimpleNamespace(nearest=lambda x, y, far: None if area == "cave" else (x, y))
        work.land, work.renewed = lambda area: SimpleNamespace(size=(2, 2)), lambda: (did.append("anew"), tabs.clear())
        work.start_at = lambda area, *spot: did.append(("start", area))
        work.start_in = lambda area: entry["at"] if not moved else (0, 0, 0)
        work.imported = lambda files, folder, first=None: (did.append("import"), first and first())
        with mock.patch.object(jobs, "back_up", lambda *paths: Path("kept.mod")):
            text = work.taken_in("home", {}, start)
        return did, text

    def test_another_area_stays_open_meanwhile(self):
        self.assertEqual(self.order(["home"])[0], [("show", "cave"), ("tab", "home", "Close"), "import", ("show", "home"), ("tab", "cave", "Close")])
        self.assertEqual(self.order(["home", "keep"])[0], [("tab", "home", "Close"), "import", ("show", "home")])

    def test_the_start_location_waits_in_another_area(self):
        did, text = self.order(["home", "keep"], (5, 5, 90))
        self.assertEqual(did, [("show", "keep"), ("start", "keep"), ("tab", "home", "Close"), "import", ("start", "home"), ("show", "home")])  # nobody can stand in the cave
        self.assertIn("Players begin at the same place", text[0])

    def test_the_only_area_needs_a_new_start_of_the_toolset(self):
        self.assertEqual(self.order(["home"], (5, 5, 90), others=())[0], ["anew", "import", ("start", "home"), "saved", ("show", "home")])
        self.assertEqual(self.order([], (5, 5, 90), others=(), moved=False)[0], ["import", ("show", "home")])


if __name__ == "__main__":
    unittest.main()
