"""The line for heavy work: how many at once, in which order, and how much of the processor"""
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import turns  # noqa: E402


class Tests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        for patch in (mock.patch.object(turns, "main_folder", lambda: self.home), mock.patch.dict(os.environ)):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop(turns.WITHIN, None)  # the harness runs these within its own turn

    def test_the_file_says_how_many(self):
        self.assertEqual({kind: turns.limits(kind) for kind in turns.USUAL}, turns.USUAL)  # limits.ini as it comes
        (self.home / "limits.ini").write_text("[big tasks]\nat once = 4 ; for a large computer\nprocessor percent = 40 %\n", "utf-8")
        self.assertEqual(turns.limits(turns.BIG), (4, 40))
        self.assertEqual((turns.limits(turns.SMALL), turns.limits(turns.CARD).at_once), (turns.USUAL[turns.SMALL], 1))
        (self.home / "limits.local.ini").write_text("\ufeff[big tasks]\nat once = 1\n[small tasks]\nat once = many\nprocessor percent = 900\n", "utf-8")
        self.assertEqual((turns.limits(turns.BIG), turns.limits(turns.SMALL)), ((1, 40), (3, 100)))
        (self.home / "limits.local.ini").write_text("at once = 1", "utf-8")
        with mock.patch.object(turns.sys, "stderr"):
            self.assertEqual(turns.limits(turns.BIG), (4, 40))

    def test_what_windows_takes_for_a_game_by_mistake_is_none(self):
        if not hasattr(turns.ctypes, "WinDLL"):
            self.skipTest("only Windows keeps such a list")
        import winreg
        paths = [r"C:\Users\Ann\AppData\Local\Chat\chat.exe", r"C:\Program Files\Microsoft VS Code\Code.exe", r"D:\My Own\Castle.exe", None]
        def value(key, name):
            if (path := paths[int(str(key))]) is None:
                raise OSError("this one has no path")
            return path, 1
        class Key(str):
            __enter__, __exit__ = lambda self: self, lambda self, *_: None
        with mock.patch.multiple(winreg, OpenKey=lambda top, name: Key(name), QueryInfoKey=lambda key: (len(paths), 0, 0), EnumKey=lambda key, n: str(n), QueryValueEx=value):
            self.assertEqual(turns.known_to_windows(), {r"d:\my own\castle.exe"})
        with mock.patch.object(winreg, "OpenKey", side_effect=OSError):
            self.assertEqual(turns.known_to_windows(), set())

    def test_a_game_is_seen_also_in_a_window(self):
        shop, own = r"d:\steamapps\common", r"c:\tools"
        for name, path, seen in (("nwmain.exe", "", True), ("hero.exe", rf"{shop}\hero\bin\hero.exe", True), ("nwtoolset.exe", rf"{shop}\neverwinter nights\bin\win32\nwtoolset.exe", False),
                                 ("wallpaper64.exe", rf"{shop}\wallpaper_engine\wallpaper64.exe", False), ("blender.exe", rf"{shop}\blender\blender.exe", False),
                                 ("epicgameslauncher.exe", r"c:\epic games\launcher\epicgameslauncher.exe", False), ("mine.exe", rf"{own}\mine.exe", False)):
            with self.subTest(name), mock.patch.object(turns, "programs", lambda: [("explorer.exe", r"c:\windows\explorer.exe"), (name, path)]), mock.patch.object(turns, "seen_game", [-1e9, ""]):
                self.assertEqual(turns.game(), name if seen else "")
        known = {r"d:\my own\castle.exe"}
        with mock.patch.object(turns, "programs", lambda: [("castle.exe", r"d:\my own\castle.exe")]), mock.patch.object(turns, "known_to_windows", lambda: known), mock.patch.object(turns, "seen_game", [-1e9, ""]):
            self.assertEqual(turns.game(), "castle.exe")  # one that somebody builds lies in no folder of a shop, but Windows has recognized it
        (self.home / "limits.local.ini").write_text("[games]\nalso = Mine.exe, other.exe\n", "utf-8")
        both = [("chat.exe", r"c:\chat\chat.exe"), ("blade.exe", r"c:\users\someone\appdata\local\blade\blade.exe")]
        with mock.patch.object(turns, "filled", set()), mock.patch.object(turns, "known_to_windows", set):
            for wide, seen in (set(), ""), ({r"c:\program files\google\chrome\application\chrome.exe", r"c:\windows\explorer.exe"}, ""), ({both[1][1]}, "blade.exe"), (set(), "blade.exe"):  # one that no list knows, but it fills the screen. In front of a chat it still runs
                with self.subTest(wide), mock.patch.object(turns, "programs", lambda: both), mock.patch.object(turns, "fill_the_screen", lambda wide=wide: wide), mock.patch.object(turns, "seen_game", [-1e9, ""]):
                    self.assertEqual(turns.game(), seen)
            with mock.patch.object(turns, "programs", lambda: both[:1]), mock.patch.object(turns, "fill_the_screen", set), mock.patch.object(turns, "seen_game", [-1e9, ""]):
                self.assertEqual(turns.game(), "")  # and when it is closed, nobody plays
        self.assertIsInstance(turns.fill_the_screen(), set)
        with mock.patch.object(turns, "programs", lambda: [("mine.exe", "")]), mock.patch.object(turns, "seen_game", [-1e9, ""]):
            self.assertEqual(turns.game(), "mine.exe")
            with mock.patch.object(turns, "programs", side_effect=AssertionError("asked again within a moment")):
                self.assertEqual(turns.game(), "mine.exe")
        if os.name == "nt":  # really
            names = [name for name, _ in turns.programs()]
            self.assertIn(Path(sys.executable).name.lower(), names)

    def test_worktrees_share_one_line(self):
        code = "import sys; sys.path.insert(0, sys.argv[1]); import turns; from pathlib import Path; print(turns.main_folder(Path(sys.argv[2])).as_posix())"
        ask = lambda: subprocess.run([sys.executable, "-c", code, str(HERE), str(self.home)], capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL).stdout.strip()
        self.assertEqual(ask(), self.home.as_posix())
        (self.home / ".git").write_text("gitdir: D:/games/tool/.git/worktrees/second\n", "utf-8")
        self.assertEqual(ask(), "D:/games/tool")

    def test_two_at_a_time_in_the_order_they_came(self):
        names = "one", "two", "three", "four"
        begun, now, most, told, free = [], set(), [], [], {name: threading.Event() for name in names}

        def work(name):
            with turns.turn(turns.BIG, name, told.append):
                with turns.turn(turns.BIG, "part of it"):  # needs no place of its own
                    begun.append(name)
                    now.add(name)
                    most.append(len(now))
                    free[name].wait(120)
                    time.sleep(0.05)
                    now.discard(name)
        threads = [threading.Thread(target=work, args=(name,)) for name in names]
        for n, thread in enumerate(threads):
            thread.start()
            until = time.time() + 60
            while (len(begun) < min(n + 1, 2) or len(told) < n - 1) and time.time() < until:
                time.sleep(0.01)
        self.assertEqual((set(begun), told), ({"one", "two"}, ["Waiting for a place. In front: one, two", "Waiting for a place. In front: one, two, three"]))
        with self.assertRaisesRegex(TimeoutError, "busy with other big tasks: one, two, three, four. Nothing was started"), turns.turn(turns.BIG, "five", patience=0):
            pass
        with turns.turn(turns.SMALL, "another line"):
            pass
        for n, name in enumerate(names):  # one place after the other: of two that get theirs in the same moment, either may be the first to say so
            free[name].set()
            until = time.time() + 60
            while len(begun) < min(n + 3, 4) and time.time() < until:
                time.sleep(0.01)
        for thread in threads:
            thread.join(60)
        self.assertEqual((begun[2:], max(most)), (["three", "four"], 2))
        self.assertEqual([*self.home.rglob("*.ticket")], [])

    def test_a_program_that_was_closed_keeps_nobody_waiting(self):
        (self.home / "limits.ini").write_text("[big tasks]\nat once = 1\n", "utf-8")
        code = "import sys, time; sys.path.insert(0, sys.argv[1]); import turns; from pathlib import Path; turns.main_folder = lambda: Path(sys.argv[2])\nwith turns.turn(turns.BIG, 'gone'):\n    print('in', flush=True); time.sleep(60)"
        with subprocess.Popen([sys.executable, "-c", code, str(HERE), str(self.home)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True) as other:
            self.assertEqual(other.stdout.readline().strip(), "in")
            with self.assertRaisesRegex(TimeoutError, "gone"), turns.turn(turns.BIG, "me", patience=0):
                pass
            other.kill()
        with turns.turn(turns.BIG, "me", patience=5):
            self.assertEqual(len([*self.home.rglob("*.ticket")]), 1)

    def test_a_program_in_its_turn(self):
        done = turns.run([sys.executable, "-c", f"import os; print(os.environ['{turns.WITHIN}'], 'ä'.encode()); raise SystemExit(3)"], "a check", 60, self.home, turns.SMALL)
        self.assertEqual((done.returncode, done.stdout.split()[0], done.waited < 5), (3, "1", True))
        with self.assertRaises(subprocess.TimeoutExpired):
            turns.run([sys.executable, "-c", "import time; time.sleep(60)"], "too long", 1)
        self.assertEqual([*self.home.rglob("*.ticket")], [])

    def test_no_more_of_the_processor_than_allowed(self):
        code = "import sys, time; sys.path.insert(0, sys.argv[1]); import turns\nprint(turns.cap(None, 1)); end = time.time() + 2\nwhile time.time() < end: pass\nprint(time.process_time())"
        good, used = subprocess.run([sys.executable, "-c", code, str(HERE)], capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL).stdout.split()
        if good != "True":
            self.skipTest("Only Windows can limit a program")
        self.assertLess(float(used), 1)  # without a limit about 2
        self.assertFalse(turns.cap(None, 0))

    def test_what_has_a_limit_is_not_started_at_low_priority_too(self):
        """Such a program waited 42 seconds for its first tenth of one, while half of the processor stood idle"""
        with mock.patch.object(turns, "NO_WINDOW", 0x8000000):
            self.assertEqual((turns.beside(25), turns.beside(0), turns.beside(None)), (0x8000000, 0x8004000, 0x8004000))
        with mock.patch.object(turns, "NO_WINDOW", 0):  # Linux knows no such number
            self.assertEqual((turns.beside(25), turns.beside(0)), (0, 0))

    def test_a_limit_within_another_one_is_no_part_of_it(self):
        """The checks run in their turn, with a quarter of the processor, and set the same limit once more. That was a sixteenth: all of it took four times as long"""
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import turns\nwhole = turns.limited() or 100\n"
                "for part in (0.5, 0.5, 0.8, 0.1): print(turns.cap(None, whole * part), round(turns.limited() / whole, 3), turns.innermost())")
        said = subprocess.run([sys.executable, "-c", code, str(HERE)], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.splitlines()
        if not said or said[0].startswith("False"):
            self.skipTest("Only Windows can limit a program")
        self.assertEqual(said, ["True 0.5 50.0", "True 0.5 50.0", "True 0.5 50.0", "True 0.1 20.0"])  # the last one is a fifth of the half
        one = turns.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import turns; print(turns.cap(None, 5), turns.limited())", str(HERE)], "a check", 60, self.home, turns.SMALL)
        self.assertEqual(one.stdout.split(), ["True", str(float(min(turns.limits(turns.SMALL).percent, turns.limited() or 100)))])


if __name__ == "__main__":
    unittest.main()
