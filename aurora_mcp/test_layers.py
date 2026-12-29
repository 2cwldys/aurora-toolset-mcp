"""An engine first, with libraries on top: the engine never imports what knows how to make things. See "Engine and libraries" in docs/DEVELOPING.md.
The rule itself stands in shelving.py: `shelf.py check` and the check of a pull request ask the same"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import shelf
import shelving
from shelving import imported, twice, unknown

HERE = Path(__file__).resolve().parent
shelf.load()
# A library lives in a folder of its own, aurora_mcp/libraries/NAME (see shelf.py). Its files that still lie among those of the engine would stand here: {"lanterns": "wicks oil"}. None does
LIBRARIES = {}
# Where the engine still imports from a library: {"jobs": "wicks"}. It is empty, also for aurora_mcp.py, and nothing new goes in
STILL = {}


class Layers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wrong = shelving.once()  # in a full check engine_rule.py asks the same

    def setUp(self):
        self.files = {path.stem: path for path in HERE.glob("*.py") if not path.stem.startswith("test_")}
        self.library = {file: name for name, files in LIBRARIES.items() for file in files.split()}
        self.folders = {path.parent.name: path.parent for path in sorted(HERE.glob("libraries/*/library.py"))}
        self.library.update({path.stem: name for name, folder in self.folders.items() for path in folder.glob("*.py")})

    def engine_with(self, source):
        """What is said about an engine with this file, and with a test that is none of its business"""
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (("lamps.py", source), ("test_lamps.py", "wicks\n")):
                Path(folder, name).write_text(text, "utf-8")
            return shelving.engine(Path(folder))

    def lamps(self, source, name="lamps.py"):
        """The folder of a library that is only this file"""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())) / "lamps"
        folder.mkdir()
        (folder / name).write_text(source, "utf-8")
        (folder / "library.py").write_text("", "utf-8")
        return folder

    def test_every_file_of_a_library_is_there_once(self):
        named = [file for files in LIBRARIES.values() for file in files.split()]
        self.assertEqual(set(named) - set(self.files), set(), "Not there any more: take them out of LIBRARIES")
        self.assertEqual(len(named), len(set(named)), "A file belongs to one library")

    def test_the_engine_imports_no_library(self):
        found = {(file, one) for file, path in self.files.items() if file not in self.library and (file != "aurora_mcp" or self.library.get(one) in self.folders)
                 for one in imported(path.read_text("utf-8")) if one in self.library}
        known = {(file, one) for file, ones in STILL.items() for one in ones.split()}
        self.assertEqual(sorted(found - known), [], "The engine must not import a library. Let the library register itself, or hand over what is needed as an argument. Is the first one a library itself? Then add it to LIBRARIES")
        self.assertEqual(sorted(known - found), [], "Mended: take these out of STILL")

    def test_every_library_in_a_folder_is_whole(self):
        self.assertEqual(shelf.BROKEN, {})
        self.assertEqual({*shelf.SHELF}, {*self.folders})
        names = [path.stem for folder in self.folders.values() for path in folder.glob("*.py") if path.stem != "library"] + [*self.files]
        self.assertEqual(sorted({name for name in names if names.count(name) > 1}), [], "Files are imported by their name, so each name is there once")
        self.assertEqual({*self.wrong}, {"", *self.folders})
        for name, wrong in self.wrong.items():
            self.assertEqual(wrong, [], f"{name or 'The engine'}: see docs/ENGINE.md")

    def test_a_name_that_is_taken_says_whose_it_is(self):
        """The library that can't be opened may be an old one, because a new one took its name first"""
        with mock.patch.dict(shelf.BROKEN, lamps="ValueError: these are there already: file armory, file jobs"):
            self.assertEqual(shelving.why_closed("lamps"), "it takes names that are there already: file armory of the library equipment, file jobs of the engine. Each name is there only once: call the new one differently")

    def test_no_library_works_in_the_windows_of_one_editor(self):
        """What it makes goes through bench, so it comes into the module whichever program has that open, see editors.py"""
        lamps = lambda line, name="lamps.py": shelving.in_its_files(self.lamps(line, name))
        for line, said in (("import background", "background"), ("def lit(work):\n    return work.desk.form()", ".desk"), ("def lit(drv):\n    drv.act('click', {})", '.act("click")'),
                           ("def lit(work):\n    work.do('button', text='OK')", '.do("button")')):
            self.assertEqual([one for one in lamps(line) if "windows" in one], [f"lamps.py works in the windows of one editor with {said}, and in another one it would do nothing. bench.jobs() does it in each of them: see Editors in docs/ENGINE.md"])
        self.assertEqual([one for one in lamps("import background", "test_lamps.py") if "windows" in one], [])
        asks = lambda hung: [one for one in shelving.in_its_sheet(mock.Mock(folder=self.lamps("import editors"), hung=hung, what="x", words="lamps?", parts=(), alive=(), traps={}, tries=(), tools=[])) if "who has the module open" in one]
        self.assertEqual((len(asks({})), asks({"editors.EDITORS": [1]})), (1, []))  # who brings an editor along has to know what that is

    def test_every_name_comes_from_somewhere(self):
        """A file that was moved forgets an import easily, and only the one sentence that needs it would show that"""
        self.assertEqual(unknown("import a\nb = a.c\ndef f(x):\n    global g\n    g = x\n    return [y for y in b if y] + d\n"), ["d"])
        self.assertEqual(self.engine_with("def lit():\n    return oil\n"), ["lamps.py uses oil, and nothing gives it that name: is an import missing?"])

    def test_no_name_is_given_twice(self):
        """The second one would replace the first without a word, for everybody who uses it. In a test that would be a test that never runs"""
        self.assertEqual(twice("def lit(): pass\nOIL = 1\nOIL = more(OIL)\ndef lit(): pass\n"), ["lit"])
        lamp = "class Lamp:\n    def __init__(self):\n        self.wick = 1\n    def oil(self): pass\n    @property\n    def glow(self): pass\n    @glow.setter\n    def glow(self, to): self.oils = to\n"
        self.assertEqual((twice(lamp), twice(lamp + "    def oil(self, much): pass\n"), twice(lamp + "    def wick(self): pass\n")), ([], ["oil"], ["wick"]))
        self.assertEqual({path.name: got for path in HERE.rglob("test_*.py") if (got := twice(path.read_text("utf-8")))}, {})
        self.assertEqual(self.engine_with("def lit(): pass\nlit = 1\n"), ["lamps.py gives the name lit twice, and only the last one counts: call one of them differently"])
        self.assertIn("lamps.py can't be read", self.engine_with("def lit(:\n")[0])

    def test_imports_are_found_wherever_they_stand(self):
        self.assertEqual(sorted(imported("import a, b.c\ndef f():\n    from d import e\n    import g as h\nfrom . import i\n")), ["a", "b", "d", "g"])


if __name__ == "__main__":
    unittest.main()
