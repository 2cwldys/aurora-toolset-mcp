"""Tests of the buildings from everyday words. With a made-up tileset: neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path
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
    """The file of a made-up tileset: a meadow with these buildings. wood: with trees, too, so that there is something between two places"""
    grass, mixed = ("Grass",) * 4, [["Trees" if corner in those else "Grass" for corner in range(4)] for those in ((0,), (0, 1), (0, 2), (0, 1, 2), (0, 1, 2, 3))] if wood else []
    parts = ["[GENERAL]\nName=TGREEN\nInterior=0\nDefault=Grass\nBorder=Grass\nFloor=Grass\nHasHeightTransition=0\n[GRASS]\nGrass=0\n[TERRAIN TYPES]\nCount=1\n[TERRAIN0]\nName=Grass\n[CROSSER TYPES]\nCount=0\n"
             f"[PRIMARY RULES]\nCount=0\n[TILES]\nCount={len(NAMES) + 1}\n[GROUPS]\nCount={len(NAMES)}", *(["[TERRAIN1]\nName=Trees"] if wood else [])]
    for n, corners in enumerate([grass] * (len(NAMES) + 1) + mixed):
        door = 0 < n <= len(NAMES)
        parts.append(f"[TILE{n}]\nModel=tgreen_{n}\nDoors={int(door)}\n" + "\n".join(f"{c}={what}\n{c}Height=0" for c, what in zip(("TopLeft", "TopRight", "BottomRight", "BottomLeft"), corners)) + "\nTop=\nRight=\nBottom=\nLeft=")
        parts += [f"[TILE{n}DOOR0]\nType=0\nX=0\nY=-5\nZ=0\nOrientation=0"] if door else []
    parts += [f"[GROUP{n}]\nName={name}\nRows=1\nColumns=1\nTile0={n + 1}" for n, name in enumerate(NAMES)]
    return "\n".join(parts).encode()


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


GREEN = green()


class Hamlet(unittest.TestCase):
    def setUp(self):
        self.plan = plans.Plan({}, (), lambda name: GREEN)
        self.area = self.plan.new_area("Green", "tgreen", 12, 12)

    def stands(self):
        return sorted(one["name"] for one in self.plan.standing(self.area))

    def test_what_words_speak_of(self):
        land = self.plan.land(self.area)
        for words, those in (("three cottages around a well in the middle", [("well", 1, True), ("cottages", 3, False)]), ("a tavern, without a temple", [("tavern", 1, False)]), ("the innkeeper's yard, a windmill", []),
                             ("the well's keeper", []), ("some houses", [("houses", 3, False)]), ("a chapel and two homes", [("chapel", 1, False), ("homes", 2, False)])):
            self.assertEqual(hamlet.named(land, words), those, words)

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
