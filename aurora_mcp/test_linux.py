"""Tests of what runs on Linux, with made-up folders and programs. They need no Linux: on Windows the shell scripts run in Git's bash, if it is there. Under Wine the real way is used."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import browser
import find_game
import outside
import shelf
import turns
import wavebox

HOME = outside.HOME
sys.path.insert(0, str(HOME / "local_agent"))
import engine  # noqa: E402
shelf.load()
import sharper  # noqa: E402  (of the library textures)
import tilesets  # noqa: E402  (of the library of that name)

SHELLS = [path for path in HOME.rglob("*.sh") if not {"submodules", "runtime", "node_modules", "workspace", "build", "ollama"} & set(path.relative_to(HOME).parts)]
WINE = sys.platform == "win32" and outside.here()  # there a bash gives nothing back to subprocess.run
GIT_BASH = None if WINE else next((path for path in (Path(os.environ.get("ProgramFiles", "")) / "Git/bin/bash.exe", Path("/bin/bash")) if path.is_file()), None)  # never the bash of System32, which is WSL


def plain(path):
    return str(path).replace("\\", "/")


class WithFolder(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.home, True)

    def write(self, name, text=""):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8", newline="\n")
        return path

    def game(self, folder, toolset=True):
        self.write(f"{folder}/data/nwn_base.key")
        if toolset:
            self.write(f"{folder}/bin/win32/nwtoolset.exe")
        return self.home / folder


class Finding(WithFolder):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ, {"WINEPREFIX": "", "AURORA_HOME": str(self.home)}))

    def found(self):
        return [(plain(game.relative_to(self.home)), *(plain(part.relative_to(self.home)) if part else None for part in (prefix, wine)), whose) for game, prefix, wine, whose in find_game.on_linux(self.home)]

    def test_steam_with_proton_in_another_library(self):
        self.write(".steam/steam/steamapps/libraryfolders.vdf", f'"libraryfolders"\n{{\n\t"0"\n\t{{\n\t\t"path"\t\t"{plain(self.home / "disk two")}"\n\t}}\n}}\n')
        self.game("disk two/steamapps/common/Neverwinter Nights")
        self.write("disk two/steamapps/compatdata/704450/pfx/system.reg")
        self.write("proton/Proton 9.0/files/bin/wine")
        self.write("disk two/steamapps/compatdata/704450/config_info", f"9.0-200\n{plain(self.home)}/proton/Proton 9.0/files/share/fonts/\n{plain(self.home)}/proton/Proton 9.0/files/lib/\n")
        self.assertEqual(self.found(), [("disk two/steamapps/common/Neverwinter Nights", "disk two/steamapps/compatdata/704450/pfx", "proton/Proton 9.0/files/bin/wine", "Steam")])

    def test_gog_through_heroic(self):
        self.game("Games/Heroic/Neverwinter Nights EE")
        self.write("Games/Heroic/Prefixes/nwn/system.reg")
        self.write("tools/GE-Proton/files/bin/wine")
        self.write(".config/heroic/gog_store/installed.json", json.dumps({"installed": [{"appName": "1", "install_path": plain(self.home / "nothing")}, "odd", {"appName": "2", "install_path": plain(self.home / "Games/Heroic/Neverwinter Nights EE")}]}))
        self.write(".config/heroic/GamesConfig/2.json", json.dumps({"2": {"winePrefix": plain(self.home / "Games/Heroic/Prefixes/nwn"), "wineVersion": {"bin": plain(self.home / "tools/GE-Proton/proton"), "type": "proton"}}}))
        self.assertEqual(self.found(), [("Games/Heroic/Neverwinter Nights EE", "Games/Heroic/Prefixes/nwn", "tools/GE-Proton/files/bin/wine", "Heroic")])

    def test_inside_the_prefix_of_lutris_and_plain_wine(self):
        self.write(".local/share/lutris/games/nwn-1.yml", f"game:\n  exe: drive_c/x.exe\n  prefix: {plain(self.home / 'Games/nwn')}\nname: x\n")
        self.game("Games/nwn/drive_c/GOG Games/Neverwinter Nights Enhanced Edition")
        self.game(".wine/drive_c/users/me/Beamdog Library/00785")
        self.assertEqual([one[1:] for one in self.found()], [("Games/nwn", None, "Lutris"), (".wine", None, "Wine")])

    def test_the_version_for_linux_comes_last_and_is_not_taken(self):
        only = self.game(".steam/steam/steamapps/common/Neverwinter Nights", toolset=False)
        with mock.patch("builtins.print") as said:
            self.assertEqual(find_game.say_linux(self.home), 0)
        self.assertIn("no toolset", str(said.mock_calls))
        self.assertEqual(find_game.usual_on_linux(), [])
        whole = self.game(".wine/drive_c/GOG Games/Neverwinter Nights")
        self.assertEqual(find_game.usual_on_linux(), [whole])
        self.assertEqual([one[0] for one in find_game.on_linux(self.home)], [whole, only])

    def test_what_find_says_can_be_pasted(self):
        self.game(".wine/drive_c/GOG Games/Neverwinter Nights's")
        with mock.patch("builtins.print") as said:
            find_game.say_linux(self.home)
        text = "\n".join(call.args[0] for call in said.mock_calls)
        self.assertRegex(text, r"export NWN_ROOT='Z:.*\\GOG Games\\Neverwinter Nights'\\''s'")
        self.assertIn(f"export WINEPREFIX='{plain(self.home / '.wine')}'", text)

    def test_nothing_there_and_damaged_lists(self):
        self.write(".config/heroic/gog_store/installed.json", "{")
        self.write(".steam/steam/steamapps/libraryfolders.vdf", "\0")
        self.assertEqual(self.found(), [])
        with mock.patch("builtins.print") as said:
            self.assertEqual(find_game.say_linux(self.home), 1)
        self.assertIn("settings.txt", str(said.mock_calls))
        with mock.patch.dict(os.environ, {"AURORA_HOME": ""}), mock.patch.object(sys, "platform", "win32"):
            self.assertEqual(find_game.usual_on_linux(), [])  # Windows never looks there


class Names(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "Windows and Wine only")
    def test_a_file_has_two_names(self):
        with mock.patch.dict(os.environ, {"WINEPREFIX": "/home/me/.wine"}), mock.patch.object(outside.Path, "resolve", lambda path: path):
            self.assertEqual(outside.name_of(r"Z:\home\me\a b.png"), "/home/me/a b.png")
            self.assertEqual(outside.name_of(r"C:\users\me\x"), "/home/me/.wine/dosdevices/c:/users/me/x")
            self.assertEqual(outside.name_of("/usr/bin/node"), "/usr/bin/node")
        self.assertEqual(plain(outside.seen("/usr/bin/node")), "Z:/usr/bin/node")

    def test_programs_are_looked_for_in_the_path_of_linux(self):
        there = {"/home/me/node/bin/node", "/usr/bin/blender"}
        with mock.patch.dict(os.environ, {"AURORA_PATH": "/home/me/node/bin:relative:/usr/games"}), mock.patch.object(outside, "seen", lambda name: mock.Mock(is_file=lambda: name in there)):
            self.assertEqual(outside.which("node"), "/home/me/node/bin/node")
            self.assertEqual(outside.which("no", "blender"), "/usr/bin/blender")
            self.assertIsNone(outside.which("ffmpeg"))

    def test_the_user_is_told_the_right_script(self):
        for here, ending in ((True, "sh"), (False, "cmd")):
            with mock.patch.object(outside, "here", lambda: here):
                self.assertTrue(outside.script("upscaler/setup").endswith(f"setup.{ending}"))
                self.assertTrue(Path(outside.script("upscaler/setup")).is_file())


class Scripts(unittest.TestCase):
    def test_every_cmd_has_its_neighbor(self):
        for path in HOME.rglob("*.cmd"):
            if not {"submodules", "runtime", "node_modules", "workspace"} & set(path.relative_to(HOME).parts):
                self.assertTrue(path.with_suffix(".sh").is_file(), f"{path.name} has no script for Linux beside it")

    def test_they_are_written_for_linux(self):
        self.assertGreater(len(SHELLS), 10)
        for path in SHELLS:
            text = path.read_bytes()
            self.assertTrue(text.startswith(b"#!/usr/bin/env bash\n"), path)
            self.assertNotIn(b"\r", text, path)

    @unittest.skipUnless(GIT_BASH, "needs a bash")
    def test_bash_can_read_them(self):
        done = subprocess.run([str(GIT_BASH), "-c", 'for file in "$@"; do bash -n "$file" || exit 1; done', "x", *map(plain, SHELLS)], capture_output=True, text=True, creationflags=outside.NO_WINDOW)
        self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_the_same_tests_on_both_systems(self):
        """One program finds them all, so nobody has to keep two lists alike"""
        self.assertIn("runtime\\python.exe workflow_harness\\all_tests.py %*", (HOME / "test.cmd").read_text("utf-8"))
        self.assertIn("run_tests() { \"$WINE\" \"$python\" 'workflow_harness\\all_tests.py' \"$@\"; }", (HOME / "linux/aurora.sh").read_text("utf-8"))

    def test_the_same_ollama_on_both_systems(self):
        text = (HOME / "linux/aurora.sh").read_text("utf-8")
        self.assertIn(f"/v{engine.VERSION}\n", text)

    def test_the_same_python_on_both_systems(self):
        windows, linux = (HOME / "setup.cmd").read_text("utf-8"), (HOME / "linux/aurora.sh").read_text("utf-8")
        for fact in re.findall(r'"PY(?:ZIP|SUM)=(.+?)"', windows):
            self.assertIn(fact, linux)


@unittest.skipUnless(GIT_BASH or outside.here(), "needs a bash")
class Running(WithFolder):
    """linux/outside.sh for real: under Wine as it is, on Windows with Git's bash in the place of Wine's start.exe"""
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(outside.allowed, "TEMP", self.home / "temp"))
        self.began = []
        if not outside.here():
            self.enterContext(mock.patch.object(outside, "name_of", plain))
            self.enterContext(mock.patch.object(outside, "begin", self.begin))

    def begin(self, command):
        self.began.append(subprocess.Popen([str(GIT_BASH), *command[1:]], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=outside.NO_WINDOW))
        self.addCleanup(self.began[-1].wait, 120)  # its script starts a program ten times a second, and on a busy computer each of them waits for its turn
        return self.began[-1]

    def left(self):
        return list((self.home / "temp").glob("*"))

    def test_words_output_and_code_come_through(self):
        done = outside.run(["bash", "-c", 'printf "%s|" "$@"; echo wrong >&2; pwd; exit 3', "x", "two words", "", "it's $HOME \"\\", "Zwölf"], 120, self.home)
        self.assertEqual(done.returncode, 3)
        self.assertTrue(done.stdout.startswith("two words||it's $HOME \"\\|Zwölf|"), done.stdout)
        self.assertIn(self.home.name, done.stdout)
        self.assertEqual(done.stderr, "wrong\n")
        self.assertEqual(self.left(), [])

    def test_one_that_is_not_there(self):
        done = outside.run(["/no/such/program"], 120, self.home)
        self.assertEqual(done.returncode, 127)
        self.assertIn("No such file", done.stderr)

    def test_it_takes_too_long(self):
        begun = time.time()
        with self.assertRaises(subprocess.TimeoutExpired):
            outside.run(["sleep", "600"], 1, self.home)
        self.assertLess(time.time() - begun, 300)
        self.assertEqual(self.left(), [])

    def test_it_is_ended_with_all_it_started(self):
        """What it started beats like a heart, so it can be seen that it ended, however busy the computer is"""
        program = outside.Program(["bash", "-c", "(for n in $(seq 600); do echo $n >> beats; sleep 0.2; done) & sleep 600"], self.home)
        until = time.time() + 120
        while not (self.home / "beats").exists() and time.time() < until:
            time.sleep(0.1)
        self.assertIsNone(program.poll())
        program.kill()
        self.assertEqual(self.left(), [])
        self.assertIsNotNone(program.poll())  # its folder is gone, and whoever waits for it now would wait in vain
        for _ in range(60):  # the last beat may still be on its way
            beats = (self.home / "beats").read_text()
            time.sleep(1)
            if beats == (self.home / "beats").read_text():
                return
        self.fail("what it started still runs")


class Using(WithFolder):
    """Who asks for programs of Linux, with a made-up one"""
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ, turns.inside({})))  # nothing heavy runs here, so no test waits in the line for it
        self.calls, self.programs = [], {"node": "/usr/bin/node", "ffmpeg": "/usr/bin/ffmpeg", "xdg-open": "/usr/bin/xdg-open", "chromium": "/usr/bin/chromium"}
        for name, value in (("here", lambda: True), ("which", lambda *names: next((self.programs[n] for n in names if n in self.programs), None)), ("name_of", lambda path: f"/linux/{Path(path).name}"),
                            ("run", self.run_it), ("begin", self.calls.append)):
            self.enterContext(mock.patch.object(outside, name, value))
        self.answers = lambda command: ""

    def run_it(self, command, timeout=0, cwd=None):
        self.calls.append(command)
        return subprocess.CompletedProcess(command, 0, self.answers(command) or "", "")

    def test_the_tile_maker_takes_node_and_blender_of_linux(self):
        (self.home / "node_modules/zod").mkdir(parents=True)
        self.write("art/house.png")
        seen = []

        def answers(command):
            if command[2] == "save":
                seen.append(json.loads(next(Path(outside.allowed.TEMP).glob("tileset_*/design.json")).read_text("utf-8")))
                return 'x\n{"id": "ztf01_x", "prefix": "ztf01", "hak": "x"}'
            return "fine"
        self.answers = answers
        with mock.patch.object(tilesets, "HOME", self.home), mock.patch.object(outside.allowed, "TEMP", self.home / "temp"), mock.patch.object(outside.allowed, "opened", lambda path: Path(path)):
            folder, hak, said, _ = tilesets.make({"name": "x"}, {"art/house.png": str(self.home / "art/house.png")})
        self.assertEqual([call[:3] for call in self.calls], [["/usr/bin/node", "/linux/tileforge.js", what] for what in ("save", "build", "verify")])
        self.assertEqual(self.calls[0][3], "/linux/design.json")
        self.assertEqual(seen, [{"design": {"name": "x"}, "files": {"art/house.png": "/linux/house.png"}}])
        self.assertEqual((folder, said), (self.home / "tilesets/ztf01_x", "fine"))

    def test_without_node_it_names_the_script_for_linux(self):
        self.programs.clear()
        with mock.patch.object(tilesets.shutil, "which", lambda name: None), self.assertRaisesRegex(ValueError, r"nwntilemaker.setup\.sh"):
            tilesets.run("list")

    def test_the_page_opens_in_the_browser_of_linux(self):
        self.assertTrue(browser.opened("http://127.0.0.1:1/x"))
        self.assertEqual(self.calls, [["/usr/bin/xdg-open", "http://127.0.0.1:1/x"]])
        self.programs.clear()
        with mock.patch.object(browser.webbrowser, "open", mock.Mock(return_value=False)) as usual:
            self.assertFalse(browser.opened("http://127.0.0.1:1/x"))
        usual.assert_called_once()

    def test_a_browser_of_linux_draws_for_the_agent(self):
        with mock.patch.object(outside, "Program") as program, mock.patch.object(browser.os.path, "isfile", lambda path: False), mock.patch.object(browser.shutil, "which", lambda name: None):
            self.assertIs(browser.hidden("http://x", self.home), program.return_value)
            self.assertEqual(program.call_args[0][0][0], "/usr/bin/chromium")
            self.assertIn("--user-data-dir=/linux/hidden", program.call_args[0][0])
            self.programs.clear()
            self.assertIsNone(browser.hidden("http://x", self.home))

    def test_sounds_go_through_ffmpeg(self):
        def answers(command):
            out = wavebox.written(wavebox.Sound(22050, wavebox.array.array("h", [0, 9000, -9000, 0] * 500)))
            (self.home / Path(command[-1]).name).write_bytes(out)
        self.answers = answers
        with mock.patch.object(outside.allowed, "TEMP", self.home):
            self.assertEqual(len(wavebox.read(b"OggS" + bytes(40))[1]), 2000)
            self.assertEqual(list(self.home.glob("*")), [])
            self.programs.clear()
            with mock.patch.object(sys, "platform", "linux"), self.assertRaisesRegex(wavebox.NoSound, "needs ffmpeg"):
                wavebox.read(b"OggS" + bytes(40))

    def test_the_upscaler_runs_in_its_own_python(self):
        (self.home / "model").mkdir()
        old = self.home / "sharper"
        picture = sharper.Image.effect_noise((64, 64), 60).convert("RGBA")
        data = sharper.dds(picture)
        jobs = []

        def answers(command):
            jobs.append(json.loads((old / "job.json").read_text("utf-8")))
            source, target = (old / Path(name).name for name in jobs[0]["pictures"][0])
            with sharper.Image.open(source) as one:
                one.resize((256, 256)).save(target)
            return json.dumps({"done": jobs[0]["pictures"][0][1], "share": 0.5})
        self.answers = answers
        with mock.patch.object(sharper, "FOLDER", self.home), mock.patch.object(shelf.bench, "data", old.parent), mock.patch.object(sharper, "LINUX", self.home / "linux/bin/python"):
            with self.assertRaisesRegex(ValueError, r"upscaler.setup\.sh"):
                sharper.sharpen(["wall"], {"wall.dds": data})
            (self.home / "linux/bin").mkdir(parents=True)
            files, left, said, _ = sharper.sharpen(["wall"], Files({"wall.dds": data}))
        self.assertEqual(self.calls, [["/linux/bin/python", "/linux/upscale.py", "--job", "/linux/job.json"]])
        self.assertEqual((len(files), left), (1, []))
        self.assertRegex(" ".join(said) if isinstance(said, list) else said, "invent too much in wall")  # the answer's names of Linux are understood


class Files(dict):
    def get(self, name, default=None):
        return super().get(name, default)


@unittest.skipUnless(GIT_BASH, "needs a bash")
class Cards(WithFolder):
    def memory(self, **files):
        for name, text in files.items():
            self.write(f"drm/{name}/device/mem_info_vram_total", text + "\n")
        source = (HOME / "linux/aurora.sh").read_text("utf-8")
        function = source[source.index("gpu_memory() {"):source.index("\nwith_ollama()")]
        done = subprocess.run([str(GIT_BASH), "-c", "set -euo pipefail\nnvidia-smi() { return 1; }\n" + function + "\ngpu_memory"], capture_output=True, text=True, env={**os.environ, "DRM": plain(self.home / "drm")}, creationflags=outside.NO_WINDOW)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout.strip()

    def test_the_memory_of_an_amd_card(self):
        self.assertEqual(self.memory(), "")
        self.assertEqual(self.memory(card0=str(512 * 2**20)), "")  # built into the processor
        self.assertEqual(self.memory(card1=str(16 * 2**30), card2=str(8 * 2**30)), "16")


if __name__ == "__main__":
    unittest.main()
