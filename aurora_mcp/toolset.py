"""The Aurora toolset, the first of the editors (editors.py): how it starts, gets ready and closes, and what it leaves behind. What is done in it stands elsewhere: one action at a time in driver.py, whole
pieces of work in jobs.py, and how its windows are found, read and pressed in background.py. Engine."""
import contextlib
import os
import sys
import time
from pathlib import Path

import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import environ

import editors
import jobs
from driver import Driver
from leftovers import Leftovers


class Aurora(editors.Editor):
    name, title, windows = "aurora", "the Aurora toolset", True
    about = "the game's own editor for modules, worked in the background: you can watch it, take over by hand at any time, and its windows can do everything"

    @staticmethod
    def exe():
        return Path(os.environ.get("AURORA_TOOLSET") or environ.get_install_directory() / "bin" / "win32" / "nwtoolset.exe")

    @staticmethod
    def hands(mouse=False):
        """What finds its windows and works in them, in the background or with the mouse of the user. It is imported when it is needed, for only Windows has it"""
        if mouse:
            from toolset_window import ToolsetWindow
            return ToolsetWindow
        from background import BackgroundWindow
        return BackgroundWindow

    @staticmethod
    def leftovers(data):
        """The folders into which it unpacks a module, and which it never deletes"""
        return Leftovers(environ.resolve_alias(environ.Alias.MODULES), Path(data) / "temp_folders.json")

    def lacking(self):
        if sys.platform != "win32":
            return "The Aurora toolset is a program for Windows, and this server runs without Wine."
        try:
            exe = self.exe()
        except OSError as err:
            return f"The Aurora toolset wasn't found, for the game itself wasn't: {err}."
        return "" if exe.is_file() else f"nwtoolset.exe isn't at {exe}. Set AURORA_TOOLSET to its full path."

    def running(self):
        return bool(self.hands()._find_pid())

    def holds(self, module):
        return sys.platform == "win32" and self.hands().holds(module.stem)

    def shows(self, session):
        return self.running() and session.desktop.shows_module(session.module.stem)

    def opened(self, module, data, attach=False, mouse=False):
        exe = self.exe()
        if not attach:
            self.leftovers(data).clean(keep_last=True)
            self.leftovers(data).watch(module)
        window = self.hands(mouse)(exe, module, attach=attach)
        if attach and not window.shows_module(module.stem):
            raise editors.NotThere(f"The open toolset doesn't show {module.stem} in its title, so it may have the original or another module open. Nothing was touched. Titles: {window.titles()}")
        return Driver(window, module, data)

    def ready(self, session):
        return jobs.ready(session.desktop, len(session.areas()), session.module.stem)

    def cut_off(self, session, asked):
        """No small model finds its way out of this window, and nothing is lost: what the toolset throws away is kept"""
        if "No" in asked[2] and "did not close properly" in f"{asked[0]} {asked[1]}" and "not_closed_" not in session.opening and (copy := self.leftovers(session.log_file.parent).put_by(session.backups)):
            session.act("button", {"text": "No", "number": 1})
            return copy

    def jobs(self, session, tileset, fit):
        return jobs.Jobs(session, tileset, fit)

    def closed(self, session, keep):
        try:
            return session.desktop.close(keep)
        except RuntimeError:
            if not session.desktop.faults:
                raise
            with contextlib.suppress(RuntimeError):
                session.mended()  # for the logbook
            session.desktop.stop()  # it stumbled while it closed, and hangs. All is saved, or not wanted
            return "none, for it stumbled over a fault of its own and was stopped"

    def gone(self, session):
        for _ in range(20):
            if not type(session.desktop)._find_pid():
                self.leftovers(session.log_file.parent).clean()
                return True
            time.sleep(0.25)
        return False


Driver.editor = Aurora()
editors.EDITORS.insert(0, Driver.editor)  # the first is the usual one, whoever was imported before
