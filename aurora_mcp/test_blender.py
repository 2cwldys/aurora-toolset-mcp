"""Tests of blender.py: a Blender of our own is found, asked and ended. A small program in Python plays the bridge, so no Blender is needed"""
import contextlib
import io
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as base  # noqa: E402,F401  (first: it keeps the tests away from the user's own files)

import blender  # noqa: E402
import turns  # noqa: E402

BRIDGE = '''
import json, subprocess, sys, time
child = None
for line in sys.stdin:
    asked = json.loads(line)
    if "id" not in asked:
        continue
    given = asked.get("params", {}).get("arguments", {})
    text, bad, more = "", False, []
    if asked["method"] == "initialize":
        result = {"serverInfo": {"name": "played"}}
    else:
        tool = asked["params"]["name"]
        if tool == "session":
            child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            text = f"Blender 5.3 pid={child.pid} (headless)"
        elif tool == "look":
            text, more = "seen", [{"type": "image", "data": "cGljdHVyZQ=="}]
        elif given["code"] == "die":
            sys.exit()
        elif given["code"] == "sleep":
            time.sleep(30)
        elif given["code"] == "bad":
            text, bad = "NameError: name 'bad' is not defined", True
        else:
            text = f"{given['code']} in {given['instance'] == child.pid}"
        result = {"content": [{"type": "text", "text": text}, *more], "isError": bad}
    print("a line that is no answer")
    print(json.dumps({"jsonrpc": "2.0", "method": "notifications/progress", "id": asked["id"]}))
    print(json.dumps({"jsonrpc": "2.0", "id": asked["id"], "result": result}), flush=True)
'''


def runs(pid):
    """Whether a program runs"""
    if not hasattr(blender.ctypes, "WinDLL"):
        return Path(f"/proc/{pid}").exists()
    api = blender.ctypes.WinDLL("kernel32")
    api.OpenProcess.restype = blender.ctypes.c_void_p
    api.WaitForSingleObject.argtypes = api.CloseHandle.argtypes = None
    handle = blender.ctypes.c_void_p(api.OpenProcess(0x100000, False, pid))
    if not handle:
        return False
    waits = api.WaitForSingleObject(handle, 0) == 0x102
    api.CloseHandle(handle)
    return waits


def soon(check, seconds=60):
    until = time.monotonic() + seconds
    while time.monotonic() < until and not check():
        time.sleep(0.05)
    return check()


class OwnBlender(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home, self.game = Path(folder.name), ""
        (self.home / "bridge.py").write_text(BRIDGE, "utf-8")
        for one in (mock.patch.object(blender, "there", lambda: (self.home / "blender.exe", self.home / "bridge.exe")), mock.patch.object(turns, "game", lambda: self.game),
                    mock.patch.object(turns, "main_folder", lambda: self.home), mock.patch.dict(os.environ), contextlib.redirect_stderr(io.StringIO()),
                    mock.patch.object(blender, "Blender", lambda command, env, real=blender.Blender: self.started(real, command, env))):
            one.__enter__()
            self.addCleanup(one.__exit__, None, None, None)
        os.environ.pop(turns.WITHIN, None)
        self.addCleanup(blender.end)
        self.starts = []

    def started(self, real, command, env):
        self.starts.append((command, env))
        return real([sys.executable, str(self.home / "bridge.py")], env)

    def test_one_is_started_asked_and_ended_with_all_it_started(self):
        os.environ["BMCP_CONNECT"] = "127.0.0.1:1"
        with blender.at_work("a chest") as own:
            self.assertEqual(own.python("1 + 1"), "1 + 1 in True")  # each call names our own Blender
            self.assertEqual(own.call("look"), ("seen", [b"picture"]))
            with self.assertRaisesRegex(ValueError, "NameError"):
                own.python("bad")
            self.assertTrue(list(self.home.glob("**/big_tasks/*.ticket")))  # it stands in the line
        self.assertFalse(list(self.home.glob("**/big_tasks/*.ticket")))  # and between two steps it is in nobody's way
        with blender.at_work("its lid") as again:
            self.assertIs(again, own)
        (command, env), = self.starts
        self.assertEqual((env["BLENDER_PATH"], env["BMCP_EXEC"], "BMCP_CONNECT" in env), (str(self.home / "blender.exe"), "guarded", False))
        self.assertTrue(runs(own.pid))
        blender.end()
        if hasattr(blender.ctypes, "WinDLL"):
            self.assertTrue(soon(lambda: not runs(own.pid)))
        self.assertFalse(own.alive())

    def test_what_ends_or_hangs_is_told_and_the_next_step_starts_a_new_one(self):
        with blender.at_work("a chest") as own, self.assertRaisesRegex(blender.Stopped, "Nothing was changed. Try the same step again"):
            own.python("die")
        with blender.at_work("a chest") as own, self.assertRaisesRegex(blender.Stopped, "didn't answer"):
            own.call("exec", 0.5, code="sleep")
        with blender.at_work("a chest") as own:
            self.assertEqual(own.python("2"), "2 in True")
        self.assertEqual(len(self.starts), 3)

    def test_one_that_does_not_start_is_named_with_what_the_user_can_do(self):
        (self.home / "bridge.py").write_text(BRIDGE.replace('text = f"Blender 5.3 pid={child.pid} (headless)"', 'text, bad = "Blender exited during startup (exit code: 1)", True'), "utf-8")
        with self.assertRaisesRegex(ValueError, "doesn't start: Blender exited during startup.*blender.exe.*4.2 is the oldest.*rust-blender-mcp doctor.*Nothing was changed"), blender.at_work("a chest"):
            pass
        self.assertIsNone(blender.one)
        self.assertEqual(len(self.starts), blender.TRIES)

    def test_a_start_that_fails_once_is_tried_again_and_its_entry_is_gone_at_the_end(self):
        """"The system cannot find the file specified. (os error 2)", with Blender in its place: the 9B never asked for it again after that"""
        good = BRIDGE.replace("child = None", f"import pathlib; first = pathlib.Path({str(self.home / 'first')!r}); again = first.exists(); first.touch(); child = None")
        (self.home / "bridge.py").write_text(good.replace('text = f"Blender 5.3', 'bad = not again; text = "The system cannot find the file specified. (os error 2)" if bad else f"Blender 5.3'), "utf-8")
        os.environ["LOCALAPPDATA"] = str(self.home)
        with blender.at_work("a chest") as own:
            self.assertEqual(own.python("2"), "2 in True")
            entry, other = (self.home / "rust-blender-mcp" / "instances" / f"{n}.json" for n in (own.pid, own.pid + 1))
            entry.parent.mkdir(parents=True)
            entry.touch()
            other.touch()
        blender.end()
        self.assertEqual((len(self.starts), entry.exists(), other.exists()), (2, False, True))

    def test_beside_a_game_it_ends_and_none_is_started(self):
        with mock.patch.object(blender.time, "sleep", lambda seconds, real=time.sleep: real(min(seconds, 0.05))):
            with blender.at_work("a chest") as own:
                self.game = "nwmain.exe"
                self.assertTrue(soon(lambda: not own.alive()))
                with self.assertRaisesRegex(blender.Stopped, "A game runs"):
                    own.python("1")
            with self.assertRaisesRegex(ValueError, r"A game runs \(nwmain.exe\)"), blender.at_work("a lid"):
                pass
            self.game = ""
            with mock.patch.object(blender, "IDLE", 0.2), blender.at_work("a chest") as own:
                pass
            with mock.patch.object(blender, "IDLE", 0.2):
                self.assertTrue(soon(lambda: not own.alive()))  # nobody needs it any more


class Found(unittest.TestCase):
    def test_both_programs_are_found_where_people_have_them(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)

            def put(*path):
                file = home.joinpath(*path)
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(b"")
                return file
            env = {"ProgramFiles": str(home / "programs"), "LOCALAPPDATA": str(home / "local"), "APPDATA": str(home / "roaming"), "ProgramFiles(x86)": str(home / "x86"), "PATH": ""}
            self.assertEqual((blender.program(env), blender.bridge(env)), (None, None))
            steam = put("x86", "Steam", "steamapps", "common", "Blender", "blender.exe")
            self.assertEqual(blender.program(env), steam)
            put("programs", "Blender Foundation", "Blender 4.5", "blender.exe")
            new = put("local", "Programs", "Blender-5.3.1", "Blender Foundation", "Blender 5.3", "blender.exe")
            self.assertEqual(blender.program(env), new)  # the newest
            named = put("mine", "blender.exe")
            self.assertEqual(blender.program({**env, "BLENDER_PATH": f'"{named}"'}), named)
            npm = put("roaming", "npm", "node_modules", "@el4cteo", "rust-blender-mcp", "bin", "rust-blender-mcp.exe")
            self.assertEqual(blender.bridge(env), npm)
            own = put("local", "rust-blender-mcp", "bin", "rust-blender-mcp.exe")
            self.assertEqual(blender.bridge(env), own)

    def test_what_is_missing_is_said_with_what_to_do(self):
        with mock.patch.object(blender.outside, "here", lambda: False):
            with mock.patch.object(blender, "program", lambda: None), mock.patch.object(blender, "bridge", lambda: "b"), self.assertRaisesRegex(ValueError, "blender.org.*Nothing was changed.*make_thing"):
                blender.there()
            with mock.patch.object(blender, "program", lambda: "a"), mock.patch.object(blender, "bridge", lambda: None), self.assertRaisesRegex(ValueError, "npm install -g @el4cteo/rust-blender-mcp"):
                blender.there()
            old = Path("Blender Foundation", "Blender 3.6", "blender.exe")
            with mock.patch.object(blender, "program", lambda: old), mock.patch.object(blender, "bridge", lambda: "b"), self.assertRaisesRegex(ValueError, "is 3.6, and 4.2 is the oldest.*newer one from blender.org"):
                blender.there()
            for fine in ("Blender 4.2", "Blender 5.3", "Blender 6.0", "bin"):  # another version than ours, or one that says nothing
                with mock.patch.object(blender, "program", lambda path=Path(fine, "blender.exe"): path), mock.patch.object(blender, "bridge", lambda: "b"):
                    self.assertEqual(blender.there()[1], "b")
        with mock.patch.object(blender.outside, "here", lambda: True), self.assertRaisesRegex(ValueError, "On Linux"):
            blender.there()


if __name__ == "__main__":
    unittest.main()
