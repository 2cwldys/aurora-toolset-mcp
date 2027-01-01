"""Tests of nasher projects: what a wish means, what each call says itself whatever a file in the folder says, and that nothing outside of the project is touched. nasher is pretended. What our calls say is
held against its own manual and its own program text in submodules/, so an update that changes a word shows here"""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import allowed  # noqa: E402
import paper  # noqa: E402
import project  # noqa: E402
import reference  # noqa: E402
import test_panels  # noqa: E402
import textform  # noqa: E402
from shelf import bench  # noqa: E402

CONFIG = """[package]
  [package.sources]
  include = "src/**/*.{nss,json}"

  [package.rules]
  "*" = "src"

[target]
name = "default"
file = "inn.mod"

[target]
name = "Rules"
file = "$target.hak"
group = "haks"
"""


class Pretended:
    """tools/extra_nim.py without a program: it keeps what it was asked, and writes what a pack writes"""
    title = "Nim"

    def __init__(self, home, code=0, says="Success", writes=()):
        self.home, self.code, self.says, self.writes, self.calls, self.old = Path(home), code, says, writes, [], []

    def installed(self):
        return True

    def unfit(self):
        return ""

    def stale(self):
        return self.old

    def programs(self):
        return ["nasher", "nwn_gff", "nwn_erf"]

    def version(self):
        return "2.4.4"

    def ask(self, program, *words, folder=None, timeout=600, more=None):
        self.calls.append([program, *words])
        for name in self.writes:
            (Path(folder) / name).parent.mkdir(parents=True, exist_ok=True)
            (Path(folder) / name).write_text("new", "utf-8")
        return SimpleNamespace(returncode=self.code, stdout=self.says, stderr="")


def world():
    """For the result that is kept"""
    return test_panels.game()


class Projects(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.there = self.folder / "git" / "inn"
        self.enterContext(mock.patch.object(allowed, "WORKSPACE", self.folder))
        self.enterContext(mock.patch.object(allowed, "may", lambda path, write=False: allowed.inside(allowed.real(path), allowed.real(self.there))))
        self.enterContext(mock.patch.object(project, "around", dict))
        self.nim = Pretended(self.folder / "nim")
        self.enterContext(mock.patch.object(project.NIM, "extra", self.nim))
        self.enterContext(mock.patch.object(project.NIM, "download", None))
        (self.there / "src").mkdir(parents=True)
        (self.there / "nasher.cfg").write_text(CONFIG, "utf-8")
        (self.there / "src" / "old.nss").write_text("void main() {}", "utf-8")

    def asked(self, what):
        return project.answer(what, "inn", bench)

    def test_plain_words_become_a_command_of_nasher(self):
        for said, command, target in (("targets", "list", []), ("compile", "compile", []), ("pack", "pack", []), ("please build the module", "pack", []), ("pack haks", "pack", ["haks"]), ("pack rules", "pack", ["Rules"]),
                                      ("pack all targets", "pack", ["all"]), ("install it", "install", []), ("unpack", "unpack", [])):
            with self.subTest(said):
                self.nim.calls.clear()
                self.asked(said)
                (program, first, *words), = self.nim.calls
                self.assertEqual((program, first, [word for word in words if not word.startswith("--")]), ("nasher", command, target))

    def test_no_file_in_the_folder_says_which_program_runs(self):
        """.nasher/user.cfg of a folder that somebody else made could name any program as the compiler"""
        self.asked("pack")
        words = self.nim.calls[0]
        for key, name in project.BY_HAND.items():
            self.assertIn(f"--{key}:{self.nim.home / 'bin' / name}.exe", words)
        self.assertIn("--branch:", words)
        self.assertIn("--removeDeleted:false", words)
        self.assertIn("--useModuleFolder:false", words)  # with it, install empties the folder modules/NAME of the user first

    def test_the_game_s_folder_keeps_its_file_until_somebody_says_over(self):
        for said, word in (("install", "never"), ("install over it", "always")):
            self.nim.calls.clear()
            self.asked(said)
            self.assertIn(f"--overwriteInstalledFile:{word}", self.nim.calls[0])

    def test_it_starts_no_game_and_no_server(self):
        for said in ("play", "nasher serve", "test"):
            with self.subTest(said), self.assertRaisesRegex(ValueError, "Nothing was started"):
                self.asked(said)
        self.assertEqual(self.nim.calls, [])

    def test_a_project_that_leads_outside_is_not_run(self):
        for line in ('include = "../other/*.nss"', 'include = "C:/Windows/*.ini"', 'file = "../../modules/inn.mod"', '"*" = "../elsewhere"', 'include = "${HOME_OF_IT}/a.nss"'):
            with self.subTest(line), self.assertRaisesRegex(allowed.NotAllowed, "outside of the project"):
                (self.there / "nasher.cfg").write_text(CONFIG + line + "\n", "utf-8")
                self.asked("pack")
        self.assertEqual(self.nim.calls, [])

    def test_what_has_become_new_is_seen_and_not_believed(self):
        self.nim.writes = ("inn.mod", "src/old.nss", "unknown/odd.res", ".nasher/cache/x")
        said = self.asked("pack")
        self.assertRegex(said, r"New in the folder: 2 \(inn\.mod, unknown/odd\.res\)")
        self.assertRegex(said, r"no rule in nasher\.cfg says where they belong: unknown/odd\.res")
        self.nim.writes = ()
        self.assertIn("Nothing in the folder is different", self.asked("pack"))

    def test_what_an_unpack_writes_over_is_kept(self):
        """After a pack nasher takes what somebody changed in the folder for handed on, and theirs takes its place"""
        mine = self.there / "src" / "mine.utc.json"
        mine.write_text('{"Tag": "MY_BRAM"}', "utf-8")
        self.nim.writes = ("src/mine.utc.json", "src/new.nss")
        said = self.asked("unpack")
        kept, = (self.there / ".nasher" / "replaced").rglob("*.json")
        self.assertEqual(kept.read_text("utf-8"), '{"Tag": "MY_BRAM"}')
        self.assertEqual(kept.relative_to(self.there / ".nasher" / "replaced").parts[1:], ("src", "mine.utc.json"))
        self.assertRegex(said, r"How this file was before lies in .*replaced.*\nNew in the folder: 1 \(src/new\.nss\)\nChanged in the folder: 1 \(src/mine\.utc\.json\)")
        mine.write_text("old", "utf-8")  # as long as what is written over it, and within the same tick of the clock
        then, ask = mine.stat(), self.nim.ask

        def quick(*words, **more):
            done = ask(*words, **more)
            os.utime(mine, ns=(then.st_atime_ns, then.st_mtime_ns))
            return done
        with mock.patch.object(self.nim, "ask", quick):
            self.assertIn("Changed in the folder: 1 (src/mine.utc.json)", self.asked("unpack"))
        again = self.asked("unpack")  # written anew, and nothing in it is different
        self.assertNotIn("before lies in", again)
        self.assertIn("Nothing in the folder is different", again)

    def test_a_file_in_the_game_s_folder_stays_and_that_is_said(self):
        self.nim.says = "Prompt: inn.mod already exists. Overwrite? ->\n... [forced no]"
        self.assertRegex(self.asked("install"), r"already exists\. Overwrite\? -> \[forced no\]\n.*stayed as it is.*over it")
        self.assertNotIn("stayed as it is", self.asked("install over it"))

    def test_a_path_that_nasher_has_broken_is_whole_again(self):
        """It breaks its lines after 65 letters, also in the middle of a path"""
        path = "C:/a folder with a name/" + "long" * 30 + "/inn.mod"
        words = f"Installing inn.mod into {path}"
        first, rest = "inn.mod into " + path[:52], path[52:]
        said = "\n".join([f"Installing {first}", *(f"... {rest[at:at + 65]}" for at in range(0, len(rest), 65)), "Warning: two scripts do", "... not have matching .ncs:", "... zz_lever.nss"])
        self.assertEqual(project.in_whole_lines(said), f"{words}\nWarning: two scripts do not have matching .ncs: zz_lever.nss")

    def test_a_fault_of_nasher_is_a_fault_here(self):
        self.nim.code, self.nim.says = 1, "\x1b[31mError:\x1b[0m old.nss(1): no main"
        with self.assertRaisesRegex(ValueError, r"stopped with a fault:\nError: old\.nss\(1\)"):
            self.asked("compile")

    def test_an_unknown_target_is_named_with_those_there_are(self):
        with self.assertRaisesRegex(ValueError, r"no target 'dragons' .* default, Rules"):
            self.asked("pack dragons")
        with self.assertRaisesRegex(ValueError, "no nasher project"):
            project.answer("pack", "elsewhere", bench)
        with self.assertRaisesRegex(ValueError, "What shall nasher do"):
            self.asked("make me happy")

    def test_a_target_is_added_and_the_rest_stays(self):
        said = self.asked("add a target scripts: scripts.hak from src/**/*.{nss,ncs}, src/more and extra/*")
        self.assertRegex(said, "The target scripts is in")
        text = (self.there / "nasher.cfg").read_text("utf-8")
        self.assertTrue(text.startswith(CONFIG.rstrip()))
        self.assertEqual(re.findall(r'include = "(.+)"', text)[1:], ["src/**/*.{nss,ncs}", "src/more/**", "extra/*"])
        self.assertEqual([name for name, _ in project.targets(text)], ["default", "Rules", "scripts"])
        for wrong, why in (("add a target scripts: b.hak from src/*", "already"), ("add a target b: b.hak from ../src/*", "outside")):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, why):
                self.asked(wrong)
        self.assertEqual(self.nim.calls, [])

    def test_what_goes_into_a_hak_is_not_in_the_module_as_well(self):
        """The module takes all of src. Left out below [package.sources] it would be missing in the hak, too, for each target inherits that"""
        self.assertNotIn("exclude", self.asked("add a target one: one.hak from src/one"))
        (self.there / "nasher.cfg").write_text(CONFIG.replace("src/**/*.{nss,json}", "src/**/*"), "utf-8")
        said = self.asked("add a target two: two.hak from src/two")
        self.assertRegex(said, r'The target default takes all of src.*below the file = line of default.*\n  \[target\.sources\]\n  exclude = "src/two/\*\*"')
        self.assertNotIn("exclude", self.asked("add a target three: three.hak from haks/three"))

    def test_a_program_of_neverwinter_nim_gets_its_own_words_and_no_foreign_path(self):
        self.asked('nwn_gff -i "src/old area.are" -k json')
        self.assertEqual(self.nim.calls, [["nwn_gff", "-i", "src/old area.are", "-k", "json"]])
        for wrong, fault in (("nwn_gff -i ../../secret.txt", allowed.NotAllowed), ("nwn_gff -o=C:/Windows/x.are", allowed.NotAllowed), ("nwn_dragon -i x", ValueError)):
            with self.subTest(wrong), self.assertRaises(fault):
                self.asked(wrong)
        self.assertEqual(len(self.nim.calls), 1)

    def test_after_an_update_of_the_submodule_it_is_built_anew_first(self):
        self.nim.old = ["nasher"]
        with mock.patch.object(project.fetching, "Download", return_value=SimpleNamespace(over=False, told=lambda: "being built on this computer")), mock.patch.object(project.fetching, "WAITS", 0):
            self.assertIn("Nim is being built on this computer. That goes on by itself", self.asked("pack"))
        self.assertEqual(self.nim.calls, [])


class Made(unittest.TestCase):
    def test_the_open_module_becomes_a_project_without_nasher(self):
        with paper.opened(test_panels.game()):
            for tool, given in test_panels.MADE[:1]:
                test_panels.called(tool, **given)
            with mock.patch.object(project.NIM, "extra", None):
                said = project.answer("make a nasher project of my module", "", bench)
            self.assertIn('one target, "default"', said)
            there = next((allowed.WORKSPACE / "git").glob("*/nasher.cfg"))
            self.assertEqual([name for name, _ in project.targets(there.read_text("utf-8"))], ["default"])
            self.assertNotRegex(there.read_text("utf-8"), r"author|@")  # nasher itself would write the name and the address from git into it
            self.assertEqual(project.outside_of(there.parent), [])
            for path in there.parent.rglob("*.json"):  # from the first day in the way of nasher, or its first unpack would show every line as a new one
                self.assertRegex(path.read_text("utf-8"), textform.NASHERS)


@unittest.skipUnless((reference.HOME / "nasher" / "README.md").is_file(), "the submodule nasher isn't fetched")
class TheRealOne(unittest.TestCase):
    """What our calls rely on, in its own text"""
    def test_each_word_that_our_calls_say_is_one_of_its_own(self):
        text = "\n".join(path.read_text("utf-8") for path in (reference.HOME / "nasher" / "src").rglob("*.nim"))
        with mock.patch.object(project.NIM, "extra", Pretended("x")):
            words = {word for command in ("pack", "install", "unpack") for word in project.safe(Path("."), command, False)}
        for name in sorted(re.match(r"--([\w-]+)", word)[1] for word in words):
            with self.subTest(name):
                self.assertRegex(text, rf'(?i)"{name.replace("-", "-?")}"|--{name}\b')
        manual = (reference.HOME / "nasher" / "README.md").read_text("utf-8")
        for command in ("list", "compile", "convert", "pack", "install", "unpack"):
            self.assertRegex(manual, rf"nasher {command} \[options\]")
        self.assertRegex(manual, r"nasher \(serve\|play\|test\)")  # another one that starts something would be named there


if __name__ == "__main__":
    unittest.main()
