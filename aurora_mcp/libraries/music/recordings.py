"""Which recordings a tune is played with: the SoundFont that its words name, one of the user's own in the folder workspace, or GeneralUser GS once it is here (tools/extra_instruments.py). Without any of them,
and for whoever wants the old sound, the instruments are computed as before"""
import re
from pathlib import Path
from typing import NamedTuple

import allowed
import fetching
import recorded
import settings
import soundfont
import styles

SETTING, NET = "real instruments", "instruments"
BAND = fetching.Fetched("instruments", NET)
REAL = r"(?:(?:real|recorded|sampled|natural)\s+)"
WITHOUT = rf"(?:without|not with|with no|no)\s+(?:the\s+|any\s+)?(?:{REAL}?(?:recordings?|samples?|sound ?fonts?)|{REAL}instruments?)|(?:(?:with|by|on)\s+)?(?:the\s+|its\s+)?(?:computed|calculated|synthetic|artificial)\s+(?:instruments?|sounds?|voices?)|(?:with|in)\s+(?:the|its)\s+old\s+sounds?"
WITH = rf"(?:(?:with|by|on|from)\s+)?(?:the\s+|its\s+)?{REAL}instruments?|(?:with|from)\s+(?:the\s+)?{REAL}?(?:recordings?|samples?)"
NAMED = re.compile(r"[\"'](?P<said>[^\"'\n<>|*?]+\.sf2)[\"']|(?<![^\s\"'(,;:])(?P<path>(?:[A-Za-z]:[\\/]|[\\/~]|\.\.?[\\/])[^\"'\n<>|*?]*?\.sf2|[^\s\"'<>|*?,;:\\/]+\.sf2)(?=$|[\s,;.\"'])", re.I)
SAID = re.compile(rf"(?:\s*,)?(?:\s+(?:and|but))?\s*(?<![\w'’-])(?:(?P<without>{WITHOUT})|(?P<with>{WITH})|(?:(?:with|by|on|from|using)\s+)?(?:the\s+)?(?:sound ?font\s+)?(?P<file>[^\s\"'<>|*?,;:\\/]+\.sf2))(?![\w'’-])", re.I)
NONE = "The instruments are computed. Real, recorded ones can play it, too, once the user turns on Real instruments on the preview page or starts tools\\install_instruments.cmd (32 MB, once)."
opened, seen = {}, {}  # {(path, time, size): Font}, {the name of a file, as it stands in the words: its path}


class Sound(NamedTuple):
    """words: those of the tune alone, so its notes are the same with every sound. font: None if it is computed. mark: what tells its file from the one with another sound, "" for a computed one"""
    words: str
    font: soundfont.Font | None
    mark: str = ""
    said: str = ""  # what to tell about it


def bare(name):
    """A file's name as one word among the others"""
    return "_".join(name.split())


def short(what):
    """The words with only the name of a SoundFont in place of its path: they go into the module, and there nobody needs to know where it lies"""
    def named(hit):
        path = Path(hit["said"] or hit["path"]).expanduser()
        if path.name != str(path):
            seen[bare(path.name).lower()] = path
        return bare(path.name)
    text = str(what)
    for name in {path.name for path in (*allowed.WORKSPACE.glob("*.sf2"), *seen.values()) if " " in path.name}:  # nobody writes quotes around a name for that
        text = re.sub(rf"(?<![\\/\w]){re.escape(name)}", bare(name), text, flags=re.I)
    return NAMED.sub(named, text)


def file_of(name):
    """Where a SoundFont of that name lies"""
    for path in (*allowed.WORKSPACE.glob("*.sf2"), *filter(None, [seen.get(name.lower())]), *(path for folder, _ in allowed.granted() for path in folder.glob("*.sf2"))):
        if bare(path.name).lower() == name.lower() and allowed.opened(str(path)).is_file():
            return path
    raise ValueError(f"There is no {name}. Put it into {allowed.WORKSPACE}, or give its whole path. Nothing was changed.")


def own():
    """The user's own one in workspace: the one that came last, or None"""
    return max(allowed.WORKSPACE.glob("*.sf2"), key=lambda path: path.stat().st_mtime, default=None) if allowed.WORKSPACE.is_dir() else None


def fetched():
    return BAND.it.file() if BAND.it.installed() else None


def font_of(path):
    key = (str(path), (its := path.stat()).st_mtime_ns, its.st_size)
    if key not in opened:
        opened.clear()
        opened[key] = soundfont.Font(path)
    return opened[key]


def apart(words):
    """-> (the words of the tune alone, "computed", "recorded", "file" or "" if they say nothing about its sound, the name of that file)"""
    how, name = "", ""
    for hit in SAID.finditer(words):  # what was said last counts
        how, name = ("file", hit["file"]) if hit["file"] else ("computed", "") if hit["without"] else ("recorded", name)
    return " ".join(SAID.sub("", words).split()).strip(" ,") if how else words, how, name


def of(words):
    """-> Sound"""
    plain, how, name = apart(words)
    if how == "computed" or not how and settings.of(SETTING) == "off":
        return Sound(plain, None)
    path = file_of(name) if name else own() or fetched()
    if not path:
        return Sound(plain, None, "", NONE)
    try:
        font = font_of(path)
        if not any(recorded.preset_of(font, kind) for kind in recorded.BAND):
            raise soundfont.Unreadable(f"{path.name} has none of the instruments that are needed here")
    except (soundfont.Unreadable, OSError) as err:
        if name:
            raise ValueError(f"{err}. Nothing was changed.") from None
        return Sound(plain, None, "", f"{err}. So the instruments are computed.")
    return Sound(plain, font, *(("recorded", "GeneralUser GS") if path == fetched() else (f"{path.name.lower()} {path.stat().st_size}", path.name)))


def now():
    """What plays at the moment, for shelf.Tool.goes_by"""
    try:
        return of("").mark
    except (ValueError, OSError):
        return ""


# ---- fetched once, if the user wants them -----------------------------------------------------------------------------------
given_up = []  # why they didn't come in this talk


def offered(tool, given):
    """shelf.Offer.fits: what the card on the page says"""
    what = str(given.get("what") or "")
    if tool != "make_music" or not BAND.lacks() or own() or apart(what)[1] == "computed" or styles.understood(what).machine:
        return ""
    return ("The instruments of this tune are computed. It can be played with real, recorded ones, too, from GeneralUser GS by S. Christian Collins, which is free for any music. They play on your own computer. "
            f"For the first time they are fetched: {BAND.costs()}.")


def wanted(tool, given):
    """shelf.Offer.then: they said yes on the page. If the card named what is fetched, that was allowed, too"""
    given_up.clear()
    if tool and BAND.lacks():
        allowed.go_online(NET, True)
    return "The user has turned real instruments on. Call make_music again with the same words: they are fetched then, and play from now on."


def lacking():
    """The user wants them, and they aren't here yet"""
    return settings.of(SETTING) == "on" and BAND.lacks() and not own() and not given_up


def coming():
    """"" if they are here now. Else what to tell the user"""
    said = BAND.meanwhile()
    if said and not BAND.download:
        given_up.append(said)
        return f"{said}\nUntil that works, the instruments are computed: call this again with the same words."
    return said
