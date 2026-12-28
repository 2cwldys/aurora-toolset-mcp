"""runtime\\python.exe aurora_mcp\\test_patterns.py        needs neither the game nor the toolset"""
import ast
import marshal
import os
import re
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import patterns

SOME = [(r"(?P<who>[a-zà-ÿ' -]{2,40}?)\s+(?:sits|stands)\b(?!\s+up)", re.I), (rb"# (.+) on (\d+)\r?\n", 0), (r"(?<!\w)(\d{1,3})(?:st|nd|rd|th)\b", 0), (r"(?ims)^\s*\[GENERAL\](.*?)(?=^\s*\[|\Z)", 0),
        (r"(a)|(b)(?(1)c|d)", 0)]
TEXTS = ["Old Émile sits down", "the 3rd guard\nstands", "[general]\nname=x\n[OTHER]", "bd ac", ""]


def found(made):
    return [(hit.span(), hit.groups(), hit.groupdict()) for text in TEXTS for hit in made.finditer(text if isinstance(made.pattern, str) else text.encode("cp1252"))]


class Kept(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.file = Path(home.name) / "data" / "patterns.bin"
        self.set(WORTH=1, REST=0)  # these few are written, too

    def set(self, **these):
        for name, value in these.items():
            self.enterContext(mock.patch.object(patterns, name, value))

    def program(self, *some):
        """One that asks for these and ends -> what stands in the file then, by the words of each pattern"""
        kept = patterns.Kept(self.file)
        with mock.patch.object(patterns.compiler, "_sre", kept):
            for one in some:
                kept(one, 0)
        kept.write()
        return {key[0]: row for key, row in marshal.loads(self.file.read_bytes())[1].items()} if self.file.is_file() else {}

    def filled(self):
        """The file after a first start -> what stands in it"""
        first = patterns.Kept(self.file)
        with mock.patch.object(patterns.compiler, "_sre", first):
            self.made = [first(*one) for one in SOME]
        first.write()
        return marshal.loads(self.file.read_bytes())[1]

    def test_a_kept_pattern_finds_what_the_translated_one_finds(self):
        self.assertEqual(len(self.filled()), len(SOME))
        with mock.patch.object(patterns, "usual", side_effect=AssertionError("it was translated again")):
            again = patterns.Kept(self.file)
            for one, usual in zip(SOME, self.made):
                kept = again(*one)
                self.assertEqual((kept.pattern, kept.flags, kept.groups, dict(kept.groupindex)), (usual.pattern, usual.flags, usual.groups, dict(usual.groupindex)))
                self.assertEqual(found(kept), found(usual))
                self.assertEqual(kept, usual)
        self.assertTrue(any(found(one) for one in self.made))
        self.assertEqual((again.rows, again.new), ({}, {}))

    def test_what_another_python_left_and_what_is_broken_counts_for_nothing(self):
        rows = self.filled()
        for data in (marshal.dumps(("3.9 of long ago", rows)), marshal.dumps((patterns.FOR, rows))[:-90], b"", b"no such thing", marshal.dumps(7)):
            self.file.write_bytes(data)
            self.assertEqual(patterns.Kept(self.file).rows, {}, data[:20])

    def test_two_programs_that_end_together_both_leave_theirs(self):
        self.filled()
        one, two = patterns.Kept(self.file), patterns.Kept(self.file)
        for kept, pattern in ((one, "first"), (two, "second")):
            with mock.patch.object(patterns.compiler, "_sre", kept):
                kept(pattern, 0)
        one.write()
        two.write()
        self.assertEqual({key[0] for key in patterns.Kept(self.file).rows} - {pattern for pattern, _ in SOME}, {"first", "second"})
        self.assertEqual([path.name for path in self.file.parent.iterdir()], ["patterns.bin"])

    def test_patterns_with_the_names_of_a_module_do_not_fill_the_file(self):
        """It had 751 MB, and each test read them and wrote them again"""
        names = lambda n: "|".join(f"{i} old barrels of house {n}" for i in range(200))
        large = self.program(*(names(n) for n in range(30)))
        self.assertTrue(all(len(row[2]) > patterns.LARGE for row in large.values()))
        self.assertEqual({*large}, {names(n) for n in range(patterns.FEW)})
        self.assertEqual(self.program("small one", *(names(n) for n in range(30, 60))).keys() - large.keys(), {"small one"})
        kept = patterns.Kept(self.file)
        with mock.patch.object(patterns.compiler, "_sre", kept):
            kept(names(70), 0)  # another line of code
        kept.write()
        self.assertIn((names(70), 0), patterns.Kept(self.file).rows)
        self.assertRegex(large[names(0)][-1], r"^aurora_mcp/test_patterns\.py:\d+$")  # nothing of where that folder is

    def test_a_full_file_begins_anew_with_what_was_asked_for_and_a_huge_one_is_not_even_read(self):
        self.program("one", "two", "three")
        self.set(ROOM=self.file.stat().st_size + 20)
        self.assertEqual({*self.program("two", "a new one")}, {"two", "a new one"})
        before = self.file.read_bytes()
        self.program("|".join(f"{n} times more than there is room for" for n in range(90)))
        self.assertEqual(self.file.read_bytes(), before)
        self.set(ROOM=len(before) - 1)
        with mock.patch.object(Path, "read_bytes", side_effect=AssertionError("it was read")):
            self.assertEqual(patterns.Kept(self.file).rows, {})

    def test_nobody_writes_for_a_few_new_ones_or_right_after_somebody_else(self):
        self.program("one")
        before = self.file.stat().st_mtime_ns, self.file.read_bytes()
        for these in ({"WORTH": 10_000, "REST": 0}, {"WORTH": 1, "REST": 60}):
            with self.subTest(these):
                self.set(**these)
                self.program("two", "three")
                self.assertEqual((self.file.stat().st_mtime_ns, self.file.read_bytes()), before)
        os.utime(self.file, (time.time() - 61,) * 2)
        self.assertEqual({*self.program("two")}, {"one", "two"})

    def test_whoever_is_disturbed_while_writing_leaves_the_file_as_it_was(self):
        self.program("one")
        before, left = self.file.read_bytes(), self.file.with_name("patterns.bin.77")
        with mock.patch.object(os, "replace", side_effect=PermissionError("somebody reads it")):
            self.program("two")
        self.assertEqual({path.name: path.read_bytes() for path in self.file.parent.iterdir()}, {"patterns.bin": before})
        for ago, there in ((10, True), (4000, False)):  # one that still writes, and one that was stopped long ago
            left.write_bytes(b"half of")
            os.utime(left, (time.time() - ago,) * 2)
            self.program(f"after {ago}")
            self.assertEqual(left.exists(), there, ago)

    def test_nothing_new_writes_nothing_and_no_room_is_no_fault(self):
        patterns.Kept(self.file).write()
        self.assertFalse(self.file.exists())
        kept = patterns.Kept(self.file)
        kept.new = {("a", 0): ("a", 0, b"1234", 0, {}, (), "")}
        with mock.patch.object(Path, "write_bytes", side_effect=OSError("the disk is full")):
            kept.write()
        self.assertFalse(self.file.exists())

    def test_a_wrong_pattern_says_so_as_always(self):
        with self.assertRaises(re.error):
            patterns.Kept(self.file)("(", 0)

    def test_words_from_a_set_stand_in_the_same_order_in_each_program(self):
        """sorted({...}, key=len) leaves words of one length as they come, and that is another order each time: no program found its pattern in the file, and each put its own beside the others"""
        anyhow = lambda node: any(isinstance(one, (ast.Set, ast.SetComp)) or isinstance(one, ast.Call) and getattr(one.func, "id", getattr(one.func, "attr", "")) in ("set", "names_in") for one in ast.walk(node))
        found, home = [], Path(__file__).resolve().parent
        for path in sorted(home.rglob("*.py")):
            text = path.read_text("utf-8")
            for node in ast.walk(ast.parse(text)) if not path.name.startswith("test_") and ("key=len" in text or re.search(r"join\(\{", text)) else ():
                if isinstance(node, ast.Call) and node.args and (
                        getattr(node.func, "id", "") == "sorted" and any(one.arg == "key" and getattr(one.value, "id", "") == "len" for one in node.keywords) and anyhow(node.args[0])
                        or getattr(node.func, "attr", "") == "join" and isinstance(node.args[0], (ast.Set, ast.SetComp, ast.BinOp)) and anyhow(node.args[0])):
                    found.append(f"{path.relative_to(home).as_posix()}:{node.lineno}")
        self.assertEqual(found, [], "sort them with key=lambda one: (len(one), one)")

    def test_the_server_starts_with_them(self):
        import shelf  # noqa: F401
        self.assertIsInstance(patterns.compiler.compile, patterns.Kept)
        self.assertIs(patterns.keep("elsewhere"), patterns.compiler.compile)


if __name__ == "__main__":
    unittest.main()
