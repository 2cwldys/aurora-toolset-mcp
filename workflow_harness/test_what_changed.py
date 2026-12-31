"""Tests of which jobs have something to do: with made-up workflows and a made-up GitHub, with the real workflows of this project, and once with a real history, if there is git"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tests_stay  # noqa: E402
import what_changed  # noqa: E402

ROOT = what_changed.ROOT
sys.path.append(str(ROOT / "patchnotes"))
import notes  # noqa: E402
HEAD, OLD, OTHER = "a" * 40, "b" * 40, "c" * 40
WORKFLOW = """name: Checks
# everything when: .github/workflows workflow_harness
# anything else: everything
on:
  push:
  pull_request:
permissions:
  contents: read
jobs:
  changed:
    name: What changed
  code:
    # covers: aurora_mcp *.cmd
    # covers: docs/make_wiki.py
    name: Tests
  docs:
    # covers: docs *.md
  secrets:
    # covers: everything
  silent:
    name: Says nothing about itself
"""
LANGUAGES = """# everything when: .github/workflows/codeql.yml
jobs:
  changed:
    name: What changed
  analyze:
    # covers python: *.py
    # covers javascript-typescript: *.js *.mjs
    name: ${{ matrix.language }}
"""


def run(sha, number, jobs="success skipped", ended="success"):
    """A run as GitHub tells it, and its jobs"""
    return {"head_sha": sha, "id": number, "html_url": f"https://github.com/x/y/actions/runs/{number}", "conclusion": ended}, [{"conclusion": one if one != "running" else None} for one in jobs.split()]


class Choosing(unittest.TestCase):
    def runs(self, text, *changed):
        return " ".join(sorted(what_changed.choose(what_changed.plan(text), None if changed == (None,) else changed).run))

    def test_what_a_workflow_says(self):
        found = what_changed.plan(WORKFLOW)
        self.assertEqual(found.covers, {"code": ["aurora_mcp", "*.cmd", "docs/make_wiki.py"], "docs": ["docs", "*.md"], "secrets": ["everything"], "silent": ["everything"]})
        self.assertEqual((found.all_when, found.strict), ((".github/workflows", "workflow_harness"), True))
        self.assertEqual(what_changed.plan(LANGUAGES), ({"python": ["*.py"], "javascript-typescript": ["*.js", "*.mjs"]}, (".github/workflows/codeql.yml",), False))

    def test_a_workflow_that_nobody_understands_is_red(self):
        """Without jobs there would be nothing to run, and each push would be green"""
        for text in ("", "name: Checks\n", "jobs:  # all of them\n  code:\n", "jobs:\n  changed:\n    name: What changed\n"):
            with self.assertRaisesRegex(ValueError, "nobody would notice"):
                what_changed.plan(text)
        self.assertEqual(what_changed.plan("jobs:\n  code:\n    # covers: a").covers, {"code": ["a"]})

    def test_only_what_is_touched_runs(self):
        for changed, jobs in ((["docs/USING.md"], "docs secrets silent"), (["aurora_mcp/guides/areas.md"], "code docs secrets silent"), (["aurora_mcp/cloaks.py"], "code secrets silent"), (["docs/make_wiki.py"], "code docs secrets silent"),
                              (["deep/in/a/folder/start.cmd"], "code secrets silent"), ([], "secrets silent")):
            self.assertEqual(self.runs(WORKFLOW, *changed), jobs, changed)
        self.assertEqual(self.runs(LANGUAGES, "aurora_mcp/cloaks.py", "README.md"), "python")
        self.assertEqual(self.runs(LANGUAGES, "README.md"), "")

    def test_a_job_that_never_reads_a_file_does_not_run_for_it(self):
        """A page of the wiki lies in a folder of the program, and no test of the program reads it"""
        text = WORKFLOW.replace("# covers: docs/make_wiki.py", "# covers: docs/make_wiki.py !aurora_mcp/*study/*.md").replace("# covers: docs *.md", "# covers: docs *.md aurora_mcp/study")
        for changed, jobs in ((["aurora_mcp/study/previewer.md"], "docs secrets silent"), (["aurora_mcp/libraries/speech/study/voices.md"], "docs secrets silent"), (["aurora_mcp/study.py"], "code secrets silent"),
                              (["aurora_mcp/study/previewer.md", "aurora_mcp/jobs.py"], "code docs secrets silent"), (["aurora_mcp/guides/areas.md"], "code docs secrets silent")):
            self.assertEqual(self.runs(text, *changed), jobs, changed)
        nobody = text.replace("# covers: docs *.md aurora_mcp/study", "# covers: docs")
        self.assertEqual(self.runs(nobody, "aurora_mcp/study/previewer.md"), "code docs secrets silent")  # no other job reads it either: then all of them run, for somebody has to

    def test_github_has_time_to_hand_out_the_files(self):
        """That takes four seconds, and twice in a day it took six minutes: a job of main was cut off after five, before any line of ours had run, and the badge said failing"""
        for path in sorted((what_changed.ROOT / what_changed.WORKFLOWS).glob("*.yml")):
            text = path.read_text("utf-8")
            with self.subTest(path.name):
                self.assertEqual(len(re.findall(r"(?m)^    timeout-minutes: ", text)), len(re.findall(r"(?m)^    runs-on: ", text)))
                self.assertEqual([most for most in re.findall(r"(?m)^    timeout-minutes: (\d+)", text) if int(most) < 15], [])

    def test_a_trial_is_compared_with_main(self):
        """A push to try/next was compared with the trial before it, and wanted a reason for what main never had"""
        text = (what_changed.ROOT / what_changed.WORKFLOWS / "checks.yml").read_text("utf-8")
        said = re.findall(r"(?m)^ +BASE: (.+)", text)
        self.assertGreater(len(said), 3)
        self.assertEqual({*said}, {"${{ github.event.pull_request.base.sha || startsWith(github.ref, 'refs/heads/try/') && 'origin/main' || github.event.before }}"})

    def test_no_job_of_ours_runs_for_what_it_never_reads(self):
        """The long ones take ten minutes and more"""
        checks = what_changed.plan((what_changed.ROOT / what_changed.WORKFLOWS / "checks.yml").read_text("utf-8"))
        long = {"windows", "wine", "old", "rule", "frame", "scripts", "tilemaker"} & {*checks.covers}
        self.assertIn("windows", long)
        for changed in ("aurora_mcp/study/previewer.md", "aurora_mcp/libraries/speech/study/voices.md", "docs/images/banner.jpg", "docs/USING.md", "docs/make_buttons.py", "README.md", "patchnotes/0293-x.md"):
            found = what_changed.choose(checks, [changed])
            self.assertEqual((long & {*found.run}, "docs" in found.run), (set(), True), changed)

    def test_when_in_doubt_everything_runs(self):
        for changed in (None, ".github/workflows/checks.yml", "workflow_harness/leaks.py", "something/new.txt", "aurora_mcp_old/x.py"):
            self.assertEqual(self.runs(WORKFLOW, changed), "code docs secrets silent", changed)
        self.assertEqual(self.runs(LANGUAGES, None), "javascript-typescript python")
        self.assertEqual(self.runs(LANGUAGES, ".github/workflows/codeql.yml"), "javascript-typescript python")

    def test_the_reason_is_told(self):
        choice = what_changed.choose(what_changed.plan(WORKFLOW), ["docs/a.md", "docs/b.md", "docs/c.md"])
        self.assertEqual((choice.run["docs"], choice.run["secrets"], choice.skip), ("docs/a.md and 2 more", "always", ("code",)))
        self.assertIn("| code | skipped | nothing of it changed |", what_changed.told(choice, "main"))
        odd = what_changed.told(what_changed.choose(what_changed.plan(WORKFLOW), ["docs/`<b>|x\n.md"]), "main")
        self.assertIn("| docs | runs | docs/__b>_x_.md |", odd)


class SinceWhen(unittest.TestCase):
    """What a push is compared with, with a made-up GitHub"""
    def setUp(self):
        self.asked, self.answers, self.above = [], {}, {HEAD, OLD}
        for name, new in (("ask", self.ask), ("below", lambda commit: commit in self.above), ("git", lambda *args: HEAD if args == ("rev-parse", "HEAD") else self.fail(args)), ("changes", lambda base: [f"since {base[:1]}"])):
            patch = mock.patch.object(what_changed, name, new)
            patch.start()
            self.addCleanup(patch.stop)

    def ask(self, path):
        self.asked.append(path)
        return self.answers[path.partition("?")[0]]

    def pushed(self, *runs, event="push", **more):
        self.asked.clear()
        self.answers = {"workflows/checks.yml/runs": {"workflow_runs": [one for one, _ in runs]}, **{f"runs/{one['id']}/jobs": {"jobs": jobs} for one, jobs in runs}}
        with mock.patch.dict(os.environ, {"GITHUB_EVENT_NAME": event, "GITHUB_RUN_ID": "99", "GITHUB_RUN_ATTEMPT": "1", **more}):  # GitHub itself says others when this test runs there
            return what_changed.on_github("checks.yml")

    def test_the_newest_green_commit_below_counts(self):
        changed, since = self.pushed(run(OTHER, 3), run(OLD, 2), run("d" * 40, 1))
        self.assertEqual(changed, ["since b"])
        self.assertIn("runs/2", since)
        self.assertEqual(len(self.asked), 2)

    def test_the_same_commit_is_not_looked_at_twice(self):
        for runs in ((run(HEAD, 7),), (run(HEAD, 8, ended=None), run(HEAD, 7))):  # with the run that asks this, which hasn't ended yet
            changed, since = self.pushed(*runs, GITHUB_RUN_ID="8")
            self.assertEqual(changed, [])
            self.assertIn("this very commit, which was green already: https://github.com/x/y/actions/runs/7", since)

    def test_a_run_with_a_red_job_is_no_green_one(self):
        """Linux may fail without turning its run red"""
        self.assertEqual(self.pushed(run(HEAD, 7, "success failure"), run(OLD, 2))[0], ["since b"])
        self.assertIsNone(self.pushed(run(HEAD, 7, "success running"))[0])

    def test_a_skipped_job_always_stands_for_one_that_ran(self):
        """What was red, was stopped or still runs counts for nothing, so all that it looked at is looked at again"""
        for ended in ("failure", "cancelled", "timed_out", "startup_failure", "skipped", None):
            self.assertEqual(self.pushed(run(HEAD, 7, ended=ended), run(OLD, 2))[0], ["since b"], ended)
            self.assertIsNone(self.pushed(run(HEAD, 7, ended=ended), run(OLD, 2, ended=ended))[0], ended)
            # on another branch the same commit was green meanwhile, maybe only because it was compared with this run before somebody started it once more
            self.assertEqual(self.pushed(run(HEAD, 8), run(HEAD, 7, ended=ended), run(OLD, 2))[0], ["since b"], ended)
        for jobs in ("", "skipped skipped"):  # nothing ran in it at all
            self.assertEqual(self.pushed(run(HEAD, 7, jobs), run(OLD, 2))[0], ["since b"], jobs)

    def test_nothing_to_compare_with_means_everything(self):
        self.assertIsNone(self.pushed()[0])
        self.assertIsNone(self.pushed(run(OTHER, 3))[0])
        for more in ({"event": "schedule"}, {"event": "workflow_dispatch"}, {"GITHUB_RUN_ATTEMPT": "2"}):  # or somebody starts it once more
            self.assertIsNone(self.pushed(run(HEAD, 7), **more)[0])
            self.assertEqual(self.asked, [])

    def test_a_pull_request_is_compared_with_what_was_green_where_it_goes(self):
        """Its base may be red itself: then nobody has seen yet that the rest of it is fine"""
        self.assertEqual(self.pushed(run(OLD, 2), event="pull_request")[0], ["since b"])
        self.above.add(OTHER)
        self.assertEqual(self.pushed(run(OTHER, 3, ended="failure"), run(OLD, 2), event="pull_request")[0], ["since b"])
        self.assertIn("event=push&", self.asked[0])  # what a pull request says of itself counts for nothing, for anybody may send one

    def test_only_runs_of_one_branch(self):
        self.pushed(run(OLD, 2), ONLY_BRANCH="try/a&b")
        self.assertIn("&branch=try%2Fa%26b", self.asked[0])

    def test_github_gets_the_list_and_the_reasons(self):
        with tempfile.TemporaryDirectory() as folder:
            files = {name: str(Path(folder, name)) for name in ("GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY")}
            with mock.patch.dict(os.environ, {"GITHUB_WORKFLOW_REF": "x/y/.github/workflows/checks.yml@refs/heads/main", "GITHUB_EVENT_NAME": "push", **files}):
                what_changed.github(lambda text: None)  # the made-up GitHub knows nothing of this and fails
            said = Path(files["GITHUB_OUTPUT"]).read_text("utf-8")
            self.assertEqual(set(json.loads(re.search(r"^jobs<<(\w+)\n(.+)\n\1$", said, re.M)[2])), set(what_changed.plan((ROOT / ".github/workflows/checks.yml").read_text("utf-8")).covers))
            self.assertIn("nobody knows what changed", said)
            self.assertFalse(Path(files["GITHUB_STEP_SUMMARY"]).exists())  # the last job writes the page
            with mock.patch.dict(os.environ, {"GITHUB_WORKFLOW_REF": "x/y/.github/workflows/codeql.yml@refs/heads/main", "GITHUB_EVENT_NAME": "push", **files}):
                what_changed.github(lambda text: None)  # and here there is none
            self.assertIn("nobody knows what changed", Path(files["GITHUB_STEP_SUMMARY"]).read_text("utf-8"))

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_a_real_history(self):
        mock.patch.stopall()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, mock.patch.object(what_changed, "ROOT", Path(folder)):
            def git(*args):
                return subprocess.run(["git", "-C", folder, "-c", "user.name=T", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, text=True).stdout.strip()
            git("init", "-q", "-b", "main")
            commits = []
            for name in ("a.py", "docs/b.md"):
                Path(folder, name).parent.mkdir(exist_ok=True)
                Path(folder, name).write_text(name, "utf-8")
                git("add", "-A"), git("commit", "-qm", name)
                commits.append(git("rev-parse", "HEAD"))
            self.assertEqual(what_changed.changes(commits[0]), ["docs/b.md"])
            self.assertEqual([what_changed.below(one) for one in (*commits, OTHER)], [True, True, False])
            self.assertIsNone(what_changed.changes(OTHER))


class Workflows(unittest.TestCase):
    """The real ones: each job says what it looks at, and is skipped by that"""
    def jobs(self, name):
        text = (ROOT / ".github/workflows" / name).read_text("utf-8")
        return text, dict(re.findall(r"^  ([\w-]+):\n((?:(?:    .*)?\n)+)", text.partition("\njobs:\n")[2] + "\n", re.M))

    def test_who_runs_a_test_file(self):
        """The docs have a job of their own, all else stands in test.cmd"""
        text, jobs = self.jobs("checks.yml")
        self.assertEqual(what_changed.run_by(text, "workflow_harness/test_docs.py"), ("docs",))
        self.assertEqual(what_changed.run_by(text, "aurora_mcp/test_layers.py"), ("windows", "wine"))
        self.assertEqual(what_changed.run_by(text, "window/test_window.py"), ("windows", "wine"))  # "frame" only tries the program with it: --electron
        self.assertEqual({*what_changed.steps_of(text)}, {*jobs})

    def test_each_job_says_what_it_looks_at_and_waits_for_the_answer(self):
        for name in ("checks.yml", "codeql.yml", "previewer.yml", "toolset.yml"):
            _, jobs = self.jobs(name)
            self.assertIn("what_changed.py github", jobs.pop("changed"))
            if last := jobs.pop("short", ""):  # it only writes the page, whatever became of the others. Of a run that was stopped nobody needs one
                self.assertEqual(re.findall(r"^ +(?:- )?if: (.+)", last, re.M), ["${{ !cancelled() }}"])
                self.assertEqual(re.findall(r"^ +(?:- )?run: (.+)", last, re.M), ["python3 workflow_harness/run_page.py"])
            for job, body in jobs.items():
                self.assertRegex(body, r"^    # covers", f"{name}: {job}")
                conditions = re.findall(r"^( +)(?:- )?if: (.+)", body, re.M)  # a job or a step that is skipped for any other reason would count as looked at
                self.assertEqual([one for one in conditions if len(one[0]) > 4 and one[1] != "always()"], [], f"{name}: {job}")
                self.assertEqual(sum(len(one[0]) == 4 for one in conditions), "# covers: everything" not in body, f"{name}: {job}")
                if "# covers: everything" not in body:
                    self.assertIn("    needs: changed\n", body, f"{name}: {job}")
                    self.assertRegex(body, rf"\n    if: (contains\(fromJSON\(needs\.changed\.outputs\.jobs\), '{job}'\)|needs\.changed\.outputs\.jobs != '\[\]')\n", f"{name}: {job}")

    def files(self):
        try:
            return [path for path in what_changed.git("ls-files", "-z").split("\0") if path]
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("needs git")

    def test_a_job_looks_at_whatever_its_steps_name(self):
        """What a step runs, or reads by its name, must be in the line above it. What the tests open is compared by the harness (as_github.py, unnamed)"""
        ours = {part for path in self.files() for part in (path, *(str(folder).replace("\\", "/") for folder in Path(path).parents))} - {"."}
        for covers, all_when, job, body in ((*what_changed.plan(text)[:2], job, body) for text, jobs in map(self.jobs, ("checks.yml", "previewer.yml", "toolset.yml")) for job, body in jobs.items()):
            folder = (re.search(r"working-directory: (\S+)", body) or ["", ""])[1]
            steps = body.partition("    steps:\n")[2].replace("\\", "/")
            for word in {*re.findall(r"[\w./-]*[\w-]", steps), *([folder] if folder else [])}:
                path = next((one for one in (word.removeprefix("./"), f"{folder}/{word}") if one in ours), None)
                if path and job in covers and covers[job] != ["everything"]:
                    self.assertTrue(what_changed.covered(path, [*covers[job], *all_when]) or any(one.startswith(f"{path}/") for one in covers[job]), f"The job {job} uses {path}, and its line # covers: doesn't say so")

    def test_whoever_looks_at_a_page_file_looks_at_what_it_imports(self):
        """The page of the wiki took one more file, the job that reads the page didn't say so, and only the whole check found it, after half an hour"""
        def brought(path):
            """The files that this one imports, those that they import, and so on"""
            out, todo = set(), [path]
            while todo:
                one = todo.pop()
                for its in re.findall(r"""(?:^|[;}\s])(?:import|export)\b[^;'"]*?['"](\.{1,2}/[^'"]+)['"]""", (ROOT / one).read_text("utf-8")):
                    its = os.path.normpath(f"{os.path.dirname(one)}/{its}").replace("\\", "/")
                    if its not in out and (ROOT / its).is_file():
                        out.add(its)
                        todo.append(its)
            return out
        self.assertIn("previewer/page/copied.js", brought("previewer/page/wikipage.js"))
        for file in ("checks.yml", "previewer.yml", "toolset.yml"):
            for job, those in what_changed.plan((ROOT / what_changed.WORKFLOWS / file).read_text("utf-8")).covers.items():
                pages = [one for one in those if re.search(r"\.m?js$", one) and "*" not in one and one[0] != "!"]
                self.assertEqual({one: left for one in pages if (left := sorted(its for its in brought(one) if not what_changed.covered(its, those)))}, {}, f"the line # covers: of the job {job} in {file} leaves these out")

    def test_no_name_stands_twice_in_a_class_or_a_file(self):
        """Python takes the second one and says nothing. Two lines of work each gave the preview a "card": the merge had no conflict, and no ring and no amulet could be shown any more"""
        def twice(text):
            for node in (one for one in ast.walk(ast.parse(text)) if isinstance(one, (ast.Module, ast.ClassDef))):
                seen = set()
                for one in node.body:
                    if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not any(isinstance(sign, ast.Attribute) or getattr(sign, "id", "") == "overload" for sign in one.decorator_list):
                        if one.name in seen:
                            yield one.name
                        seen.add(one.name)
        self.assertEqual([*twice("class A:\n def card(self): pass\n def card(self, more): pass\n @property\n def x(self): pass\n @x.setter\n def x(self, its): pass\ndef a(): pass\nclass a: pass")], ["a", "card"])
        # the programs of the pages and of the tile maker belong to no job that runs this: whoever changes them would wait for all the others
        self.assertEqual({path: names for path in self.files() if path.endswith(".py") and not path.startswith(("docs/", "nwntilemaker/")) and (ROOT / path).is_file() and (names := [*twice((ROOT / path).read_text("utf-8"))])}, {})

    def test_each_file_of_the_project_is_somebody_s(self):
        """Else a change to it takes everything, every time"""
        known = what_changed.plan((ROOT / ".github/workflows/checks.yml").read_text("utf-8"))
        named = [known.all_when, *known.covers.values()]  # each by itself: what one job leaves out with a "!", another may look at
        self.assertEqual([path for path in self.files() if not any(what_changed.covered(path, those) for those in named)], [], "no line # covers: names these in checks.yml")

    def test_no_check_forgets_a_new_folder(self):
        """Each check knows by itself what is code. One that doesn't know a new folder would stay silent about all that is in it"""
        code = [path for path in self.files() if re.search(r"/.*\.(py|js|mjs|cjs)$", path) and not path.startswith(("submodules/", "nwntilemaker/archive/", "nwntilemaker/tilesets/"))]
        compiled = re.search(r"compileall -q (.+)", self.jobs("checks.yml")[0])[1].split()
        self.assertEqual([path for path in code if path.endswith(".py") and not what_changed.covered(path, compiled)], [], "checks.yml compiles all but these")
        noted = {path.split("/")[0] for path in code if notes.CODE.match(path)}
        self.assertEqual({path.split("/")[0] for path in code} - noted, {"docs", "vendor"}, "a change there needs no patch note (CODE in notes.py)")
        self.assertEqual([path for path in code if re.search(r"/test_\w+\.\w+$", path) and not tests_stay.is_test(path)], [], "nobody would miss these tests (PARTS in tests_stay.py)")


if __name__ == "__main__":
    unittest.main()
