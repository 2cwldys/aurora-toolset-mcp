"""Tests of the tables of a tileset: what they show, what a change writes into its file, and what is refused because the game or the toolset would trip over it."""
import io
import re
import unittest

import test_harness as base  # noqa: F401  (first: it keeps the tests away from the user's own files)
import colortext
import gfftree
import hakbox
import setbook
from module_check import load_gff
from nwn import gff
from nwn.types import FileMagic
from terrain import Tileset

RAW = """; A tileset for the tests
[GENERAL]
Name=TINY
Interior=0
HasHeightTransition=1
Transition=5
DisplayName=-1
UnlocalizedName=Tiny
Border=Grass
Default=Grass
Floor=Grass

[TERRAIN TYPES]
Count=2

[TERRAIN0]
Name=Grass
StrRef=-1

[TERRAIN1]
Name=Water
StrRef=-1

[CROSSER TYPES]
Count=1

[CROSSER0]
Name=Road

[PRIMARY RULES]
Count=1

[PRIMARY RULE0]
Placed=Water
PlacedHeight=0
Adjacent=Grass
AdjacentHeight=1
Changed=Grass
ChangedHeight=0

[SECONDARY RULES]
Count=0

[TILES]
Count=2

""" + "".join(f"[TILE{n}]\nModel=tiny_{n}\nWalkMesh=msb01\n" + "".join(f"{side}=Grass\n{side}Height=0\n" for side in setbook.SIDES) + "Top=\nRight=\nBottom=\nLeft=\n" + f"Doors=0\nPathNode=A\n\n{door}"
              for n, door in ((0, ""), (1, "[TILE1DOOR0]\nType=0\nX=0.0\nY=-5.0\nZ=0.0\nOrientation=180.0\n\n"))) + "[GROUPS]\nCount=1\n\n[GROUP0]\nName=House\nStrRef=-1\nRows=1\nColumns=1\nTile0=1\n"
THERE = {"tiny_0.mdl", "tiny_1.mdl", "tiny_2.mdl"}


def book(part, data=None):
    return setbook.Book(data or RAW.replace("\n", "\r\n").encode(), part)


class Tables(unittest.TestCase):
    def done(self, part, *changes):
        """The file afterwards, read again as another table wants it"""
        its = book(part)
        self.said = its.change([*changes], THERE.__contains__)
        return its.data()

    def test_what_nobody_touches_stays_letter_for_letter(self):
        for part in setbook.PARTS:
            self.assertEqual(book(part).data().decode(), RAW.replace("\n", "\r\n"), part)
        before, after = RAW.replace("\n", "\r\n").splitlines(), self.done("tiles", {"row": 1, "set": {"PathNode": "C"}}).decode().splitlines()
        self.assertEqual([(old, new) for old, new in zip(before, after) if old != new], [("PathNode=A", "PathNode=C")])
        self.assertEqual(len(before), len(after), "its wrong count of doors is none of our business")

    def test_the_five_tables(self):
        tiles = book("tiles")
        self.assertEqual((len(tiles.rows), tiles.rows[1][tiles.column("Doors")], tiles.columns[0]), (2, "0.0, -5.0, 0.0, 180.0, 0", "Model"))
        self.assertEqual(book("groups").rows, [["House", "-1", "1", "1", "1"]])
        self.assertEqual([row[:2] for row in book("grounds").rows], [["terrain", "Grass"], ["terrain", "Water"], ["crosser", "Road"]])
        self.assertEqual(book("rules").rows, [["primary", "Water", "0", "Grass", "1", "Grass", "0"]])
        self.assertIn(["GENERAL", "Transition", "5"], book("general").rows)
        self.assertEqual([setbook.meant(one) for one in ("ttr01.set", "ttr01 Groups", "ttr01.set rules", "tileset ttr01 tiles", "ttr01", "appearance", "talk table")],
                         [("ttr01", "tiles"), ("ttr01", "groups"), ("ttr01", "rules"), ("ttr01", "tiles"), None, None, None])

    def test_a_new_tile_comes_after_the_others_and_is_counted(self):
        data = self.done("tiles", {"row": "new", "copy_of": 1, "set": {"Model": "tiny_2", "TopLeft": "Water", "Top": "Road", "Doors": "0, 5, 0, 0, 0; 5, 0, 0, 90, 3"}})
        made = Tileset(data)
        self.assertEqual((len(made.tiles), made.models[2], made.tiles[2][0], made.edges[2][0], len(made.doors[2]), len(made.doors[1])), (3, "tiny_2", ("water", 0), "road", 2, 1))
        text = data.decode()
        self.assertEqual(re.search(r"\[TILES\]\r\nCount=(\d+)", text)[1], "3")
        self.assertLess(text.index("[TILE1DOOR0]"), text.index("[TILE2]"))
        self.assertLess(text.index("[TILE2DOOR1]"), text.index("[GROUPS]"))
        self.assertEqual(self.said, ["row 2: Model tiny_1 -> tiny_2, TopLeft Grass -> Water, Top empty -> Road, Doors 0.0, -5.0, 0.0, 180.0, 0 -> 0, 5, 0, 0, 0; 5, 0, 0, 90, 3 (a copy of row 1)"])

    def test_a_group_of_four_tiles(self):
        made = Tileset(self.done("groups", {"row": "new", "set": {"Name": "Square", "Rows": 2, "Columns": 2, "Tiles": "0 1 -1 0"}}, {"row": 0, "set": {"Rows": "1", "Columns": "2", "Tiles": "1 0"}}))
        self.assertEqual((made.groups[1], made.group_tiles), ({"name": "Square", "rows": 2, "columns": 2}, [[1, 0], [0, 1, -1, 0]]))

    def test_grounds_rules_and_the_whole(self):
        made = Tileset(self.done("grounds", {"row": "new", "set": {"Kind": "crosser", "Name": "Wall"}}))
        self.assertEqual((made.crossers, made.terrains), (["Road", "Wall"], ["Grass", "Water"]))
        self.assertIn("[SECONDARY RULE0]", self.done("rules", {"row": "new", "copy_of": 0, "set": {"Kind": "secondary"}}).decode())
        general = book("general")
        at = next(n for n, row in enumerate(general.rows) if row[1] == "Transition")
        self.assertEqual(Tileset(self.done("general", {"row": at, "set": {"Value": "4"}})).step, 4)

    def test_what_would_break_an_area_is_refused(self):
        border = next(n for n, row in enumerate(book("general").rows) if row[1] == "Border")
        for part, change, why in (("tiles", {"row": 0, "set": {"Model": "nobody_has"}}, "no model nobody_has"), ("tiles", {"row": 0, "set": {"Model": None}}, "none can go"),
                                  ("tiles", {"row": 0, "set": {"TopLeft": "Moss"}}, "has the grounds Grass, Water"), ("tiles", {"row": 0, "set": {"Left": "Fence"}}, "has the crossers Road"),
                                  ("tiles", {"row": 0, "set": {"TopLeftHeight": "high"}}, "whole number"), ("tiles", {"row": 0, "set": {"Doors": "in the south"}}, "x, y, z, angle, kind"),
                                  ("tiles", {"row": 7, "set": {"Top": "Road"}}, "rows 0 to 1"), ("tiles", {"row": 0, "set": {"Colour": "red"}}, "no column Colour"), ("tiles", {"row": 0, "set": {"Model": "a]\nb"}}, "can't hold"),
                                  ("groups", {"row": 0, "set": {"Tiles": "1 1"}}, "take 1 tiles, not 2"), ("groups", {"row": 0, "set": {"Tiles": "9"}}, "no tile 9"), ("grounds", {"row": 0, "set": {"Name": "Moss"}}, "stay"),
                                  ("grounds", {"row": "new", "set": {"Kind": "terrain", "Name": "road"}}, "already"), ("rules", {"row": 0, "set": {"Placed": "Moss"}}, "has the grounds"),
                                  ("general", {"row": border, "set": {"Value": "Moss"}}, "one of Grass, Water"), ("general", {"row": 0, "set": {"Value": "OTHER"}}, "belongs to the file"), ("general", {"row": "new", "set": {"Value": "1"}}, "none can be added")):
            with self.subTest(change), self.assertRaisesRegex(ValueError, why):
                self.done(part, change)

    def test_a_word_in_the_place_of_a_number_is_refused(self):
        """A step of "high" meters was taken, and after that no area on this ground could be read any more"""
        rows = {row[1]: n for n, row in enumerate(book("general").rows)}
        for part, change, why in (("general", {"row": rows["Transition"], "set": {"Value": "high"}}, "Transition is a number of meters"), ("general", {"row": rows["Transition"], "set": {"Value": "0"}}, "above 0"),
                                  ("general", {"row": rows["DisplayName"], "set": {"Value": "Tiny Town"}}, "UnlocalizedName"), ("groups", {"row": 0, "set": {"StrRef": "Hut"}}, "goes into Name"),
                                  ("tiles", {"row": "first", "set": {"PathNode": "C"}}, "row takes the number of a row, or \"new\", not 'first'"), ("tiles", {"copy_of": "House"}, "copy_of takes the number of a row, not")):
            with self.subTest(change), self.assertRaisesRegex(ValueError, why):
                self.done(part, change)
        with self.assertRaisesRegex(ValueError, "row takes the number of a row"):
            hakbox.change_table(hakbox.Table(b"2DA V2.0\n\nLabel\n0 One\n"), [{"row": "last", "set": {"Label": "Two"}}])
        for change in ({"row": rows["Transition"], "set": {"Value": "2.5"}}, {"row": rows["DisplayName"], "set": {"Value": 1605}}):
            self.done("general", change)
        self.done("groups", {"row": 0, "set": {"StrRef": None}})

    def test_the_first_one_of_its_kind_brings_the_part_that_counts_them(self):
        """A tileset without buildings has no [GROUPS] at all, and the first one ended in "list index out of range" """
        for part, gone, row, before, head, after in (
                ("groups", RAW[RAW.index("[GROUPS]"):], {"Name": "Hut", "Rows": 1, "Columns": 1, "Tiles": "0"}, "[TILE1DOOR0]", "[GROUPS]\r\nCount=1\r\n\r\n[GROUP0]", ""),
                ("rules", "[SECONDARY RULES]\nCount=0\n\n", {"Kind": "secondary", "Placed": "Water", "PlacedHeight": 0, "Adjacent": "Grass", "AdjacentHeight": 0, "Changed": "Grass", "ChangedHeight": 0},
                 "[PRIMARY RULE0]", "[SECONDARY RULES]\r\nCount=1\r\n\r\n[SECONDARY RULE0]", "[TILES]"),
                ("grounds", "[CROSSER TYPES]\nCount=1\n\n[CROSSER0]\nName=Road\n\n", {"Kind": "crosser", "Name": "Wall"}, "[TERRAIN1]", "[CROSSER TYPES]\r\nCount=1\r\n\r\n[CROSSER0]", "[PRIMARY RULES]"),
                ("groups", "[GROUPS]\nCount=1\n\n", {"Name": "Hut", "Rows": 1, "Columns": 1, "Tiles": "0"}, "[TILE1DOOR0]", "[GROUPS]\r\nCount=2\r\n\r\n[GROUP0]", "[GROUP1]")):
            with self.subTest(head):
                self.assertIn(gone, RAW)
                its = book(part, RAW.replace(gone, "").replace("\n", "\r\n").encode())
                its.change([{"row": "new", "set": row}], THERE.__contains__)
                text = its.data().decode()
                self.assertEqual([one for one in (before, head, after) if one not in text], [])
                self.assertEqual(sorted((before, head, after or "~"), key=lambda one: text.find(one) if one in text else len(text)), [before, head, after or "~"])
                self.assertEqual(len(Tileset(its.data()).tiles), 2)

    def test_a_tile_is_one_here_if_it_is_one_for_everybody_else(self):
        """The last tile had a comment behind its name. Here it was none, so the next new one got its number, and every area with that tile changed"""
        odd = RAW.replace("[TILE1]\n", "[TILE1] ; the second [of two\n").replace("[TILE0]\nModel", "[TILE0]\n# by hand = 1\nModel").replace("Name=House\nStrRef=-1\nRows=1\nColumns=1\nTile0=1", " Name=House\n StrRef=-1\n Rows=1\n Columns=1\n Tile0=1")
        data = odd.replace("\n", "\r\n").encode()
        its, theirs = book("tiles", data), Tileset(data)
        self.assertEqual([(row[0], row[its.column("PathNode")]) for row in its.rows], [(theirs.models[n], "A") for n in range(len(theirs.tiles))])
        self.assertNotIn("# by hand", its.columns)
        its.change([{"row": "new", "copy_of": 0, "set": {"Model": "tiny_2"}}], THERE.__contains__)
        self.assertEqual(Tileset(its.data()).models, {0: "tiny_0", 1: "tiny_1", 2: "tiny_2"})
        self.assertIn("[TILE1]\r\n; the second [of two\r\nModel=tiny_1", its.data().decode())
        groups = book("groups", data)
        groups.change([{"row": 0, "set": {"Columns": 2, "Tiles": "0 1"}}], THERE.__contains__)
        text = groups.data().decode()
        self.assertEqual((Tileset(groups.data()).group_tiles, text.lower().count("tile0="), text.count("Columns=")), ([[0, 1]], 1, 1))
        self.assertEqual(len(setbook.sections("[GENERAL]\nName=A\n[TILES]")), 3)

    def test_only_what_somebody_touches_is_looked_at(self):
        """The game's own files have tiles that lean by 45 degrees and grounds that nobody listed, and 30 of them could not be copied. A house with a tile too few couldn't even get another name"""
        odd = RAW.replace("Model=tiny_0\nWalkMesh=msb01\nTopLeft=Grass", "Model=long_gone\nWalkMesh=msb01\nTopLeft=Room").replace("PathNode=A\n", "PathNode=A\nOrientation=45\n", 1).replace("Columns=1\nTile0=1", "Columns=2\nTile0=412")
        its = book("tiles", odd.encode())
        its.change([{"row": "new", "copy_of": 0, "set": {"PathNode": "C"}}, {"row": 0, "set": {"Top": "Road"}}], THERE.__contains__)
        new = dict(zip(its.columns, its.rows[2]))
        self.assertEqual([new[one] for one in ("Model", "TopLeft", "Orientation", "PathNode")], ["long_gone", "Room", "45", "C"])
        for touched, why in (({"TopLeft": "Room"}, "has the grounds"), ({"Orientation": 45}, "0, 90, 180 or 270"), ({"Model": "long_gone"}, "no model long_gone")):
            with self.subTest(touched), self.assertRaisesRegex(ValueError, why):
                book("tiles", odd.encode()).change([{"row": "new", "copy_of": 1, "set": touched}], THERE.__contains__)
        groups = book("groups", odd.encode())
        groups.change([{"row": 0, "set": {"Name": "Hut", "StrRef": 12}}, {"row": "new", "copy_of": 0, "set": {"Name": "Shed"}}], THERE.__contains__)
        self.assertEqual(groups.rows, [["Hut", "12", "1", "2", "412"], ["Shed", "12", "1", "2", "412"]])
        for touched, why in (({"Rows": 2}, "take 4 tiles, not 1"), ({"Tiles": "0 412"}, "no tile 412")):
            with self.subTest(touched), self.assertRaisesRegex(ValueError, why):
                book("groups", odd.encode()).change([{"row": 0, "set": touched}], THERE.__contains__)

    def test_letters_that_the_game_has_not_are_refused(self):
        """"Łódź" stood in the file as "?ód?", and the answer said Łódź. In a table it was "'charmap' codec can't encode character" """
        with self.assertRaisesRegex(ValueError, "no letters Ł, ź, so 'Łódź' can't be written like that. Nothing was changed"):
            self.done("groups", {"row": 0, "set": {"Name": "Łódź"}})
        table = hakbox.Table("2DA V2.0\n\nLabel Name\n0 One Gr\x81n\n".encode(colortext.WHOLE))  # a letter that only some tables of others have
        with self.assertRaisesRegex(ValueError, "no letters Ł, ź"):
            hakbox.change_table(table, [{"row": 0, "set": {"Label": "Łódź"}}])
        hakbox.change_table(table, [{"row": 0, "set": {"Label": "Größe"}}])
        self.assertIn("Größe Gr".encode("cp1252") + b"\x81n", table.data().replace(b"  ", b" "))
        its = RAW.replace("Name=House", "Name=H\x81user").replace("\n", "\r\n").encode(colortext.WHOLE)
        self.assertEqual(book("groups", its).data(), its)
        self.assertIn("Name=Häuser".encode("cp1252"), self.done("groups", {"row": 0, "set": {"Name": "Häuser"}}))

    def test_a_new_group_stands_in_the_palette(self):
        root = gff.Struct(0xFFFFFFFF, MAIN=gff.List([gff.Struct(0, NAME=gff.CExoString("Features"), ID=gff.Byte(0), LIST=gff.List([])), gff.Struct(0, NAME=gff.CExoString("Groups"), ID=gff.Byte(1), LIST=gff.List([]))]))
        out = io.BytesIO()
        gfftree.write(out, root, FileMagic(b"ITP "))
        files = {"tiny.set": RAW.encode(), "tinypalstd.itp": out.getvalue(), **{name: b"" for name in THERE}}

        def found(name, haks=()):
            if name not in files:
                raise ValueError(name)
            return files[name], "a hak"
        with base.mock.patch.object(setbook, "found_file", found):
            new, said = setbook.changed("tiny", "groups", [{"row": "new", "set": {"Name": "Barn", "Rows": 1, "Columns": 1, "Tiles": "0"}}], "no_such_hak_here", ())
            self.assertEqual({*new}, {"tiny.set", "tinypalstd.itp"})
            self.assertEqual([(str(one["NAME"]), str(one["RESREF"])) for one in load_gff(new["tinypalstd.itp"])[0]["MAIN"][0]["LIST"]], [("Barn", "tiny_0")])
            self.assertIn("Barn stands in the palette", said[-1])
            self.assertEqual({*setbook.changed("tiny", "groups", [{"row": 0, "set": {"Name": "Hut"}}], "no_such_hak_here", ())[0]}, {"tiny.set"})
            shown = setbook.shown("tiny", "tiles", (), columns=["Model", "Doors"])
            self.assertIn("Tiny (tiny.set), tiles: 2 rows.", shown)
            self.assertIn("1 | tiny_1 | 0.0, -5.0, 0.0, 180.0, 0", shown)
            self.assertIn("Part of House.", setbook.row("tiny", "tiles", 1, ())["lines"])

    def test_the_palette_goes_along_with_its_building(self):
        """A house with another first tile was gone from the palette, for that finds it by the model of this tile. And with another name it still had the old one there"""
        leaf = lambda name, model: gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef(model))
        folder = lambda name, n, *rows: gff.Struct(0, NAME=gff.CExoString(name), ID=gff.Byte(n), LIST=gff.List(rows))
        out = io.BytesIO()
        gfftree.write(out, gff.Struct(0xFFFFFFFF, MAIN=gff.List([folder("Terrain", 0, leaf("Meadow", "grass")), folder("Features", 1, leaf("Old House", "tiny_1")), folder("Groups", 2)])), FileMagic(b"ITP "))
        files = {"tiny.set": (RAW + "\n[GROUP1]\nName=Hidden\nStrRef=-1\nRows=1\nColumns=1\nTile0=0\n").replace("[GROUPS]\nCount=1", "[GROUPS]\nCount=2").encode(), "tinypalstd.itp": out.getvalue(), **{name: b"" for name in THERE}}

        def found(name, haks=()):
            if name not in files:
                raise ValueError(name)
            return files[name], "a hak"

        def done(part, *changes):
            new, said = setbook.changed("tiny", part, [*changes], "no_such_hak_here", ())
            rows = load_gff(new["tinypalstd.itp"])[0]["MAIN"] if "tinypalstd.itp" in new else ()
            return [(str(one.get("NAME", "")), one.get("STRREF"), str(one["RESREF"])) for row in rows for one in row["LIST"]], " ".join(said[len(changes):])
        meadow = ("Meadow", None, "grass")
        with base.mock.patch.object(setbook, "found_file", found), base.mock.patch.object(setbook.palette, "text_of", lambda number: {77: "Cottage"}.get(number, "")):
            self.assertEqual(done("groups", {"row": 0, "set": {"Tiles": "0"}}), ([meadow, ("Old House", None, "tiny_0")], "its entry in the palette goes along: House"))
            self.assertEqual(done("tiles", {"row": 1, "set": {"Model": "tiny_2"}})[0], [meadow, ("Old House", None, "tiny_2")])
            self.assertEqual(done("groups", {"row": 0, "set": {"Name": "Hut"}})[0], [meadow, ("Hut", None, "tiny_1")])
            self.assertEqual(done("groups", {"row": 0, "set": {"StrRef": 77}})[0], [meadow, ("", 77, "tiny_1")])
            self.assertEqual(done("groups", {"row": 1, "set": {"Name": "Shed"}}), ([], "Shed has no entry in the palette, so nothing was changed there"))
            self.assertIn("LOOK: House has no tile any more", done("groups", {"row": 0, "set": {"Tiles": "-1"}})[1])
            self.assertEqual(done("groups", {"row": 0, "set": {"Rows": "1"}}), ([], ""))
            self.assertEqual(done("tiles", {"row": 1, "set": {"PathNode": "C"}}), ([], ""))
            files["tiny.set"] = files["tiny.set"].replace(b"Name=House\nStrRef=-1", b"Name=House\nStrRef=77").replace(b"Tile0=0", b"Tile0=412")
            self.assertEqual(done("groups", {"row": 0, "set": {"Name": "Hut"}}), ([], 'people still see "Cottage", which is the text with the number 77. Without a StrRef its Name counts'))
            self.assertIn("LOOK: Ruin has no tile that is there", done("groups", {"row": "new", "copy_of": 1, "set": {"Name": "Ruin"}})[1])

    def test_every_tileset_of_the_game_comes_back_as_it_was(self):
        try:
            data = setbook.found_file("ttr01.set")[0]
        except (ValueError, OSError):
            self.skipTest("needs the installed game")
        for name in ("ttr01", "tin01", "tcn01", "tdc01"):
            data = setbook.found_file(f"{name}.set")[0]
            for part in setbook.PARTS:
                its = setbook.Book(data, part)
                self.assertEqual(setbook.sections(its.data()), setbook.sections(data), (name, part))
                rows = [[*row] for row in its.rows]
                for n in range(len(rows)):
                    its.write(n, {*its.columns})
                self.assertEqual(setbook.Book(its.data(), part).rows, rows, (name, part))


if __name__ == "__main__":
    unittest.main()
