"""Tests of left and right in a room: which words mean a side of it, and which side that is. The rooms are made up, neither the game nor the toolset is needed"""
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
import furniture
import leftright
import space

NORTH, EAST, SOUTH, WEST = (0, 1), (1, 0), (0, -1), (-1, 0)


def room(wide, deep, *doors):
    """A room of so many meters whose southwest corner is at (0, 0). doors: (x, y, the way in)"""
    made = space.Room.__new__(space.Room)
    made.space, made.tiles, made.doors = mock.Mock(), set(), list(doors)
    made.high = {(x, y): 0.0 for x in range(int(wide / space.STEP)) for y in range(int(deep / space.STEP))}
    return made


class Words(unittest.TestCase):
    def test_a_room_lies_left_or_right_of_who_comes_in(self):
        """Seen from the door toward all the other rooms, whatever wall that door is in"""
        hall, one, other = {(4, y) for y in range(3, 7)}, {(1, 5), (1, 6)}, {(7, 5), (7, 6)}
        rooms = {1: {(4, 0)}, 2: hall, 3: one, 4: other}
        self.assertEqual([leftright.room_side(rooms, (4.5, 0.5), n) for n in (2, 3, 4)], ["middle", "left", "right"])
        around = {n: {(9 - x, 9 - y) for x, y in tiles} for n, tiles in rooms.items()}  # the same house, and one comes in from the north
        self.assertEqual([leftright.room_side(around, (5.5, 9.5), n) for n in (3, 4)], ["left", "right"])
        self.assertEqual(leftright.room_side({1: {(4, 0)}, 2: hall}, (4.5, 0.5), 2), "")  # beside nothing

    def test_which_words_mean_a_side_of_the_room(self):
        for words, side in (("on the left", "left"), ("at the right wall", "right"), ("on the left-hand side of the hall", "left"), ("against the right wall of the chapel", "right"), ("to the left", "left"), ("on the right side", "right"),
                            ("on the far left", "left"), ("along the left wall", "left")):
            self.assertRegex(words, rf"^{furniture.LIES}")
            self.assertEqual((furniture.part_of(words), leftright.side_named(words)), (side, side), words)

    def test_a_corner_has_a_side(self):
        for words, side in (("in the left corner", "left"), ("in the right-hand corner", "right"), ("in the corner on the left", "left"), ("in the far left corner of the hall", "left"), ("in the corner", ""), ("on the left", ""), ("at the right wall", "")):
            self.assertRegex(words, rf"^{furniture.LIES}")
            self.assertEqual(leftright.corner_named(words), side, words)
        self.assertEqual([(one.role, one.where) for one in furniture.asked("a barrel in the left corner, in the right corner a statue, a chest in the corner")], [("barrel", "corner left"), ("statue", "corner right"), ("chest", "corner")])

    def test_which_do_not(self):
        """The right hand holds a sword, and what is to the right of the bed is beside the bed"""
        for words in ("in the left hand", "to the right of the throne", "on the left bank", "at the right time", "with a scar on the left cheek", "the right door", "on the wall", "in a corner"):
            self.assertEqual(leftright.side_named(words), "", words)
            self.assertNotIn(furniture.part_of(words), ("left", "right"), words)

    def test_beside_another_thing_is_no_side_of_the_room(self):
        place = lambda words: [(one.role, one.where) for one in furniture.asked(words)]
        self.assertEqual(place("a chest to the right of the bed"), place("a chest beside the bed"))
        self.assertEqual(place("a chest on the left side of the throne"), place("a chest beside the throne"))
        self.assertEqual(place("a statue on the left, a chest at the right wall"), [("statue", "left"), ("chest", "right")])
        self.assertEqual(place("on the left a statue, on the right three barrels"), [("statue", "left"), ("barrel", "right")])

    def test_a_place_said_first_belongs_to_what_comes_after_it(self):
        """The statue went to the right, where the barrels should be, and those stood anywhere"""
        place = lambda words: [(one.role, one.where) for one in furniture.asked(words)]
        self.assertEqual(place("in the corner stands a statue, and in the middle of the hall a large round table"), [("statue", "corner"), ("round table", "middle")])
        self.assertEqual(place("a throne at the far end, along the walls eight torches"), [("throne", "head"), ("torch", "wall")])
        self.assertEqual(place("a bed on the left and on the right a chest"), [("bed", "left"), ("chest", "right")])
        self.assertEqual(place("a bed on the left and a chest on the right"), [("bed", "left"), ("chest", "right")])
        self.assertEqual(place("two chests, on the left, a bed"), [("chest", "left"), ("bed", "")])

    def test_to_the_left_somebody_stands(self):
        """"To" is said of where one goes, too: only before a side does it mean "on" """
        said = re.compile(furniture.TO_A_SIDE)
        self.assertTrue(said.match("to the left stands a guard"))
        for words in ("to the left hand of the king", "to the leftover food", "to the rightful king", "to the door"):
            self.assertIsNone(said.match(words), words)


class Rooms(unittest.TestCase):
    def test_the_corners_of_a_side(self):
        for size, door, left in (((20, 12), (0, 6, EAST), [(20, 12), (0, 12)]), ((12, 20), (6, 20, SOUTH), [(12, 0), (12, 20)])):
            hall = room(*size, door)
            self.assertEqual([tuple(round(v) for v in spot) for spot in leftright.corners(hall, (), "left")], left)
            self.assertEqual([leftright.on_side(hall, (), side)(*left[0]) for side in ("left", "right")], [True, False])

    def test_left_is_left_for_whoever_comes_in(self):
        """A room of 20 by 12 m, with its door in the middle of each wall that is one of its ends, and of each square room"""
        for size, door, left in (((20, 12), (0, 6, EAST), (10, 9.84)), ((20, 12), (20, 6, WEST), (10, 2.16)), ((12, 20), (6, 0, NORTH), (2.16, 10)), ((12, 20), (6, 20, SOUTH), (9.84, 10)),
                                 ((12, 12), (6, 12, SOUTH), (9.84, 6)), ((12, 12), (0, 6, EAST), (6, 9.84))):
            hall = room(*size, door)
            for side, spot in (("left", left), ("right", (size[0] - left[0], size[1] - left[1]))):
                self.assertEqual(tuple(round(v, 2) for v in leftright.spot(hall, (), side)), spot, (size, door, side))

    def test_a_long_hall_is_seen_along_its_length(self):
        """A throne stands at the far end of the long side, also when one comes in through the middle of a long wall: left is as seen by whoever looks at the throne"""
        hall = room(24, 12, (4, 0, NORTH))
        self.assertEqual(leftright.seen(hall, ()).ahead, EAST)
        self.assertGreater(leftright.spot(hall, (), "left")[1], 6)

    def test_the_way_in_is_a_door_and_not_the_passage_to_the_next_room(self):
        hall = room(12, 12, (0, 6, EAST), (6, 12, SOUTH))
        self.assertEqual(leftright.seen(hall, ()).ahead, EAST)  # nobody knows of a door: the first one
        self.assertEqual(leftright.seen(hall, [(6.0, 12.5)]).ahead, SOUTH)
        self.assertEqual(leftright.seen(hall, [(60.0, 6.0), (6.0, 12.5)]).ahead, SOUTH)
        self.assertEqual([round(v, 2) for v in leftright.spot(hall, [(6.0, 12.5)], "left")], [9.84, 6])

    def test_the_wall_on_a_side_whichever_door_the_room_was_laid_out_from(self):
        hall = room(12, 12, (0, 6, EAST), (6, 12, SOUTH))
        self.assertEqual([leftright.wall(hall, (), side) for side in ("left", "right")], ["left", "right"])
        self.assertEqual([leftright.wall(hall, [(6.0, 12.5)], side) for side in ("left", "right")], ["head", "entry"])  # laid out from the west, but one comes in from the north: the left is in the east
        opposite = room(12, 12, (0, 6, EAST), (12, 6, WEST))
        self.assertEqual([leftright.wall(opposite, [(12.5, 6.0)], side) for side in ("left", "right")], ["right", "left"])

    def lies(self, *spots, interior=True, high=True, tiles=((0, 0), (1, 0), (0, 1), (1, 1))):
        hall = room(20, 12, (0, 6, EAST))
        if not high:
            hall.high = {}
        plan = SimpleNamespace(drv=SimpleNamespace(check=SimpleNamespace(files=lambda: {"hall.are": b"", "hall.git": b""})), haks=lambda: (), tileset=lambda area: SimpleNamespace(interior=interior), rooms_in=lambda area, things: {1: (set(tiles), 0)})
        with mock.patch.multiple(leftright.space, Room=lambda *_: hall, Space=lambda ground: None), mock.patch.object(leftright.walk, "Walk", lambda *_: None), mock.patch.object(leftright, "load_gff", lambda data: ({}, "GIT ")):
            return [leftright.lies(plan, "hall", *spot) for spot in spots]

    def test_on_which_side_something_lies(self):
        self.assertEqual(self.lies((10, 11), (10, 8), (10, 7), (10, 6), (10, 5), (3, 4), (19, 1)), ["left", "left", "middle", "middle", "middle", "right", "right"])

    def test_where_there_is_no_side(self):
        self.assertEqual(self.lies((10, 11), interior=False), [None])  # under the open sky nobody can tell
        self.assertEqual(self.lies((35, 11)), [None])  # in no room
        self.assertEqual(self.lies((10, 11), high=False), [None])  # a room without a floor


if __name__ == "__main__":
    unittest.main()
