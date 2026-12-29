"""Tests of Hex, which writes down what somebody says: a small program stands for it (pretend_hex.py), so nothing is downloaded, no setup opens and no microphone listens"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras  # first: it knows where the others lie
import engine
import extra_hex
import outside
import pretend_hex
import turns

ON_WINDOWS = os.name == "nt"


class Hexed(unittest.TestCase):
    """A Hex of its own in an empty folder, and one that answers for it"""
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="hex_", ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.hex, self.answers = extra_hex.Hex(), self.folder / "answers.json"
        self.hex.home = self.folder / "home"
        for what in (mock.patch.dict(os.environ, AURORA_HEX="[]"), mock.patch.object(turns, "game", lambda: ""), mock.patch.object(outside, "here", lambda: False)):
            what.start()
            self.addCleanup(what.stop)

    def there(self, **said):
        os.environ["AURORA_HEX"] = pretend_hex.command(self.answers, **said)

    def recording(self):
        with wave.open(str(file := self.folder / "said.wav"), "wb") as out:
            out.setparams((1, 2, 16000, 0, "NONE", ""))
            out.writeframes(bytes(3200))
        return file


class Writing(Hexed):
    def test_a_recording_becomes_one_line_of_words(self):
        """It goes into a box and may be read out in a terminal, so nothing of it may steer one"""
        self.there(says="  Build a small inn\nby the river.\x1b[31m\x07 ")
        self.assertEqual(self.hex.write_down(self.recording()), "Build a small inn by the river.")
        [[what, size, begins]] = pretend_hex.asked(self.answers)
        self.assertEqual((what, size, bytes.fromhex(begins)), ("transcribe", 3244, b"RIFF"))

    def test_silence_is_no_fault(self):
        """The real Hex ends with 4 when nobody spoke, and "Hex wrote nothing down" sent people to look for a speech model that was there"""
        self.there(fails="hex: no speech was heard in the file; nothing to print")
        self.assertEqual(self.hex.write_down(self.recording()), "")
        self.assertGreaterEqual(self.hex.works(), 0)
        self.assertEqual(self.hex.used(str(self.recording())), "Hex heard no words in it.")

    def test_what_went_wrong_is_told_with_the_words_of_hex(self):
        self.there(fails="No speech model is installed")
        with self.assertRaisesRegex(extras.Problem, r"^Hex wrote nothing down: No speech model is installed\. If you have never opened Hex, open it once"):
            self.hex.write_down(self.recording())

    def test_one_that_is_gone_when_it_is_started(self):
        """The page only said "[WinError 2] The system cannot find the file specified" """
        with mock.patch.object(self.hex, "program", lambda: [str(self.folder / "gone.exe")]), self.assertRaisesRegex(extras.Problem, r"^Hex could not be started: .+\. Nothing was written down\."):
            self.hex.write_down(self.recording())

    def test_one_that_hangs_is_stopped(self):
        self.there(waits=60)
        with self.assertRaisesRegex(extras.Problem, "longer than 0.5 seconds, so it was stopped"):
            self.hex.write_down(self.recording(), timeout=0.5)

    def test_it_stands_in_its_own_line(self):
        """Somebody waits for these words: they never wait behind three tasks of an agent"""
        with mock.patch.object(turns, "run", return_value=mock.Mock(returncode=0, stdout="hello")) as ran:
            self.there()
            self.hex.write_down(self.recording())
        self.assertEqual(ran.call_args.kwargs["kind"], turns.VOICE)
        self.assertEqual(turns.USUAL[turns.VOICE].at_once, 2)

    def test_without_it_nothing_is_started(self):
        with mock.patch.object(turns, "run") as ran, self.assertRaisesRegex(extras.NotThere, r"Hex isn't here yet\. .*35 MB from github\.com.*for English 731 MB.*never leaves this computer\."):
            self.hex.write_down(self.recording())
        ran.assert_not_called()

    def test_what_it_says_of_itself_is_told_as_it_is(self):
        """Its readme doesn't say how that looks, so nobody here takes it apart"""
        self.there(status="ready\nmodel: Parakeet")
        self.assertEqual(self.hex.says(), "ready model: Parakeet")
        self.assertIn("It says of itself: ready model: Parakeet", self.hex.used(""))
        self.there()
        self.assertEqual(self.hex.says(), "")
        self.assertRegex(self.hex.used(""), r"^Hex works: it needed [\d.]+ seconds for a short recording\. It gives no answer about itself just now")

    def test_a_person_can_try_it_with_a_recording(self):
        self.there(says="Hello there.")
        self.assertEqual(self.hex.used(str(self.recording())), "Hello there.")
        with self.assertRaisesRegex(extras.Problem, r"There is no recording Hello\. .*Nothing here listens to your microphone"):
            self.hex.used("Hello")


class Found(Hexed):
    def test_one_that_was_just_installed_is_found(self):
        """Those that run already don't see that Windows has a new folder with programs. And never one from the folder one happens to be in"""
        os.environ.pop("AURORA_HEX")
        name = "hex.exe" if ON_WINDOWS else "hex"
        (self.folder / "own").mkdir()
        with mock.patch.dict(os.environ, PATH=os.pathsep.join(["", ".", str(self.folder / "none")])), mock.patch.object(extra_hex, "ENDINGS", (".com", ".exe") if ON_WINDOWS else ("",)), contextlib.chdir(self.folder):
            (self.folder / name).write_bytes(b"somebody else's")
            with mock.patch.dict(sys.modules, winreg=None):
                self.assertFalse(self.hex.installed())
                (self.folder / "own" / name).write_bytes(b"a program")
                os.environ["PATH"] = f'"{self.folder / "own"}"'
                self.assertEqual(self.hex.program(), [str(self.folder / "own" / name)])
        if ON_WINDOWS:
            self.assertIn(str(Path(os.environ["SystemRoot"]) / "System32").lower(), [one.lower().rstrip("\\") for one in extra_hex.paths()])

    @unittest.skipUnless(ON_WINDOWS, "a program for the command line stands beside its window on Windows only")
    def test_the_one_for_the_command_line_comes_first(self):
        """hex.exe opens a window and prints nothing. Windows itself takes hex.com, too"""
        os.environ.pop("AURORA_HEX")
        for ending in (".exe", ".com"):
            (self.folder / f"hex{ending}").write_bytes(b"a program")
        with mock.patch.dict(os.environ, PATH=str(self.folder)):
            self.assertTrue(self.hex.program()[0].endswith("hex.com"))

    @unittest.skipUnless(ON_WINDOWS, "what Windows shows as the version of a program")
    def test_its_version_stands_in_its_file(self):
        self.assertRegex(extra_hex.version_of(sys.executable), rf"^v{sys.version_info.major}\.{sys.version_info.minor}\.\d+$")  # the cmd.exe of Wine has no version
        self.assertEqual((extra_hex.version_of(self.recording()), extra_hex.version_of(self.folder / "none.exe")), ("", ""))


@unittest.skipUnless(ON_WINDOWS, "on Linux it comes with the package manager")
class Getting(Hexed):
    """Its setup is fetched, checked and opened, and nobody clicks for the user"""
    def setUp(self):
        super().setUp()
        self.got, self.runs, self.told = [], 2, []
        self.setup = mock.Mock(poll=lambda: None if self.runs > 0 else 0)
        for what in (mock.patch.object(engine, "download", self.download), mock.patch.object(engine, "room", lambda needed, place: None), mock.patch.object(extra_hex.time, "sleep", self.second),
                     mock.patch.object(extra_hex, "waited_for", lambda done: done()), mock.patch("platform.machine", lambda: "AMD64")):
            what.start()
            self.addCleanup(what.stop)
        opens = mock.patch.object(extra_hex, "opened", return_value=self.setup)
        self.opened = opens.start()
        self.addCleanup(opens.stop)

    def download(self, name, size, checksum, site="", home=None, tells=None):
        self.got.append(site + name)
        (path := home / "download" / name).parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"a setup")
        return path

    def second(self, seconds):
        self.runs -= 1

    def tells(self, name, done, size, *words):
        self.told.append(" ".join((name, *words)))

    def test_its_own_setup_is_opened_and_goes_away_again(self):
        self.opened.side_effect = lambda setup, held_back: self.there() or self.assertEqual(setup.read_bytes(), b"a setup") or self.setup
        self.hex.install(tells=self.tells)
        self.assertEqual(self.got, ["https://github.com/anomalyco/hex/releases/download/v3.9.1/hex-setup-3.9.1-windows-x64.exe"])
        self.assertEqual((self.hex.installed(), self.hex.home.exists(), set(self.told) - {"The speech model of Hex"}), (True, False, {"The setup of Hex is open: go through it"}))
        self.assertEqual([what for what, *_ in pretend_hex.asked(self.answers)], ["model"])
        self.hex.install(tells=self.tells)
        self.assertEqual(len(self.got), 1)  # nothing twice

    def test_its_speech_model_comes_right_after_it(self):
        """Nobody has to open Hex for it. If it doesn't come, that is told, and Hex is there all the same"""
        self.opened.side_effect = lambda setup, held_back: self.there(**{"no model": "error: unrecognized subcommand 'model'"}) or self.setup
        with self.assertRaisesRegex(extras.Problem, r"^Hex is here, but its speech model isn't yet: error: unrecognized subcommand 'model'\. Open Hex once, and it fetches it itself$"):
            self.hex.install(tells=self.tells)
        self.assertTrue(self.hex.installed())
        self.there(waits=30)
        with mock.patch.object(extra_hex, "GETS_MODEL", 0), self.assertRaisesRegex(extras.Problem, "took longer than two hours, so it was stopped"):
            self.hex.brings_model(self.tells)

    def test_a_setup_that_was_closed_is_no_hex(self):
        with self.assertRaisesRegex(extras.Problem, "was closed, and Hex isn't there. Nothing else was changed"):
            self.hex.install(tells=self.tells)
        self.assertFalse(self.hex.home.exists())

    def test_the_stand_in_keeps_its_answers_while_somebody_reads_them(self):
        """They were written again each second while it ran. It read an empty file once in a while, and the setup of Hex counted as broken"""
        self.there(says="Hello")
        with mock.patch.object(Path, "write_text", side_effect=AssertionError("written again")):
            self.there(says="Hello")
        self.there(says="Good evening")
        self.assertEqual(self.hex.write_down(self.recording()), "Good evening")

    def test_windows_may_ask_for_more_rights_first(self):
        """Then it starts the setup itself, and nobody hears when that ends: it is there as soon as the program is"""
        self.opened.side_effect = lambda setup, held_back: None
        with mock.patch.object(extra_hex.time, "sleep", lambda seconds: self.there()):
            self.hex.install(tells=self.tells)
        self.assertTrue(self.hex.installed())
        needs = OSError("needs more rights")
        needs.winerror = extra_hex.ALONE
        self.opened.side_effect = None
        with mock.patch.object(subprocess, "Popen", side_effect=needs), mock.patch.object(os, "startfile", create=True) as started:
            self.assertIsNone(self.enterContext(self.really())("setup.exe", self.hex.held_back))
        started.assert_called_once_with("setup.exe")
        denied = OSError("Access is denied")
        denied.winerror, denied.strerror = 5, "Access is denied"
        with mock.patch.object(subprocess, "Popen", side_effect=denied), self.assertRaisesRegex(extras.Problem, r"does not let setup\.exe start: Access is denied"):
            self.enterContext(self.really())(Path("setup.exe"), self.hex.held_back)

    @contextlib.contextmanager
    def really(self):
        """The opened of the file itself"""
        with mock.patch.object(extra_hex, "opened", REAL):
            yield REAL

    def test_one_yes_is_asked_first(self):
        for answer, code, got in (("no", 1, 0), ("yes", 0, 1)):
            self.opened.side_effect = lambda setup, held_back: self.there() or self.setup
            with mock.patch.object(extras, "named", lambda name: self.hex), mock.patch("builtins.input", return_value=answer) as asked, contextlib.redirect_stdout(io.StringIO()) as said:
                self.assertEqual(extras.main(["hex"]), code, said.getvalue())
            self.assertEqual((asked.call_count, len(self.got)), (1, got))
            self.assertIn("Hex by anomalyco (MIT), which writes down what you say, is fetched once: 35 MB from github.com. Its own setup opens then and puts it into Windows.", said.getvalue())
        self.assertIn("Press the microphone beside a box and speak.", said.getvalue())

    def test_a_newer_one_goes_over_the_old_one(self):
        newer = ("v3.10.0", [extras.Piece("https://github.com/anomalyco/hex/releases/download/v3.10.0/", "hex-setup-3.10.0-windows-x64.exe", 36_000_000, "0" * 64, "download")])
        self.assertEqual(self.hex.renew(), "Hex isn't here yet.")
        self.there()
        with mock.patch.object(self.hex, "newest", return_value=newer), mock.patch.object(self.hex, "version", side_effect=["v3.9.1", "v3.10.0", "v3.10.0", "v3.10.0"]):
            self.assertEqual(self.hex.renew(self.told.append, self.tells), "Hex is now v3.10.0.")
        self.assertEqual(self.told[0], "There is a newer Hex: v3.10.0, 36 MB, and here is v3.9.1. Its own setup opens.")
        with mock.patch.object(self.hex, "newest", return_value=newer), mock.patch.object(self.hex, "version", return_value="v3.10.0"):
            self.assertEqual(self.hex.renew(self.told.append, self.tells), "Hex is up to date: v3.10.0.")  # 3.10 is newer than 3.9, whatever the letters say
        with mock.patch.object(self.hex, "newest", side_effect=OSError("no network")):
            self.assertIn("The one that is here goes on working", self.hex.renew(self.told.append, self.tells))
        self.assertFalse(self.hex.is_due())  # no setup opens by itself in the middle of something

    def test_its_version_is_told(self):
        self.there()
        self.assertEqual(self.hex.version(), extra_hex.version_of(sys.executable))
        for says, its in (("hex 3.10.2", "v3.10.2"), ("", "")):  # the files of the real one don't say it, only it does
            self.there(version=says)
            with mock.patch.object(extra_hex, "version_of", lambda file: ""):
                self.assertEqual(self.hex.version(), its)


@unittest.skipUnless(ON_WINDOWS, "on Linux it goes the way it came")
class Leaving(Hexed):
    """Its own uninstaller takes it away, after one question. What it has gathered goes only with a word of its own"""
    def setUp(self):
        super().setUp()
        self.near, self.far = self.folder / "Local" / "hex", self.folder / "Roaming" / "hex"
        self.program, self.uninstaller = self.far / "bin" / "hex.com", self.far / "uninstall" / "unins000.exe"
        for file, size in ((self.program, 2_000_000), (self.uninstaller, 10), (self.far / "settings.json", 10), (self.far / "history.json", 10), (self.near / "models" / "parakeet" / "model.onnx", 7_000_000), (self.folder / "Roaming" / "other.json", 10)):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(bytes(size))
        self.apps = [{"DisplayName": "HexChat", "InstallLocation": f"{self.far}\\", "UninstallString": "never.exe"}, {"DisplayName": "Hex", "InstallLocation": "D:\\another\\", "UninstallString": "never.exe"},
                     {"DisplayName": "Hex", "InstallLocation": f"{self.far}\\", "UninstallString": f'"{self.uninstaller}"'}]
        self.clock, self.ended = 0.0, None
        self.enterContext(mock.patch.dict(os.environ, LOCALAPPDATA=str(self.near.parent), APPDATA=str(self.far.parent)))
        for where, name, what in ((self.hex, "program", lambda: [str(self.program)] if self.program.is_file() else None), (extra_hex, "apps", lambda: self.apps), (extra_hex.time, "sleep", self.second), (extra_hex.time, "monotonic", lambda: self.clock)):
            self.enterContext(mock.patch.object(where, name, what))
        self.opened = self.enterContext(mock.patch.object(extra_hex, "opened", return_value=mock.Mock(poll=lambda: self.ended)))
        self.gone_after = 3

    def second(self, seconds):
        self.clock += seconds
        if self.clock >= self.gone_after:
            self.program.unlink(missing_ok=True)

    def test_its_own_uninstaller_is_opened_and_what_it_has_gathered_stays(self):
        said = []
        self.hex.takes_away(lambda name, done, size, *words: said.append(" ".join((name, *words))))
        self.assertEqual(self.opened.call_args.args, (str(self.uninstaller), self.hex.held_back))
        self.assertEqual((set(said), self.hex.installed()), ({"The uninstaller of Hex is open: go through it"}, False))
        self.assertEqual(self.hex.gathers(), "7 MB")
        self.assertTrue((self.near / "models").exists() and (self.far / "history.json").exists())

    def test_what_it_has_gathered_goes_only_if_that_was_said(self):
        self.hex.takes_away(lambda *_: None, True)
        self.assertEqual([one.exists() for one in (self.near, self.far / "settings.json", self.far / "history.json", self.near.parent, self.folder / "Roaming" / "other.json")], [False, False, False, True, True])
        self.assertEqual(self.hex.gathers(), "")
        self.program.write_bytes(b"")
        with self.assertRaisesRegex(extras.Problem, "still here, so what it has gathered stays"):
            self.hex.forgets()

    def test_an_uninstaller_that_was_closed_changes_nothing(self):
        """It goes on in a copy of itself, so the first one ends long before Hex is gone"""
        self.ended, self.gone_after = 0, 60
        self.hex.takes_away(lambda *_: None)
        self.program.write_bytes(b"")
        self.gone_after = 10**9
        with self.assertRaisesRegex(extras.Problem, "Hex is still here: its uninstaller was closed.*Nothing was changed"):
            self.hex.takes_away(lambda *_: None, True)
        self.assertTrue((self.near / "models").exists())

    def test_one_that_came_in_another_way_goes_that_way(self):
        self.apps.pop()  # another Hex is no Hex
        self.assertEqual(self.hex.uninstaller(), [])
        with self.assertRaisesRegex(extras.Problem, r"Settings > Apps > Installed apps > Hex > Uninstall"):
            self.hex.takes_away()
        self.opened.assert_not_called()
        self.apps.append({"DisplayName": "Hex 3.9.1", "UninstallString": f'"{self.uninstaller}" /LOG'})  # without a place it is the one of its uninstaller
        self.assertEqual(self.hex.uninstaller(), [str(self.uninstaller), "/LOG"])

    def test_from_a_terminal_it_asks_once(self):
        for answer, code, here in (("no", 1, True), ("yes", 0, False)):
            with mock.patch.object(extras, "named", lambda name: self.hex), mock.patch("builtins.input", return_value=answer) as asked, contextlib.redirect_stdout(io.StringIO()) as said:
                self.assertEqual(extras.main(["hex", "--remove"]), code, said.getvalue())
            self.assertEqual((asked.call_count, self.hex.installed()), (1, here))
        self.assertIn("Open the uninstaller of Hex?", asked.call_args.args[0])
        self.assertIn("2 MB are free again.", said.getvalue())
        self.assertRegex(said.getvalue(), r"What Hex has gathered is still there, 7 MB: its speech model.*delete .*Local.hex and ")

    def test_windows_own_list_is_only_read(self):
        """Whatever this computer has: names and values, and no fault"""
        with mock.patch.object(extra_hex, "apps", APPS):
            self.assertTrue(all(isinstance(value, str) for one in extra_hex.apps() for value in one.values()))


class OnLinux(Hexed):
    def test_there_the_page_of_hex_says_how(self):
        with mock.patch.object(outside, "here", lambda: True), mock.patch.object(engine, "download") as fetched, self.assertRaisesRegex(extras.Problem, "On Linux you install Hex yourself, .*anomalyco/hex#downloads"):
            self.hex.install()
        fetched.assert_not_called()

    def test_the_one_outside_of_wine_is_asked_with_a_path_of_linux(self):
        os.environ.pop("AURORA_HEX")
        with mock.patch.object(outside, "here", lambda: True), mock.patch.object(outside, "which", lambda name: f"/usr/bin/{name}"), mock.patch.object(outside, "name_of", lambda file: "/home/me/said.wav"), \
                mock.patch.object(turns, "run_there", return_value=mock.Mock(returncode=0, stdout="hello\n")) as ran:
            self.assertEqual(self.hex.write_down(self.recording()), "hello")
        self.assertEqual((ran.call_args.args[0], ran.call_args.kwargs), (["/usr/bin/hex", "transcribe", "/home/me/said.wav"], {"kind": turns.VOICE}))


REAL, APPS = extra_hex.opened, extra_hex.apps


class Source(unittest.TestCase):
    def test_the_submodule_stands_at_the_version_that_is_fetched(self):
        """Whoever reads the source of Hex reads what they have. A newer version changes both"""
        home, git = Path(__file__).resolve().parent.parent, shutil.which("git")
        if not git or not (home / ".git").exists():
            self.skipTest("needs git, and a clone")
        said = subprocess.run([git, "ls-files", "-s", "submodules/hex"], cwd=home, capture_output=True, text=True).stdout.split()
        self.assertEqual(said[:2], ["160000", json.loads((home / "tools" / "extra_hex.json").read_text("utf-8"))["source"]])


if __name__ == "__main__":
    unittest.main()
