"""Tests of what is made ready for the game's compiler. The last one compiles all scripts of the original game, if submodules/neverwinter.nim was fetched"""
import os
import sys
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import wholescript

try:
    from nwn.nwscript import comp  # a part of it is made for each kind of computer
except (ImportError, OSError):
    comp = None

SPEC = b"void PrintString(string s);\nint GetIsPC(object o);\n"
CORPUS = Path(__file__).resolve().parents[1] / "submodules/neverwinter.nim/tests/nwscript"
PARTS = 3  # programs at the same time: threads wait for each other here, 48 seconds instead of 11


def refused(folder, part):
    """Every third script of the game that doesn't compile, though it isn't an include"""
    files, out = {name.lower(): Path(folder) / name for name in os.listdir(folder)}, []
    for name in sorted(name[:-4] for name in files if name.endswith(".nss") and name != "nwscript.nss")[part::PARTS]:
        try:
            wholescript.Whole(comp, lambda one: files[one.lower()].read_bytes() if one.lower() in files else None).compile(name)
        except comp.CompilationError as err:
            if "NO FUNCTION MAIN" not in err.message:
                out.append(name)
    return out


@unittest.skipUnless(comp, "the game's compiler doesn't run here")
class Ready(unittest.TestCase):
    def made(self, name="t", **code):
        files = {"nwscript.nss": SPEC, **{f"{one}.nss": text.encode("cp1252") for one, text in code.items()}}
        before = dict(files)
        ready = wholescript.Whole(comp, lambda one: files.get(one.lower()))
        out = ready.compile(name)
        self.assertEqual(files, before)  # nobody's code is changed
        return out, ready.taken

    def refused(self, words, **code):
        with self.assertRaisesRegex(comp.CompilationError, words):
            self.made(**code)

    def test_main_may_stand_in_an_include(self):
        plain, _ = self.made(t='void main() { PrintString("a"); }')
        self.assertEqual(self.made(t='// all of it is there\n#include "far"\n', far='void main() { PrintString("a"); }')[0], plain)
        self.assertEqual(self.made(t='#include "near"\n', near='#include "FAR"\n', far='void main() { PrintString("a"); }')[0], plain)

    def test_an_include_is_still_one(self):
        for code in ({"t": "int One() { return 1; }"}, {"t": '#include "far"\n', "far": "// void main() { }\nint One() { return 1; }"}, {"t": '#include "t"\n'}, {"t": '#include "gone"\nint One() { return 1; }'}):
            with self.assertRaises(comp.CompilationError):
                self.made(**code)
        self.refused("NO FUNCTION MAIN", t="int One();\nvoid One()\n{\n}\n")

    def test_a_function_that_gives_nothing_back(self):
        out, taken = self.made(t="int One(int n);\nvoid main() { One(2); }\nvoid One(int n)\n{\n}\n")
        self.assertEqual((out, taken), (self.made(t="void One(int n);\nvoid main() { One(2); }\nvoid One(int n)\n{\n}\n")[0], [("t", "One", "int")]))
        self.assertEqual(self.made(t='#include "far"\nvoid main() { One(); }', far="int One();\nint Two();\nvoid One()\n{\n}\nvoid Two()\n{\n}\n")[1], [("far", "One", "int"), ("far", "Two", "int")])

    def test_what_is_wrong_stays_wrong(self):
        self.refused("DIFFER", t="void One();\nint One()\n{\n    return 1;\n}\nvoid main() { One(); }\n")
        self.refused("ERROR", t="int One();\nvoid main() { int n = One(); }\nvoid One()\n{\n}\n")  # somebody wants the value
        self.refused("UNDEFINED IDENTIFIER", t="void main() { Nobody(); }")

    def test_a_comment_begins_nothing(self):
        self.assertEqual(wholescript.silent('a = "http://x"; // void main() {\n/* b\n */ c').split(), ["a", "=", '"http://x";', "c"])

    @unittest.skipUnless((CORPUS / "base-game-data-37-17").is_dir(), "git submodule update --init --depth 1 submodules/neverwinter.nim")
    def test_all_scripts_of_the_original_game_compile_as_with_its_newest_compiler(self):
        """Its makers keep a list of those that are broken in the game itself. All else has to go through here, too"""
        folder = CORPUS / "base-game-data-37-17"
        broken = {row[0] for row in (line.split() for line in (CORPUS / "base-game-data-37-17.expected.txt").read_text("utf-8").splitlines()) if len(row) == 3 and row[1].isdigit() and int(row[1])}
        self.assertGreater(len(os.listdir(folder)), 4000)
        with ProcessPoolExecutor(PARTS) as pool:
            wrong = {name for some in pool.map(refused, [str(folder)] * PARTS, range(PARTS)) for name in some}
        self.assertEqual(wrong - broken, set())


if __name__ == "__main__":
    unittest.main()
