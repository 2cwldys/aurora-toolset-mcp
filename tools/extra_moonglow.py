"""The Moonglow toolset as a second pair of eyes: another program for the same modules, written from nothing, free like this project (GPLv3). Its mg.exe works without a window (extras.py fetches it).

It reads a module as strictly as the game does, finds what is missing or can't be right, and saves it once and compares. What it writes for itself stays in the folder moonglow/ beside this file. Your
modules and haks are only read. Its window is never opened, and the server of the game never started from here."""
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

import extras
import turns
from extras import NotThere, Piece, Problem

PATIENCE = 600  # seconds for one check: a module with many large haks takes a while
MOST = 40  # lines of one sort in an answer for people


class Moonglow(extras.Extra):
    name, title, about = "moonglow", "Moonglow", "Another toolset for the same modules. It checks what was built, without a window"

    def pieces(self, size=""):
        one = self.pinned["program"]
        return [Piece(f"https://github.com/{self.pinned['repository']}/releases/download/{self.pinned['version']}/", one["file"], one["size"], one["checksum"], "program")]

    def newest(self):
        return extras.newest_release(self.pinned["repository"], self.pinned["program"]["newer"])

    def program(self, folder="program"):
        return next(iter(sorted((self.home / folder).rglob("mg.exe"))), None)

    # ---- asking it ----
    def ask(self, *words, folder="program", timeout=PATIENCE, before=()):
        """One command of mg.exe -> what it says, taken apart. That there is something wrong with a module is an answer, too, and no fault"""
        if not (program := self.program(folder)):
            raise NotThere(f"Moonglow isn't here yet. It would be {self.told()}.")
        own = self.home / "data"
        own.mkdir(parents=True, exist_ok=True)
        old = os.environ.get("MOONGLOW_DATA_DIR")
        os.environ["MOONGLOW_DATA_DIR"] = str(own)  # or it keeps its notes among the user's own of the window
        try:
            done = self.started([program, *before, "--json", *words], f"Moonglow: {words[0]}", timeout=timeout, folder=own, kind=turns.SMALL)
        finally:
            os.environ.pop("MOONGLOW_DATA_DIR") if old is None else os.environ.update(MOONGLOW_DATA_DIR=old)
        try:
            said = json.loads(done.stdout)
        except ValueError:
            raise Problem(f"Moonglow gave no answer: {(done.stderr or done.stdout).strip()[:400] or f'it ended with {done.returncode}'}") from None
        if isinstance(said, dict) and said.keys() == {"error"}:
            raise Problem(f"Moonglow: {said['error']}")
        return said

    def places(self):
        """Where the game and the user's own folder are, as this project found them"""
        return [word for option, name in (("--root", "NWN_ROOT"), ("--user-dir", "NWN_HOME")) if (there := os.environ.get(name)) for word in (option, there)]

    def verify(self, module, skip=(), folder="program"):
        """What it finds in a module -> {"errors", "warnings", "missing", "findings"}"""
        return self.ask("verify", module, *(part for one in skip for part in ("--skip", one)), folder=folder, before=self.places())

    def kept_whole(self, module, folder="program"):
        """It opens the module, saves a copy of it, reads that back and compares everything -> what it says about it"""
        with tempfile.TemporaryDirectory(prefix="moonglow_", ignore_cleanup_errors=True) as own:  # never the module itself, whatever another version of it may do
            copy = Path(own) / Path(module).name
            shutil.copyfile(module, copy)
            return self.ask("roundtrip", copy, folder=folder, before=self.places())

    def works(self, folder):
        began = time.monotonic()
        self.ask("checks", folder=folder, timeout=120)
        return time.monotonic() - began

    def module(self, name):
        """A module by its whole path, or by its name in the user's own folder of the game"""
        own = Path(os.environ.get("NWN_HOME") or ".", "modules")
        for one in (Path(name), own / name, own / f"{name}.mod"):
            if one.is_file():
                return one.resolve()
        raise Problem(f"There is no module '{name}' in {own}. Give its name as the toolset shows it, or its whole path.")

    def used(self, words):
        import find_game  # noqa: F401  it looks for the game and the user's own folder, and tells places() by the environment
        return plainly(self.verify(module := self.module(words)), module.name)


def plainly(found, module):
    """The answer of a check, for somebody who reads it: what is wrong first, each in a line of its own"""
    rows = [(one["severity"] == "error", f"{one['resource']}{', ' + one['at'] if one.get('at') else ''}: {one['message']}") for one in found.get("findings", ())]
    rows += [(one["severity"] == "error", f"{one['from']}{', ' + one['path'] if one.get('path') else ''}: {one['target']} is missing") for one in found.get("missing", ())]
    if not rows:
        return f"Moonglow found nothing wrong in {module}."
    faults = sorted({text for bad, text in rows if bad})
    hints = sorted({text for bad, text in rows if not bad} - {*faults})
    out = [f"Moonglow read {module}: {len(faults) or 'no'} fault{'s' * (len(faults) != 1)}, {len(hints) or 'no'} hint{'s' * (len(hints) != 1)}."]
    for title, some in (("What is wrong", faults), ("What may be wrong", hints)):
        if some:
            out += [f"{title}:", *(f"  - {text}" for text in some[:MOST])] + ([f"  ... and {len(some) - MOST} more"] if len(some) > MOST else [])
    return "\n".join(out)


here = Moonglow()
