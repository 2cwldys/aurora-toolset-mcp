"""Removes the temp folders that the toolset leaves in the modules folder, but only those of toolsets that we started.

The toolset unpacks a module to modules/temp0, temp1 and so on, and never deletes the folder. Each one is written down when it
appears, with the moment it was made, so a folder of the user's own toolset is never mistaken for ours.
"""
import json
import os
import re
import shutil
import stat
import threading
import time
from pathlib import Path


def writable_then_again(action, path, _error):
    """OneDrive marks folders read-only, which stops Windows from deleting them."""
    try:
        os.chmod(path, stat.S_IWRITE)
        action(path)
    except OSError:
        pass  # in use: next time


class Leftovers:
    def __init__(self, modules, notes):
        self.modules, self.notes = Path(modules), Path(notes)
        self.before, self.module = set(), ""

    def folders(self):
        """{name: when it was made}"""
        if not self.modules.is_dir():
            return {}
        return {p.name: p.stat().st_birthtime_ns for p in self.modules.iterdir()
                if re.fullmatch(r"temp\d+", p.name) and p.is_dir() and not p.is_symlink()}

    def ours(self):
        """{name: [when it was made, the module it holds]}"""
        try:
            known = {name: value if isinstance(value, list) else [value, ""]
                     for name, value in json.loads(self.notes.read_text("utf-8")).items()}
        except (OSError, ValueError):
            return {}
        now = self.folders()
        return {name: value for name, value in known.items() if now.get(name) == value[0]}

    def watch(self, module="", seconds=60):
        """Call right before starting the toolset on that module. Notes the folder it makes."""
        self.module = str(module)
        self.before = set(self.folders())
        threading.Thread(target=self._watch, args=(seconds,), daemon=True).start()

    def _watch(self, seconds):
        end = time.time() + seconds
        while time.time() < end and not self.note():
            time.sleep(0.5)

    def note(self):
        new = {n: [made, self.module] for n, made in self.folders().items() if n not in self.before}
        if new:
            self.notes.parent.mkdir(parents=True, exist_ok=True)
            self.notes.write_text(json.dumps({**self.ours(), **new}), "utf-8")
        return new

    def all_saved(self, name, module):
        """Was the module saved after the last change in its folder? Then nothing in the folder can be missing."""
        if not str(module):  # which one it was isn't known, and a path of no words is the folder where we work
            return False
        try:
            return max(p.stat().st_mtime for p in (self.modules / name).iterdir()) <= Path(module).stat().st_mtime + 1
        except (OSError, ValueError):
            return False

    def put_by(self, backups, most=3):
        """Copies what the toolset offers to recover, if the folder is of a toolset that we started -> the copy, or None: then only the user knows what it is"""
        full = {name: made for name, made in self.folders().items() if any((self.modules / name).iterdir())}
        last = max(full, key=full.get, default="")
        if not last or last not in self.ours():
            return None
        copy = Path(backups) / f"not_closed_{time.strftime('%Y%m%d_%H%M%S')}"
        shutil.copytree(self.modules / last, copy, dirs_exist_ok=True)
        for old in sorted(Path(backups).glob("not_closed_*"))[:-most]:
            shutil.rmtree(old, onexc=writable_then_again)
        return copy

    def clean(self, keep_last=False):
        """Call only while no toolset runs. keep_last leaves the newest folder that still has files: after a crash it holds
        work that was never saved, unless the module was saved after it. -> names removed"""
        ours, gone = self.ours(), []
        full = [n for n in sorted(ours, key=ours.get) if any((self.modules / n).iterdir())]
        for name in ours:
            if keep_last and full and name == full[-1] and not self.all_saved(name, ours[name][1]):
                for path in (self.modules / name, *(self.modules / name).iterdir()):
                    try:
                        os.chmod(path, stat.S_IWRITE)  # or the toolset fails to remove it after "recover it?" No
                    except OSError:
                        pass
            else:
                shutil.rmtree(self.modules / name, onexc=writable_then_again)
                if not (self.modules / name).exists():
                    gone.append(name)
        if self.notes.exists():
            self.notes.write_text(json.dumps(self.ours()), "utf-8")
        return gone
