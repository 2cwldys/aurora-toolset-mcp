"""Putting the finished work into the user's own module: only after they tested it, and never without a backup."""
import json
import os
import shutil
import time
from pathlib import Path

import stage
from copies import back_up
from module_check import ModuleCheck, read_module


def stamp(path):
    return [path.stat().st_mtime_ns, path.stat().st_size]


class Original:
    def __init__(self, module, data, opt_out):
        """module: path of the original or of its _agent copy. opt_out: folder where the user may put dont_ask.txt."""
        module = Path(module).resolve()
        self.original = module.with_name(module.stem.removesuffix("_agent") + ".mod")
        self.copy = module.with_name(self.original.stem + "_agent.mod")
        self.data, self.opt_out = Path(data), Path(opt_out)
        self.file = self.data / "originals.json"

    def known(self):
        """original: how it was when the copy was made or put back. asked: the copy the user was asked about."""
        try:
            return json.loads(self.file.read_text("utf-8"))
        except (OSError, ValueError):
            return {}

    def remember(self, **what):
        everything = self.known()
        everything[str(self.copy)] = what
        self.data.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(everything, indent=1), "utf-8")

    def may_skip(self):
        return any(self.opt_out.glob("dont_ask*"))  # Explorer hides endings, so dont_ask.txt.txt counts too

    def state(self):
        """How the two are, for whoever shows it: which file is worked in, how many of its parts the user's own module has not or otherwise, and whether that one was changed since the copy was made. None:
        nobody knows. A module that was made new here is the user's own one, and has no copy"""
        both = self.copy.is_file() and self.original.is_file()
        theirs, ours = (read_module(path) if both else {} for path in (self.original, self.copy))
        was = self.known().get(str(self.copy), {}).get("original")
        return {"folder": str(self.original.parent), "own": self.original.name, "copy": self.copy.name if both else "", "new": len({name for name in {*theirs, *ours} if theirs.get(name) != ours.get(name)}),
                "changed": (stamp(self.original) != was if was else None) if both else False}

    def replace(self, user_said=None, by_hand=False):
        """-> what happened, or the question that comes first. by_hand: the user does it themselves, in a window that shows what happens. What somebody has changed meanwhile isn't written over then, and
        the version before also stays beside it, where they look for it"""
        for path in (self.original, self.copy):
            if not path.is_file():
                raise ValueError(f"{path} doesn't exist, so there is nothing to replace.")
        ModuleCheck(self.copy).files()  # a damaged copy stops here
        mine = self.known().get(str(self.copy), {})
        now, theirs = stamp(self.copy), stamp(self.original)
        untouched = mine.get("original") == theirs
        if by_hand and mine.get("original") and not untouched:
            raise ValueError(f"{self.original.name} was changed after it was opened here, so nothing is written over it. All that was made here is in {self.copy.name}")
        agreed = bool((user_said or "").strip()) and mine.get("asked") == [now, theirs]
        if not agreed and not (self.may_skip() and untouched):
            self.remember(original=mine.get("original"), asked=[now, theirs])
            return self.question(untouched, "original" in mine and mine["original"] is not None, bool(user_said))
        back_up(self.original, self.data / "backups")
        fresh, beside = self.original.with_name(self.original.name + ".partial"), self.original.with_name(f"{self.original.stem}_before_{time.strftime('%Y-%m-%d_%H-%M-%S')}.BackupMod")
        try:
            if by_hand:
                shutil.copy2(self.original, beside)
            shutil.copy2(self.copy, fresh)
            stage.patient(lambda: os.replace(fresh, self.original))
        except OSError as err:
            fresh.unlink(missing_ok=True)
            raise RuntimeError(f"{self.original.name} was not changed: {err}. It may be open in the game or a toolset.") from err
        self.remember(original=stamp(self.original))
        return (f"REPLACED: {self.original} now holds the work from {self.copy.name}. The version before is in "
                f"{f'{beside.name}, beside it' if by_hand else self.data / 'backups'}. Tell the user both.")

    def question(self, untouched, known, answered):
        text = "NOTHING WAS CHANGED YET. "
        if answered:
            text += "One of the two files changed since the user was asked, or they were not asked yet. "
        text += (f"Ask the user, and wait for their answer: have they played {self.copy.name} in the game, is everything fine, "
                 f"and may it replace their {self.original.name}? ")
        if not untouched:
            text += (f"Also tell them: {self.original.name} was changed after the copy was made, and those changes would be lost. "
                     if known else f"Also tell them: it isn't known whether {self.original.name} was changed after the copy was "
                     "made; such changes would be lost. ")
        return text + ("The version before is kept as a backup. Only after a clear yes to all of it, call this again with "
                       "user_said = their own words. Don't save the module in between.")
