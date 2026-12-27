"""Nothing gets lost. The user's module is never opened, the work is done in a copy beside it, NAME_agent.mod. That copy is backed up each time it is opened, before big changes
and every few minutes of work, and after each save it is looked at: a broken one is replaced by the last that was whole. And it can be put back to how it was some time ago."""
import contextlib
import filecmp
import mmap
import os
import re
import shutil
import struct
import time
import uuid
from pathlib import Path

import content
import footprint
import handover
import whole
from module_check import ModuleCheck

KEEP = 10  # backups of a module: the latest lie close together, the older ones further apart
OFTEN = 300  # seconds of work between two of them
GFF = {2012: "are", 2014: "ifo", 2015: "bic", 2023: "git", 2025: "uti", 2027: "utc", 2029: "dlg", 2030: "itp", 2032: "utt", 2035: "uts", 2038: "fac", 2040: "ute", 2042: "utd", 2044: "utp", 2046: "gic",
       2051: "utm", 2056: "jrl", 2058: "utw"}


def laid(module, there, tries=100):
    """A copy of the module at that place, whole from its first moment on. Two programs may do that with the same module in the same second, and Windows refuses a file that the other one has open just then"""
    part = there.with_name(f"{there.stem}_{uuid.uuid4().hex}.part")
    try:
        for left in range(tries, 0, -1):
            try:
                shutil.copy2(module, part)
                os.replace(part, there)
                return there
            except PermissionError:
                if left == 1:
                    raise
                time.sleep(0.05)
    finally:
        part.unlink(missing_ok=True)


# ---- backups --------------------------------------------------------------------------------------------------------
def kept_of(module, backups):
    """[(when, file)] of all backups of a module, the latest first"""
    named = re.compile(re.escape(Path(module).stem) + r"_(\d{8}_\d{6})\.mod", re.I)
    try:
        found = [(named.fullmatch(file.name), file) for file in Path(backups).iterdir()]
    except OSError:
        return []
    return sorted(((time.mktime(time.strptime(hit[1], "%Y%m%d_%H%M%S")), file) for hit, file in found if hit), reverse=True)


def too_many(times, most=KEEP, now=None):
    """Which of these backups may go: those that are closest to their neighbors for their age. The latest two and the very first always stay"""
    times, gone, now = sorted(times, reverse=True), [], now or time.time()
    while len(times) > max(most, 3):
        nearest = min(range(2, len(times) - 1), key=lambda n: (times[n - 1] - times[n + 1]) / max(now - times[n], 60))
        gone.append(times.pop(nearest))
    return gone


def back_up(module, backups):
    """Keeps the module as it is saved now -> the backup"""
    backups.mkdir(parents=True, exist_ok=True)
    kept = backups / f"{module.stem}_{time.strftime('%Y%m%d_%H%M%S')}.mod"
    laid(module, kept)
    all_ = kept_of(module, backups)
    gone = set(too_many([when for when, _ in all_]))
    for when, old in all_:
        if when in gone and old != kept:
            with contextlib.suppress(PermissionError):  # somebody reads it right now: it goes the next time
                old.unlink(missing_ok=True)
    return kept


def keep(module, backups, last):
    """After each save that came out whole: a copy for mend, and a backup every few minutes of work. last: when there was one -> when the latest was made"""
    backups.mkdir(parents=True, exist_ok=True)
    laid(module, last_whole(module, backups))
    if time.time() - last > OFTEN:
        back_up(module, backups)
        return time.time()
    return last


def working_copy(original, backups):
    """Your original is never opened: the agent works on NAME_agent.mod beside it."""
    original = Path(original).resolve()
    if original.suffix.lower() != ".mod" or not original.is_file():
        raise ValueError(f"Not a .mod file: {original}")
    copy = original if original.stem.endswith("_agent") else original.with_name(original.stem + "_agent.mod")
    if not copy.exists():
        laid(original, copy)
    back_up(copy, backups)  # of a new copy as well: it is how all began, and somebody may want to go back to that
    return copy


def last_whole(module, backups):
    """Where the latest save lies that was whole"""
    return Path(backups) / f"{Path(module).stem}_last.mod"


def mend(module, backups):
    """Before a module is opened: if its latest save came out broken, the last whole one takes its place -> what was done, or """""
    last = last_whole(module, backups)
    if not module.exists() or not last.exists() or not (broken := flaws(module) - flaws(last)):
        return ""
    kept = Path(backups) / f"{module.stem}_broken.mod"
    shutil.copy2(module, kept)
    shutil.copy2(last, module)
    return (f"{module.name} had been saved broken: {'; '.join(sorted(broken)[:6])}. It was put back to its last whole save, of {spoken(last.stat().st_mtime)}. The broken one lies in {kept}.")


def refill(module):
    """Before a module is opened: what people wear, a chest holds and a shop sells may be empty or only a name in an area that an earlier version of this program made, and the toolset would
    leave it like that. It becomes what the blueprints have -> what was done, or """""
    check, find, new, back = ModuleCheck(module), None, {}, {}
    files = check.files()
    for name, data in files.items():  # no area of anybody else has names, and to look closer is only worth it where we were at work
        if name.endswith(".git") and (b"EquippedRes" in data or b"InventoryRes" in data or footprint.SIGN in files.get(f"{name[:-4]}.are", b"")):
            find = find or whole.finder(files, tuple(content.in_module(check)[0]))
            made, who = whole.refilled(data, find)
            if who:
                new[name], back[name[:-4]] = made, who
    if not new:
        return ""
    handover.into_module(module, new)
    told = "; ".join(f"{', '.join(dict.fromkeys(who[:12]))}{f' and {len(who) - 12} more' if len(who) > 12 else ''} in {area}" for area, who in back.items())
    return f"What these wear, carry or hold had got lost in {module.name} through a fault in an earlier version of this program, and they have it again: {told}."


def put_right(module, backups):
    """All that is done to a copy before the toolset opens it -> what is to be told, or """""
    said = mend(module, backups)
    if flaws(module):
        return said
    try:
        return " ".join(filter(None, (said, refill(module))))
    except (OSError, RuntimeError, ValueError, KeyError, struct.error):  # it can be opened as it is, as before
        return said


# ---- whole or broken ------------------------------------------------------------------------------------------------
def flaws(module):
    """What is broken in a saved module, so that areas or more would be lost: a set of words, mostly empty. Only a few bytes of each part are read"""
    try:
        with open(module, "rb") as file:
            if not file.seek(0, 2):
                return {"it is empty"}
            with mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
                return parts_of(data)
    except (OSError, ValueError) as err:
        return {f"it can't be read ({err})"}


def parts_of(data):
    if len(data) < 160 or data[4:8] != b"V1.0":
        return {"its beginning is no module's"}
    many, keys, places = (struct.unpack_from("<I", data, at)[0] for at in (16, 24, 28))
    if keys + 24 * many > len(data) or places + 8 * many > len(data):
        return {"its list of contents is cut off"}
    out, there = set(), {}
    for n in range(many):
        name, kind = data[keys + 24 * n:keys + 24 * n + 16].split(b"\0")[0].decode("cp1252", "replace").lower(), struct.unpack_from("<H", data, keys + 24 * n + 20)[0]
        at, size = struct.unpack_from("<2I", data, places + 8 * n)
        if at + size > len(data):
            return {"its end is missing"}
        if kind in GFF:
            there[f"{name}.{GFF[kind]}"] = (at, size)
            if GFF[kind] in ("are", "git", "ifo") and not sound(data, at, size):
                out.add(f"{name}.{GFF[kind]} is damaged")
    if "module.ifo" not in there:
        return out | {"module.ifo is missing, without which nothing can be opened"}
    return out | {f"{name} is missing" for area in {one[:-4] for one in there if one[-4:] in (".are", ".git")} for name in (f"{area}.are", f"{area}.git") if name not in there}


def sound(data, at, size):
    """Whether a part of this kind has all it says it has"""
    if size < 56 or data[at + 4:at + 7] != b"V3.":
        return False
    head = struct.unpack_from("<12I", data, at + 8)  # structs, fields, names, values, lists of fields, lists: where, and how many or how long
    return head[0] == 56 and all(head[n] + head[n + 1] * each <= size for n, each in zip(range(0, 12, 2), (12, 12, 16, 1, 1, 1)))


# ---- back in time ---------------------------------------------------------------------------------------------------
def ago(words, now=None):
    """The moment that is meant, such as "20 minutes", "2 hours ago", "yesterday", "14:30", "2026-12-24 14:30", or None"""
    words, now = " ".join(str(words).lower().split()).removesuffix(" ago"), now or time.time()
    if words in ("yesterday", "a day"):
        return now - 24 * 3600
    if hit := re.fullmatch(r"(an?|half an?|\d+(?:\.\d+)?)\s*(min|hour|day|h|m|d)\w*", words):
        much = {"a": 1, "an": 1, "half a": 0.5, "half an": 0.5}.get(hit[1]) or float(hit[1])
        return now - much * {"m": 60, "h": 3600, "d": 24 * 3600}[hit[2][0]]
    if hit := re.fullmatch(r"(?:(\d{4})-(\d\d)-(\d\d)[ t]+)?(\d{1,2}):(\d\d)(?::(\d\d))?", words):
        day = [int(part) for part in hit.groups()[:3]] if hit[1] else time.localtime(now)[:3]
        when = time.mktime((*day, int(hit[4]), int(hit[5]), int(hit[6] or 59), 0, 0, -1))
        return when - 24 * 3600 if not hit[1] and when > now + 60 else when
    return None


def spoken(when, now=None):
    """2026-12-24 14:30:05 (20 minutes ago)"""
    past = max(0, (now or time.time()) - when)
    much, what = (past / 60, "minute") if past < 5400 else (past / 3600, "hour") if past < 36 * 3600 else (past / 86400, "day")
    return f"{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(when))} ({much:.0f} {what}{'s' * (round(much) != 1)} ago)"


def as_it_was(module, backups, words):
    """(when, file) of the backup that is meant: the last one that was made up to that moment, or the first one after it. "last" is the state before the latest changes"""
    all_ = kept_of(module, backups)
    if not all_:
        raise ValueError(f"There are no backups of {Path(module).stem} yet")
    listed = "There are backups of " + ", ".join(spoken(when) for when, _ in all_)
    if str(words).strip().lower() in ("last", "before"):
        return next((one for one in all_ if not filecmp.cmp(one[1], module, shallow=False)), all_[0])
    if (when := ago(words)) is None:
        raise ValueError(f"{listed}. Say one of these moments, such as \"20 minutes\", \"14:30\" or \"last\"")
    return next((one for one in all_ if one[0] <= when), all_[-1])
