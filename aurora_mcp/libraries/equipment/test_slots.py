"""Tests of slots.py: each place has its line, words lead to the right one, and what the table says about the game is asked of the game, where it is installed"""
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import hakbox
import modelbox
import modeltext
import slots
import terrain
import tilebook
import wardrobe

GAME = bool(modelbox.game())
TABLE = """2DA V2.0

    label        ItemClass ModelType EquipableSlots InvSlotWidth InvSlotHeight
0   longsword    WSwLs     2         0x1C030        1            4
1   helmet       helm      1         0x00001        2            2
2   gloves       it_glove  0         0x00008        2            1
3   arrow        WAmAr     2         0x00800        1            2
4   miscsmall    it_midmisc 0        0x00000        1            1
5   scabbard     it_scab   0         0x00400        1            3
""".encode()
WORDS = {  # what people say: (the place, the pieces of the armor that show it)
    "a winged helmet": ("head", ()), "boots with spurs": ("boots", ("shins", "feet")), "clawed gauntlets": ("arms", ("forearms", "hands")), "bracers of dexterity": ("arms", ("forearms",)), "a belt with pouches": ("belt", ("belt",)),
    "spiked pauldrons": ("chest", ("shoulders",)), "greaves": ("chest", ("shins",)), "a breastplate": ("chest", ("torso",)), "a chain skirt": ("chest", ("hips",)), "silver plate": ("chest", ()), "a suit of armor": ("chest", ()),
    "a ring of protection +1": ("left ring", ()), "the second ring": ("right ring", ()), "an amulet like a sun": ("neck", ()), "a gorget": ("chest", ("neck",)), "a longbow": ("right hand", ()), "blue arrows": ("arrows", ()),
    "a red cloak, torn at its hem": ("cloak", ()), "a tower shield": ("left hand", ()), "sling stones": ("bullets", ()), "dragon claws": ("creature weapon left", ()), "a pair of iron boots": ("boots", ("shins", "feet")),
    "a crown": ("", ()), "a chair": ("", ()), "a table with a helmet on it": ("", ()),
}


class Lines(unittest.TestCase):
    def test_each_place_has_its_line(self):
        self.assertEqual({*slots.SLOTS}, {*wardrobe.SLOTS})
        for name, slot in slots.SLOTS.items():
            self.assertIn(slot.seen, (slots.BODY, slots.HAND, slots.FLIGHT, slots.PICTURE), name)
            self.assertEqual(bool(slot.spot), not name.startswith("creature"), name)
            self.assertLessEqual({*slot.pieces}, {*slots.PIECES}, name)
            self.assertFalse(slot.pieces and slot.seen != slots.PICTURE, f"{name} is seen itself")

    def test_each_piece_of_an_armor_belongs_to_one_word(self):
        self.assertEqual(sorted(part for piece in slots.PIECES.values() for part in piece.parts), sorted(modelbox.BODY))

    def test_no_place_lies_on_another_one_in_the_window(self):
        spots = {name: slot.spot for name, slot in slots.SLOTS.items() if slot.spot}
        for name, (x, y, wide, high) in spots.items():
            self.assertTrue(x >= 0 and y >= 0 and x + wide <= slots.WINDOW[0] and y + high <= slots.WINDOW[1], name)
            for other, (x2, y2, wide2, high2) in spots.items():
                self.assertTrue(name == other or x + wide <= x2 or x2 + wide2 <= x or y + high <= y2 or y2 + high2 <= y, (name, other))

    def test_words_lead_to_the_place(self):
        for words, means in WORDS.items():
            self.assertEqual(slots.meant(words), means, words)
        self.assertEqual(slots.told("boots"), "only its picture in the inventory, and on the body the shins and feet of the armor")

    def test_what_goes_in_is_read_from_the_table_that_is_used(self):
        """Also what only a hak has: here a scabbard for the belt"""
        with mock.patch.dict(terrain.over, {"baseitems.2da": TABLE, "wswls_b_011.mdl": b"", "wswls_t_021.mdl": b"", "iit_scab_004.tga": b"", "wamar_001.mdl": b"", "iwamar_b_011.tga": b""}), mock.patch.object(tilebook, "base", dict):
            slots.names.cache_clear()
            try:
                there = {name: {row["label"]: slots.squares(row) for row in slots.kinds(name).values()} for name in slots.SLOTS}
                looks = [slots.looks(name, next(iter(slots.kinds(name).values())), picture=picture) for name, picture in (("right hand", False), ("belt", True), ("belt", False), ("arrows", False), ("arrows", True))]
            finally:
                slots.names.cache_clear()
        self.assertEqual({name: its for name, its in there.items() if its}, {"right hand": {"longsword": (1, 4)}, "left hand": {"longsword": (1, 4)}, "head": {"helmet": (2, 2)}, "arms": {"gloves": (2, 1)}, "arrows": {"arrow": (1, 2)},
                                                                             "belt": {"scabbard": (1, 3)}, **{name: {"longsword": (1, 4)} for name in ("creature weapon left", "creature weapon right", "creature bite")}})
        self.assertEqual(looks, [["wswls_b_011", "wswls_t_021"], ["iit_scab_004"], [], ["wamar_001"], ["iwamar_b_011"]])


@unittest.skipUnless(GAME, "needs the files of the installed game")
class Game(unittest.TestCase):
    def test_what_one_sees_is_what_has_models(self):
        """The game has a model of a thing exactly where the table says that one sees it. A sword that a creature has for a claw doesn't count, for it is made for a hand"""
        for name, slot in slots.SLOTS.items():
            rows = [row for row in slots.kinds(name).values() if not (name.startswith("creature") and int(row["EquipableSlots"], 16) & 0x30)]
            self.assertTrue(rows, name)
            self.assertEqual(any(slots.looks(name, row) for row in rows), slot.seen != slots.PICTURE, name)
            self.assertTrue(any(slots.looks(name, row, picture=True) for row in rows), name)

    def test_each_place_that_an_item_knows_is_known(self):
        """No base item goes into a place without a line"""
        table, known = hakbox.read_table("baseitems")[0], sum(bit for _, bit in wardrobe.SLOTS.values())
        self.assertFalse([row for row in table.rows if int(row[table.column("EquipableSlots")] or "0", 16) & ~known])
        self.assertLessEqual({int(row["ModelType"]) for name in slots.SLOTS for row in slots.kinds(name).values()}, {*slots.FORMS})

    def test_the_bones_are_those_of_a_body(self):
        body = {node.name.lower() for node in modeltext.read(terrain.found_file("pmh0.mdl", ())[0]).nodes}
        used = {bone for slot in slots.SLOTS.values() for bone in slot.bones} | {modelbox.BODY[part][0] for piece in slots.PIECES.values() for part in piece.parts}
        self.assertFalse(used - body)

    def test_they_lie_where_they_lie_in_the_window_of_the_game(self):
        """inv_equip.gui says where the lower left corner of each box is, and its model how large it is. Which of the two rings and of the three boxes for ammunition is which, it doesn't say"""
        base, found, square = tilebook.base(), {}, 0.332

        def walk(one):
            if str(model := one.get("Obj_ResRef") or "").lower().startswith("inv_eqp"):
                spots = [spot for node in modeltext.read(base[f"{model}.mdl".lower()]).nodes for spot in node.tables.get("verts") or []]
                wide, high = (max(float(spot[i]) for spot in spots) - min(float(spot[i]) for spot in spots) for i in (0, 1))
                found.setdefault(str(one["Obj_Tag"]).rstrip("123"), []).append([value / square for value in (float(one["Obj_X"]), slots.WINDOW[1] * square - float(one["Obj_Y"]) - high, wide, high)])
            for child in one.get("Obj_ChildList", []):
                walk(child)
        walk(gff.read(io.BytesIO(base["inv_equip.gui"]))[0])
        for box, names in {"ArmorBox": ["chest"], "HelmetBox": ["head"], "AmuletBox": ["neck"], "GauntletBox": ["arms"], "BeltBox": ["belt"], "BootBox": ["boots"], "CloakBox": ["cloak"], "LeftWeaponBox": ["left hand"],
                           "RightWeaponBox": ["right hand"], "RingBox": ["left ring", "right ring"], "AmmoBox": ["arrows", "bullets", "bolts"]}.items():
            for real, ours in zip(sorted(found[box]), sorted(slots.SLOTS[name].spot for name in names), strict=True):
                self.assertLess(max(abs(a - b) for a, b in zip(real, ours)), 0.3, (box, real, ours))


if __name__ == "__main__":
    unittest.main()
