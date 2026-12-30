"""Tests of how haks are looked into"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import erf
from nwn.types import FileMagic

import claims
import hakbox
import hakfile
import rulebook
import stage
import terrain
from hakfile import Hak
from terrain import found_file
from test_smallgame import table


def written(path, **files):
    with path.open("wb") as handle, erf.Writer(handle, FileMagic(b"HAK ")) as out:
        for name, data in files.items():
            out.add_file_data(f"{name}.2da", data)


class Looking(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(terrain.environ, "resolve_alias", lambda _: self.folder))
        self.enterContext(mock.patch.object(hakfile, "known", {}))
        self.path = self.folder / "lamps.hak"
        written(self.path, lamp=b"one", post=b"two")
        self.reads = self.enterContext(mock.patch.object(hakfile.erf, "Reader", wraps=erf.Reader))

    def test_its_list_is_read_once_for_all_who_look_for_a_file(self):
        written(self.folder / "others.hak", lamp=b"not this one", flame=b"three")
        for _ in range(5):
            self.assertEqual([terrain.found_file(name, ("lamps", "gone", "others")) for name in ("lamp.2da", "flame.2da")], [(b"one", "the hak lamps"), (b"three", "the hak others")])
            pictures = stage.Pictures(self.folder / "page", {}, ("lamps", "gone", "others"))
            self.assertEqual((pictures.find("post.2da"), pictures.find("flame.2da")), (b"two", b"three"))
            self.assertEqual(sorted(hakbox.files_of(self.path)), ["lamp.2da", "post.2da"])
            with mock.patch.object(rulebook, "base", dict), mock.patch.object(hakbox, "games_own", lambda name: self.folder / "none" / name):
                self.assertEqual(rulebook.Shelf(("lamps", "others")).get("flame.2da"), b"three")
        self.assertEqual(self.reads.call_count, 2)

    def test_one_that_was_written_anew_is_another_one(self):
        hak = Hak(self.path)
        self.assertEqual(hak["lamp.2da"], b"one")
        written(self.path, lamp=b"three", flame=b"four")
        self.assertEqual((sorted(hak), hak["lamp.2da"]), (["flame.2da", "lamp.2da"], b"three"))
        written(self.folder / "new", lamp=b"seven", spark=b"nine")
        (self.folder / "new").replace(self.path)  # as large as before, and maybe within the same moment
        self.assertEqual((sorted(hak), hak["lamp.2da"], "flame.2da" in hak), (["lamp.2da", "spark.2da"], b"seven", False))
        self.path.unlink()
        self.assertEqual((len(hak), "lamp.2da" in hak), (0, False))

    def test_one_that_another_program_holds_is_named_and_says_what_to_do(self):
        """It was "[Errno 13] Permission denied" with the whole path"""
        def held(path, *more):
            raise PermissionError(13, "Permission denied", str(path))
        with mock.patch.object(hakfile, "open", held, create=True), mock.patch.object(Path, "open", held):
            for look in (lambda: Hak(self.path)["lamp.2da"], lambda: hakbox.contents(self.path), lambda: hakbox.files_of(self.path)):
                for kind in (ValueError, OSError):  # whoever goes on without it catches the one or the other
                    with self.assertRaises(kind) as told:
                        look()
                    self.assertRegex(str(told.exception), r"^lamps\.hak is held by another program just now, .* Close it there, and try once more\.$")

    def test_it_says_what_the_reader_of_the_package_says(self):
        hak = Hak(self.path)
        with self.path.open("rb") as file:
            right = erf.Reader(file)
            self.assertEqual((hak.filenames, dict(hak), len(hak), hak["LAMP.2DA"], "Lamp.2da" in hak), (right.filenames, dict(right), 2, b"one", True))
        with self.assertRaises(KeyError):
            hak["flame.2da"]
        self.path.write_bytes(b"no hak at all")
        with self.assertRaises(ValueError):
            "lamp.2da" in hak

    def test_a_table_is_only_taken_apart_once(self):
        """And whoever changes theirs changes nobody else's"""
        table = lambda *rows: "\r\n".join(["2DA V2.0", "", " Label Glow", *(f"{n} {row}" for n, row in enumerate(rows))]).encode()
        written(self.path, lamp=table("Oil 3", "Wax ****"), post=b"two")
        hakbox.apart.cache_clear()
        hakbox.at_hand.clear()
        self.addCleanup(hakbox.apart.cache_clear)
        first = hakbox.read_table("lamp", ("lamps",))[0]
        first.rows[0][1], first.columns[0] = "9", "Name"
        first.rows.append(["Gas", "7"])
        again = hakbox.read_table("lamp", ("lamps",))[0]
        self.assertEqual((again.columns, again.rows, hakbox.apart.cache_info().misses), (["Label", "Glow"], [["Oil", "3"], ["Wax", None]], 1))
        written(self.path, lamp=table("Oil 4"), post=b"two")
        self.assertEqual(hakbox.read_table("lamp", ("lamps",))[0].rows, [["Oil", "4"]])

    def test_a_line_without_quotes_is_read_the_quick_way_and_gives_the_same(self):
        """appearance.2da has 15000 lines, and nearly none has a quote. Both ways are asked for the same table here"""
        lines = ["0 Oil 3", "1  Wax\t****  ", '2 "Old oil" 4', '3 "" "5"', "4 Gas", "5 Tar 6 7 8", '6 a"b 9', '7 "open end', "9 Fat 1"]
        table = hakbox.Table("\r\n".join(["2DA V2.0", "", " Label Glow", *lines]).encode())
        self.assertEqual(table.rows, [["Oil", "3"], ["Wax", None], ["Old oil", "4"], [None, "5"], ["Gas", None], ["Tar", "6", "7", "8"], ['a"b', "9"], ["open end", None], ["Fat", "1"]])
        self.assertEqual([note.split(":")[0] for note in table.notes], ["row 5 has more cells than there are columns", "line 8 is labelled '9'"])
        slow = hakbox.Table("\r\n".join(["2DA V2.0", "", " Label Glow", *(f'{line} "" ""' if len(line.split()) < 3 and '"' not in line else line for line in lines[:2])]).encode())
        self.assertEqual(slow.rows, table.rows[:2])

    def test_a_table_that_is_as_it_was_isnt_even_read(self):
        """For eleven people the tables were read 478 times. A hak from just now is read each time: a second save within the same tick of the clock would look the same"""
        table = lambda label: f"2DA V2.0\r\n\r\n Label\r\n0 {label}\r\n".encode()
        written(self.path, lamp=table("Oil"))
        self.addCleanup(hakbox.at_hand.clear)
        hakbox.at_hand.clear()
        rows = lambda: hakbox.read_table("lamp", ("lamps",))[0].rows
        with mock.patch.object(Hak, "__getitem__", autospec=True, side_effect=Hak.__getitem__) as found:
            self.assertEqual((rows(), rows(), found.call_count), ([["Oil"]], [["Oil"]], 2))
            long_ago = self.path.stat().st_mtime - 60
            os.utime(self.path, (long_ago, long_ago))
            for _ in range(3):
                (mine := rows())[0][0] = "Gas"  # and whoever changes theirs changes nobody else's
                self.assertEqual((mine, rows(), found.call_count), ([["Gas"]], [["Oil"]], 3))
            written(self.path, lamp=table("Wax"))
            self.assertEqual((rows(), found.call_count), ([["Wax"]], 4))

    def test_what_was_read_out_of_a_file_stays_while_it_is_the_same(self):
        """Whoever made a barrel had one file more in their hak, and for it all tiles of the area were read again: half a second for each new thing"""
        made = []

        @terrain.while_same(".2da")
        def read(name, more=1, haks=()):
            made.append((name, more))
            try:
                return [found_file(f"{name}.2da", haks)[0]] * more
            except ValueError:
                return None

        @terrain.while_same(of=lambda name, haks: read(name, 1, haks))
        def twice(name, haks=()):
            made.append(name)
            return read(name, 1, haks)[0] * 2
        game = {"tile.2da": b"grass"}
        with mock.patch.object(terrain, "game_files", lambda: game), mock.patch.object(terrain, "over", {}):
            first = read("tile", haks=("lamps",))
            self.assertEqual((first, read("lamp", 2, ("lamps",)), read("gone", haks=("lamps",)), twice("tile", ("lamps",)), len(made)), ([b"grass"], [b"one"] * 2, None, b"grassgrass", 4))
            written(self.path, lamp=b"six", post=b"two", bench=b"new")  # a new thing
            self.assertIs(read("tile", haks=("lamps",)), first)
            self.assertIs(read("tile", haks=("lamps", "others")), first)  # another hak came along
            self.assertEqual((twice("tile", ("lamps",)), read("gone", haks=("lamps",)), len(made)), (b"grassgrass", None, 4))
            self.assertEqual((read("lamp", 2, ("lamps",)), len(made)), ([b"six"] * 2, 5))  # only what lies in that hak is read again
            game["tile.2da"] = b"stone"
            self.assertEqual((read("tile", haks=("lamps",)), twice("tile", ("lamps",)), len(made)), ([b"stone"], b"stonestone", 7))
            terrain.over = {"tile.2da": b"only shown"}
            self.assertEqual(read("tile", haks=("lamps",)), [b"only shown"])
            written(self.path, tile=b"mine")
            terrain.over = {}
            self.assertEqual((read("tile", haks=("lamps",)), read("tile")), ([b"mine"], [b"stone"]))

    def test_a_large_table_is_written_as_a_small_one_is(self):
        """placeables.2da has 16000 rows, and a new thing changes one of them: each row is only put together once"""
        rows = [["Oil lamp", "3", None], ["", "tab\there", "x"], [None, None, None], ["Wax", None, "9"]]
        small, large = (hakbox.Table(b"2DA V2.0\r\n\r\n Label Glow More\r\n0 a b c\r\n") for _ in range(2))
        small.rows, large.rows = rows, rows * 1000
        plain = lambda table: [" ".join(line.split()[1:]) for line in table.data().decode().split("\r\n")[3:-1]]
        self.assertEqual(plain(large), plain(small) * 1000)
        self.assertEqual(hakbox.Table(large.data()).rows[4:8], [["Oil lamp", "3", None], [None, "tab\there", "x"], [None] * 3, ["Wax", None, "9"]])
        large.rows[5] = ["Tar", "1", "2"]
        self.assertEqual(large.data().decode().split("\r\n")[8], "5 Tar 1 2")
        self.assertEqual([hakbox.unused(row) for row in ([None] * 3, ["USER", None, None], ["USER", "x", "y"], ["Oil", None, None], ["bd_reserved", "a", None], [None, "a", "User"])], [True, True, False, False, True, True])

    def test_nobody_finds_it_in_use(self):
        """Windows lets nobody replace a file that somebody has open, and a preview reads haks all the time"""
        pictures, hak, shelf = stage.Pictures(self.folder / "page", {}, ("lamps",)), Hak(self.path), Hak(self.path)
        self.assertEqual((pictures.find("lamp.2da"), hak["post.2da"], shelf["post.2da"]), (b"one", b"two", b"two"))
        written(self.folder / "new", lamp=b"three")
        (self.folder / "new").replace(self.path)
        self.assertEqual(pictures.find("lamp.2da"), b"three")

    def test_who_goes_through_all_of_it_opens_it_once(self):
        """A check of 20,000 files took two seconds more, one opening for each"""
        with mock.patch.object(hakfile, "open", wraps=open, create=True) as opens:
            whole = Hak(self.path).in_memory()
            self.assertEqual(({name: whole[name] for name in whole.filenames}, opens.call_count), ({"lamp.2da": b"one", "post.2da": b"two"}, 1))
            with mock.patch.object(hakfile, "LARGE", 10):
                giant = Hak(self.path)
                self.assertIs(giant.in_memory(), giant)
        self.assertEqual(len(Hak(self.folder / "gone.hak").in_memory()), 0)
        with mock.patch.object(rulebook, "base", dict), mock.patch.object(Hak, "__getitem__", side_effect=AssertionError("one after the other")), mock.patch.object(rulebook.Shelf, "get", return_value=None):
            self.assertIn("lamps.hak: 2 files", rulebook.check(rulebook.Shelf(("lamps",)), "lamps"))

    def test_what_an_older_table_lost_and_where_new_rows_stand(self):
        """The check said "Nothing is broken" of a table from before an update of the game, which hides all that came with it"""
        game = {"lamps.2da": table("LABEL Glow Heat", "Lantern 1 1", "Torch 2 1", "**** **** ****", "Candle 1 0", *["USER **** ****"] * 56, "Beacon 9 9")}
        written(self.folder / "old.hak", lamps=table("LABEL Glow", "Lantern 1", "Torch 2", "Torch 3"))
        written(self.folder / "own.hak", lamps=table("LABEL Glow Heat", "**** **** ****", "Torch 2 1", "**** **** ****", "Candle 1 0", "Flare 3 3", *["USER **** ****"] * 55, "Beacon 9 9"))
        with mock.patch.object(rulebook, "base", lambda: game):
            shelf = rulebook.Shelf(("old",))
            said = rulebook.check(shelf, "old")
            for part in ("BROKEN: lamps.2da ends at row 2, and the game's own at 60. 2 rows are gone with that (Candle, Beacon)", 'merge_2da(["lamps"], "my_merged")', "Note: lamps.2da was made for an older game, it has no column Heat",
                         "rows 1-2 are all called Torch", "row 2 (Torch) stands where the next update of the game may put something of its own. It keeps 4 to 59 free"):
                self.assertIn(part, said)
            whole = rulebook.merged(shelf, "lamps", shelf.haks)[0]  # and what it says to do works
            self.assertEqual([whole.rows[n] for n in (0, 2, 3, 60)], [["Lantern", "1", "1"], ["Torch", "3", None], ["Candle", "1", "0"], ["Beacon", "9", "9"]])
            said = rulebook.check(rulebook.Shelf(("own",)), "own")
            self.assertIn("nothing stands in row 0, where the game has Lantern", said)
            self.assertNotRegex(said, "BROKEN|called Flare|may put something")  # row 4 is one of those that are kept free
            with self.assertRaisesRegex(ValueError, "nothing to merge"):
                rulebook.merged(rulebook.Shelf(("own",)), "lamps", ("own",))

    def test_a_new_row_keeps_clear_of_what_others_have_reserved(self):
        """Whoever adds CEP later would find two things in one row"""
        cases = (("loadscreens", 210, "", 250), ("loadscreens", 209, "", 209), (None, 210, "", 210), ("classes", 43, "", 43), ("placeables", 1500, "USER", 4000), ("wingmodel", 91, "", 91))
        for name, full, free, wanted in cases:  # the table, so many rows with something in them, what stands in the 3000 after them, the row of the new one
            with self.subTest(name=name, full=full):
                its = hakbox.Table(table("LABEL Glow", *["Lamp 1"] * full, *[f"{free} ****"] * (3000 if free else 0)))
                its.name = name and f"{name}.2da"
                rows = len(its.rows)
                self.assertEqual((hakbox.new_row(its), len(its.rows)), (wanted, max(rows, wanted + 1)))
                self.assertEqual({len(row) for row in its.rows}, {2})
        self.assertEqual((claims.whose("feat.2da", 1800), claims.whose("feat", 1799), claims.whose("lamps", 5), claims.told("skyboxes")), ("PRC", "", "", "7 Ossian, 7 CSP, 30-84 CSP, 100-199 CEP"))

    def test_the_list_of_reserved_rows_is_read_whole(self):
        lines = [line for line in claims.LIST.read_text("utf-8").splitlines() if line and not line.startswith("#")]
        self.assertEqual({table: len(some) for table, some in claims.ranges().items()}, {line.partition(":")[0]: line.count(",") + 1 for line in lines})
        self.assertEqual([one for some in claims.ranges().values() for one in some if one[0] > one[1]], [])

    def test_only_so_many_lists_are_kept(self):
        with mock.patch.object(hakfile, "MOST", 2):
            for name in ("one", "two", "three"):
                written(self.folder / f"{name}.hak", lamp=name.encode())
                self.assertEqual(Hak(self.folder / f"{name}.hak")["lamp.2da"], name.encode())
            self.assertEqual([Path(one).stem for one in hakfile.known], ["two", "three"])


if __name__ == "__main__":
    unittest.main()
