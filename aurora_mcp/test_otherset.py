"""Tests of an area that is laid in another tileset. Without the game, a toolset or a window"""
import math
import random
import unittest

import test_harness as base  # first: it keeps the tests away from the user's own files
import test_growing
from nwn import gff

import land
import otherset
import terrain
from module_check import load_gff
from terrain import Tileset

HILLS = Tileset(base.hill_set())
HUT, GATE = (ids[0] for ids in HILLS.group_tiles)
ROAD = next(n for n, edges in HILLS.edges.items() if edges == ["", "road", "", "road"] and n not in (HUT, GATE))


def winter(*changes):
    """The same tileset with snow for grass, and its tiles in another order: what is number 5 there is another one here"""
    text = base.hill_set().decode().replace("THILL", "TWINT").replace("Grass", "Snow").replace("[GENERAL]", "[GENERAL]\nUnlocalizedName=White Hills").replace("DisplayName=1606", "")
    many = text.count("[TILE")
    text = text.replace("[TILE", "[TILE#").replace("Model=m", "Model=w_m")
    for n in range(many):  # turned around
        text = text.replace(f"[TILE#{n}]", f"[TILE{many - 1 - n}]")
    for n, number in enumerate((HUT, GATE)):
        text = text.replace(f"Rows=1\nColumns=1\nTile0={number}", f"Rows=1\nColumns=1\nTile0=@{many - 1 - number}")
    text = text.replace("@", "")
    for old, new in changes:
        assert old in text, old
        text = text.replace(old, new)
    out = Tileset(text.encode())
    out.file, out.title = "twint.set", "White Hills"
    return out


def moor(tiles=None, things=None, points=None):
    return test_growing.area(5, 4, tiles, things, points)


def shaped(*steps):
    """A moor after these steps, so that each tile fits the ones beside it"""
    ground = land.Land(moor()["home.are"], HILLS)
    ground.plan(list(steps))
    return None if ground.missing() else moor({(x, y): (number, turns) for x, y, number, turns, _ in ground.as_tiles() if min(high for _, high in HILLS.tiles[number]) == 0 or number == HUT})


def laid(files, tileset, wanted=None):
    HILLS.file, HILLS.title = "thill.set", "Hills"
    return otherset.laid(files, "home", land.Land(files["home.are"], HILLS), tileset, wanted)


class Other(unittest.TestCase):
    def test_grass_is_snow_and_all_else_stays(self):
        """Each tile is looked up by its corners and edges, for the numbers mean nothing in the other tileset"""
        files = moor({(0, 0): (HUT, 1), (2, 1): (ROAD, 0), (3, 1): (ROAD, 0), (0, 3): (test_growing.HILL, 0)}, {"Placeable List": [("CHEST", 12, 13)]})
        made, new, said = laid(files, winter())
        self.assertEqual(said, ["the tileset White Hills instead of Hills, with all that stands there. Grass is Snow. 1 of 1 buildings stayed"])
        old, root = land.Land(files["home.are"], HILLS), load_gff(made["home.are"])[0]
        self.assertEqual(str(root["Tileset"]), "twint")
        self.assertEqual({spot: (name.replace("snow", "grass"), high) for spot, (name, high) in new.corner.items()}, old.corner)
        self.assertEqual((new.edge, new.fixed), (old.edge, old.fixed))
        self.assertEqual({int(tile["Tile_MainLight1"]) for tile in root["Tile_List"]}, {5})  # the lights stay
        self.assertEqual(made["home.git"], files["home.git"])

    def test_the_user_says_what_a_ground_becomes(self):
        water = next(n for n, corners in HILLS.tiles.items() if {name for name, _ in corners} == {"water"})
        files = moor({(x, y): (water, 0) for x in range(5) for y in range(4)})
        self.assertEqual({name for name, _ in laid(files, winter())[1].corner.values()}, {"water"})
        self.assertEqual({name for name, _ in laid(files, winter(), {"water": "snow"})[1].corner.values()}, {"snow"})
        with self.assertRaisesRegex(ValueError, "no ground 'lava'. It has: snow, water"):
            laid(files, winter(), {"water": "lava"})

    def test_what_has_no_like_there_is_said(self):
        files = moor({(0, 0): (HUT, 0), (2, 1): (GATE, 0), (0, 3): (test_growing.HILL, 0)})
        _, new, said = laid(files, winter(("Name=Hut", "Name=Igloo"), ("Name=Gate", "Name=Portal"), ("HasHeightTransition=1", "HasHeightTransition=0"), ("Name=Road", "Name=Track"), ("=Road", "=Track")))
        self.assertEqual((new.fixed, new.edge, {high for _, high in new.corner.values()}), ({}, {}, {0}))
        self.assertIn("is flat, so its hills are gone", said[1])
        self.assertIn("has nothing like Road: gone", said[2])
        self.assertRegex(said[3], "no such building in White Hills, or it needs another ground: (Hut, Gate|Gate, Hut)")

    def test_where_no_tile_fits_the_ground_gives_way_or_nothing_changes(self):
        """A shore that the other one lacks. If all of it is missing, it says where, and the area stays as it is"""
        alone = winter()
        for number, corners in list(alone.tiles.items()):
            if [name for name, _ in corners].count("water") == 1:
                del alone.tiles[number]
        made, new, said = laid(shaped({"do": "paint", "what": "Water", "corners": [[2, 2]]}), alone)
        self.assertEqual(new.missing(), [])
        self.assertIn("of the ground gave way", said[-1])
        with self.assertRaisesRegex(ValueError, r"White Hills can't show this ground: tile \(\d, \d\): no tile has"):
            bare = winter()
            bare.tiles = {number: corners for number, corners in bare.tiles.items() if {name for name, _ in corners} == {"water"}}
            laid(moor({(0, 0): (ROAD, 0)}), bare)

    def test_things_go_with_the_ground_where_a_step_is_lower(self):
        """5 m in one tileset and 2 m in the other: a chest on a hill would hang in the air. One that lies half a meter above its ground does so there, too"""
        files = moor({(0, 3): (test_growing.HILL, 0)}, {"Placeable List": [("LOW", 25, 5), ("HIGH", 5, 35), ("OVER", 5, 35)]}, {"HIGH": {"Z": gff.Float(up := HILLS.step * land.Land(moor({(0, 3): (test_growing.HILL, 0)})["home.are"], HILLS).high_at(5, 35))}, "OVER": {"Z": gff.Float(up + 0.5)}})
        self.assertGreater(up, 1)
        rows = {str(one["Tag"]): float(one.get("Z", 0)) for one in load_gff(laid(files, winter(("\nTransition=5", "\nTransition=2")))[0]["home.git"])[0]["Placeable List"]}
        self.assertEqual({tag: round(z, 2) for tag, z in rows.items()}, {"LOW": 0, "HIGH": round(up * 2 / 5, 2), "OVER": round(up * 2 / 5 + 0.5, 2)})

    def test_doors_go_to_the_doorway_of_the_other_house(self):
        slot = lambda x, y, facing, kind: [x, y, 0.0, facing, kind]
        HILLS.doors, white = {HUT: [slot(0, -4, 180, 0)]}, winter()
        self.addCleanup(setattr, HILLS, "doors", {})
        white.doors = {len(white.tiles) - 1 - HUT: [slot(1, -3, 180, 7)]}
        door = {"Bearing": gff.Float(math.pi), "Appearance": gff.Dword(0), "Z": gff.Float(0)}
        files = moor({(1, 1): (HUT, 1), (3, 1): (HUT, 0)}, {"Door List": [("SIDE", 19, 15), ("SOUTH", 35, 11), ("FREE", 5, 35)]}, {tag: door for tag in ("SIDE", "SOUTH", "FREE")})
        rows = {str(one["Tag"]): one for one in load_gff(laid(files, white)[0]["home.git"])[0]["Door List"]}
        at = lambda tag: tuple(round(float(rows[tag][key]), 1) for key in "XY")
        self.assertEqual((at("SIDE"), at("SOUTH"), at("FREE")), ((18.0, 16.0), (36.0, 12.0), (5.0, 35.0)))
        self.assertEqual([int(rows[tag]["Appearance"]) for tag in ("SIDE", "SOUTH", "FREE")], [7, 7, 0])
        white.doors = {}
        self.assertIn("doors without a doorway now, take them away or give them another place: SIDE, SOUTH", laid(files, white)[2][-1])

    def test_words(self):
        self.assertEqual(otherset.understood("Rural Winter"), ("Rural Winter", {}))
        self.assertEqual(otherset.understood("Castle Exterior, Rural, Water as Dirt, trees become grass"), ("Castle Exterior, Rural", {"water": "dirt", "trees": "grass"}))

    def test_those_in_which_most_of_it_stays_are_known(self):
        self.assertEqual(otherset.alike(HILLS, winter()), 1)
        self.assertLess(otherset.alike(HILLS, Tileset(base.SET)), 0.5)

    def test_the_same_one_again_is_no_change(self):
        with self.assertRaisesRegex(ValueError, "home has this tileset already"):
            laid(moor(), HILLS)

    def test_many_moors(self):
        """Whatever lies there, each tile of the other one fits its neighbors, and back again it is the same ground"""
        white = winter()
        for seed in range(12):
            deal = random.Random(seed)
            files = shaped({"do": "raise", "box": [deal.randint(3, 4), deal.randint(0, 2), 5, 4]}, {"do": "paint", "what": "Water", "corners": [[0, deal.randint(0, 4)]]}, {"do": "path", "what": "Road", "tiles": [[1, 0], [1, 3]]})
            _, new, _ = laid(files, white)
            self.assertEqual(new.missing(), [], seed)
            self.assertEqual({spot: (name.replace("snow", "grass"), high) for spot, (name, high) in new.corner.items()}, land.Land(files["home.are"], HILLS).corner)


if __name__ == "__main__":
    unittest.main()
