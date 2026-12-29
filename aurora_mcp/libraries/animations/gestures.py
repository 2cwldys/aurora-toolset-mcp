"""The movements of this library, each in a file of its own in movements/: by what words it is called, who made it, what is held, how long it takes, and its moments in the words of postures.py.
Whoever has made one adds a file. A sentence such as "sweeps the floor slowly" finds the right one"""
import functools
import re
from pathlib import Path
from typing import NamedTuple

import postures
import puppet

FOLDER = Path(__file__).with_name("movements")
PACE = {r"twice as fast|very (?:fast|quick(?:ly)?)": 2.0, r"(?:a (?:bit|little) )?(?:faster|quicker|fast|quickly|hastily|in a hurry)": 1.4, r"half as fast|very slow(?:ly)?": 0.5, r"(?:a (?:bit|little) )?(?:slower|slowly|slow|calmly|gently)": 0.7}
LEFT = r"(?:with (?:the|its|her|his|their) left(?: hand)?|left[- ]handed)"


class Sheet(NamedTuple):
    """One movement as it was written"""
    name: str
    words: tuple      # patterns of how people call it
    by: str           # who made it, and under which license
    holds: str = ""   # what belongs into the hands
    long: float = 2.0
    loops: bool = True
    hits: tuple = ()  # when something is hit
    moments: tuple = ()  # (time, words)
    life: str = ""    # what the library "life" calls the same, see doing.py

    @property
    def shaft(self):
        """Whether both hands hold one thing all the time"""
        told = [words for _, words in self.moments if "hand" in words]
        return bool(told) and all("hold the shaft" in words for words in told)


def read(name, text):
    """A sheet from its file. Raises ValueError with what is wrong in it"""
    said, moments = {}, []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.split("#")[0].strip()
        if hit := re.fullmatch(r"(\d+(?:\.\d+)?)\s*:\s*(.*)", line):
            moments.append((float(hit[1]), hit[2]))
        elif hit := re.fullmatch(r"([a-z]+)\s*:\s*(.+)", line):
            said[hit[1]] = hit[2]
        elif line:
            raise ValueError(f"{name}, line {n}: neither \"NAME: ...\" nor \"SECONDS: a pose\": {line}")
    if missing := [one for one in ("called", "by") if one not in said]:
        raise ValueError(f"{name} doesn't say {' and '.join(missing)}")
    if unknown := set(said) - {"called", "by", "holds", "long", "once", "hits", "life"}:
        raise ValueError(f"{name}: nothing is called {', '.join(sorted(unknown))}")
    times = [time for time, _ in moments]
    if not times or times[0] != 0 or times != sorted(set(times)):
        raise ValueError(f"{name}: the first moment is at 0, and each later one after the one before")
    long = float(said.get("long", max(2.0, times[-1])))
    if times[-1] > long:
        raise ValueError(f"{name}: it ends at {long:g} s, before its last moment")
    return Sheet(name, tuple(one.strip() for one in said["called"].split(",")), said["by"], said.get("holds", ""), long, "once" not in said, tuple(float(one) for one in said.get("hits", "").split()), tuple(moments), said.get("life", ""))


@functools.lru_cache(1)
def every():
    return {file.stem: read(file.stem, file.read_text("utf-8")) for file in sorted(FOLDER.glob("*.txt"))}


def acted(sheet, bones):
    """-> [(time, Pose)]. Raises ValueError with the words that nobody understands"""
    actor, out = postures.Actor(bones), []
    for time, words in sheet.moments:
        try:
            out.append((time, actor.told(words)))
        except postures.Unsaid as err:
            raise ValueError(f"At {time:g} s: \"{err}\" says nothing of a pose. {HOW}") from None
    return out


HOW = ("Say where the hands are (right hand at the mouth, both hands on the hips, left hand above the head 0.1 lower, right hand 0.2 right and 0.5 ahead and 1.1 up), what they hold (the hammer points up, hold the shaft, and an empty hand: right hand points ahead), "
       "the elbows (elbows out 60, right elbow ahead 40), the back (bends 20, leans left 5, twists right 10), the head (looks down 20 and left 10) and the legs (feet apart, left foot ahead, kneels, crouches)")


def mirrored(pose):
    """The same with the other hand"""
    flip = lambda spot: (-spot[0], *spot[1:]) if spot else spot
    foot = lambda one: (-one[0], one[1], one[2], -one[3])
    return pose._replace(hips=flip(pose.hips), turn=-pose.turn, lean=-pose.lean, twist=-pose.twist, look=(-pose.look[0], pose.look[1]), right=flip(pose.left), left=flip(pose.right), elbows=pose.elbows[::-1],
                         fore=pose.fore[::-1], holds=flip(pose.guides), guides=flip(pose.holds), fist=flip(pose.other), other=flip(pose.fist), feet=(foot(pose.feet[1]), foot(pose.feet[0])), toes=pose.toes[::-1])


def meant(words):
    """The sheet of what was said, or None. The longest words that fit win. Its own name alone is enough, also where it means other things in a sentence, as a bow does"""
    if alone := next((sheet for name, sheet in every().items() if re.fullmatch(rf"{name}(?:e?s)?", words.strip(" .!"), re.I)), None):
        return alone
    found = [(len(hit[0]), name) for name, sheet in every().items() for one in sheet.words if (hit := re.search(rf"\b(?:{one})\b", words, re.I))]
    return every()[max(found)[1]] if found else None


def pace_of(words):
    return next((much for pattern, much in PACE.items() if re.search(rf"\b(?:{pattern})\b", words, re.I)), 1.0)


assert set(puppet.SIDES) == {"right", "left"}
