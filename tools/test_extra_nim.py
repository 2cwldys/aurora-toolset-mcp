"""Tests of Nim, which builds nasher and the programs of neverwinter.nim: nothing is downloaded, and a small Python program stands for the compiler. What is built comes out of made-up submodules"""
import json
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras  # first: it knows where the others lie
import extra_nim
import outside
import turns


def written(path, text=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")
    return path


class Nimmed(unittest.TestCase):
    """A Nim of its own in an empty folder, and two small submodules"""
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="nim_"))).resolve()
        self.nim = extra_nim.Nim()
        self.nim.home, self.subs = self.folder / "home", self.folder / "submodules"
        self.enterContext(mock.patch.object(extra_nim, "SUBMODULES", self.subs))
        self.enterContext(mock.patch.object(outside, "here", lambda: False))
        self.enterContext(mock.patch.object(turns, "run", self.run_instead))
        self.enterContext(mock.patch.object(extras, "asked", lambda url: [{"name": "nwnt", "url": "https://example.org/nwnt"}]))
        written(self.subs / "nasher" / "nasher.nimble", 'bin = @["nasher"]\nrequires "nim >= 2.0.0"\nrequires "blarg >= 0.1.0", "neverwinter >= 2.3.0"\nrequires "nwnt >= 1.4.0"\nrequires "glob#ab6087b"\n')
        written(self.subs / "nasher" / "src" / "nasher.nim", "one")
        written(self.subs / "neverwinter.nim" / "neverwinter.nimble", 'bin = @[\n  "nwn_erf",\n  "nwn_gff",\n  "nwn_script_comp",\n  "nwn_tlk"\n]\nrequires "nim >= 2.0.0"\nrequires "docopt >= 0.7.1"\n')
        for name in ("nwn_erf", "nwn_gff", "nwn_script_comp", "nwn_tlk"):
            written(self.subs / "neverwinter.nim" / f"{name}.nim", name)
        for one in ("program/nim-1/bin/nim.exe", "program/nim-1/bin/nimble.exe", "compiler/mingw64/bin/gcc.exe", "packages/pkgs2/docopt-0.7.1-ab/docopt.nim"):
            written(self.nim.home / one)
        self.ran, self.around, self.breaks = [], {}, ""

    def run_instead(self, command, who, timeout=0, folder=None, kind="", around=None, **more):
        self.ran.append(command)
        self.around = around
        name = Path(command[0]).stem
        if name == "nim" and "c" in command:
            if self.breaks:
                return SimpleNamespace(returncode=1, stdout="", stderr=self.breaks)
            written(Path(next(word for word in command if word.startswith("--out:"))[6:]), Path(command[-1]).name)
        if "ls-remote" in command:
            return SimpleNamespace(returncode=0, stdout="a\trefs/tags/1.4.0\nb\trefs/tags/1.10.2\nc\trefs/tags/2.0-beta\nd\trefs/tags/1.3.9\n", stderr="")
        return SimpleNamespace(returncode=0, stdout="Nim Compiler Version 2.4.4", stderr="")

    def builds(self):
        return [Path(command[-1]).stem for command in self.ran if "c" in command]


class Building(Nimmed):
    def test_what_is_there_is_not_built_twice_and_an_update_builds_it_anew(self):
        self.nim.built("nasher", "nwn_gff")
        self.assertEqual(self.builds(), ["nasher", "nwn_gff"])
        self.nim.built("nasher", "nwn_gff")
        self.assertEqual(len(self.builds()), 2)
        self.assertEqual(self.nim.stale(), ["nwn_script_comp", "nwn_erf", "nwn_tlk"])
        written(self.subs / "nasher" / "src" / "nasher.nim", "two")  # as an update from Dependabot
        self.assertIn("nasher", self.nim.stale())
        self.nim.built("nasher", "nwn_gff")
        self.assertEqual(self.builds(), ["nasher", "nwn_gff", "nasher"])

    def test_nothing_is_written_into_a_submodule(self):
        before = sorted(path.relative_to(self.subs) for path in self.subs.rglob("*"))
        self.nim.built(*extra_nim.FIRST)
        self.assertEqual(sorted(path.relative_to(self.subs) for path in self.subs.rglob("*")), before)
        for command in self.ran:
            self.assertNotIn(str(self.subs), " ".join(command))
        self.assertFalse((self.nim.home / "work").exists())

    def test_the_packages_are_asked_for_in_the_words_of_nimble(self):
        """"blarg >= 0.1.0" was two packages for its command line, and nwnt brought a second neverwinter.nim from the internet with all of its programs"""
        self.nim.built("nasher")
        asked = next(command for command in self.ran if "install" in command)
        self.assertEqual(asked[asked.index("--noColor") + 1:], ["blarg@>= 0.1.0", "docopt@>= 0.7.1", "glob@#ab6087b"])
        self.assertNotIn("--noSSLCheck", asked)
        clone = next(command for command in self.ran if "clone" in command)
        self.assertEqual(clone[clone.index("--branch") + 1], "1.10.2")  # the newest by number, and no trial of its makers

    def test_each_package_is_named_by_its_path(self):
        """The settings of neverwinter.nim turn the search for packages off: "cannot open file: taskpools", though it lay there"""
        self.nim.built("nwn_script_comp")
        words = next(command for command in self.ran if "c" in command)
        self.assertIn(f"--path:{self.nim.home / 'packages' / 'pkgs2' / 'docopt-0.7.1-ab'}", words)

    def test_a_build_that_stops_says_where_and_leaves_the_old_program(self):
        self.nim.built("nasher")
        written(self.subs / "nasher" / "src" / "nasher.nim", "broken")
        self.breaks = "nasher.nim(3, 8) Error: undeclared"
        with self.assertRaisesRegex(extras.Problem, r"building nasher:\nnasher\.nim\(3, 8\)"):
            self.nim.built("nasher")
        self.assertTrue((self.nim.home / "bin" / "nasher.exe").is_file())
        with self.assertRaisesRegex(extras.Problem, "has dragon"):
            self.nim.built("dragon")


    def test_the_number_of_a_source_is_the_same_in_each_program(self):
        """A set has another order in each program that is started. So nasher was built anew for nothing, every second time"""
        class Placed(type(self.subs)):
            """A folder whose place in a set is known"""
            at = 0

            def __hash__(self):
                return self.at

        numbers = set()
        for first, second in ((0, 1), (1, 0)):
            nasher, other = Placed(self.subs / "nasher"), Placed(self.subs / "neverwinter.nim")
            nasher.at, other.at = first, second
            self.assertEqual([*{nasher, other}][first], nasher)
            with mock.patch.object(self.nim, "source", {"nasher": nasher, "nwn_gff": other}.get):
                numbers.add(self.nim.stand("nasher"))
        self.assertEqual(len(numbers), 1)

    def test_two_at_once_build_it_once(self):
        """Both would write into the same folder"""
        busy, most, real = [], [], self.run_instead

        def slow(command, who, **more):
            building = Path(command[0]).stem == "nim" and "c" in command
            if building:
                busy.append(1)
                most.append(len(busy))
                time.sleep(0.3)
                busy.pop()
            return real(command, who, **more)
        with mock.patch.object(turns, "run", slow), ThreadPoolExecutor(2) as two:
            both = list(two.map(lambda nim: nim.built("nasher"), (self.nim, self.another())))
        self.assertEqual(both[0], both[1])
        self.assertEqual((self.builds(), max(most)), (["nasher"], 1))

    def another(self):
        nim = extra_nim.Nim()
        nim.home = self.nim.home
        return nim

    def test_whoever_waits_too_long_for_another_one_hears_it(self):
        with self.another().alone(), mock.patch.object(extra_nim, "PATIENCE", 0.1), self.assertRaisesRegex(extras.Problem, "Another agent has been building"):
            self.nim.built("nasher")
        self.assertEqual(self.builds(), [])


class Around(Nimmed):
    def test_the_user_s_own_settings_and_packages_stay_out(self):
        """The user may have a Nim and a nasher of their own"""
        self.nim.ask("nwn_gff", "--version")
        for name in ("NIMBLE_DIR", "APPDATA", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
            self.assertTrue(Path(self.around[name]).is_relative_to(self.nim.home), name)
        self.assertEqual(self.ran[-1][1:], ["--version"])

    def test_on_linux_it_says_where_nim_comes_from(self):
        with mock.patch.object(outside, "here", lambda: True):
            self.assertRegex(self.nim.unfit(), "choosenim")

    def test_it_is_there_only_with_the_programs(self):
        self.assertFalse(self.nim.installed())
        self.nim.built(*extra_nim.FIRST)
        self.assertTrue(self.nim.installed())


@unittest.skipUnless(next((Path(__file__).resolve().parent.parent / "submodules" / "nasher").glob("*.nimble"), None) and next((Path(__file__).resolve().parent.parent / "submodules" / "neverwinter.nim").glob("*.nimble"), None),
                     "the submodules aren't fetched")
class TheRealOnes(unittest.TestCase):
    def test_their_own_lists_name_what_is_built_first(self):
        self.assertLessEqual({*extra_nim.FIRST}, {*extra_nim.here.programs()})
        for name in extra_nim.FIRST:
            home = extra_nim.here.source(name)
            self.assertTrue((home / f"{name}.nim").is_file() or (home / "src" / f"{name}.nim").is_file(), name)
        self.assertIn('requires "nwnt', next(extra_nim.here.source("nasher").glob("*.nimble")).read_text("utf-8"))  # else AS_IT_IS has nothing to do any more


if __name__ == "__main__":
    unittest.main()
