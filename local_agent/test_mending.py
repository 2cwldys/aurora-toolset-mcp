"""The repair path of a local model (mending.py), in a small project of its own with a made-up model. And all calls that were mended that way are played again"""
import asyncio
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "aurora_mcp")]
import mending  # noqa: E402

BENCH = '''import contextlib
import tools
class One:
    def call(self, tool, **given):
        return [getattr(tools, tool)(**given)]
@contextlib.contextmanager
def opened(world=None, module=None):
    yield One()
'''
SLIPS = (Path(__file__).resolve().parent.parent / "aurora_mcp" / "slips.py").read_text("utf-8")
TOOLS = '''def greet(who):
    """Says hello"""
    return "Hello " + first(who)


def first(who):
    return who.split(" ")[1]


def shout(who):
    return first(who).upper()
'''
TEST = '''import sys, unittest
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import tools
class Tools(unittest.TestCase):
    def test_the_second_word(self):
        self.assertEqual(tools.shout("old Borga"), "BORGA")
unittest.main()
'''
RIGHT = 'A single word has no second one.\n```python\ndef first(who):\n    words = who.split(" ")\n    return words[min(1, len(words) - 1)]\n```'
WRONG = 'Take the first word.\n```python\ndef first(who):\n    return who.split(" ")[0]\n```'
FAULT = mending.Fault("greet", {"who": "Borga"}, "^Hello Borga$")


@unittest.skipUnless(shutil.which("git"), "needs git")
class Project(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))).resolve() / "project"
        for name, text in {"aurora_mcp/paper.py": BENCH, "aurora_mcp/slips.py": SLIPS, "aurora_mcp/tools.py": TOOLS, "aurora_mcp/test_tools.py": TEST, ".gitignore": "agent_data/\n__pycache__/\n"}.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, "utf-8", newline="\n")
        for words in (["init", "-q", "-b", "main"], ["config", "user.name", "Somebody"], ["config", "user.email", "somebody@example.com"], ["config", "core.autocrlf", "false"], ["add", "."], ["commit", "-q", "-m", "a small project"]):
            subprocess.run(["git", *words], cwd=self.root, check=True, capture_output=True)
        self.said, self.read = [], []
        self.one = mending.Mending("borga-alone", self.root, self.said.append)

    def model(self, *answers):
        left = list(answers)

        def says(text):
            self.read.append(text)
            return left.pop(0)
        return says

    def text(self, folder):
        return (folder / "aurora_mcp" / "tools.py").read_text("utf-8")



class Mends(Project):
    def test_it_mends_shows_and_commits_only_after_the_yes(self):
        self.assertTrue(self.one.mend(FAULT, self.model(RIGHT)))
        self.assertRegex(self.read[0], r"(?s)greet\(who='Borga'\).*THE ERROR: IndexError: list index out of range\nin first, at the line: return who\.split\(.{3}\)\[1\]\n  who was 'Borga'.*FUNCTION first:.*FUNCTION greet:")
        self.assertEqual(self.text(self.root), TOOLS)  # what runs at the moment stays as it is
        shown = self.one.shown()
        for words in ("+    words = who.split", "A single word has no second one", '+  "tool": "greet"', "Nothing is pushed"):
            self.assertIn(words, shown)
        log = lambda: mending.git(self.root, "log", "--format=%s", "fix/borga-alone").splitlines()
        self.assertEqual(log(), ["a small project"])
        self.assertIn("fix/borga-alone", self.one.take())
        self.assertEqual(log(), ["A single word has no second one", "a small project"])
        self.assertEqual(mending.git(self.one.copy, "status", "--short"), "")
        self.assertIn("its commit stays", self.one.drop())
        self.assertEqual(len(log()), 2)
        self.assertFalse(self.one.home.exists())

    def test_what_breaks_something_else_is_taken_back_and_tried_once_more(self):
        self.assertTrue(self.one.mend(FAULT, self.model(WRONG, RIGHT)))
        self.assertRegex(self.read[1], r"(?s)YOU TRIED THIS ALREADY.*test_tools\.py was green before, and is red now.*'OLD' != 'BORGA'")
        self.assertIn("words[min(1", self.text(self.one.copy))

    def test_three_times_in_vain_leaves_a_report_and_the_code_as_it_was(self):
        self.assertFalse(self.one.mend(FAULT, self.model(WRONG, "I don't know.", WRONG)))
        self.assertEqual(self.text(self.one.copy), TOOLS)
        report = (self.one.home / "report.md").read_text("utf-8")
        for words in ("aurora_mcp/tools.py, first", "## Try 3", "no ```python block"):
            self.assertIn(words, report)
        self.assertRaises(mending.Problem, self.one.take)
        self.one.drop()
        self.assertNotIn("fix/", mending.git(self.root, "branch"))

    def test_from_the_command_line_with_the_model_of_this_computer(self):
        import agent
        seen = []
        with mock.patch.object(agent, "ready", lambda name: contextlib.nullcontext(SimpleNamespace(can_think=False, question=lambda *_, **__: {}, ask=lambda *_: {"message": {"content": RIGHT}}))), \
                mock.patch.object(mending.Mending.__init__, "__defaults__", (self.root, seen.append)), mock.patch.object(sys, "argv", ["mending.py", "mend", "greet", "{'who': 'Borga'}", "--name", "borga-alone"]), \
                contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(mending.main(), 0)
        self.assertIn("borga-alone is mended", said.getvalue())

    def test_what_works_is_left_alone(self):
        self.assertFalse(self.one.mend(mending.Fault("greet", {"who": "old Borga"}), self.model()))
        self.assertIn("nothing to mend", self.said[-1])

    def test_who_guards_the_user_is_never_offered(self):
        folder = self.root / "aurora_mcp"
        for name in ("allowed.py", "held.py", "paper.py", "test_tools.py"):
            (folder / name).write_text("def first():\n    pass\n", "utf-8")
            self.assertEqual(mending.pieces(self.root, [[name, "first"]]), [])
        self.assertEqual([one.name for one in mending.pieces(self.root, [["tools.py", "greet"], ["tools.py", "first"]])], ["first", "greet"])


class InTheChat(Project):
    """What somebody sees who writes /mend, or "fix that in the MCP" """
    def chat(self, yes, *answers, slip=("greet", {"who": "Borga"}, "list index out of range"), made=()):
        seen, asked, left = [], [], list(answers)

        class Screen:
            note = answer = trouble = staticmethod(seen.append)
            status = staticmethod(lambda *_: None)

        class Model:
            name = "made-up"
            can_think = True
            question = staticmethod(lambda messages, tools, **options: {"messages": messages, "think": True, **options})

            @staticmethod
            def ask(path, data, timeout):
                self.assertEqual((data["think"], data["stream"]), (False, False))
                return {"message": {"content": left.pop(0)}}

        async def confirm(question):
            asked.append(question)
            return yes
        asyncio.run(mending.in_chat(SimpleNamespace(slip=slip, steps_before=made, confirm=confirm), Screen, Model, self.root))
        return "\n".join(seen), asked

    def test_yes_commits_and_no_does_not(self):
        for yes, commits in ((True, 2), (False, 1)):
            with self.subTest(yes), mock.patch.object(mending.time, "strftime", lambda form, yes=yes: f"at-{yes:d}"):
                seen, asked = self.chat(yes, RIGHT)
                self.assertRegex(seen, r'(?s)copy of the project.*A single word has no second one.*-    return who\.split\(" "\)\[1\]\n\+    words')
                self.assertIn("Shall I make a commit", asked[0])
                self.assertEqual(len(mending.git(self.root, "log", "--format=%s", f"fix/greet-at-{yes:d}").splitlines()), commits)

    def test_nothing_failed_and_nothing_to_mend(self):
        self.assertIn("nothing to mend", self.chat(True, slip=None)[0])
        seen, asked = self.chat(True, slip=("greet", {"who": "old Borga"}, "?"))
        self.assertIn("has to do with what is in yours", seen)
        self.assertEqual((asked, mending.git(self.root, "branch", "--format=%(refname:short)").split()), ([], ["main"]))

    def test_what_was_made_before_it_is_made_again(self):
        """"Put a guard into the hall" needs the hall"""
        tools = self.root / "aurora_mcp" / "tools.py"
        tools.write_text(TOOLS + '\n\nhalls = []\n\n\ndef hall(name):\n    halls.append(name)\n    return name\n\n\ndef guard(into):\n    return [f"In {one}" for one in halls if one == into][0]\n', "utf-8", newline="\n")
        mending.git(self.root, "commit", "-qam", "halls")
        seen, _ = self.chat(True, slip=("guard", {"into": "Old Hall"}, "?"), made=[("shout", {"who": "x"}), ("hall", {"name": "Old Hall"})])
        self.assertIn("After the same steps in an empty module this call works", seen)

    def test_which_words_mean_the_tools(self):
        for words in ("Fix that in the MCP", "please mend this fault in your own tools!", "can you repair it in the MCP itself"):
            self.assertTrue(mending.WISHED.search(words), words)
        for words in ("fix that", "repair the bridge in the village", "mend the net of the fisherman", "put a smith in the village who can mend tools", "fix the roof of the inn"):
            self.assertFalse(mending.WISHED.search(words), words)


class Answers(unittest.TestCase):
    some = [mending.Piece("tools.py", "Work.first", "def first(self, who):\n    return who")]

    def refused(self, code):
        with self.assertRaises(mending.Problem) as got:
            mending.answered(f"So.\n```python\n{code}\n```", self.some)
        return str(got.exception)

    def test_only_one_function_with_the_same_arguments(self):
        self.assertIn("exactly one", self.refused("def other(self, who):\n    return 1"))
        self.assertIn("exactly one", self.refused("import os\ndef first(self, who):\n    return 1"))
        self.assertIn("have to stay", self.refused("def first(self, who, more):\n    return 1"))
        self.assertIn("as it was", self.refused("def first(self, who):\n    return who"))
        self.assertIn("can't be read", self.refused("def first(self, who:\n    return 1"))

    def test_nothing_that_deletes_starts_or_goes_out(self):
        for line, word in (("os.remove(who)", "remove"), ("subprocess.run(who)", "subprocess"), ("open(who, 'w')", "open"), ("import urllib.request", "urllib"), ("__import__('os')", "__import__")):
            with self.subTest(line):
                self.assertIn(word, self.refused(f"def first(self, who):\n    {line}\n    return 1"))

    def test_a_method_stands_where_it_stood(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "aurora_mcp" / "tools.py"
            file.parent.mkdir()
            file.write_text("class Work:\n    a = 1\n\n    def first(self, who):\n        return who\n\n    b = 2\n", "utf-8")
            piece, new, why = mending.answered("Say it loud.\n```python\ndef first(self, who):\n\n    return who.upper()\n```", self.some)
            mending.put_in(folder, piece, new)
            self.assertEqual(file.read_text("utf-8"), "class Work:\n    a = 1\n\n    def first(self, who):\n\n        return who.upper()\n\n    b = 2\n")
            self.assertEqual(why, "Say it loud.")


class Kept(unittest.TestCase):
    def test_all_that_was_mended_still_works(self):
        rows = json.loads((mending.ROOT / mending.KEPT).read_text("utf-8"))
        if not rows:
            return
        with mock.patch.dict("os.environ"):
            import find_game
            if not find_game.game():
                self.skipTest("needs the installed game")
        for row in rows:
            with self.subTest(row["name"]):
                now = mending.played(mending.ROOT, mending.Fault(row["tool"], row["given"], row["wanted"], row.get("before", [])))
                self.assertTrue(now.fine, now.said)


if __name__ == "__main__":
    unittest.main()
