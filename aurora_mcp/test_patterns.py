"""runtime\\python.exe aurora_mcp\\test_patterns.py        needs neither the game nor the toolset"""
import marshal
import re
import sys
import tempfile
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

    def test_nothing_new_writes_nothing_and_no_room_is_no_fault(self):
        patterns.Kept(self.file).write()
        self.assertFalse(self.file.exists())
        kept = patterns.Kept(self.file)
        kept.new = {("a", 0): ("a", 0, b"", 0, {}, ())}
        with mock.patch.object(Path, "write_bytes", side_effect=OSError("the disk is full")):
            kept.write()
        self.assertFalse(self.file.exists())

    def test_a_wrong_pattern_says_so_as_always(self):
        with self.assertRaises(re.error):
            patterns.Kept(self.file)("(", 0)

    def test_the_server_starts_with_them(self):
        import shelf  # noqa: F401
        self.assertIsInstance(patterns.compiler.compile, patterns.Kept)
        self.assertIs(patterns.keep("elsewhere"), patterns.compiler.compile)


if __name__ == "__main__":
    unittest.main()
