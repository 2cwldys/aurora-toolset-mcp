"""Tests of the check of the rule about engine and libraries, and of the page that tells it on GitHub: with a made-up shelf, and with the real template and workflow"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "aurora_mcp")]
import causes  # noqa: E402
import doubles  # noqa: E402
import engine_rule  # noqa: E402
import run_page  # noqa: E402
import shelving  # noqa: E402

LEANS = "jobs.py imports oils from it. That file belongs to the engine, which works without any library: hang it up in one of the hooks of docs/ENGINE.md, or hand it over as an argument"
SHELF = {"": ["jobs.py uses oil, and nothing gives it that name: is an import missing?"], "people": [], "equipment": ["it has no tests: test_equipment.py is missing", LEANS, "guides/armor.md has to begin with its line"]}


class Rule(unittest.TestCase):
    def checked(self, shelf, changed=(), event="pull_request"):
        """-> (whether it is green, what it printed, {output: text})"""
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as printed, mock.patch.object(shelving, "every", lambda: shelf), \
                mock.patch.multiple(engine_rule, changed_since=lambda base: [*changed]), mock.patch.object(engine_rule.tests_stay, "since", lambda base: base), \
                mock.patch.dict(os.environ, GITHUB_ACTIONS="true", GITHUB_EVENT_NAME=event, GITHUB_OUTPUT=str(Path(folder, "out"))):
            green = engine_rule.check("abc")
            text = Path(folder, "out").read_text("utf-8")
        return green, printed.getvalue().splitlines(), {name: said for name, end, said in re.findall(r"^(\w+)<<(\w+)\n(.*?)\n\2$", text, re.M | re.S)}

    def test_each_fault_names_its_file_and_its_owner(self):
        with mock.patch.object(shelving, "every", lambda: SHELF):
            count, found = engine_rule.faults()
        self.assertEqual((count, [one[:2] for one in found]), (2, [("aurora_mcp/jobs.py", "the engine"), ("aurora_mcp/jobs.py", "the library equipment"), ("aurora_mcp/libraries/equipment/library.py", "the library equipment"),
                                                                   ("aurora_mcp/libraries/equipment/guides/armor.md", "the library equipment")]))
        self.assertEqual(["leans on a library" in causes.cause_of(f"{one.owner}: {one.says}").means for one in found], [False, True, False, False])

    def test_a_fault_is_red_and_stands_at_its_file(self):
        green, said, out = self.checked(SHELF)
        self.assertFalse(green)
        self.assertIn("::error file=aurora_mcp/jobs.py,title=The rule of engine and libraries::the engine: jobs.py uses oil, and nothing gives it that name: is an import missing?", said)
        self.assertEqual(sum(line.startswith("FAIL: ") for line in said), 4)
        self.assertTrue(out["answer"].startswith("**No.** the engine: jobs.py uses oil") and out["answer"].endswith("(and 3 more, see below)"), out["answer"])
        self.assertIn(f"| aurora_mcp/jobs.py | the library equipment: {LEANS} |", out["page"])

    def test_a_full_check_works_the_rule_out_once_and_one_fault_turns_both_places_red(self):
        """engine_rule.py and test_layers.py each asked for the whole of it, a minute and a half of work each"""
        import test_layers  # it opens the shelf
        asked, planted = [], {"": [], **{name: [] for name in shelving.shelf.SHELF}, "life": ["life.py gives the name lit twice"]}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(shelving, "every", lambda: asked.append(1) or planted), mock.patch.dict(os.environ, {shelving.HANDED: folder, "GITHUB_ACTIONS": ""}), \
                contextlib.redirect_stdout(io.StringIO()) as printed, mock.patch.object(sys, "argv", ["engine_rule.py", "check"]):
            tests = unittest.defaultTestLoader.loadTestsFromName("Layers.test_every_library_in_a_folder_is_whole", test_layers)
            done = unittest.TextTestRunner(stream=io.StringIO()).run(tests)
            self.assertEqual(engine_rule.main(), 1)
        self.assertEqual((len(asked), len(done.failures), len(done.errors)), (1, 1, 0))
        self.assertIn("life.py gives the name lit twice", done.failures[0][1])
        self.assertIn("the library life: life.py gives the name lit twice", printed.getvalue())

    def test_an_answer_is_handed_on_only_for_the_same_files(self):
        asked, somebody_waits, lock = [], threading.Event(), shelving.turns.lock

        def every():
            asked.append(1)
            somebody_waits.wait(60)
            return SHELF

        def locks(file):
            try:
                lock(file)
            except OSError:
                somebody_waits.set()
                raise
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(shelving, "every", every), mock.patch.object(shelving.turns, "lock", locks), mock.patch.dict(os.environ, {shelving.HANDED: folder}):
            got = []
            both = [threading.Thread(target=lambda: got.append(shelving.once())) for _ in range(2)]  # who comes while it is worked out waits for it
            for one in both:
                one.start()
            for one in both:
                one.join(60)
            self.assertEqual((got, len(asked)), ([SHELF, SHELF], 1))
            self.checked({"": []})  # a made-up shelf goes to nobody
            self.assertEqual((shelving.once(), len(asked)), (SHELF, 1))
            with mock.patch.object(shelving, "as_they_are", lambda: "others by now"):
                self.assertEqual((shelving.once(), len(asked)), (SHELF, 2))
            Path(folder, "rule.json").write_text("half of", "utf-8")
            self.assertEqual((shelving.once(), len(asked)), (SHELF, 3))
            Path(folder, "rule.json").unlink()
            with mock.patch.object(shelving, "every", mock.Mock(side_effect=ZeroDivisionError)):
                self.assertRaises(ZeroDivisionError, shelving.once)
            self.assertEqual((shelving.once(), len(asked)), (SHELF, 4))  # who falls over leaves nothing, and nobody waits for them
        with mock.patch.object(shelving, "every", every), mock.patch.dict(os.environ):
            os.environ.pop(shelving.HANDED, None)
            shelving.once(), shelving.once()
        self.assertEqual(len(asked), 6)

    def test_a_good_one_is_told_in_one_line(self):
        green, said, out = self.checked({"": [], "equipment": [], "people": []})
        self.assertEqual((green, said, out["answer"]), (True, ["Yes. The engine works without any library, and each of the 2 libraries is whole"], "**Yes.** The engine works without any library, and each of the 2 libraries is whole"))

    def test_advice_is_never_red(self):
        """The engine and a library in one pull request, or a new file among those of the engine"""
        fine = {"": [], "equipment": []}
        both = [("M", "aurora_mcp/jobs.py"), ("M", "aurora_mcp/libraries/equipment/armory.py"), ("A", "docs/x.md")]
        green, said, out = self.checked(fine, both)
        warned = [line for line in said if line.startswith("::")]
        self.assertTrue(green)
        self.assertEqual(len(warned), 1)
        self.assertRegex(warned[0], r"^::warning file=aurora_mcp/jobs\.py,title=Library or engine\?::This changes the engine \(jobs\.py\) and the library equipment at once\. .+ comes as a pull request of its own\.$")
        self.assertIn("What changed belongs to the engine (1), the library equipment (1), neither (1).", out["page"])
        self.assertIn("| aurora_mcp/jobs.py | the engine |\n| aurora_mcp/libraries/equipment/armory.py | the library equipment |", out["page"])
        self.assertFalse([line for line in self.checked(fine, both, "push")[1] if line.startswith("::")])  # whoever merges several pull requests has both
        self.assertIn(" and the libraries equipment, life and people at once. ", engine_rule.advice([("M", "aurora_mcp/jobs.py"), *(("M", f"aurora_mcp/libraries/{name}/x.py") for name in ("people", "equipment", "life"))])[0][1])
        for changed, words in (([("A", "aurora_mcp/oils.py")], "Then move it into aurora_mcp/libraries/NAME/"), ([("M", "aurora_mcp/oils.py")], ""), ([("A", "aurora_mcp/test_oils.py")], ""),
                               ([("A", "aurora_mcp/libraries/equipment/oils.py"), ("A", "aurora_mcp/kept/together/oils.txt"), ("M", "aurora_mcp/test_kept.py")], "")):
            better = engine_rule.advice(changed)
            self.assertEqual((len(better), words in "".join(one for _, one in better)), (bool(words), True), changed)

    def test_a_long_list_is_cut(self):
        out = self.checked({"": []}, [("M", f"aurora_mcp/a{n:02}.py") for n in range(engine_rule.MOST + 5)])[2]
        self.assertEqual(out["page"].count("| the engine |"), engine_rule.MOST)
        self.assertIn("| 5 more |", out["page"])


class Page(unittest.TestCase):
    def test_the_answers_stand_at_the_top(self):
        told = lambda ended, **out: {"result": ended, "outputs": out}
        for one, answer in ((told("success", answer="**Yes.** Fine", page="### Engine"), "**Yes.** Fine"), (told("failure", answer="**No.** Oil", page="### Engine"), "**No.** Oil"),
                            (told("skipped"), run_page.QUESTIONS[0][2]), (told("failure"), "Nobody knows"), ({"result": "failure"}, "Nobody knows")):
            others = {job: told("success", answer=f"**Yes.** {job}", page=f"### {job}") for job, *_ in run_page.QUESTIONS[1:]}
            text = run_page.page({"changed": told("success", jobs="[]", page="### What changed\nall"), "rule": one} | others)
            self.assertIn(f"| **Does it keep the rule?** | {answer}", text)
            self.assertEqual([line for line in text.splitlines() if line.startswith("###")], ["### Engine"] * ("page" in one.get("outputs", {})) + [f"### {job}" for job in others] + ["### What changed"])

    def test_what_a_file_is_called_changes_nothing(self):
        """Anybody may send a pull request, with files of any name"""
        self.assertEqual(run_page.clean("hak > a|b`c<d>\n::error::x"), "hak > a_b_c_d>_::error::x")  # > alone does nothing
        with mock.patch.dict(os.environ, GITHUB_ACTIONS="true"), contextlib.redirect_stdout(io.StringIO()) as printed:
            run_page.point_out("error", "50% of it\n::warning::no", "a,b:c", "T")
        self.assertEqual(printed.getvalue(), "::error file=a%2Cb%3Ac,title=T::50%25 of it%0A::warning::no\n")
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, GITHUB_OUTPUT=str(Path(folder, "out"))):
            run_page.hand_over(page="EOF\njobs=[]\n")
            head, *lines, end = Path(folder, "out").read_text("utf-8").removesuffix("\n").split("\n")
        self.assertEqual((head, lines), (f"page<<{end}", ["EOF", "jobs=[]", ""]))

    def test_the_last_job_waits_for_all_that_have_something_to_say(self):
        text = (HERE.parent / ".github/workflows/checks.yml").read_text("utf-8")
        jobs = dict(re.findall(r"^  ([\w-]+):\n((?:(?:    .*)?\n)+)", text.partition("\njobs:\n")[2] + "\n", re.M))
        waits = re.search(r"^    needs: \[(.+)\]$", jobs["short"], re.M)[1].split(", ")
        self.assertEqual({*waits}, {job for job, body in jobs.items() if re.search(r"^      page: \$\{\{ steps\.\w+\.outputs\.page \}\}$", body, re.M)})
        self.assertLessEqual({job for job, *_ in run_page.QUESTIONS}, {*waits})

    def test_the_whole_way(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            with mock.patch.dict(os.environ, NEEDS=json.dumps({job: {"result": "success", "outputs": {"answer": "**Yes.** é"}} for job, *_ in run_page.QUESTIONS}), GITHUB_STEP_SUMMARY=str(Path(folder, "page"))):
                self.assertEqual(run_page.main(), 0)
            self.assertIn("**Yes.** é", Path(folder, "page").read_text("utf-8"))


class Names(unittest.TestCase):
    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_no_name_stands_for_two_things_in_one_file(self):
        """waits_for was a list of questions, and 1600 lines below a new function got the same name: nobody could take a picture any more"""
        self.assertEqual(doubles.doubles("waits = set()\n\n\ndef waits(steps):\n    pass\n"), [("waits", [1, 4])])
        self.assertEqual(doubles.doubles("class A:\n    def b(self): pass\n    def b(self): pass\n"), [("b", [2, 3])])
        self.assertEqual(doubles.doubles("class A:\n    @property\n    def b(self): pass\n    @b.setter\n    def b(self, v): pass\nc = 1\nc = 2\n"), [])
        self.assertEqual(doubles.twice(lambda file: not file.startswith(doubles.APART)), [])


if __name__ == "__main__":
    unittest.main()
