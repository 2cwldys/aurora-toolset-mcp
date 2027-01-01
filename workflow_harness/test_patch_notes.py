"""Tests of the patch note harness: a made-up history, and once a real one, if there is git"""
import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "patchnotes"))
import notes  # noqa: E402

CODE, LAST = "aurora_mcp/jobs.py", "patchnotes/0060-workflow-error-harness.md"


def commit(id, parents, message, *files, added=()):
    return notes.Commit(id, tuple(parents.split()), message, (*files, *added), tuple(added))


def note(*titles, more=""):
    return f"# Update 61: X\n{more}\n{notes.COMMITS}\n\n" + "\n".join(f"- {title}" for title in titles) + "\n"


# newest first: a branch that is older than update 60 was merged after it
OLD, BASE = commit("a1", "", "The start", CODE), commit("b2", "a1", "Note 60", added=[LAST])
SOUNDS = commit("c3", "a1", "Sounds are a library", "aurora_mcp/libraries/sounds/library.py", CODE)
SPELLS = commit("d4", "c3", "Spells <of> your own\n\nLong story", "aurora_mcp/libraries/rules/spells.py")
QUIET = commit("e5", "d4", "A comment\n\nPatch-Notes: skip only a comment", CODE)
MERGED = [commit("f6", "b2 e5", "Merge the branch"), QUIET, SPELLS, SOUNDS, BASE, OLD]


class Tests(unittest.TestCase):
    def wrong(self, texts, commits=MERGED):
        return "\n".join(notes.ledger(commits, texts)[2])

    def test_what_needs_a_note(self):
        self.assertEqual(notes.unexplained([CODE, "docs/USING.md"], "Faster"), [CODE])
        self.assertEqual(notes.unexplained([CODE, LAST], "Faster"), [])
        self.assertEqual(notes.unexplained([CODE], "Faster\n\nPatch-Notes: skip only a comment"), [])
        self.assertEqual(notes.unexplained(["aurora_mcp/test_harness.py", "README.md", "workflow_harness/test_patch_notes.py", "nwntilemaker/tools/test/a.test.js"], "Tests"), [])
        tools = ["submodules/baku", "limits.ini", "workflow_harness/harness.py", "patchnotes/notes.py", ".githooks/pre-push", ".github/workflows/checks.yml"]
        self.assertEqual(notes.unexplained(tools, "Newer"), tools)

    def test_the_newest_state_of_another_project_needs_none(self):
        """GitHub's dependabot moves it by itself, and can write no note"""
        for title in ("Bump submodules/moonglow-toolset from `3b21e74` to `acb1bee`", "build(deps): bump submodules/moonglow-toolset from `3b21e74` to `acb1bee`"):
            said = f"{title}\n\nBumps [submodules/moonglow-toolset](https://github.com/x/y) from `3b21e74` to `acb1bee`.\n"
            self.assertEqual(notes.unexplained(["submodules/moonglow-toolset"], said), [])
            self.assertEqual(notes.unexplained(["submodules/moonglow-toolset", CODE], said), ["submodules/moonglow-toolset", CODE])
            # GitHub tries a pull request as a merge, and merges it that way: then another message comes first
            for first in ("Merge d84203e into 29ffc3c", "Merge pull request #2 from x/dependabot/submodules/y"):
                self.assertEqual(notes.unexplained(["submodules/moonglow-toolset"], f"{first}\n\n{said}"), [])
                self.assertEqual(notes.unexplained(["submodules/moonglow-toolset", CODE], f"{first}\n\n{said}"), ["submodules/moonglow-toolset", CODE])
            self.assertEqual(notes.unexplained(["submodules/moonglow-toolset"], f"{title} (#2)\n"), [])  # squashed into one commit on GitHub
        self.assertEqual(notes.unexplained(["submodules/nwnx"], "NWNX for another build of the game"), ["submodules/nwnx"])

    def test_the_newest_building_block_of_github_needs_none(self):
        """Each of them was red until somebody wrote a note for dependabot"""
        wiki, signed = ".github/workflows/wiki.yml", "\n\n---\nupdated-dependencies:\n- dependency-name: actions/deploy-pages\n...\n\nSigned-off-by: dependabot[bot] <an address of GitHub>\n"
        for title in ("Bump actions/deploy-pages from 4 to 5", "build(deps): bump github/codeql-action from 3.28.1 to 4.0.0", "Bump actions/deploy-pages from v4 to v5 (#3)"):
            for first in ("", "Merge pull request #3 from x/dependabot/github_actions/y\n\n"):
                with self.subTest(title, first=first):
                    self.assertEqual(notes.unexplained([wiki], first + title + signed), [])
                    self.assertEqual(notes.unexplained([wiki, CODE], first + title + signed), [wiki, CODE])
                    self.assertEqual(notes.unexplained([wiki], first + title), [wiki])  # somebody else wrote it
        self.assertEqual(notes.unexplained([wiki], "The page is published twice" + signed), [wiki])

    def test_nothing_slips_in_with_a_merge(self):
        rows, missing, wrong = notes.ledger(MERGED, {60: "# Update 60: old"})
        self.assertEqual([one.id for one in missing], ["c3", "d4"])
        self.assertIn("No note tells about these commits:\n  c3 Sounds are a library\n  d4 Spells <of> your own", wrong[0])
        self.assertEqual(self.wrong({61: note("Sounds are a library"), 62: note("Spells &lt;of&gt; your own")}), "")

    def test_one_note_for_each_thing(self):
        both = note("Sounds are a library", "Spells &lt;of&gt; your own")
        self.assertIn("Update 61 tells about 2 libraries at once: rules, sounds. Each gets a note of its own", self.wrong({61: both}))
        self.assertEqual(self.wrong({61: "<!-- together: the spells need the sounds -->\n" + both}), "")
        everywhere = commit("g7", "f6", "A new name in all", "aurora_mcp/libraries/sounds/library.py", "aurora_mcp/libraries/rules/library.py")
        self.assertEqual(self.wrong({61: note("Sounds are a library", "A new name in all"), 62: note("Spells &lt;of&gt; your own")}, [everywhere, *MERGED]), "")

    def test_a_mended_fault_is_written_down(self):
        note_ = lambda line: f"# Update {notes.WRITTEN}: X\n\n{notes.MENDED}{line}\n\n{notes.COMMITS}\n\n- Sounds are a library\n- Spells &lt;of&gt; your own\n<!-- together: x -->\n"
        self.assertIn(f"Update {notes.WRITTEN} tells of a pitfall, but none of its commits writes one down", self.wrong({notes.WRITTEN: note_("a sound without a name is silent").replace("<!--", "\n<!--")}, [
            commit("f6", "b2 e5", "Merge the branch"), QUIET, SPELLS, commit("c3", "a1", "Sounds are a library", CODE), BASE, OLD]))
        written = [commit("f6", "b2 e5", "Merge the branch"), QUIET, SPELLS, commit("c3", "a1", "Sounds are a library", CODE, "docs/PITFALLS.md"), BASE, OLD]
        self.assertEqual(self.wrong({notes.WRITTEN: note_("a sound without a name is silent")}, written), "")
        self.assertEqual(self.wrong({notes.WRITTEN: note_("none: it is only faster")}), "")
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(notes, "HERE", Path(folder)), mock.patch.object(notes, "WRITTEN", 1), mock.patch.object(notes, "readme", lambda write=False: True):
            text = lambda more: f"# Update 1: X\n\n2026-12-25\n\n{notes.PARTS[0]}\n\na\n\n{notes.PARTS[1]}\n\nb\n\n{more}\n"
            for line, right in (("", False), (notes.MENDED, False), (f"{notes.MENDED}none", False), (f"{notes.MENDED}none: nothing was mended", True), (f"{notes.MENDED}a sound without a name", True)):
                (Path(folder) / "0001-x.md").write_text(text(line), "utf-8")
                self.assertEqual(not any(notes.MENDED in one for one in notes.chain()), right, line)

    def test_what_is_new_is_explained_in_the_wiki(self):
        """Its line "Wiki" says what sort of thing it is and leads to its page, and one of its commits has changed that page"""
        page, leads = "aurora_mcp/study/mill.md", "[The old mill](../aurora_mcp/study/mill.md)"
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / page).parent.mkdir(parents=True)
        (root / page).write_text("<!-- study: journey | M | The old mill | It turns | none | -->\n# The old mill\n", "utf-8")
        self.enterContext(mock.patch.object(notes, "ROOT", root))
        said = lambda line, *files: "\n".join(notes.shown_where(300, f"# Update 300: X\n\n{line}\n", [commit("a1", "", "X", CODE, *files)]))
        self.assertIn("What sort of thing was made? small, feature, system, journey, contribute, lesson, or 'none: ' and why", said(""))
        self.assertIn("What sort of thing was made?", said(f"{notes.EXPLAINED}none"))
        self.assertIn("leads to no study page", said(f"{notes.EXPLAINED}small: the mill"))
        self.assertIn("there is no aurora_mcp/study/cellar.md", said(f"{notes.EXPLAINED}small: [The cellar](../aurora_mcp/study/cellar.md)"))
        self.assertIn(f"none of its commits changes {page}", said(f"{notes.EXPLAINED}small: {leads}"))
        self.assertIn(f"calls it a feature, but {page} is a page of the kind 'journey'", said(f"{notes.EXPLAINED}feature: {leads}", page))
        for right in (f"small: {leads}", f"journey: {leads}", "none: only the checks of this project are faster"):
            self.assertEqual(said(f"{notes.EXPLAINED}{right}", page), "", right)

    def test_the_pitfalls_of_a_file_are_found_before_it_is_changed(self):
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "PITFALLS.md"
            page.write_text("# Pitfalls\n\n## Files\n- **A hak is in use** (`stage.py`, `hakbox.py`): a stage keeps it open.\n  Let go of it before.\n- **Black** (`world.js`): too early.\n", "utf-8")
            with mock.patch.object(notes, "PITFALLS", page):
                self.assertEqual(notes.pitfalls(["aurora_mcp\\hakbox.py", "README.md"]), ["- **A hak is in use** (`stage.py`, `hakbox.py`): a stage keeps it open.\n  Let go of it before."])
                self.assertEqual((len(notes.pitfalls(["previewer/page/world.js", "aurora_mcp/stage.py"])), notes.pitfalls(["README.md"])), (2, []))

    def test_both_books_agree(self):
        right = {61: note("Sounds are a library"), 62: note("Spells &lt;of&gt; your own")}
        self.assertIn("'Sounds are a library' is in the notes 61 and 63", self.wrong({**right, 63: note("Sounds are a library")}))
        self.assertIn("Update 63 names a commit that isn't there: 'Sound is a library'", self.wrong({**right, 63: note("Sound is a library")}))
        self.assertIn("Update 63 names no commit", self.wrong({**right, 63: note()}))
        later = commit("h8", "f6", "Louder\n\nWith its note", CODE, added=["patchnotes/0063-louder.md"])
        self.assertEqual(self.wrong({**right, 63: note()}, [later, *MERGED]), "")  # they came together
        self.assertIn("i9 Louder still", self.wrong({**right, 63: note()}, [commit("i9", "h8", "Louder still", CODE, "patchnotes/0063-louder.md"), later, *MERGED]))
        self.assertIsNone(notes.to_tell([SPELLS, SOUNDS]))  # a copy that doesn't go back that far

    def test_commits_are_chosen_by_a_word_or_number(self):
        there = [SOUNDS, SPELLS]
        self.assertEqual((notes.chosen(there, []), notes.chosen(there, ["D4"]), notes.chosen(there, ["library", "c3"])), (there, [SPELLS], [SOUNDS]))
        with self.assertRaisesRegex(SystemExit, "No commit without a note is called 'boats'"):
            notes.chosen(there, ["boats"])

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_with_real_git(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            root, here = Path(folder), Path(folder) / "patchnotes"
            run = lambda *args: subprocess.run(["git", "-C", folder, "-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=", *args], check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL)

            def save(name, message):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(message, "utf-8")
                run("add", "-A")
                run("commit", "-qm", message)
            run("init", "-q", "-b", "main")
            here.mkdir()
            (here / "README.md").write_text(notes.START, "utf-8")
            save("aurora_mcp/a.py", "The start")
            run("checkout", "-qb", "branch")
            save("aurora_mcp/b.py", "Lamps & candles")
            run("checkout", "-q", "main")
            save("patchnotes/0060-last.md", "# Update 60: Last\n\n2026-12-25\n")
            run("merge", "-q", "--no-edit", "branch")
            with mock.patch.object(notes, "ROOT", root), mock.patch.object(notes, "HERE", here), contextlib.redirect_stdout(io.StringIO()) as said, mock.patch.object(sys, "argv", ["notes.py", "look"]):
                self.assertEqual(notes.main(), 1)
                self.assertRegex(said.getvalue(), r"In no note yet:\n  \w{7} Lamps & candles\n")
                with mock.patch.object(sys, "argv", ["notes.py", "new", "Light at night", "lamps"]):
                    self.assertEqual(notes.main(), 0)
                self.assertTrue((here / "0061-light-at-night.md").read_text("utf-8").endswith("## Commits in it\n\n- Lamps &amp; candles\n"))
                self.assertEqual(notes.look(), [])
                save("docs/more.md", "Patch note 61")
                save("aurora_mcp/b.py", "Brighter lamps")
                with mock.patch.object(sys, "argv", ["notes.py", "add", "61"]):
                    self.assertEqual(notes.main(), 0)
                self.assertTrue((here / "0061-light-at-night.md").read_text("utf-8").endswith("- Lamps &amp; candles\n- Brighter lamps\n"))
                self.assertEqual(notes.look(), [])

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_the_merge_that_github_tries_needs_none(self):
        """check --base on a pull request of dependabot, with what git really answers"""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            root = Path(folder)
            here = root / "patchnotes"
            run = lambda *args: subprocess.run(["git", "-C", folder, "-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=", *args], check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip()

            def moved(to, message):
                run("update-index", "--add", "--cacheinfo", f"160000,{to * 40},submodules/theirs")
                run("commit", "-qm", message)

            def said(base):
                with mock.patch.object(notes, "ROOT", root), mock.patch.object(notes, "HERE", here), contextlib.redirect_stdout(io.StringIO()) as out, mock.patch.object(sys, "argv", ["notes.py", "check", "--base", base]):
                    notes.main()
                return out.getvalue()
            run("init", "-q", "-b", "main")
            here.mkdir()
            (here / "README.md").write_text(notes.START, "utf-8")
            moved("1", "The start")
            start = run("rev-parse", "HEAD")
            run("checkout", "-qb", "theirs")
            moved("2", "Bump submodules/theirs from `111` to `222`")
            run("checkout", "-q", "main")
            run("merge", "-q", "--no-ff", "-m", "Merge 222 into 111", "theirs")
            self.assertNotIn("Code changed without a patch note", said(start))
            (root / "limits.ini").write_text("x", "utf-8")
            run("add", "limits.ini")
            run("commit", "-qm", "Other limits")
            self.assertIn("Code changed without a patch note: limits.ini, submodules/theirs\n", said(start))

    def test_a_branch_that_was_replaced_is_compared_with_the_main_one(self):
        here = {"origin/main": "bd342d2"}

        def git(*args):
            name = args[-1].removesuffix("^{commit}")
            if name not in here:
                raise subprocess.CalledProcessError(1, "git")
            return here[name] + "\n"
        with mock.patch.object(notes, "git", git), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(notes.since("7eddcbb"), "bd342d2")  # GitHub names the commit before, which is gone after a push by force
            here["7eddcbb"] = "7eddcbb"
            self.assertEqual(notes.since("7eddcbb"), "7eddcbb")
            here.clear()
            self.assertEqual([notes.since(base) for base in ("7eddcbb", "0" * 40, "")], [None] * 3)


if __name__ == "__main__":
    unittest.main()
