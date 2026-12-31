"""Tests of rooms in words: "two ogres in the last chamber", "a chest in the corner of each cell". Which room is meant, how it gets out of the sentence, and that whoever places something gets there.
On paper in a small made-up game, see test_smallgame.py"""
import asyncio
import json
import math
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
import aurora_mcp
import furniture
import paper
import roomsense
import test_smallgame
import whereto
from mcp.server.mcpserver.exceptions import ToolError
from module_check import load_gff
from terrain import TILE
from whereto import Where


def box(x1, y1, x2, y2):
    return {(x, y) for x in range(x1, x2) for y in range(y1, y2)}


EVERY = {1: (box(4, 11, 5, 12), "exit"), 2: (box(2, 7, 5, 10), "prison"), 3: (box(0, 10, 2, 12), "chapel"), 4: (box(0, 2, 4, 6), ""), 5: (box(5, 0, 9, 3), "kitchen"), 6: (box(10, 0, 12, 3), "prison")}
KINDS = {"chapel": "chapel", "shrine": "chapel", "kitchen": "kitchen", "prison": "prison", "cell": "prison", "crypt": "crypt"}


def like(words):
    return next((kind for said, kind in KINDS.items() if said in words.lower()), None)


def meant(words, named=False, whole="", walked=None):
    """One comes in by 1, which is only a way. walked: a list that grows each time somebody asks how one walks there"""
    return roomsense.meant(words, lambda: EVERY, lambda by_way: by_way and walked is not None and walked.append(words) or [2, 3, 4, 5, 6], like, whole, named)


class Words(unittest.TestCase):
    def test_which_room_is_meant(self):
        for words, those in (("the last chamber", [6]), ("the first room", [2]), ("the second-to-last hall", [5]), ("the third cave, asleep", [4]), ("the largest chamber", [4]), ("the smallest room", [3]), ("the big hall", [4]),
                             ("the northernmost chamber", [3]), ("the southeastern room", [6]), ("the leftmost room", [3]), ("each chamber", [2, 3, 4, 5, 6]), ("all of the rooms", [2, 3, 4, 5, 6]), ("the middle chamber", [4]),
                             ("the ninth chamber", []), ("room 3", [3]), ("rooms 2, 3 and 5", [2, 3, 5]), ("room 4+6", [4, 6]), ("room 9", []), ("the chapel", [3]), ("the kitchen", [5]), ("each cell", [2, 6]), ("the last cell", [6]),
                             ("the third cell", []), ("the cells", [2, 6]), ("the hall", [4]), ("the hall, asleep", [4])):
            got = meant(words)
            self.assertIsNotNone(got, words)
            self.assertEqual(got[0], those, words)
        for words in ("the well", "a small room", "the library", "the corner", "his room", "the chamber pot", "the last king", "room for two", "the hall mirror", "the chamber", "a hall"):
            self.assertIsNone(meant(words), words)
        alone = lambda words: roomsense.meant(words, lambda: {1: EVERY[1], 2: EVERY[2]}, lambda by_way: [2], like)
        self.assertEqual([alone(words) and alone(words)[0] for words in ("the chamber", "the room", "the hall", "the chamber pot", "the chapel")], [[2], [2], [2], None, None])  # there is only this one
        self.assertIsNone(meant("the crypt", whole="The Old Crypt"))  # all of the area is meant
        for words, walked in (("the kitchen", []), ("the largest chamber", []), ("the northern hall", []), ("the ninth chapel", []), ("the last chamber", ["the last chamber"]), ("the cell", ["the cell"])):
            meant(words, walked=(asked := []))  # it takes long to find out, so only if it counts
            self.assertEqual(asked, walked, words)

    def test_a_bedroom_is_a_guest_room_where_there_is_no_other(self):
        """What a room is gets known by its furniture: with one bed in it the guest room of an inn is a bedroom"""
        kinds = lambda words: next((kind for kind in ("bedroom", "guest room", "kitchen") if kind in words.lower()), None)
        inn = lambda **rooms: lambda words, named=False: roomsense.meant(words, lambda: {n: ({(n, 1)}, kind) for n, kind in enumerate(rooms.values(), 1)}, lambda by_way: list(range(1, len(rooms) + 1)), kinds, named=named)
        self.assertEqual(inn(a="kitchen", b="bedroom", c="bedroom")("the guest rooms")[0], [2, 3])
        self.assertEqual(inn(a="guest room", b="bedroom")("the bedroom")[0], [2])
        self.assertIsNone(inn(a="kitchen", b="")("the guest rooms"))
        self.assertEqual(inn(a="kitchen", b="")("the guest rooms", True)[0], [])  # it isn't there, and that is told

    def test_numbers_go_into_the_sentence(self):
        for text, new, said in (("Two ogres in the last chamber, asleep", "Two ogres in room 6, asleep", {"the last chamber": [6]}), ("a prisoner in each cell", "a prisoner in room 2+6", {"each cell": [2, 6]}),
                                ("a guard who patrols from the first chamber to the last one", "a guard who patrols from room 2 to the last one", {"the first chamber": [2]}),
                                ("a troll in the ninth chamber", "a troll in the ninth chamber", {"the ninth chamber": []}), ("a chest in the corner of room 4", "a chest in the corner of room 4", {}),
                                ("a cook at the kitchen", "a cook at the kitchen", {}), ('a sign that says "in the last chamber"', 'a sign that says "in the last chamber"', {}),
                                ("In the largest chamber: a goblin in the first room", "In the largest chamber: a goblin in room 2", {"the first room": [2]})):
            self.assertEqual(roomsense.numbered(text, meant), (new, said), text)
        self.assertEqual([roomsense.numbers(words) for words in ("room 7", "the room 3+4", "rooms 2, 3 and 5", "room 7 and a bed", "the last room")], [[7], [3, 4], [2, 3, 5], [], []])

    def test_a_part_of_a_room_by_its_name(self):
        """"At the door of the kitchen" was some other door: behind "the door of" only counted rooms were understood"""
        for text, new in (("a guard at the door of the kitchen", "a guard at the door of room 5"), ("a guard at the entrance of the chapel", "a guard at the entrance of room 3"), ("a cat in the middle of the kitchen", "a cat in the middle of room 5"),
                          ("a broom in the corner of the kitchen, asleep", "a broom in the corner of room 5, asleep"), ("a smith at the side of the forge", None), ("a guard at the door of the brewery", None), ("a piece of the kitchen", None)):
            self.assertEqual(roomsense.numbered(text, meant)[0], new or text)

    def test_what_is_left_out_is_said_in_full(self):
        for text, full in (("a woman who patrols from the first chamber to the last", "a woman who patrols from the first chamber to the last chamber"), ("two guards in the first and last cave", "two guards in the first cave and the last cave"),
                           ("a bat in the first, second and the northern hall", "a bat in the first hall, the second hall and the northern hall"), ("a guard in the first room and two goblins in the last one", "a guard in the first room and two goblins in the last room"),
                           ("a guard in the first storage room, one in the second", "a guard in the first storage room, one in the second storage room")):
            self.assertEqual(roomsense.spelled_out(text), full)
        for text in ("a guard in the first room next to the last king", "a statue in the last chamber, in the middle", 'a sign in the first room that says "to the last"', "The First Hall: a guard in the last", "a man in the last chamber, at the back",
                     "the knight in the first hall fights to the last man", "from the gate to the last"):
            self.assertEqual(roomsense.spelled_out(text), text)

    def test_the_last_one_after_a_number_of_rooms(self):
        for text, full in (("three chambers, two ogres in the last one", "three chambers, two ogres in the last chamber"), ("three rooms and a hall, two ogres in the last one", "three rooms and a hall, two ogres in the last room"),
                           ("five damp caves with a bear in the second", "five damp caves with a bear in the second damp cave"), ("a hall, a king in the last one", "a hall, a king in the last hall"), ("two galleries, a lamp in the first", "two galleries, a lamp in the first gallery"),
                           ("two caves, a trap at the entrance of the second", "two caves, a trap at the entrance of the second cave")):
            self.assertEqual(roomsense.spelled_out(text), full)

    def test_the_place_in_a_sentence_before_anybody_can_count(self):
        for text, place in (("two barrels in the corner of the last chamber", ("two barrels", "two barrels in the", "two barrels in the corner of the room", "the last chamber", "chamber", "-1")),
                            ("a cook in the kitchen", ("a cook", "a cook", "a cook in the room", "the kitchen", "kitchen", "")), ("a chest in each chamber", ("a chest", "a chest", "a chest in each room", "each chamber", "chamber", "each")),
                            ("torches in both rooms", ("torches", "torches", "torches in each room", "both rooms", "rooms", "each")), ("a lamp in room 3 for level 5", ("a lamp for level 5", "a lamp", "a lamp in the room for level 5", "room 3", "room", "number")),
                            ("barrels in the whole keep", ("barrels", "barrels", "barrels in each room", "each room", "room", "each")), ("a trap at the entrance of room 3", ("a trap", "a trap at the", "a trap at the entrance of the room", "room 3", "room", "number")),
                            ("in the last chamber two ogres", ("two ogres", "", "in the room two ogres", "the last chamber", "chamber", "-1"))):
            self.assertEqual(roomsense.place_in(text), place, text)
        for text in ("an altar in a small chamber", "a door to the hall", "a kitchen next to the hall", "a bed in the corner", "harder from chamber to chamber", 'a sign that says "in the last chamber"'):  # a new one, or none
            self.assertIsNone(roomsense.place_in(text), text)
        self.assertEqual([roomsense.as_place(words) for words in ("3", "kitchen", "the last chamber", "last chamber", "each cell", "12, 30", "the altar", "", None)], ["room 3", "the kitchen", "the last chamber", "the last chamber", "each cell", "", "", "", ""])

    def test_an_entrance_is_a_room_only_with_a_hall_behind_it(self):
        self.assertEqual(roomsense.place_in("two statues in the entrance hall")[3], "the entrance hall")
        self.assertIsNone(roomsense.place_in("two statues at the entrance"))

    def test_several_rooms_in_a_row(self):
        """The sign between the numbers tells whether so many are in each of them, or spread over them"""
        for text, new, said in (("four guards in the kitchen and the last chamber", "four guards in room 5&6", {"the kitchen": [5], "the last chamber": [6]}), ("a cat in the kitchen, the chapel and in the last chamber, asleep", "a cat in room 5&3&6, asleep", None),
                                ("a cook in the kitchen, the chapel is empty", "a cook in room 5, the chapel is empty", {"the kitchen": [5]}), ("a cook in the kitchen and the kitchen maid", "a cook in room 5 and the kitchen maid", {"the kitchen": [5]}),
                                ("a bat in each cell and the chapel", "a bat in room 2+6+3", None), ("a bat in the kitchen and the ninth chamber", "a bat in the kitchen and the ninth chamber", {"the kitchen": [5], "the ninth chamber": []}),
                                ("who walks from the kitchen to the chapel and the last chamber", "who walks from room 5 to room 3&6", None), ("a bat in rooms 2, 3 and 5", "a bat in room 2&3&5", {}), ("a bat in room 2 and 3", "a bat in room 2&3", {}),
                                ("who patrols between the first chamber and the kitchen", "who patrols between room 2 and room 5", None), ("who walks from the forge to the well", "who walks from the forge to the well", {}),
                                ("a guard who patrols each cell", "a guard who patrols room 2+6", None), ("a guard who patrols the whole keep", "a guard who patrols room 2+3+4+5+6", None), ("scars everywhere", "scars everywhere", {}),
                                ("a man in the keep", "a man in the keep", {}), ("a barrel in everywhere", "a barrel in room 2+3+4+5+6", None)):
            got = roomsense.numbered(text, meant)
            self.assertEqual(got if said is not None else got[0], (new, said) if said is not None else new, text)
        self.assertEqual([roomsense.numbers(words) for words in ("room 2&6", "rooms 2 & 6")], [[2, 6], [2, 6]])
        self.assertEqual([roomsense.shares(*asked) for asked in ((2, (2, 6)), (4, (2, 6), True), (5, (2, 6), True), (1, (2, 6), True), (2, (2, 3, 6), True), (0, (2, 6), True))],
                         [{2: 2, 6: 2}, {2: 2, 6: 2}, {2: 3, 6: 2}, {2: 1, 6: 1}, {2: 1, 3: 1, 6: 1}, {2: 0, 6: 0}])

    def test_several_with_one_word(self):
        for words, those in (("the last two chambers", [5, 6]), ("the first 3 rooms", [2, 3, 4]), ("the two largest rooms", None), ("the largest two rooms", [4, 5]), ("the smallest two rooms", [3, 6]), ("the northernmost two chambers", [3, 2]),
                             ("the last eight chambers", []), ("the two cells", [2, 6]), ("the three cells", [])):
            got = meant(words)
            self.assertEqual(got[0] if got else None, those, words)
        self.assertEqual(roomsense.numbered("three rats in the last two chambers", meant)[0], "three rats in room 5&6")  # so many in both of them together
        self.assertEqual(roomsense.numbered("a guard in the last chamber", meant)[0], "a guard in room 6")

    def test_some_of_all_rooms(self):
        """"Each of the last two chambers" were all of them, and "every chamber but the first" was the first one, too"""
        for words, those in (("each of the last two chambers", [5, 6]), ("every one of the first 3 rooms", [2, 3, 4]), ("both of the last two chambers", [5, 6]), ("each of rooms 3 and 6", [3, 6]), ("each of the chambers", [2, 3, 4, 5, 6]),
                             ("each of the cells", [2, 6]), ("every chamber but the first one", [3, 4, 5, 6]), ("each room, except for rooms 2 and 3", [4, 5, 6]), ("all rooms but not in the kitchen", [2, 3, 4, 6]),
                             ("each of the last nine chambers", []), ("every chamber but the ninth one", []), ("each of rooms 3 and 9", [])):
            with self.subTest(words):
                got = meant(roomsense.spelled_out(words))
                self.assertEqual(sorted(got[0]), those)
        for text, new in (("a rat in every chamber but the first", "a rat in room 3+4+5+6"), ("a rat in each of the last two chambers, asleep", "a rat in room 5+6, asleep"), ("three rats in both of the last two chambers", "three rats in room 5&6"),
                          ("a rat in each room but no cat", "a rat in room 2+3+4+5+6 but no cat"), ("a rat in all rooms except the kitchen and the chapel", "a rat in room 2+4+6"),
                          ("level 5 in each chamber, but the last one for level 8", "level 5 in room 2+3+4+5+6, but the last chamber for level 8"),  # that one gets something else
                          ("two rats in every chamber, but in the last one an ogre", "two rats in room 2+3+4+5+6, but in the last one an ogre")):
            self.assertEqual(roomsense.numbered(roomsense.spelled_out(text), meant)[0], new)
        self.assertEqual([*map(roomsense.missing, ("the ninth chamber", "every chamber but the ninth chamber", "each of the last nine chambers", "room 9"))], ["ninth chamber", "ninth chamber", "last nine chambers", "room 9"])

    def test_a_sentence_about_an_area(self):
        """No word for a place stands before the room: "make the kitchen harder" """
        for text, new, said in (("make the last chamber harder", "make room 6 harder", {"the last chamber": [6]}), ("make the whole keep fit for level 5, but the last two chambers for level 8", "make the whole keep fit for level 5, but room 5&6 for level 8", None),
                                ("better loot in the kitchen and each cell", "better loot in room 5+2+6", None), ("make the treasury harder", "make the treasury harder", {"the treasury": []}),
                                ("put the best loot into the treasure room", "put the best loot into the treasure room", {"the treasure room": []}), ("three traps in the corridor", "three traps in the corridor", {}),
                                ("the chest in the ninth chamber", "the chest in the ninth chamber", {"the ninth chamber": []}), ("how hard is it?", "how hard is it?", {}), ("fill the chests again", "fill the chests again", {}),
                                ("leave the shrine as it is", "leave the shrine as it is", {}), ("the tower for level 5", "the tower for level 5", {}),
                                ("rooms 2 and 3 for level 5", "room 2&3 for level 5", None), ("make the keep fit for level 5", "make the keep fit for level 5", {}), ("leave the altar as it is", "leave the altar as it is", {})):
            got = roomsense.numbered(text, meant, True)
            self.assertEqual(got if said is not None else got[0], (new, said) if said is not None else new, text)

    def test_a_sentence_without_its_rooms(self):
        for text, parts in (("three traps in room 5&6, no gas", ("three traps, no gas", (5, 6), True)), ("a trap in room 5+6", ("a trap", (5, 6), False)), ("room 3 for level 8", ("for level 8", (3,), False)),
                            ("two traps in room 5 and 3 on the chests", ("two traps and 3 on the chests", (5,), False)), ("two traps in rooms 5 and 3", ("two traps", (5, 3), True)), ("no traps", ("no traps", (), False))):
            self.assertEqual(roomsense.parted(text), parts, text)

    def test_the_middle_is_inside(self):
        self.assertEqual(roomsense.middle(box(5, 0, 7, 2)), (60, 10))  # where its four tiles meet
        self.assertEqual(roomsense.middle(box(5, 0, 8, 3)), (65, 15))
        around = box(0, 0, 5, 5) - box(1, 1, 5, 5)  # an L: its middle is rock
        x, y = roomsense.middle(around)
        self.assertIn((int(x // TILE), int(y // TILE)), around)

    def test_a_name_is_what_the_user_said_without_the_number(self):
        for words, name in (("one hall", "hall"), ("an empty hall", "empty hall"), ("the hall of the chief behind it", "hall of the chief"), ("the last cell", "cell"), ("three large chambers", "")):
            self.assertEqual(roomsense.name_in(words), name, words)

    def test_a_name_is_the_same_however_one_says_it(self):
        for some, its in ((("the guards' room", "a guard room", "a guardroom", "a room of the guards"), {"guard"}), (("the hall of the chief behind it", "the chief's hall"), {"hall", "chief"}),
                          (("the hall of the goblin chief",), {"hall", "goblin", "chief"}), (("the spider caves", "the cave of the spiders", "a spider chamber"), {"spider"}), (("the wolves' den", "a wolf den"), {"wolf", "den"}),
                          (("two guest rooms", "the second guest room"), {"guest"}), (("a hall with a throne", "the main hall"), {"hall"}), (("the mushroom cave",), {"mushroom"}), (("the last cell",), {"cell"}),
                          (("three large chambers", "a small room", "the last chamber", "two dogs"), set())):
            for words in some:
                self.assertEqual(roomsense.marks(roomsense.name_in(words)), its, words)

    def test_a_room_goes_by_the_name_that_the_user_gave_it(self):
        """Its furniture says something else: a guard room with ten bunks was a guest room, so nobody found it, and all stood in the first room"""
        named = roomsense.Rooms({n: ({(n, 0)}, "guest room" if n == 1 else "prison") for n in range(1, 8)}, {1: "guard room", 2: "hall of the chief", 3: "cell", 4: "cell", 5: "cell", 6: "warden's office"})
        which = lambda text: roomsense.numbered(text, lambda words: roomsense.meant(words, lambda: named, lambda by_way: [*named], like))[0]
        for text, new in (("four goblins in the guard room", "four goblins in room 1"), ("a goblin in the guards' room, asleep", "a goblin in room 1, asleep"), ("a dog in the guardroom", "a dog in room 1"),
                          ("their chief in the hall behind it", "their chief in room 2"), ("their chief in the chief's hall", "their chief in room 2"), ("a thief in the second cell", "a thief in room 4"),
                          ("a thief in the left cell", "a thief in room 3"), ("a rat in each cell", "a rat in room 3+4+5"), ("four rats in the cells", "four rats in room 3&4&5"), ("a rat in the last two cells", "a rat in room 4&5"),
                          ("a desk in the office of the warden", "a desk in room 6"), ("a rat in the last chamber", "a rat in room 7"), ("a ghost in the hall of the old king", "a ghost in the hall of the old king"),
                          ("a rat in the prison", "a rat in room 2")):
            self.assertEqual(which(text), new)

    def test_names_are_kept_beside_the_tiles(self):
        with tempfile.TemporaryDirectory() as folder:
            book = Path(folder) / "rooms.json"
            roomsense.Known(book, "Castle")["hall"] = roomsense.Rooms({1: {(0, 0)}, 2: {(4, 4)}}, {2: "guard room", 9: "nowhere"})
            again = roomsense.Known(book, "castle")
            self.assertEqual((dict(again), again["hall"].names), ({"hall": {1: {(0, 0)}, 2: {(4, 4)}}}, {2: "guard room"}))
            self.assertEqual(json.loads(book.read_text("utf-8"))["castle"], {"hall": {"1": [[0, 0]], "2": [[4, 4]]}})  # as ever, for who has an older version beside it
            for n in range(40):
                roomsense.Known(book, f"other{n}")["x"] = roomsense.Rooms({1: {(0, 0)}}, {1: "cell"})
            self.assertEqual((len(again.all()), roomsense.Known(book, "other39")["x"].names, dict(roomsense.Known(book, "castle"))), (60, {1: "cell"}, {}))
            again["hall"] = {1: {(0, 0)}}  # planned anew, and nobody named it
            self.assertEqual(roomsense.Known(book, "castle")["hall"].names, {})

    def test_parts_of_a_room(self):
        for words, part in (("along the walls", "wall"), ("in the far corner", "corner"), ("in the middle", "middle"), ("beside the door", "door"), ("on both sides of the entrance", "door"), ("at the far end", "head")):
            self.assertRegex(words, furniture.LIES)
            self.assertEqual(furniture.part_of(words), part)


class Places(unittest.TestCase):
    AREAS = {"oldmine": "Old Mine", "inn": "The Old Inn"}

    def place(self, text, on_top=False, lines=()):
        names = lambda area: ["Iron Chest", "Stone Well", "Door"]
        return whereto.taken_out(text, self.AREAS, names, "oldmine", None, None, lines, on_top, lambda area: EVERY if area == "oldmine" else {})

    def test_the_room_is_taken_out(self):
        for text, rest, found in (("two ogres in room 6 with clubs", "two ogres, with clubs", {"rooms": (6,), "lies": ""}), ("a prisoner in room 2+6", "a prisoner", {"rooms": (2, 6), "lies": ""}),
                                  ("a bat in room 3 of the Old Mine", "a bat", {"area": "oldmine", "rooms": (3,), "lies": ""}), ("a goblin in room 9", "a goblin in room 9", {}), ("a cook in room 5 in the old inn", "a cook in room 5", {"area": "inn"})):
            self.assertEqual(self.place(text), (rest, found), text)
        for text, rest, found in (("a chest in the corner of room 4", "a chest", {"rooms": (4,), "lies": "corner"}), ("a chest in room 4, against the wall", "a chest", {"rooms": (4,), "lies": "wall"}),
                                  ("an oak chest with iron bands along the wall", "an oak chest with iron bands", {"lies": "wall"}), ("a stone altar in the middle", "a stone altar", {"lies": "middle"}),
                                  ("a shield with a skull in the middle", "a shield with a skull in the middle", {}), ("a barrel beside the door", "a barrel", {"next_to": "door"}),
                                  ("a barrel beside the entrance", "a barrel", {"lies": "door"}), ("two statues beside the door of room 6", "two statues", {"rooms": (6,), "lies": "door"})):
            self.assertEqual(self.place(text, on_top=True), (rest, found), text)
        self.assertEqual(whereto.taken_out("a chest against the wall", self.AREAS, lambda area: [], "inn", on_top=True, rooms=lambda area: {})[1], {})  # outside is no wall

    def test_more_words_than_its_name_has(self):
        self.assertEqual(self.place("a miner next to the big iron chest in room 2"), ("a miner", {"rooms": (2,), "lies": "", "next_to": "Iron Chest"}))
        self.assertEqual(self.place("a man next to the deep old stone well with a rope")[1], {"next_to": "Stone Well"})
        self.assertEqual(self.place("a man next to the big rock near the iron chest")[1].get("next_to"), "iron chest")

    def test_who_has_a_place_of_his_own_is_somebody_else(self):
        own = lambda *_: True
        for line, parts in (("a miner at the wall of room 2, a drunk in the corner of room 6", 2), ("a drunk at the bar, a cook at the stove", 2), ("a guard in the first chamber, two rats in the kitchen", 2), ("an old man, a farmer", 1),
                            ("a woman in a red dress, a merchant at the market", 1), ("an old man at the well, a farmer", 1)):
            self.assertEqual(len(whereto.apart([line], own)), parts, line)

    def test_an_area_named_after_a_room(self):
        self.assertEqual(whereto.area_in("a bat in the last chamber of the Old Mine", self.AREAS)[0], "oldmine")
        self.assertIsNone(whereto.area_in("a statue of the Old Mine", self.AREAS))


class ByName(unittest.TestCase):
    """A lair whose rooms have names, only on paper, and shown first: the names have to come along with the yes"""
    def test_the_chamber_that_has_no_other_name(self):
        """"In the chamber" was no room of the place, for all that was said of it is that it is one"""
        self.assertEqual(roomsense.plainly({2: "a hall with six pillars", 3: "a chamber on the left with nets", 4: "a guard room"}), {3: "chamber"})  # the others have names
        self.assertEqual(roomsense.plainly({2: "a chamber on the left", 3: "a chamber on the right"}), {2: "left chamber", 3: "right chamber"})
        self.assertEqual(roomsense.plainly({2: "a chamber", 3: "a chamber", 4: "four cells", 5: "a hall of the chief"}), {})  # nobody knows which, and the last has a name

    def test_of_which_room_was_spoken_last(self):
        for text, its in (("a temple, a hall, a chamber on the left with nets and ", "the chamber"), ("a temple, a hall with six pillars, a flooded passage with ", "the passage"), ("a temple with ", ""),
                          ("a prison, four cells with ", "")):
            self.assertEqual(roomsense.spoken_last(text), its, text)

    def test_each_gets_into_the_room_that_was_meant(self):
        for first in (False, True):
            with self.subTest(shown_first=first), paper.opened(test_smallgame.world(), looks_first=first) as module:
                said = str(module.call("new_area", name="Goblin Lair", tileset="tkeep", width=12, height=12, rooms="a guard room and a hall of the chief behind it, two cells"))
                self.assertIn("Hall of the chief", said)
                for who in ("four goblins in the guards' room", "a goblin chief in the hall behind it", "a prisoner in the second cell"):
                    module.call("make_person", who=who, area="Goblin Lair")
                if first:
                    module.yes()
                every = aurora_mcp.jobs().rooms_in("goblinlair")
                room = {name: [n for n, its in every.names.items() if its == name] for name in every.names.values()}
                self.assertLess(room["guard room"], room["hall of the chief"])  # behind it is further in
                there = [next(every.names.get(n, n) if n != room["cell"][-1] else "second cell" for n, (tiles, _) in every.items() if (int(one["XPosition"] // TILE), int(one["YPosition"] // TILE)) in tiles)
                         for one in load_gff(module.files()["goblinlair.git"])[0]["Creature List"]]
                self.assertEqual(there, ["guard room"] * 4 + ["hall of the chief", "second cell"])


class OnPaper(unittest.TestCase):
    """A keep with five chambers and the way in, all of it only files"""
    @classmethod
    def setUpClass(cls):
        cls.module = cls.enterClassContext(paper.opened(test_smallgame.world()))
        cls.module.call("new_area", name="Old Keep", tileset="tkeep", rooms="a keep with five chambers")
        cls.work = aurora_mcp.jobs()
        cls.every = {n: tiles for n, (tiles, _) in cls.work.rooms_in("oldkeep").items()}

    def room(self, x, y):
        return next((n for n, tiles in self.every.items() if (int(x // TILE), int(y // TILE)) in tiles), 0)

    def said(self, tool, **values):
        return "\n".join(one for one in self.module.call(tool, area="Old Keep", **values) if isinstance(one, str))

    def test_who_is_in_a_passage_stands_between_the_rooms(self):
        """"Something in the dark passage" stood where most room was, in the largest hall"""
        for line in ("a goblin in the dark passage", "a goblin at the end of the corridor", "a goblin in one of the tunnels"):
            with self.subTest(line=line):
                new = self.work.in_the_passage("oldkeep", line, 0.6)
                self.assertRegex(new, r"^a goblin at [\d.]+, [\d.]+$")
                self.assertIn(self.room(*map(float, re.findall(r"[\d.]+", new))), (0,))
        for line in ("a goblin in the hall", "a goblin by the passage of time", "Ada: a guard who says 'I was in the passage'"):
            self.assertEqual(self.work.in_the_passage("oldkeep", line, 0.6), line)

    def test_rooms_in_the_order_in_which_one_comes_to_them(self):
        """Also when nobody remembers how they were planned"""
        planned = self.work.in_order("oldkeep", self.work.rooms_in("oldkeep"))
        self.assertEqual(planned, [2, 3, 4, 5, 6])  # the way in is none of them
        with mock.patch.object(self.work, "as_told", lambda area: None):
            every = self.work.rooms_in("oldkeep")
            tiles = {n: next(old for old, those in self.every.items() if those == now) for n, (now, _) in every.items()}
            self.assertEqual([tiles[n] for n in self.work.in_order("oldkeep", every)], planned)
        self.assertEqual(self.work.room_meant("oldkeep")("the last chamber")[0], [6])

    def test_everybody_gets_into_the_room(self):
        many = lambda rooms, many=1, **more: self.work.spots_for([(Where("oldkeep", rooms=rooms, **more), many, 0.6, True)])[0]
        self.assertEqual([self.room(x, y) for x, y, _ in many((6,), 3)], [6] * 3)
        self.assertEqual([self.room(x, y) for x, y, _ in many((3, 5), 2)], [3, 3, 5, 5])
        self.assertEqual([[self.room(x, y) for x, y, _ in many((3, 5), n, among=True)] for n in (1, 2, 3)], [[3, 5], [3, 5], [3, 3, 5]])  # in both together
        (x, y, looks), *_ = many((6,))
        ground = self.work.ground("oldkeep")
        self.assertTrue(ground.free(x, y))
        self.assertEqual(self.room(*looks), 6)  # to where one comes in, and that is a spot of the same room
        self.assertGreater(math.dist(looks, (x, y)), 1)
        self.assertEqual({looks for *_, looks in many((6,), 2, facing="north")}, {"north"})
        self.work.notes = []
        self.assertLess(len(many((6,), 900)), 900)
        self.assertRegex(self.work.notes[0], r"Only \d+ of 900 found room at \(110, 15\) m")

    def test_who_is_told_no_direction_looks_to_where_one_comes_from(self):
        """Everybody beside something, and whoever stood in the open, looked north, also at a wall"""
        doors = self.work.ways("oldkeep").starts
        for where in (Where("oldkeep", next_to="altar"), Where("oldkeep"), Where("oldkeep", 110, 15)):
            with mock.patch.object(self.work, "meant", lambda *_: (110, 15, 0, (-0.5, -0.5, 0.5, 0.5))):
                (x, y, looks), = self.work.spots_for([(where, 1, 0.6, True)])[0]
            way = self.work.ways("oldkeep").way(x, y)
            self.assertIn(looks, way, where)
            self.assertTrue(4 < math.dist(looks, (x, y)) < 6 and way.index(looks) < len(way) - 1, (where, looks))
        (x, y, looks), = self.work.spots_for([(Where("oldkeep", *doors[0]), 1, 0.6, True)])[0]  # right at the way in
        self.assertGreater(math.dist(looks, (x, y)), 1)
        self.assertEqual([self.work.spots_for([(Where("oldkeep", 110, 15, facing="north"), 1, 0.6, True)])[0][0][2], self.work.spots_for([(Where("oldkeep", 110, 15), 1, 0.6, False)])[0][0][2]], ["north", None])

    def test_who_is_only_shown_looks_where_they_look_once_made(self):
        """The plan knows where one will come in, but nobody asked it before the yes, so whoever was shown looked into a corner. And where nothing leads into an area yet, they look to its middle"""
        seen = []
        for first in (False, True):
            with paper.opened(test_smallgame.world(), looks_first=first) as module:
                for name in ("Near Hall", "Far Hall"):
                    module.call("new_area", name=name, tileset="tkeep", width=5, height=5, rooms="an empty chamber")
                    module.call("make_person", who="a smith", area=name, x=20, y=20)
                if first:
                    module.yes()
                seen.append([tuple(round(float(one[f"{axis}Orientation"]), 1) for axis in "XY") for name in ("nearhall", "farhall") for one in load_gff(module.files()[f"{name}.git"])[0]["Creature List"]])
        self.assertEqual(seen, [[(1.0, -0.1), (0.7, 0.7)]] * 2)

    def test_a_sound_is_in_the_middle_of_its_room(self):
        self.assertEqual(self.work.spots_for([(Where("oldkeep", rooms=(4, 6)), 1, 0, False)]), [[(20, 40, None), (110, 15, None)]])

    def test_a_thing_of_which_nobody_said_where_stands_in_a_room(self):
        """The middle of a temple was a dead end between its rooms. The pearl stood there, and whoever should guard it found none"""
        spot = lambda: self.work.spots_for([(Where("oldkeep"), 1, 0.6, False, "pearl")])[0][0][:2]
        middle = spot()
        with mock.patch.object(self.work, "room_called", lambda *_, **__: (6, self.every[6], None)):
            with mock.patch.object(self.work, "rooms_in", lambda *_: {6: (self.every[6], "")}):  # as if no room were where the middle is
                self.assertEqual(self.room(*spot()), 6)
            with mock.patch.object(self.work, "rooms_in", lambda *_: {1: ({tuple(int(v // TILE) for v in middle)}, ""), 6: (self.every[6], "")}):
                self.assertEqual(spot(), middle)

    def test_things_stand_at_the_wall_and_look_into_the_room(self):
        chest = next(code for code, role in furniture.ROLE_OF.items() if role == "chest")
        altar = next(code for code, role in furniture.ROLE_OF.items() if role == "altar")
        one = lambda code, lies="", rooms=(4,), many=1: self.work.spots_for([(Where("oldkeep", rooms=rooms, lies=lies), many, 0.6, False, code)])[0]
        ground = self.work.ground("oldkeep")
        for x, y, turn in one(chest, many=2):
            self.assertEqual(self.room(x, y), 4)
            ahead, behind = ((x - far * math.sin(math.radians(turn)), y + far * math.cos(math.radians(turn))) for far in (1.5, -1.5))
            self.assertTrue(ground.free(*ahead), (x, y, turn))
            self.assertFalse(ground.free(*behind), (x, y, turn))
        (x, y, _), = one(altar, "middle")
        self.assertLess(math.dist((x, y), (20, 40)), 6)
        self.assertEqual(sorted(self.room(x, y) for x, y, _ in one(chest, rooms=(3, 5, 6))), [3, 5, 6])
        (x, y, _), = one(chest, "corner", rooms=())  # nobody says which room: the largest
        self.assertEqual(self.room(x, y), 4)

    def test_what_is_there_by_its_name_goes_there_too(self):
        chest = next(code for code, role in furniture.ROLE_OF.items() if role == "chest")
        said = self.said("place", things=[{"kind": "placeable", "what": chest, "next_to": "the last chamber"}])
        self.assertRegex(said, r"OK: placeable .+ at \(")
        self.assertEqual(self.room(*map(float, re.search(r"at \(([\d.]+), ([\d.]+)\) m", said).groups())), 6)

    def spots(self, *things, **more):
        """In which rooms place() puts these -> ([the room of each], what it says)"""
        said = self.said("place", things=[{"what": one, **more} if isinstance(one, str) else one for one in things])
        return [self.room(float(x), float(y)) for x, y in re.findall(r"\(([\d.]+), ([\d.]+)\)(?= m|,)", "\n".join(line for line in said.split("\n") if "OK:" in line))], said

    def test_place_reads_the_place_in_the_words(self):
        """"a skeleton chieftain in room 4" needed "a place", and "three skeletons in the last chamber" stood in another one"""
        chest = next(code for code, role in furniture.ROLE_OF.items() if role == "chest")
        for things, rooms in ((["a chest in the last chamber"], [6]), (["two chests in the corner of room 4"], [4, 4]), (["a chest in room 3", {"what": chest, "next_to": "room 5"}, "two wolves in room 2"], [3, 5, 2, 2]),
                              (["a chest in each of rooms 3 and 6"], [3, 6]), (["a chest in every chamber but the last"], [2, 3, 4, 5]), (["a wolf in room 5"], [5]), (["a wolf called Fang in the last chamber"], [6]), (["an old guard in the last chamber"], [6]),
                              (["a wolf in the hall", "a chest in the hall"], [4, 4]), ([{"what": "a chest in the last chamber", "x": 20, "y": 40}], [4]), ([{"what": "three chests", "x": 20, "y": 40}], [4, 4, 4])):  # the numbers of a call count before its words
            with self.subTest(things):
                self.assertEqual(sorted(self.spots(*things)[0]), sorted(rooms))
        self.assertIn("'the last chamber' is room 6 at 110, 15 m", self.spots("a chest in the last chamber")[1])
        self.assertIn('{"facing": "south"}', self.spots("a chest in room 4 facing south")[1])

    def test_a_room_that_is_not_there_gets_nothing(self):
        with self.assertRaisesRegex(ToolError, r"^Nothing was placed: 'a chest in the ninth chamber': Old Keep has no ninth chamber\. Rooms, their middle in meters: 1 exit at 45, 115"):
            self.said("place", things=[{"what": "a chest in the ninth chamber"}])
        rooms, said = self.spots("a chest in the ninth chamber", "a chest in room 3")
        self.assertEqual(rooms, [3])
        self.assertIn("NOT PLACED: 'a chest in the ninth chamber': Old Keep has no ninth chamber.", said)
        for what in ("a chest in the kitchen", "a wolf in the kitchen"):  # they stood in the middle of the area, and nobody knew why
            with self.assertRaisesRegex(ToolError, f"^Nothing was placed: '{what}': Old Keep has no kitchen\\. Rooms, their middle in meters: 1 exit at 45, 115"):
                self.said("place", things=[{"what": what}])

    def test_a_room_that_is_a_key_of_its_own(self):
        """Clients write {"what": "a chest", "room": 4}. The check of the arguments left the room out without a word, and then the chest needed a place"""
        for given, room in (({"room": 4}, 4), ({"room": "3"}, 3), ({"room": "the last chamber"}, 6), ({"room": 6, "x": 20, "y": 40}, 4)):
            with self.subTest(given):
                text = "\n".join(one.text for one in asyncio.run(aurora_mcp.mcp._tool_manager.call_tool("place", {"area": "Old Keep", "things": [{"what": "a chest", **given}]}, mock.Mock(), convert_result=True)).content)
                self.assertEqual(self.room(*map(float, re.search(r"OK: .*? at \(([\d.]+), ([\d.]+)\) m", text).groups())), room)
                self.assertEqual("LEFT OVER: room=6. place has no room in things" in text, "x" in given)

    def test_the_answer_says_which_room_it_was(self):
        told, lost = [], []
        self.assertEqual(aurora_mcp.rooms_named("two ogres in the last chamber", "oldkeep", "", lost, told)[0], "two ogres in room 6")
        self.assertEqual((told, lost), (["'the last chamber' is room 6 at 110, 15 m"], []))
        line, there = aurora_mcp.rooms_named("a troll in the ninth chamber", "oldkeep", "", lost, told)
        self.assertEqual((line, there), ("a troll", False))
        self.assertRegex(lost[0], r"^Old Keep has no ninth chamber\. Rooms, their middle in meters: 1 exit at 45, 115")


if __name__ == "__main__":
    unittest.main()
