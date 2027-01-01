"""Tests of what all extras have in common, with a pretend lamp and a pretend GitHub: nothing is downloaded, no window opens. And that each real one names what it fetches, and has its scripts and its words"""
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras  # first: it knows where the others lie
import engine
import turns

HERE = Path(__file__).resolve().parent


def packed(inside=b"a program", name="lamp.exe"):
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr(name, inside)
    return file.getvalue()


class Lamp(extras.Extra):
    """An extra as short as one can be: a program and a file that lies beside it"""
    name, title, about = "lamp", "The lamp", "It shines"

    def __init__(self, home):
        self.pinned = {"about": "A lamp (MIT)", "ready": "Let there be light.", "version": "1.0", "repository": "lamps/lamp"}
        self.home, self.fits, self.game, self.tried, self.broken = home, True, "", [], ()

    def pieces(self, size=""):
        return [extras.Piece("https://github.com/lamps/lamp/releases/download/1.0/", "lamp-1.0.zip", 1000, "aa", "program"),
                extras.Piece("https://lamps.example/bulbs/", f"{size or 'small'}.bulb", 5, "bb", "bulbs")]

    def unfit(self):
        return "" if self.fits else "This needs a socket."

    def busy(self):
        return self.game

    def works(self, folder):
        self.tried.append(folder)
        program = self.home / folder / "lamp.exe"
        if program.read_bytes() in self.broken:
            raise extras.Problem("it stayed dark")
        return 3.0

    def newest(self):
        return extras.newest_release("lamps/lamp", r"lamp-[\d.]+\.zip")

    def used(self, words):
        return f"It shines on {words}"


class Pretended(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="extras_", ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve() / "lamp"
        self.lamp, self.got, self.offers = Lamp(self.home), [], {}
        for what in (mock.patch.object(engine, "download", self.download), mock.patch.object(engine, "room", lambda needed, place: None), mock.patch.object(turns, "game", lambda: "")):
            what.start()
            self.addCleanup(what.stop)

    def download(self, name, size, checksum, site="", home=None, tells=None):
        self.got.append(name)
        path = home / "download" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.offers.get(name) or (packed() if name.endswith(".zip") else b"12345"))
        return path

    def inside(self):
        return sorted(file.name for file in self.home.iterdir())


class Installing(Pretended):
    def test_it_gets_what_is_missing_and_nothing_twice(self):
        self.assertFalse(self.lamp.installed())
        self.lamp.install()
        self.assertEqual((self.got, self.inside(), self.lamp.installed()), (["lamp-1.0.zip", "small.bulb"], ["bulbs", "notes.json", "program"], True))
        self.assertEqual(self.lamp.tried, ["program"])  # it was used once: a fault shows here, and not in the middle of a wish
        (self.home / "bulbs" / "small.bulb").write_bytes(b"123")  # cut off
        self.assertEqual(self.lamp.to_download(), 5)
        self.lamp.install()
        self.assertEqual(self.got[2:], ["small.bulb"])
        self.lamp.install()
        self.assertEqual((len(self.got), len(self.lamp.tried)), (3, 2))
        self.assertGreater(self.lamp.remove(), 0)
        self.assertFalse(self.home.exists())

    def test_a_small_file_is_told_in_a_small_unit(self):
        """A file of 14 MB was "100% of 0.0 GB" """
        self.assertEqual([extras.large(size) for size in (1500, 14.2e6, 379e6, 7.24e9)], ["2 KB", "14 MB", "379 MB", "7.2 GB"])
        with contextlib.redirect_stdout(io.StringIO()) as said:
            engine.bar("onnxruntime.whl", 7.1e6, 14.2e6)
        self.assertEqual(said.getvalue().strip(), "onnxruntime.whl:  50% of 14 MB")

    def test_where_it_is_of_no_use_it_is_not_fetched(self):
        self.lamp.fits = False
        with self.assertRaisesRegex(engine.Problem, "needs a socket"):
            self.lamp.install()
        self.assertEqual(self.got, [])

    def test_beside_a_game_it_is_fetched_and_not_tried(self):
        self.lamp.game = "A game is running"
        self.lamp.install()
        self.assertEqual((self.lamp.installed(), self.lamp.tried), (True, []))

    def test_what_keeps_a_program_from_starting_is_named(self):
        """Windows only says that access is denied, and nobody thinks of the virus scanner"""
        denied = OSError("Access is denied")
        denied.winerror, denied.strerror = 5, "Access is denied"
        with mock.patch.object(turns, "run", side_effect=denied), self.assertRaisesRegex(engine.Problem, r"does not let lamp\.exe start: Access is denied\. Mostly a virus scanner .* allow it if you trust lamps/lamp"):
            self.lamp.started([self.home / "lamp.exe"], "a lamp")
        with mock.patch.object(turns, "run", side_effect=FileNotFoundError("gone")), self.assertRaises(FileNotFoundError):
            self.lamp.started([self.home / "lamp.exe"], "a lamp")


class Asking(Pretended):
    def run_it(self, answer, *given):
        asked, out = [], io.StringIO()
        with mock.patch.object(extras, "names", lambda: ["lamp"]), mock.patch.object(extras, "named", lambda name: self.lamp), contextlib.redirect_stdout(out), \
                mock.patch("builtins.input", lambda question: asked.append(question) or answer):
            return extras.main(["lamp", *given] if given != ("all",) else []), len(asked), out.getvalue()

    def test_nothing_is_fetched_or_deleted_without_a_yes(self):
        code, asked, said = self.run_it("no")
        self.assertEqual((code, asked, self.got), (1, 1, []))
        self.assertRegex(said, r"This downloads A lamp \(MIT\), 1 KB in all from github\.com and lamps\.example, into .*lamp\. While it is in use it looks for a newer program once a week(?s:.*)Nothing was downloaded\.")
        self.assertIn("Let there be light.", self.run_it("yes")[2])
        self.assertTrue(self.lamp.notes()["weekly"])  # that yes counts for the newer ones, too
        self.assertEqual(self.run_it("")[:2], (0, 0))  # it is here already
        self.assertEqual((self.run_it("no", "--remove")[:2], self.home.exists()), ((1, 1), True))
        self.assertEqual((self.run_it("yes", "--remove")[:2], self.home.exists()), ((0, 1), False))
        self.assertEqual(self.run_it("", "--remove")[:2], (0, 0))  # nothing is there, so there is nothing to ask
        self.assertEqual(self.run_it("", "--yes", "--size", "large")[:2], (0, 0))
        self.assertEqual(self.got[-1], "large.bulb")

    def test_one_that_does_not_work_is_not_called_ready(self):
        self.lamp.broken = (b"a program",)
        code, _, said = self.run_it("yes")
        self.assertEqual((code, "it stayed dark" in said, "Ready" in said), (1, True, False))

    def test_it_can_be_tried_and_looked_at(self):
        self.assertIn("It shines on a table", self.run_it("", "--try", "a table")[2])
        self.assertRegex(self.run_it("", "all")[2], r"lamp +It shines\n +not here, 1 KB")
        self.lamp.install()
        self.assertRegex(self.run_it("", "all")[2], r"lamp +It shines\n +here, 1\.0")


class Newer(Pretended):
    """A newer program is tried beside the old one, and only takes its place if it does the same"""
    def offered(self, version, inside):
        data = packed(inside)
        self.offers[f"lamp-{version}.zip"] = data
        said = {"tag_name": version, "assets": [{"name": "lamp-other-system.tar", "size": 1, "digest": "sha256:00"}, {"name": f"lamp-{version}.zip", "size": len(data), "digest": f"sha256:{hashlib.sha256(data).hexdigest()}"}]}
        what = mock.patch("urllib.request.urlopen", lambda *_, **__: io.BytesIO(json.dumps(said).encode()))
        what.start()
        self.addCleanup(what.stop)

    def test_it_changes_over_when_the_newer_one_works(self):
        self.lamp.install()
        self.offered("1.1", b"a newer program")
        said = []
        self.assertIn("The lamp is now 1.1. It was tried beside 1.0", self.lamp.renew(said.append))
        self.assertIn("It is tried first", said[0])
        self.assertEqual(((self.home / "program" / "lamp.exe").read_bytes(), self.lamp.tried[1:], self.inside()), (b"a newer program", ["program", "next"], ["bulbs", "notes.json", "program"]))
        self.assertIn("is up to date: 1.1", self.lamp.renew(said.append))

    def test_one_that_is_no_good_goes_away_and_is_not_tried_again(self):
        self.lamp.install()
        self.offered("1.2", b"a broken program")
        self.lamp.broken = (b"a broken program",)
        self.assertIn("The lamp 1.2 was no good here: it stayed dark. The old one stays", self.lamp.renew(lambda words: None))
        self.assertEqual(((self.home / "program" / "lamp.exe").read_bytes(), self.inside()), (b"a program", ["bulbs", "notes.json", "program"]))
        self.assertIn("is up to date: 1.0", self.lamp.renew(lambda words: self.fail("it was tried again")))

    def test_a_much_slower_one_is_no_good(self):
        self.lamp.install()
        self.offered("1.3", b"a slow program")
        self.lamp.works = lambda folder: {"program": 3.0, "next": 30.0}[folder]
        self.assertIn("was no good here: it took 30 seconds for what takes 3", self.lamp.renew(lambda words: None))

    def test_without_internet_the_old_one_goes_on(self):
        self.lamp.install()
        with mock.patch("urllib.request.urlopen", side_effect=OSError("no network")):
            self.assertIn("The one that is here goes on working", self.lamp.renew())
        self.assertTrue(self.lamp.installed())

    def test_beside_a_game_it_waits(self):
        self.lamp.install()
        self.lamp.game = "A game is running"
        self.assertEqual(self.lamp.renew(), "A game is running")

    def test_it_looks_once_a_week(self):
        self.assertFalse(self.lamp.is_due())  # it isn't here
        self.lamp.install()
        self.assertFalse(self.lamp.is_due())
        self.lamp.noted(looked=time.time() - 8 * 24 * 3600)
        self.assertTrue(self.lamp.is_due())


class Real(unittest.TestCase):
    def test_the_server_can_open_each_of_them_alone(self):
        """It knows nothing of the folder local_agent. The painter looked for a file from there one line too early, so nobody would have been asked about image help"""
        for name in extras.names():
            code = f"import sys; sys.path[:0] = [sys.argv[1]]; import fetching; one = fetching.Fetched({name!r}, 'x'); print(one.it.title); one.costs()"
            with self.subTest(extra=name):
                done = subprocess.run([sys.executable, "-X", "utf8", "-c", code, str(HERE.parent / "aurora_mcp")], cwd=tempfile.gettempdir(), capture_output=True, text=True, encoding="utf-8", timeout=120,
                                      stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                self.assertEqual((done.returncode, done.stdout.strip()), (0, extras.named(name).title), done.stderr[-600:])

    """What stands in this folder"""
    def test_each_names_what_it_fetches(self):
        """Each file has an address that doesn't change, a size and a checksum: nobody can put something else into its place"""
        self.assertEqual(extras.names(), ["actors", "hex", "instruments", "moonglow", "nim", "node", "pictures", "voices"])
        for name in extras.names():
            one = extras.named(name)
            for size in one.pinned.get("sizes", [""]):
                for piece in one.pieces(size):
                    self.assertRegex(piece.site, r"^https://(?:download-r2\.pytorch\.org/whl/cu\d+/|nodejs\.org/dist/v[\d.]+/|nim-lang\.org/download/|raw\.githubusercontent\.com/[\w.-]+/[\w.-]+/[0-9a-f]{40}/(?:[\w.-]+/)*|github\.com/[\w.-]+/[\w.-]+/releases/download/[\w.-]+/|huggingface\.co/[\w.-]+/[\w.-]+/resolve/[0-9a-f]{40}/(?:[\w.-]+/)*|files\.pythonhosted\.org/packages/[0-9a-f/]+/)$", piece.name)
                    self.assertRegex(piece.name, r"^(?:[\w.-]|%2B)+$")
                    self.assertRegex(piece.checksum, r"^[0-9a-f]{64}$", piece.name)
                    self.assertGreater(piece.size, 50, piece.name)
            self.assertTrue(one.about and one.title and one.pinned["ready"] and (re.search(r"\((?:MIT|Apache 2\.0|GPLv3)\)", one.pinned["about"]) or one.terms()), name)  # its licence has a name, or it is shown

    def test_each_has_its_scripts(self):
        """They give on what they are given, and ask in their own window. One that stands in for another has none of its own: the script of that one finds it"""
        instead = {extras.named(name).instead for name in extras.names()}
        for name in extras.names():
            if name in instead:
                continue
            cmd, sh = ((HERE / f"install_{extras.named(name).instead or name}.{kind}").read_text("utf-8") for kind in ("cmd", "sh"))
            self.assertIn(rf"runtime\python.exe tools\extras.py {name} %*", cmd)
            self.assertIn(f'aurora.sh" extras {name} "$@"', sh)
            for word in ("--yes", "--newer", "--try", "--remove"):
                self.assertIn(word, cmd, name)
        self.assertRegex((HERE.parent / "linux" / "aurora.sh").read_text("utf-8"), r"extras\)(?s:.{0,160})tools\\extras\.py' \"\$@\"")

    def test_the_local_agents_folder_has_the_painters_script_too(self):
        """Whoever sets up a local agent looks there, beside setup_ollama.cmd, and for the name Stable Diffusion: as install_pictures.cmd the owner didn't find it. It gives on all words, and says how it ended"""
        for own, real in (("stable_diffusion", "pictures"), ("hex", "hex")):
            cmd, sh = (HERE.parent / "local_agent" / f"setup_{own}.{kind}" for kind in ("cmd", "sh"))
            self.assertIn(f'/../tools/install_{real}.sh" "$@"', sh.read_text("utf-8"))
            with self.subTest(own):
                done = self.begun(cmd, {f"tools/install_{real}.cmd": "@echo off\r\necho got %*\r\nexit /b 7\r\n"}, "--try", "two words", "--yes")
                self.assertEqual((done.returncode, done.stdout.strip()), (7, 'got --try "two words" --yes'), done.stderr)

    def begun(self, script, others, *words):
        """A script of this project in a folder where only these others lie beside it, begun as an agent begins it: there Windows doesn't look into the folder it is in"""
        if sys.platform != "win32":
            self.skipTest("a script of Windows")
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, text in {str(script.relative_to(HERE.parent)): script.read_text("utf-8"), **others}.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(text, "utf-8", newline="\r\n" if "\r" not in text else "")
        return subprocess.run(["cmd", "/c", str(folder / script.relative_to(HERE.parent)), *words], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120,
                              env=os.environ | {"NoDefaultCurrentDirectoryInExePath": "1"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def test_each_script_finds_setup_whoever_begins_it(self):
        """'setup.cmd' is not recognized as an internal or external command: it lay right there, but an agent had begun the script"""
        scripts = [file for folder in (HERE.parent, HERE, HERE.parent / "local_agent") for file in sorted(folder.glob("*.cmd")) if "call setup.cmd" in (text := file.read_text("utf-8")) or 'setup.cmd" --quiet' in text]
        self.assertGreaterEqual(len(scripts), 6)
        for script in scripts:
            with self.subTest(script.name):
                done = self.begun(script, {"setup.cmd": "@echo off\r\necho sets up %*\r\nexit /b 5\r\n"})
                self.assertIn("sets up --quiet", done.stdout, done.stderr)
                self.assertEqual(done.returncode, 1)  # it says so and stops

    def test_each_is_explained(self):
        told = (HERE / "README.md").read_text("utf-8")
        for name in extras.names():
            for words in (f"install_{extras.named(name).instead or name}.cmd", extras.large(sum(piece.size for piece in extras.named(name).pieces("large" if name == "pictures" else "")))):
                self.assertIn(words, told)


if __name__ == "__main__":
    unittest.main()
