"""What a key is for: "the key of the cage", "the key to the cellar door". It gets a lock that this key opens. A cage with somebody in it is four sides of bars, none of which was ever a door: its front becomes one, and
it goes away when somebody opens it. For stash.py, library "levels"."""
import math
import re
from pathlib import Path

from nwn import gff

import creatures
import yardstick

OPENS = r"key\s+(?:of|to|for)\s+(?:the|an?|his|her|their|its)\s+(?P<lock>(?:(?![\w'-]+\s+(?:and|on|with|in|from)\b)[\w'-]+\s+)?(?!(?:and|on|with|in)\b)[\w'-]+)"
FRONT, LID = "x0_cagewall", "x0_cagetop"  # the pieces of a cage that somebody is in, see cages.py
AHEAD = 0.93  # meters from the middle of a cage to its front
SCRIPT = "au_free"
CODE = Path(__file__).with_name("au_free.nss")


def code_of(one):
    return str(one.get("TemplateResRef", "")).lower()


def front_of(root, lid):
    """The side of an open cage that looks into the room"""
    x, y = yardstick.spot(lid)
    turn = float(lid.get("Bearing", 0))
    goal = (x + AHEAD * math.sin(turn), y - AHEAD * math.cos(turn))
    sides = [one for one in root.get("Placeable List") or () if code_of(one) == FRONT and math.dist(yardstick.spot(one), (x, y)) < 1.5]
    return min(sides, key=lambda one: math.dist(yardstick.spot(one), goal), default=None)


def of_that_name(root, words):
    """The door, cage or chest of an area that these words name, or None"""
    last = re.escape(re.sub(r"(?<=\w{3})s$", "", words.lower().split()[-1]))
    more = {word for word in re.findall(r"[a-z]{3,}", words.lower())}
    named = lambda one: f"{yardstick.name_of(one)} {one.get('Tag', '')}".lower().replace("_", " ")
    doors, things = root.get("Door List") or (), root.get("Placeable List") or ()
    fits = [*(one for one in doors if re.search(r"\b(?:door|gate|portal)", words, re.I)), *(one for one in things if re.search(rf"\b{last}", named(one)))]
    best = max(fits, key=lambda one: (len(more & {*re.findall(r"[a-z]{3,}", named(one))}), code_of(one) == LID), default=None)  # the first of those that fit best
    return best if best is None or code_of(best) != LID else front_of(root, best) or best


def lock(root, words, code, level, scripts):
    """That thing is locked now -> (the tag its key has, what to say). scripts gets what it needs"""
    tag = f"KEY_{re.sub(r'[^a-z0-9]+', '_', words.lower())}_{code}"[:32].upper()
    one = of_that_name(root, words)
    if one is None:
        return tag, f"  NOTHING THERE HAS THAT LOCK: this area has no {words}. Whatever gets the tag {tag} as its key is opened by it"
    if str(one.get("KeyName", "")) and int(one.get("Locked", 0)):
        return str(one["KeyName"]), f"  It opens the {words}"
    one["Locked"], one["Lockable"], one["KeyName"], one["AutoRemoveKey"] = gff.Byte(1), gff.Byte(1), gff.CExoString(tag), gff.Byte(0)
    one["OpenLockDC"] = gff.Byte(min(100, 18 + 2 * level))
    if one in (root.get("Placeable List") or ()):
        one["HasInventory"], one["Useable"], one["Static"] = gff.Byte(1), gff.Byte(1), gff.Byte(0)  # only what has an inside can be opened
    if code_of(one) == FRONT:
        one["LocName"], one["OnOpen"] = creatures.text("Cage Door"), gff.ResRef(SCRIPT)
        scripts[SCRIPT] = CODE.read_text("utf-8")
        return tag, f"  It opens the {words}: its front is locked now (lock {18 + 2 * level}), and goes away when somebody opens it"
    return tag, f"  It opens the {words}, which is locked now (lock {18 + 2 * level})"
