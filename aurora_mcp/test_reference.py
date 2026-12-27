"""Tests of the search in the scripts and tables that the game brings: thousands of small files, and each is only opened once. All of them are made up here"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import reference


class Scripts(unittest.TestCase):
    """The scripts of the game are thousands of small files: read once, they are one text"""
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.folder = self.home / "NWNEEGameData" / "nwscript" / "game"
        self.folder.mkdir(parents=True)
        for n in range(reference.MANY + 20):
            (self.folder / f"zz_{n:04}.nss").write_bytes(b"void main()\r\n{\r\n    // number %d\r\n    ActionSit(oChair%d);\r\n}" % (n, n % 7) + b"\r\nint nLAST = 1;" * (n % 100 == 0))
        (self.folder / "zz_9999.nss").write_bytes(b"")
        disk = {}  # the server keeps it in a file, see Catalog.kept

        def keep(name, goes_by, make):
            if (name, goes_by) not in disk:
                disk[name, goes_by] = make()
            return disk[name, goes_by]
        for one in (mock.patch.object(reference, "HOME", self.home), mock.patch.object(reference, "keep", keep), mock.patch.object(reference, "_joined", {}), mock.patch.object(reference, "_listed", {})):
            self.enterContext(one)

    def test_one_text_says_the_same_as_the_files(self):
        texts = ("actionsit(ochair3)", "number 5", "void main", "LAST", "}", "int nlast = 1;", "zz_", "nothing like that")
        together = [reference.search(text) if len(text) > 2 else None for text in texts]
        self.assertTrue(reference._joined["game"][2])
        with mock.patch.object(reference, "MANY", 10 ** 6):
            self.assertEqual([reference.search(text) if len(text) > 2 else None for text in texts], together)
        self.assertEqual(reference.search("number 519"), ["zz_0519:3  // number 519"])
        self.assertEqual(len(together[0]), 61)

    def test_each_row_of_a_table_stands_below_its_own_columns(self):
        repository, inside, _ = reference.PLACES["tables"][:3]
        (folder := self.home / repository / inside).mkdir(parents=True)
        for n in range(reference.MANY + 5):
            (folder / f"zz_{n:03}.2da").write_bytes(b"2DA V2.0\r\n\r\n   Label   Color%d\r\n0   door%d   red\r\n" % (n, n))
        self.assertEqual(reference.search("door7   red", "tables"), ["zz_007.2da  Label Color7", "    0 door7 red"])
        self.assertTrue(reference._joined["tables"][2])

    def test_it_is_read_once_and_anew_when_a_script_changes(self):
        self.assertEqual(len(reference.search("number 7")), 11)
        reference._joined.clear()
        with mock.patch.object(Path, "read_bytes", side_effect=AssertionError("it was read already")):
            self.assertEqual(len(reference.search("number 7")), 11)
        (self.folder / "zz_0007.nss").unlink()
        (self.folder / "zz_0007.nss").write_bytes(b"// number 7000, and nothing else")
        self.assertIn("zz_0007:1  // number 7000, and nothing else", reference.search("number 7000"))


if __name__ == "__main__":
    unittest.main()
