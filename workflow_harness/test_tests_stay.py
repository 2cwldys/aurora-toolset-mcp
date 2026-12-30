"""Tests of the guard that keeps the tests: made-up files, and once a real history, if there is git"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tests_stay  # noqa: E402

FILE = "aurora_mcp/test_cloaks.py"
OLD = '''
class Tests(unittest.TestCase):
    def test_colors(self):
        self.assertEqual(1, 1)
        with self.assertRaises(ValueError):
            int("x")

    def test_wind(self):
        self.assertTrue(True)

    def helper(self):
        self.assertTrue(True)
'''


def read(text, file=FILE):
    return [*tests_stay.in_python(text, file)]


class Tests(unittest.TestCase):
    def gone(self, now, before=OLD):
        return [sentence for _, sentence in tests_stay.lost(read(before), read(now))]

    def test_what_a_file_tests(self):
        self.assertEqual([(t.name, t.checks, t.skipped) for t in read(OLD)], [("test_colors", 2, False), ("test_wind", 1, False)])
        script = "test('a tile fits', () => { assert.equal(1, 1); assert.ok(1) })\n  test.skip(\"water\", () => { assert.ok(1) })\n"
        self.assertEqual([(t.name, t.checks, t.skipped) for t in tests_stay.in_script(script, "x.test.js")], [("a tile fits", 2, False), ("water", 1, True)])

    def test_what_counts_as_lost(self):
        self.assertEqual(self.gone(OLD), [])
        self.assertEqual(self.gone(OLD.replace("class Tests", "class Moved")), [])  # to another class, and so to another file
        self.assertEqual(self.gone(OLD.replace("test_wind", "test_storm")), [f"test_wind ({FILE}) is gone"])
        self.assertEqual(self.gone(OLD.replace("self.assertEqual(1, 1)", "pass")), [f"test_colors ({FILE}) checks 1 things, and 2 before"])
        self.assertEqual(self.gone(OLD.replace("    def test_wind", "    @unittest.skipUnless(game, 'needs the game')\n    def test_wind")), [f"test_wind ({FILE}) can be skipped now"])
        self.assertEqual(self.gone(OLD.replace("self.assertTrue(True)\n\n", "self.skipTest('later')\n        self.assertTrue(True)\n\n")), [f"test_wind ({FILE}) can be skipped now"])
        twice = OLD + OLD.replace("class Tests", "class More")  # one name in two classes: one of them may not go either
        self.assertEqual(self.gone(OLD, twice), [f"test_colors ({FILE}) is gone", f"test_wind ({FILE}) is gone"])
        other = OLD.replace("class Tests", "@unittest.skipUnless(game, 'needs the game')\nclass More")  # and a new one of that name may be skipped
        self.assertEqual(self.gone(OLD + other), [])
        self.assertEqual(self.gone(other + other, twice), [f"test_colors ({FILE}) can be skipped now", f"test_wind ({FILE}) can be skipped now"])

    def test_two_tests_of_one_name_are_one_that_never_runs(self):
        """A new test had the name of an old one of the same class. All were green, and the old one never ran again"""
        doubled = OLD.replace("def test_wind", "def test_colors")
        self.assertEqual([t.hidden for t in read(doubled)], [True, False])
        self.assertFalse(any(t.hidden for t in read(OLD + OLD.replace("class Tests", "class More"))))  # in two classes both run
        for tests, good in ((read(OLD), True), (read(doubled), False)):
            said = []
            with mock.patch.object(tests_stay, "look", lambda base: (tests, 2, [], [])):
                self.assertEqual(tests_stay.check("", lambda *words, **_: said.extend(words)), good)
            self.assertEqual(f"test_colors ({FILE})" in said, not good)

    def test_a_kept_result_is_a_test(self):
        text = "# A lamp\nworld: none\ncall: make_it(what=\"a lamp\")\ncall: look()\nshows: lamps make_it, lamps jobs.MORE\naccepted: after update 7: the first one\n---\ncall: 1 in the digest is none\n"
        read = lambda path, text=text: [*tests_stay.in_case(text, path)]
        self.assertEqual([read(path)[0][:3:2] for path in ("aurora_mcp/libraries/lamps/kept/lamp.txt", "aurora_mcp/kept/lamp.txt", "aurora_mcp/kept/together/lamp.txt")], [("lamps/lamp", 4), ("engine/lamp", 4), ("together/lamp", 4)])
        path = "aurora_mcp/libraries/lamps/kept/lamp.txt"
        self.assertEqual([sentence for _, sentence in tests_stay.lost(read(path), [])], [f"lamps/lamp ({path}) is gone"])
        self.assertEqual([sentence for _, sentence in tests_stay.lost(read(path), read(path, text.replace(", lamps jobs.MORE", "")))], [f"lamps/lamp ({path}) checks 3 things, and 4 before"])
        self.assertTrue(tests_stay.explained("lamps/lamp", ["lamps/lamp is gone, because nobody makes lamps any more"]))

    def test_the_page_about_quality_says_how_many_there_are(self):
        """A program writes the numbers, with the day they were counted, so nobody has to and they stay true"""
        tests = [*read(OLD), tests_stay.Test("lamps/lamp", "aurora_mcp/libraries/lamps/kept/lamp.txt", 4, False)]
        page = "# Quality\n\n<!-- counted: a program writes this -->\nNobody counted yet\n<!-- /counted -->\n\nMore\n"  # test_docs.py looks at the real one
        said = tests_stay.counted(tests, page)
        self.assertRegex(said, r"-->\nOn \d{4}-\d\d-\d\d, after update \d+, there were \*\*2 tests\*\* that look at 3 things, and \*\*1 kept results\*\*\.\n<!-- /counted -->")
        self.assertEqual(tests_stay.counted(tests, said), said)
        self.assertEqual(page.split("<!-- counted")[0], said.split("<!-- counted")[0])
        with self.assertRaisesRegex(SystemExit, "no place for it"):
            tests_stay.counted(tests, "# Quality")

    def test_a_reason_names_the_test(self):
        for reason, helps in (("test_wind is test_storm now", True), ("test_wi* are gone, the wind is a library", True), ("some are gone", False), ("test_windy is gone", True), ("* are gone", False),
                              ("none, only words", False)):
            self.assertEqual(tests_stay.explained("test_wind", [reason]), helps, reason)

    def test_what_is_code_and_what_a_test(self):
        for path, code, test in ((FILE, False, True), ("aurora_mcp/cloaks.py", True, False), ("aurora_mcp/libraries/sounds/kept/rain.txt", False, True), ("docs/make_wiki.py", False, False),
                                 ("nwntilemaker/tools/tileforge.js", True, False), ("nwntilemaker/tools/test/models.test.js", False, True), ("nwntilemaker/archive/old/pack_hak.py", False, False)):
            self.assertEqual((tests_stay.is_code(path), tests_stay.is_test(path)), (code, test), path)

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_a_real_history(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, mock.patch.object(tests_stay, "ROOT", Path(folder)):
            said = []

            def git(*args):
                return subprocess.run(["git", "-C", folder, "-c", "user.name=T", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
                                      check=True, capture_output=True, text=True).stdout.strip()

            def commit(message, **files):
                for name, text in files.items():
                    path = Path(folder, {"rule": tests_stay.SELF, "tests": FILE, "code": "aurora_mcp/cloaks.py", "kept": "aurora_mcp/libraries/lamps/kept/lamp.txt"}[name])
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(text, "utf-8", newline="\n")
                git("add", "-A"), git("commit", "-qm", message)

            def check(base):
                said.clear()
                return tests_stay.check(base, lambda *lines, sep="": said.append(sep.join(lines)))
            git("init", "-q", "-b", "main")
            commit("Start", tests=OLD, code="1")
            start = git("rev-parse", "HEAD")
            commit("Before the rule was there, nobody was asked", code="2")
            commit("The rule", rule="here")
            self.assertTrue(check(start), said)
            commit("Faster", code="3")
            self.assertFalse(check(start))
            self.assertRegex(said[0], r"without a test:\n  \w{7} Faster\n")
            faster = git("rev-parse", "HEAD")
            git("commit", "-q", "--allow-empty", "-m", f"Merged\n\nTests: none for {'0' * 7}, because it is another one")
            self.assertFalse(check(start))
            git("commit", "-q", "--allow-empty", "-m", f"Merged\n\nTests: none for {faster[:7]}, because it came with a branch")
            self.assertTrue(check(start), said)
            commit("Slower\n\nTests: none, because it is only a word", code="4")
            self.assertTrue(check(faster), said)
            commit("No wind", tests=OLD.replace("test_wind", "helper_wind"))
            self.assertFalse(check(faster))
            self.assertIn(f"test_wind ({FILE}) is gone", said[0])
            commit("It is said later\n\nTests: test_wind is gone, because cloaks hang still", code="5")
            self.assertTrue(check(faster), said)
            self.assertIn("1 tests with 2 checks, 2 tests before. Nothing", said[0])
            self.assertTrue(check("0" * 40), said)  # a new branch on GitHub names no commit: the main branch counts
            commit("A lamp is kept", kept="# A lamp\nworld: none\ncall: make_it(what=\"a lamp\")\n---\na lamp\n")
            lamp = git("rev-parse", "HEAD")
            git("rm", "-q", "aurora_mcp/libraries/lamps/kept/lamp.txt"), git("commit", "-qm", "No lamps")
            self.assertFalse(check(lamp))
            self.assertIn("lamps/lamp (aurora_mcp/libraries/lamps/kept/lamp.txt) is gone", said[0])


if __name__ == "__main__":
    unittest.main()
