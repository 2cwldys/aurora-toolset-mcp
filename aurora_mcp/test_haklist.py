"""Tests of the list of haks: which there are, which wins, and which can't go. None of them needs the game"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import erf, gff  # noqa: E402
from nwn.types import FileMagic, Gender, GenderedLanguage, Language  # noqa: E402

import asking  # noqa: E402
import aurora_mcp  # noqa: E402
import hakbox  # noqa: E402
import haklist  # noqa: E402
import paper  # noqa: E402
import test_smallgame  # noqa: E402
import toolset  # noqa: E402
import whole  # noqa: E402
from module_check import load_gff, packed  # noqa: E402

OPEN = aurora_mcp.open_module


def hak(home, name, files, ours=False):
    """ours: made with this tool, as its description says"""
    with (home / "hak" / f"{name}.hak").open("wb") as out, erf.Writer(out, FileMagic(b"HAK ")) as archive:
        if ours:
            archive.add_localized_string(GenderedLanguage(Language.ENGLISH, Gender.MALE), hakbox.MARK)
        for file, data in files.items():
            archive.add_file_data(file, data)


def chest(name):
    return packed(gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef("oak_chest"), Tag=gff.CExoString("OAK"), LocName=whole.words(name), PaletteID=gff.Byte(3)), FileMagic(b"UTP "))


def folder(name):
    """The palette of a hak with one chest in it"""
    row = gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef("oak_chest"))
    return packed(gff.Struct(0xFFFFFFFF, MAIN=gff.List([gff.Struct(0, NAME=gff.CExoString("Chests"), LIST=gff.List([row]))])), FileMagic(b"ITP "))


def with_haks(info, *names):
    """The settings of a module that uses these haks"""
    root, kind = load_gff(info)
    root["Mod_HakList"] = gff.List([gff.Struct(8, Mod_Hak=gff.CExoString(name)) for name in names])
    return packed(root, kind)


class Haks(unittest.TestCase):
    def setUp(self):
        self.small = self.enterContext(paper.opened(test_smallgame.world(), looks_first=False))
        self.enterContext(mock.patch.object(toolset.Aurora, "lacking", return_value="It isn't here."))
        self.enterContext(mock.patch.object(aurora_mcp, "looks_first", lambda: False))
        hak(self.small.home, "oak", {"oak_chest.utp": chest("Oak Chest"), "placeablepalcus.itp": folder("Oak Chest"), "oak.mdl": b"x", "ash.mdl": b"x"})
        hak(self.small.home, "ash", {"oak_chest.utp": chest("Ash Chest"), "placeablepalcus.itp": folder("Ash Chest")})
        aurora_mcp.session = None
        OPEN("lamp_shop", create=True)
        aurora_mcp.mcp._tool_manager.get_tool("new_area").fn(name="Hall", tileset="tkeep", width=4, height=4)

    def set(self, words):
        return "\n".join(map(str, aurora_mcp.mcp._tool_manager.get_tool("set_properties").fn(what="module", values={"Haks": words})))

    def listed(self):
        return json.loads(json.dumps(asking.choices("haks", aurora_mcp.session, aurora_mcp.module_haks())))

    def chests(self):
        return [name for code, name, _ in asking.choices("palette of placeable", aurora_mcp.session, aurora_mcp.module_haks())["rows"] if code == "oak_chest"]

    def test_the_list_says_what_is_there_and_the_upper_one_wins(self):
        self.assertEqual(([row[0] for row in self.listed()["rows"]], [row[0] for row in self.listed()["others"]]), ([], ["ash", "oak"]))
        self.assertIn("haks oak, ash", self.set("oak, ash.hak"))
        self.assertEqual([[name, said, areas] for name, _, said, areas in self.listed()["rows"]], [["oak", "2 models, 1 palette and 1 blueprint", []], ["ash", "1 palette and 1 blueprint", []]])
        self.assertEqual((self.chests(), self.listed()["others"]), (["Oak Chest"], []))  # its blueprints are in our palette
        self.assertIn("haks ash, oak", self.set("ash, oak"))
        self.assertEqual((aurora_mcp.module_haks(), self.chests()), (["ash", "oak"], ["Ash Chest"]))
        self.assertIn("as they were", self.set("ash, oak"))
        self.assertIn("haks none", self.set(""))
        self.assertEqual((aurora_mcp.module_haks(), self.chests()), ([], []))

    def test_a_newer_file_of_the_same_name_is_read_again(self):
        self.set("ash, oak")
        hak(self.small.home, "ash", {"oak_chest.utp": chest("Elm Chest"), "new_chest.utp": chest("New Chest")})
        self.assertIn("what lies in them now is listed", self.set("ash, oak"))
        self.assertEqual(self.chests(), ["Elm Chest"])
        self.assertIn("New Chest", [name for _, name, _ in asking.choices("palette of placeable", aurora_mcp.session, aurora_mcp.module_haks())["rows"]])

    def test_one_that_is_nowhere_and_one_that_an_area_stands_on_are_refused(self):
        with self.assertRaisesRegex(Exception, "Not in the game's hak folder: elm"):
            self.set("oak, elm")
        self.assertEqual(aurora_mcp.module_haks(), [])
        hak(self.small.home, "moor", {"moor01.set": b"[GENERAL]\n"})
        moor = {"moor.are": packed(gff.Struct(0xFFFFFFFF, Name=whole.words("The Moor"), Tileset=gff.ResRef("moor01")), FileMagic(b"ARE "))}
        self.assertEqual(haklist.stands_on(moor, ["oak", "moor"]), {"moor": ["The Moor"]})
        with self.assertRaisesRegex(ValueError, r"^The Moor stands on the ground of moor\.hak, .* Take that area away first"):
            haklist.wanted("oak", moor, ["oak", "moor"])
        self.assertEqual(haklist.wanted("moor", moor, ["oak", "moor"]), ["moor"])

    def test_a_tileset_that_an_area_stands_on_stays_in_its_hak(self):
        """The list of haks refused to let the whole hak go, but "Take out" let its .set go"""
        hak(self.small.home, "moor", {"moor01.set": b"[GENERAL]\n", "moor.mdl": b"x"})
        moor = {"moor.are": packed(gff.Struct(0xFFFFFFFF, Name=whole.words("The Moor"), Tileset=gff.ResRef("moor01")), FileMagic(b"ARE "))}
        with self.assertRaisesRegex(ValueError, r"^The Moor stands on the ground of moor\.hak, and couldn't be opened without it\. Take that area away first\. Nothing was changed\.$"):
            haklist.may_go("moor", ["MOOR01.set"], moor, ["oak", "moor"])
        haklist.may_go("moor", ["moor.mdl"], moor, ["oak", "moor"])
        haklist.may_go("oak", ["oak.mdl", "oak.set"], moor, ["oak", "moor"])
        hak(self.small.home, "ash", {"moor01.set": b"[GENERAL]\n"})
        haklist.may_go("moor", ["moor01.set"], moor, ["ash", "moor"])  # another one has it as well

    def test_what_a_hak_above_has_as_well_is_told(self):
        """A change went into a hak below another one with the same table. The answer said OK, and in the module nothing was different"""
        lamps = "\r\n".join(["2DA V2.0", "", "   Label Light", "0  Brass 3", ""]).encode()
        does = lambda tool, **given: "\n".join(map(str, [aurora_mcp.mcp._tool_manager.get_tool(tool).fn(**given)]))
        hak(self.small.home, "ash", {"lamps.2da": lamps, "a.mdl": b"x", "b.mdl": b"x"})
        given = {"table": "lamps", "changes": [{"row": 0, "set": {"Light": "5"}}], "hak": "mine"}
        self.set("ash")
        self.assertNotIn("lies above", does("change_2da", **given))  # the module hasn't got this one yet, and after_hak says so
        self.set("ash, mine")
        self.assertIn("Tell the user: lamps.2da is in ash.hak, too. That one lies above mine.hak, so it counts, and the module sees nothing of this. Do it in ash.hak, or put mine.hak above it.", does("change_2da", **given))
        self.assertIn("a.mdl and 1 more are in ash.hak, too", does("make_hak", hak="mine", files=["ash > a.mdl", "ash > b.mdl"]))
        self.set("mine, ash")
        self.assertNotIn("lies above", does("change_2da", **given))

    def test_a_hak_that_is_gone_from_the_folder_is_named(self):
        self.set("oak")
        (self.small.home / "hak" / "oak.hak").unlink()
        self.assertEqual(self.listed()["rows"], [["oak", None, "It isn't in your hak folder", []]])
        self.assertIn("haks none", self.set(""))  # and it can go


if __name__ == "__main__":
    unittest.main()
