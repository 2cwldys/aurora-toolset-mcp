"""Tests of the check "Nothing old breaks": with made-up results, and once with a real history, if there is git"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "aurora_mcp")]
import causes  # noqa: E402
import kept  # noqa: E402
import looks  # noqa: E402
import old_stays  # noqa: E402
import what_changed  # noqa: E402

LAMP = "aurora_mcp/libraries/lamps/kept/lamp.txt"
OTHER = old_stays.Other("lamps/lamp", "A lamp of glass", LAMP, ["hak my_things > lamp.mdl: 412 triangles, was 398", "hak my_things > lamp.mdl: glass is gone", "module.are: Name: Attic, was Cellar", "module.are: Tag: ATTIC, was CELLAR"])
GONE, BARE = "test_wind (aurora_mcp/test_cloaks.py) is gone", "1a2b3c4 Faster"


class Tests(unittest.TestCase):
    def told(self, made=old_stays.Wishes(2, [], 0), liked=(), gone=(), bare=()):
        return old_stays.told(made, [*liked], ["a", "b", "c"], 2, [*gone], [*bare])

    def test_the_answer_says_what_is_worst(self):
        broken = old_stays.Wishes(2, [OTHER], 0)
        for given, answer in (({}, "**Yes.** 2 old wishes come out as before, and 2 tests are still there"),
                              ({"made": broken}, '**No.** "A lamp of glass" turns out differently now'),
                              ({"made": broken, "gone": [GONE], "bare": [BARE]}, '**No.** "A lamp of glass" turns out differently now (and 2 more, see below)'),
                              ({"gone": [GONE], "liked": [("lamps/lamp", "A lamp", "brighter")]}, f"**No.** {GONE}"),
                              ({"bare": [BARE]}, "**No.** 1a2b3c4 Faster changes code without a test"),
                              ({"liked": [("lamps/lamp", "A lamp", "the glass is brighter")]}, '**Yes, except for what somebody wanted.** "A lamp" is another one now: the glass is brighter')):
            self.assertEqual(self.told(**given)[0], answer)

    def test_the_page_tells_what_to_do(self):
        for given, words in (({}, "2 old wishes were made anew. 3 tests now, 2 before."), ({"made": old_stays.Wishes(1, [], 1)}, "1 old wish was made anew. 3 tests now, 2 before. 1 more wish needs the installed game"),
                             ({"made": old_stays.Wishes(1, [], 0, "How 1 of their previews look was measured, too.")}, "1 old wish was made anew. How 1 of their previews look was measured, too. 3 tests now"),
                             ({"made": old_stays.Wishes(2, [OTHER], 0)}, "| A lamp of glass<br>(lamps/lamp) | hak my_things > lamp.mdl: 412 triangles, was 398<br>"),
                             ({"made": old_stays.Wishes(2, [OTHER], 0)}, "module.are: Name: Attic, was Cellar<br>and 1 more |\n\nNobody wanted that? Then your change does more than it should: mend it."),
                             ({"made": old_stays.Wishes(2, [OTHER], 0)}, '```\n' + old_stays.KEPT + ' look lamps/lamp\n' + old_stays.KEPT + ' accept lamps/lamp "why it is right like this"\n```'), ({"gone": [GONE]}, f"- {GONE}\n\nPut it back, or say"),
                             ({"bare": [BARE]}, "- 1a2b3c4 Faster\n\nAdd one that fails without the change"), ({"liked": [("lamps/lamp", "A lamp", "brighter | glass")]}, "| A lamp<br>(lamps/lamp) | brighter _ glass |")):
            self.assertIn(words, self.told(**given)[1])

    def checked(self, made, *lost, liked=()):
        """-> (whether it is green, what it printed, the answer handed over)"""
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as printed, mock.patch.dict(os.environ, GITHUB_ACTIONS="true", GITHUB_OUTPUT=str(Path(folder, "out"))), \
                mock.patch.multiple(old_stays, wishes=lambda say, side: made, wanted=lambda base: [*liked]), mock.patch.multiple(old_stays.tests_stay, look=lambda base: (["a"], 1, *lost), since=lambda base: base):
            green = old_stays.check("abc")
            return green, printed.getvalue().splitlines(), re.search(r"^answer<<(\w+)\n(.*?)\n\1$", Path(folder, "out").read_text("utf-8"), re.M | re.S)[2]

    def test_a_fault_is_red_and_stands_at_its_file(self):
        green, said, answer = self.checked(old_stays.Wishes(1, [OTHER], 0), [GONE], [BARE])
        self.assertFalse(green)
        self.assertEqual([re.match(r"::error (?:file=(.*?),)?title=Nothing old breaks::", line)[1] for line in said if line.startswith("::")], [LAMP, "aurora_mcp/test_cloaks.py", None])
        self.assertTrue(answer.startswith('**No.** "A lamp of glass"'), answer)
        for lost in (([GONE], []), ([], [BARE])):  # each is enough
            self.assertFalse(self.checked(old_stays.Wishes(1, [], 0), *lost)[0])

    def test_what_was_wanted_is_told_and_not_red(self):
        green, said, answer = self.checked(old_stays.Wishes(1, [], 0), [], [], liked=[("lamps/lamp", "A lamp", "brighter")])
        self.assertEqual((green, answer, [line for line in said if line.startswith("::")]), (True, '**Yes, except for what somebody wanted.** "A lamp" is another one now: brighter', []))

    def test_each_wish_that_needs_no_game_is_made(self):
        cases = [SimpleNamespace(name=name, path=old_stays.ROOT / LAMP, world=world, words=words, shows=(), drawn=("Attic | bright",) if name == "lamps/oil" else ()) for name, world, words in
                 (("lamps/lamp", "none", "A lamp of glass"), ("lamps/oil", "none", "Oil"), ("lamps/moon", kept.INSTALLED, "The moon"))]
        for browser, told in ((True, "How 1 of their previews look was measured, too."), (False, "How 1 of their previews look was left out: no browser here draws unseen.")):
            said, asked = [], []
            with mock.patch.multiple(kept, cases=lambda names=(): cases, compared=lambda case, draws: asked.append(draws) or (OTHER.apart if case.name == "lamps/lamp" else [])), \
                    mock.patch.object(looks, "can_be_drawn", lambda browser=browser: browser):
                made = old_stays.wishes(said.append)
            self.assertEqual((made, asked), (old_stays.Wishes(2, [OTHER], 1, told), [browser] * 2))
        self.assertIn(kept.red(cases[0], OTHER.apart), said)
        self.assertIn("another result than the one that was kept", causes.cause_of("\n".join(said)).means)

    def test_several_programs_share_the_old_wishes(self):
        """They were made one after the other, and three of the four processors at GitHub had nothing to do"""
        cases = [SimpleNamespace(name=name) for name in ("lamps/lamp", "lamps/oil", "lamps/wick")]
        done = []

        def start(command, **_):
            n, many = map(int, command[command.index("part") + 1].split("/"))
            done.append((n, many))
            if broken != n:
                Path(command[-1]).write_text(json.dumps({case.name: OTHER.apart if case.name == "lamps/oil" else [] for case in cases[n - 1::many]}), "utf-8")
            else:
                Path(command[-1]).with_suffix(".txt").write_text("No room", "utf-8")
            return SimpleNamespace(wait=lambda: int(broken == n))
        with mock.patch.object(old_stays.subprocess, "Popen", start):
            broken = 0
            self.assertEqual((list(old_stays.apart(cases, True, 2)), done), ([[], OTHER.apart, []], [(1, 2), (2, 2)]))
            broken = 2
            with self.assertRaisesRegex(RuntimeError, "could not be made:\nNo room"):
                list(old_stays.apart(cases, True, 2))
        out = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))) / "part.json"
        with mock.patch.multiple(kept, chosen=lambda only: (cases, {}), compared=lambda case, draws: [case.name] if case.name != "lamps/oil" else []), mock.patch.object(looks, "can_be_drawn", lambda: False):
            self.assertTrue(old_stays.part("1/2", out))
        self.assertEqual(json.loads(out.read_text("utf-8")), {"lamps/lamp": ["lamps/lamp"], "lamps/wick": ["lamps/wick"]})

    def test_no_folder_with_tests_is_left_out(self):
        """The job on GitHub is skipped if nothing changed that it looks at, so it has to look at each folder that can lose a test"""
        known = what_changed.plan((HERE.parent / ".github" / "workflows" / "checks.yml").read_text("utf-8"))
        for part in old_stays.tests_stay.PARTS:
            self.assertIn("old", what_changed.choose(known, [f"{part}new.py"]).run, part)

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_whoever_wanted_it_is_quoted(self):
        """Out of a real history: another result with its reason counts, one that is new or only has other words above doesn't"""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, mock.patch.object(old_stays.tests_stay, "ROOT", Path(folder)):
            def commit(**files):
                for name, text in files.items():
                    path = Path(folder, "aurora_mcp", "kept", "together", f"{name}.txt")
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(text, "utf-8", newline="\n")
                for args in (("add", "-A"), ("commit", "-qm", "x")):
                    subprocess.run(["git", "-C", folder, "-c", "user.name=T", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args], check=True, capture_output=True)
                return old_stays.tests_stay.git("rev-parse", "HEAD").decode().strip()
            subprocess.run(["git", "init", "-q", "-b", "main", folder], check=True, capture_output=True)
            text = "# {}\nworld: none\ncall: make_it(what=\"a lamp\")\ndrawn: Attic | bright 80\naccepted: after update 7, 2026-12-01, 1a2b3c4d: the first one\n{}---\nsize: {}\n"
            base = commit(lamp=text.format("A lamp", "", 1), oil=text.format("Oil", "", 1))
            self.assertEqual(old_stays.wanted(base), [])
            commit(lamp=text.format("A lamp", "accepted: after update 9, 2026-12-02, 2a2b3c4d: lamps are larger: as wished\n", 2), oil=text.format("More oil", "", 1), moon=text.format("Moon", "", 1))
            self.assertEqual(old_stays.wanted(base), [("together/lamp", "A lamp", "lamps are larger: as wished")])
            base = old_stays.tests_stay.git("rev-parse", "HEAD").decode().strip()
            commit(oil=text.format("More oil", "accepted: after update 10, 2026-12-03, 3a2b3c4d: more light\n", 1).replace("bright 80", "bright 99"))  # only how its preview looks
            self.assertEqual(old_stays.wanted(base), [("together/oil", "More oil", "more light")])


if __name__ == "__main__":
    unittest.main()
