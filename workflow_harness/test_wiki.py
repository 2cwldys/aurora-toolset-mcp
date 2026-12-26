"""Tests of the wiki on GitHub: made anew from the docs, compared with them, and what somebody writes there by hand is kept. With wikis in a folder: nothing goes out"""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness  # noqa: E402
import wiki  # noqa: E402

MAKES = """import sys, pathlib
to, here = pathlib.Path(sys.argv[2]), pathlib.Path(__file__).parent
for one in here.glob("*.txt"):
    (to / f"{one.stem}.md").write_text(one.read_text("utf-8"), "utf-8", newline="\\n")
"""
HOME = "# The mill\n\nIt turns.\n\nIt grinds.\n\nThe miller sleeps.\n"


@unittest.skipUnless(shutil.which("git"), "needs git")
class Published(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True)))
        self.run_("init", "-q", "--bare", "-b", "master", str(self.base / "it.wiki.git"), folder=self.base)
        for name, who, origin in (("project", "Smith", "it.git"), ("reader", "Reader", "it.wiki.git")):
            (self.base / name).mkdir()
            self.run_("init", "-q", "-b", "master", folder=self.base / name)
            self.known(name, who, f'[remote "origin"]\n\turl = {(self.base / origin).as_uri()}\n\tfetch = +refs/heads/*:refs/remotes/origin/*\n')
        self.docs = self.base / "source" / "docs"
        self.docs.mkdir(parents=True)
        (self.docs / "make_wiki.py").write_text(MAKES, "utf-8")
        (self.base / "reader" / "Home.md").write_text("the first page, by hand", "utf-8")
        self.by_hand("first", pull=False)
        self.say(**{"Home": HOME, "Update-0001": "one"})

    def run_(self, *args, folder):
        return harness.git(*args, folder=folder)

    def known(self, name, who, more=""):
        with (self.base / name / ".git" / "config").open("a", encoding="utf-8", newline="\n") as file:
            file.write(f"[user]\n\tname = {who}\n\temail = 1+{who.lower()}@users.noreply.github.com\n[core]\n\tautocrlf = false\n{more}")

    def say(self, **pages):
        for name, text in pages.items():
            (self.docs / f"{name}.txt").write_text(text, "utf-8", newline="\n")

    def publish(self):
        return wiki.publish(self.base / "project", self.base / "source", harness.git)

    def by_hand(self, words, pull=True, **pages):
        folder = self.base / "reader"
        if pull:
            self.run_("pull", "-q", "origin", "master", folder=folder)
        for name, text in pages.items():
            (folder / f"{name.replace('_', '-')}.md").write_text(text, "utf-8", newline="\n")
        self.run_("add", "-A", folder=folder)
        self.run_("commit", "-q", "-m", words, folder=folder)
        self.run_("push", "-q", "origin", "HEAD:master", folder=folder)

    def there(self, name):
        return self.run_("show", f"HEAD:{name}.md", folder=self.base / "it.wiki.git")

    def test_what_somebody_writes_by_hand_is_kept(self):
        """The next update put the old text back, and nobody heard of it"""
        self.assertEqual(self.publish(), "The wiki is up to date: update 1, 2 files changed.")
        self.by_hand("Updated Home (markdown)", Home=HOME.replace("The miller sleeps.", "The miller sings."), My_notes="mine")
        self.say(**{"Home": HOME.replace("It turns.", "It turns at night."), "Update-0002": "two"})
        said = self.publish()
        self.assertIn("The wiki is up to date: update 2, 2 files changed.", said)
        self.assertRegex(said, r"(?m)^Somebody changed the wiki itself since the last update \(Reader on [\d-]{10}: 'Updated Home \(markdown\)'\)\. That is still there: Home, My-notes\. Put it into the docs")
        self.assertEqual(self.there("Home"), HOME.replace("The miller sleeps.", "The miller sings.").replace("It turns.", "It turns at night.").strip())
        self.assertEqual(self.there("My-notes"), "mine")
        again = self.publish()  # nothing new, and it is said again
        self.assertIn("Nothing new for the wiki.\nSomebody changed the wiki itself", again)
        self.say(**{"Home": HOME.replace("The miller sleeps.", "The miller sings.").replace("It turns.", "It turns at night."), "My-notes": "mine", "Update-0003": "three"})
        self.assertEqual(self.publish(), "The wiki is up to date: update 3, 1 files changed.")  # it stands in the docs now
        self.assertEqual(self.publish(), "The wiki is as the docs are.")

    def test_where_both_say_something_else_the_docs_count_and_it_is_said(self):
        self.say(Old="old\n")
        self.publish()
        self.by_hand("Better words", Home=HOME.replace("It turns.", "It turns fast."), Old="old, and mine\n")
        self.say(**{"Home": HOME.replace("It turns.", "It turns slowly."), "Update-0002": "two"})
        (self.docs / "Old.txt").unlink()
        said = self.publish()
        self.assertRegex(said, r"only in the history of the page: Home, Old\. Put it into the docs")
        self.assertIn("It turns slowly.", self.there("Home"))
        self.assertIn("It turns fast.", self.run_("log", "-p", "--all", "--format=%s", folder=self.base / "it.wiki.git"))
        self.assertNotIn("Old.md", self.run_("ls-tree", "--name-only", "HEAD", folder=self.base / "it.wiki.git").split())

    def test_pictures_that_the_docs_no_longer_have_go(self):
        self.publish()
        copy = self.base / "copy"
        self.run_("-c", "core.autocrlf=false", "clone", "-q", (self.base / "it.wiki.git").as_uri(), str(copy), folder=self.base)
        self.known("copy", "Smith")
        (copy / "images").mkdir()
        (copy / "images" / "old.jpg").write_bytes(b"\xff\xd8old")
        self.run_("add", "-A", folder=copy)
        self.run_("commit", "-q", "-m", "Up to update 1", folder=copy)
        self.run_("push", "-q", "origin", "HEAD", folder=copy)
        self.assertEqual(self.publish(), "The wiki is up to date: update 1, 1 files changed.")
        self.assertEqual(self.run_("ls-tree", "-r", "--name-only", "HEAD", folder=self.base / "it.wiki.git").split(), ["Home.md", "Update-0001.md"])


    def test_a_job_on_github_follows_main_and_nothing_else(self):
        """After a merge with the button on GitHub nobody's own harness is there, and the wiki stayed behind"""
        project = self.base / "project"
        shutil.copytree(self.docs, project / "docs")
        self.run_("add", "-A", folder=project)
        self.run_("commit", "-q", "-m", "main", folder=project)
        main, before = self.run_("rev-parse", "HEAD", folder=project), dict(os.environ)
        out = io.StringIO()
        with mock.patch.object(wiki, "ROOT", project), mock.patch.object(wiki, "write", out.write), mock.patch.dict(os.environ, GITHUB_TOKEN="secret-word"), contextlib.redirect_stdout(out):
            os.environ["LOOKED_AT"] = "0" * 40
            self.assertFalse(wiki.follow())  # main has gone on: what it says now was not looked at yet
            self.assertEqual(self.run_("log", "--format=%an", folder=self.base / "it.wiki.git"), "Reader")
            os.environ["LOOKED_AT"] = main
            for _ in range(2):
                self.assertFalse(wiki.follow())
            git, says = wiki.git, []
            with mock.patch.object(wiki, "git", lambda *args, **more: says.append((git("config", "user.email"), git("config", "--default", "", "--get", "http.https://github.com/.extraheader"))) or git(*args, **more)):
                wiki.follow()
            with mock.patch.object(wiki, "publish", lambda *_: "The wiki was not published: no"):
                self.assertTrue(wiki.follow())
        self.assertEqual({key: value for key, value in os.environ.items() if key.startswith("GIT_CONFIG")}, {key: value for key, value in before.items() if key.startswith("GIT_CONFIG")})
        self.assertEqual(self.run_("log", "-2", "--format=%an|%ae|%s", folder=self.base / "it.wiki.git").splitlines(), ["|".join([*wiki.BOT, "Update 1"]), "Reader|1+reader@users.noreply.github.com|first"])
        self.assertEqual({mail for mail, _ in says[1:]}, {wiki.BOT[1]})
        self.assertTrue(all(header.startswith("AUTHORIZATION: basic ") for _, header in says[1:]))
        self.assertIn("main has gone on", said := out.getvalue())
        self.assertIn("## The wiki is up to date: update 1, 2 files changed.", said)
        self.assertIn("The wiki is as the docs are.", said)
        self.assertNotIn("secret-word", said + "".join(path.read_text("utf-8", "replace") for path in self.base.rglob("config")))


class Online(unittest.TestCase):
    def test_only_what_the_front_page_shows_is_called_online(self):
        """A push is not yet a page. Somebody was told that something is there, and it was not"""
        asked, page = [], ["<a href='/smith/mill/wiki/Update-0002'>two</a>"]

        def opened(request, timeout):
            asked.append(request.full_url)
            if isinstance(page[0], Exception):
                raise page[0]
            return contextlib.closing(io.BytesIO(page[0].encode()))
        with mock.patch.object(wiki.urllib.request, "urlopen", opened), mock.patch.object(wiki.time, "sleep"):
            self.assertEqual(wiki.shown("https://github.com/smith/mill.git", 2), " It is online: https://github.com/smith/mill/wiki shows update 2.")
            self.assertEqual(asked, ["https://github.com/smith/mill/wiki"])
            for page[0] in (page[0], OSError("no net")):
                said = wiki.shown("https://github.com/smith/mill", 3, seconds=0)
                self.assertRegex(said, r"doesn't show update 3 yet\. Look there before you tell anybody that it is online\.")
        self.assertEqual(wiki.shown("C:/somewhere/it.git", 3), "")


class Compared(unittest.TestCase):
    def test_what_is_different_is_named_with_the_file_to_change(self):
        docs = {"Home.md": b"# Home\nIt turns.\n", "Update-0002.md": b"two", "images/mill.jpg": b"new", "Stay.md": b"same\n"}
        there = {**docs, "Home.md": b"# Home\nIt sings.\n", "images/mill.jpg": b"old", "Mine.md": b"mine"}
        self.assertEqual(wiki.compared(docs, dict(docs)), [])
        apart = wiki.compared(there, docs)
        self.assertEqual([one[:2] for one in apart], [("Home.md", "says something else"), ("Mine.md", "is only in the wiki. The docs know nothing of it"), ("images/mill.jpg", "is another picture")])
        self.assertEqual([line for line in apart[0].lines[2:] if line[0] in "+-"], ["-It turns.", "+It sings."])
        page = wiki.report(apart, there, docs, {"Home": "docs/home.py"}, ["lamps"], 4)
        for part in ("## 3 files of the wiki are not as the docs make them", "| Newest update | 2 | 2 |", "| Pages | 4 | 3 |", "Somebody changed the wiki itself.", "- **Home** says something else. It is made from `docs/home.py`",
                     "  +It sings.", "**3 of 4** guides and tools are explained on a page of their own"):
            self.assertIn(part, page)
        self.assertIn("## The wiki says what the docs say", wiki.report([], docs, docs, {}, [], 4))
        behind = wiki.report(wiki.compared({"Home.md": b"x"}, docs), {"Home.md": b"x"}, docs, {}, [], 4)
        self.assertIn("The wiki is behind: the harness publishes it", behind)
        self.assertNotIn("Somebody changed", behind)

    def test_a_folder_is_read_without_git_and_with_the_same_ends_of_lines(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, said in {"Home.md": b"a\r\nb\r\n", "images/a.svg": b"<svg>\r\n</svg>", "images/b.jpg": b"\r\n", ".git/config": b"x"}.items():
            (folder / name).parent.mkdir(exist_ok=True)
            (folder / name).write_bytes(said)
        self.assertEqual(wiki.files(folder), {"Home.md": b"a\nb\n", "images/a.svg": b"<svg>\n</svg>", "images/b.jpg": b"\r\n"})

    def test_it_ends_red_and_writes_its_page(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / "wiki").mkdir()
        (folder / "wiki" / "Home.md").write_text("another\n", "utf-8")

        def made(source, out, says="mine\n"):
            Path(out).mkdir()
            (Path(out) / "Home.md").write_text(says, "utf-8")
            return ""
        maker = mock.Mock(**{"written_in.return_value": {"Home": wiki.ROOT / "docs" / "front.py"}, "study.owed.return_value": [], "study.topics.return_value": ["mill"], "study.tools.return_value": []})
        with mock.patch.dict(sys.modules, make_wiki=maker), mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(folder / "page.md")}), contextlib.redirect_stdout(io.StringIO()) as said:
            with mock.patch.object(wiki, "made", made):
                self.assertTrue(wiki.compare(folder / "wiki"))
            self.assertIn("It is made from `docs/front.py`", (folder / "page.md").read_text("utf-8"))
            with mock.patch.object(wiki, "made", lambda source, out: made(source, out, "another\n")):
                self.assertFalse(wiki.compare(folder / "wiki"))
            with mock.patch.object(wiki, "made", return_value="broken link: x"):
                self.assertTrue(wiki.compare(folder / "wiki"))
        self.assertIn("The pages can't be made: broken link: x", said.getvalue())


if __name__ == "__main__":
    unittest.main()
