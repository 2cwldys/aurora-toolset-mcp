"""Who works where: a small list in a folder that all of them share, such as one in the network, in a cloud folder or in a cloned repository. Everybody writes only a file of their own in it, for two
who write into the same one at once would lose a line. An agent looks there before it changes an area, and says so"""
import datetime
import re
import threading
import time

import allowed
import parcel
import settings
from shelf import bench

PLACE = "who works where"  # the folder in the shared one: Anna.txt, with lines such as "Harbor: Anna, since 2026-12-26"
LINE = re.compile(r"\s*(.{1,60}):\s*[^:]*,\s*since\s+(\d{4}-\d\d-\d\d)\s*")
ASKED = re.compile(r"who\b(?!.*\.zip).*|where (?:does|do|is|are) .+", re.I)
DONE = re.compile(r"(?:(?:i|we)(?:'m| am|'re| are)\s+)?(?:done|finished|ready)(?:\s+(?:with|in|at|on)\s+(?P<one>.+))?|(?P<other>.+?)\s+(?:is|are)\s+(?:done|finished|ready|free(?: again)?)(?: now)?", re.I)
WORKS = re.compile(r"(?:(?:i|we)(?:'m| am|'re| are|'ll| will)?\s+)?(?:now\s+)?(?:work|working|works)\s+(?:on|at|in)\s+(?P<one>.+?)(?P<anyway>\s+(?:too|as well|anyway|all the same|together with .+))?(?:\s+now)?", re.I)
ALL = re.compile(r"(?:all|everything|it|all of it)", re.I)
WAIT, AGAIN, GONE = 3, 60, 600  # seconds: for a folder that doesn't answer, until the list is read again, and until such a folder is tried again
known = {}  # folder -> (when it was read, {who: {what: since}} or None if it didn't answer)


def folder():
    """The shared folder, or None if there is none"""
    return allowed.place(said) if (said := settings.of("shared folder")) else None


def quickly(do):
    """What do() gives, or None if it takes too long: a drive in the network that is off keeps whoever asks for it waiting for half a minute"""
    out = []

    def run():
        try:
            out.append(do())
        except OSError:  # it isn't there
            pass
    (thread := threading.Thread(target=run, daemon=True)).start()
    thread.join(WAIT)
    return out[0] if out else None


def shared(write=False):
    """The shared folder, if it is there and may be used"""
    if not (place := folder()):
        raise ValueError('There is no shared folder yet. Ask the user for one that all of them reach, such as one in the network, in a cloud folder or in a cloned repository, then prefer("shared folder", "D:\\\\our module"). Nothing was written.')
    allowed.opened(place, write)
    if not quickly(place.is_dir):
        raise ValueError(f"The shared folder {place} isn't there now. Nothing was written.")
    return place


def me():
    if not (name := " ".join(re.sub(r"[^\w '-]", " ", settings.of("my name")).split())):
        raise ValueError('How shall the others call the user? Ask them, then prefer("my name", "..."). Nothing was written.')
    return name


def rows(text):
    """{what: since} of somebody's file. What isn't such a line counts nothing: others write there, too"""
    return {" ".join(hit[1].split()): hit[2] for line in text.splitlines()[:200] if (hit := LINE.fullmatch(line))}


def everybody(fresh=False):
    """{who: {what: since}}, or None if the folder can't be asked"""
    if not (place := folder()) or not allowed.may(place):
        return None
    when, had = known.get(place, (0, None))
    if fresh or time.time() - when > (AGAIN if had is not None else GONE):
        def read():
            if not place.is_dir():
                raise FileNotFoundError(place)
            return {re.sub(r"[^\w '-]", "", file.stem)[:40]: rows(file.read_bytes()[:20000].decode("utf-8-sig", "replace")) for file in sorted((place / PLACE).glob("*.txt"))[:100]}
        had = quickly(read)
        known[place] = time.time(), had
    return had


def others(fresh=False):
    """[(what, who, since)] of all but the user"""
    mine = " ".join(re.sub(r"[^\w '-]", " ", settings.of("my name")).split()).lower()
    return [(what, who, since) for who, its in (everybody(fresh) or {}).items() if who.lower() != mine for what, since in its.items()]


def shown(fresh=False):
    """shelf.CREW: the same for the page of our own toolset, where a person looks. there: None as long as nobody allowed to look into that folder"""
    place, name = folder(), " ".join(re.sub(r"[^\w '-]", " ", settings.of("my name")).split())
    all_ = everybody(fresh)
    return {"folder": str(place or ""), "me": name, "there": all_ is not None if place and allowed.may(place) else None,
            "works": [[what, who, spoken(since), who.lower() == name.lower()] for who, its in (all_ or {}).items() for what, since in its.items()]}


def spoken(since, today=None):
    """2026-12-25 -> since Friday. A week later the day alone says too little"""
    today = today or datetime.date.today()
    try:
        day = datetime.date.fromisoformat(since)
    except ValueError:
        return f"since {since}"
    past = (today - day).days
    return "since today" if past == 0 else "since yesterday" if past == 1 else f"since {day.strftime('%A')}" if 1 < past < 7 else f"since {since}"


def same(one, other):
    bare = lambda words: re.sub(r"\W+", "", re.sub(r"^(?:the|a|an|my|our)\s+", "", words.strip().lower()))
    return bare(one) == bare(other)


def meant(words):
    """[what is called so]: areas of the module by their names, and else what was said, for it may be an area that is only planned"""
    files = bench.own_files() if bench.open_now() else {}
    areas, out = [parcel.title(data) for name, data in files.items() if name.endswith(".are")], []
    whole = [area for area in areas if same(area, words)]
    for piece in whole[:1] or filter(None, (one.strip(" .\"'") for one in re.split(r"[,;\n]|\band\b", words))):
        bare = re.sub(r"^(?:the|a|an|my|our)\s+|\s+(?:area|map)$", "", piece, flags=re.I)
        near = [area for area in areas if same(area, bare)] or [area for area in areas if {*re.findall(r"\w+", bare.lower())} <= {*re.findall(r"\w+", area.lower())}]
        if len({*near}) > 1:
            raise ValueError(f"{piece!r} can be {', '.join(sorted({*near}))}: which one is meant? Nothing was written.")
        out.append(near[0] if near else " ".join(re.sub(r"[:<>|]", " ", bare).split())[:60])
    return [*dict.fromkeys(filter(None, out))]


def written(place, name, mine):
    """The user's own file, whole or not at all: others read it at any moment"""
    path = place / PLACE / f"{name}.txt"
    path.parent.mkdir(exist_ok=True)
    (part := path.with_suffix(".part")).write_text("".join(f"{what}: {name}, since {since}\n" for what, since in mine.items()), "utf-8")
    part.replace(path)
    known.clear()


def listed():
    if (all_ := everybody(fresh=True)) is None:
        shared()
        raise ValueError("The shared folder didn't answer. Try it again later.")
    lines = [f"{what}: {who}, {spoken(since)}" for who, its in all_.items() for what, since in its.items()]
    return "\n".join(["Who works where:", *sorted(lines)]) if lines else "Nobody has said yet where they work. \"I work on the harbor\" puts it down."


def said(words):
    """What becomes of "I work on the harbor", "the harbor is done" and "who works where", or None if it is something else"""
    words = " ".join(words.replace("\u2019", "'").split()).strip(" .!?")
    if ASKED.fullmatch(words):
        return listed()
    if not (hit := DONE.fullmatch(words) or WORKS.fullmatch(words)):
        return None
    place, name = shared(write=True), me()
    if (all_ := everybody(fresh=True)) is None:  # else what the user had put down before would be lost
        raise ValueError(f"The shared folder {place} didn't answer. Nothing was written.")
    mine = dict(next((its for who, its in all_.items() if who.lower() == name.lower()), {}))
    if "anyway" not in hit.groupdict():
        what = hit["one"] or hit["other"]
        gone = [*mine] if not what or ALL.fullmatch(what) else [had for one in meant(what) for had in mine if same(had, one)]
        if not gone:
            return f"{name} had put down nothing{f' about {what}' if what else ''}. {f'There is: {', '.join(mine)}' if mine else 'So there is nothing to take away'}."
        written(place, name, {what: since for what, since in mine.items() if what not in gone})
        return f"The others see now that {name} is done with {', '.join(gone)}. If they shall have it: share_work(\"pack {gone[0]}\")"
    wanted = meant(hit["one"])
    if (there := [f"{what}: {who}, {spoken(since)}" for what, who, since in others() if any(same(what, one) for one in wanted)]) and not hit["anyway"]:
        return f"LOOK, somebody works there already. {'; '.join(there)}. Nothing was put down. Tell the user. If both want to work there, say \"I work on {wanted[0]} too\""
    today = datetime.date.today().isoformat()
    written(place, name, {**mine, **{one: next((since for had, since in mine.items() if same(had, one)), today) for one in wanted if not any(same(one, had) for had in mine)}})
    return f"The others see now that {name} works on {', '.join(wanted)}." + (f" There works also {'; '.join(there)}." if there else "") + " When it is done: share_work(\"" + wanted[0] + " is done\")"


def taken(areas, tool):
    """shelf.TAKEN: who works in the areas that a step changes. What a pack brings is theirs, so that says nothing new"""
    if tool == "share_work" or not (rows_ := others()):
        return []
    return [f"{who} works on {what}, {spoken(since)}. What both of you change there has to be decided later" for what, who, since in rows_ if any(same(what, one) for pair in areas.items() for one in pair)]


def opened():
    """shelf.OPENED: where the others work"""
    if not (rows_ := others(fresh=True)):
        return ""
    return "Others work on this module, too: " + "; ".join(f"{what}: {who}, {spoken(since)}" for what, who, since in rows_[:8]) + (" and more" if len(rows_) > 8 else "") + ". Tell the user before you change something there."
