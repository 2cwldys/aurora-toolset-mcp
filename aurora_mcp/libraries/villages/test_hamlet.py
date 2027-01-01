"""Tests of the buildings from everyday words. With a made-up tileset: neither the game nor the toolset is needed"""
import math
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import jobs
import plans
import shelf
import whereto
from land import edge
from terrain import Tileset

shelf.load()
import hamlet  # noqa: E402  the shelf knows where it stands

NAMES = ("House 1", "Turf House", "Well", "Temple", "Burned House", "Slum Inn", "Inn 2")


def meadow(wood=False):
    """The file of a made-up tileset: a meadow with these buildings. wood: with trees, too, so that there is something between two places. See also roads()"""
    grass, mixed = ("Grass",) * 4, [["Trees" if corner in those else "Grass" for corner in range(4)] for those in ((0,), (0, 1), (0, 2), (0, 1, 2), (0, 1, 2, 3))] if wood else []
    parts = ["[GENERAL]\nName=TGREEN\nInterior=0\nDefault=Grass\nBorder=Grass\nFloor=Grass\nHasHeightTransition=0\n[GRASS]\nGrass=0\n[TERRAIN TYPES]\nCount=1\n[TERRAIN0]\nName=Grass\n[CROSSER TYPES]\nCount=0\n"
             f"[PRIMARY RULES]\nCount=0\n[TILES]\nCount={len(NAMES) + 1}\n[GROUPS]\nCount={len(NAMES)}", *(["[TERRAIN1]\nName=Trees"] if wood else [])]
    for n, corners in enumerate([grass] * (len(NAMES) + 1) + mixed):
        door = 0 < n <= len(NAMES)
        parts.append(f"[TILE{n}]\nModel=tgreen_{n}\nDoors={int(door)}\n" + "\n".join(f"{c}={what}\n{c}Height=0" for c, what in zip(("TopLeft", "TopRight", "BottomRight", "BottomLeft"), corners)) + "\nTop=\nRight=\nBottom=\nLeft=")
        parts += [f"[TILE{n}DOOR0]\nType=0\nX=0\nY=-5\nZ=0\nOrientation=0"] if door else []
    parts += [f"[GROUP{n}]\nName={name}\nRows=1\nColumns=1\nTile0={n + 1}" for n, name in enumerate(NAMES)]
    return "\n".join(parts).encode()


def roads(stream=False):
    """The same meadow with a road, a wall and a gate in it, where the road goes through. stream: instead of the wall a stream, and a bridge where the road leads over it"""
    text, ways = meadow(wood=True).decode(), [("Road", "", "", ""), ("Road", "", "Road", ""), ("Road", "Road", "", ""), ("Road", "Road", "Road", ""), ("Road",) * 4, ("Wall", "", "", ""), ("Road", "Wall", "Road", "Wall")]
    if stream:
        ways = ways[:5] + [("Stream", "", "", ""), ("Stream", "", "Stream", ""), ("Road", "Stream", "", "Stream"), *[("Road", "Stream", "Road", "Stream")] * 2]
    many = text.count("\nModel=")
    text = text.replace("[CROSSER TYPES]\nCount=0", f"[CROSSER TYPES]\nCount=2\n[CROSSER0]\nName=Road\n[CROSSER1]\nName={'Stream' if stream else 'Wall'}").replace(f"[TILES]\nCount={len(NAMES) + 1}", f"[TILES]\nCount={many + len(ways)}")
    text = text.replace("[TERRAIN TYPES]\nCount=1", "[TERRAIN TYPES]\nCount=2").replace(f"[GROUPS]\nCount={len(NAMES)}", f"[GROUPS]\nCount={len(NAMES) + 1}")
    for n, sides in enumerate(ways, many):
        text += f"\n[TILE{n}]\nModel=tgreen_{n}\nDoors=0\n" + "\n".join(f"{c}=Grass\n{c}Height=0" for c in ("TopLeft", "TopRight", "BottomRight", "BottomLeft")) + "".join(
            f"\n{side}={what}" for side, what in zip(("Top", "Right", "Bottom", "Left"), sides))
    made = Tileset((text + f"\n[GROUP{len(NAMES)}]\nName={'Old Ford' if stream else 'Wall Gate w/ Road'}\nRows=1\nColumns=1\nTile0={many + len(ways) - 1}").encode())
    made.file, made.title, made.haks = "tgreen", "Green", ()
    return made


def brook(edges, name="Bridge 1", more=()):
    """The meadow with a stream, and a building of one tile that leads over it. edges: what crosses its sides. No road leads over a stream here"""
    ways = [("Road", "", "", ""), ("Road", "", "Road", ""), ("Stream", "", "", ""), ("Stream", "", "Stream", ""), *more, edges]
    text = meadow(wood=True).decode()
    many = text.count("\nModel=")
    text = text.replace("[CROSSER TYPES]\nCount=0", "[CROSSER TYPES]\nCount=2\n[CROSSER0]\nName=Road\n[CROSSER1]\nName=Stream").replace(f"[TILES]\nCount={len(NAMES) + 1}", f"[TILES]\nCount={many + len(ways)}")
    text = text.replace("[TERRAIN TYPES]\nCount=1", "[TERRAIN TYPES]\nCount=2").replace(f"[GROUPS]\nCount={len(NAMES)}", f"[GROUPS]\nCount={len(NAMES) + 1}")
    for n, sides in enumerate(ways, many):
        text += f"\n[TILE{n}]\nModel=tgreen_{n}\nDoors=0\n" + "\n".join(f"{c}=Grass\n{c}Height=0" for c in ("TopLeft", "TopRight", "BottomRight", "BottomLeft")) + "".join(
            f"\n{side}={what}" for side, what in zip(("Top", "Right", "Bottom", "Left"), sides))
    made = Tileset((text + f"\n[GROUP{len(NAMES)}]\nName={name}\nRows=1\nColumns=1\nTile0={many + len(ways) - 1}").encode())
    made.file, made.title, made.haks = "tgreen", "Green", ()
    return made


def green():
    made = Tileset(meadow())
    made.file, made.title, made.haks = "tgreen", "Green", ()
    return made


def world():
    """That meadow as a whole small game, for kept results: with trees, with ground on which one can walk or not, and with a door"""
    import paper
    quarters = (-5, 0), (0, 0), (0, -5), (-5, -5)
    files = {"tgreen.set": meadow(wood=True), "surfacemat.2da": b"2DA V2.0\r\n\r\n   Label Walk\r\n0 Wood 1\r\n1 Trees 0\r\n", **paper.prints("door", {"nw_door_normal": "Door"})}
    for n, corners in Tileset(files["tgreen.set"]).tiles.items():
        spots = [(x + a, y + b, 0) for x, y in quarters for a, b in ((0, 0), (5, 0), (5, 5), (0, 5))]
        faces = [(4 * q + a, 4 * q + b, 4 * q + c, 1, 0, 0, 0, int(what == "trees")) for q, (what, _) in enumerate(corners) for a, b, c in ((0, 1, 2), (0, 2, 3))]
        files[f"tgreen_{n}.wok"] = "\n".join([f"  verts {len(spots)}", *(" ".join(map(str, spot)) for spot in spots), f"  faces {len(faces)}", *(" ".join(map(str, face)) for face in faces), ""]).encode()
    return paper.World(files)


def peopled():
    """The same meadow, with all the people and the furniture of the small game"""
    import test_smallgame
    return test_smallgame.world().with_files(world().files)


GREEN, ROADS, STREAM = green(), roads(), roads(stream=True)


class Hamlet(unittest.TestCase):
    def setUp(self):
        self.plan = plans.Plan({}, (), lambda name: GREEN)
        self.area = self.plan.new_area("Green", "tgreen", 12, 12)

    def stands(self):
        return sorted(one["name"] for one in self.plan.standing(self.area))

    def test_how_many_houses_come_by_themselves(self):
        """A village with one hut by the pond was that hut alone, and behind a castle and the clearing of the plan nobody saw the village"""
        land = self.plan.land(self.area)
        many = lambda words: hamlet.homes_of(land, words, hamlet.named(land, words))
        for words, some in (("a village", 4), ("a village, a pond", 4), ("a village, a hut", 3), ("a village, a house", 0), ("a village, three huts", 0), ("a castle on a hill, a village", 4), ("a large clearing, a castle on a hill, a village, a smithy, a pond", 4),
                            ("a forest near a village", 0), ("a village without houses", 0)):
            self.assertEqual(many(words), some, words)

    def test_the_castle_takes_the_hill_before_the_houses_stand(self):
        """It needs the most room, and after the houses it fitted nowhere"""
        put, note = [], lambda plan, area, thing: put.append(thing["what"]) or [thing["what"]]
        with mock.patch.object(hamlet, "named", lambda *_: [("inn", 1, True), ("castle", 1, False)]), mock.patch.object(hamlet, "homes_of", lambda *_: 2), mock.patch.object(hamlet, "by_a_hill", note), mock.patch.object(hamlet, "beside_bridges", note):
            hamlet.built(self.plan, self.area, "a castle on a hill, a village, an inn")
        self.assertEqual(put, ["castle", "inn", "houses", "houses"])

    def test_a_mound_of_halflings_is_no_church(self):
        """Where a tileset has no church one of its houses is it, and that was the mound of a halfling"""
        some = [{"path": ["Groups", name], "group": n, "number": 0} for n, name in enumerate(("Halfling house 3", "Farmhouse 2", "Elf house 1"))]
        kin = lambda what, some: [one["path"][1] for one in hamlet.kin(SimpleNamespace(set=SimpleNamespace(entries=some, groups=[{"columns": 1, "rows": 1}] * 3)), what)]
        self.assertEqual([kin(what, some) for what in ("house", "halfling house", "elven house")], [["Farmhouse 2"], ["Halfling house 3"], ["Elf house 1"]])
        self.assertEqual(kin("house", some[:1]), ["Halfling house 3"])  # where there is nothing else

    def test_a_tower_that_needs_a_slope_is_the_last_one(self):
        """"A tower" of a city was one that only stands on a slope, and the city is level: none was built"""
        some = [{"path": ["Groups", name], "group": n, "number": 0} for n, name in enumerate(("Elevation Tower 1", "Guard Tower 1x2"))]
        land = SimpleNamespace(set=SimpleNamespace(entries=some, groups=[{"columns": 1, "rows": 1}, {"columns": 1, "rows": 2}], group_tiles=()))
        with mock.patch.object(hamlet.tilebook, "needs", lambda its, group: "" if group else "a slope"):
            self.assertEqual([one["path"][1] for one in hamlet.kin(land, "tower")], ["Guard Tower 1x2"])
            land.set.entries = some[:1]
            self.assertEqual([one["path"][1] for one in hamlet.kin(land, "tower")], ["Elevation Tower 1"])

    def test_a_castle_is_no_piece_of_its_wall_and_a_church_no_shrine(self):
        def those(what, *names):
            entries = [{"path": ["Groups", name], "group": n, "number": 0} for n, name in enumerate(names)]
            groups = [{"name": name, "rows": 1 + ("Temple" in name), "columns": 1} for name in names]
            return [one["path"][-1] for one in hamlet.kin(SimpleNamespace(set=SimpleNamespace(entries=entries, groups=groups)), what)]
        self.assertEqual(those("a castle", "Castle Wall Entrance", "Castle Crosser, Passage", "Small castle (3x2)"), ["Small castle (3x2)"])
        self.assertEqual(those("a church", "Shrine 1", "Neutral Temple 2x2"), ["Neutral Temple 2x2", "Shrine 1"])  # nobody goes into a shrine
        self.assertEqual(those("a shrine", "Shrine 1", "Neutral Temple 2x2"), ["Shrine 1"])
        self.assertEqual(those("a pier", "Ship Docked 1 2x2", "Ship Docked 2 2x2", "Dock Door", "Docked Ship 2x4"), ["Ship Docked 2 2x2"])  # one looks at it: that ship lies at a pier, the first one has a gangway
        self.assertEqual(those("the jetty", "Jetty", "Ship Docked 1 2x2", "Docks (2x1)", "Merchant Ship - Ship to Dock"), ["Jetty", "Docks (2x1)"])
        some = "House 1", "Turf House", "Merchant house (2x2) Temple", "Slum House 2", "House Tower 5"
        self.assertEqual(those("a manor", *some), ["Merchant house (2x2) Temple"])  # the largest house, for no tileset of the game has a manor
        self.assertEqual(those("the mansion", *some, "Old Mansion"), ["Old Mansion"])

    def test_what_words_speak_of(self):
        land = self.plan.land(self.area)
        for words, those in (("three cottages around a well in the middle", [("well", 1, True), ("cottages", 3, False)]), ("a tavern, without a temple", [("tavern", 1, False)]), ("the innkeeper's yard, a windmill", []),
                             ("the well's keeper", []), ("some houses", [("houses", 3, False)]), ("a chapel and two homes", [("chapel", 1, False), ("homes", 2, False)])):
            self.assertEqual(hamlet.named(land, words), those, words)

    def test_the_boat_at_the_pier_is_there_with_it(self):
        """"A pier with a boat at it" was a ship at a gangway, and "the ground has none" was said of the pier"""
        entries = [{"path": ["Groups", name], "group": n, "number": 0} for n, name in enumerate(("Ship Docked 1 2x2", "Ship Docked 2 2x2"))]
        land = SimpleNamespace(set=SimpleNamespace(entries=entries, groups=[{"name": one["path"][-1], "rows": 2, "columns": 2} for one in entries]), edge={}, crossings=lambda: [])
        for words, those in (("a pier with a boat at it", [("pier", 1, False)]), ("a pier, two boats", [("boats", 1, False), ("pier", 1, False)]), ("a boat", [("boat", 1, False)]), ("a lake without a pier", []), ("a red boat", [])):
            self.assertEqual(sorted(hamlet.named(land, words)), sorted(those), words)

    def test_another_one_each_time_but_no_ruin(self):
        land = self.plan.land(self.area)
        self.assertEqual([one["path"][-1] for one in hamlet.kin(land, "House 3")], ["House 1", "Turf House"])
        self.assertEqual([one["path"][-1] for one in hamlet.kin(land, "a burned house")], ["House 1", "Turf House", "Burned House"])
        self.assertEqual(hamlet.kin(land, "tavern")[0]["path"][-1], "Inn 2")  # the slums only if somebody says so
        self.assertEqual(hamlet.alike(land, "cottage", [{"name": "House 1"}])["path"][-1], "Turf House")
        self.assertIsNone(hamlet.alike(land, "windmill"))

    def test_they_are_built_from_the_words_and_missed_when_gone(self):
        words = "three cottages around a well in the middle"
        lacks, = jobs.lacking(words, self.area, self.plan)
        self.assertIn("well (0 of 1), cottages (0 of 3)", lacks)
        self.assertIn('{"kind": "building", "what": "cottage"}', lacks)
        told = hamlet.built(self.plan, self.area, words)
        self.assertEqual(self.stands(), ["House 1", "House 1", "Turf House", "Well"], told)
        self.assertEqual((jobs.lacking(words, self.area, self.plan), hamlet.built(self.plan, self.area, words)), ([], []))  # nothing twice
        spots = {tuple(one["tile"]): one["name"] for one in self.plan.standing(self.area)}
        self.assertTrue(all(abs(a[0] - b[0]) + abs(a[1] - b[1]) > 1 for a in spots for b in spots if a != b), spots)  # with a way between them

    def test_a_house_and_a_hut_are_two(self):
        """The plan of the ground had put the house there, and it was counted as the hut, too: then two insides wanted its one door"""
        self.plan.place(self.area, [{"kind": "building", "what": "House 1", "x": 5, "y": 5}])
        before = len(self.stands())
        hamlet.built(self.plan, self.area, "a house, a hut")
        self.assertEqual(len(self.stands()) - before, 1, self.stands())
        self.assertEqual(hamlet.built(self.plan, self.area, "a house, a hut"), [])

    def test_a_village_has_houses(self):
        """"A small village with a well" was a well on a meadow, and nobody lived there"""
        for words, homes, others in (("a small village with a well", 3, ["Well"]), ("a village", 4, []), ("Millbrook, a quiet hamlet by a river", 3, []), ("a village with an inn and a temple", 2, ["Inn 2", "Temple"]),
                                     ("a village square with a well", 4, ["Well"]), ("a village with two cottages", 2, []), ("a village without houses", 0, []), ("a meadow near a village", 0, []), ("the road to the village", 0, []),
                                     ("a clearing with a well", 0, ["Well"])):
            with self.subTest(words):
                self.setUp()
                told = "\n".join(hamlet.built(self.plan, self.area, words))
                stands = self.stands()
                self.assertEqual((sum("House" in name for name in stands), sorted(name for name in stands if "House" not in name)), (homes, others), told)
                self.assertEqual("Nobody said how many houses" in told, homes > 2 or "inn" in words, told)

    def test_a_road_over_the_stream_is_the_bridge(self):
        """The road crossed the stream on a bridge, and a second one was built in the middle of the village, with a pond of its own"""
        land, words = self.plan.land(self.area), "a village with a bridge over a stream"
        with mock.patch.object(hamlet, "kin", lambda land, what: [what]):
            for laid, there in (((), 1), ((((4, 4), 0, "road"), ((4, 4), 2, "road")), 1), ((((4, 4), 0, "road"), ((4, 4), 2, "road"), ((4, 4), 1, "stream"), ((4, 4), 3, "stream")), 0)):
                land.edge = {edge(*tile, side): what for tile, side, what in laid}
                self.assertEqual(sum(what == "bridge" for what, *_ in hamlet.named(land, words)), there, laid)
            land.edge = {edge(4, 4, 0): "road", edge(4, 4, 2): "road"}
            land.paint([(4, 4), (5, 4), (4, 5), (5, 5)], "water")
            self.assertEqual([what for what, *_ in hamlet.named(land, words)], [])  # over a lake, too

    def crossed(self, wide=9):
        """An area with a road from south to north and a stream from west to east: the bridge lies in the middle, where a house stands best. All around is wood, so that a house fits nowhere as the ground is"""
        self.plan = plans.Plan({}, (), lambda name: STREAM)
        self.area = self.plan.new_area("Green", "tgreen", wide, wide)
        half = wide // 2
        self.plan.shape(self.area, [{"do": "paint", "what": "Trees", "box": [x, y, x + half - 1, y + half - 1]} for x in (0, half + 2) for y in (0, half + 2)] + [{"do": "path", "what": "Stream", "tiles": [[0, half], [wide - 1, half]]}, {"do": "path", "what": "Road", "tiles": [[half, 0], [half, wide - 1]]}])
        self.assertEqual(self.plan.bridges(self.area), [[(half, half)]])
        return hamlet.over_bridges(self.plan, self.area)

    def test_a_bridge_stands_on_the_stream_that_is_there(self):
        """It got a pond of its own, up to five tiles from the stream"""
        for edges in (("Stream", "", "Stream", ""), ("Stream", "Road", "Stream", "Road")):
            for ends in ([[1, 0], [1, 11]], [[0, 9], [11, 9]]):  # near a border, for in the middle of the area it would lie by itself
                with self.subTest(edges=edges, ends=ends):
                    tiles = brook(edges)
                    self.plan = plans.Plan({}, (), lambda name: tiles)
                    self.area = self.plan.new_area("Green", "tgreen", 12, 12)
                    self.plan.shape(self.area, [{"do": "path", "what": "Stream", "tiles": ends}])
                    wet = {tile for tile in self.plan.land(self.area).tiles() if "stream" in self.plan.land(self.area).edges_of(*tile)}
                    told = "\n".join(hamlet.built(self.plan, self.area, "two bridges over a stream, a cottage"))
                    spots = [tuple(one["covers"][0]) for one in self.plan.standing(self.area) if one["name"] == "Bridge 1"]
                    self.assertEqual(len(spots), 2, told)
                    self.assertLessEqual({*spots}, wet, told)
                    self.assertGreater(math.dist(*spots), 3, told)  # the second one leads over elsewhere
                    self.assertEqual(self.stands(), ["Bridge 1", "Bridge 1", "House 1"], told)
                    self.assertLessEqual(wet, {tile for tile in self.plan.land(self.area).tiles() if "stream" in self.plan.land(self.area).edges_of(*tile)})  # and it still runs from side to side

    def test_the_road_over_the_bridge_and_that_of_the_village_are_one(self):
        """In the forest of the game the one ended two tiles before the other. And where the tileset has no tile for it, the answer says so"""
        corners = ("Road", "Road", "", ""), ("Road", "Road", "Road", "")
        for more, joined in ((corners, True), ((), False)):
            with self.subTest(joined=joined):
                tiles = brook(("Stream", "Road", "Stream", "Road"), more=more)
                self.plan = plans.Plan({}, (), lambda name: tiles)
                self.area = self.plan.new_area("Green", "tgreen", 12, 12)
                self.plan.shape(self.area, [{"do": "path", "what": "Stream", "tiles": [[8, 0], [8, 11]]}, {"do": "path", "what": "Road", "tiles": [[2, 0], [2, 11]]}])
                told = "\n".join(hamlet.built(self.plan, self.area, "a village with a road and a bridge over a stream"))
                land = self.plan.land(self.area)
                (bridge,), way = [tuple(one["covers"][0]) for one in self.plan.standing(self.area) if one["name"] == "Bridge 1"], []
                more_ = [bridge]
                while more_:
                    way.append(tile := more_.pop())
                    more_ += [to for what, (a, b) in zip(land.edges_of(*tile), ((0, 1), (1, 0), (0, -1), (-1, 0))) if what.lower() == "road" and (to := (tile[0] + a, tile[1] + b)) not in way]
                self.assertEqual(any(x == 2 for x, _ in way), joined, told)
                self.assertEqual(("from the bridge to the other road" in told, "This tileset has no tile that joins them" in told), (joined, not joined), told)

    def test_no_building_takes_the_place_of_a_bridge(self):
        """A temple and a house stood where the bridge had been, and nobody got over the chasm any more"""
        for words, names in (("a shrine", ["Temple"]), ("a cottage", ["House 1"]), ("three cottages around a well in the middle", ["House 1", "House 1", "Turf House", "Well"])):
            with self.subTest(words):
                before = self.crossed()
                told = "\n".join(hamlet.built(self.plan, self.area, words))
                self.assertEqual(self.stands(), names, told)
                self.assertNotIn("where a bridge is", told)
                after = hamlet.over_bridges(self.plan, self.area)
                self.assertEqual({tile: after.get(tile) for tile in before}, before, told)  # the road and the stream go on at all four sides
                spot = next(one["tile"] for one in self.plan.standing(self.area) if one["name"] == names[-1])
                self.assertLess(abs(spot[0] - 4) + abs(spot[1] - 4), 4, told)  # and still near the middle

    def test_where_only_the_bridge_is_free_the_house_is_missing(self):
        before = self.crossed()
        kept = dict(self.plan.drv.check.kept)
        with mock.patch.object(type(self.plan.land(self.area)), "spots_for", lambda land, group: [(4, 4, 0)]):
            told = "\n".join(hamlet.built(self.plan, self.area, "a cottage"))
        self.assertRegex(told, "NOT POSSIBLE, (?:thing 1, )?cottage: it would only fit where a bridge is")
        self.assertEqual((self.stands(), hamlet.over_bridges(self.plan, self.area), dict(self.plan.drv.check.kept)), ([], before, kept))

    def test_that_crossing_is_found_by_the_word_bridge(self):
        """The answer of new_area named the bridge, and "a guard on the bridge" was told that none is there"""
        land = self.plan.land(self.area)
        self.plan.land = lambda _: land
        land.edge = {edge(4, 4, side): what for side, what in enumerate(("road", "stream", "road", "stream"))} | {edge(4, 6, 0): "road"}
        self.assertEqual(self.plan.bridges(self.area), [[(4, 4)]])
        self.assertTrue(self.plan.finds(self.area, "the bridge"))
        self.assertEqual(self.plan.meant(self.area, "the bridge")[3], (40, 40, 50, 50))
        land.edge = {edge(4, 4, 1): "stream", edge(4, 4, 3): "stream", edge(4, 6, 0): "road"}
        self.assertFalse(self.plan.bridges(self.area) or self.plan.finds(self.area, "the bridge"))

    def test_the_green_is_the_open_middle_between_the_houses(self):
        """"Three villagers who chat on the green" stood somewhere else: 'green' was a word that nobody used"""
        for x, y in ((3, 3), (7, 3), (3, 7), (7, 7)):
            self.plan.place(self.area, [{"kind": "building", "what": "House 1", "x": x, "y": y}])
        land = self.plan.land(self.area)
        self.plan.land = lambda _: land
        self.assertEqual(self.plan.green(self.area), (55, 55))
        land.edge = {edge(5, y, 0): "road" for y in range(12)}
        green = self.plan.green(self.area)
        self.assertTrue(green[0] in (45, 65) and 40 < green[1] < 70, green)  # beside the road
        land.edge = {}
        for corner in [corner for corner in land.corner if corner[0] > 8 or corner[1] > 8 or corner[0] < 3]:  # more forest than meadow, and nobody meets among the trees
            land.corner[corner] = ("trees", 0)
        self.assertEqual(self.plan.green(self.area), (55, 55))
        land.paint([(5, 5), (6, 5), (5, 6), (6, 6)], "water")
        x, y = self.plan.green(self.area)
        self.assertFalse(any("water" in name for name, _ in land.corners_of(int(x // 10), int(y // 10))))
        self.assertTrue(self.plan.finds(self.area, "the village green"))
        self.assertEqual(self.plan.meant(self.area, "the green")[:2], (x, y))
        for words, there in (("three villagers on the green", True), ("a well on the village green, with a roof", True), ("a man in the green dress", False), ("a woman in green", False), ("a hut on the greenery", False)):
            self.assertEqual(bool(whereto.re.search(whereto.GREEN, words)), there, words)

    def test_what_was_built_was_understood(self):
        self.plan.shape = lambda area, steps: ["", "Not understood: three cottages around it; a purple zeppelin", "No room for: Turf House", "No room for: Zeppelin"]  # of the ground
        area, told = self.plan.begin("Millbrook", "tgreen", 12, 12, "a square with a well in the center, three cottages around it, a purple zeppelin")
        self.assertIn("Turf House", "".join(told))
        self.assertIn("Not understood: a purple zeppelin", told)
        self.assertEqual([line for line in told if "No room" in line], ["No room for: Zeppelin"])  # "No room for: Boat", and three of them lay there

    def test_what_another_library_built_was_understood(self):
        self.plan.shape = lambda area, steps: ["", "Not understood: a crooked lighthouse; a purple zeppelin"]
        with mock.patch.object(jobs, "MORE", [lambda plan, area, words: ["Lighthouse at tile 3, 3"]]):
            told = self.plan.begin("Skerry", "tgreen", 12, 12, "a crooked lighthouse, a purple zeppelin")[1]
        self.assertIn("Not understood: a purple zeppelin", told)

    def test_a_road_that_was_laid_afterwards_had_room(self):
        """"No room for: Lodge, a road" stood in the answer, above the road that was laid after all"""
        for name, built, lost in (("Skerry", ["Road from the way in at tile (0, 5) to House 1, 9 tiles"], ["No room for: Lodge"]), ("Holm", ["Lodge at tile 3, 3", "Road from tile (0, 5) to (9, 5)"], []), ("Tarn", ["Buildings from the words: Railroad House"], ["No room for: Lodge, a road"])):
            self.plan.shape = lambda area, steps: ["", "No room for: Lodge, a road"]
            with mock.patch.object(jobs, "MORE", [lambda plan, area, words: built]):
                told = self.plan.begin(name, "tgreen", 12, 12, "a lodge at a road")[1]
            self.assertEqual([line for line in told if "No room" in line], lost, built)

    def test_no_house_stands_on_the_road(self):
        """A lodge was put onto the road of a village, and cut it in two"""
        self.plan = plans.Plan({}, (), lambda name: ROADS)
        self.area = self.plan.new_area("Green", "tgreen", 9, 9)
        self.plan.shape(self.area, [{"do": "path", "what": "Road", "tiles": [[0, 4], [8, 4]]}])
        before = hamlet.on_roads(self.plan, self.area)
        self.assertEqual(len(before), 9)
        for number, what in enumerate(("House 1", "Well"), 1):
            told = "\n".join(hamlet.beside_bridges(self.plan, self.area, {"what": what, "x": 4, "y": 4}))
            self.assertEqual((len(self.stands()), hamlet.on_roads(self.plan, self.area)), (number, before), told)
            x, y = next(one["tile"] for one in self.plan.standing(self.area) if one["name"] == what)
            self.assertLess(abs(x - 4) + abs(y - 4), 3, told)  # and still near that spot
        with mock.patch.object(type(self.plan.land(self.area)), "spots_for", lambda land, group: []):
            self.assertEqual(hamlet.beside_bridges(self.plan, self.area, {"what": "Turf House", "x": 6, "y": 4}), [])
        self.assertIn("it would only fit where a road is, and the road stays", self.plan.notes[-1])
        self.assertEqual((len(self.stands()), hamlet.on_roads(self.plan, self.area)), (2, before))

    def test_a_road_goes_through_open_ground(self):
        self.assertEqual(hamlet.road(self.plan, self.area), [])  # this tileset has none, and nobody is told of one
        self.assertTrue(hamlet.ROAD.search("a hamlet at an old trail"))
        self.assertFalse(hamlet.ROAD.search("a roadside inn"))
        self.assertIn((5, 5), hamlet.clear(self.plan.land(self.area)))

    def test_a_road_begins_where_people_come_in(self):
        """It lay in a far corner of the wood, from nowhere to nowhere, and the gate stood in the grass beside it"""
        self.plan = plans.Plan({}, (), lambda name: ROADS)
        self.area = self.plan.new_area("Green", "tgreen", 12, 12)
        with mock.patch.object(hamlet, "way_in", lambda plan, area: (0.0, 5.0)):
            for what, x, y in (("House 1", 9, 2), ("Turf House", 8, 9)):
                self.plan.place(self.area, [{"kind": "building", "what": what, "x": x, "y": y}])
            self.plan.shape(self.area, [{"do": "paint", "what": "Trees", "box": [4, 3, 6, 8]}])
            told = "\n".join(hamlet.built(self.plan, self.area, "a village with a road to the gate"))
            land = self.plan.land(self.area)
        self.assertIn("Road from the way in at tile (0, 5) to House 1, Turf House", told)  # a third house came, for nobody said how many a village has
        road = {tile for tile in ((x, y) for x in range(12) for y in range(12)) if "road" in land.edges_of(*tile)}
        self.assertIn((0, 5), road)
        for house in (9, 2), (8, 9):
            self.assertTrue(any(abs(x - house[0]) + abs(y - house[1]) == 1 for x, y in road), (house, road))
        gate, = [one["covers"] for one in self.plan.standing(self.area) if "Gate" in one["name"]]
        (x, y), = gate
        self.assertIn((x, y), road)
        self.assertTrue(1.5 < x + abs(y - 5) < 5, gate)  # near the way in, and nobody begins inside of it

    def test_a_palisade_goes_around_the_whole_village(self):
        """It was one piece in the middle, or it ran along the edge of the area, where only trees are"""
        import demands
        import paper
        with paper.opened(peopled()) as module:
            module.call("new_area", name="Green", tileset="tgreen", width=12, height=12, rooms="a village with four cottages")
            told = str(module.call("make_thing", what="a palisade around the village", area="Green")[0])
            self.assertRegex(told, r"It goes all around the village, \d+ pieces\. One comes in through a gap of \d m on the \w+ side, at \(")
            spots = lambda: [demands.spot(one)[:2] for one in demands.opened(module.files()["green.git"])["Placeable List"] if "Palisade" in str(one["LocName"])]
            pieces = spots()
            self.assertGreater(len(pieces), 20)
            left, low, right, high = min(x for x, _ in pieces), min(y for _, y in pieces), max(x for x, _ in pieces), max(y for _, y in pieces)
            houses = [int(n) * 10 + 5 for n in re.findall(r"House[^,;\n]*? at \((\d+), \d+\)", str(module.call("area_map", area="Green")[0]))]
            self.assertGreater(len(houses), 2)
            self.assertTrue(all(left < x < right for x in houses))
            self.assertGreater(left + (120 - right) + low + (120 - high), 40)  # it goes around the houses, and not around the area
            module.call("make_thing", what="a palisade around the village", area="Green")
            self.assertEqual(len(spots()), len(pieces))

    def test_a_gate_stands_beside_the_bridge_and_not_on_it(self):
        gates = []
        for bridges in [], [[(2, 5)]]:
            self.plan = plans.Plan({}, (), lambda name: ROADS)
            self.area = self.plan.new_area("Green", "tgreen", 12, 12)
            self.plan.shape(self.area, [{"do": "path", "what": "Road", "tiles": [[0, 5], [9, 5]]}])
            with mock.patch.object(self.plan, "bridges", lambda area: bridges):
                told = hamlet.at_the_way_in(self.plan, self.area, {"kind": "building", "what": "gate"}, "a gate", (0, 5))
            self.assertTrue(told)
            gates += [tuple(spot) for one in self.plan.standing(self.area) for spot in one["covers"]]
        self.assertEqual(gates, [(2, 5), (3, 5)])  # the road goes on through it

    def test_where_no_hill_can_be_the_ground_stays(self):
        before = dict(self.plan.drv.check.kept)
        self.assertEqual(hamlet.hill(self.plan, self.area, "grotto"), [])  # this tileset has neither slopes nor a cave
        self.assertEqual(self.plan.drv.check.kept, before)

    def test_a_building_is_found_by_everyday_words(self):
        self.plan.place(self.area, [{"kind": "building", "what": "Inn 2", "x": 3, "y": 3}, {"kind": "building", "what": "House 1", "x": 8, "y": 8}])
        for word, name, box in (("tavern", "Inn 2", (30, 30, 40, 40)), ("the alehouse", "Inn 2", (30, 30, 40, 40)), ("cottage", "House 1", (80, 80, 90, 90)), ("House 1", "House 1", (80, 80, 90, 90))):
            self.assertEqual((self.plan.doorway(f"{self.area} > {word}")[1], self.plan.meant(self.area, word)[3]), (name, box), word)
        with self.assertRaisesRegex(ValueError, "has no building or door 'windmill' with a doorway"):
            self.plan.doorway(f"{self.area} > windmill")

    def test_its_houses_have_doors(self):
        hung = []
        with mock.patch.object(self.plan, "hang_doors", lambda area, wanted: hung.append(wanted) or ["Doors: all"]):
            self.assertIn("Doors: all", hamlet.built(self.plan, self.area, "a tavern and a cottage around a well"))
            self.assertEqual(sorted(hung[0].values()), ["nw_door_normal"] * 3)
            self.assertEqual({tuple(tile) for one in self.plan.standing(self.area) for tile in one["covers"]}, {*hung[0]})
            hamlet.built(self.plan, self.area, "a temple, without doors")
        self.assertEqual(len(hung), 1)

    def test_place_finds_the_spot_and_a_house_of_that_kind(self):
        said = "\n".join(self.plan.place(self.area, [{"kind": "building", "what": "House 7"}, {"kind": "building", "what": "Well", "next_to": "House 1"}])[0] + self.plan.notes)
        self.assertEqual(self.stands(), ["House 1", "Well"], said)
        self.assertIn("This tileset has no 'House 7', so it is 'House 1'", said)
        house, well = [one["tile"] for one in sorted(self.plan.standing(self.area), key=lambda one: one["name"])]
        self.assertLess(abs(house[0] - well[0]) + abs(house[1] - well[1]), 5)


if __name__ == "__main__":
    unittest.main()
