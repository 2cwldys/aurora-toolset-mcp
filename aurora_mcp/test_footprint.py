"""Tests of the line that says which version made something"""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import erf, gff

import footprint
import hakbox
import newmodule
import shelf
from module_check import load_gff, packed

WEAPONS = SimpleNamespace(name="weapons", version="1.0")


def chest(comment="It stood in the old inn.", **more):
    return packed(gff.Struct(0xFFFFFFFF, Tag=gff.CExoString("CHEST"), Comment=gff.CExoString(comment), **more), b"UTP ")


def comment(data):
    import io
    return str(gff.read(io.BytesIO(data))[0]["Comment"])


class Line(unittest.TestCase):
    def setUp(self):
        for one in (mock.patch.dict(os.environ, AURORA_VERSION_LINE="on"), mock.patch.object(footprint, "update", lambda: 74), mock.patch.object(footprint.time, "strftime", lambda _: "2026-12-25")):
            one.start()
            self.addCleanup(one.stop)

    def test_it_names_the_update_the_library_and_the_day(self):
        self.assertEqual(footprint.line(), "Aurora toolset MCP, update 74 | 2026-12-25")
        with footprint.by(WEAPONS):
            self.assertEqual(footprint.line(), "Aurora toolset MCP, update 74 | weapons 1.0 | 2026-12-25")
            with footprint.by(None):
                self.assertNotIn("weapons", footprint.line())
        with mock.patch.dict(os.environ, AURORA_VERSION_LINE="off"):
            self.assertEqual((footprint.line(), footprint.marked({"a.utp": chest()})["a.utp"]), ("", chest()))

    def test_what_people_wrote_stays_and_readers_dont_see_it(self):
        with footprint.by(WEAPONS):
            made = footprint.marked({"a.utp": chest()})["a.utp"]
        self.assertEqual(comment(made), "It stood in the old inn.\r\nAurora toolset MCP, update 74 | weapons 1.0 | 2026-12-25")
        self.assertEqual(str(load_gff(made)[0]["Comment"]), "It stood in the old inn.")
        self.assertEqual(footprint.found(made), "Aurora toolset MCP, update 74 | weapons 1.0 | 2026-12-25")
        self.assertTrue(footprint.same(made, chest()))
        self.assertFalse(footprint.same(made, chest("Another one")))
        self.assertEqual(footprint.marked({"a.utp": made})["a.utp"], made)  # who made it counts, not who brings it in

    def test_a_later_change_replaces_it(self):
        old = footprint.marked({"a.utp": chest()})["a.utp"]
        with footprint.by(WEAPONS):
            for new in (footprint.marked({"a.utp": packed(*load_gff(old))}), footprint.marked({"a.utp": old}, again=True)):
                self.assertEqual(comment(new["a.utp"]).count("Aurora"), 1)
                self.assertIn("weapons", comment(new["a.utp"]))

    def test_the_engine_leaves_the_name_of_the_library_that_made_it(self):
        """link_areas laid a way out of an area, and nobody saw any more that the rooms in it came from a library"""
        with footprint.by(WEAPONS):
            before = footprint.marked({"a.utp": chest()})
        plain, changed = footprint.marked({"b.utp": chest()}), {name: chest("With a lamp") for name in ("a.utp", "b.utp", "c.utp")}
        with mock.patch.object(footprint.time, "strftime", lambda _: "2026-12-31"):
            lines = lambda: {name: footprint.found(data).partition("update 74 | ")[2] for name, data in footprint.marked(changed, again=True, before=before | plain).items()}
            self.assertEqual(lines(), {"a.utp": "weapons 1.0 | 2026-12-25", "b.utp": "2026-12-31", "c.utp": "2026-12-31"})
            with footprint.by(SimpleNamespace(name="rooms", version="1.0")):  # another library that changes it signs it
                self.assertEqual(lines()["a.utp"], "rooms 1.0 | 2026-12-31")

    def test_scripts_have_it_at_the_end_once(self):
        code = "\nvoid main()\n{\n}\n"
        once = footprint.on_script(code)
        self.assertEqual(once, "\nvoid main()\n{\n}\n\n// Aurora toolset MCP, update 74 | 2026-12-25\n")
        self.assertEqual(footprint.on_script(once), once)
        file = footprint.marked({"a.nss": b"// \x81 mine\r\nvoid main() {}\r\n"})["a.nss"]
        self.assertTrue(file.startswith(b"// \x81 mine\r\nvoid main() {}\r\n\r\n// Aurora"))
        self.assertEqual(footprint.marked({"a.nss": file}, again=True)["a.nss"], file)
        self.assertTrue(footprint.same(file, b"// \x81 mine\r\nvoid main() {}\r\n"))

    def test_a_script_keeps_the_line_ends_that_it_has(self):
        for end in ("\n", "\r\n"):
            code = f"void main()\n{{\n}}\n".replace("\n", end).encode("ascii")
            for made in (footprint.marked({"a.nss": code})["a.nss"], footprint.from_module("a.nss", code, "Chapter9", "a")):
                self.assertTrue(made.startswith(code), made)
                self.assertEqual((made.count(b"\r\n"), made.count(b"\n")), (5 * (end != "\n"), 5), made)

    def test_only_our_own_models_and_nothing_else(self):
        files = {"a.mdl": b"newmodel a\n", "b.mdl": b"#MAXMODEL ASCII\nnewmodel b\n", "c.mdl": b"\0\0\0\0binary", "d.tga": b"picture", "e.2da": b"2DA V2.0", "f.uti": b"broken", "g.git": b"things"}
        out = footprint.marked(files)
        self.assertEqual({name for name in files if out[name] != files[name]}, {"a.mdl"})
        self.assertTrue(footprint.same(out["a.mdl"], files["a.mdl"]))

    def test_a_hak_says_it_and_names_nobody_elses_files_as_ours(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(hakbox, "hak_folder", lambda: Path(folder)), mock.patch.object(hakbox, "games_own", lambda name: Path(folder) / "none"), \
                mock.patch.object(hakbox, "after", []):
            path, _ = hakbox.write("mine", {"a.mdl": b"newmodel a\n", "b.mdl": b"newmodel b\n", hakbox.CREDITS: hakbox.credits(["b.mdl | somebody | CC0"])}, about="Things")
            inside = hakbox.contents(path)
            with path.open("rb") as file:
                said = " ".join(erf.Reader(file).localized_strings.values())
            self.assertTrue(hakbox.ours(path))
        self.assertIn("| 2026-12-25", said)
        self.assertEqual((inside["a.mdl"][:20], inside["b.mdl"]), (b"# Aurora toolset MCP", b"newmodel b\n"))

    def test_a_new_module_has_it_as_a_variable(self):
        info = load_gff(newmodule.files("Old Harbor")["module.ifo"])[0]
        self.assertEqual([(str(one["Name"]), int(one["Type"]), str(one["Value"])) for one in info["VarTable"]], [("aurora_mcp", 3, footprint.line())])

    def test_nobody_else_writes_it_and_the_library_is_known_by_its_folder(self):
        home = Path(__file__).resolve().parent
        self.assertEqual([path.name for path in home.rglob("*.py") if path.name not in ("footprint.py", "test_footprint.py") and re.search(r"Aurora toolset MCP,? ?(?:update|\|)", path.read_text("utf-8"))], [])
        self.assertIsNone(shelf.of(footprint.line))
        maker = next((one.made for one in shelf.MAKERS if (home / "libraries" / "weapons") in Path(one.made.__code__.co_filename).parents), None)
        self.assertEqual(maker and shelf.of(maker).name, maker and "weapons")


class Wishes(unittest.TestCase):
    """The sentence that something was made from stands in its comment. So does more: what somebody wrote there, and which module it came from"""
    ORIGIN = "Brought from Ruby Hall > blade | 2026-12-25"

    def test_only_the_line_of_the_library_is_a_wish(self):
        both = lambda comment, wish, mark="make_thing: ": (footprint.wish_in(comment, mark), footprint.with_wish(comment, wish, mark))
        theirs = "For the smith's quest.\r\nmake_thing: {}\r\nAsk Bob first.\r\n" + self.ORIGIN
        self.assertEqual(both(theirs.format("a black sword | with gold trim"), "a red sword"), ("a black sword | with gold trim", theirs.format("a red sword")))
        self.assertEqual(both(f"an old chest\r\n{self.ORIGIN} | own", "a new chest", ""), ("an old chest", f"a new chest\r\n{self.ORIGIN} | own"))  # a thing has no mark, so its first line counts
        self.assertEqual(both("Bob's", "a sword"), ("", "Bob's\r\nmake_thing: a sword"))
        self.assertEqual(both("", "a sword", ""), ("", "a sword"))
        self.assertEqual(footprint.own_words(theirs), theirs.removesuffix(f"\r\n{self.ORIGIN}"))

    def test_a_line_that_an_older_version_broke_is_whole_again(self):
        for own in ("", " | own"):
            broken = f"make_thing: a black sword\r\n{self.ORIGIN}{own} | with a green glow"
            self.assertEqual(footprint.wish_in(broken, "make_thing: "), "a black sword | with a green glow")
            self.assertEqual(footprint.with_wish(broken, "a red sword", "make_thing: "), f"make_thing: a red sword\r\n{self.ORIGIN}{own}")


if __name__ == "__main__":
    unittest.main()
