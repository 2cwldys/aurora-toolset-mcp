"""Tests of rooms with depth and furniture: what belongs where, rooms that are there already, and finished areas that are given to the toolset. The rooms are those of the
pretend cave of test_insides.py, and every piece of furniture is a made-up box: neither the game nor the toolset is needed."""
import collections
import io
import itertools
import math
import os
import random
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import erf, gff
from nwn.types import FileMagic

import arrange
import demands
import fittings
import fixed
import footprint  # noqa: E402
import aurora_mcp
import creatures
import furniture
import handover
import housing
import interiors
import jobs
import leftright
import onground
import openair
import placed
import plans
import rooms
import roomsense
import shelf
import space
import test_insides as world
import tilesense
import walk
import worlds
import whole
from jobs import spot_of
from module_check import load_gff, packed, read_module
from terrain import TILE

HIGH = 3.4  # of the pretend walls
BARS = {"x0_cagetop": (-1, -1, 3.6, 1, 1, 3.7), "x0_cagewall": (-1, -0.05, 0, 1, 0.05, 3.5)}  # what an open cage is made of
CODES = sorted(furniture.ROLE_OF) + ["my_seat", "plc_gong", *BARS, "my_tent"]
WIDE = {"long table": (5.2, 1.5, 0.9), "table": (2.2, 1.2, 0.9), "round table": (1.6, 1.6, 0.9), "side table": (1.4, 0.7, 0.9), "bench": (2.4, 0.5, 0.5), "pew": (2.6, 0.7, 1), "throne": (1.3, 1.1, 2.3), "chair": (0.6, 0.6, 1.1), "stool": (0.5, 0.5, 0.5),
        "rug": (3, 2, 0.02), "round rug": (5, 5, 0.02), "runner": (2, 5.6, 0.02), "fireplace": (2.6, 1, 2.6), "bed": (1.2, 2.2, 0.8), "large bed": (2, 2.4, 1.6), "desk": (1.8, 0.9, 0.9), "bar": (4.4, 1, 1.1), "statue": (1, 1, 2.6),
        "plate": (0.3, 0.3, 0.05), "cup": (0.1, 0.1, 0.15), "candle": (0.1, 0.1, 0.3), "chest": (1, 0.6, 0.7), "cage": (1.3, 1.3, 2.4), "bookcase": (1.5, 0.5, 2.2), "tent": (3.0, 3.8, 2.4)}
TABLES = ("long table", "table", "round table", "side table", "desk", "bar", "counter", "altar")


def slabs(model, haks=()):
    """The walk map of a pretend tile as triangles"""
    out = []
    for n, z in enumerate(world.MAPS.get(model) or ()):
        x, y = n % 10 - 5, n // 10 - 5
        if z is not None:
            a, b, c, d = ((x + i, y + k, z) for i, k in ((0, 0), (1, 0), (1, 1), (0, 1)))
            out += [((a, b, c), True), ((a, c, d), True)]
    return tuple(out) if model in world.MAPS else None


def walls(model, haks=()):
    """What one sees of a pretend tile: its floor, and a wall wherever that ends inside of the tile"""
    grid, out = world.MAPS.get(model) or (), [("floor", list(corners)) for corners, _ in slabs(model) or ()]
    for n, z in enumerate(grid):
        col, row = n % 10, n // 10
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if z is not None else ():
            if 0 <= col + dx < 10 and 0 <= row + dy < 10 and grid[(row + dy) * 10 + col + dx] is None:
                ends = [(col - 5 + (dx > 0), row - 5), (col - 5 + (dx > 0), row - 4)] if dx else [(col - 5, row - 5 + (dy > 0)), (col - 4, row - 5 + (dy > 0))]
                (ax, ay), (bx, by) = ends
                out += [("wall", [(ax, ay, z), (bx, by, z), (bx, by, z + HIGH)]), ("wall", [(ax, ay, z), (bx, by, z + HIGH), (ax, ay, z + HIGH)])]
    return out


def box_of(model, haks=()):
    """The shape of a pretend piece: those of a role are of one size"""
    if model in BARS:
        return BARS[model], ()
    role = {"my_seat": "throne", "plc_gong": "gong", "my_tent": "tent"}.get(model) or furniture.ROLE_OF[model]
    wide, deep, high = WIDE.get(role, (0.9, 0.7, 1.0))
    low = 1.7 if role in interiors.HANGING else 0
    box = (-wide / 2, -deep / 2, low, wide / 2, deep / 2, high + low)
    return box, ((high, (box[0], box[1], box[3], box[4])),) if role in TABLES else ()


def blueprint(name, haks=()):
    """A made-up file of a placeable: its Appearance is its number in CODES"""
    code, out = name.removesuffix(".utp"), io.BytesIO()
    if code not in CODES:
        raise ValueError(f"{name} wasn't found")
    named = {"LocName": whole.words("Gong")} if code == "plc_gong" else {"LocName": whole.words("Tent")} if code == "my_tent" else {"OnDeath": gff.ResRef("nw_o2_barrel")} if "barrel" in code else {}
    gff.write(out, gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), Appearance=gff.Dword(CODES.index(code)), Static=gff.Byte(1), **named), FileMagic(b"UTP "))
    return out.getvalue(), "pretend"


def area_of(*spots):
    """The .git of an area with a thing at each of these spots"""
    root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
    root["Placeable List"] = gff.List([gff.Struct(9, X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(0)) for x, y in spots])
    gff.write(out, root, FileMagic(b"GIT "))
    return out.getvalue()


class Pretend(world.Pretend):
    def blueprints(self, kind):
        return [{"path": ["Trades", "Gong, Large"], "resref": "plc_gong", "tab": "Standard"}, {"path": ["Parks", "Tent"], "resref": "my_tent", "tab": "Standard"}, {"path": ["Trades", "Throne"], "resref": "plc_thronegood", "tab": "Standard"}] if kind == "placeable" else []


class Furnishing(unittest.TestCase):
    def setUp(self):
        world.Insides.setUp(self)
        for where, what, new in ((walk, "floor", slabs), (tilesense, "faces_of", walls), (furniture, "shape_of", box_of), (furniture, "found_file", blueprint),
                                 (walk, "model_of", lambda entry, haks=(): CODES[int(entry["Appearance"])])):
            patch = mock.patch.object(where, what, new)
            patch.start()
            self.addCleanup(patch.stop)
        for known in (space.cut, space.floor, space.flats, space.seats):
            known.cache_clear()
            self.addCleanup(known.cache_clear)

    def planned(self, words, wide=10, high=10, name="Test"):
        plan = Pretend()
        area = plan.new_area(name, "tcave", wide, high)
        return plan, area, plan.shape(area, [{"do": "rooms", "what": words}])

    @staticmethod
    def largest(plan):
        """The number of the largest room: the way into the pretend cave is one, too"""
        return max(plan.shaped.rooms, key=lambda n: len(plan.shaped.rooms[n]))

    def hall(self, words="a royal dining hall", **more):
        plan, area, said = self.planned(words, **more)
        return plan, area, plan.layouts[area, self.largest(plan)], "\n".join(said)

    def well(self, layout):
        """Nothing stands in another thing, in a doorway or outside of the room"""
        ground = [thing for thing in layout.things if not thing.piece.flat and thing.up < 0.05 and thing.low < 0.6]  # what hangs on a wall is in nobody's way
        under = [arrange.cells(thing.x, thing.y, max(0.1, thing.piece.wide - 0.3), max(0.1, thing.piece.deep - 0.3), thing.turn) for thing in ground]
        for n, (one, its) in enumerate(zip(ground, under)):
            self.assertFalse(its & layout.ways, f"{one.role} in the way")
            self.assertTrue(arrange.cells(one.x, one.y, one.piece.wide + 2, one.piece.deep + 2, one.turn) & layout.room.high.keys(), f"{one.role} beside the floor")  # a fireplace is in the wall
            for other, those in zip(ground[n + 1:], under[n + 1:]):
                if not {one.role, other.role} & set(furniture.SEATS) or not {one.role, other.role} & set(furniture.AT_IT):
                    self.assertLess(len(its & those), 0.4 * min(len(its), len(those)) + 1, f"{one.role} in {other.role}")

    # ---- the space ---------------------------------------------------------------------------------------------
    def test_only_a_thing_that_nobody_knows_belongs_to_the_room_before_it(self):
        """"The third is empty, harder from chamber to chamber, level 3 to 8": the level went into room 3, and the rest of the keep had none"""
        words = "a hall, a chamber on the left with gleebs, the hall is empty, harder from room to room, level 3 to 8, a bleeb"
        told = "\n".join(self.planned(words, 12, 12)[2])
        lost = re.search(r"Not understood: (.+)", told)[1].split("; ")
        self.assertRegex(next(one for one in lost if "gleebs" in one), r"^gleebs in room \d$")
        self.assertIn("level 3 to 8", lost)

    def test_a_room_lies_on_the_side_that_was_said(self):
        """"On the left is a kitchen, on the right a guard room": the plan put them anywhere, and said nothing of it"""
        for number in ("", ", plan 2", ", plan 3"):
            plan, area, said = self.planned(f"a hall, a kitchen on the left, a guard room on the right{number}", 12, 12)
            told = "\n".join(said)
            rooms, begins = plan.shaped.rooms, plan.shaped.way_in or plan.shaped.rooms[1]
            start = tuple(sum(v) / len(begins) + 0.5 for v in zip(*begins))
            for name, side in (("Kitchen", "left"), ("Guard room", "right")):
                n = int(re.search(rf"^(\d+)[^:\n]*: {name} \(said to be on the {side}\)", told, re.M)[1])
                self.assertEqual(leftright.room_side(rooms, start, n), side, told)
            self.assertNotIn("NOT where", told)

    def test_the_altar_stands_in_the_hall_and_not_in_the_chamber_beside_it(self):
        """Of a temple with a hall and a chamber as large, the chamber became the temple, and the hall a study"""
        for number in (1, 2, 3):  # in the last two the chamber came first, or has a tile more
            plan, area, _ = self.planned(f"a temple, a hall, a chamber, plan {number}", 7, 6)
            names = {n: kind.said for n, kind in plan.shaped.kinds.items()}
            altars = {n for n in plan.shaped.rooms if (area, n) in plan.layouts and any(thing.role == "altar" for thing in plan.layouts[area, n].things)}
            self.assertEqual({names[n] for n in altars}, {"a hall"}, names)

    def test_a_temple_with_a_hall_has_one_altar(self):
        """"A temple, a hall, a guard room" were three rooms, two of them temples, each with its altar and its pews. Whoever says only what lies beside it still gets the temple, too"""
        for words, rooms in (("a temple, a hall, a guard room", ["Guard room", "Hall"]), ("a temple with a kitchen and two bedrooms", ["Bedroom", "Bedroom", "Kitchen", "Temple"])):
            plan, area, said = self.planned(words, 12, 12)
            self.assertEqual(sorted(re.findall(r"^\d+: ([^,(\n]+?)(?: \(|,)", "\n".join(said), re.M)), rooms)
            self.assertEqual(sum(thing.role == "altar" for (code, _), layout in plan.layouts.items() if code == area for thing in layout.things), 1, words)

    def test_a_chamber_is_called_so_in_the_plan(self):
        """Two of them were "Stone", after the floor that they have, and nobody knew which was meant"""
        _, _, said = self.planned("a hall, a chamber on the left with a chest, a small room", 12, 12)
        self.assertEqual(sorted(re.findall(r"^\d+: ([^,(\n]+?)(?: \(|,)", "\n".join(said), re.M)), ["Chamber", "Hall", "Room"])

    def test_a_room_knows_its_depth(self):
        plan, area, layout, _ = self.hall()
        room = layout.room
        self.assertEqual(len(room.doors), 1)
        x, y, way = room.doors[0]
        wide = [max(v) - min(v) for v in zip(*(room.spot(cell) for cell in room.high))]
        self.assertGreater(min(wide), 15)
        self.assertGreater(max(room.away.values()), 7)  # in its middle the walls are far
        at = room.cell(x + 3 * way[0], y + 3 * way[1])
        self.assertIn(at, room.high)  # the way in leads into the room, not along its wall
        self.assertGreater(layout.frame.of(x + 9 * way[0], y + 9 * way[1])[0], layout.frame.of(x, y)[0])
        for u, v in ((0, 0), (3, 2), (layout.frame.long, -1)):
            self.assertTrue(all(math.isclose(a, b, abs_tol=1e-6) for a, b in zip(layout.frame.of(*layout.frame.at(u, v)), (u, v))))
        self.assertEqual({bay.way for bay in layout.walls}, set(space.WAYS.values()))
        self.assertTrue(all(bay.high >= 2.8 for bay in layout.walls))

    def test_the_cells_under_a_thing(self):
        """Those whose middle it covers, whichever way it is turned"""
        chance, step = random.Random(3), space.STEP
        for turn in (0, 90, 180, 270, *(chance.uniform(-360, 360) for _ in range(40))):
            x, y, wide, deep = (chance.randrange(0, 40) / 8, chance.randrange(0, 40) / 8, chance.randrange(2, 30) / 10, chance.randrange(2, 30) / 10)
            cos, sin = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            off = {(col, row): ((col + 0.5) * step - x, (row + 0.5) * step - y) for col in range(-20, 45) for row in range(-20, 45)}
            plain = {cell for cell, (dx, dy) in off.items() if abs(dx * cos + dy * sin) <= wide / 2 + step / 4 and abs(dy * cos - dx * sin) <= deep / 2 + step / 4}
            self.assertEqual(arrange.cells(x, y, wide, deep, turn), plain, (x, y, wide, deep, turn))

    def test_how_far_the_end_of_the_floor_is(self):
        cells = {(x, y): 0.0 for x in range(9) for y in range(5)}
        steps = lambda those: [round(far / space.STEP + 0.5, 2) for far in those]
        away = space.Room.distances(cells)
        self.assertEqual(steps(away[x, 2] for x in range(9)), [1, 2, 3, 3, 3, 3, 3, 2, 1])
        self.assertEqual(steps(away[x, 0] for x in range(9)), [1] * 9)
        del cells[4, 2]  # a pillar
        self.assertEqual(steps(space.Room.distances(cells)[spot] for spot in ((3, 2), (3, 1), (2, 2), (2, 1), (1, 2))), [1, 1.41, 2, 2, 2])

    def test_what_hangs_has_room_around_it(self):
        """Away from doorways, from others like it, and from what is as high as it hangs. Over a bench and a rug it may"""
        piece = lambda wide, deep, low, high: furniture.Piece("x", (-wide / 2, -deep / 2, low, wide / 2, deep / 2, high), ())
        there = [("bench", 5, piece(2.4, 0.5, 0, 0.5)), ("bookcase", 8, piece(1.5, 0.5, 0, 2.2)), ("banner", 12, piece(1, 0.2, 1.7, 3.4)), ("torch", 15, piece(0.3, 0.2, 1.7, 2.1)), ("rug", 18, piece(3, 2, 0, 0.02))]
        layout = SimpleNamespace(room=SimpleNamespace(doors=[(0, 0, (0, 1))]), things=[arrange.Thing(one, role, x, 0, 0.0, 0.0, 0.0) for role, x, one in there])
        others = arrange.Layout.beside(layout, piece(1, 0.2, 1.7, 3.4), "banner", 3)
        self.assertEqual([(spot[0], round(far, 3)) for spot, far in others], [(0, 2.3), (8, 1.35), (12, 3), (15, 0.75)])
        self.assertGreater(others[0][1], arrange.DOOR_WIDE + 0.3 + 0.5)  # exactly so far away is still too close

    def test_a_doorway_beside_a_wall_leads_away_from_it(self):
        ground = mock.Mock(haks=())
        room = space.Room.__new__(space.Room)
        room.space, room.tiles, room.high = mock.Mock(ground=ground), set(), {(x, y): 0.0 for x in range(40) for y in range(40)}
        self.assertEqual(room.inward(0.1, 5), (1, 0))  # along the wall the floor goes on as far
        self.assertEqual(room.inward(5, 9.9), (0, -1))
        self.assertIsNone(room.inward(30, 30))

    def test_seats_of_a_tile_look_at_their_table(self):
        flat = lambda x1, y1, x2, y2, z: [("wood", [(x1, y1, z), (x2, y1, z), (x2, y2, z)]), ("wood", [(x1, y1, z), (x2, y2, z), (x1, y2, z)])]
        faces = flat(-5, -5, 5, 5, 0) + flat(-1, -0.5, 1, 0.5, 0.9) + flat(-0.25, -1.3, 0.25, -0.8, 0.45) + flat(3, 3, 3.5, 3.5, 0.45) + [("wood", [(3, 3.5, 0.4), (3.5, 3.5, 0.4), (3.5, 3.5, 1.2)])]
        with mock.patch.object(tilesense, "faces_of", lambda model, haks=(): faces):
            found = {(round(x, 1), round(y, 1)): way for x, y, _, way in space.seats("made up")}
        self.assertEqual(found, {(0.0, -1.1): 0, (3.2, 3.2): 180})  # the second one has its back in the north

    def test_the_underside_of_a_tabletop_is_no_seat(self):
        """Two of a council sat in the middle of their table: the boards below its top are as high as a seat"""
        flat = lambda x1, y1, x2, y2, z: [("wood", [(x1, y1, z), (x2, y1, z), (x2, y2, z)]), ("wood", [(x1, y1, z), (x2, y2, z), (x1, y2, z)])]
        faces = flat(-5, -5, 5, 5, 0) + flat(-1.2, -0.5, 1.2, 0.5, 0.71) + flat(-1, -0.4, 1, 0.4, 0.62) + flat(-1.2, -1.2, 1.2, -0.8, 0.43)
        with mock.patch.object(tilesense, "faces_of", lambda model, haks=(): faces):
            self.assertEqual([(x, y, way) for x, y, _, way in space.seats("made up, with boards")], [(-0.6, -1.0, 0), (0.6, -1.0, 0)])

    def test_in_a_booth_they_lean_back(self):
        """The table of a tavern's booth begins over its benches, and who sat there had it in their lap"""
        flat = lambda x1, y1, x2, y2, z: [("wood", [(x1, y1, z), (x2, y1, z), (x2, y2, z)]), ("wood", [(x1, y1, z), (x2, y2, z), (x1, y2, z)])]
        faces = flat(-5, -5, 5, 5, 0) + flat(-1.2, -0.5, 1.2, 0.5, 0.71) + flat(-1.2, -0.8, 1.2, -0.4, 0.44)
        with mock.patch.object(tilesense, "faces_of", lambda model, haks=(): faces):
            self.assertEqual([(x, y, way) for x, y, _, way in space.seats("made up, a booth")], [(-0.6, -0.7, 0), (0.6, -0.7, 0)])

    # ---- what belongs where ---------------------------------------------------------------------------------------
    def test_on_the_left_and_on_the_right(self):
        """As whoever comes in sees it, in a room that is wide and in one that is deep. A banner hangs on the wall of its side"""
        for name in ("Test", "Other", "Third", "Fourth"):
            plan, area, layout, _ = self.hall("a hall with a fountain on the left, three barrels on the right and a bookcase at the left wall", name=name)
            self.well(layout)
            sides = {role: [leftright.lies(plan, area, thing.x, thing.y) for thing in layout.things if thing.role == role] for role in ("fountain", "barrel", "bookcase")}
            self.assertEqual(sides, {"fountain": ["left"], "barrel": ["right"] * 3, "bookcase": ["left"]}, name)
            shelf, frame = next(thing for thing in layout.things if thing.role == "bookcase"), layout.room.frame()
            self.assertGreater(abs(frame.of(shelf.x, shelf.y)[1]), frame.broad / 2 - 2, name)  # and it does stand at the wall

    def test_in_the_left_corner_and_in_the_right_one(self):
        """"In the left corner" was any corner"""
        for name in ("Test", "Other", "Third", "Fourth"):
            plan, area, layout, _ = self.hall("a hall with a chest in the left corner, a barrel in the right corner", name=name)
            self.well(layout)
            for role, side, other in (("chest", "left", "right"), ("barrel", "right", "left")):
                thing, = [thing for thing in layout.things if thing.role == role]
                self.assertEqual([leftright.in_corner(plan, area, thing.x, thing.y, one) for one in (side, other)], [True, False], (name, role))

    def test_the_hall_of_a_king(self):
        plan, area, layout, said = self.hall()
        self.well(layout)
        self.assertRegex(said, r"Room \d is furnished as a dining hall, royal: .*long tables.*Spots: throne \d")
        f, by = layout.frame, lambda role: [thing for thing in layout.things if thing.role == role]
        throne, = by("throne")
        u, v = f.of(throne.x, throne.y)
        self.assertGreater(u, 0.75 * f.long)  # at the far end, in the middle
        self.assertLess(abs(v), 0.3)
        self.assertEqual(round(throne.turn) % 360, round(layout.facing("back")) % 360)  # it looks at those who come in
        sides = sorted(round(f.of(thing.x, thing.y)[1], 1) for thing in by("long table"))
        self.assertEqual(sides, sorted(-v for v in sides))  # as many on the one side as on the other
        for seat in by("bench"):
            table = min(by("long table"), key=lambda one: math.dist((one.x, one.y), (seat.x, seat.y)))
            look = space.looking(seat.turn + 180)
            self.assertGreater(look[0] * (table.x - seat.x) + look[1] * (table.y - seat.y), 0.2)
        for plate in by("plate"):
            self.assertAlmostEqual(plate.up, by("long table")[0].piece.high)
        self.assertTrue(all(thing.low >= 1.5 for thing in by("banner")))

    def test_who_comes_in_looks_at_the_end_of_a_hall(self):
        for words in ("a throne room", "a royal dining hall", "a throne room, a kitchen, two bedrooms"):
            plan, _, _ = self.planned(words, 14, 14)
            layout = next(one for one in plan.layouts.values() if one.kind in ("throne room", "dining hall"))
            x, y, way = layout.room.doors[0]
            self.assertEqual(way, layout.frame.ahead, words)
            self.assertLess(layout.frame.of(x, y)[0], 0.3 * layout.frame.long, words)

    def test_furniture_belongs_to_the_users_world(self):
        plan, area, _ = self.planned("one large chamber, empty")
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        style = lambda words, *lines: interiors.furnish(ground, tiles, (), words, store=furniture.Store()).style
        self.assertEqual(style("a tavern"), "plain")
        with mock.patch.object(worlds, "now", lambda area="": worlds.World("test", worlds.lines_in("people are dwarves"))):
            self.assertEqual((style("a tavern"), style("a poor tavern")), ("dwarf", "poor"))  # what was said itself counts more
        worlds.taken.clear()

    def test_every_kind_of_room_in_every_style(self):
        plan, area, _ = self.planned("one large chamber, empty")
        ground = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE)
        doors, store = [jobs.spot_of(door)[:2] for door in plan.drv.check.fields(f"{area}.git", "Door List")], furniture.Store()
        self.assertEqual(plan.layouts, {})  # it was to be empty
        for n, (_, recipe) in enumerate(interiors.ROOMS):
            style = [*furniture.LIKE][n % len(furniture.LIKE)]
            with self.subTest(recipe=recipe.__name__, style=style):
                layout = interiors.furnish(ground, plan.shaped.rooms[self.largest(plan)], doors, style, store=store, recipe=recipe)
                self.assertGreater(len(layout.things), 5)
                self.assertLessEqual(len(layout.things), layout.most)
                self.well(layout)
                self.assertIn("open floor", placed.spots(layout))

    def test_named_furniture_stands_where_it_was_said(self):
        _, _, layout, said = self.hall("a royal dining hall with two statues beside the throne, a chest in the corner, no rugs")
        self.assertNotIn("NO ROOM", said)
        things, throne = layout.things, next(thing for thing in layout.things if thing.role == "throne")
        near = sorted(math.dist((throne.x, throne.y), (thing.x, thing.y)) for thing in things if thing.role == "statue")
        self.assertLess(near[1], 3)
        self.assertFalse({"rug", "round rug", "runner"} & {thing.role for thing in things})
        self.assertTrue(any(thing.role == "chest" for thing in things))

    def test_things_stand_in_a_circle(self):
        """"Three wagons stand in a circle" stood in a row, and nobody heard the circle"""
        _, _, layout, said = self.hall("a hall with five barrels in a circle")
        spots = [(thing.x, thing.y) for thing in layout.things if thing.role == "barrel"]
        self.assertEqual((len(spots), fittings.is_ring(spots)[0]), (5, "there"))
        for spots, state in (([(0, 0), (4, 0), (8, 0)], "wrong"), ([(0, 0), (4, 0)], "wrong"), ([(3, 0), (0, 3), (-3, 0), (0, -3)], "there")):
            self.assertEqual(fittings.is_ring(spots)[0], state, spots)

    def test_a_stage_stands_where_all_can_see_it(self):
        """It stood beside the door in the entrance hall"""
        _, _, layout, said = self.hall("a theater with a stage", wide=14, high=14)
        stage, f = next((thing for thing in layout.things if thing.role == "stage"), None), layout.frame
        if stage is None:
            self.assertTrue(interiors.extra(layout, "barrel", 1, "stage"))
            stage = layout.things[-1]
        u, v = f.of(stage.x, stage.y)
        self.assertGreater(u, 0.6 * f.long, said)
        self.assertEqual(round(stage.turn) % 360, round(layout.facing("back")) % 360)

    def test_a_number_that_was_said_holds(self):
        """A treasury brings chests by itself: "three chests" were over twenty"""
        for words, roles, many in (("a treasury with three chests", ("chest",), 3), ("a treasury with three chests in the corner", ("chest",), 3), ("a guest room with two beds", ("bed", "large bed", "bunk"), 2), ("a royal bedroom with one bed", ("bed", "large bed", "bunk"), 1),
                                   ("a royal throne room with one throne, two statues beside the throne", ("statue", "great statue"), 2), ("a crypt with three coffins", ("coffin", "tomb"), 3), ("a crypt with two sarcophagi", ("coffin", "tomb"), 2), ("a library with 6 bookcases", ("bookcase",), 6), ("a tavern with ten stools", ("stool",), 10),
                                   ("a tavern with two round tables and a pair of barrels", ("round table", "long table", "table"), 2), ("a tavern with two round tables and a pair of barrels", ("barrel", "barrels", "keg"), 2), ("a study with one chair", ("chair",), 1),
                                   ("a dining hall with two long tables with six chairs", ("chair",), 6), ("a dining hall with two long tables with six chairs", ("long table",), 2), ("a storage room with exactly 4 crates", ("crate",), 4)):
            with self.subTest(words=words, roles=roles):
                _, _, layout, said = self.hall(words)
                self.assertEqual((sum(thing.role in roles for thing in layout.things), "NO ROOM" in said), (many, False), said)
                self.well(layout)
        for words, role, more in (("a treasury", "chest", 6), ("a treasury with a chest", "chest", 6), ("a treasury with a few chests", "chest", 6), ("a throne room with one throne", "statue", 2)):  # no number, or that of another thing
            self.assertGreaterEqual(sum(thing.role == role for thing in self.hall(words)[2].things), more, words)
        plan, area, layout, _ = self.hall("a treasury with two chests, two statues")
        self.assertGreater(sum(thing.role not in ("chest", "statue") for thing in layout.things), 12)  # it stays a treasury
        for words, others in (("a tavern with ten stools", "stool"), ("a crypt with four chambers, three coffins", "coffin")):  # said of all the place: in the room that it is about, and in no other
            layouts = [layout for (_, n), layout in self.planned(words)[0].layouts.items()]
            many = [sum(thing.role == others for thing in layout.things) for layout in layouts]
            self.assertEqual((sorted(many)[:-1], max(many), layouts[many.index(max(many))].kind), ([0] * (len(many) - 1), 10 if others == "stool" else 3, "tavern" if others == "stool" else "crypt"), words)

    def test_words_for_furniture(self):
        roles = lambda words: [(ask.role, ask.more, ask.where) for ask in furniture.asked(words)]
        self.assertEqual(roles("a long table"), [("long table", False, "")])
        self.assertEqual(roles("chairs around the table"), [("chair", True, "beside table")])
        self.assertEqual(roles("bookshelves at the wall"), [("bookcase", True, "wall")])
        self.assertEqual(roles("three rows of desks"), [("desk", True, "rows 3")])  # nobody knew them, as "a painting of a desk" is no desk
        self.assertEqual(roles("a row of barrels, two long rows of wooden benches"), [("barrel", True, "rows 1"), ("bench", True, "rows 2")])
        self.assertEqual(roles("a row of barrels along the wall"), [("barrel", True, "wall")])
        self.assertEqual(furniture.rows_said("a row of six "), ("six ", 1))
        self.assertEqual(furniture.style_of("a hall for the goblins", "Castle"), "wild")
        self.assertEqual(furniture.style_of("", "Castle Hall"), "rich")
        self.assertEqual(furniture.style_seen(["plc_chair", "plc_thronegood", "tm_pl_postbed"]), "royal")
        self.assertEqual(furniture.style_seen(["plc_chair"]), "")
        for role, styles in furniture.ROLES.items():
            self.assertIn("*", styles, role)
            self.assertEqual(furniture.asked(furniture.CALLED[role].partition("|")[0].replace("s?", "").replace("?", "").partition("(")[0] or role)[:0], [])
        self.assertEqual(furniture.pick("gong=plc_gong", "royal", random.Random(1)), ("plc_gong", 1.0))
        self.assertTrue(furniture.serves("x0_librarydesk", "bar"))

    def test_wishes_for_a_room_that_is_there(self):
        rows = Pretend().blueprints("placeable")
        for words, recipe, asks, lost in (
                ("a royal dining hall", interiors.dining_hall, [], []), ("a throne room with two statues beside the throne", interiors.throne_room, [("statue", 2, "beside throne")], []),
                ("a chest for the storage room", None, [("chest", 1, "")], []), ("a kitchen table and four chairs", None, [("table", 1, ""), ("chair", 4, "")], []),
                ("an altar", None, [("altar", 1, "")], []), ("two benches beside the fireplace, a gong in the corner, without rugs", None, [("bench", 2, "beside fireplace"), ("gong=plc_gong", 1, "corner"), ("rug", 0, "")], []),
                ("eight tents around a big campfire", None, [("tent=my_tent", 8, "around campfire")], []), ("three tents stand beside the campfire", None, [("tent=my_tent", 3, "beside campfire")], []),  # the fire was known, and the tents were left out
                ("six chairs around a big table", None, [("chair", 6, "beside long table")], []), ("four benches around a campfire", None, [("bench", 4, "around campfire")], []), ("two unicorns beside a table", None, [], ["two unicorns"]),
                ("a blue unicorn", None, [], ["a blue unicorn"])):
            self.assertEqual(interiors.wished(words, rows), (recipe, asks, lost), words)

    def test_a_cart_and_a_fence_have_other_names_in_the_palette(self):
        rows = [{"resref": code, "path": ["Miscellaneous", name]} for code, name in (("PLC_EMPTYWAGON", "Wagon"), ("x3_plc_wagon", "Wagon"), ("x0_fencerural", "Rural Fence"))]
        for words, asks, lost in (("a cart", [("cart=plc_emptywagon", 1, "")], []), ("three old carts", [("cart=plc_emptywagon", 3, "")], []), ("two handcarts beside the inn", [("handcart=plc_emptywagon", 2, "")], []),
                                  ("a wagon", [("wagon=x3_plc_wagon", 1, "")], []), ("a fence", [("fence=x0_fencerural", 1, "")], []), ("a rural fence", [("rural fence=x0_fencerural", 1, "")], []),
                                  ("a fence around the well", [], ["a fence around the well"]), ("a palisade", [], ["a palisade"]), ("a cartload of junk", [], ["a cartload of junk"])):
            with self.subTest(words):
                self.assertEqual(interiors.wished(words, rows), (None, asks, lost))
        self.assertEqual(interiors.wished("a cart")[1:], ([], ["a cart"]))  # of a palette that has none
        for words in ("a palisade", "a fence around the well", "some iron railings"):
            self.assertTrue(interiors.FENCED.search(words), words)

    def test_what_rooms_without_a_name_become(self):
        goal = lambda title, said="", rooms_=3: mock.Mock(set=mock.Mock(title=title, called={}, terrains=("wall", "floor")), said=said, kinds={n: rooms.Kind("") for n in range(1, rooms_ + 1)},
                                                          rooms={n: set(range(n)) for n in range(1, rooms_ + 1)})
        self.assertEqual(interiors.recipes(goal("Mines and Caverns"), "Goblin Camp"), {3: interiors.den, 2: interiors.storage, 1: interiors.cavern})
        self.assertEqual(set(interiors.recipes(goal("Crypt"), "Tomb of the Kings").values()), {interiors.crypt})
        self.assertEqual(interiors.recipes(goal("Dungeon"), "Depths")[3], interiors.VARIED[""][0])
        self.assertEqual(set(interiors.recipes(goal("Crypt", "a dark crypt"), "The Silent Vault").values()), {interiors.crypt})  # thirty chests of gold stood there: what it is comes before how it is called
        self.assertIn(interiors.temple, interiors.recipes(goal("Dungeon", "a hall with a kitchen"), "Temple of the Moon").values())
        for words, name in (("an entrance, a hall, a library, a bedroom", "Old Crypt"), ("a kitchen, a hall, a bedroom", "Old Crypt")):  # rooms one after the other say nothing of the whole
            self.assertIs(interiors.for_what(goal("Crypt", words), name), interiors.crypt)

    def test_what_is_said_of_one_place_is_that_ones(self):
        """The smithy of a village with a temple was furnished as "a smithy, holy\""""
        goal = lambda said, interior=False, whole=(): SimpleNamespace(set=SimpleNamespace(interior=interior), said=said, kinds={1: rooms.Kind("a smithy", whole=whole)})
        for said, style in (("a village with a road, a bridge over a stream, an inn, a temple and a smithy", "plain"), ("a village with an inn, temple and smithy", "plain"),
                            ("a holy village with a smithy", "holy"), ("a temple in the woods with a well", "holy"), ("a village with a smithy, all shabby", "poor")):
            self.assertEqual(furniture.style_of(interiors.of_all(goal(said))), style, said)
        self.assertEqual(furniture.style_of(interiors.of_all(goal("", True, ("a keep with a chapel and a kitchen", "a keep")))), "plain")
        self.assertEqual(furniture.style_of(interiors.of_all(goal("", True, ("a holy keep with a kitchen", "a holy keep")))), "holy")

    # ---- rooms that are there already -------------------------------------------------------------------------------
    def test_what_the_user_calls_a_room_counts_first(self):
        """In a castle a prison lies on ground that is called "Guard room\""""
        kinds = {1: rooms.Kind("Guard room a prison", about="prison"), 2: rooms.Kind("Guard room a guard room"), 3: rooms.Kind("", ready=True)}
        goal = mock.Mock(set=mock.Mock(title="Castle", called={}, terrains=("wall", "rich")), said="", kinds=kinds, rooms={1: {1, 2}, 2: {1}, 3: {1}})
        self.assertEqual(interiors.recipes(goal, "Castle"), {1: interiors.prison, 2: interiors.barracks})

    def test_the_main_thing_finds_a_place_near_its_own(self):
        """A pillar stood where the bar belongs: it stands beside it, and the guests sit at it"""
        _, _, layout, _ = self.hall("a tavern")
        bar = next(one for one in layout.things if one.role == "bar")
        self.assertTrue([one for one in layout.things if one.role == "stool" and math.dist((one.x, one.y), (bar.x, bar.y)) < 3.5])
        room, store = layout.room, layout.store
        blocked = arrange.Layout(room, "plain", random.Random(1), store)
        spot = layout.frame.at(layout.frame.long - 2.6, 0)
        blocked.taken |= arrange.cells(*spot, 2.0, 2.0, 0)
        moved = blocked.key("bar", layout.frame.long - 2.6, 0, blocked.facing("back"))
        self.assertTrue(0.5 < math.dist((moved.x, moved.y), spot) < 8)

    def test_somebody_can_stand_behind_a_bar(self):
        """And the file says that this table is one, for the game has no bar and no counter"""
        for words, role in (("a tavern", "bar"), ("a shop", "counter")):
            plan, area, layout, _ = self.hall(words)
            thing, way = next((one, math.radians(one.turn)) for one in layout.things if one.role == role)
            far = thing.piece.deep / 2 + 0.6
            back = arrange.cells(thing.x - far * math.sin(way), thing.y + far * math.cos(way), 0.7, 0.7, thing.turn)
            others = set().union(*(arrange.cells(one.x, one.y, one.piece.wide, one.piece.deep, one.turn) for one in layout.things if one is not thing and not one.piece.flat and one.low < 1.2))
            self.assertLessEqual(back, layout.room.high.keys() - others, words)
            placed = load_gff(plan.drv.check.kept[f"{area}.git"])[0]["Placeable List"]
            it, = [one for one in placed if math.dist((float(one["X"]), float(one["Y"])), (thing.x, thing.y)) < 0.02]
            self.assertEqual((layout.store.standing(it)[1], next(iter(it["LocName"].entries.values()))), (role, role.capitalize()), words)  # and who points at it reads "Bar"

    def test_a_bar_without_room_behind_it_comes_all_the_same(self):
        _, _, layout, _ = self.hall("a tavern")
        narrow = arrange.Layout(layout.room, "plain", random.Random(1), layout.store)
        narrow.free = lambda those, at_wall=False: len(those) > 80  # the bar itself, but nothing as small as what is behind it
        self.assertEqual(narrow.key("bar", layout.frame.long - 2.6, 0, narrow.facing("back")).role, "bar")

    def test_a_market_has_tables_with_goods(self):
        """"A market" outdoors became a shop, with bookcases on the grass"""
        green = SimpleNamespace(set=SimpleNamespace(interior=False, called={}, terrains=("Grass",), title="Rural"), rooms={1: {(0, 0)}, 2: {(1, 0)}}, said="a village",
                                kinds={1: rooms.Kind("a market square with three stalls"), 2: rooms.Kind("a stable")})
        self.assertEqual(interiors.recipes(green, "Mill"), {1: interiors.market, 2: interiors.stable})
        plan, area, _ = self.planned("a large hall")
        tiles, store = plan.shaped.rooms[self.largest(plan)], furniture.Store()
        layout = interiors.furnish(walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), tiles, [], "plain", store=store, recipe=interiors.market)
        tables = [thing for thing in layout.things if thing.role == "side table"]
        self.assertGreaterEqual(len(tables), 3)
        self.assertTrue(all(any(thing.up > 0.3 and math.dist((thing.x, thing.y), (table.x, table.y)) < 1.2 for thing in layout.things if thing is not table) for table in tables))

    def test_a_planned_place_under_the_open_sky_is_furnished_as_one(self):
        """new_area put the benches of a village square at its edges, among the trees: it furnished it as if walls stood there, and only furnish knew better"""
        for interior, recipe, sky in ((False, False, True), (False, interiors.market, False), (True, False, False)):
            seen = []
            goal = SimpleNamespace(mood="", way_in=(), said="a village square", set=SimpleNamespace(interior=interior), rooms={1: {(0, 0)}},
                                   kinds={1: SimpleNamespace(ready=False, bare=False, said="a village square", whole=())})
            plan = SimpleNamespace(shown=lambda area: "Green", haks=lambda: (), bared=lambda *_: None, blueprints=lambda kind: (), layouts={},
                                   drv=SimpleNamespace(check=SimpleNamespace(kept={"a.are": b"", "a.git": b""})))
            with mock.patch.object(interiors, "recipes", lambda *_: {1: recipe}), mock.patch.object(interiors, "shared_out", lambda *_: ({1: [("bench", 4, "")]}, {})), \
                    mock.patch.object(interiors, "furnish", lambda *given, **more: seen.append(more.get("names"))), mock.patch.object(housing.walk, "Walk", lambda *_: None), \
                    mock.patch.object(housing, "load_gff", lambda data: ({}, "GIT ")):
                housing.in_place(plan, "a", goal)
            self.assertEqual([names is not None for names in seen], [sky], (interior, recipe))

    def test_under_the_open_sky_all_stands_around_one_middle(self):
        """The arch of a wedding, its benches and the table with the food each found a corner of their own. What everybody looks at stands at the far end now, the seats before it, and nothing else there"""
        plan, area, _ = self.planned("a very large hall", wide=14, high=14)
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        layout = interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=(("altar", 1, ""), ("bench", 4, ""), ("long table", 1, ""), ("barrel", 2, "")), names={})
        self.assertEqual(layout.missing, [])
        of = lambda role: [thing for thing in layout.things if thing.role == role]
        (altar,), heart = of("altar"), openair.heart(layout.room)
        self.assertTrue(4 < math.dist((altar.x, altar.y), heart) < 10, (altar, heart))
        self.assertLess(abs((altar.turn - openair.to_heart(altar.x, altar.y, heart) + 180) % 360 - 180), 1)
        before, cell = openair.Scene.before(altar.x, altar.y, altar.turn), layout.room.cell
        self.assertEqual({(len(of(role)), all((cell(thing.x, thing.y) in before) is there for thing in of(role))) for role, there in (("bench", True),)}, {(4, True)})
        self.assertEqual({round((thing.turn - altar.turn) % 360) for thing in of("bench")}, {180})  # they look at it
        self.assertFalse([thing for role in ("long table", "barrel") for thing in of(role) if cell(thing.x, thing.y) in before])
        self.well(layout)

    def test_around_something_is_a_ring_around_it(self):
        """Benches around a maypole of one's own stood somewhere, and "NOT as said" was told of them even where they stood right"""
        plan, area, _ = self.planned("a very large hall", wide=14, high=14)
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        put = lambda *asks, **more: interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=asks, names={}, **more)
        x, y = openair.heart(put(("chest", 1, "")).room)
        pole = arrange.Thing(furniture.Piece(furniture.SOMEBODY, (-1.5, -1.5, 0, 1.5, 1.5, 4.5), ()), furniture.SOMEBODY, x + 3, y, 0.0, 0.0, 0.0)
        benches = [thing for thing in put(("bench", 4, "around somebody"), him=pole).new if thing.role == "bench"]
        self.assertEqual(len(benches), 4)
        for one in benches:
            self.assertTrue(1.5 < math.dist((one.x, one.y), (pole.x, pole.y)) < 5, one)
            self.assertLess(abs((one.turn - openair.to_heart(one.x, one.y, (pole.x, pole.y)) + 180) % 360 - 180), 1)
        self.assertEqual([ask.where for ask in furniture.asked("benches around somebody")], ["around somebody"])

    def test_vegetables_are_no_tables(self):
        """A logbook is a book, and so a stall with vegetables got four tables with sixteen chairs"""
        self.assertEqual((furniture.ready_made("fresh vegetables"), furniture.ready_made("a worn logbook")), ("", "books"))
        for words, those in (("two bakery stalls and a stall with vegetables", [("market stall", 3)]), ("two market stalls", [("market stall", 2)]), ("a chest, a barrel and two chests", [("chest", 3), ("barrel", 1)])):
            self.assertEqual([(role, int(many)) for role, many, _ in interiors.wished(words)[1]], those, words)

    def test_between_the_houses(self):
        """"Lanterns hang between the houses" stood all four beside one house"""
        houses = [{"name": name, "covers": [(x, y)]} for name, x, y in (("House 1", 2, 2), ("House 2", 5, 2), ("Cottage", 8, 2), ("Well", 5, 5), ("Mill", 2, 13))]
        plan = mock.Mock(standing=lambda area: houses, land=lambda area: mock.Mock(set=mock.Mock(interior=False)), blueprints=lambda kind: [], shown=lambda area: "Green")
        spots = housing.between_houses(plan, "green")
        self.assertEqual(spots[:2], [(40.0, 25.0), (70.0, 25.0)])  # each with its neighbor, and not the first with the last across the one in the middle, nor with the mill far away
        self.assertEqual(len(spots), 6)
        kept, there = {"green.git": area_of()}, []
        plan.drv.check.kept = kept

        def put(plan, area, words, where, *_):
            x, y = map(float, where.split(", "))
            there[:] = [spot_of(one)[:2] for one in load_gff(kept["green.git"])[0]["Placeable List"]] + [(x, y) if x < 60 else (x, y + 20)]  # at the second spot is no room, and it would stand far away
            kept["green.git"] = area_of(*there)

        with mock.patch.object(housing, "into_room", put):
            said = "\n".join(housing.strung(plan, "green", "two lanterns hang between the houses"))
            self.assertRegex(said, "lantern near 40, 25; lantern near ")
            self.assertNotIn("near 70, 25", said)
            self.assertEqual(len(load_gff(kept["green.git"])[0]["Placeable List"]), 2)  # and the one far away is not left behind
            self.assertIsNone(housing.strung(plan, "green", "two lanterns beside the well"))

    def test_before_the_houses(self):
        """"Two torches before the houses" was not to be had, for torches hang on walls"""
        for words, role in (("two torches", "torch"), ("standing torches", "standing torch"), ("torches on poles", "standing torch"), ("lanterns on poles", "lantern"), ("a roast boar", "roast"), ("a boar head", "trophy")):
            self.assertEqual([ask.role for ask in furniture.asked(words)], [role], words)
        houses = [{"name": "House 1", "covers": [(3, 5)]}, {"name": "Cottage", "covers": [(6, 5), (6, 6)]}, {"name": "Well", "covers": [(8, 8)]}]
        root = gff.Struct(0xFFFFFFFF, **{"Door List": gff.List([gff.Struct(8, X=gff.Float(x), Y=gff.Float(y)) for x, y in ((32.3, 57.0), (63.0, 52.3), (85.0, 85.0))])})
        plan = mock.Mock(standing=lambda area: houses)
        plan.drv.check.files = lambda: {"green.git": packed(root, FileMagic(b"GIT "))}
        self.assertEqual(housing.before_houses(plan, "green"), [(30.7, 59.0), (65.0, 50.7), (30.7, 55.0), (61.0, 50.7)])  # each house first, and no well
        self.assertTrue(all(housing.BEFORE.search(words) for words in ("two torches before the houses", "lanterns burn in front of all the houses", "a bench outside the houses")))
        self.assertFalse(any(housing.BEFORE.search(words) for words in ("a bench before the house of the mayor", "lanterns between the houses")))

    def test_before_and_behind_one_house(self):
        """"Barrels before the inn" stood anywhere: "nobody and nothing there is known as the inn", which is a part of the ground"""
        root = gff.Struct(0xFFFFFFFF, **{"Door List": gff.List([gff.Struct(8, X=gff.Float(25.0), Y=gff.Float(20.5))])})
        plan = mock.Mock()
        plan.drv.check.files = lambda: {"green.git": packed(root, FileMagic(b"GIT "))}
        inn = {"Tag": "Inn", "X": 25.0, "Y": 25.0, "Covers": [(2, 2)], "Building": True}
        self.assertEqual(onground.front_of(plan, "green", inn["Covers"]), ((25.0, 20.5), (0, -1)))
        self.assertIsNone(onground.front_of(plan, "green", [(4, 4)]))
        with mock.patch.object(onground, "ground_of", lambda *_: mock.Mock(stands=lambda x, y: max(abs(x - 25), abs(y - 25)) > 5)):
            for how in ("before", "in front of", "outside", "at the door of"):
                spots = onground.spots_at(plan, "green", inn, how)
                self.assertTrue(len(spots) > 7 and all(y < 20 and 1.9 < abs(x - 25) < 5 for x, y in spots), (how, spots))  # and the door stays free
            for how in ("behind", "in the garden of"):
                self.assertTrue(all(y > 25 for _, y in onground.spots_at(plan, "green", inn, how)[:3]), how)
        sides = {how: [onground.on_that_side(plan, "green", inn, how, at) for at in ((23, 19), (20, 28), (25, 31))] for how in ("before", "in front of", "behind", "in the garden of", "outside", "beside")}
        self.assertEqual(sides, {"before": [True, False, False], "in front of": [True, False, False], "behind": [False, True, True], "in the garden of": [False, True, True], "outside": [True] * 3, "beside": [True] * 3})
        for words, said in (("barrels outside the inn", True), ("two barrels in the garden of the old inn", True), ("a bench in the back yard of the tavern", True), ("barrels outside the village", False), ("a guard outside the inn door", False), ("a bed in the middle of the inn", False)):
            self.assertEqual(bool(onground.AT_HOUSE.search(words)), said, words)

    def test_a_bed_takes_the_corner_that_has_room(self):
        """In a castle hall statues stood in the far corners. The bed stood 7 m from one of them, and the other two corners were empty"""
        plan, area, _ = self.planned("a large hall")
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        put = lambda there, *asks: interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=asks, there=there)
        first = put([], ("bed", 1, "corner"))
        f, bed = first.frame, first.new[0]
        far = lambda thing: min(math.dist(f.of(thing.x, thing.y), (u, v)) for u in (0, f.long) for v in (-f.broad / 2, f.broad / 2))
        full = f.at(f.long, f.broad / 2)
        taken = [bed._replace(x=full[0] + a, y=full[1] + b) for a in range(-8, 9) for b in range(-8, 9)]
        with mock.patch.object(arrange.Layout, "corner", lambda *_, **__: []):  # the corners of that hall are round, and none of them is a real one
            self.assertLess(far(put(taken, ("bed", 1, "corner")).new[0]), 5)
        self.assertEqual((arrange.near_to((0, 0), (3, 4)), arrange.near_to((0, 0), [(30, 4), (0, 2)])), (5, 2))

    def test_one_candle_on_the_table_is_one(self):
        """Each of six tables in a tavern got one, for "candles on the tables" are meant so"""
        plan, area, _ = self.planned("a large hall")
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        asks = lambda words: interiors.wished(words, ())[1]
        first = interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=(("table", 3, ""),))
        tables = [thing for thing in first.things if thing.role == "table"]
        self.assertEqual(len(tables), 3)
        for words, many in (("a candle on the table", 1), ("a book on the desk", 1), ("candles on the tables", 3)):
            made = interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=asks(words), there=tables).new
            self.assertEqual(len(made) >= many and (many > 1 or len(made) == 1), True, (words, made))

    def test_a_stage_in_the_open_is_a_thing(self):
        """Its room brought 65 pews onto the village green"""
        for words, one in (("a stage", True), ("a small wooden stage with a curtain", True), ("a table beside the stage", False), ("benches before the stage", False), ("two torches", False)):
            self.assertEqual(bool(housing.STAGE.match(words)), one, words)

    def test_what_is_asked_for_at_a_spot_stands_there(self):
        """Somebody clicks where a table with two stools shall be. The spot only said in which room: the table stood at its other end, and the stools somewhere else"""
        plan, area, _ = self.planned("a large hall")
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        put = lambda *asks, at=None: interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=asks, at=at)
        room = put(("chest", 1, "")).room
        middles = [room.spot(cell) for cell, far in sorted(room.away.items()) if far > 2.5]
        for spot in (middles[0], middles[len(middles) // 2], middles[-1]):
            with self.subTest(spot=spot):
                far = lambda thing: math.dist((thing.x, thing.y), spot)
                made = put(("round table", 1, ""), ("stool", 2, ""), at=spot).new
                self.assertLess(max(far(thing) for thing in made if thing.role == "round table"), 1)
                self.assertLess(max(far(thing) for thing in made if thing.role == "stool"), 2.5)
                self.assertLess(far(put(("chest", 1, ""), at=spot).new[0]), 1)

    def test_rows_of_desks_look_at_the_teacher(self):
        """"Three rows of desks" was refused, and the children had none to sit at"""
        plan, area, _ = self.planned("a large hall")
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        for recipe, asks in ((interiors.classroom, (("desk", 4, "rows 3"),)), (False, (("desk", 4, "rows 2"),)), (False, (("bench", 4, "rows 3"),))):
            layout = interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=recipe, asks=asks)
            role, many = asks[0][0], int(asks[0][2].split()[1])
            f, those = layout.frame, [thing for thing in layout.new if thing.role == role]
            deep = sorted(round(f.of(thing.x, thing.y)[0], 1) for thing in those)
            self.assertGreaterEqual(len({*deep}), many + (recipe is not False), asks)  # and the teacher's own
            self.assertFalse(layout.missing, asks)
            if role == "desk":
                self.assertGreaterEqual(sum(thing.role == "chair" for thing in layout.new), many, asks)
            if recipe:
                self.assertFalse([thing for thing in layout.new if thing.role == "bench"])  # they sit at desks
            self.well(layout)

    def test_pillars_stand_in_two_rows_along_the_room(self):
        """Six pillars for a temple stood in one heap, 1.5 m from each other, and "in two rows" didn't change it"""
        plan, area, _ = self.planned("a large hall")
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        statue = next(code for code, its in furniture.ROLE_OF.items() if its == "statue")
        for many, where in ((6, "along 2"), (8, "along 2"), (4, "along 1"), (6, "close 2"), (3, "close 1")):
            with self.subTest(many=many, where=where):
                layout, rows = interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=((f"thing={statue}", many, where),)), int(where[-1])
                at = [layout.frame.of(thing.x, thing.y) for thing in layout.new]
                self.assertEqual(len(at), many)
                lines = sorted({round(v, 1) for _, v in at})
                self.assertEqual(len(lines), rows)
                along = sorted({round(u, 2) for u, _ in at})
                self.assertEqual(len(along), many // rows)  # each has another one across the aisle
                apart = [b - a for a, b in zip(along, along[1:])]
                self.assertLess(max(apart) - min(apart), 0.1)
                self.assertTrue(min(apart) > 1.5 if where.startswith("along") else max(apart) < layout.new[0].piece.wide + 0.6, apart)
                self.assertFalse(rows == 2 and abs(lines[0] + lines[1]) > 0.2, lines)  # the aisle is in the middle

    def test_who_stands_along_an_aisle(self):
        plan, area, _ = self.planned("one large chamber, empty")
        n, git = self.largest(plan), plan.drv.check.kept[f"{area}.git"]
        for name, where in (("Cracked Pillar", "along 2"), ("Barrel", "close 2")):
            with mock.patch.object(plan, "blueprints", lambda kind: [{"resref": "mine", "path": ["Made", name]}]), mock.patch.object(interiors, "furnish", return_value=None) as asked:
                housing.stands(plan, area, git, n, "mine", 6, "rows 2")
                self.assertEqual(asked.call_args.kwargs["asks"], [("thing=mine", 6, where)])

    def test_a_room_is_what_it_is_for(self):
        """A teacher's room had twelve statues and four banners"""
        for words, recipe in (("a teacher's room", interiors.bedroom), ("the captain's quarters", interiors.bedroom), ("a room where the cook sleeps", interiors.bedroom), ("a cook's bedroom", interiors.bedroom),
                              ("a wizard's room", interiors.laboratory), ("the room of the dead", None), ("a kitchen where the cook works", interiors.kitchen)):
            self.assertIs(interiors.recipe_of(words), recipe, words)

    def test_stools_dont_stay_without_their_table(self):
        plan, area, _ = self.planned("a large hall")
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        put = lambda *asks: interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=asks)
        roles = lambda made: sorted(thing.role for thing in made.new if not thing.up)  # without the cups on it
        self.assertEqual(roles(put(("round table", 1, ""), ("stool", 2, ""))), ["round table", "stool", "stool"])
        with mock.patch.object(interiors.Layout, "round", lambda *_, **__: None):  # there is no room for it
            for asks in ((("round table", 1, ""), ("stool", 2, "")), (("round table", 1, ""), ("stool", 2, "beside round table"))):
                made = put(*asks, ("chest", 1, ""))
                self.assertEqual((roles(made), sorted(role for role, *_ in made.missing)), (["chest"], ["round table", "stool"]))
            self.assertEqual(roles(put(("stool", 2, ""))), ["stool", "stool"])  # who asks for nothing but stools gets them

    def test_several_of_a_thing_are_named_right(self):
        """An answer had told of "2 dummys" and "5 trophys" """
        self.assertEqual([furniture.some_of(word) for word in ("trophy", "bench", "box", "tray", "stairs", "weapon rack", "dish")], ["trophies", "benches", "boxes", "trays", "stairs", "weapon racks", "dishes"])
        things = [SimpleNamespace(role=role) for role in ("dummy", "dummy", "torch=wall", "torch=wall", "bed", "plate")]
        self.assertEqual(placed.in_words(things), "2 dummies, 2 torches, 1 bed")
        self.assertRegex(self.hall("a tavern with 60 tables")[3], r"NO ROOM was left for \d\d more tables\. Spots")

    def test_what_is_left_over_says_whether_some_stand_there(self):
        """"Has more: 2 nets" and "NO ROOM was left for 2 nets" were one answer"""
        made = SimpleNamespace(new=[SimpleNamespace(role="net")] * 2 + [SimpleNamespace(role="pillar=x3_plc_pillar2")], missing=[("net", 2, ""), ("throne", 1, ""), ("pillar=x3_plc_pillar2", 8, "")], tight=["pillar=x3_plc_pillar2"], cut=[])
        self.assertEqual(placed.left_over(made), "2 more nets, 1 throne, 8 more pillars")
        self.assertIn("past the pillar: a part", housing.barred(made)[0])  # no file name: nobody knows it by that

    def test_the_tables_of_the_tileset_get_seats(self):
        flat = lambda x1, y1, x2, y2, z: [("wood", [(x1, y1, z), (x2, y1, z), (x2, y2, z)]), ("wood", [(x1, y1, z), (x2, y2, z), (x1, y2, z)])]
        table = [(0.9, 1.0, (2.0, 2.0, 3.0, 3.0), (2.5, 2.5))]
        _, _, layout, _ = self.hall("a tavern")
        with mock.patch.object(space, "flats", lambda model, haks=(): table), mock.patch.object(space, "seats", lambda model, haks=(): []):
            tops = layout.room.tabletops()
            self.assertEqual(len(tops), len(layout.room.tiles))
            self.assertTrue(all(math.isclose(high, 0.9) and (wide, deep) == (1.0, 1.0) for _, _, high, wide, deep in tops))
            empty = arrange.Layout(layout.room, "plain", random.Random(1), layout.store)
            many = empty.own_tables()
            self.assertGreater(many, 0)
            self.assertLess(sum(one.role == "stool" for one in empty.things), 4 * many)  # an inn of 3 x 2 tiles had 61 stools, four at each, and the answer named three tables
            _, _, layout, said = self.hall("a tavern with four tables, a pair of kegs")
            own = int(re.search(r"stools[^\n]*, with seats at (\d+) tables? of the tileset", said)[1])
            self.assertEqual(own + sum(one.role == "round table" for one in layout.things), 4, said)  # those of the tileset count
        self.assertTrue({"stool", "candle"} <= {one.role for one in empty.things})
        for n in range(4):
            layout = self.hall(f"a tavern, plan {n + 1}")[2]
            self.assertLessEqual(sum(one.role == "round table" for one in layout.things), 4 + len(layout.room.tiles) // 2)
        with mock.patch.object(space, "flats", lambda model, haks=(): table), mock.patch.object(space, "seats", lambda model, haks=(): [(2.5, 1.5, 0.45, 0)]):
            self.assertEqual(layout.room.tabletops(), [])  # who sits there needs no other seat

    def test_what_things_stand_around_comes_along(self):
        """"Six chairs around a big table" brought six chairs. The table was missing, and "NOT as said" was told of the chairs"""
        for words, came in (("six chairs around a big table", "1 long table, 6 chairs"), ("two statues around a gong", "1 gong")):
            plan, area, _ = self.planned("one large chamber, empty")
            said = "\n".join(plan.fitted_out(area, words))
            self.assertIn(came, said)
            self.assertNotIn("NOT as said", said)
        self.assertIn("2 statues", said)
        plan, area, _ = self.planned("one large chamber, empty")
        self.assertRegex("\n".join(plan.fitted_out(area, "six chairs around the big table")), "NOT as said: no long table is there")  # of that one somebody spoke as if it was there

    def test_a_rug_lies_where_it_is_even(self):
        """In a desert no rug found room: it was tried only along the line from the way in to the far end, and dunes lay there"""
        plan, area, _ = self.planned("a very large hall", wide=9, high=9)
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        level = arrange.Layout.level
        put = lambda many: interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=[("rug", many, "")], names={})
        middle = put(1).new[0]
        with mock.patch.object(arrange.Layout, "level", lambda its, those: level(its, those) and all(abs(its.frame.of(*((n + 0.5) * space.STEP for n in cell))[1]) > 4 for cell in those)):
            self.assertEqual([one.role for one in put(1).new], ["rug"])
        self.assertLess(math.dist((middle.x, middle.y), openair.heart(put(1).room)), 3)
        self.assertEqual(len(put(3).new), 3)

    def test_big_things_stand_in_a_wide_ring(self):
        """Eight tents around a fire: four had no room, for the ring was as narrow as one of stools"""
        plan, area, _ = self.planned("a very large hall", wide=16, high=16)
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        put = lambda *asks, **more: interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=asks, names={}, **more)
        x, y = openair.heart(put(("chest", 1, "")).room)
        fire = arrange.Thing(furniture.Piece(furniture.SOMEBODY, (-0.5, -0.5, 0, 0.5, 0.5, 1), ()), furniture.SOMEBODY, x, y, 0.0, 0.0, 0.0)
        tents = put(("tent=my_tent", 6, "around somebody"), him=fire).new
        self.assertEqual(len(tents), 6)
        for one in tents:
            self.assertGreater(math.dist((one.x, one.y), (x, y)), 0.5 + 3.8 / 2 + 2.5)  # somebody sits between the fire and the tent
            self.assertLess(abs((one.turn - openair.to_heart(one.x, one.y, (x, y)) + 180) % 360 - 180), 1)  # and it opens towards the fire

    def test_what_comes_later_leaves_a_way_into_a_camp(self):
        """The weapon racks of an army stood right between its tents, and nobody got to the fire any more, nor to the four who sat there. Under the open sky nothing had asked for a way"""
        plan, area, _ = self.planned("a very large hall", wide=9, high=9)
        ground, tiles = walk.Walk(plan.drv.check.kept[f"{area}.are"], world.CAVE), plan.shaped.rooms[self.largest(plan)]
        for tents in (6, 8):
            layout = interiors.furnish(ground, tiles, [], "", store=furniture.Store(), recipe=False, asks=(("campfire", 1, ""), ("tent=my_tent", tents, "around campfire"), ("barrel", 4, "")), names={})
            self.assertEqual([sum(thing.role == role for thing in layout.new) for role in ("tent=my_tent", "barrel")], [tents, 4])
            layout.walked.follow(layout.things)
            self.assertEqual(sum(size >= arrange.PART for size in layout.walked.size.values()), 1, tents)  # all the ground hangs together

    def test_food_finds_its_table(self):
        """"Food" and "wine" went into the room that has no table, and there was no room for them, though the table stood next door"""
        plan, area, _ = self.planned("two chambers, empty")
        self.assertIn("No table was there, so one came along", plan.fitted_out(area, "food"))
        plan, area, _ = self.planned("two chambers, empty")
        for n in [n for n, tiles in plan.shaped.rooms.items() if len(tiles) > 3]:
            plan, area, _ = self.planned("two chambers, empty")
            plan.fitted_out(area, "a table", str(n))
            self.assertRegex(plan.fitted_out(area, "wine")[0], rf"room {n} of .* 1 bottle", n)

    def test_what_comes_later_leaves_the_way_to_the_altar_free(self):
        """A dining table stood across the aisle of a chapel, for that was the largest open floor"""
        plan, area, _ = self.planned("a great chapel")  # all of it is altar, pews and aisle
        with self.assertRaisesRegex(ValueError, "No room is left in room 2 of Test for long table, for the ways to the doors, an altar.*Take another room"):
            plan.fitted_out(area, "a long table")
        for words, goal in (("an altar at the head", "altar"), ("a throne at the head", "throne")):
            plan, area, _ = self.planned("one large chamber, empty")
            plan.fitted_out(area, words)
            said = "\n".join(plan.fitted_out(area, "a long table"))
            self.assertIn("1 long table", said)
            layout = plan.layouts[max(plan.layouts)]
            its, (x, y, way) = next(one for one in layout.things if one.role == goal), layout.room.doors[0]
            blocked = set().union(*(arrange.cells(one.x, one.y, one.piece.wide, one.piece.deep, one.turn) for one in layout.things if one.low < 1.2 and not one.piece.flat and one is not its))
            path = layout.path(layout.room.cell(x + 2 * way[0], y + 2 * way[1]), layout.room.cell(its.x, its.y), blocked)
            near = arrange.cells(its.x, its.y, its.piece.wide + 2, its.piece.deep + 2, its.turn)
            self.assertFalse(layout.broad([cell for cell in path if cell not in near]) & blocked - near, (words, said))

    def test_furniture_for_a_room_that_is_there(self):
        plan, area, _ = self.planned("one large chamber, empty")
        said = "\n".join(plan.fitted_out(area, "a throne at the head and two statues beside the throne"))
        self.assertRegex(said, r"OK, saved: room 2 of Test, middle at x \d+, y \d+, has more, royal: 1 throne, 2 statues\. Spots: throne")
        first = plan.drv.check.fields(f"{area}.git", "Placeable List")
        self.assertEqual(len(first), 3)
        said = "\n".join(plan.fitted_out(area, "a long table, four stools at the table, a gong in the corner, a blue unicorn"))
        self.assertIn("1 gong", said)
        self.assertIn("Not understood: a blue unicorn", said)
        layout = plan.layouts[area, 2]
        self.assertEqual(layout.old, 3)
        self.well(layout)
        self.assertEqual(plan.drv.check.fields(f"{area}.git", "Placeable List")[:3], first)  # what was there stays as it is
        with self.assertRaisesRegex(ValueError, "Nothing was changed"):
            plan.fitted_out(area, "a blue unicorn")

    def test_furniture_for_a_room_in_words(self):
        for where, room, part in (("along the walls of the last chamber", "the last chamber", "wall"), ("the last chamber, against the wall", "the last chamber", "wall"), ("in the corner", "", "corner"), ("in the middle of room 2", "room 2", "middle"),
                                  ("the bedroom", "the bedroom", ""), ("20, 30", "20, 30", "")):
            self.assertEqual(housing.part_of_room(where), (room, part), where)
        plan, area, _ = self.planned("a cave with three empty chambers", 14, 14)
        every = {n: tiles for n, tiles in plan.shaped.rooms.items() if len(tiles) > 1}
        room = lambda one: next((n for n, tiles in plan.shaped.rooms.items() if (int(one["X"] // TILE), int(one["Y"] // TILE)) in tiles), 0)
        stands = lambda: [(str(one["TemplateResRef"]), room(one)) for one in plan.drv.check.fields(f"{area}.git", "Placeable List")]
        chest = plan.fitted_out(area, "a chest", "each chamber")
        self.assertEqual((len(chest), sorted(n for _, n in stands())), (len(every), sorted(every)))
        plan.fitted_out(area, "two chests", "along the walls of the last chamber")
        self.assertEqual([n for _, n in stands()[len(every):]], [max(every)] * 2)
        first, *_, last = plan.in_order(area, plan.rooms_in(area))
        plan.fitted_out(area, "four chests", "the first and last chamber")
        self.assertEqual([n for _, n in stands()[len(every) + 2:]], [first] * 2 + [last] * 2)
        before = len(stands())
        for where in ("the ninth chamber", "the first and the ninth chamber"):
            with self.assertRaisesRegex(ValueError, r"^Test has no ninth chamber\. Rooms, their middle in meters: .*Nothing was changed\.$"):
                plan.fitted_out(area, "a chest", where)
        self.assertEqual(len(stands()), before)

    def test_spots_in_the_words_are_no_numbers_of_things(self):
        for words, found in (("a well at 20, 20\na campfire at 30, 20", [("a well", "20, 20"), ("a campfire", "30, 20")]), ("a table at 5.5, 7 and two chairs at (8, 7)", [("a table", "5.5, 7"), ("two chairs", "8, 7")]),
                             ("a chest", []), ("four stools at the bar", []), ("a well at 20, 20\nsix benches", [])):
            self.assertEqual(housing.at_spots(words), found, words)
        plan, area, _ = self.planned("a cave with three empty chambers", 14, 14)
        row, col = next(iter(next(tiles for tiles in plan.shaped.rooms.values() if len(tiles) > 3)))
        plan.fitted_out(area, f"a chest at {row * TILE + 5:g}, {col * TILE + 5:g}\na barrel at {row * TILE + 5:g}, {col * TILE + 5:g}")
        self.assertEqual(sorted(str(one["TemplateResRef"]) for one in plan.drv.check.fields(f"{area}.git", "Placeable List")), ["plc_barrel", "plc_chest1"])

    def test_something_new_stands_where_its_kind_belongs(self):
        """An altar at the far end, a chest at the wall. shelf.Planner.stands: for what a tool has just made"""
        plan, area, _ = self.planned("one large chamber, empty")
        n, git = self.largest(plan), plan.drv.check.kept[f"{area}.git"]
        rows = {role: next(code for code, its in furniture.ROLE_OF.items() if its == role) for role in ("altar", "chest")}
        named = [{"resref": code, "path": ["Made", role.title()]} for role, code in rows.items()]
        with mock.patch.object(plan, "blueprints", lambda kind: named):
            (altar,), now = housing.stands(plan, area, git, n, rows["altar"], 1)
            chests, later = housing.stands(plan, area, now, n, rows["chest"], 3)
            self.assertEqual(len(chests), 3)
            self.assertEqual([len(load_gff(data)[0]["Placeable List"]) for data in (git, now, later)], [0, 1, 4])  # each call knows what those before it have put there
            tiles = plan.shaped.rooms[n]
            self.assertTrue(all((int(x // TILE), int(y // TILE)) in tiles for x, y, _ in (altar, *chests)))
            made = plan.fitted_out(area, "an altar at the head")
            self.assertTrue(made)
            told = plan.drv.check.fields(f"{area}.git", "Placeable List")[0]
            self.assertLess(math.dist((told["X"], told["Y"]), altar[:2]), 3)

    def test_as_many_seats_as_were_asked_for(self):
        """A table alone brings chairs along, but "a table and two chairs" are two of them, opposite of each other"""
        for words, tables, seats in (("a table and two chairs", 1, 2), ("two chairs and a table", 1, 2), ("a long table with eight chairs", 1, 8), ("a table and six chairs", 1, 6), ("two tables with four chairs each", 2, 8),
                                     ("two tables and four chairs", 2, 4), ("a round table and three stools", 1, 3), ("a long table and two benches", 1, 2), ("a table and a stool", 1, 1), ("a long table with six chairs, a round table and three stools", 2, 9)):
            plan, area, _ = self.planned("one large chamber, empty")
            plan.fitted_out(area, words)
            layout = plan.layouts[area, 2]
            many = lambda roles: sum(thing.role in roles for thing in layout.new)
            self.assertEqual((many(interiors.TABLES), many(furniture.SEATS)), (tables, seats), words)
            self.well(layout)
            if seats == 2:
                (one, other), (table,) = ([thing for thing in layout.new if thing.role in roles] for roles in (furniture.SEATS, interiors.TABLES))
                self.assertLess(math.dist(((one.x + other.x) / 2, (one.y + other.y) / 2), (table.x, table.y)), 0.3, words)
        plan, area, _ = self.planned("one large chamber, empty")
        plan.fitted_out(area, "a table")  # nobody said how many: it is no table that stands there alone
        self.assertGreater(sum(thing.role == "chair" for thing in plan.layouts[area, 2].new), 1)
        self.assertEqual(interiors.sitting([("table", 1, ""), ("chair", 2, "corner")]), {})  # these stand somewhere else

    def test_the_king_sits_at_the_head_of_the_table(self):
        plan, area, layout, _ = self.hall("a dining hall")
        wood = next(one for one in layout.things if one.role == "armchair")
        said = "\n".join(plan.fitted_out(area, "a throne at the head of the table"))
        self.assertRegex(said, r"royal: 1 throne\. (?s:.*)Made way for it: 1 throne")  # the best chair of a plain hall is a throne of wood
        def seats(role):
            store = furniture.Store((), plan.drv.check.kept)
            things, _ = placed.standing(plan.drv.check.kept[f"{area}.git"], walk.Walk(plan.drv.check.kept[f"{area}.are"], plan.land(area).set, ()), store)
            return [one for one in things if one.role == role]
        king, = seats("throne")
        self.assertLess(math.dist((king.x, king.y), (wood.x, wood.y)), 0.6)
        self.assertEqual(round(king.turn), round(wood.turn))
        before = plan.drv.check.kept[f"{area}.git"]
        said = "\n".join(plan.fitted_out(area, "a throne"))
        self.assertIn("nothing to do", said)
        self.assertEqual(plan.drv.check.kept[f"{area}.git"], before)
        plan.fitted_out(area, "another throne")
        king, queen = seats("throne")
        self.assertLess(math.dist((king.x, king.y), (queen.x, queen.y)), 2.2)
        self.assertEqual(round(king.turn), round(queen.turn))

    def test_a_stone_bench_is_of_stone(self):
        """It was of wood, as the style of the room had it, and nobody said so"""
        codes = lambda layout, role: {thing.piece.code for thing in layout.things if thing.role == role}
        for words, role, code in (("a royal dining hall with two stone benches", "bench", "nw_plc_dwarfbnch"), ("a throne room with a wooden throne", "throne", "x0_thronewood"), ("a throne room with a golden throne", "throne", "plc_thronegood")):
            self.assertEqual(codes(self.hall(words)[2], role), {code}, words)
        self.assertIn("nw_plc_dwarftabl", codes(self.hall("a tavern with a stone table")[2], "table"))  # it has tables of its own, and none of them is this one
        plan, area, layout, _ = self.hall("a throne room with a throne of ice")
        self.assertEqual(codes(layout, "throne"), set())  # make_thing makes it, and it is the only one
        self.assertEqual(rooms.Wish("a hall with an iron chest and a bench", plan.shaped.set, 200).unknown, ["an iron chest"])

    def test_what_the_game_only_has_of_wood_is_left_to_make_thing(self):
        self.assertEqual(interiors.wished("an iron chest and a bench"), (None, [("bench", 1, "")], ["an iron chest"]))
        plan, area, _ = self.planned("two large chambers, empty", 16, 12)
        with self.assertRaisesRegex(ValueError, 'make_thing\\(what="an iron chest"'):
            plan.fitted_out(area, "an iron chest", "1")

    def test_two_thrones_in_a_new_hall(self):
        for words in ("a throne room with two thrones", "a royal dining hall with two thrones"):
            _, _, layout, _ = self.hall(words)
            king, queen = [one for one in layout.things if one.role == "throne"]
            self.assertLess(math.dist((king.x, king.y), (queen.x, queen.y)), 2.2, words)
            self.assertEqual(layout.missing, [])

    def test_furniture_is_shown_before_it_is_made(self):
        plan, area, layout, _ = self.hall()
        shown = []
        stage = mock.Mock(area=lambda *args, **more: shown.append(args) or "scene-1", person=lambda: "models/p.glb")
        numbers = mock.Mock(next=lambda: 7, get=lambda number: {"steps": [["furnish", {"area": "Test", "what": "a chest"}]]})
        with mock.patch.multiple(aurora_mcp, own_files=lambda: plan.drv.check.files(), module_haks=lambda: [], tileset_named=lambda name: plan.land(area).set, stage_for=lambda **_: stage,
                                 recipes=numbers, plans=mock.Mock(Plan=lambda files, haks, named: plan)):
            fitted = aurora_mcp.called_so("furnish", {"area": "Test", "what": "a gong in the corner"})
            scene, title, text, does = aurora_mcp.seen_area("Test", "", None, None, None, fitted=fitted)
            self.assertEqual((scene, title), ("scene-1", "Test"))
            self.assertTrue(text[0].startswith("Shown: ") and "1 gong" in text[0], text[0])
            self.assertEqual(does, [["furnish", {"area": area, "what": "a gong in the corner"}]])
            x, y, _, way = shown[0][5]
            u, v = layout.frame.of(x, y)
            self.assertTrue(0 < u < layout.frame.long / 2 and way == layout.frame.way("ahead") % 360)
            _, _, _, does = aurora_mcp.seen_area("", "", None, None, None, 6, fitted=fitted)  # a plan goes on
            self.assertEqual([step[1]["what"] for step in does], ["a chest", "a gong in the corner"])

    def test_barrels_are_furniture_although_the_game_gives_them_a_script(self):
        plan, area, _ = self.planned("one large chamber, empty")
        plan.fitted_out(area, "two barrels")
        root, kind = load_gff(plan.drv.check.kept[f"{area}.git"])
        self.assertEqual([str(one["OnDeath"]) for one in root["Placeable List"]], ["nw_o2_barrel"] * 2)
        root["Placeable List"][0]["OnDeath"] = gff.ResRef("my_trap")
        plan.kept(f"{area}.git", root, kind)
        said = "\n".join(plan.fitted_out(area, "a throne", anew=True))
        self.assertIn("1 thing that stood there is gone, 1 stays", said)
        self.assertEqual([str(one.get("OnDeath", "")) for one in plan.drv.check.fields(f"{area}.git", "Placeable List")][:1], ["my_trap"])

    def test_the_room_where_the_thing_is(self):
        """Whatever number was given: small models mix numbers up, not names"""
        plan, area, _ = self.planned("two large chambers, empty", 16, 12)
        every = plan.rooms_in(area)
        one, two = sorted((n for n in every if len(every[n][0]) > 3), key=lambda n: -len(every[n][0]))[:2]
        plan.fitted_out(area, "a throne", str(two))
        for where in (str(one), ""):
            said = "\n".join(plan.fitted_out(area, "a statue beside the throne", where))
            self.assertIn(f"room {two} of Test", said)
            self.assertEqual(f"In room {two}, for there is the throne" in said, bool(where))

    def test_who_sits_in_the_second_row_has_room_for_their_knees(self):
        """Two benches of a wedding stood half a meter apart, both looking the same way, so that the guests sat in one another"""
        _, _, layout, _ = self.hall()
        for style in ("plain", "rich"):
            empty = arrange.Layout(layout.room, style, random.Random(1), layout.store)
            benches = empty.near("bench", 6, 0, 4, 0)
            self.assertEqual(len(benches), 4)
            for one, other in itertools.combinations(benches, 2):
                aside = abs(one.x - other.x) if one.turn % 180 < 1 else abs(one.y - other.y)
                self.assertTrue(aside >= one.piece.wide - 0.1 or math.dist((one.x, one.y), (other.x, other.y)) >= 0.9, (style, one, other))

    def test_many_chairs_without_a_table_stand_in_rows(self):
        """Twenty chairs for a theater were heaped around the one stool that stood there"""
        for words in ("twelve chairs", "a stool", "ten more chairs"):
            plan, area, _ = self.planned("one large chamber, empty") if words == "twelve chairs" else (plan, area, None)
            plan.fitted_out(area, words)
        chairs = [one for one in plan.drv.check.fields(f"{area}.git", "Placeable List") if furniture.ROLE_OF.get(str(one["TemplateResRef"])) == "chair"]
        self.assertGreaterEqual(len(chairs), 18)
        rows = [collections.Counter((round(one[way], 1), round(one["Bearing"], 2)) for one in chairs) for way in ("X", "Y")]
        self.assertGreaterEqual(max(max(those.values()) for those in rows), 4)  # beside each other, and all look the same way
        spots = [(one["X"], one["Y"]) for one in chairs]
        self.assertGreater(min(math.dist(a, b) for a, b in itertools.combinations(spots, 2)), 0.55)

    def test_thirty_barrels_are_several_heaps(self):
        """Ten found a place, and nobody was told of the others"""
        plan, area, _ = self.planned("one large chamber, empty", 14, 14)
        plan.fitted_out(area, "thirty barrels")
        spots = [(one["X"], one["Y"]) for one in plan.drv.check.fields(f"{area}.git", "Placeable List")]
        self.assertGreaterEqual(len(spots), 20)
        heaps = []
        for spot in spots:
            near = [heap for heap in heaps if any(math.dist(spot, other) < 4 for other in heap)]
            heaps = [heap for heap in heaps if heap not in near] + [[spot, *itertools.chain(*near)]]
        self.assertGreaterEqual(len(heaps), 2, heaps)  # one heap of thirty closes a whole corner

    def test_what_is_asked_for_stands_in_the_room_that_the_place_is_named_after(self):
        """Chairs for the Abandoned Theater stood in its dressing room, since nobody had said which room"""
        for words in ("a small theater, a large dressing room", "a dressing room, a theater", "a large dressing room, a theater behind it"):
            with self.subTest(words):
                plan, area, _ = self.planned(words, 16, 12, name="Abandoned Theater")
                theater = next(n for n, name in plan.rooms_in(area).names.items() if "theater" in name)
                self.assertIn(f"room {theater} of Abandoned Theater", "\n".join(plan.fitted_out(area, "six old chairs")))

    def test_a_brewery_has_vats_and_a_fire(self):
        for words in ("a large brewery", "a large distillery"):
            with self.subTest(words):
                _, _, layout, _ = self.hall(words)
                roles = collections.Counter(thing.role for thing in layout.things)
                self.assertGreaterEqual(roles["vat"], 2, roles)
                self.assertTrue(roles["forge"] and roles["barrel"] >= 3, roles)
                self.well(layout)

    def test_a_dressing_room_has_mirrors_and_wardrobes(self):
        _, _, layout, _ = self.hall("a large dressing room")
        roles = collections.Counter(thing.role for thing in layout.things)
        self.assertTrue(roles["mirror"] and roles["wardrobe"] and roles["stool"], roles)
        self.assertFalse(roles["bed"])

    def test_a_house_with_a_room_behind_it_has_its_own_rooms_first(self):
        """"A tavern, a hidden room behind it" was the hidden room alone: the tavern counted as the name of the house. And a ready room has one door, so nothing can lie behind it"""
        for words, first in (("a tavern, a hidden room behind it", "taproom"), ("a manor, a hidden vault behind it", "grand hall"), ("a library, a hidden vault behind it", "library")):
            plan, area, said = self.planned(words, 16, 14)
            shown = re.findall(r"^(\d+)(?: \(way in\))?: ([^,]+), ", "\n".join(said), re.M)
            at = {name.lower(): int(n) for n, name in shown}
            self.assertEqual([name for name in sorted(at, key=at.get) if "exit" not in name], [first, next(name for name in at if "hidden" in name)], said)
            self.assertNotIn("furnished as an entrance", "\n".join(said))
            self.assertNotIn("NOT where", "\n".join(said))

    def test_a_room_keeps_the_name_of_the_wish(self):
        """The hall of the chief was called "Floor", and lay before the guard room that it should lie behind"""
        for words in ("a guard room and the hall of the chief behind it", "a guard room, two cells, the hall of the chief behind the guard room"):
            plan, area, said = self.planned(words, 16, 14)
            names = {n: roomsense.name_in(kind.called) for n, kind in plan.shaped.kinds.items()}
            room = {name: n for n, name in names.items()}
            self.assertLess(room["guard room"], room["hall of the chief"], said)
            self.assertIn(": Hall of the chief, about", "\n".join(said))
            self.assertNotIn("NOT where", "\n".join(said))
        self.assertEqual([one["said"] for one in rooms.Wish("a lair, their chief in the chief's hall, a hall of the chief", plan.shaped.set, 200).rooms if "chief" in one["said"]], ["a hall of the chief"])  # one hall, and not two

    def test_a_room_that_is_there_gets_a_name(self):
        plan, area, _ = self.planned("two large chambers, empty", 16, 12)
        one, two = sorted((n for n, (tiles, _) in plan.rooms_in(area).items() if len(tiles) > 3))[:2]
        self.assertIn("is called 'hall of the chief' now", plan.fitted_out(area, "the hall of the chief", str(two))[0])
        plan.fitted_out(area, "a throne room", str(one))
        which = plan.room_meant(area)
        self.assertEqual([which(words)[0] for words in ("the chief's hall", "the throne room")], [[two], [one]])
        plan.fitted_out(area, "a guard room", str(one), True)  # another room now
        self.assertEqual(plan.room_meant(area)("the guard room")[0], [one])
        with self.assertRaisesRegex(ValueError, "No furniture and no kind of room"):
            plan.fitted_out(area, "a hall of the chief", "")  # which one?

    def test_nothing_stands_before_what_is_opened(self):
        """A barrel stood right before the chest that was asked for with it: they didn't touch, and nobody could open it"""
        for wishes in (("a locked chest and a barrel",), ("a chest", "a barrel"), ("a barrel", "a chest"), ("a wardrobe and two crates",)):
            for spot in range(6):
                plan, area, _ = self.planned("one large chamber, empty", name=f"Test {spot}")
                layout_of = lambda: plan.layouts[area, self.largest(plan)]
                plan.fitted_out(area, "a table", str(self.largest(plan)))
                room = layout_of().room
                x, y = room.spot(sorted(room.high)[len(room.high) * (spot + 1) // 7])
                for words in wishes:
                    plan.fitted_out(area, words, f"{x:.1f}, {y:.1f}")
                things = layout_of().things
                (one,) = [thing for thing in things if thing.role in ("chest", "wardrobe")]
                way, far = math.radians(one.turn), (one.piece.deep + 0.6) / 2 + 0.1
                front = arrange.cells(one.x + far * math.sin(way), one.y - far * math.cos(way), one.piece.wide * 0.7, 0.6, one.turn)
                for other in things:
                    if other is not one and not other.piece.flat and other.low < 1.2:
                        self.assertFalse(front & arrange.cells(other.x, other.y, max(0.1, other.piece.wide - 0.2), max(0.1, other.piece.deep - 0.2), other.turn), f"{wishes} at {x:.1f}, {y:.1f}: {other.role} before the {one.role}")

    def test_the_room_may_stand_in_the_same_words(self):
        """"A bed in the last chamber" went into the largest room, and nothing said so"""
        plan, area, _ = self.planned("two large chambers, empty", 16, 12)
        which = plan.room_meant(area)
        first, last = (f"room {which(f'the {one} chamber')[0][0]}" for one in ("first", "last"))
        for words, those in (("a bed in the last chamber", [("a bed", last)]), ("two beds and a chest in room 1", [("two beds and a chest", "room 1")]), ("a chest in the corner of the first chamber", [("a chest", f"in the corner of {first}")]),
                             ("a bed in the first chamber, a chest in the last chamber", [("a bed", first), ("a chest", last)]), ("two statues beside the throne", []), ("a bed in the ninth room", [("a bed in ", "the ninth room")])):
            self.assertEqual(housing.in_rooms(words, which), those, words)
        self.assertIn(f"{last} of", "\n".join(plan.fitted_out(area, "a bed in the last chamber")))
        said = "\n".join(plan.fitted_out(area, "a chest in the first chamber, a table in the last chamber"))
        self.assertTrue(f"{first} of" in said and f"{last} of" in said, said)
        with self.assertRaisesRegex(ValueError, "no ninth room"):
            plan.fitted_out(area, "a bed in the ninth room")

    def test_what_was_said_of_other_rooms_does_not_go_along(self):
        """"A tavern with a bar, beds in the guest rooms" stood a bar into each guest room, and what was wanted in a room that isn't there went into another without a word"""
        plan, area, _ = self.planned("a tavern, a storeroom and two guest rooms, all of them empty", 22, 22)
        which = plan.room_meant(area)
        store, guests = (f"room {'&'.join(map(str, which(words)[0]))}" for words in ("the storeroom", "the guest rooms"))
        self.assertIn("&", guests)
        for words, those in (("beds in the guest rooms, a locked chest in the storeroom", [("beds", guests), ("a locked chest", store)]),
                             ("a tavern with a bar, tables and chairs, a fireplace, beds in the guest rooms, barrels and a locked chest in the storeroom",
                              [("a tavern with a bar, tables and chairs, a fireplace", ""), ("beds", guests), ("barrels and a locked chest", store)]),
                             ("a tavern with a bar, beds in the guest rooms", [("a tavern with a bar", ""), ("beds", guests)]),
                             ("a storeroom with shelves, two crates in the storeroom", [("a storeroom with shelves, two crates", store)]),
                             ("two beds, a table and a chest in the storeroom", [("two beds, a table and a chest", store)]), ("a bed, a table, and a chest in room 1, a rug in room 2", [("a bed, a table, and a chest", "room 1"), ("a rug", "room 2")])):
            self.assertEqual(housing.in_rooms(words, which), those, words)
        for words, missing in (("beds in the guest rooms, books in the library", "library"), ("a desk in the classroom", "classroom"), ("two altars in the torture room", "torture room")):
            with self.assertRaisesRegex(ValueError, f"[Nn]o .*{missing}.*Nothing was changed"):
                plan.fitted_out(area, words)
        plan, area, _ = self.planned("one large chamber, empty")  # the only room is the one that is meant, whatever it is called
        self.assertIn("1 stove", plan.fitted_out(area, "a stove in the kitchen")[0])

    def test_a_list_stays_together_without_an_and(self):
        """"A chest, a rug, a bed in room 2 and a table in room 3" stood the chest and the rug wherever there was room, and "a table in room 1, two chairs" forgot the room"""
        for words, those in (("a chest, a rug, a bed in room 2 and a table in room 3", [("a chest, a rug, a bed", "room 2"), ("a table", "room 3")]),
                             ("a chest, a bed in room 2, a table in room 3", [("a chest, a bed", "room 2"), ("a table", "room 3")]), ("a table in room 1, two chairs, a barrel", [("a table, two chairs, a barrel", "room 1")]),
                             ("a table in room 1, two chairs, a bed in room 2", [("a table", "room 1"), ("two chairs, a bed", "room 2")])):
            self.assertEqual(housing.in_rooms(words, lambda *_: ({}, 0)), those, words)

    def test_rooms_keep_their_numbers(self):
        with tempfile.TemporaryDirectory() as folder:
            book = Path(folder) / "data" / "rooms.json"
            known = roomsense.Known(book, "Castle")
            known["hall"] = {2: {(1, 1), (1, 2)}, 1: {(4, 4)}}
            roomsense.Known(book, "Village")["inn"] = {1: {(0, 0)}}
            again = roomsense.Known(book, "castle")
            self.assertEqual(dict(again), {"hall": {2: {(1, 1), (1, 2)}, 1: {(4, 4)}}})
            for n in range(40):
                roomsense.Known(book, f"other{n}")["x"] = {1: {(0, 0)}}
            self.assertEqual((len(known.all()), dict(roomsense.Known(book, "castle"))), (30, {}))
            book.write_text("broken", "utf-8")
            self.assertEqual(dict(roomsense.Known(book, "castle")), {})

    def test_what_stands_in_another_room_does_not_count(self):
        plan, area, _ = self.planned("two large chambers, empty", 16, 12)
        rooms_, _ = plan.rooms_in(area), None
        one, two = sorted((n for n in rooms_ if len(rooms_[n][0]) > 3), key=lambda n: -len(rooms_[n][0]))[:2]
        plan.fitted_out(area, "a throne", str(one))
        said = plan.fitted_out(area, "a chest", str(two))[0]
        self.assertNotIn("throne", said)
        self.assertEqual(plan.layouts[area, two].old, 0)
        self.assertIn("1 throne", plan.fitted_out(area, "a throne", str(two))[0])

    def test_a_full_hall_still_takes_more(self):
        """So much for one wish, not for all that ever stood there"""
        plan, area, layout, _ = self.hall()
        with mock.patch.object(arrange, "MOST", 10):
            self.assertGreater(len(layout.things), 10)
            self.assertIn("has more", plan.fitted_out(area, "a chest")[0])

    def test_only_plain_furniture_goes(self):
        plan, area, _ = self.planned("one large chamber, empty")
        plan.fitted_out(area, "a throne, a chest, two statues")
        root, kind = load_gff(plan.drv.check.kept[f"{area}.git"])
        root["Placeable List"][0]["OnUsed"] = gff.ResRef("sit_down")
        root["Creature List"] = gff.List([gff.Struct(4, XPosition=gff.Float(50), YPosition=gff.Float(50))])
        plan.kept(f"{area}.git", root, kind)
        said = "\n".join(plan.fitted_out(area, "a bedroom", anew=True))
        self.assertIn("3 things that stood there are gone, 1 stays: a script, a conversation or something in it", said)
        layout = plan.layouts[area, 2]
        self.assertEqual([thing.role for thing in layout.things if thing.role in ("throne", "chest", "statue")][:1], ["throne"])
        self.assertTrue(arrange.cells(50, 50, 1, 1) & layout.ways or (200, 200) not in layout.room.high)  # nobody gets a bed on their feet

    def test_what_is_fixed_in_place_stays_when_the_room_is_furnished_anew(self):
        """It was gone with the plain furniture, and nobody was told"""
        plan, area, _ = self.planned("one large chamber, empty")
        plan.fitted_out(area, "a throne, a chest, two statues")
        root, kind = load_gff(plan.drv.check.kept[f"{area}.git"])
        throne = next(one for one in root["Placeable List"] if "chair" in str(one["TemplateResRef"]) or "throne" in str(one["TemplateResRef"]))
        fixed.put(throne, "The throne", True)
        plan.kept(f"{area}.git", root, kind)
        said = "\n".join(plan.fitted_out(area, "a bedroom", anew=True))
        self.assertIn(f"3 things that stood there are gone\nFixed in place, so it stays: {throne['Tag']}", said)
        self.assertEqual([one for one in load_gff(plan.drv.check.kept[f"{area}.git"])[0]["Placeable List"] if fixed.is_so(one)], [throne])
        there = placed.standing(plan.drv.check.kept[f"{area}.git"], walk.Walk(plan.drv.check.kept[f"{area}.are"], plan.land(area).set, plan.haks()), furniture.Store(plan.haks(), plan.drv.check.kept))[0]
        self.assertIsNone(next(thing for thing in there if (round(thing.x, 1), round(thing.y, 1)) == (round(float(throne["X"]), 1), round(float(throne["Y"]), 1))).entry, "nothing better takes its place either")

    def test_which_room_is_meant(self):
        plan, area, _ = self.planned("a kitchen, a bedroom, a storage room", 14, 14)
        kinds = {kind: n for n, (_, kind) in plan.rooms_in(area).items()}
        self.assertEqual(set(kinds) & {"kitchen", "bedroom"}, {"kitchen", "bedroom"})
        self.assertEqual({n: tiles for n, (tiles, _) in plan.rooms_in(area).items()}, plan.shaped.rooms)  # numbered as they were told
        tiles = plan.shaped.rooms[kinds["bedroom"]]
        x, y = (sum(v) / len(tiles) * TILE + 5 for v in zip(*tiles))
        bed = next(thing for (_, n), layout in plan.layouts.items() for thing in layout.things if n == kinds["bedroom"] and "bed" in thing.role)
        for where in ("the bedroom", str(kinds["bedroom"]), f"room {kinds['bedroom']}", f"{bed.x:.1f}, {bed.y:.1f}"):
            self.assertEqual(plan.room_called(area, where)[0], kinds["bedroom"], where)
        self.assertEqual(plan.room_called(area, "", interiors.kitchen)[0], kinds["kitchen"])
        own = plan.in_order(area, plan.rooms_in(area))
        self.assertEqual(plan.room_called(area, "the last room")[0], own[-1])
        self.assertEqual(plan.room_called(area, "largest room")[0], max(own, key=lambda n: (len(plan.shaped.rooms[n]), -own.index(n))))
        for where in ("room 99", "the ballroom", "999, 3", "the ninth room"):
            with self.assertRaisesRegex(ValueError, "Nothing was changed"):
                plan.room_called(area, where)
        self.assertIn("kitchen at ", plan.rooms_told(plan.rooms_in(area)))
        for what, kind in (("two beds", "bedroom"), ("a stove", "kitchen")):
            self.assertIn(f"room {kinds[kind]} of", "\n".join(plan.fitted_out(area, what)))
        plan.drv.rooms = {area: {1: {(99, 99)}}}  # the area was changed since
        self.assertNotIn((99, 99), plan.rooms_in(area)[1][0])

    def test_one_of_the_users_own_pieces_is_known_by_its_look(self):
        store = furniture.Store()
        with mock.patch.object(walk, "model_of", lambda entry, haks=(): "plc_thronegood" if int(entry["Appearance"]) == CODES.index("my_seat") else CODES[int(entry["Appearance"])]):
            piece, role = store.standing(gff.Struct(9, TemplateResRef=gff.ResRef("kings_own"), Appearance=gff.Dword(CODES.index("my_seat"))))
        self.assertEqual((role, piece.code), ("throne", "plc_thronegood"))
        self.assertIsNone(store.standing(gff.Struct(9, TemplateResRef=gff.ResRef("x"), Appearance=gff.Dword(9999))))

    def test_a_thing_is_found_where_it_was_put(self):
        piece = furniture.Piece("plc_chair", (-0.2, -0.5, 0, 0.6, 0.3, 1), (), 90)
        for turn in (0, 37, 180, 300):
            told = arrange.Thing(piece, "chair", 12, 7, 1, 0.5, turn).told()
            again = arrange.Thing.placed(piece, "chair", told["x"], told["y"], told["z"], told["turn"], 1)
            for a, b in zip(again[2:], (12, 7, 1, 0.5, turn)):
                self.assertAlmostEqual(a, b, 1)

    def test_only_the_tiles_that_shall_change_do(self):
        """The door out of a house was in a ready-made piece, and the furnishing took it away"""
        plan, area, _ = self.planned("a chamber")
        way_in, room = plan.shaped.way_in, plan.shaped.rooms[self.largest(plan)]
        before = [dict(tile) for tile in plan.drv.check.fields(f"{area}.are", "Tile_List")]
        with mock.patch.object(placed, "bare", lambda land, tiles, haks=(): {min(room - way_in): (0, 1)}):
            plan.bared(area, plan.shaped, room)
        after = plan.drv.check.fields(f"{area}.are", "Tile_List")
        changed = [n for n, (a, b) in enumerate(zip(before, after)) if a != dict(b)]
        self.assertLessEqual(len(changed), 1)

    # ---- whole areas for the toolset -----------------------------------------------------------------------------------
    def test_an_area_is_complete(self):
        plan, area, _, _ = self.hall()
        files = whole.area_files(plan.drv.check.kept, area)
        self.assertEqual(sorted(files), [f"{area}.are", f"{area}.gic", f"{area}.git"])
        are, git, gic = (load_gff(files[f"{area}.{end}"])[0] for end in ("are", "git", "gic"))
        self.assertEqual(list(are)[:len(whole.ARE)], list(whole.ARE))
        self.assertEqual(str(are["ResRef"]), area)
        self.assertEqual({one.struct_id for one in git["Placeable List"]}, {9})
        self.assertEqual(len(gic["Placeable List"]), len(git["Placeable List"]))
        self.assertEqual(whole.differences(files[f"{area}.git"], files[f"{area}.git"]), [])
        root, kind = load_gff(files[f"{area}.git"])
        root["Placeable List"][0]["X"] = gff.Float(1.5)
        del root["Placeable List"][1:]
        out = io.BytesIO()
        gff.write(out, root, kind)
        self.assertRegex("; ".join(whole.differences(files[f"{area}.git"], out.getvalue())), r"Placeable List: 1 instead of \d+; Placeable List\[0\]\.X: 1.5 instead of ")

    def module(self, folder, areas=()):
        out = io.BytesIO()
        gff.write(out, gff.Struct(0xFFFFFFFF, Mod_ID=gff.VOID(b"abc"), Mod_Area_list=gff.List([gff.Struct(6, Area_Name=gff.ResRef(area)) for area in areas]), Mod_Entry_Area=gff.ResRef("")), FileMagic(b"IFO "))
        files = {"module.ifo": out.getvalue(), "keep.nss": b"void main() {}", **{f"{area}.are": b"old" for area in areas}}
        path = Path(folder) / "made_up.mod"
        with path.open("wb") as handle, erf.Writer(handle, FileMagic(b"MOD ")) as pack:
            for name, data in files.items():
                pack.add_file_data(name, data)
        return path, files

    def test_a_closed_module_gets_an_area(self):
        with tempfile.TemporaryDirectory() as folder:
            path, files = self.module(folder, ["old"])
            handover.into_module(path, {"new.are": b"ground", "new.git": b"things", "old.are": b"changed"}, ("new", 1.5, 2.5, 0, 0, 1))
            after = read_module(path)
            info = load_gff(after["module.ifo"])[0]
            self.assertEqual([str(one["Area_Name"]) for one in info["Mod_Area_list"]], ["old", "new"])
            self.assertEqual((str(info["Mod_Entry_Area"]), info["Mod_Entry_X"], info["Mod_Entry_Dir_Y"]), ("new", 1.5, 1))
            self.assertEqual((after["keep.nss"], after["old.are"], after["new.git"]), (files["keep.nss"], b"changed", b"things"))
            kept = path.read_bytes()
            with mock.patch.object(handover, "read_module", side_effect=[after, {}]), self.assertRaisesRegex(RuntimeError, "Nothing was changed"):
                handover.into_module(path, {"new.are": b"x"})
            self.assertEqual(path.read_bytes(), kept)
            self.assertEqual([one.name for one in Path(folder).iterdir()], ["made_up.mod"])

    def test_the_folder_where_the_toolset_has_the_module(self):
        with tempfile.TemporaryDirectory() as folder:
            path, files = self.module(folder, ["old"])
            self.assertIsNone(handover.folder_of(path, files))
            for name, info in (("temp0", files["module.ifo"]), ("temp1", b"broken")):
                (Path(folder) / name).mkdir()
                (Path(folder) / name / "MODULE.IFO").write_bytes(info)
                (Path(folder) / name / "Old.are").write_bytes(b"old")
            found = handover.folder_of(path, files)
            self.assertEqual(found.name, "temp0")
            handover.put(found, {"old.are": b"new", "old.git": b"things"})
            self.assertEqual(sorted((one.name, one.read_bytes()[:3]) for one in found.iterdir()), [("MODULE.IFO", files["module.ifo"][:3]), ("Old.are", b"new"), ("old.git", b"thi")])
            self.assertEqual(handover.loose(path, files), {"old.are": b"new", "old.git": b"things"})  # what isn't in the saved module yet

    def test_nothing_is_lost_in_a_module_that_cannot_be_saved(self):
        """Without an area the toolset saves none. What somebody made there goes into the file with the first area"""
        with tempfile.TemporaryDirectory() as folder:
            path, files = self.module(folder)
            self.assertEqual(handover.loose(path, files), {})
            (Path(folder) / "temp0").mkdir()
            info, kind = load_gff(files["module.ifo"])
            info["Mod_Tag"] = gff.CExoString("RENAMED")
            for name, data in (("module.ifo", packed(info, kind)), ("guard.utc", b"guard"), ("keep.nss", files["keep.nss"])):
                (Path(folder) / "temp0" / name).write_bytes(data)
            handover.into_module(path, handover.loose(path, files) | {"hall.are": b"ground"})
            after = read_module(path)
            info = load_gff(after["module.ifo"])[0]
            self.assertEqual((after["guard.utc"], str(info["Mod_Tag"]), [str(one["Area_Name"]) for one in info["Mod_Area_list"]]), (b"guard", "RENAMED", ["hall"]))

    def test_what_was_planned_comes_into_the_toolset(self):
        """The first area with the file of the module, others with an import, and those that are there through the toolset's folder"""
        plan, area, _, _ = self.hall()
        def job(areas, before, haks=()):
            work = jobs.Jobs.__new__(jobs.Jobs)
            work.haks, work.show_blueprints = lambda: haks, lambda folder: done.append("palette")
            work.drv = mock.Mock(module=Path("x.mod"), log_file=Path("log/x"), areas=lambda: areas, rooms={})
            work.shown = lambda name: name.title()
            work.drv.check.files = lambda: state[0]
            state[0], done = before, []
            put = lambda way: lambda files, *_, **__: (done.append((way, sorted(files))), state.__setitem__(0, {**state[0], **files}))[0]
            work.renewed = lambda between: between()
            work.any_area, work.imported, work.handed = lambda: done.append("open"), put("import"), put("folder")
            return done, lambda: work.brought(plan, area)
        def written(module, files, start):
            done.append(("file", sorted(files), start[0]))
            state[0] = files
        state = [{}]
        none = mock.patch.object(jobs, "FINISHES", [])  # without what other libraries add
        none.start()
        self.addCleanup(none.stop)
        patch = mock.patch.object(handover, "into_module", written)
        patch.start()
        self.addCleanup(patch.stop)
        names = [f"{area}.are", f"{area}.gic", f"{area}.git"]
        done, go = job([], {})
        self.assertRegex(go()[0], r"Players begin in Test at \d+\.\d, \d+\.\d, looking (north|east|south|west)")
        self.assertEqual(done, [("file", names, area)])
        done, go = job([], {}, ("rings",))  # what the hak has could not be listed before there was an area
        go()
        self.assertEqual(done, [("file", names, area), "open", "palette"])
        plan.drv.check.kept["guard.utc"] = packed(gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef("guard")), FileMagic(b"UTC "))
        done, go = job([], {})  # the first people of a new module: the toolset has to list them, or it can't raise their levels
        go()
        self.assertEqual(done, [("file", sorted([*names, "guard.utc"]), area), "open", ("import", ["guard.utc"])])
        del plan.drv.check.kept["guard.utc"]
        done, go = job(["old"], {"old.are": b"x"})
        self.assertEqual((go(), done), ([], ["open", ("import", names)]))
        done, go = job([area], {**whole.area_files(plan.drv.check.kept, area), f"{area}.git": plan.drv.check.kept[f"{area}.are"]})
        self.assertEqual((go(), done), ([], [("folder", names)]))

    def test_a_camp_beside_a_hill_stands_on_one_level(self):
        """The fire stood at the edge of the hill, with beds above the cliff and below it"""
        high = {(x, y): 5.0 if x >= 90 else (x - 80) / 2 if x > 80 else 0.1 * (y % 3) for x in range(130) for y in range(20)}  # a meadow that isn't quite even, a slope, and the hill
        room = lambda some=high: SimpleNamespace(high=dict(some), cell=lambda x, y: (int(x), int(y)))
        for up, those in ((False, lambda z: z < 1), (True, lambda z: z > 4)):
            its = room()
            interiors.on_one_level(its, up)
            self.assertEqual(its.high, {cell: z for cell, z in high.items() if those(z)}, up)
        self.assertEqual([round(one) for one in interiors.raised(room(), [SimpleNamespace(x=x, y=3) for x in (5, 100)])], [0, 5])
        for some, up in (({cell: z for cell, z in high.items() if cell[0] < 84}, True), ({cell: z for cell, z in high.items() if cell[0] < 93 and z != 5 or cell == (92, 0)}, True)):  # no hill, and one on which nothing has room
            its = room(some)
            interiors.on_one_level(its, up)
            self.assertEqual(its.high, some)
        for said, up in (("a camp on a hill", True), ("a camp on top of a snowy hill", True), ("a camp at the foot of a hill", False), ("a camp, a tower on a hill", False), ("a hill, a camp", False)):
            self.assertEqual(bool(rooms.CAMP_UP.search(said)), up, said)

    def test_what_a_room_brings_by_itself_leaves_a_way_too(self):
        """In one room of six the recipe shut a corner off: the bench of a judge from wall to wall, a row of chests"""
        ground = SimpleNamespace(set=SimpleNamespace(interior=True), ground=SimpleNamespace(haks=()), tile=lambda col, row: ("hall", 0, 0.0) if (col, row) == (0, 0) else None, walls=lambda *_: [])
        with mock.patch.object(space, "floor", lambda *_: [0.0] * space.CELLS ** 2):
            seen = []
            def recipe(a):
                a.stand("bookcase", 3, 6)
                seen.append((a.guards, a.stand("long table", 5, 5) is None, a.surely(lambda: a.stand("long table", 5, 5)), a.guards))
            with mock.patch.object(arrange.Layout, "closes", lambda self, those, seat=None: setattr(self, "refused", True) or True), mock.patch.object(space, "Space", lambda ground: ground):  # nothing leaves a way
                layout = interiors.furnish(ground, {(0, 0)}, [(5.0, 0.0)], "a study", recipe=recipe, store=furniture.Store())
        guarded, refused, table, still = seen[0]
        self.assertEqual((guarded, refused, still, layout.guards), (True, True, True, False))
        self.assertEqual([thing.role for thing in layout.new], ["long table"])  # what the room is about comes all the same
        self.assertIs(layout.new[0], table)
        for words in ("a tavern", "a treasury", "a courtroom", "a classroom", "a prison"):
            _, _, layout, _ = self.hall(words)
            before, after = arrange.Walked(layout.room), arrange.Walked(layout.room)
            before.follow([])
            after.follow(layout.things)
            starts = [(x + 2 * way[0], y + 2 * way[1]) for x, y, way in layout.room.doors]
            near = lambda walked: {number for cell, number in walked.of.items() if any(math.dist(layout.room.spot(cell), start) < 1.3 for start in starts)}
            was, now = near(before), {-1, *near(after)}
            lost = collections.Counter(after.of[cell] for cell, number in before.of.items() if number in was and after.of.get(cell, -1) not in now)
            self.assertLess(max(lost.values(), default=0), arrange.PART, words)


class Tools(unittest.TestCase):
    """The server's own tools with the shelf as it is: only the module and what the game would give are made up"""
    def setUp(self):
        Furnishing.setUp(self)
        self.there = {"old.are": b"x"}
        work = jobs.Jobs.__new__(jobs.Jobs)
        work.drv = mock.Mock(module=Path("x.mod"), log_file=Path("log/x"), areas=lambda: ["old"], rooms={})
        work.drv.check.files = lambda: dict(self.there)
        work.any_area, work.imported, work.handed, work.shown = lambda: None, lambda files, *_: self.there.update(files), self.there.update, str
        work.area, work.haks = str, tuple
        desk = SimpleNamespace(fast=True)
        for where, name, new in ((aurora_mcp, "jobs", lambda: work), (aurora_mcp, "session", mock.Mock(desktop=desk)), (aurora_mcp, "shown", str), (aurora_mcp, "tileset_by", lambda name: world.CAVE),
                                 (plans, "Plan", lambda files, *_: self.plan(files)), (handover, "folder_of", lambda *_: "temp0"), (handover, "put", lambda _, files: self.there.update(files))):
            patch = mock.patch.object(where, name, new)
            patch.start()
            self.addCleanup(patch.stop)

    def plan(self, files):
        made = Pretend()
        made.drv.check.kept.update({name: data for name, data in files.items() if data != b"x"})
        return made

    def test_new_area_plans_and_furnishes_its_rooms(self):
        said = aurora_mcp.new_area("The King's Hall", "tcave", 10, 10, rooms="a royal dining hall, a kitchen")
        self.assertIn("Made and saved: thekingshall", said)
        for room in (r"Room \d is furnished as a dining hall, royal", r"Room \d is furnished as a kitchen"):
            self.assertRegex(said, room)
        stands = load_gff(self.there["thekingshall.git"])[0]["Placeable List"]
        self.assertGreater(len(stands), 20)

    def test_the_area_says_that_rooms_made_it(self):
        with footprint.by(None):  # as each call of a tool begins
            aurora_mcp.new_area("The King's Hall", "tcave", 10, 10, rooms="a royal dining hall, a kitchen")
            self.assertEqual([one.split()[0] for one in footprint.worked], ["rooms"])
        self.assertRegex(footprint.found(self.there["thekingshall.are"]), r"\| rooms [\d.]+ \|")
        with footprint.by(None):
            self.assertEqual(footprint.worked, {})

    def test_furnish_changes_a_room_that_is_there(self):
        aurora_mcp.new_area("The Mine", "tcave", 10, 10, rooms="an empty cave with two chambers")
        before = len(load_gff(self.there["themine.git"])[0]["Placeable List"])
        said = aurora_mcp.furnish("themine", "a poor kitchen", "1")
        self.assertRegex(said, "room 1 of The Mine.* poor: .*stove")
        self.assertGreater(len(load_gff(self.there["themine.git"])[0]["Placeable List"]), before)

    def court(self, *people, rooms="a throne room"):
        """A hall with a throne, and these people in it: (name, x, y, where they look to, in degrees counterclockwise from south)"""
        for name in [name for name in self.there if name.startswith("thecourt.")]:
            del self.there[name]
        aurora_mcp.new_area("The Court", "tcave", 10, 10, rooms=rooms)
        root, kind = load_gff(self.there["thecourt.git"])
        root["Creature List"] = gff.List([gff.Struct(4, FirstName=creatures.text(name), LastName=creatures.text(""), Tag=gff.CExoString("X"), TemplateResRef=gff.ResRef("x"), XPosition=gff.Float(x), YPosition=gff.Float(y),
                                                     ZPosition=gff.Float(0), XOrientation=gff.Float(math.sin(math.radians(turn))), YOrientation=gff.Float(-math.cos(math.radians(turn)))) for name, x, y, turn in people])
        self.there["thecourt.git"] = packed(root, kind)
        self.stood = self.stands()

    def stands(self):
        """[(role, x, y, z)]"""
        return [(furniture.ROLE_OF.get(str(one["TemplateResRef"]), ""), float(one["X"]), float(one["Y"]), float(one["Z"])) for one in load_gff(self.there["thecourt.git"])[0]["Placeable List"]]

    def added(self, what, **more):
        """(what furnish says, what is there now and wasn't before)"""
        before, said = self.stands(), aurora_mcp.furnish("thecourt", what, **more)
        return said, [one for one in self.stands() if one not in before]

    def somewhere(self):
        """The middle of the largest room"""
        aurora_mcp.new_area("The Court", "tcave", 10, 10, rooms="an empty cave with one chamber")
        n, tiles, _ = self.plan(self.there).room_called("thecourt", "")
        spots = [((x + 0.5) * TILE, (y + 0.5) * TILE) for x, y in tiles]
        middle = [sum(v) / len(spots) for v in zip(*spots)]
        return min(spots, key=lambda one: math.dist(one, middle))

    def test_a_courtroom_has_a_high_table(self):
        """It was furnished as a throne room, or in a town as a living room"""
        self.court(rooms="a courtroom")
        those = [one[0] for one in self.stands()]
        self.assertEqual((those.count("long table"), those.count("throne"), those.count("armchair") + those.count("chair") > 1, those.count("bench") > 3), (1, 0, True, True), those)  # one for the judge, one for the scribe

    def test_what_hangs_behind_somebody_hangs_there(self):
        """furnish said OK, and the painting hung 40 m from the judge"""
        x, y = self.somewhere()
        for turn, (dx, dy) in ((0, (0, 1)), (90, (-1, 0)), (180, (0, -1)), (270, (1, 0))):
            for words, more in (("a painting hangs behind Judge Harrow", {}), ("a painting", {"where": "behind Harrow"})):
                self.court(("Judge Harrow", x, y, turn), rooms="an empty cave with one chamber")
                said, new = self.added(words, **more)
                self.assertEqual([one[0] for one in new], ["painting"], said)
                ahead, aside = (new[0][1] - x) * dx + (new[0][2] - y) * dy, abs((new[0][1] - x) * dy) + abs((new[0][2] - y) * dx)
                self.assertTrue(ahead > 0 and aside <= interiors.ASTRAY or "NOT as said" in said, (turn, new, said))
            if "NOT as said" not in said:
                self.assertRegex(self.added("a painting hangs behind the judge Harrow")[0], "has that already")  # asked for once more, a second one hung there

    def test_a_table_before_somebody_stands_before_them(self):
        x, y = self.somewhere()
        self.court(("Judge Harrow", x, y, 0), rooms="an empty cave with one chamber")
        said, new = self.added("a high table before Judge Harrow")
        self.assertEqual([one[0] for one in new], ["long table"], said)  # and no chairs for fourteen
        self.assertLess(math.dist(new[0][1:3], (x, y)), 3)
        self.assertLess(new[0][2], y)

    def test_beside_a_thing_that_has_no_role(self):
        """A gong, a maypole or a stage of one's own was "nobody and nothing there" """
        x, y = self.somewhere()
        gong = self.added("a gong", where=f"{x}, {y}")[1][0][1:3]
        said, new = self.added("a barrel beside the gong")
        self.assertNotIn("NOT as said", said)
        self.assertLess(math.dist(new[0][1:3], gong), 3, said)

    def test_a_place_that_nobody_knows_is_told(self):
        self.court()
        said, new = self.added("a painting hangs behind the dragon")
        self.assertEqual(len(new), 1)
        self.assertRegex(said, "NOT as said: nobody and nothing there is known as 'the dragon'")
        self.assertRegex(self.added("two bookcases behind the bed")[0], "NOT as said: no bed is there")
        self.assertNotIn("NOT as said", self.added("two candelabras beside the throne")[0])

    def test_above_the_fireplace(self):
        """It hung at the other end of the hall, and a second fireplace was built"""
        self.court(rooms="a study")
        said, _ = self.added("a portrait of the late master Corwin hangs above the fireplace")
        fires = [one for one in self.stands() if one[0] == "fireplace"]
        self.assertEqual(len(fires), 1, said)
        picture = min((one for one in self.stands() if one[0] == "painting"), key=lambda one: math.dist(one[1:3], fires[0][1:3]))  # one that hangs there already is it, too
        self.assertLess(math.dist(picture[1:3], fires[0][1:3]), 1.5)
        self.assertNotIn("NOT as said", said)

    def test_a_thing_for_no_room_comes_into_one_and_not_into_the_way_out(self):
        """A cage for a jail stood in its Corridor Exit, for all the rooms of a castle are ready-made ones and that was the first"""
        self.court()
        plan, names = self.plan(self.there), {(0, 0): "Corridor Exit", (2, 2): "Stone Room", (4, 4): "Jail Room"}
        land = SimpleNamespace(fixed=names, set=SimpleNamespace(interior=True))
        every = {n: ({tile}, name.lower()) for n, (tile, name) in enumerate(names.items(), 1)}
        with mock.patch.object(plan, "land", lambda area: land), mock.patch.object(plan, "rooms_in", lambda area, things=None: every):
            self.assertEqual(plan.room_called("thecourt", "")[0], 2)
            self.assertEqual(plan.room_called("thecourt", "1")[0], 1)
            every = {1: every[1]}  # nothing but the way out is there
            self.assertEqual(plan.room_called("thecourt", "")[0], 1)

    def test_a_thing_for_no_room_comes_to_the_one_where_it_belongs(self):
        """A cage came into the largest room, and two beds into the chapel, for a ready-made bedroom was left out before anybody looked"""
        self.court()
        plan, names = self.plan(self.there), {(0, 0): "Corridor Exit", (2, 2): "Kitchen Room", (4, 4): "Stone Room", (6, 6): "Jail Room"}
        land, homes = SimpleNamespace(fixed=names, set=SimpleNamespace(interior=True)), lambda role: interiors.rooms_for([("table", 1, ""), (role, 1, "")])[1]
        every = roomsense.Rooms({n: ({tile}, name.lower()) for n, (tile, name) in enumerate(names.items(), 1)}, {3: "guard room"})
        with mock.patch.object(plan, "land", lambda area: land), mock.patch.object(plan, "rooms_in", lambda area, things=None: every):
            self.assertEqual([plan.room_called("thecourt", "", homes=homes(role))[0] for role in ("cage", "stove", "altar", "table")], [4, 2, 2, 2])  # no chapel is there
            self.assertEqual(plan.room_called("thecourt", "3", homes=homes("cage"))[0], 3)
            del every[4]
            self.assertEqual(plan.room_called("thecourt", "", homes=homes("cage"))[0], 3)  # the guard room, by the name that was given

    def test_what_hangs_behind_a_thing_hangs_in_line_with_it(self):
        """It hung 2.5 m to the side, for a banner that nobody had asked for was there first, furnish said OK and the check said wrong"""
        def seen(said):
            entries = load_gff(self.there["thecourt.git"])[0]["Placeable List"]
            throne, *_ = [one for one in entries if furniture.ROLE_OF.get(str(one["TemplateResRef"])) == "throne"]
            its = SimpleNamespace(x=float(throne["X"]), y=float(throne["Y"]), turn=math.degrees(float(throne["Bearing"])))
            far = min(interiors.aside((float(one["X"]), float(one["Y"])), its) for one in entries if furniture.ROLE_OF.get(str(one["TemplateResRef"])) == "painting")
            state = fittings.checks(demands.Demand("behind the throne", "thing", about="a painting"), self.there, ["thecourt"])[0]
            self.assertEqual((far <= 1.6, "NOT as said" not in said), (state == demands.THERE,) * 2, (far, said))
            return far
        self.court(rooms="a throne room with a painting behind the throne")
        self.assertLess(seen(""), 1.6)
        self.court()
        seen(self.added("a painting behind the throne")[0])
        said, new = self.added("a painting behind the throne")
        self.assertEqual(new, [], said)  # a second one would hang no better
        seen(said)
        self.court(rooms="one empty chamber")
        said, _ = self.added("a throne and a painting behind the throne")
        self.assertNotIn("nobody and nothing", said)
        seen(said)

    def test_nothing_stands_behind_the_way_out(self):
        """The door of a Corridor Exit stands 4 m before the end of its tile, and a barrel was put behind it"""
        flat = [0.0 if 12 <= n // space.CELLS < 28 else None for n in range(space.CELLS ** 2)]  # 4 m wide, from one side of the tile to the other
        def ends(door, *beyond):
            """From where to where the floor of the room goes, in meters. beyond: the tiles where the corridor goes on"""
            ground = SimpleNamespace(ground=SimpleNamespace(haks=()), tile=lambda col, row: ("corridor", 0, 0.0) if (col, row) in {(0, 0), *beyond} else None, walls=lambda *_: [])
            columns = [x for x, _ in space.Room(ground, {(0, 0)}, [door]).high]
            return min(columns) * space.STEP, (max(columns) + 1) * space.STEP
        with mock.patch.object(space, "floor", lambda *_: flat):
            self.assertEqual(ends((5.8, 5.0), (-1, 0)), (0, 6))
            self.assertEqual(ends((5.8, 5.0), (-1, 0), (1, 0)), (0, 10))  # a door between two rooms
            self.assertEqual(ends((9.9, 5.0), (-1, 0)), (0, 10))
            self.assertEqual(ends((8.8, 5.0), (-1, 0)), (0, 10))  # a doorstep, on which nothing is put
            self.assertEqual(ends((2.0, 5.0), (-1, 0)), (0, 10))  # 8 m of floor are a room

    def test_nothing_that_is_asked_for_cuts_off_a_part_of_the_room(self):
        """A desk between the globe and the wall closed the way to a pupil in the corner behind it"""
        ground = SimpleNamespace(ground=SimpleNamespace(haks=()), tile=lambda col, row: ("hall", 0, 0.0) if (col, row) == (0, 0) else None, walls=lambda *_: [])
        with mock.patch.object(space, "floor", lambda *_: [0.0] * space.CELLS ** 2):
            layout = arrange.Layout(space.Room(ground, {(0, 0)}, [(5.0, 0.0)]), "plain", random.Random(1), furniture.Store())
        thing = lambda role, x, y, wide, deep: SimpleNamespace(role=role, x=x, y=y, turn=0, low=0, piece=SimpleNamespace(wide=wide, deep=deep, flat=False))
        chair, gap = thing("chair", 5, 9, 0.6, 0.6), arrange.cells(8, 6, 3.6, 0.5)
        layout.things = [thing("bookcase", 3, 6, 6, 0.5), chair]
        self.assertFalse(layout.closes(arrange.cells(8, 3, 1, 1)))
        self.assertFalse(layout.closes(arrange.cells(1, 6.6, 1, 0.6)))
        self.assertEqual((layout.cut_off([chair]), layout.refused), ([], False))
        self.assertTrue(layout.closes(gap))
        self.assertTrue(layout.refused)
        layout.guards = True
        self.assertFalse(layout.free(gap))
        layout.guards = False
        self.assertTrue(layout.free(gap))
        layout.things.append(thing("desk", 8, 6, 3.6, 0.5))
        self.assertEqual(layout.cut_off([chair]), [chair])
        self.assertTrue(layout.closes(arrange.cells(8, 9, 1, 0.6), (8, 8)))  # who sits there would be behind it, too
        self.assertFalse(layout.closes(arrange.cells(8, 3, 1, 0.6), (8, 2)))

    def test_the_quick_look_finds_what_a_walk_through_the_room_finds(self):
        """A walk through a hall for each spot of a desk took 15 seconds. What is kept in mind instead has to say the same after each piece that comes or goes"""
        deal, room = random.Random(4), SimpleNamespace(spot=lambda cell: ((cell[0] + 0.5) * space.STEP, (cell[1] + 0.5) * space.STEP))
        room.away = space.Room.distances({(x, y): 0.0 for x in range(60) for y in range(48)})
        walked, things, seen = arrange.Walked(room), [], collections.Counter()

        def walk_through(solid):
            """The parts of the floor, each looked for from its first cell"""
            shut, out = {(x + dx, y + dy) for x, y in solid for dx in range(-2, 3) for dy in range(-2, 3)}, []
            left = {cell for cell, far in room.away.items() if far >= 0.5} - shut
            while left:
                todo = [left.pop()]
                for x, y in todo:
                    near = {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)} & left
                    left -= near
                    todo += near
                out.append(frozenset(todo))
            return out
        under = lambda thing: arrange.cells(thing.x, thing.y, thing.piece.wide, thing.piece.deep, thing.turn)
        for n in range(90):
            if n % 9 == 8:
                del things[deal.randrange(len(things))]
            else:
                things.append(SimpleNamespace(x=deal.uniform(0, 15), y=deal.uniform(0, 12), turn=deal.choice((0, 90, 0, 90, 30)), low=0, piece=SimpleNamespace(wide=deal.uniform(0.5, 5), deep=deal.uniform(0.4, 1), flat=False)))
            things = things[-14:]
            walked.follow(things)
            solid, parts = set().union(*map(under, things)), collections.defaultdict(set)
            for cell, number in walked.of.items():
                parts[number].add(cell)
            self.assertEqual({frozenset(part) for part in parts.values()}, {*walk_through(solid)}, n)
            self.assertEqual({number: len(part) for number, part in parts.items()}, {number: many for number, many in walked.size.items() if many}, n)
            new = arrange.cells(deal.uniform(1, 14), deal.uniform(1, 11), deal.uniform(0.5, 4), 0.8, deal.choice((0, 90, 45)))
            its = walked.parts(new)
            whole, after = its.whole(), walk_through(solid | new)
            for part, start in zip(whole, [run for _, run in its.starts] if len(whole) == len(its.starts) else ()):
                real = next(one for one in after if start[0] in one)
                self.assertEqual((its.size(part), its.near(part, room.spot(start[0]), 0.1)), (len(real), True), n)
                seen[len(whole)] += 1
            self.assertEqual(len(whole), len({one for one in after for _, run in its.starts if run[0] in one}), n)
        self.assertGreater(seen[2] + seen[3], 9, seen)
        self.assertEqual(walked.parts(set()).whole(), [])  # something so small that it covers nothing

    def test_the_same_words_twice_bring_nothing_twice(self):
        """An agent that wasn't sure sent its call again, and there were two of everything"""
        self.court(rooms="a storage room, a bedroom")
        self.added("a cage")
        with self.assertRaisesRegex(ValueError, "No room is left"):  # "has that already", it said of another one
            for _ in range(9):
                aurora_mcp.furnish("thecourt", "another cage")
        self.court(rooms="an empty cave with one chamber")
        before = dict(self.there)
        said, first = self.added("a cage and two chests")
        self.assertEqual(collections.Counter(one[0] for one in first), {"cage": 1, "chest": 2}, said)
        for words in ("a cage and two chests", "A cage  and two chests"):
            said, new = self.added(words)
            self.assertEqual(new, [], said)
            self.assertIn("nothing to do", said)
            self.assertIn(f"cage at {first[0][1]:.1f}, {first[0][2]:.1f}" if first[0][0] == "cage" else "cage at ", said)
        for words, many in (("another cage", 1), ("another cage", 1), ("two more chests", 2), ("a cage", 1)):  # and other words are another wish
            said, new = self.added(words)
            self.assertEqual(len(new), many, (words, said))
        self.there["thecourt.git"] = before["thecourt.git"]  # it was undone, or only shown
        self.assertEqual(len(self.added("a cage and two chests")[1]), 3)
        root, kind = load_gff(self.there["thecourt.git"])
        root["Placeable List"].remove(next(one for one in root["Placeable List"] if furniture.ROLE_OF.get(str(one["TemplateResRef"])) == "chest"))
        self.there["thecourt.git"] = packed(root, kind)
        said, new = self.added("a cage and two chests")
        self.assertEqual([one[0] for one in new], ["chest"], said)  # only what is gone
        self.assertEqual(self.added("a cage and two chests")[1], [])
        with mock.patch.dict(os.environ, {"AURORA_HAND": "1"}):
            self.assertEqual(len(self.added("a cage and two chests")[1]), 3)

    def test_a_full_room_says_what_is_wrong(self):
        self.assertEqual(housing.barred(SimpleNamespace(cut=[], tight=[])), [])
        self.assertIn("past the desk and the table:", housing.barred(SimpleNamespace(cut=[], tight=["desk", "table", "desk"]))[0])
        self.assertIn("to the chair at 1.0, 2.0.", housing.barred(SimpleNamespace(cut=[SimpleNamespace(role="chair", x=1, y=2)], tight=["desk"]))[0])
        self.court(rooms="a study")
        with mock.patch.object(arrange.Layout, "round", lambda *_, **more: None), self.assertRaisesRegex(ValueError, "No room is left"):  # it said that the chairs of the study were the table
            aurora_mcp.furnish("thecourt", "a round table with four chairs")

    def test_a_map_goes_where_a_wall_is_free(self):
        """All walls of the great hall of a guild were taken, and the map of the city was given up"""
        self.court(rooms="a storage room, a bedroom")
        real = housing.into_room

        def full(plan, area, words, where, *more, **others):
            if str(where) in ("", "1", "room 1"):
                raise ValueError("No room is left in room 1 of Test")
            return real(plan, area, words, where, *more, **others)
        with mock.patch.object(housing, "into_room", full):
            self.assertIn("so it hangs in this one", str(aurora_mcp.furnish("thecourt", "a map on the wall")))
            for what, where in (("a round table", ""), ("a map", "room 1")):  # a table isn't carried about, and who names a room means it
                with self.assertRaisesRegex(ValueError, "No room is left"):
                    aurora_mcp.furnish("thecourt", what, where)

    def pictures(self):
        return [(str(one["LocName"]), str(one["Description"]), float(one["X"]), float(one["Y"]), [int(one.get(key, 0)) for key in ("Static", "Useable")]) for one in load_gff(self.there["thecourt.git"])[0]["Placeable List"]
                if furniture.ROLE_OF.get(str(one["TemplateResRef"])) in furniture.IMAGES]

    def test_a_picture_has_the_name_of_whom_it_shows(self):
        """It hung there as "Painting", with the game's words about an exotic place, and nobody could point at it"""
        self.court(rooms="a study")
        self.added("a portrait of the late master Corwin hangs above the fireplace")
        fire = next(one for one in self.stands() if one[0] == "fireplace")
        named = [one for one in self.pictures() if " of " in one[0]]
        self.assertEqual([(name, text, can) for name, text, _, _, can in named], [("Portrait of the late master Corwin", "Portrait of the late master Corwin.", [0, 1])])
        self.assertLess(math.dist(named[0][2:4], fire[1:3]), 1.5)
        before = len(self.pictures())
        said, _ = self.added("a portrait of the young queen above the fireplace")  # one hangs there already
        self.assertIn("already has its name now: Portrait of the young queen", said)
        self.assertEqual((len(self.pictures()), [one[0] for one in self.pictures() if " of " in one[0]]), (before, ["Portrait of the young queen"]))
        self.added("three statues of dead kings along the walls")
        self.assertEqual([one[0] for one in self.pictures()].count("Statue of dead kings"), 3)

    def test_each_picture_of_a_new_place_is_in_its_room(self):
        self.court(rooms="an empty cave with a painting of a fish, a study with a portrait of Magda Vell above the desk and a statue of a lion")
        named = [one[0] for one in self.pictures() if " of " in one[0]]
        self.assertEqual(sorted(named), ["Painting of a fish", "Portrait of Magda Vell", "Statue of a lion"])

    def test_whom_it_shows_is_no_furniture(self):
        for words, names, roles in (("a picture of an old table, a bed", ["Picture of an old table"], ["painting", "bed"]), ("a statue of white marble and a suit of armour", [], ["statue"]),
                                    ("a portrait of the king and his queen and a chest", ["Portrait of the king and his queen"], ["painting", "chest"]), ("two paintings and a chair", [], ["painting", "chair"]),
                                    ("a great statue of Saint Aldric, the healer", ["Statue of Saint Aldric"], ["great statue"])):
            self.assertEqual(([name for _, name in furniture.shown(words)], [ask.role for ask in furniture.asked(words)]), (names, roles), words)
        self.assertEqual(interiors.wished("a portrait of the king and his queen")[2], [])

    def test_what_hangs_on_a_chimney_is_right_above_it(self):
        """The way was measured to the wall behind the chimney, and the answer said that it hangs 8 m from there"""
        self.court(rooms="a study")
        chimney = lambda layout, role, thing: layout.put(layout.piece(role, 0), thing.x, thing.y, thing.turn, role, 1.5)
        with mock.patch.object(arrange.Layout, "behind", lambda layout, thing: (50.0, 50.0)), mock.patch.object(arrange.Layout, "over", chimney):
            self.assertNotIn("NOT as said", self.added("a painting hangs above the fireplace")[0])

    def test_without_the_library_the_tool_says_so(self):
        with mock.patch.object(shelf, "PLANNERS", []), self.assertRaisesRegex(ValueError, "No library that is here plans rooms"):
            aurora_mcp.new_area("The Mine", "tcave", 10, 10, rooms="a cave")
        self.assertEqual([*self.there], ["old.are"])


if __name__ == "__main__":
    unittest.main()
