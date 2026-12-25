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
from terrain import Tileset

shelf.load()
import hamlet  # noqa: E402  the shelf knows where it stands

NAMES = ("House 1", "Turf House", "Well", "Temple", "Burned House", "Slum Inn", "Inn 2")


def green():
    parts = ["[GENERAL]\nName=TGREEN\nInterior=0\nDefault=Grass\nBorder=Grass\nFloor=Grass\nHasHeightTransition=0\n[GRASS]\nGrass=0\n[TERRAIN TYPES]\nCount=1\n[TERRAIN0]\nName=Grass\n[CROSSER TYPES]\nCount=0\n"
             f"[PRIMARY RULES]\nCount=0\n[TILES]\nCount={len(NAMES) + 1}\n[GROUPS]\nCount={len(NAMES)}"]
    for n in range(len(NAMES) + 1):
        parts.append(f"[TILE{n}]\nModel=tgreen_{n}\nDoors={int(n > 0)}\n" + "\n".join(f"{c}=Grass\n{c}Height=0" for c in ("TopLeft", "TopRight", "BottomRight", "BottomLeft")) + "\nTop=\nRight=\nBottom=\nLeft=")
        parts += [f"[TILE{n}DOOR0]\nType=0\nX=0\nY=-5\nZ=0\nOrientation=0"] if n else []
    parts += [f"[GROUP{n}]\nName={name}\nRows=1\nColumns=1\nTile0={n + 1}" for n, name in enumerate(NAMES)]
    made = Tileset("\n".join(parts).encode())
    made.file, made.title, made.haks = "tgreen", "Green", ()
    return made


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

    def test_what_was_built_was_understood(self):
        self.plan.shape = lambda area, steps: ["", "Not understood: three cottages around it; a purple zeppelin"]  # of the ground
        area, told = self.plan.begin("Millbrook", "tgreen", 12, 12, "a square with a well in the center, three cottages around it, a purple zeppelin")
        self.assertIn("Turf House", "".join(told))
        self.assertIn("Not understood: a purple zeppelin", told)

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
