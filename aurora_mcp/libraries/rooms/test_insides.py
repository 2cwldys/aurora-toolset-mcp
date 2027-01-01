"""Tests of rooms, moods and what lies behind doors, on a pretend cave and a pretend meadow: neither the game nor the toolset is needed."""
import json
import collections
import itertools
import math
import random
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff
from nwn.types import FileMagic

import demands
import furniture
import gameplay
import housing
import insides
import interiors
import jobs
import land
import moods
import phrases
import plans
import rooms
import shelf
import tilebook
import tilesense
import walk
import worlds
from terrain import Tileset

if not shelf.SHELF:
    shelf.load()  # the engine asks the libraries that are open

NAMES, SIDES = ("TopLeft", "TopRight", "BottomRight", "BottomLeft"), ("Top", "Right", "Bottom", "Left")
QUARTERS = [(0, 5), (5, 5), (5, 0), (0, 0)]  # the southwest corner of the quarter that belongs to each corner
STRIPS = [[(4, 5), (6, 10)], [(6, 10), (4, 6)], [(4, 6), (0, 4)], [(0, 4), (4, 6)]]


def ground(corners, edges, blocked=False):
    """The walk map of a pretend tile: quarters of floor, and passages that meet in the middle. blocked: not there"""
    free = {(x + a, y + b) for name, (x, y) in zip(corners, QUARTERS) if name == "Floor" for a in range(5) for b in range(5)}
    middle = {(x, y) for x in (4, 5) for y in (4, 5)}
    for side, what in enumerate(edges):
        if what:
            free |= {0: {(x, y) for x in (4, 5) for y in range(6, 10)}, 1: {(x, y) for x in range(6, 10) for y in (4, 5)}, 2: {(x, y) for x in (4, 5) for y in range(4)}, 3: {(x, y) for x in range(4) for y in (4, 5)}}[side]
    free = free - middle if blocked else free | middle if any(edges) else free
    return tuple(0.0 if (n % 10, n // 10) in free else None for n in range(100))


def pretend(name, tiles, groups=(), terrains=("Wall", "Floor", "Water"), crossers=("Corridor",), inside=True, step=0):
    """-> a Tileset. tiles: [(corners, edges, doors)], groups: [(name, number of its tile)]. step: meters from one height to the next. A corner "Floor 1" lies one higher"""
    parts = [f"[GENERAL]\nName={name.upper()}\nInterior={int(inside)}\nDefault={terrains[0]}\nBorder={terrains[0]}\nFloor={terrains[-1] if not inside else 'Floor'}\nUnlocalizedName={name}\nHasHeightTransition={int(bool(step))}\nTransition={step or 5}"]
    parts += [f"[TERRAIN{n}]\nName={t}" for n, t in enumerate(terrains)] + [f"[CROSSER{n}]\nName={c}" for n, c in enumerate(crossers)]
    for n, (corners, edges, doors) in enumerate(tiles):
        parts.append(f"[TILE{n}]\nModel={name}_{n}\nDoors={len(doors)}\n" + "\n".join(f"{c}={t.split()[0]}\n{c}Height={t.split()[1] if ' ' in t else 0}" for c, t in zip(NAMES, corners)) + "\n" + "\n".join(f"{e}={w}" for e, w in zip(SIDES, edges)))
        parts += [f"[TILE{n}DOOR{k}]\nType={kind}\nX={x}\nY={y}\nZ=0\nOrientation={way}" for k, (x, y, way, kind) in enumerate(doors)]
    parts += [f"[GROUP{n}]\nName={title}\nRows=1\nColumns=1\nTile0={tile}" for n, (title, tile) in enumerate(groups)]
    made = Tileset("\n".join(parts).encode())
    made.file, made.title, made.haks = name, name.title(), ()
    return made


def cave():
    """-> (the tileset, {model: its walk map}). A bend beside water ends at it on both sides, and one look of the straight passage has fallen in"""
    tiles, maps, known = [], [], set()
    def add(corners, edges, doors=(), blocked=False):
        tiles.append((corners, edges, doors))
        maps.append(ground(corners, edges, blocked))
        return len(tiles) - 1
    for corners in itertools.product(("Wall", "Floor", "Water"), repeat=4):
        may = [side for side in range(4) if corners[side] == corners[(side + 1) % 4] == "Wall"]
        for many in range(len(may) + 1):
            for those in itertools.combinations(may, many):
                edges = tuple("Corridor" if side in those else "" for side in range(4))
                turned = {(corners[n:] + corners[:n], edges[n:] + edges[:n]) for n in range(4)}
                if not turned & known:
                    known.add((corners, edges))
                    add(corners, edges, blocked=corners.count("Water") == 1 and corners.count("Wall") == 3 and many == 2)
    fallen = add(("Wall",) * 4, ("Corridor", "", "Corridor", ""), blocked=True)
    groups = [(name, add(("Wall",) * 4, ("Corridor", "", "", ""), doors)) for name, doors in (("Exit 1", [(0, -4, 0, 0)]), ("Stairs Down 1", [(0, -4, 0, 0)]), ("Storage Room 1", []))]
    return pretend("tcave", tiles, groups), {f"tcave_{n}": grid for n, grid in enumerate(maps)}, fallen


def meadow():
    """Outside: grass with a cave mouth, stairs, and houses"""
    grass = ("Grass",) * 4
    front = [(0, -5, 0, 0)]
    return pretend("tmead", [(grass, ("",) * 4, [])] + [(grass, ("",) * 4, front)] * 3, [("Cave", 1), ("House", 2), ("Odd Stone", 3)], ("Grass",), (), False)


def ford(crossers=("Road", "Stream"), built=()):
    """Outside: grass between trees, with roads and streams on plain grass, and one tile where a road leads over a stream. built: [(name of a building, its doors)]"""
    tiles = [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass", "Water"), repeat=4)]
    for what in crossers:
        tiles += [(("Grass",) * 4, tuple(what if side in those else "" for side in range(4)), []) for many in range(1, 5) for those in itertools.combinations(range(4), many)]
        tiles += [(corners, (what, "", "", ""), []) for corners in itertools.product(("Trees", "Grass"), repeat=4) if corners[:2] == ("Grass",) * 2 and "Trees" in corners]
    if len(crossers) > 1:
        tiles.append((("Grass",) * 4, ("Road", "Stream", "Road", "Stream"), []))
    many = len(tiles)
    return pretend("tford", tiles + [(("Grass",) * 4, ("",) * 4, doors) for _, doors in built], [(name, many + n) for n, (name, _) in enumerate(built)], ("Trees", "Grass", "Water"), crossers, False)


def deep():
    """Under the ground: wide floor on two heights between rock -> (the tileset, {model: its walk map}, {the slope: "cliff" or "ramp"}). Only one look of the straight slope can be walked up"""
    tiles, maps, slopes = [], [], {}
    for corners in [c for c in itertools.product(("Rock", "Floor", "Floor 1"), repeat=4) if not {"Rock", "Floor 1"} <= set(c) and set(c) != {"Floor 1"} and min(c[n:] + c[:n] for n in range(4)) == c]:
        flat = ground([c.split()[0] for c in corners], ("",) * 4)
        lift = [(x + a, y + b) for c, (x, y) in zip(corners, QUARTERS) if c == "Floor 1" for a in range(5) for b in range(5)]
        for look in ("cliff", "ramp") if corners.count("Floor 1") == 2 and corners[0] != corners[2] else ("",):
            if look:
                slopes[len(tiles)] = look
            low = [(x + 2, y + 2) for c, (x, y) in zip(corners, QUARTERS) if c == "Floor"]
            rise = lambda n: 5 * (n % 10 if min(x for x, _ in low) == max(x for x, _ in low) == 2 else 9 - n % 10 if min(x for x, _ in low) == 7 else n // 10 if max(y for _, y in low) == 2 else 9 - n // 10) / 9
            maps.append(tuple(None if z is None else rise(n) if look == "ramp" else 5.0 if (n % 10, n // 10) in lift else 0.0 for n, z in enumerate(flat)))
            tiles.append((corners, ("",) * 4, []))
    tiles.append((("Rock", "Rock", "Floor", "Floor"), ("",) * 4, [(0, 4, 180, 0)]))
    maps.append(ground(("Rock", "Rock", "Floor", "Floor"), ("",) * 4))
    made = pretend("tdeep", tiles, [("Rock Door", len(tiles) - 1)], ("Rock", "Floor"), (), False, 5)
    made.title = "Underdark"
    return made, {f"tdeep_{n}": grid for n, grid in enumerate(maps)}, slopes


def downs(road):
    """Outside: grass on two heights between trees, with a tower -> (the tileset, {model: its walk map}). road: all of its slopes are cliffs, but one with a road leads up"""
    tiles, maps, name = [], [], "troad" if road else "tdown"
    def add(corners, edges=("",) * 4, doors=(), climbs=False):
        flat = ground(["Floor" if c != "Trees" else c for c in corners], ("",) * 4)
        lift = {(x + a, y + b) for c, (x, y) in zip(corners, QUARTERS) if c == "Grass 1" for a in range(5) for b in range(5)}
        tiles.append((corners, edges, [*doors]))
        maps.append(tuple(None if z is None else 5 * (9 - n // 10) / 9 if climbs else 5.0 if (n % 10, n // 10) in lift else 0.0 for n, z in enumerate(flat)))
    slope = ("Grass", "Grass", "Grass 1", "Grass 1")  # its foot is in the north
    for corners in [c for c in itertools.product(("Trees", "Grass", "Grass 1"), repeat=4) if not {"Trees", "Grass 1"} <= {*c} and {*c} != {"Grass 1"} and min(c[n:] + c[:n] for n in range(4)) == c]:
        add(corners, climbs=corners == slope and not road)
    if road:
        for many in range(1, 5):
            for those in itertools.combinations(range(4), many):
                add(("Grass",) * 4, tuple("Road" if side in those else "" for side in range(4)))
        add(slope, ("Road", "", "Road", ""), climbs=True)
    add(("Grass",) * 4, doors=[(0, -5, 0, 0)])
    return pretend(name, tiles, [("Tower", len(tiles) - 1)], ("Trees", "Grass"), ("Road",) if road else (), False, 5), {f"{name}_{n}": grid for n, grid in enumerate(maps)}


CAVE, MAPS, FALLEN = cave()
MEADOW = meadow()
DEEP, more, SLOPES = deep()
SETS = {"tcave": CAVE, "tdm01": CAVE, "tin01": CAVE, "tmead": MEADOW, "tdeep": DEEP}
for road in (False, True):
    made, more_maps = downs(road)
    SETS[made.file], MAPS = made, MAPS | more_maps
MAPS |= {f"tmead_{n}": (0.0,) * 100 for n in range(4)} | more


def table(name, haks=()):
    """Tables with invented numbers, made like those of the game"""
    if name == "environment":
        row = {"DAYNIGHT": "night", "WIND": "1", "SNOW": "0", "RAIN": "0", "LIGHTNING": "0", "SHADOW_ALPHA": "0.5", "LIGHT_SHADOWS": "0", "DARK_SHADOWS": "0", "LIGHT_FOG": "0", "DARK_FOG": "3"}
        row |= {f"{sky}_{part}_{c}": "0.2" for sky in ("LIGHT", "DARK") for part in ("AMB", "DIFF", "FOG") for c in ("RED", "GREEN", "BLUE")}
        rows = [row | {"LABEL": f"Scheme{n}", "DAYNIGHT": "cycle" if n < 12 else "night"} | {f"{kind}_COLOR{k}": str(n if k == 1 and n != 22 else 0) for kind in ("MAIN1", "MAIN2", "SECONDARY") for k in range(1, 5)} for n in range(26)]
        for n, more in {8: {"RAIN": "60"}, 9: {"SNOW": "50"}, 10: {"RAIN": "90", "LIGHTNING": "40", "WIND": "2"}}.items():
            rows[n] |= more
        return rows
    if name == "lightcolor":
        return [{f"TOOLSET{c}": str(n / 31) for c in ("RED", "GREEN", "BLUE")} for n in range(32)]
    return [{"Resource": f"{name}_{n}", "LABEL": f"{name}_{n}"} for n in range(200)]


class Pretend(plans.Plan):
    """A plan with these tilesets, and with doors that need no palette"""
    def __init__(self):
        super().__init__({}, (), lambda name: SETS[str(name).lower()])

    def choice(self, kind, what):
        return {"resref": what, "path": [kind, what]}


def door_file(name, haks=()):
    import io
    out = io.BytesIO()
    gff.write(out, gff.Struct(0xFFFFFFFF, Tag=gff.CExoString("DOOR"), LinkedTo=gff.CExoString(""), LinkedToFlags=gff.Byte(0)), FileMagic(b"UTD "))
    return out.getvalue(), "pretend"


class Insides(unittest.TestCase):
    def setUp(self):
        for where, what, new in ((tilesense, "ways", lambda model, haks=(): MAPS.get(model)), (moods, "table", table), (plans, "found_file", door_file), (jobs, "found_file", door_file), (tilebook, "use", lambda name: collections.Counter())):
            patch = mock.patch.object(where, what, new)
            patch.start()
            self.addCleanup(patch.stop)
        rooms.LAST.clear()
        for known in (tilesense.open_ones, tilesense.climbs):
            known.cache_clear()
            self.addCleanup(known.cache_clear)

    def planned(self, words, wide=10, high=10, mood="", base="tcave"):
        plan = Pretend()
        area = plan.new_area("Test", base, wide, high)
        said = plan.shape(area, [{"do": "rooms", "what": words}, *([{"do": "mood", "what": mood}] if mood else [])])
        return plan, area, said

    # ---- rooms ---------------------------------------------------------------------------------------------------
    def test_a_harbor_has_water(self):
        """"A small harbor" meant nothing: three boats cut three holes into the street, and most people stood where nobody can walk"""
        for words, lost in (("three chambers, a small harbor", ""), ("three chambers and a wooden pier", "a wooden pier"), ("three chambers, a small harbor, two jetties", "two jetties")):
            told = "\n".join(self.planned(words)[2])
            self.assertRegex(told, r"Water: \d+ corners", words)
            self.assertEqual(re.findall(r"Not understood: ([^.\n]*)", told), [lost] * bool(lost), words)  # the water was there, and nobody heard that nothing leads out into it
        many = [int(re.search(r"Water: (\d+)", "\n".join(self.planned(f"three chambers, {words}")[2]))[1]) for words in ("a small pool", "a small harbor")]
        self.assertLess(*many)  # small is the harbor, not its water
        outside = rooms.Wish("a small harbor with a pier, a fisherman who stands on the pier, two sailors at the water", ford(), 100)
        self.assertEqual((outside.unknown, bool(outside.gap)), (["a pier", "a fisherman who stands on the pier", "two sailors at the water"], True))  # whoever makes people gets them. They had become water, too
        self.assertEqual([entry["path"][-1] for entry, _ in rooms.Wish("a harbor with a pier", ford(built=[("Pier 1x2", ())]), 100).landmarks], ["Pier 1x2"])
        for words in ("a harbor tavern with a bar", "a dock warehouse with crates"):  # it was furnished, and still "Not understood: a harbor tavern"
            self.assertEqual(rooms.Wish(words, CAVE, 100).unknown, [], words)

    def test_water_lies_at_the_side_that_was_said(self):
        """"Three clearings, water along the south" had its lake in the middle, or in the north, and nobody said so"""
        with mock.patch.dict(SETS, tford=ford()):
            for words, side in (("three clearings, water along the south", (0, -1)), ("three clearings, a lake in the far north", (0, 1)), ("three clearings, in the east lies a lake", (1, 0)), ("three clearings with a lake to the south-west", (-1, -1))):
                self.assertEqual(rooms.Wish(words, ford(), 100).unknown, [], words)
                plan, _, _ = self.planned(words, 16, 16, base="tford")
                lake = {at for at, (ground, _) in plan.shaped.corner.items() if "water" in ground}
                self.assertTrue(lake, words)
                for axis, way in enumerate(side):
                    self.assertGreater(way * (sum(at[axis] for at in lake) / len(lake) - 8), 2 if way else -1, words)
        self.assertEqual(rooms.Wish("a clearing in the north with a camp, a lake", ford(), 100).lies, ())  # the clearing lies there

    def test_a_fire_is_no_lava(self):
        """Any fire was lava: "a hall with a big fire" was refused in a house, and in a cave the fire in the middle became a lake. "A river of lava" was water, and nobody said so"""
        house = pretend("tinns", [(corners, (None,) * 4, ()) for corners in itertools.product(("Wall", "Floor"), repeat=4)], terrains=("Wall", "Floor"))
        self.assertEqual([housing.fire_as(words, inside) for words, inside in (("a big fire", True), ("the fire", False), ("A fire and two benches", False), ("a fireplace", False), ("a fire trap", True))],
                         ["a fireplace", "a campfire", "a campfire and two benches", "a fireplace", "a fire trap"])  # the same in a room that is there already
        for words, there in (("a hall with a big fire, a kitchen", {0: ["fireplace"]}), ("a hall, a kitchen where a fire burns", {1: ["fireplace"]}), ("a hall with a fire pit, a kitchen", {0: ["campfire"]})):
            wish = rooms.Wish(words, house, 100)
            self.assertEqual((wish.gap, {n: [name for name, *_ in those] for n, those in wish.asks.items()}), (None, there), words)
        for words, wet, instead in (("a cave with a fire in the middle", False, None), ("a cave where a fire burns", False, None), ("a cave with a river of lava", True, "a river of lava"), ("a cave with a lake of fire", True, "a lake of fire"),
                                    ("a cave by a lake of lava", True, "lava"), ("a cave with a lake", True, None)):
            wish = rooms.Wish(words, cave()[0], 100)
            self.assertEqual((bool(wish.gap), wish.gap[2] if wish.gap else None), (wet, instead), words)

    def test_a_camp_and_a_lake_lie_where_they_were_said_for(self):
        """A camp in the last clearing lay in the first one, and the way out got the cages. "A clearing with a camp" had one, and was told as not understood. "A clearing by a lake" had no lake, and nobody said so"""
        import interiors
        for words, called, wet in (("a clearing with a camp", ["Camp"], False), ("two clearings, a camp in the last clearing", [None, None], False), ("two clearings, one of them is a camp", ["Camp", None], False), ("a clearing by a lake", [None], True),
                                   ("three clearings along the river, a camp in the second", [None] * 3, True), ("a goblin camp", None, False), ("two clearings, the last one is a camp", None, False)):
            wish = rooms.Wish(words, ford(), 100)
            self.assertEqual((wish.unknown, bool(wish.gap)), ([], wet), words)
            if "the last" in words:
                self.assertEqual([(room.get("called"), room["at"].which) for room in wish.rooms if "at" in room], [("Camp", "-1")], words)
            if called and "Camp" in called or called and "in the" not in words:
                self.assertEqual([room.get("called") for room in wish.rooms], called, words)
        bear = rooms.Wish("two clearings, a bear in the last clearing, the first clearing has a wolf", ford(), 100)  # "has a wolf" made a third clearing
        self.assertEqual((len(bear.rooms), bear.unknown), (2, ["a bear in the last clearing", "a wolf in the first clearing"]))  # in the user's words, for whoever makes them
        with mock.patch.dict(SETS, tford=ford()):
            for words, here in (("two clearings, a camp in the last clearing", -1), ("two clearings, a camp in the first clearing", 0), ("a clearing with a camp", 0), ("a goblin camp", None)):
                plan, _, said = self.planned(words, 14, 14, base="tford")
                goal, inner = plan.shaped, [int(number) for number, called in re.findall(r"^(\d+)[^:\n]*: ([\w ]+),", "\n".join(said), re.M) if not called.startswith("Way out")]
                self.assertLess(len(inner), len(goal.rooms))  # outdoors one comes in by a room of its own
                recipes = {number: recipe for number, recipe in interiors.recipes(goal, "").items() if recipe}
                self.assertFalse(recipes.keys() - {*inner}, words)
                if here is not None:
                    self.assertEqual(recipes, {inner[here]: interiors.den}, words)
                else:  # cages stood in seven of ten clearings
                    self.assertEqual(sorted(recipe.__name__ for recipe in recipes.values()), ["den", "prison", "storage"])

    def test_a_stream_is_water_and_a_bridge_leads_to_its_other_side(self):
        for word in ("stream", "brook", "creek", "canal"):
            self.assertRegex("\n".join(self.planned(f"three chambers, a {word}")[2]), r"Water: \d+ corners", word)
        looks = [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass", "Water"), repeat=4)]
        for crossers, words, many in ((("Bridge",), "a square with a bridge over a stream", 2), (("Bridge",), "a square with a stream", 1), (("Road",), "a square with a bridge over a stream", 1), (("Bridge",), "a square with a bridge", 1)):
            green = pretend("tford", looks, (), ("Trees", "Grass", "Water"), crossers, False)
            self.assertEqual(len(rooms.Wish(words, green, 100).rooms), many, (crossers, words))

    def test_a_bridge_over_a_stream_is_a_stream_also_where_a_building_is_called_so(self):
        """It was taken for that building, and the stream for a pond, for which no plan worked out"""
        there = ford(("Road", "Stream", "Bridge"), built=(("Bridge 1", ()),))
        for words, plain in (("a bridge over a stream", "a stream"), ("an old stone bridge across a small brook, a clearing", "a brook, a clearing"), ("a creek with a wooden bridge, two clearings", "a creek, two clearings"),
                             ("a village with a bridge that leads over a stream", "a village with a stream")):
            wish = rooms.Wish(words, there, 144)
            self.assertEqual((wish.led.get("stream"), wish.gap, wish.landmarks, wish.unknown), ("stream", None, [], []), words)
            self.assertEqual([room.get("size") for room in wish.rooms], [room.get("size") for room in rooms.Wish(plain, there, 144).rooms], words)
        for words in ("a clearing with a bridge", "a stream, a clearing", "a bridge over a lake, a clearing"):
            self.assertEqual("stream" in rooms.Wish(words, there, 144).led, "stream" in words, words)

    def test_the_ground_at_a_lake_fits_the_wood_as_well(self):
        """The sand of a tileset has tiles for its water, and none for its trees: each wish with a lake was refused"""
        looks = [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Sand", "Grass", "Water"), repeat=4) if not {"Trees", "Sand"} <= set(corners) or "Water" in corners]
        with mock.patch.dict(SETS, tford=pretend("tford", looks, (), ("Trees", "Sand", "Grass", "Water"), (), False)):
            for words in ("a lake", "a lake with a bridge", "a village with a pond"):
                told = "\n".join(self.planned(words, 12, 12, base="tford")[2])
                self.assertRegex(told, r"Water: \d+ corners", words)
                self.assertNotIn("Sand,", told, words)
        self.assertEqual(rooms.Wish("a lake with a bridge", ford(("Road", "Bridge"), built=(("Bridge 1", ()),)), 144).landmarks, [])  # the plan draws that one itself, and said "No room for: Bridge 1"

    def test_a_square_has_room_for_a_market(self):
        """It was three tiles wide, and a well, six houses and a market shall stand around it and on it"""
        def block(tiles, side):
            return any({(x + dx, y + dy) for dx in range(side) for dy in range(side)} <= tiles for x, y in tiles)
        green = pretend("tford", [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass"), repeat=4)], (), ("Trees", "Grass"), (), False)
        with mock.patch.dict(SETS, tford=green):
            for words, side in (("a village with a square", 4), ("a village with a market square and three stalls", 5)):
                for plan_number in range(1, 4):
                    plan, *_ = self.planned(f"{words}, plan {plan_number}", 14, 14, base="tford")
                    self.assertTrue(any(block(set(tiles), side) for tiles in plan.shaped.rooms.values()), (words, plan_number))
        self.assertEqual([rooms.Wish("a village with a square", green, tiles).rooms[0]["side"] for tiles in (196, 30, 16, 9)], [5, 4, 3, 0])  # a tiny area has a tiny one

    def test_a_village_stands_around_one_green(self):
        """"A village" was nine clearings in a wood, and its houses would have stood each in another one"""
        green = pretend("tford", [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass"), repeat=4)], (), ("Trees", "Grass"), (), False)
        for words, many, side in (("a village", 1, 7), ("a small village with a well", 1, 6), ("a village with a square", 1, 5), ("a village with three clearings", 3, None), ("a forest", 9, None), ("a clearing near a village", 1, None)):
            some = rooms.Wish(words, green, 144).rooms
            self.assertEqual((len(some), some[0].get("side")), (many, side), words)
        self.assertEqual(rooms.Wish("a village", green, 16 * 16).rooms[0]["side"], 10)  # a large one isn't a small one with more wood around it
        self.assertEqual(len(rooms.Wish("a village", green, 30 * 30).rooms), 3)  # a very large one has more than one

    def test_houses_stand_apart_around_the_well(self):
        """Six houses stood wall to wall in the middle of the village, and pushed the well to its edge"""
        with mock.patch.dict(SETS, tford=ford(built=(("House 1", [(0, -4, 0, 0)]), ("Well", [])))):
            plan, area, said = self.planned("a village with a road, five houses and a well", 14, 14, base="tford")
            stand = [(one["name"], tuple(one["covers"])[0]) for one in plan.standing(area)]
            houses, wells, green = [at for name, at in stand if name == "House 1"], [at for name, at in stand if name == "Well"], max(plan.shaped.rooms.values(), key=len)
            self.assertEqual((len(houses), len(wells)), (5, 1), said)
            self.assertGreaterEqual(min(math.dist(a, b) for a, b in itertools.combinations([*houses, *wells], 2)), 2, stand)
            middle = [sum(v) / len(green) for v in zip(*green)]
            self.assertEqual(min((name for name, _ in stand), key=lambda name: math.dist(next(at for one, at in stand if one == name), middle)), "Well", stand)

    def lanes(self, plan, what):
        """{(tile, side)}: where this road or stream leaves a tile of the planned area"""
        return {(tile, side) for tile in plan.shaped.tiles() for side, one in enumerate(plan.shaped.edges_of(*tile)) if one == what}

    def test_the_plan_is_taken_whose_road_goes_through(self):
        """Only the best plan was asked for its road, and if that ended in the middle, the answer was "No room for: a road\""""
        lead, given = rooms.Draft.lead, []

        def short(many):
            def does(draft):
                lead(draft)
                given.append(draft)
                draft.left += ["the rest of the road"] * (len(given) <= many)
            given.clear()
            rooms.LAST.clear()
            return mock.patch.object(rooms.Draft, "lead", does)
        for words in ("a village with a road", "a village with a road and a bridge over a stream"):
            with mock.patch.dict(SETS, tford=ford()), short(1):
                self.assertNotIn("No room for", "\n".join(self.planned(words, 14, 14, base="tford")[2]), words)
            with mock.patch.dict(SETS, tford=ford()), short(1000):  # then it is told
                self.assertIn("No room for: the rest of the road", "\n".join(self.planned(words, 14, 14, base="tford")[2]), words)

    def test_a_road_runs_through_the_village(self):
        """"A village with a road" had none: LEFT OVER, and an agent had to try tiles until one worked"""
        for words, wide, high, ways in (("a village with a road", 12, 12, 2), ("a village with a road", 5, 5, 2), ("a village at a crossroads", 14, 14, 4), ("a village with a road from the north to the east", 12, 12, 2), ("a forest path with two clearings", 12, 12, 2)):
            with self.subTest(words, wide=wide), mock.patch.dict(SETS, tford=ford()):
                plan, area, said = self.planned(words, wide, high, base="tford")
                told, lanes, land = "\n".join(said), self.lanes(plan, "road"), plan.shaped
                self.assertRegex(told, r"\nA road")
                self.assertNotRegex(told, "Not understood|No room for")
                net, todo = set(), [min(lanes)[0]]
                while todo:  # it is one road
                    x, y = todo.pop()
                    net.add((x, y))
                    todo += [to for side, (dx, dy) in enumerate(((0, 1), (1, 0), (0, -1), (-1, 0))) if ((x, y), side) in lanes and (to := (x + dx, y + dy)) not in net]
                self.assertEqual(net, {tile for tile, _ in lanes})
                rims = {side for x, y in net for side, there in (("west", x == 0), ("east", x == wide - 1), ("south", y == 0), ("north", y == high - 1)) if there}
                self.assertGreaterEqual(len(rims), ways, told)
                green = max(plan.shaped.rooms.values(), key=len)
                self.assertTrue(net & green, told)  # and through its middle, not around it
                sides = {tile: sum(one == tile for one, _ in lanes) for tile in net}
                self.assertFalse([(x, y) for (x, y), many in sides.items() if many == 1 and 0 < x < wide - 1 and 0 < y < high - 1], told)  # it ends nowhere
                self.assertEqual(max(sides.values()), 4 if "crossroads" in words else 2, told)
                self.assertEqual(sum(x in (0, wide - 1) or y in (0, high - 1) for x, y in net), ways, told)  # nor along the border
                if "path" in words:
                    self.assertTrue(all(net & some for some in plan.shaped.rooms.values()), told)  # through each clearing
                self.assertFalse(land.missing())
                if "north" in words:
                    self.assertLessEqual({"north", "east"}, rims)

    def test_a_stream_runs_from_side_to_side(self):
        """It was a pond, and nothing said so"""
        with mock.patch.dict(SETS, tford=ford()):
            for words in ("a village by a stream", "a mill, a brook and a clearing"):
                plan, area, said = self.planned(words, 12, 12, base="tford")
                told, lanes = "\n".join(said), {tile for tile, _ in self.lanes(plan, "stream")}
                self.assertRegex(told, r"\nA stream")
                self.assertNotRegex(told, "Water: |No room for")
                xs, ys = [x for x, _ in lanes], [y for _, y in lanes]
                self.assertTrue({min(xs), max(xs)} == {0, 11} or {min(ys), max(ys)} == {0, 11}, sorted(lanes))
                self.assertFalse(plan.shaped.missing())
            plan, area, said = self.planned("a village with a bridge over a stream", 12, 12, base="tford")
            both = {tile for tile, _ in self.lanes(plan, "stream")} & {tile for tile, _ in self.lanes(plan, "road")}
            self.assertTrue(both, said)  # a road leads over it
            self.assertIn("bridge", "\n".join(said))
        with mock.patch.dict(SETS, tford=ford(("Wall1",))):  # a tileset without any
            told = "\n".join(self.planned("a village by a stream", 12, 12, base="tford")[2])
            self.assertRegex(told, r"Water: \d+ corners instead of .*stream")
            self.assertIn("Not understood: a road", "\n".join(self.planned("a village with a road", 12, 12, base="tford")[2]))

    def test_a_stream_keeps_off_what_stands_there_and_a_road_crosses_it(self):
        """The piece of it beside the largest room went through a house, a piece of one tile was laid twice, and both were refused. Or the bridge stood over a pond, far from the stream"""
        with mock.patch.dict(SETS, tford=ford(built=(("House 1", []), ("Tower", [])))):
            for words, size in (("a tower and a house", 12), ("a tower and a house plan 2", 8), ("a tower and a house", 6), ("a house plan 5", 10), ("a tower and a house plan 2", 10), ("a house plan 6", 6)):
                with self.subTest(words, size=size):
                    plan, area, said = self.planned(f"a bridge over a stream, {words}", size, size, base="tford")
                    self.assertRegex("\n".join(said), r"\nA stream")
                    self.assertTrue({tile for tile, _ in self.lanes(plan, "stream")} & {tile for tile, _ in self.lanes(plan, "road")}, said)
                    self.assertFalse(plan.shaped.missing())

    def test_a_road_begins_beside_the_house_at_the_way_out(self):
        """"A road, five houses and an inn" made no area at all: a house stood where the road began"""
        with mock.patch.dict(SETS, tford=ford(built=(("House 1", []), ("House 2", [])))):
            for number in (1, 2, 6, 7):
                with self.subTest(number):
                    plan, area, said = self.planned(f"a village with a road, five houses, plan {number}", 7, 7, base="tford")
                    self.assertRegex("\n".join(said), r"\nA road")
                    self.assertFalse({tile for tile, _ in self.lanes(plan, "road")} & {(one["x"], one["y"]) for one in plan.shaped.extras}, said)

    def test_mountains_that_a_tileset_does_not_have_are_told(self):
        """"A mountain village" was built on a meadow, and the answer didn't say a word about it"""
        with mock.patch.dict(SETS, tford=ford()):
            for words, lost in (("a mountain village with a well", "mountain"), ("a village in the mountains", "mountains"), ("a snowy village", "snowy"), ("a desert village", "desert"), ("a village", None), ("a village on a meadow", None)):
                told = "\n".join(self.planned(words, 12, 12, base="tford")[2])
                self.assertEqual([part for part in "".join(re.findall(r"Not understood: (.*)", told)).split("; ") if part not in ("", "a well")], [lost] * bool(lost), told)

    def test_a_pass_has_its_pines_and_its_rocks(self):
        """"A snowy pass with pines and rocks" left all three over, and was a clearing with one way in. The wood of a tileset is its pines, and rocks lie at the rim of the ground"""
        wood, dry = ford(), pretend("tdry", [(corners, ("",) * 4, []) for corners in itertools.product(("Sand", "Water"), repeat=4)], (), ("Sand", "Water"), (), False)
        wood.title, words = "Rural Winter", "a snowy pass with pines and rocks, an empty clearing in the middle"
        wish = rooms.Wish(words, wood, 144)
        self.assertEqual((wish.unknown, len(wish.ways_in), len(wish.rooms), [role for role, *_ in wish.strewn]), ([], 2, 1, ["rock"]))
        for said, lost, strewn, stands in (("a mountain pass", ["mountain"], 0, []), ("a quiet glen with a pond", [], 0, []), ("a forest with three clearings, oaks and rocks", [], 1, []), ("two clearings, tall firs around, logs", [], 1, []),
                                           ("a clearing with a stone altar and three barrels", [], 0, ["altar", "barrel"]), ("a clearing with rocks", [], 0, ["rock"]), ("a meadow with flowers", ["flowers"], 0, []), ("a forest where hunters pass by", [], 0, [])):
            wish = rooms.Wish(said, wood, 144)
            self.assertEqual((wish.unknown, len(wish.strewn), [role for those in wish.asks.values() for role, *_ in those]), (lost, strewn, stands), said)
        self.assertEqual(rooms.Wish("two clearings with pines and rocks", dry, 144).unknown, ["pines"])  # no tree grows there
        with mock.patch.dict(SETS, tford=wood):
            for plan_number in range(1, 4):
                plan, _, told = self.planned(f"{words}, plan {plan_number}", 12, 12, base="tford")
                kinds, ends = plan.shaped.kinds, {int(n) for n in re.findall(r"^(\d+)[^:\n]*: Way out", "\n".join(told), re.M)}
                self.assertNotIn("Not understood", "\n".join(told))
                self.assertEqual(({n for n, kind in kinds.items() if kind.asks}, len(ends)), (ends, 2), told)  # nothing lies in the clearing that shall be empty
            kinds = self.planned("three clearings, six rocks", 14, 14, base="tford")[0].shaped.kinds
            self.assertEqual(sum(many for kind in kinds.values() for role, many, _ in kind.asks if role == "rock"), 6)
            for said, cleared in (("a clearing with rocks and logs", False), ("a clearing with rocks and three barrels", True)):  # rocks lie among the bushes that the ground has, and barrels want room
                with mock.patch.object(Pretend, "bared") as bared:
                    self.planned(said, 12, 12, base="tford")
                self.assertEqual(any(call.args[2] for call in bared.call_args_list), cleared, said)

    def test_a_smithy_works_under_the_open_sky(self):
        """No tileset for outside has a building of that name, so "a smithy" was not understood"""
        green = pretend("tford", [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass"), repeat=4)], (), ("Trees", "Grass"), (), False)
        for words, many in (("a village with an inn and a smithy", 1), ("a village with two smithies", 2), ("a village with an inn", 0)):
            self.assertEqual([room.get("called") for room in rooms.Wish(words, green, 144).rooms].count("Smithy"), many, words)

    def test_a_well_stays_when_furniture_comes(self):
        """Its tile was changed for a plain one before the furniture came, and then a second well was built elsewhere"""
        looks = [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass"), repeat=4)]
        with mock.patch.dict(SETS, tspring=pretend("tspring", [*looks, (("Grass",) * 4, ("",) * 4, [])], [("Well", 16)], ("Trees", "Grass"), (), False)):
            plan, area, _ = self.planned("two large clearings and a well", 12, 12, base="tspring")
            tile, = {tuple(tile) for one in plan.standing(area) if one["name"] == "Well" for tile in one["covers"]}
            with mock.patch.object(plans.placed, "bare", return_value={}) as bare:
                plan.bared(area, plan.shaped, {tile, (0, 0)})
            self.assertEqual({*bare.call_args[0][1]}, {(0, 0)})

    def test_a_well_leaves_the_way_in_free(self):
        looks = [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass"), repeat=4)]
        with mock.patch.dict(SETS, tspring=pretend("tspring", [*looks, (("Grass",) * 4, ("",) * 4, [])], [("Well", 16)], ("Trees", "Grass"), (), False)):
            for plan_number in range(1, 5):
                plan, area, _ = self.planned(f"two large clearings and a well, plan {plan_number}", 12, 12, base="tspring")
                well = next(one for one in plan.standing(area) if one["name"] == "Well")
                self.assertFalse({tuple(tile) for tile in well["covers"]} & plan.shaped.way_in, plan_number)

    def test_who_comes_to_a_village_begins_at_its_way_in(self):
        """Its first room was told as "way in", and players stood in the middle of the area all the same: only a door counted"""
        with mock.patch.dict(SETS, tgrove=pretend("tgrove", [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass"), repeat=4)], (), ("Trees", "Grass"), (), False)), \
                mock.patch.object(walk.Walk, "look_out", lambda self, x, y, way=None: (x, y, 0.0, way)):
            plan, area, said = self.planned("two clearings", 12, 12, base="tgrove")
            self.assertRegex("\n".join(said), r"1 \(way in\): Way out in the")
            self.assertEqual(plan.shaped.way_in, plan.shaped.rooms[1])
            _, x, y, _, east, north = plan.entry(area)
        self.assertLess(min(x, y, 120 - x, 120 - y), 20)
        to = [sum(v) / len(plan.shaped.rooms[2]) * 10 + 5 for v in zip(*plan.shaped.rooms[2])]
        self.assertGreater(east * (to[0] - x) + north * (to[1] - y), 0)  # and look at what lies before them

    def test_rooms_from_words(self):
        plan, area, said = self.planned("a cave with five chambers, a small pool, a storage room, stairs down")
        told, goal = "\n".join(said), plan.shaped
        self.assertIn("6 rooms. Another one", told)
        self.assertRegex(told, r"\(way in\): Exit 1, 1 tile")
        self.assertRegex(told, r"\(leads on\): Stairs Down 1, 1 tile")
        self.assertRegex(told, r"Water: \d+ corners")
        self.assertIn("Every room can be reached on foot.", told)
        self.assertEqual(len(goal.rooms), 8)
        self.assertEqual(sorted(b["name"] for b in plan.standing(area)), ["Exit 1", "Stairs Down 1", "Storage Room 1"])
        self.assertEqual(sum(tuple(slot["tile"]) in goal.way_in for slot in land_doors(plan, area)), 1)  # and the door there hangs
        again, other = self.planned("a cave with five chambers, a small pool, a storage room, stairs down")[0], self.planned("a cave with five chambers, a small pool, a storage room, stairs down, plan 2")[0]
        self.assertEqual(again.shaped.corner, goal.corner)
        self.assertNotEqual(other.shaped.corner, goal.corner)

    def test_sizes_and_numbers(self):
        self.assertEqual([rooms.number_in(text) for text in ("five", "a few", "twenty five", "12", "rooms")], [5, 3, 25, 12, 1])
        plan, *_ = self.planned("a cave with six chambers, one large")
        sizes = sorted(len(tiles) for tiles in plan.shaped.rooms.values())
        self.assertGreater(sizes[-1], 1.5 * sizes[-2])
        with self.assertRaisesRegex(ValueError, "rooms don't fit into 4 x 4 tiles"):
            self.planned("a cave with twelve chambers", 4, 4)
        self.assertIn("Not understood", "\n".join(self.planned("a cave with four chambers and a zeppelin")[2]))

    def test_a_number_counts_for_its_own_word(self):
        said = (("three cottages around a well in the middle", "well"), ("two wells beside one house", "well"), ("a hall for twelve knights", "hall"), ("bedrooms for the two daughters", "bedrooms"), ("barracks for nine soldiers", "barracks"), ("five", ""))
        self.assertEqual([rooms.many(*those) for those in said], [1, 2, 1, 2, 1, 5])
        green = pretend("twell", [(corners, ("",) * 4, []) for corners in itertools.product(("Trees", "Grass"), repeat=4)], [("Well", 15)], ("Trees", "Grass"), (), False)
        self.assertEqual(len(rooms.Wish("three cottages around a well in the middle", green, 100).landmarks), 1)
        self.assertEqual([len(rooms.Wish(words, CAVE, 100).rooms) for words in ("a hall for twelve knights", "two halls for twelve knights")], [1, 2])

    def test_several_houses_are_not_the_same_one(self):
        green = pretend("tvill", [(corners, ("",) * 4, []) for corners in [*itertools.product(("Trees", "Grass"), repeat=4), *[("Grass",) * 4] * 3]], [("House 1", 15), ("House 2", 16), ("Old House", 17)], ("Trees", "Grass"), (), False)
        named = lambda words: [entry["path"][-1] for entry, _ in rooms.Wish(words, green, 200).landmarks]
        self.assertEqual((named("a village with three houses"), named("an old house")), (["House 1", "House 2", "House 1"], ["Old House"]))

    def test_a_door_that_does_not_hang_is_told(self):
        words = "a cave with four chambers, a storage room"
        self.assertRegex("\n".join(self.planned(words)[2]), r"Doors: in [1-9]\d* doorways(?!\. NOT)")
        with mock.patch.object(Pretend, "choice", side_effect=ValueError("no such door")):
            self.assertRegex("\n".join(self.planned(words)[2]), r"Doors: in 0 doorways\. NOT in \[\(")

    def test_every_room_can_be_reached_on_foot(self):
        check, some = tilesense.cut_off, range(1, 9)
        def lost(number):
            plan, area, _ = self.planned(f"a cave with four chambers, a pond, plan {number}", 8, 8)
            return check(tilesense.tiles_of(plan.drv.check.files()[f"{area}.are"], CAVE)[0], CAVE, 8, 8, plan.shaped.rooms)
        self.assertEqual([number for number in some if lost(number)], [])
        with mock.patch.object(tilesense, "cut_off", lambda *those: []):
            self.assertTrue(any(map(lost, some)))  # without that check some passages end at the water

    def test_a_room_nobody_can_reach_is_told(self):
        said = set()
        for number in range(1, 9):
            with mock.patch.object(tilesense, "cut_off", lambda *those: []):
                plan, area, _ = self.planned(f"a cave with four chambers, a pond, plan {number}", 8, 8)
            said.add(re.sub(r"\d+", "N", plan.on_foot(area, plan.shaped.rooms)))
        self.assertIn("NOBODY CAN WALK to room N. Look at it", said)
        self.assertIn("Every room can be reached on foot.", said)

    def test_a_passage_that_has_fallen_in_is_no_passage(self):
        looks = tuple(CAVE.shapes[land.shape([("wall", 0)] * 4, ("corridor", "", "corridor", ""))])
        self.assertIn(FALLEN, {number for number, _ in looks})
        self.assertNotIn(FALLEN, {number for number, _ in tilesense.open_ones(CAVE, looks)})
        self.assertEqual((tilesense.parted(MAPS[f"tcave_{FALLEN}"]), len(tilesense.parted(MAPS[f"tcave_{looks[0][0]}"]))), ([8, 8], 1))
        found = 0
        for number in range(1, 6):
            plan, area, _ = self.planned(f"a cave with six chambers, plan {number}")
            found += len(plan.shaped.passages)
            self.assertFalse(any(FALLEN in numbers for numbers in plan.shaped.passages.values()))
            self.assertNotIn(FALLEN, {int(tile["Tile_ID"]) for tile in plan.drv.check.fields(f"{area}.are", "Tile_List")})
        self.assertTrue(found)

    def test_rock_is_painted_last(self):
        """The toolset keeps the last spot of floor, so the rock can only take its place once there is other floor"""
        goal = self.planned("a cave with four chambers")[0]
        start = goal.land("test")
        start.corner = {spot: ("floor" if spot == (5, 5) else "wall", 0) for spot in start.corner}
        start.was = dict(start.corner), {}
        start.edge = {}
        start.corner = dict(goal.shaped.corner) | {(5, 5): ("wall", 0)}
        brushes = [brush for brush, button, _ in start.clicks() if button == "left"]
        self.assertEqual((brushes[-1], "floor" in brushes[:-1]), ("wall", True))

    def test_a_ledge_has_a_slope_that_can_be_walked_up(self):
        ramps = {number for number, look in SLOPES.items() if look == "ramp"}
        self.assertEqual(({n for n in SLOPES if tilesense.climbs(DEEP, n)}, tilesense.matching(DEEP, SLOPES, "ramp")), (ramps, ramps))
        plan, area, said = self.planned("the underdark with three caverns, two ledges", 16, 16, base="tdeep")
        goal, told = plan.shaped, "\n".join(said)
        found = re.findall(r"A ledge 5 m up around x (\d+), y (\d+)\. The slope to walk up is tile \((\d+), (\d+)\), from the (?:north|east|south|west)", told)
        self.assertEqual(len(found), 2)
        self.assertIn("Every room can be reached on foot.", told)
        tiles, spots = tilesense.tiles_of(plan.drv.check.files()[f"{area}.are"], DEEP)[0], []
        for x, y, *slope in ([int(v) for v in one] for one in found):
            self.assertTrue(goal.passages[tuple(slope)] <= ramps)
            spots.append((x, y))
        self.assertEqual({goal.corner[round(x / 10), round(y / 10)] for x, y in spots}, {("floor", 1)})
        walked = tilesense.Ground(tiles, DEEP, 16, 16)
        self.assertEqual(len({walked.at(*spot) for spot in spots} | {walked.at(*(10 * v + 5 for v in sorted(goal.rooms[1])[0]))}), 1)  # one comes up there from the first cavern
        for words in ("the underdark with three caverns, flat", "the underdark with three caverns, no ledges"):
            told = "\n".join(self.planned(words, 12, 12, base="tdeep")[2])
            self.assertEqual((re.findall("ledge|Not understood", told)), [])
        self.assertIn("A ledge", "\n".join(self.planned("the underdark with three caverns", 12, 12, base="tdeep")[2]))  # such areas have them unless it was said
        self.assertIn("No room for: a ledge, this tileset has no slope to walk up", "\n".join(self.planned("a cave with four chambers, a ledge")[2]))

    def on_foot(self, plan, area):
        """(the corners of the hills, whether one gets onto each spot of them from the largest part of the land)"""
        land, base = plan.land(area), plan.tileset(area)
        top = {spot for spot, (_, high) in land.corner.items() if high}
        walked = tilesense.Ground(tilesense.tiles_of(plan.drv.check.files()[f"{area}.are"], base)[0], base, *land.size)
        above = lambda x, y: all((x + a, y + b) in top for a in (0, 1) for b in (0, 1))
        return top, {walked.part[spot] for spot in walked.part if above(spot[0] // 10, spot[1] // 10)} == {walked.sizes.index(max(walked.sizes))}

    def test_a_hill_is_climbed_and_the_tower_stands_on_it(self):
        """"A tower on a hill" was a tower on flat ground: the clearings were too small for a hill, and in most countries only a road leads up"""
        for base in ("tdown", "troad"):
            for words, size, hills in (("a hill", 8, 1), ("a hill", 12, 1), ("a hill, a tower", 12, 1), ("a hill, a tower at its foot", 12, 1), ("two hills", 16, 2)):
                with self.subTest(base=base, words=words, size=size):
                    plan, area, said = self.planned(words, size, size, base=base)
                    told, (top, reached) = "\n".join(said), self.on_foot(plan, area)
                    self.assertEqual((told.count("The slope to walk up"), "No room for" in told, reached), (hills, False, True))
                    houses = [tuple(tile) for one in plan.standing(area) for tile in one["covers"]]
                    self.assertEqual(len(houses), "tower" in words)
                    self.assertEqual({(x + a, y + b) in top for x, y in houses for a in (0, 1) for b in (0, 1)}, {"foot" not in words} if houses else set())

    def test_a_house_that_comes_after_the_plan_stands_on_the_hill_as_well(self):
        import hamlet
        for base in ("tdown", "troad"):
            for words, up in (("a hill, a watchtower", True), ("a hill, a village, a watchtower at its foot", False), ("a wood, a watchtower", False)):  # nobody speaks of a hill there
                with self.subTest(base=base, words=words):
                    plan, area, _ = self.planned("a hill, a house", 12, 12, base=base)  # it has no house
                    self.assertEqual(plan.standing(area), [])
                    with mock.patch.object(hamlet, "beside_bridges", lambda *those: ["elsewhere"]):
                        told = "\n".join(hamlet.built(plan, area, words))
                    top, reached = self.on_foot(plan, area)
                    houses = [tuple(tile) for one in plan.standing(area) for tile in one["covers"]]
                    self.assertEqual((len(houses), "elsewhere" in told, reached), (int(up), not up, True))
                    self.assertTrue(all((x + a, y + b) in top for x, y in houses for a in (0, 1) for b in (0, 1)))

    def test_a_height_nobody_can_climb_is_told_with_its_cure(self):
        plan = Pretend()
        area = plan.new_area("Test", "tdeep", 8, 8)
        plan.shape(area, [{"do": "paint", "what": "Floor", "box": [0, 0, 8, 8]}, {"do": "raise", "box": [3, 3, 5, 5]}])
        sides = [(3, 2), (4, 2), (3, 5), (4, 5), (2, 3), (2, 4), (5, 3), (5, 4)]
        looks = lambda: [SLOPES[plan.land(area).looks[spot][0]] for spot in sides]
        remarks = lambda: "\n".join(what for _, what in tilesense.review(plan.drv.check.files()[f"{area}.are"], DEEP)[0] if "Nobody can walk" in what)
        with mock.patch.object(tilesense, "matching", lambda tileset, numbers, what: {n for n in numbers if SLOPES.get(n) == what}):
            plan.shape(area, [{"do": "look", "what": "cliff", "tiles": [list(spot) for spot in sides]}])
        self.assertEqual(set(looks()), {"cliff"})
        self.assertRegex(remarks(), r"^Nobody can walk to the \d+ m2 around tile \([34], [34]\)\. .* Do \"look\" with \"ramp\" on tile \(\d, \d\)")
        tile = [int(v) for v in re.findall(r"on tile \((\d), (\d)\)", remarks())[0]]
        plan.shape(area, [{"do": "look", "what": "ramp", "tiles": [tile]}])
        self.assertEqual((looks().count("ramp"), looks()[sides.index(tuple(tile))], remarks()), (1, "ramp", ""))

    # ---- light and sounds ---------------------------------------------------------------------------------------
    def test_inside_the_fog_stays_dark(self):
        color = lambda words, outside=False: moods.mood(words, outside).fields["MoonFogColor" if not outside else "SunFogColor"]
        bright = lambda value: max(int(value) >> shift & 255 for shift in (0, 8, 16))
        self.assertEqual([bright(color(words)) for words in ("blue mist", "purple fog", "mist", "thick green fog", "thin blue haze", "black fog")], [52, 52, 52, 75, 40, 12])
        self.assertGreater(bright(color("blue mist", True)), 150)

    def test_a_place_sounds_like_what_it_is(self):
        sounds = lambda words, place="": moods.mood(words, False, place=place).sounds
        self.assertEqual(sounds("dark"), {})  # an area that is there keeps what it has
        self.assertEqual({k: v for k, v in sounds("dark", "mine, dark, torch light").items() if k in ("AmbientSndDay", "MusicDay")}, {"AmbientSndDay": 63, "MusicDay": 9})
        self.assertEqual(sounds("dark, silent", "mine")["AmbientSndDay"], 0)  # what was said counts more
        self.assertEqual((insides.usual("tin01", "a tavern, cozy")[:6], insides.usual("tdm01"), insides.usual("ttr01")), ("tavern", insides.CAVE[0][4], ""))
        plan = Pretend()
        area, said = plan.begin("The Bent Nail Inn", "tin01", 9, 9, "a cave with three chambers", "bright")
        self.assertEqual(int(plan.drv.check.fields(f"{area}.git", "AreaProperties")["MusicNight"]), 23)
        area, said = plan.begin("Old Hole", "tdm01", 9, 9, "a cave with three chambers")  # nothing said of its mood
        self.assertRegex("\n".join(said), "Mood: .*background sound")

    def test_a_mood_from_words(self):
        dark = moods.mood("dark, blue mist, dripping water", False)
        self.assertEqual((dark.scheme, dark.chosen, dark.lights, dark.unknown), (14, 14, None, []))
        self.assertEqual((dark.fields["MoonFogAmount"], dark.sounds["AmbientSndDay"]), (14, 62))
        self.assertEqual(dark.fields["SunFogAmount"], 0)  # there is no sun in a cave
        glow = moods.mood("dark, glowing mushrooms", False)
        self.assertEqual((glow.chosen, glow.lights), (14, moods.lights("aqua")))
        storm = moods.mood("heavy rain, wind, night", True)
        self.assertEqual([storm.fields[name] for name in ("ChanceRain", "WindPower", "IsNight", "DayNightCycle")], [100, 2, 1, 0])
        self.assertEqual(moods.mood("dark, with a zeppelin", False).unknown, ["zeppelin"])
        self.assertEqual(moods.lights("none"), ([0], [0], [0]))
        with self.assertRaisesRegex(ValueError, "No mood is known for 'zeppelin'"):
            moods.mood("zeppelin", False)
        with self.assertRaisesRegex(ValueError, "No light is known"):
            moods.lights("zeppelin")

    def test_settings_by_their_label(self):
        self.assertEqual([moods.control(name, value) for name, value in (("Moon - Fog Amount", 20), ("Moon - Fog Color", "#102030"), ("Fog Clip Distance", 60), ("Weather Vane", 1))],
                         [("eMoonFogAmount", "20"), ("pMoonFogColor", "#102030"), ("eFogClipDistance", "60"), None])

    def test_each_room_has_a_bright_spot(self):
        small, large = {(x, y) for x in range(3) for y in range(2)}, {(x, y) for x in range(4, 12) for y in range(8)}
        out = moods.deal(([1], [2], [3]), {(x, y) for x in range(12) for y in range(8)}, "seed", [small, large])
        self.assertEqual({tile for tile in out if tile[0] < 4}, small)
        self.assertEqual(len(out), len(small) + 3 * 9)  # three places in a large one
        self.assertTrue(set(out) <= small | large)
        self.assertEqual(moods.deal(([0], [0], [3]), small, "seed", [small]), {})
        first, second = (moods.scatter(14, sorted(large), seed) for seed in ("a", "b"))
        self.assertNotEqual(first, second)
        self.assertEqual({v for lights in first.values() for v in lights}, {0, 14})

    def test_few_rectangles_give_each_tile_its_light(self):
        """They lie on one another in the order in which they are drawn, and none cuts through a building"""
        deal = random.Random(5)
        for _ in range(60):
            wide, high = deal.randint(2, 9), deal.randint(2, 9)
            tiles = [(x, y) for x in range(wide) for y in range(high)]
            lit = {tile: deal.choice([(0,) * 4, (1, 0, 0, 0), (2, 1, 0, 0)]) for tile in tiles}
            x, y = deal.randrange(wide - 1), deal.randrange(high - 1)
            house = [(x + a, y + b) for a in (0, 1) for b in (0, 1)]
            lit |= dict.fromkeys(house, lit[house[0]])
            made = dict.fromkeys(tiles, (9,) * 4)
            for x1, y1, x2, y2, light in moods.blocks(lit, made, moods.links([house])):
                inside = [tile for tile in house if x1 <= tile[0] <= x2 and y1 <= tile[1] <= y2]
                self.assertTrue(len(inside) in (0, 4) or (x1, y1) == (x2, y2))
                made |= {(a, b): light for a in range(x1, x2 + 1) for b in range(y1, y2 + 1)}
            self.assertEqual(made, lit)

    def test_a_house_is_lit_as_one(self):
        plan, area, _ = self.planned("a cave with four chambers")
        with mock.patch.object(plan, "boxes", lambda area: [[(0, 0), (1, 0), (0, 1), (1, 1)]]):
            self.assertEqual(plan.whole("test", {(0, 0): 5, (1, 0): 5, (0, 1): 7, (4, 4): 3}), {**dict.fromkeys([(0, 0), (1, 0), (0, 1), (1, 1)], 5), (4, 4): 3})

    def test_the_mood_is_in_the_area(self):
        plan, area, said = self.planned("a cave with four chambers", mood="dark, thick green fog, glowing mushrooms, cave")
        are = plan.drv.check.fields(f"{area}.are")
        self.assertEqual((int(are["LightingScheme"]), int(are["MoonFogAmount"]), round(float(are["FogClipDist"]))), (14, 25, 30))
        self.assertEqual(int(plan.drv.check.fields(f"{area}.git", "AreaProperties")["MusicDay"]), 9)
        lit = moods.lights("aqua")
        self.assertTrue(any(int(tile["Tile_MainLight1"]) in lit[0] for tile in are["Tile_List"]))
        self.assertIn("green fog, amount 25", "\n".join(said))

    # ---- behind doors ------------------------------------------------------------------------------------------
    def test_what_lies_behind_a_door(self):
        inside = lambda name, outside=None: [one[0] for one in insides.choices(name, outside)]
        self.assertEqual([inside(name)[:1] for name in ("Mine Entrance", "Mausoleum", "Sewer Entrance", "Village Inn", "Drow Building", "Beholder Entrance", "Underdark")],
                         [["tdm01"], ["tdc01"], ["tds01"], ["tin01"], ["tid01"], ["tib01"], ["ttu01"]])
        self.assertEqual(inside("Odd Stone"), [])
        self.assertEqual(insides.door("Mausoleum", CAVE), "nw_door_stone")
        self.assertEqual(insides.below("Crypt of the Kings", CAVE, "Stairs Down 1")[0][0], "tdc01")
        self.assertEqual(insides.below("Deeper Still", CAVE, "Stairs Down 1"), [])
        self.assertIn("stairs up", insides.level("Stairs Down 1", CAVE, 10, 10, "the old cave")[3])

    def village(self):
        plan = Pretend()
        plan.new_area("Village", "tmead", 8, 8)
        plan.place("village", [{"what": "Cave", "x": 2, "y": 2}, {"what": "House", "x": 5, "y": 2}, {"what": "House", "x": 5, "y": 5}, {"what": "Odd Stone", "x": 1, "y": 6}])
        self.assertEqual(plan.notes, [])
        return plan

    def test_a_cave_behind_its_mouth_and_a_level_below(self):
        plan = self.village()
        new, said = plan.begin("Old Cave", inside_of="village > Cave", rooms="a cave with four chambers, stairs down")
        self.assertEqual(new, "oldcave")
        self.assertRegex(said[0], r"^OK, made and saved: oldcave \(Old Cave\), Tcave, 10 x 10 tiles, lies behind Cave of village\. The door village_to_oldcave leads in, and oldcave_to_village at \([\d.]+, [\d.]+\) m leads out\.$")
        self.assertFalse(any(line.startswith("Doors came along") for line in said))
        new, _ = plan.begin("Deep Cave", inside_of="oldcave > Stairs Down")
        self.assertEqual(new, "deepcave")
        links, wrong = gameplay.transitions(plan.drv.check.files())
        self.assertEqual(sorted((link["from_area"], link["to_area"]) for link in links), [("deepcave", "oldcave"), ("oldcave", "deepcave"), ("oldcave", "village"), ("village", "oldcave")])
        self.assertFalse(wrong)

    def test_the_level_below_is_as_large_as_its_rooms_need(self):
        plan = self.village()
        plan.begin("Old Cave", inside_of="village > Cave", rooms="a cave with four chambers, stairs down")
        below, _ = plan.begin("Deep Cave", inside_of="oldcave > Stairs Down", rooms="a cave with nine chambers")
        self.assertGreaterEqual(len(plan.indoors(below)), 9)
        with mock.patch.object(plan, "tried"), mock.patch.object(plan, "roomy", side_effect=AssertionError("measured for nothing")):  # where they fit it stays as large as such a place is
            plan.begin("Deeper Cave", inside_of="deepcave > Stairs Down", rooms="a cave with two chambers") if any("Stairs Down" in one["name"] for one in plan.standing(below)) else plan.begin(
                "Other Cave", inside_of="village > House at 5, 2", rooms="a cellar with one room")

    def test_a_house_with_too_many_rooms_is_built_with_fewer(self):
        """A new area went without what had no room. Behind a door the same rooms were refused, and everybody who belongs into the house stood nowhere"""
        plan, many = self.village(), "a hall, a kitchen, a cellar, a library, a prison, a bath, a treasury, a smithy, a chapel, an armory, a bedroom, a storeroom"
        home, told = plan.begin("Home", inside_of="village > House at 5, 2", rooms=many, width=5, height=5)
        self.assertEqual((home, plan.land(home).size), ("home", (5, 5)))
        self.assertIn("Left out, for no plan had room for it: ", "\n".join(told))
        self.assertGreater(len(plan.indoors(home)), 1)  # as many as there is room for, and not the first one alone
        real, none = plan.tried, ValueError("No plan worked out in 8 x 8 tiles")

        def tried(name, tileset, width, height, steps):
            if "bath" in steps[0]["what"]:
                raise none
            return real(name, tileset, width, height, steps)

        with mock.patch.object(plan, "tried", tried), mock.patch.object(plan, "roomy", side_effect=none):  # there is no size for all of it
            other, told = plan.begin("Other Home", inside_of="village > House at 5, 5", rooms="a hall, a bath, a kitchen")
        self.assertIn("Left out, for no plan had room for it: a bath. ", "\n".join(told))
        self.assertEqual(gameplay.transitions(plan.drv.check.files())[1], [])

    def test_behind_a_door_is_no_meadow(self):
        plan = self.village()
        new, told = plan.begin("Home", inside_of="village > House at 5, 2", tileset="tmead", rooms="a living room with a spiral staircase")
        self.assertTrue(plan.tileset(new).interior, told)
        self.assertIn("tmead is a tileset for outside", "\n".join([*told, *plan.notes]))

    def test_which_door_is_meant(self):
        plan = self.village()
        with self.assertRaisesRegex(ValueError, "village has several: House at 5, 2; House at 5, 5. Say which"):
            plan.begin("Home", inside_of="village > House")
        self.assertEqual((plan.doorway("village > any house")[2]["tile"], plan.notes[-1]), ([5, 2], "Of the houses that are free it is House at 5, 2"))
        plan.begin("Home", inside_of="village > House at 5, 2")
        self.assertEqual(plan.doorway("village > any house")[2]["tile"], [5, 5])  # that one is still free
        plan.begin("Second Home", inside_of="village > House")  # the other one is free, so that one is meant
        with self.assertRaisesRegex(ValueError, "each leads somewhere already: House at 5, 2 to home; House at 5, 5 to secondhome"):
            plan.begin("Third Home", inside_of="village > House")
        with self.assertRaisesRegex(ValueError, "The door village_to_home of village leads to home already"):
            plan.begin("Third Home", inside_of="village > village_to_home")
        with self.assertRaisesRegex(ValueError, "What is behind 'Odd Stone'"):
            plan.begin("Riddle", inside_of="village > Odd Stone")
        for where, why in (("village", "AREA > BUILDING"), ("village > Castle", "has no building or door 'Castle'")):
            with self.assertRaisesRegex(ValueError, why):
                plan.begin("Riddle", inside_of=where)
        self.assertEqual(sorted(plan.drv.areas()), ["home", "secondhome", "village"])  # nothing else was made on the way
        riddle, _ = plan.begin("Riddle", "tcave", 6, 6, "two chambers", "", "village > Odd Stone")
        self.assertEqual(plan.drv.check.fields(f"{riddle}.are", "Width"), 6)

    def test_a_door_that_leads_nowhere_is_free(self):
        """The exit of a desert is marked as a way in the game's own blueprint. It "leads to None already", and nothing could be built behind it"""
        plan = self.village()
        plan.place("village", [{"kind": "door", "what": "nw_door_stone", "x": 25, "y": 20}])
        root, kind = plans.load_gff(plan.drv.check.kept["village.git"])
        root["Door List"][0]["LinkedToFlags"] = gff.Byte(1)
        plan.kept("village.git", root, kind)
        self.assertEqual(plan.begin("Den", inside_of="village > Cave")[0], "den")

    def test_an_inn_behind_the_door_of_a_house_is_an_inn(self):
        """There was no inn in the desert. The one that lay behind a turf house got an infirmary and a laboratory, for its tileset has them"""
        plan = self.village()
        those = lambda name, called, tileset="", rooms="": [one[3] for one in housing.behind(plan, name, "village", called, tileset, rooms, "")[0]]
        inn, house = those("Rusty Inn", "inn"), those("Home of Bram", "House")
        self.assertNotEqual(inn, house)
        self.assertEqual([those("Rusty Inn", "House"), those("Inn", "Turf House"), those("Inn", "House", "tin01")], [inn] * 3)
        self.assertEqual(those("Rusty Inn", "Cave"), those("Den", "Cave"))  # what the door is counts there

    def test_a_door_by_its_tag(self):
        plan = self.village()
        plan.place("village", [{"kind": "door", "what": "nw_door_stone", "x": 25, "y": 20}])
        door = plan.drv.check.fields("village.git", "Door List")[0]
        self.assertEqual(plan.doorway("village > DOOR")[1:2] + (plan.doorway("village > DOOR")[2]["door"],), ("Cave", str(door["Tag"])))

    def test_what_nobody_named_comes_by_itself(self):
        area, said = Pretend().begin("Plain", "tcave", 4, 4)
        self.assertEqual((area, said), ("plain", ["Made and saved: plain (Plain), Tcave, 4 x 4 tiles"]))
        for name, side in (("Nowhere", 12), ("Little Nowhere", 8), ("The Vast Nowhere", 24)):
            plan = Pretend()
            area, said = plan.begin(name, "tcave")
            self.assertEqual(plan.land(area).size, (side, side))
            self.assertIn("Nobody named its size", said[1])
        with mock.patch.dict(SETS, ttr01=MEADOW):  # it was refused before: a kind of place that nobody knows becomes the nearest one, and that is said
            self.assertRegex("\n".join(Pretend().begin("Nowhere")[1]), "'Nowhere' is, so it became the nearest one that is known: open country")

    def test_rooms_get_the_space_they_need(self):
        sizes = [Pretend().roomy("X", "tcave", words) for words in ("two chambers", "five chambers", "a large chamber, nine chambers")]
        self.assertEqual(sizes, sorted(sizes))
        self.assertLess(sizes[0], sizes[-1])
        with mock.patch.object(Pretend, "tried", mock.Mock(side_effect=ValueError("No plan worked out"))), self.assertRaisesRegex(ValueError, "No plan worked out"):
            Pretend().roomy("X", "tcave", "a labyrinth without end")

    def test_a_place_under_a_roof_gets_no_clearing(self):
        """Many wishes in one sentence need open ground, but only outside. The list of insides knows those of the game, and a hak brings its own"""
        seen, many = [], "four chambers, one of them is a library, an altar in the last chamber, and a chest"
        with mock.patch.object(Pretend, "tried", lambda self, name, file, wide, deep, steps: seen.append((wide, deep, steps[0]["what"]))):
            self.assertEqual(housing.left_open(Pretend(), "Old Keep", "tcave", 0, 0, many, "")[1:4], (12, 12, many))
            self.assertEqual(seen, [(12, 12, many)])
            self.assertIn("a large clearing", housing.left_open(Pretend(), "Old Keep", "tmead", 0, 0, many, "")[3])
            self.assertEqual(len(seen), 1)
        with mock.patch.object(Pretend, "tried", mock.Mock(side_effect=ValueError("no room"))), mock.patch.object(Pretend, "roomy", lambda *_: 20):
            self.assertEqual(housing.left_open(Pretend(), "Old Keep", "tcave", 0, 0, many, "")[1:3], (20, 20))

    def test_a_second_area_leaves_the_start_alone(self):
        plan = Pretend()
        plan.begin("One", "tcave", 4, 4)
        self.assertEqual(plan.begin("Two", "tcave", 4, 4)[1], ["Made and saved: two (Two), Tcave, 4 x 4 tiles"])

    def test_words_tell_the_tileset(self):
        for name, rooms, mood, file in (
                ("Castle Dining Hall", "a large hall with a long table", "grand", "tic01"), ("Dining Hall", "", "", "tic01"), ("King's Hall", "", "", "tic01"), ("ThroneRoom", "", "", "tic01"),
                ("Village Inn", "", "", "tin01"), ("The Inn of the Last Hope", "", "", "tin01"), ("Area 1", "two bedrooms, a kitchen", "", "tin01"), ("Temple of Light", "", "", "tin01"),
                ("Outside the Temple", "a meadow, a lake, a house", "", "ttr01"), ("Outside the Mill", "a snowy forest", "", "tts01"),  # "temple" made a hall of it
                ("Forest Cave", "", "", "tdm01"), ("old_mine", "", "", "tdm01"), ("City Sewers", "", "", "tds01"), ("Beholder Lair", "", "", "tib01"), ("Underdark", "", "", "ttu01"),
                ("Dark Woods", "", "", "ttf01"), ("ForestLake", "a lake with a bridge", "", "ttr01"), ("Road to the Crypt", "", "", "ttr01"), ("Harbor", "", "", "tcn01"), ("Snowy Pass", "", "", "tts01"),
                ("Millbrook", "", "a sunny village", "ttr01"), ("Millbrook", "", "the inside of a village house", "tin01"), ("A forest with a cave", "", "", "ttf01"), ("Oasis", "", "", "ttd01")):
            self.assertEqual(insides.fitting(name, rooms, mood)[0], file, name)
        self.assertIsNone(insides.fitting("Millbrook"))
        self.assertIn("throne room", insides.fitting("Throne Room")[3])
        self.assertTrue(insides.roofed("tic01") and insides.roofed("TNI02") and not insides.roofed("ttr01"))
        with mock.patch.dict(SETS, ttr01=MEADOW):  # nothing was asked for in it, so it isn't taken for a cave
            self.assertRegex("\n".join(Pretend().begin("Millbrook")[1]), "nearest one that is known: open country")

    def test_a_snowman_is_no_winter_land(self):
        """ "There is a snowman" made an area of that name"""
        for words, sky in (("a snowman", False), ("two snow men", False), ("a snowball", False), ("a snowy pass", True), ("snow", True), ("a snowfield", True)):
            self.assertEqual(bool(insides.SKY.search(words)), sky, words)

    def test_another_word_for_a_place_is_that_place(self):
        """A gym, a hallway and a prison cell were twelve by twelve tiles of open country"""
        self.assertEqual([insides.plainer(words) for words in ("a gym", "Old Gym", "a small gym with a bench", "a wood", "a wood carving", "a cellar with a secret passage", "a hut", "a cell phone", "a hotel", "an igloo", "a mansion", "an old villa")],
                         [("a training hall", "gym"), ("Old training hall", "Gym"), ("a small training hall with a bench", "gym"), ("a forest", "wood"), ("a wood carving", ""), ("a cellar with a secret passage", ""), ("a hut", ""), ("a cell phone", ""), ("an inn", "hotel"), ("a hut", "igloo"), ("a manor", "mansion"), ("an old manor", "villa")])
        kinds = {known: insides.fitting(known) for known, *_ in insides.SAME_AS}
        self.assertFalse([known for known, found in kinds.items() if not found])  # each of them is known, or it would be no help
        self.assertFalse([known for known in kinds if insides.plainer(f"a {known}")[1]])  # and is no other word for a third one

    def test_a_kind_of_place_that_nobody_knows_becomes_the_nearest_one(self):
        """It was refused, and with it all that was to stand in it"""
        for name, rooms, heard, file, became in (("Frobnicary", "a frobnicary", "A frobnicary with two tables", "ttr01", "open country"), ("Old Tavren", "", "", "tin01", "tavern"), ("Frobnicary", "", "A frobnicary in the jungle. Inside a cave", "ttz01", "jungle"),
                                                 ("Frobnicary", "", "A frobnicary. One table. Far away lies a castle", "ttr01", "open country"), ("LibaryOfOld", "", "", "tic01", "library")):
            found, what = insides.nearest(name, rooms, "", heard)
            self.assertEqual((found[0], what), (file, became), name)
        with mock.patch.dict(SETS, ttr01=MEADOW):
            work = Pretend()
            work.heard = "A frobnicary with two tables"
            told = "\n".join(housing.begun(work, "Frobnicary", "", 0, 0, "", "")[-1])
        self.assertIn("'Frobnicary' is, so it became the nearest one that is known: open country", told)
        self.assertIn("make it anew", told)

    def test_what_has_no_room_is_left_out_and_named(self):
        """One hall too many, and the whole place was refused"""
        asked = []

        def tried(name, tileset, width, height, steps):
            asked.append(steps[0]["what"])
            if "arena" in steps[0]["what"]:
                raise ValueError("No plan worked out for 8 x 8 tiles")

        work = mock.Mock(tried=tried)
        rooms_, told = housing.shorter(work, "Pit", "tdm01", 8, 8, "a cave, a huge arena, a tunnel")
        self.assertEqual((rooms_, asked[0]), ("a cave, a tunnel", "a cave, a huge arena, a tunnel"))
        self.assertEqual(told, ["Left out, for no plan had room for it: a huge arena. Tell the user, or put it into an area of its own"])
        self.assertEqual(housing.shorter(work, "Pit", "tdm01", 8, 8, "a cave, a tunnel"), ("a cave, a tunnel", []))
        ten = [f"a cave {n}" for n in range(10)]

        def fits(name, tileset, width, height, steps):
            if (many := steps[0]["what"].count("cave")) > 3:
                raise ValueError(f"{many} rooms don't fit into 4 x 4 tiles, only about 4 do")

        self.assertEqual(housing.shorter(mock.Mock(tried=fits), "Pit", "tdm01", 4, 4, ", ".join(ten))[0], ", ".join(ten[:3]))  # it says itself how many there is room for
        with self.assertRaisesRegex(ValueError, "No plan worked out"):  # nothing at all fits: that is no place
            housing.shorter(work, "Pit", "tdm01", 8, 8, "a huge arena")
        work.tried = mock.Mock(side_effect=ValueError("There is no such tileset"))  # another fault is told when the place is made
        self.assertEqual(housing.shorter(work, "Pit", "tdm01", 8, 8, "a cave, a huge arena"), ("a cave, a huge arena", []))
        self.assertEqual(work.tried.call_count, 1)

    def test_houses_and_works_are_the_right_kind_of_place(self):
        """A post office became a street, and an excavation the inside of a mine"""
        for name, roof in (("Post Office", True), ("Town Hall", True), ("Sawmill", True), ("Clinic", True), ("Royal Baths", True), ("Counting House", True), ("Lumber Camp", False), ("Excavation", False), ("Checkpoint", False), ("Salt Works", False), ("North Gate", False)):
            self.assertEqual(insides.roofed(insides.fitting(name)[0]), roof, name)

    def test_one_building_is_its_inside_and_several_stand_outside(self):
        """"A harbor tavern with a bar" became a harbor quarter with forty doors, and "three cottages around a well" the inside of one"""
        for rooms, file in (("a harbor village by the sea with a smithy", "ttr01"), ("a fishing village with a harbor", "ttr01"), ("a harbor town with a smithy", "tcn01"), ("a harbor tavern with a bar", "tin01"), ("a village church", "tic01"), ("a snowy forest cabin with a stove", "tin01"), ("a dock warehouse with crates", "tin01"), ("a smithy, a living room, a bedroom", "tin01"),
                            ("a tavern and its cellar", "tin01"), ("a captain's cabin, two cabins, a galley", "tin01"), ("a cave with three chambers, a lake", "tdm01"), ("a church with two towers", "tic01"), ("a camp in a cave", "tdm01"),
                            ("a harbor with a tavern", "tcn01"), ("a market square with an inn", "tcn01"), ("a village market place", "ttr01"), ("a village inn, a smithy and a well", "ttr01"), ("three cottages around a well", "ttr01"),
                            ("a mill, a barn, fields", "ttr01"), ("a forest hut, a well, a camp", "ttf01"), ("a farm with a barn and a mill", "ttr01"), ("a haunted house, a graveyard", "ttr01"), ("a house in the woods", "ttf01"),
                            ("the street before the tavern", "tcn01"), ("a tavern outside", "ttr01"), ("a hut and a well", "ttr01"), ("a tavern with a bar, a fireplace and a well", "tin01"), ("three cottages, inside", "tin01")):
            self.assertEqual(insides.fitting("The Rusty Anchor", rooms)[0], file, rooms)
        self.assertEqual(insides.fitting("Old Keep", "a mill, a barn")[0], "tic01")  # what its name says comes first
        inn = "a tavern with a large taproom, a kitchen, a storeroom and two guest rooms"
        for name, file, door in (("The Drowned Bell", "tin01", "nw_door_normal"), ("The Drowsy Cat", "tin01", "nw_door_normal"), ("The Slumbering Giant", "tin01", "nw_door_normal"), ("Drow Outpost", "tid01", "nw_door_jeweled"), ("The Slums", "tin01", "nw_door_weak")):
            self.assertEqual((insides.fitting(name, inn)[0], insides.door(name)), (file, door), name)  # the drowned were taken for drow, and got a hall of theirs with purple light

    def test_what_it_lies_in_is_what_it_is_made_of(self):
        """A brewery in the mines had the walls of a tavern, and rivers of lava flowed nowhere"""
        for name, rooms, file in (("Dwarven Brewery", "a dwarven brewery in the mines, a tasting room", "tdm01"), ("Hideout", "a hideout in the sewers, a treasury", "tds01"), ("Brewery", "a brewery, a tasting room", "tin01"), ("Brewery", "", "tin01"),
                                  ("Dragon Lair", "a hall with rivers of lava and an island in the middle", "tde01"), ("Tavern", "a tavern, a cellar in the back", "tin01")):
            self.assertEqual(insides.fitting(name, rooms)[0], file, (name, rooms))
        self.assertIn("a large brewery", insides.fitting("Brewery")[3])  # nobody said which rooms

    def test_what_a_place_is_stands_last(self):
        for name, words, file in (("Smugglers Cave", "a smugglers' cave with a hidden store", "tdm01"), ("Cottage", "a haunted lighthouse keeper's cottage", "tin01"), ("Thieves Den", "a thieves' den under the tavern", "tdm01"),
                                  ("Drow House", "", "tid01"), ("Chapel of Rest", "", "tdc01"), ("Mage Guild", "", "tic01")):
            self.assertEqual(insides.fitting(name, words)[0], file, name)
        self.assertIn("a smithy", insides.fitting("Blacksmith's House")[3])

    def test_rooms_are_not_built_on_a_meadow(self):
        """A small model gives "Rural" for a cottage with a kitchen, and a clearing is no parlour"""
        for name in ("Keeper's Cottage", "Old Farm", "Hill"):
            self.assertTrue(insides.roofed(insides.under_roof(name, "a kitchen and a bedroom")), name)
        for rooms, inside in (("a clearing, a pond", False), ("a camp by the river", False), ("a kitchen", True), ("two bedrooms", True)):
            self.assertEqual(bool(insides.INDOORS.search(rooms)), inside, rooms)

    def test_an_entrance_leads_into_something(self):
        import rooms
        said = lambda words: [(room["size"], room["said"]) for room in rooms.Wish(words, CAVE, 200).rooms]
        self.assertEqual(said("a large cavern entrance with a narrow passage leading deeper into the cave"), [("large", "large cavern chamber")])
        self.assertEqual([size for size, _ in said("a wide cavern entrance leading to three chambers")], ["large", None, None, None])

    def test_a_shop_in_a_list_of_rooms_is_one_of_them(self):
        """The first words may name the whole building or its first room. A shop, a smithy and a tavern had lost the room they are named after"""
        import rooms
        named = lambda words: [room["called"] or room["said"] for room in rooms.Wish(words, CAVE, 200).rooms]
        for words, those in (("a shop, a kitchen, a bedroom", "Shop Kitchen Bedroom"), ("a shop and a bedroom", "Shop Bedroom"), ("a tavern with a kitchen and two bedrooms", "Tavern Kitchen Bedroom Bedroom"),
                             ("the inside of an inn with two bedrooms", "Tavern Bedroom Bedroom"), ("an inn, a taproom, a bedroom", "Taproom Bedroom"), ("a temple and a crypt", "Temple Crypt"), ("a prison, a guard room, five cells", "Guard room" + " five cell" * 5),
                             ("a guild under the tavern, a library, a bedroom", "Library Bedroom"), ("a shop owner's house, a living room, a bedroom", "Living room Bedroom"), ("a crypt with a tomb and a chapel", "Tomb Chapel"),
                             ("a library, a great hall, a bedroom, a closet", "Library Great hall Bedroom Closet")):  # a hall is large and a closet small, but neither is only a size
            self.assertEqual(" ".join(str(name).removesuffix("s") for name in named(words)), those, words)
        self.assertEqual([len(named(words)) for words in ("a shop and two rooms", "a crypt, five chambers, one large", "a temple with five chambers")], [3, 5, 5])
        asked = rooms.Wish("a tavern with a fireplace, a kitchen with a stove and two bedrooms", CAVE, 200).asks
        self.assertEqual({n: those[0][0] for n, those in asked.items()}, {0: "fireplace", 1: "stove"})

    def test_every_place_behind_a_door_has_all_rooms_that_are_named(self):
        import rooms
        for word, choices in (*insides.BEHIND, *((word, [place]) for word, place in insides.ALONE)):
            for *_, words, _ in choices:
                there = [room["said"] for room in rooms.Wish(words, CAVE, 200).rooms] if not words.startswith("=") else ()
                for part in words.split(", ") if there else ():
                    if (rooms.KINDS.search(part) or rooms.ROOM.search(part)) and " with " not in part:
                        self.assertIn(part, there, f"{word}: {words}")

    def test_the_way_in_leads_into_the_entrance_hall(self):
        for number in range(1, 9):
            told = "\n".join(self.planned(f"a library, a kitchen, an entrance hall, a storage room, plan {number}", 12, 12)[2])
            self.assertRegex(told, r"1 \(way in\): .*, to 2\n2: Entrance hall")

    def test_what_is_asked_for_stands_in_the_room_it_was_asked_for(self):
        """The ready-made rooms come last in a plan, and a stove that was asked for in the kitchen had come into the living room"""
        plan, *_ = self.planned("a storage room, a kitchen with a stove, a living room with a bookcase", 12, 12)
        self.assertEqual({kind.about: [role for role, *_ in kind.asks] for kind in plan.shaped.kinds.values() if kind.asks}, {"kitchen": ["stove"], "living room": ["bookcase"]})

    # ---- which room a part of the words is about -----------------------------------------------------------------
    def test_each_part_of_a_sentence_knows_its_room(self):
        parts = lambda words: [(one.text, one.place and one.place.room, one.turns) for one in phrases.parted(words, rooms.names_room, lambda part: bool(rooms.WAY_IN.search(part)), rooms.is_layout, rooms.somebody, rooms.crowd, rooms.about_room)][2:]
        first, second, last, each = "the first chamber", "the second chamber", "the last chamber", "each chamber"
        for words, those in {
                "two guards in the last one and three chests": [("two guards in the last chamber", last, False), ("three chests", None, False)],
                "a throne, a carpet and two statues in the last chamber": [("a throne in the last chamber", last, False), ("a carpet in the last chamber", last, False), ("two statues in the last chamber", last, False)],
                "the last chamber has an altar and a dragon": [("an altar in the last chamber", last, False), ("a dragon in the last chamber", last, False)],
                "the last chamber is a prison, the first is empty": [("a prison", last, True), ("empty", first, True)],
                "the first has a table, the second a chest": [("a table in the first chamber", first, False), ("a chest in the second chamber", second, False)],
                "two guards in the first, the first has a halberd, the second a sword": [("two guards in the first chamber, the first has a halberd, the second a sword", first, False)],
                "each with a bed and a bucket": [("a bed in each chamber", each, False), ("a bucket in each chamber", each, False)],
                "a trap in each of them, loot in the last": [("a trap in each chamber", each, False), ("loot in the last chamber", last, False)],
                "a chest in each chamber, harder from chamber to chamber, level 3 to 8": [("a chest in each chamber", each, False), ("harder from chamber to chamber", None, False), ("level 3 to 8", None, False)],
                "the deeper one goes, the harder it gets, a lake": [("the deeper one goes, the harder it gets", None, False), ("a lake", None, False)],
                "two guards with halberds at the entrance of the first chamber": [("two guards with halberds at the entrance of the first chamber", first, False)],
                "a guard room at the entrance": [("a guard room at the entrance", None, False)],
                "in the last chamber a chest, two barrels": [("in the last chamber a chest", last, False), ("two barrels in the last chamber", last, False)]}.items():
            self.assertEqual(parts(f"a cave with three chambers, {words}"), those, words)
        self.assertEqual(phrases.in_full("a tavern with three bedrooms with a bed each"), "a tavern with three bedrooms, a bed in each bedroom")
        self.assertEqual(phrases.in_full("three guest rooms with two beds each, a tavern"), "three guest rooms, two beds in each guest room, a tavern")  # the taproom had two as well
        self.assertEqual(phrases.in_full("four cells with a bed each"), "four cells, a bed in each cell")

    def test_a_place_in_the_words_is_no_room_more(self):
        """Each "in the last chamber" had made one more room, and who or what should be there was lost without a word"""
        for words, many in {"two ogres in the last chamber": 3, "a chest in each chamber": 3, "the last chamber is a prison": 3, "one of them is a prison": 3, "a throne in the largest room, a trap at the entrance of the second": 3,
                            "a kitchen, a cook in the kitchen": 4, "a cook in the kitchen": 4, "harder from chamber to chamber, level 3 to 8": 3, "each chamber harder than the one before": 3, "a throne room at the end": 4,
                            "a guard who patrols from the first room to the last": 3, "a prison in the last chamber": 3, "a camp in the last chamber": 3, "a bandit camp in the second": 3, "the last one is a camp": 3,
                            "a kitchen at the entrance of the first chamber": 4}.items():
            wish = rooms.Wish(f"a cave with three chambers, {words}", CAVE, 200)
            self.assertEqual(len(wish.rooms), many, words)
        for words, called, where, who in (("a camp in the last chamber", "Camp", "-1", []), ("a prison in the last chamber", "Prison", "-1", []), ("a bandit camp in the second", "Camp", "1", ["a bandit camp in the second chamber"]),
                                          ("a king, two guards and a few courtiers, three pilgrims", None, "", ["a king", "two guards", "a few courtiers", "three pilgrims"])):
            wish = rooms.Wish(f"a cave with three chambers, {words}", CAVE, 200)  # "a camp in the last chamber" was not understood, and "a few courtiers" was nobody
            self.assertEqual(([(room["called"], room["at"].which) for room in wish.rooms if room.get("called")], wish.people, wish.unknown), ([(called, where)] if called else [], who, []), words)
        some = lambda words: [room.get("called") for room in rooms.Wish(words, CAVE, 200).rooms]
        self.assertEqual(some("a crypt with five chambers: an entrance hall, a guard room, a prison"), ["Entrance hall", "Guard room", "Prison", None, None])  # they are some of the five
        self.assertEqual(some("a crypt with four chambers, two of them are prisons, another is a kitchen"), ["Prison", "Prison", "Kitchen", None])
        self.assertGreater(len(some("an old crypt, two cooks in the kitchen")), 2)  # there is more than the kitchen
        said = rooms.Wish("a cave with three chambers, harder from chamber to chamber, level 3 to 8, loot in the last chamber", CAVE, 200)
        self.assertEqual(said.unknown, ["harder from chamber to chamber", "level 3 to 8", "loot in the last chamber"])  # whole, for the library whose work it is

    def test_what_somebody_says_and_does_is_one_piece(self):
        """Of "an innkeeper who sells ale and wine" the wine was gone, of "a cook who stirs the soup and sings" the cook only stirred, and a king who says 'Come into the Kitchen and sit down' got a kitchen"""
        trade = lambda wish, before=(): [demands.Demand(hit[0], "talk", start=hit.start()) for hit in re.finditer(r"who sells? \w+ and \w+", wish)]
        with mock.patch.object(demands, "WHOLE", [trade]):
            for words, who, lost, many in (
                    ("a king who says 'Come into the Kitchen, my friend, and sit down', two guards", ["a king who says 'Come into the Kitchen, my friend, and sit down'", "two guards"], [], 3),
                    ("an innkeeper who sells ale and wine, two guards in the last chamber", ["an innkeeper who sells ale and wine", "two guards in the last chamber"], [], 3),
                    ("a cook who stirs the soup and sings in the last chamber", ["a cook who stirs the soup and sings in the last chamber"], [], 3),
                    ("a guard who has a halberd and wears chain mail and three guards", ["a guard who has a halberd and wears chain mail", "three guards"], [], 3),
                    ("a guard who sleeps and barrels", ["a guard who sleeps"], [], 3), ("a king who sits there and guards", ["a king who sits there", "guards"], [], 3),
                    ("a guard who sleeps and a kitchen", ["a guard who sleeps"], [], 4), ("a guard who sleeps and stairs down", ["a guard who sleeps"], [], 3)):
                wish = rooms.Wish(f"a cave with three chambers, {words}", CAVE, 200)
                self.assertEqual((wish.people, wish.unknown, len(wish.rooms)), (who, lost, many), words)
        self.assertEqual(phrases.sealed("a guard's dog and the dogs' food, says \"No.\" and 'It's late.'")[0], "a guard's dog and the dogs' food, says \ue301 and \ue300")
        text, back = phrases.sealed("a king who says 'Come in.', two guards", [(7, 26)])  # what lies inside of a span is in there already
        self.assertEqual((text, back(text)), ("a king \ue300, two guards", "a king who says 'Come in.', two guards"))

    def test_everything_comes_into_the_room_it_was_said_for(self):
        plan, _, said = self.planned("a crypt with four chambers, a king on his throne in the last chamber, two guards with halberds in the first, a chest and two barrels in the second chamber, a zeppelin in the last one", 14, 14)
        told, kinds, last = "\n".join(said), plan.shaped.kinds, max(plan.shaped.kinds)
        order = [n for n in kinds if not kinds[n].ready]
        self.assertEqual({n: [ask[:2] for ask in kind.asks] for n, kind in kinds.items() if kind.asks}, {order[1]: [("chest", 1), ("barrel", 2)], last: [("throne", 1)]})
        self.assertEqual((kinds[last].about, kinds[order[1]].about), ("throne room", ""))
        self.assertIn(f"Nobody is in it yet: a king on his throne in room {last}; two guards with halberds in room {order[0]}.", told)
        self.assertIn("Not understood: a zeppelin in the last chamber", told)
        plan, _, said = self.planned("a crypt with four chambers, the first is empty, two chests in each, an altar in the sixth chamber, an ogre in the ninth", 14, 14)
        order = [n for n, kind in plan.shaped.kinds.items() if not kind.ready]
        self.assertEqual([(kind.bare, [ask[:2] for ask in kind.asks]) for n, kind in plan.shaped.kinds.items() if n in order], [(n == order[0], [("chest", 2)]) for n in order])
        self.assertIn("NOT DONE, for there is no such room: an altar in the sixth chamber; an ogre in the ninth chamber. There are 4 rooms", "\n".join(said))
        self.assertNotIn("Nobody is in it yet", "\n".join(said))

    def test_a_number_for_one_room_goes_before_that_for_each(self):
        """"Three in the last" said nothing to it, and "three chests in the last" were four"""
        def asked(words):
            kinds = [kind for kind in self.planned(words, 14, 14)[0].shaped.kinds.values() if not kind.ready]
            return [[tuple(ask[:2]) for ask in kind.asks] for kind in kinds]
        for words, each, last in (("a crypt with four chambers, a chest in each, three in the last", ("chest", 1), ("chest", 3)), ("a crypt with four chambers, two chests in each, one in the last", ("chest", 2), ("chest", 1)),
                                  ("a crypt with four chambers, a chest in each, none in the last", ("chest", 1), ("chest", 0)), ("a crypt with four chambers, two boxes in each, only one in the last", ("crate", 2), ("crate", 1)),
                                  ("a crypt with four chambers, a chest in each, three chests in the last", ("chest", 1), ("chest", 3))):
            self.assertEqual(asked(words), [[each]] * 3 + [[last]], words)
        plan, _, said = self.planned("a crypt with four chambers, a guard with a halberd in each, two in the last", 14, 14)
        self.assertIn(f"two guards with a halberd in room {max(plan.shaped.kinds)}", "\n".join(said))
        self.assertEqual(asked("a crypt with four chambers: a treasury with three chests, a chest in each").count([("chest", 3)]), 1)
        self.assertEqual(sorted(sorted(those)[0] for those in asked("a crypt with three guest rooms, seven beds, a stove")), [("bed", 2), ("bed", 2), ("bed", 3)])  # one of them had all, and the others brought their own
        self.assertEqual([type(many).__name__ for kind in self.planned("a crypt with four chambers, a chest and a torch in each", 14, 14)[0].shaped.kinds.values() if not kind.ready for _, many, _ in kind.asks], ["Only", "int"] * 4)

    def test_a_room_lies_where_it_was_asked_for(self):
        """One plan in ten has the kitchen in the first of ten chambers, one in a thousand all three. Rooms on the same ground trade their places"""
        for number in range(1, 5):
            plan, _, said = self.planned(f"a crypt with ten chambers, the first is a kitchen, the second a library, the last a treasury, plan {number}", 20, 20)
            kinds = [kind.about for kind in plan.shaped.kinds.values() if not kind.ready]
            self.assertEqual((len(kinds), kinds[0], kinds[1], kinds[-1]), (10, "kitchen", "library", "treasury"), number)
            self.assertNotIn("NOT where", "\n".join(said))
            told = "\n".join(self.planned(f"a cave with four chambers, stairs down in the last chamber, plan {number}", 14, 14)[2])
            last, down = re.search(r"\n(\d+): Chamber[^\n]*(?!.*\n\d+: Chamber)", told, re.S)[1], re.search(r"\(leads on\): Stairs Down[^\n]*, to ([\d, ]+)", told)[1]
            self.assertIn(last, down.split(", "), told)

    def test_a_guard_room_makes_way_for_the_king(self):
        """It was one of the six chambers and happened to be the last one, and the king sat on his throne among the bunks"""
        for number in range(1, 7):
            plan, *_ = self.planned(f"a crypt with six chambers: a guard room, a kitchen; a king on his throne in the last chamber, an ogre in the first, plan {number}", 14, 14)
            kinds = [kind.about for kind in plan.shaped.kinds.values() if not kind.ready]
            self.assertEqual((kinds[-1], {*kinds[:-1]} - {"", "lair"}), ("throne room", {"guard room", "kitchen"}), number)

    def test_what_is_in_a_room_tells_what_it_is_for(self):
        for words, called in (("a king on his throne", "throne room"), ("a priest at the altar", "temple"), ("two cooks", "kitchen"), ("a dragon", "lair"), ("four goblins", "den"), ("a bed", "bedroom"), ("two guards", ""), ("a chest", "")):
            self.assertEqual(interiors.hinted(words), called, words)
            self.assertIn(interiors.recipe_of(called), (None,) if not called else [recipe for _, recipe in interiors.ROOMS], words)
        self.assertEqual(interiors.hinted("an altar", natural=True), "")  # in a cave it stands among the rocks, without pews

    def test_what_things_together_tell_of_a_room(self):
        """A lectern, desks and rows of benches were taken for a study, and the classroom was made three times"""
        for things, kind in ((("lectern", "desk", "bookshelf", *["bench"] * 6), "classroom"), (("runner", "statue", "statue", "statue"), "entrance hall"), (("bed", "desk", *["bench"] * 4), "bedroom")):
            self.assertEqual(interiors.kind_of(things), kind, things)

    def test_potions_are_bottles_and_no_workshop(self):
        self.assertEqual([one[-1] for one in furniture.spans("ten potions")], ["bottle"])

    def test_a_step_that_fails_shows_how_it_is_written(self):
        plan = plans.Plan({}, (), SETS.get)
        area = plan.new_area("Cave", "tcave", 12, 12)
        plan.shape(area, [{"do": "rooms", "value": "two chambers"}])  # what small models call it
        with self.assertRaisesRegex(ValueError, r"Step 1: 'what' is missing, such as \{\"do\": \"rooms\", \"what\": "):
            plan.shape(area, [{"do": "rooms", "room": 1}])
        with self.assertRaisesRegex(ValueError, "If these rooms are to go, the steps are ") as told:
            plan.shape(area, [{"do": "rooms", "what": "three chambers"}])
        steps = json.JSONDecoder().raw_decode(str(told.exception).split("the steps are ")[1])[0]
        self.assertIn("goes", "\n".join(plan.shape(area, steps)))  # exactly as it was told

    def test_all_that_stands_there_goes_in_one_go(self):
        """Two boats were one name and so one tile: each try was answered with the other half of what had to go, for ever"""
        land = plans.Plan({}, (), SETS.get)
        land = land.land(land.new_area("Harbor", "tcave", 12, 12))
        land.fixed = {(0, 0): "Boat", (1, 0): "Boat", (5, 5): "House", (8, 2): "Boat", (11, 11): "Well"}
        self.assertEqual(land.one_tile_each(0, 0, 11, 11), [(0, 0), (5, 5), (8, 2)])
        self.assertEqual(land.standing_on((1, 0)), {(0, 0), (1, 0)})
        import rooms
        for gone in ([], [(5, 5)]):  # also when a step before takes some of it away
            land.remove = gone
            for tile in gone:
                del land.fixed[tile]
            with self.assertRaises(ValueError) as told:
                rooms.drawn(land, "two chambers", None)
            self.assertEqual(json.JSONDecoder().raw_decode(str(told.exception).split("the steps are ")[1])[0][0], {"do": "remove", "tiles": [[0, 0], [5, 5], [8, 2], [11, 11]]})

    def test_a_new_area_belongs_to_the_users_world(self):
        """The same wish gives another country in another world. What was said itself, and what words such as cave ask for, stays"""
        def begun(name, *lines, rooms="", mood=""):
            world = worlds.World("test", [line for says in lines for line in worlds.lines_in(says)])
            with mock.patch.object(worlds, "now", lambda area="": world.at(area)):
                return housing.left_open(plans.Plan({}, (), SETS.get), name, "", 0, 0, rooms, mood)[:3]
        north = "a cold northern kingdom", "large areas with winding roads"
        self.assertEqual((begun("Millbrook Village"), begun("Millbrook Village", *north)), (("ttr01", 12, 12), ("tts01", 18, 18)))
        self.assertEqual(begun("Millbrook Village", "a desert world")[0], "ttd01")
        self.assertEqual((begun("Old Forest", *north)[0], begun("Old Forest", "a desert world")[0]), ("tts01", "ttf01"))
        self.assertEqual(begun("Small Village", *north)[1:], (8, 8))
        self.assertEqual(begun("Old Cave", *north), begun("Old Cave"))
        # "Rural" was the model's idea, and in the cold kingdom that was wished for snow fell on green grass
        for heard, mood, lines, wanted, told in (("a village in my cold kingdom", "", north, "tts01", " instead of "), ("a rural village, but cold", "", north, "ttr01", "has no snow on its ground"), ("", "", north, "ttr01", "has no snow on its ground"),
                                                 ("a village", "snow on the ground", (), "tts01", " instead of "), ("a village", "rain", (), "ttr01", "")):
            work = plans.Plan({}, (), lambda file: mock.Mock(title={"ttr01": "Rural", "tts01": "Rural Winter"}[file], interior=False))
            work.heard = heard
            with mock.patch.object(worlds, "now", lambda area="": worlds.World("test", [line for says in lines for line in worlds.lines_in(says)])):
                got = housing.begun(work, "Millbrook", "ttr01", 12, 12, "", mood)
            self.assertEqual((got[0], told in "\n".join(got[-1]), bool(got[-1])), (wanted, True, bool(told)), heard)
        plan = Pretend()
        with mock.patch.object(worlds, "now", lambda area="": worlds.World("test", worlds.lines_in("always dusk and fog\nlight: warm candle light inside"))):
            told = "\n".join(plan.begin("Smugglers", "tcave", 10, 10, "a cave with two chambers")[1])
        self.assertIn("warm candle light", told + worlds.told())

    def test_a_hidden_room_is_not_all_there_is(self):
        """What comes after "with" is a part, and whoever comes in doesn't stand in the hidden one"""
        plan = Pretend()
        area, said = plan.begin("Smugglers", "tcave", 10, 10, "a smugglers' cave with a secret stash")
        told = "\n".join(said)
        self.assertRegex(told, r"1 \(way in\): (?!Hidden)")
        self.assertIn("Hidden storage room", told)

    def test_everyday_places(self):
        """What people ask for in few words, and small models pass on in even fewer"""
        for name, rooms, file, has in (
                ("Ship", "a captain's cabin", "tni01", ""), ("Pirate Ship", "", "tni01", "cargo hold"), ("Bakery", "", "tin01", "a shop"), ("Tailor", "", "tin01", "a workshop"), ("Blacksmith", "", "tin01", "a smithy"),
                ("Town Hall", "", "tic01", "council hall"), ("Village School", "", "tic01", "classrooms"), ("Hospital", "", "tin01", "infirmary"), ("City Bank", "", "tic01", "treasury"), ("River Bank", "", "ttr01", ""),
                ("Windmill", "", "tin01", "kitchen"), ("Mill Road", "", "ttr01", ""), ("Theater", "a theater with a stage", "tic01", "theater"), ("Mountain Monastery", "", "tic01", "chapel"), ("Prison", "", "tic01", "five cells"),
                ("Spider Nest", "", "tdm01", "cave"), ("Hideout", "a goblin camp in a cave", "tdm01", ""), ("Camp", "bandits in the woods", "ttf01", ""), ("Village", "snow everywhere", "tts01", ""),
                ("Village", "at the edge of the forest", "ttr01", ""), ("Castle Courtyard", "", "tno01", ""), ("Castle Gate", "", "tno01", ""), ("Arena", "", "tcn01", ""), ("Market", "", "tcn01", ""),
                ("Ruins", "", "ttr01", ""), ("Old Bridge", "", "ttr01", ""), ("The Abyss", "a chasm with a bridge, six caverns", "tdm01", "")):
            found = insides.fitting(name, rooms)
            self.assertEqual(found[0], file, name)
            self.assertIn(has, found[3], name)
        for name, room in (("Throne Room", "a throne room"), ("The King's Hall", "a king's hall"), ("CastleDiningHall", "a castle dining hall"), ("Armory", "an armory"), ("Bedroom of the Queen", "a bedroom"),
                           ("Town Hall", ""), ("Tavern", ""), ("Temple", ""), ("Prison", ""), ("Pirate Ship", ""), ("Forest", "")):
            self.assertEqual(insides.one_room(name), room, name)
        for words, only in (("a small bakery", True), ("the inside of a windmill", True), ("a butcher's shop", True), ("a throne room", False), ("a monastery with a chapel", False), ("a cave", False)):
            self.assertEqual(insides.only_named(words), only, words)
        self.assertEqual(insides.fitting("Pirate Ship", "")[1:3], (6, 5))  # in 5 x 5 tiles no plan works out: nobody got a ship by its name

    # ---- looking ------------------------------------------------------------------------------------------------
    def test_a_player_looks_where_the_way_is_open(self):
        plan, area, _ = self.planned("a cave with four chambers")
        wall = walk.Walk(plan.drv.check.files()[f"{area}.are"], CAVE)
        here = {(x, y) for x in range(20) for y in range(3, 5)}  # a passage from west to east
        wall.up = lambda x, y, free=False: 0.0 if (int(x // 1), int(y // 1)) in here else None
        wall.stands = lambda x, y: (int(x // 1), int(y // 1)) in here
        self.assertEqual(wall.look_out(8.5, 4.5)[3] % 180, 90)
        self.assertEqual(wall.look_out(8.5, 4.5, 45)[3], 45)
        self.assertEqual(wall.look_out(8.5, 9)[:2] != (8.5, 9), True)  # nobody stands in the rock
        with self.assertRaisesRegex(ValueError, "Nobody can stand near 90, 90"):
            wall.look_out(90, 90)


    def test_a_building_is_seen_from_before_its_door(self):
        plan = self.village()
        self.enterContext(mock.patch.multiple(walk.Walk, up=lambda _, x, y, free=False: 0.0 if 0 < x < 80 and 0 < y < 80 else None, stands=lambda *_: True))
        self.assertEqual(plan.look_at("village", "Cave"), (25, 9, 0, 0))  # straight before its doorway at 25, 20, and looks north
        with self.assertRaisesRegex(ValueError, "village has several: House at 55, 25; House at 55, 55. Say which"):
            plan.look_at("village", "House")
        self.assertEqual(plan.look_at("village", "House at 5, 5"), plan.look_at("village", "House at 55, 55"))  # a tile or meters
        self.assertEqual(plan.look_at("village", "House at 5, 5")[:2], (55, 39))
        with self.assertRaisesRegex(ValueError, "Nothing in village is called 'Castle'. There are: .*Cave"):
            plan.look_at("village", "Castle")
        plan.begin("Old Cave", inside_of="village > Cave")
        self.assertEqual(plan.look_at("village", "village_to_oldcave"), (25, 9, 0, 0))
        house, rock = lambda x, y: 20 < x < 30 and 20 < y < 30, lambda x, y: 20 < x < 32 and y < 17
        walk.Walk.up = lambda _, x, y, free=False: 0.0 if 0 < x < 80 and 0 < y < 80 and not house(x, y) and not rock(x, y) else None
        x, y, _, way = plan.look_at("village", "Cave")
        self.assertTrue(way not in (0, 180) and y < 21 and math.dist((x, y), (25, 20)) < 12, (x, y, way))  # past the rock, from the side

    def test_the_click_for_a_door_lies_on_its_own_tile(self):
        """The doorway of a building of two tiles lies on the border between them, and there the toolset takes the other tile"""
        spots = jobs.into_doorway({"x": 100.0, "y": 8.0, "z": 1.0, "tile": (9, 0), "facing": 180})
        self.assertEqual([(round(x, 2), round(y, 2), z) for x, y, z in spots], [(99.6, 8.3, 1.0), (99.6, 7.6, 1.0), (99.6, 6.9, 1.0)])
        middle = jobs.into_doorway({"x": 25.1, "y": 24.9, "z": 0, "tile": (2, 2), "facing": 90})[1]
        self.assertEqual([round(v, 2) for v in middle], [25.0, 25.0, 0])

    # ---- against the game itself ---------------------------------------------------------------------------------
    def test_all_that_is_named_is_in_the_game(self):
        """The buildings, doors and rooms that the tables name, and how often the game uses each"""
        try:
            known = {name: tilebook.load(name) for name in tilebook.every()}
        except OSError:
            known = {}
        if "tdm01" not in known:
            self.skipTest("the game isn't here")
        wrong = []
        for pattern, choices in insides.BEHIND:
            for base, wide, high, words, _ in choices:
                if base not in known:
                    wrong.append(f"no tileset {base}")
                elif words.startswith("= ") and not any(e["path"][-1].lower() == words[2:].lower() for e in known[base].entries):
                    wrong.append(f"{base} has no {words[2:]}")
                elif not 2 <= max(wide, high) <= 32:
                    wrong.append(f"{pattern}: {wide} x {high}")
        names = {group["name"].lower() for one in known.values() for group in one.groups} | {e["path"][-1].lower() for one in known.values() for e in one.entries}
        wrong += [f"nothing is called {name}" for name in insides.MAIN if name not in names]
        wrong += [f"used.txt: {line.split()[0]}" for line in tilebook.USED.read_text("utf-8").splitlines() if line and line[0] != "#" and line.split()[0] not in known]
        self.assertEqual(wrong, [])


def land_doors(plan, area):
    from terrain import door_slots, doors_near
    return [slot for slot in doors_near(door_slots(plan.drv.check.files()[f"{area}.are"], CAVE), plan.drv.check.fields(f"{area}.git", "Door List")) if slot["door"]]


if __name__ == "__main__":
    unittest.main(verbosity=1)
