"""The user's word holds, whatever an agent makes of it. Engine.

After the stop key nothing goes on until the user themself has said how: go on, something else, or the last step back. And with "yes: button" in settings.txt only their own click makes anything.
Their own word is a button or a line on the preview page, the question that their program shows them (elicitation), tell.cmd, and what the program of a local agent sends along because they typed it.
What an agent says that they said counts as long as "yes: chat" stands there, but never if it comes sooner than anybody can read and answer. This holds against an agent that is in a hurry or
misunderstands. It is no wall against a program that attacks: whoever may write any file here can change settings.txt as well."""
import contextlib
import re
import shutil
import threading
import time
from pathlib import Path
from typing import Literal, NamedTuple

from pydantic import BaseModel, Field

import settings

STILL = {"resume", "guide", "look_up"}  # what may be called while everything is stopped: it only reads
SOON = {"stop": 6.0, "yes": 4.0}  # seconds in which nobody has read what an agent told them, thought about it, answered, and been read by the agent. Tests and trials set it to nothing
TRIES = 3  # so often an agent may bring words too soon. After that only the user's own click counts for this question
WAITS = 50  # seconds that a tool waits for a click. Some programs give a tool a minute
PAUSE = 240  # seconds: so long a click counts for work by hand that goes on
ANSWERS = {"on": "Go on", "back": "Take the last step back", "other": "Something else"}
FREE = {"resume", "fast_mode", "mobile_mode", "look", "list_controls", "wait", "scroll", "move_camera", "fit_view", "calibrate_view", "read_script", "read_lists", "read_form", "read_table",
        "read_choices", "save_preview", "clear_previews", "start_recording", "stop_recording", "save_module", "verify_script", "verify_custom_content", "list_custom_content", "check_haks",
        "preview", "model_for_blender", "save_skill", "world", "prefer", "save_note"}  # they change nothing of what the user has made. A tool that nobody sorted needs a click: see test_held.py
EACH = {"open_module", "close_toolset", "update_original"}  # what may throw something away or replaces the user's own: each time a click of its own
THE_BACK = r"\b(?:the|his|her|its|their|my|your|a) back\b"  # "put a chest in the back" takes nothing back
ELSEWHERE = r" (?:to|into|in|at|on|onto|from|under|behind|with)\b(?! (?:how|what|before|the way|where|as)\b)"  # neither does "bring the crate back to the harbor"
BACK = re.compile(rf"\b(?:(?:take|put|bring|give|turn|roll)\b(?:(?!{THE_BACK}).){{0,30}}\bback\b(?! ?(?:room|door|wall|yard|row|side)s?\b)(?!{ELSEWHERE})|undo\b|revert\b|reverse (?:it|that|the)\b|back to (?:how|what) it was\b)", re.I)
NOT_BACK = re.compile(r"\b(?:don'?t|do not|never|no need to|without)\b.{0,20}\b(?:tak|put|bring|undo|revert|revers|roll|turn)", re.I)
ON = re.compile(r"\s*(?:ok(?:ay)?|yes|yep|sure|fine|please|now|alright|go|carry|keep|just|you|may|can|\W)*\b(?:go on|continue|carry on|keep going|proceed|resume|go ahead|as before)\b[\s.!,a-z]{0,20}$", re.I)


class Now(BaseModel):
    """What the user's program asks them after a stop"""
    answer: Literal["Go on", "Take the last step back", "Something else"] = Field(title="What now?")
    words: str = Field(default="", title="What shall be different? (if you like)")


class Yes(BaseModel):
    """What it asks them when only their own click counts"""
    answer: Literal["Yes", "No"] = Field(title="May it?")


class Word(NamedTuple):
    """What the user said after a stop"""
    choice: str  # on, back or other
    words: str = ""


def only_click():
    """Whether only the user's own click counts as a yes"""
    return settings.of("yes") == "button"


def meant(words):
    """What somebody wants who writes this after a stop -> Word. In doubt it is something else, for the agent to read: nothing is taken back that nobody wanted back"""
    said = " ".join(str(words).split())
    return Word("back" if BACK.search(said) and not NOT_BACK.search(said) else "on" if not said or ON.match(said) else "other", said)


class Hurry:
    """Whether the words that an agent brings can be the user's: nobody answers faster than they read. kind: of SOON"""
    def __init__(self, kind):
        self.kind, self.since, self.tries = kind, time.monotonic(), 0

    def heard(self):
        """The agent has only now heard that it has to ask"""
        self.since = time.monotonic()

    def says(self):
        """The agent brings words of the user -> "" if that can be, or why they don't count"""
        since, need = time.monotonic() - self.since, SOON[self.kind] * (1 + 2 * self.tries)
        if self.tries >= TRIES:
            return f"You brought words {self.tries} times before anybody could have said them. Only the user's own click counts here now."
        if since < need:
            self.tries, self.since = self.tries + 1, time.monotonic()
            return f"That came {since:.1f} seconds after {'you heard of the stop' if self.kind == 'stop' else 'it was shown'}. Nobody reads it, thinks about it and answers in that time."
        return ""


class Stop:
    """Whether the user has stopped everything, and what they said since"""
    def __init__(self):
        self.on, self.during, self.word, self.hurry, self.told, self.came = False, "", None, Hurry("stop"), False, threading.Event()
        self.hears = []  # each is called when it begins, and when the user has said how it goes on: hears(self)

    def begin(self, during=""):
        """The key was pressed, or the mouse was pushed into a corner. during: what was at work"""
        if self.on:
            self.during = self.during or during
            return
        self.on, self.during, self.word, self.hurry, self.told = True, during, None, Hurry("stop"), False
        self.came.clear()
        self.tell()

    def answered(self, choice, words=""):
        """The user's own word. The first one counts, and what they write after it is a wish like any other -> whether this was it"""
        if not self.on or self.word:
            return False
        said = " ".join(str(words).split())
        self.word = Word(choice, said) if choice in ANSWERS else meant(said)
        self.came.set()
        self.tell()
        return True

    def says(self, words):
        """What an agent says that the user said -> "" if it counts, or why it doesn't"""
        if only_click():
            return "Only the user's own click counts here, for so they want it (yes: button, in settings.txt)."
        if why := self.hurry.says():
            return why
        self.word = meant(words)
        return ""

    def refusal(self, tool=""):
        """What an agent hears that calls something else meanwhile"""
        if not self.told:
            self.told = True
            self.hurry.heard()
        return (f"STOPPED: the user stopped you{f', in the middle of {self.during}' if self.during else ''}. {f'{tool} was not done, and nothing' if tool else 'Nothing'} else is, by no other way either, until they "
                "have said how it goes on. Tell them in one or two sentences what is done and what isn't. Then call resume: it asks them, and waits for their own answer.")

    def over(self):
        """It goes on -> what they said"""
        word, self.on, self.word, self.during = self.word, False, None, ""
        self.came.clear()
        self.tell()
        return word

    def tell(self):
        for hear in self.hears:
            with contextlib.suppress(Exception):  # a page that can't be reached undoes no stop
                hear(self)


class Step(NamedTuple):
    """A step that may have changed the module"""
    module: Path
    stamp: tuple  # of the file before it
    what: str     # in words for people
    number: int   # of the preview that was made with it, or 0
    when: float   # when the module had been saved like that


def stamp(file):
    about = file.stat()
    return about.st_mtime_ns, about.st_size


class Before:
    """How the module was before the last step that changed it, for a user who takes it back. One file beside its backups. folder: is called for where they are"""
    def __init__(self, folder):
        self.folder, self.next, self.last, self.seen = folder, None, None, None  # seen: (the module, its stamp) after our last call

    def file(self, module, ending="mod"):
        return Path(self.folder()) / f"{Path(module).stem}_before.{ending}"

    def begins(self, module, what, number=0):
        """A step begins that may change the module"""
        now = stamp(module)
        if self.seen != (module, now):  # another one is open, or somebody else has saved it, such as the user themself: nothing of theirs is ever taken back
            self.last = self.next = None
        if not self.next or self.next[:2] != (module, now) or not self.file(module, "new").is_file():
            self.file(module).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(module, self.file(module, "new"))
        self.next, self.seen = Step(module, now, what, number, module.stat().st_mtime), (module, now)

    def ended(self, module):
        """A call is over, whether it worked or not. If the module is another by now, this was the last step"""
        now = stamp(module)
        if self.next and self.next.module == module and self.next.stamp != now:
            self.file(module, "new").replace(self.file(module))
            self.last, self.next = self.next, None
        self.seen = module, now

    def there(self, module):
        """The step that can be taken back, or None"""
        with contextlib.suppress(OSError):
            if self.last and self.last.module == module and self.file(module).is_file() and self.seen == (module, stamp(module)):
                return self.last
        return None

    def taken(self):
        """It was taken back: there is none before it"""
        self.last = self.next = self.seen = None
