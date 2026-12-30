"""Tests of the line in which pushes wait: in order, only one at a time, without internet, when main has moved on, and what is red lets the next one go. With repositories in a folder, never with GitHub"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import push_queue  # noqa: E402


@unittest.skipUnless(shutil.which("git"), "needs git")
class Waiting(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))).resolve()
        self.enterContext(mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(self.base / "none"), "GIT_CONFIG_NOSYSTEM": "1", **{f"GIT_{who}_{what}": "smith@example.org" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}}))
        for name in [name for name in os.environ if name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX")]:
            del os.environ[name]
        self.origin, self.work = self.base / "origin.git", self.base / "work"
        self.git("init", "-q", "--bare", "-b", "main", str(self.origin), folder=self.base)
        self.git("init", "-q", "-b", "main", str(self.work), folder=self.base)
        self.git("remote", "add", "origin", str(self.origin))
        self.commit("mill", "one")
        self.git("push", "-q", "origin", "main")
        self.enterContext(mock.patch.object(push_queue, "ROOT", self.work))
        self.enterContext(mock.patch.object(push_queue, "git", self.at_work(push_queue.git)))
        self.enterContext(mock.patch.object(push_queue, "settled", lambda: "green"))
        self.line, self.said = push_queue.Line(), []

    def at_work(self, real):
        return lambda *what, folder=None, may_fail=False: real(*what, folder=folder or self.work, may_fail=may_fail)

    def git(self, *what, folder=None):
        return subprocess.run(["git", "-C", str(folder or self.work), *what], check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip()

    def commit(self, file, words):
        (self.work / file).write_text(words, "utf-8")
        self.git("add", file)
        self.git("commit", "-q", "-m", words)

    def branch(self, name, file=None, words="new", at="main"):
        self.git("checkout", "-q", "-b", name, at)
        self.commit(file or name, words)

    def run_(self, wait=None):
        return push_queue.run(self.line, self.said.append, wait or (lambda _: self.fail("nothing to wait for")))

    def states(self):
        return [(row["branch"], row["state"]) for row in self.line.rows()]

    def on_main(self):
        return self.git("log", "--no-merges", "--reverse", "--format=%s", "main", folder=self.origin).split("\n")

    def test_they_go_out_in_order_and_what_is_out_is_not_sent_again(self):
        self.branch("first", words="two")
        self.branch("second", words="three", at="first")
        for name in ("first", "second"):
            self.line.add(name, straight=True)
        self.assertTrue(self.run_())
        self.assertEqual((self.on_main(), self.states()), (["one", "two", "three"], [("first", "out"), ("second", "out")]))
        with mock.patch.object(push_queue, "send") as send:
            self.line.add("first", straight=True)
            self.run_()
        send.assert_not_called()

    def test_main_that_moved_on_comes_in_first(self):
        self.branch("first")
        self.branch("second", at="main")  # it knows nothing of the first, and is the one that is open
        self.line.add("first", straight=True)
        self.line.add("second", straight=True)
        self.assertTrue(self.run_(), self.said)
        self.assertEqual({*self.git("ls-tree", "--name-only", "main", folder=self.origin).split()}, {"mill", "first", "second"})

    def test_empty_folders_of_submodules_are_no_open_work(self):
        """In a worktree git calls each of them deleted, and a branch that was ready was held back"""
        self.git("update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},submodules/lamps")
        self.git("commit", "-q", "-m", "lamps")
        self.git("push", "-q", "origin", "main")
        self.branch("first")
        self.branch("second", at="main")
        self.assertIn("submodules/lamps", self.git("status", "--porcelain"))
        self.line.add("first", straight=True)
        self.line.add("second", straight=True)
        self.assertTrue(self.run_(), self.said)
        self.assertEqual({*self.git("ls-tree", "--name-only", "main", folder=self.origin).split()}, {"mill", "first", "second", "submodules"})
        self.branch("third", at="main")  # and what somebody really has open is left alone
        (self.work / "third").write_text("not yet", "utf-8")
        self.line.add("third", straight=True)
        self.assertFalse(self.run_())
        self.assertIn("isn't committed yet", self.line.rows()[-1]["said"])

    def test_what_does_not_fit_is_held_back_and_the_next_one_goes(self):
        self.branch("third", at="main")
        self.branch("first", "mill", "left")
        self.branch("second", "mill", "right", at="main")
        for name in ("first", "second", "third"):
            self.line.add(name, straight=True)
        self.git("branch", "-f", "third", "first")
        self.git("checkout", "-q", "third")
        self.commit("third", "last")
        self.git("checkout", "-q", "second")
        self.assertFalse(self.run_())
        self.assertEqual(self.states(), [("first", "out"), ("second", "held"), ("third", "out")])
        self.assertIn("doesn't fit together", self.line.rows()[1]["said"])
        self.assertEqual(self.git("status", "--porcelain"), "")  # the merge that failed left nothing behind

    def test_without_internet_it_waits_and_that_is_no_try(self):
        self.branch("first")
        self.line.add("first", straight=True)
        away, waited = self.base / "away.git", []
        self.origin.rename(away)

        def wait(seconds):
            waited.append(seconds)
            if len(waited) == 3:
                away.rename(self.origin)
        self.assertTrue(self.run_(wait))
        self.assertEqual((len(waited), self.states(), self.line.rows()[0]["tries"]), (3, [("first", "out")], 0))
        self.assertEqual(sum("No internet" in one for one in self.said), 1)

    def test_what_breaks_off_with_the_line_is_no_try_either(self):
        self.branch("first")
        self.line.add("first", straight=True)
        away, real = self.base / "away.git", push_queue.send

        def send(*what):
            if not self.said[1:]:
                self.origin.rename(away)
            return real(*what)
        with mock.patch.object(push_queue, "send", send):
            self.assertTrue(self.run_(lambda _: away.rename(self.origin)))
        self.assertEqual((self.states(), self.line.rows()[0]["tries"]), ([("first", "out")], 0))

    def test_what_the_hook_finds_red_is_tried_twice_and_never_goes_out(self):
        hook = self.work / ".git" / "hooks" / "pre-push"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nexit 1\n", "utf-8", newline="\n")
        hook.chmod(0o755)
        self.branch("first")
        self.line.add("first", straight=True)
        self.assertFalse(self.run_())
        self.assertEqual((self.on_main(), self.states()), (["one"], [("first", "held")]))
        self.assertIn("red 2 times", self.line.rows()[0]["said"])

    def test_each_folder_is_looked_at_with_its_own_python(self):
        self.assertEqual(push_queue.python_of(self.work), sys.executable)
        (own := self.work / "runtime" / "python.exe").parent.mkdir()
        own.write_bytes(b"")
        self.assertEqual(push_queue.python_of(self.work), str(own))
        with mock.patch.object(push_queue.subprocess, "run") as run:
            push_queue.send("first", False, self.work)
        self.assertEqual(run.call_args[0][0][0], str(own))

    def test_a_second_trial_really_runs_again_at_github(self):
        """The jobs of a commit stay red there, whoever asks. A test that was red by chance held a whole bundle back, for its second try took one second"""
        tried = []

        def ship(branch, straight, folder):
            tried.append((self.git("rev-parse", branch), self.git("log", "-1", "--format=%s", branch, "--")))
            self.git("push", "-q", "--force", "origin", f"{branch}:refs/heads/{push_queue.TRIAL}")
            if len(tried) == 2:
                self.git("push", "-q", "origin", f"{branch}:main")
            return int(len(tried) != 2)

        self.branch("first")
        self.line.add("first")
        with mock.patch.object(push_queue, "send", ship):
            self.assertTrue(self.run_())
        self.assertEqual([title for _, title in tried], ["new", "Once more at GitHub, with nothing changed"])
        self.assertEqual(self.git("diff", *(commit for commit, _ in tried)), "")
        self.assertIn("all jobs of GitHub run anew", self.said[1])
        self.assertEqual(self.states(), [("first", "out")])

    def trials(self, *codes, main=()):
        """What becomes of a branch if GitHub ends like that, one after the other. main: the numbers of those that reached main nevertheless -> the titles of what was sent"""
        sent = []

        def ship(branch, straight, folder):
            sent.append(self.git("log", "-1", "--format=%s", branch, "--"))
            self.git("push", "-q", "--force", "origin", f"{branch}:refs/heads/{push_queue.TRIAL}")
            if len(sent) in main:
                self.git("push", "-q", "origin", f"{branch}:main")
            return codes[len(sent) - 1]
        self.branch("first")
        self.line.add("first")
        with mock.patch.object(push_queue, "send", ship):
            self.run_()
        return sent

    def test_trouble_of_somebody_elses_server_is_no_try(self):
        """The packages of Wine didn't come, 44 jobs were green, and the bundle was held back as red 2 times"""
        other = push_queue.OUTSIDE
        self.assertEqual(self.trials(1, other, other, 0, main=(4,)), ["new"] + ["Once more at GitHub, with nothing changed"] * 3)
        self.assertEqual(self.states(), [("first", "out")])
        self.assertEqual(sum("so that was no try" in line for line in self.said), 2)

    def test_such_a_server_is_not_asked_for_ever(self):
        self.assertEqual(len(self.trials(*[push_queue.OUTSIDE] * 9)), push_queue.PATIENCE)
        self.assertEqual(self.states(), [("first", "held")])
        self.assertIn("Nothing of it is at fault", self.line.rows()[0]["said"])

    def test_main_ends_green_also_if_the_trouble_came_there(self):
        """The badges stood at red for a server that hadn't answered, with a commit whose trial was green"""
        self.assertEqual(self.trials(push_queue.OUTSIDE, 0, main=(1, 2)), ["new", "Once more at GitHub, with nothing changed"])
        self.assertEqual((self.states(), self.line.rows()[0]["said"]), ([("first", "out")], "it is on main"))
        self.assertEqual(self.on_main()[-1], "Once more at GitHub, with nothing changed")

    def test_only_one_works_through_the_line_and_what_is_added_meanwhile_stays(self):
        self.branch("first")
        self.branch("second", at="first")
        self.line.add("first", straight=True)
        with self.line.alone() as alone, push_queue.Line().alone() as other:
            self.assertEqual((alone, other), (True, False))
        real = push_queue.send

        def send(*what):
            if what[0] == "first":
                push_queue.Line().add("second", straight=True)
            return real(*what)
        with mock.patch.object(push_queue, "send", send):
            self.assertTrue(self.run_())
        self.assertEqual(self.states(), [("first", "out"), ("second", "out")])

    def test_without_a_trial_only_who_asks_for_it(self):
        self.branch("first")
        with mock.patch.object(push_queue.subprocess, "run") as run:
            run.return_value.returncode = 0
            push_queue.send("first", False, self.work)
            push_queue.send("first", True, self.work)
        ship, straight = (call.args[0] for call in run.call_args_list)
        self.assertEqual((ship[-1], straight[-2:]), ("ship", ["origin", "first:main"]))
        self.assertNotIn("--no-verify", ship + straight)
        self.assertRaises(push_queue.Held, push_queue.send, "first", False, None)


if __name__ == "__main__":
    unittest.main()
