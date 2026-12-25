"""Windows in which the toolset asks something, as its server tells of them (popups.describe), and what is done with one that nobody knows"""
import ast
import re
from typing import NamedTuple

WAITING = re.compile(r"A WINDOW IS WAITING FOR AN ANSWER: ('(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"): (.*)", re.S)
BEST = re.compile(r"\s*Best: press_button\(['\"]([^'\"\n]+)['\"]\)\.?")
PRESS = re.compile(r"press_button\(['\"]([^'\"\n]+)['\"]\)")
CUT_OFF = re.compile(r"Not finished|Nothing was (?:done|saved|made)|NOT SAVED", re.I)  # so the tools say that a question came in between
LOSES = re.compile(r"delet|overwrit|replac|\b(?:lose|loses|lost|loss|undo|undone|erase|remove|throw)|discard|destroy|already exists|recover|did not close properly", re.I)
SAVES = re.compile(r"\bsave\b.{0,60}\bchange|\bchange.{0,60}\bsave\b|has been (?:modified|changed)|unsaved", re.I | re.S)
MOST = 6  # questions one after another, then something is wrong


class Window(NamedTuple):
    title: str
    words: str
    buttons: list
    meaning: str  # what the server knows about it
    best: str = ""  # the button that nearly always fits, if the server knows one

    @property
    def loses(self):
        """Something could be gone for good: only the user may want that"""
        return bool(LOSES.search(self.words) or LOSES.search(self.title))

    @property
    def saves(self):
        """It only asks whether the work shall be kept. The 9B said No to that"""
        return bool(SAVES.search(self.words)) and not self.loses and self.careful.lower().replace("&", "") in ("yes", "save")

    @property
    def careful(self):
        """The button after which nothing is lost"""
        there = {button.lower().replace("&", ""): button for button in self.buttons}
        first = ("yes", "save") if SAVES.search(self.words) and not LOSES.search(self.words) else ("cancel", "yes") if re.search("recover|did not close properly", self.words, re.I) else ()  # No there deletes the backup
        return next((there[name] for name in (*first, "cancel", "no", "abort", "close", "ok") if name in there), self.buttons[-1])

    def named(self, said):
        """The button that somebody means, or nothing"""
        plain = lambda text: re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()
        return next((button for button in self.buttons if plain(button) == plain(said)), "")

    def question(self, doing, wish):
        """For a model that knows nothing else of it"""
        return ("The toolset stopped in the middle of its work, for it asks something in a window. You decide which button is pressed.\n"
                f"What was being done: {doing}\nWhat the user wished: {wish[:600]}\n\nTHE WINDOW {self.title!r} says: {self.words[:1200]}\n" + (f"What is known about it: {self.meaning}\n" if self.meaning else "")
                + f"Its buttons: {', '.join(self.buttons)}\n\nTake the button that keeps the user's work and what was just made, and lets the work go on. Never delete, overwrite or lose something that the user "
                "didn't speak of.")


def read(text):
    """The Window that an answer of the server tells of, or None"""
    if not (found := WAITING.search(text or "")):
        return None
    lines = found[2].split("\n")
    at = next((n for n, line in enumerate(lines) if line.startswith("Buttons:")), None)
    if at is None:
        buttons, words = PRESS.findall(found[2]), PRESS.split(found[2])[0]
    else:
        buttons, words = PRESS.findall(lines[at]) or [one.strip() for one in lines[at][8:].split(",") if one.strip()], "\n".join(lines[:at])
    meaning = next((line[8:].strip() for line in lines if line.startswith("Meaning:")), "")
    best = BEST.search(meaning)
    return Window(ast.literal_eval(found[1]), " ".join(words.split()), list(dict.fromkeys(buttons)), BEST.sub("", meaning), best[1] if best and best[1] in buttons else "") if buttons else None


async def let_go(call, text=""):
    """No question stays open when nobody goes on: each gets its careful button. call(tool, its arguments) -> the answer's text. -> [what was asked and pressed]"""
    did, text = [], text or await call("wait", {"seconds": 0})
    while (window := read(text)) and len(did) < MOST:
        did.append(f"{window.words!r}: {window.careful}")
        text = await call("press_button", {"text": window.careful})
    return did
