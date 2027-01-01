"""The module as a folder of text files, one for each area, person, talk and script, and what came from there back into the module. git then shows who has changed what.
Neither side loses anything unasked: what somebody else has changed in the folder isn't written over, and what both have changed comes together, for it is kept how it was when both were the same (bothsides.py). Only
what both have changed in another way is a question. Engine."""
import hashlib
import json
import re
import zipfile
from pathlib import Path
from typing import NamedTuple

import allowed
import bothsides
import exchange
import filenames
import merging
import modfile
import textform
from nwn import environ
from shelf import bench

FOLDERS = {"areas": "are git gic", "talks": "dlg", "scripts": "nss", "creatures": "utc", "items": "uti", "placeables": "utp", "doors": "utd", "shops": "utm", "sounds": "uts", "triggers": "utt", "encounters": "ute",
           "waypoints": "utw", "module": "ifo jrl fac itp"}
WHERE = {ending: name for name, endings in FOLDERS.items() for ending in endings.split()}
AS_TEXT = {*WHERE} - {"nss"}
MADE = ("ncs", "ndb")  # what comes out of a script. It is compiled again, and in git it would only be in the way
MOST = 12
STEPS = 20  # so often one can go back behind what was taken in
SAVE = re.compile(r"^\s*(?:please\s+)?(?:save|write|put|export|turn|unpack)\b(?=.*\bfolder\b|.*\bfor git\b)(?P<over>.*\bover\b(?!\s*:))?.*?(?:\bfolder(?: of (?:text )?files)?(?: for git)?|\bfor git)\b(?:\s+(?:into|in|at|to|called)\b)?\s*:?\s*(?P<where>\"[^\"]+\"|[^:].*?|\w:[\\/].*?)?\s*$", re.I)
TAKE = re.compile(r"^\s*(?:please\s+)?(?:take|read|bring|get|load|pull)\s+(?:in\s+)?(?:what is in\s+)?(?:the|my|our)?\s*(?:git\s+)?folder\b(?:\s+in\b)?\s*(?P<where>\"[^\"]+\"|\w:[\\/][^:]*?)?(?:\s+in)?\s*(?:[:,]\s*(?P<whose>.+?))?\s*$", re.I)
NEW = re.compile(r"^\s*(?:please\s+)?(?:make|open|build|create)\s+(?:a\s+|the\s+)?(?:new\s+)?module\s+(?:\"?(?P<name>\w{1,32})\"?\s+)?(?:from|of|out of)\s+(?:the\s+)?folder\s+(?P<where>.+?)\s*$", re.I)
PROJECT = """[package]
name = "{name}"

  [package.sources]
  include = "src/**/*"

  [package.rules]
{rules}  "*" = "src/other"

[target]
name = "default"
file = "{file}.mod"
"""
IGNORED = "# What comes out of the files here, and what no two people share\n*.mod\n*.ncs\n*.ndb\n.nasher/\n"
ENDS = "# Text for git, with the ends of lines that each kind of file has in the game\n*.json text eol=lf\n*.nss text eol=crlf\n"


class Plan(NamedTuple):
    write: dict   # {path: bytes}
    away: list    # paths that go: we wrote them, and the module has them no more
    theirs: list  # names that somebody else has changed there since
    notes: dict   # {name: [mark in the module, mark in the folder]}


def mark(data):
    """Of what stands in it. git may give each line another end"""
    return hashlib.sha1(data.replace(b"\r\n", b"\n")).hexdigest()[:16]


class Known(NamedTuple):
    """How it was when the module and the folder were the same the last time"""
    folder: str = ""
    files: dict = {}  # {name: [mark of it in the module, or "" if ours is another, mark of it in the folder]}
    was: dict = {}    # {name: bytes, as they are in the module}
    old: dict = {}    # {name: [[mark in the module before somebody else's was taken in, its note then or None, the mark of what was the same then or ""]]}, see gone_back
    kept: dict = {}   # {mark: bytes} for those


def book(module):
    return bench.data / "together" / module.stem.removesuffix("_agent").lower() / "folder.zip"


def known(module, place=None, files=None):
    """place: only if it is about this folder. files: those of the module now, for it may have gone back since"""
    try:
        with zipfile.ZipFile(book(module)) as held:
            about = json.loads(held.read("about.json"))
            if place and about["folder"] != str(place) and Path(about["folder"]).is_dir():  # one that was moved is still the same
                return Known()
            under = lambda folder: {name.removeprefix(folder): held.read(name) for name in held.namelist() if name.startswith(folder)}
            its = Known(about["folder"], about["files"], under("was/"), about.get("old", {}), under("old/"))
            return its if files is None else gone_back(its, files)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return Known()


def gone_back(before, files):
    """Somebody has taken in what others did, and then pressed Undo, or opened an earlier state. Then the module hasn't got it any more, and it is new in the folder again. Otherwise the next save would write the old
    over it, as if they had changed it"""
    for name, steps in before.old.items():
        now = mark(files[name]) if name in files else ""
        if before.files.get(name, ["-"])[0] == now or not (hit := next((one for one in reversed(steps) if one[0] == now), None)):
            continue
        _, note, same = hit
        for held, value in ((before.files, note), (before.was, before.kept.get(same))):
            if value is None:
                held.pop(name, None)
            else:
                held[name] = value
    return before


def remember(module, place, notes, was, old=None, kept=None):
    path = book(module)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path.with_suffix(".new"), "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("about.json", json.dumps({"folder": str(place), "files": notes, "old": old or {}}))
        for name in {same for steps in (old or {}).values() for *_, same in steps} & {*(kept or {})}:
            out.writestr(f"old/{name}", kept[name])
        for name in notes.keys() & was.keys():
            out.writestr(f"was/{name}", was[name])
    path.with_suffix(".new").replace(path)


def base(place):
    """Where its files lie. A project that somebody has made otherwise keeps its order"""
    return place / "src" if (place / "src").is_dir() or not any(place.rglob("*.json")) else place


def listed(place):
    """{name in the module: its path}. Another order of folders doesn't matter"""
    out, twice = {}, []
    for path in sorted(base(place).rglob("*")) if place.is_dir() else ():
        inner = path.relative_to(place).parts
        if not path.is_file() or any(part.startswith(".") for part in inner) or path.name.lower() in ("nasher.cfg", "readme.md"):
            continue
        name = path.name.lower().removesuffix(".json")
        if name.rpartition(".")[2] in MADE and path.name.lower().endswith(MADE) and f"{name[:-4]}.nss" in out:
            continue
        if name in out:
            twice.append(f"{name} ({out[name].relative_to(place).as_posix()} and {path.relative_to(place).as_posix()})")
        out[name] = path
    if twice:
        raise ValueError(f"The same file lies there twice: {some(twice)}. The user has to take one away. Nothing was done.")
    return out


def some(names):
    names = list(names)
    return ", ".join(names[:MOST]) + (f" and {len(names) - MOST} more" if len(names) > MOST else "")


def as_file(name, data, there=None):
    """What it is in the folder -> (its name there, the bytes). What text can't hold stays as it is. there: see textform.text"""
    if name.rpartition(".")[2] in AS_TEXT:
        try:
            return f"{name}.json", textform.text(data, there).encode("utf-8")
        except Exception:  # damaged, or with a value that has no word
            return name, data
    return name, data


def as_part(path, data):
    """What it is in the module"""
    return textform.back(data.decode("utf-8-sig")) if path.name.lower().endswith(".json") else data


def kept(files):
    """Those of the module that belong into git: all but what is compiled from a script that lies beside it"""
    return {name: data for name, data in files.items() if not (name.rpartition(".")[2] in MADE and (name.endswith(".ndb") or f"{name[:-4]}.nss" in files))}


def way_of(there, nasher):
    """For a new file: "" if the others in the folder are written as nasher writes them, else None"""
    first = next((path for path in there.values() if path.suffix == ".json"), None)
    return "" if (textform.NASHERS.match(first.read_text("utf-8-sig", "replace")) if first else nasher) else None


def planned(files, place, before, over=False, nasher=False):
    """What is written into the folder, and what somebody else has changed there since. nasher: a folder that is still empty is written in its way"""
    there, out = listed(place), Plan({}, [], [], {})
    notes = before.files if there else {}  # a folder that was deleted or emptied has nothing of anybody in it: it is written anew
    way = way_of(there, nasher)
    for name, data in kept(files).items():
        its, path = mark(data), there.get(name)
        now = path.read_bytes() if path else None
        if path and notes.get(name) == [its, mark(now)]:
            out.notes[name] = notes[name]
            continue
        if path and name in before.was and notes[name][1] == mark(now) and bothsides.alike(name, data, before.was[name]):  # saved anew, and it says the same: git shows no change where nobody made one
            out.notes[name] = [its, mark(now)]
            continue
        called, new = as_file(name, data, now.decode("utf-8-sig", "replace") if now and path.suffix == ".json" else way)
        if now is not None and mark(now) == mark(new):
            pass
        elif not over and (mark(now) != notes.get(name, ("", ""))[1] if path else name in notes):  # changed there, or taken away
            out.theirs.append(name)
            continue
        else:
            to = path.with_name(called) if path else base(place) / WHERE.get(name.rpartition(".")[2], "other") / called
            if path and to != path:
                out.away.append(path)
            out.write[to] = new
        out.notes[name] = [its, mark(new)]
    for name, path in there.items():
        if name not in files:
            if over or notes.get(name, ("", ""))[1] == mark(path.read_bytes()):
                out.away.append(path)
            else:
                out.theirs.append(name)
    return out


def meant_place(words, module):
    """The folder that is meant: a path, a name in the workspace, or the one of the last time"""
    said = (words or "").strip().strip("\"'")
    if said:
        return allowed.place(said) if re.search(r"[\\/]", said) else allowed.WORKSPACE / "git" / said
    before, usual = known(module).folder, allowed.WORKSPACE / "git" / module.stem.removesuffix("_agent")
    if not before or not Path(before).is_dir() and usual.is_dir():
        return usual
    if not Path(before).is_dir():
        raise ValueError(f"The folder {before} isn't there any more. Ask the user where it is now, then share_work(\"take in the folder D:\\\\their folder\"). Nothing was done.")
    return Path(before)


def place_of(words, module, write):
    """The same, if the user has allowed it"""
    return allowed.opened(meant_place(words, module), write, True)


def project(place, module):
    """What a folder needs once: which files git leaves alone, and what other programs for modules want to know. Nothing that is there is changed"""
    rules = "".join(f'  "*.{{{",".join(endings.split())}}}{{,.json}}" = "src/{name}"\n' for name, endings in FOLDERS.items())
    stem = module.stem.removesuffix("_agent")
    out = {".gitignore": IGNORED, ".gitattributes": ENDS, "nasher.cfg": PROJECT.format(name=stem, file=stem, rules=rules)}
    return {place / name: text.encode("utf-8") for name, text in out.items() if not (place / name).exists()}


def saved(module, files, place, over=False, nasher=False):
    """Writes the module into the folder -> what to say"""
    if place.is_file():
        raise ValueError(f"{place} is a file. Say a folder. Nothing was written.")
    before = known(module, place, files)
    plan = planned(files, place, before, over, nasher)
    if plan.theirs:
        raise ValueError(f"Somebody else has changed these in {place} since: {some(plan.theirs)}. Nothing was written. First share_work(\"take in the folder\"), so that the module has theirs, too. If the user wants to give theirs up: "
                         "share_work(\"save over the folder\").")
    news = [path for path in plan.write if not path.exists()]
    for path, data in {**plan.write, **project(place, module)}.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for path in plan.away:
        path.unlink(missing_ok=True)
    remember(module, place, plan.notes, files, before.old, before.kept)
    new, changed = [path.name for path in news], [path.name for path in plan.write if path not in news]
    lines = [f"{names_what}: {len(names)} ({some(names)})" for names_what, names in (("New", new), ("Changed", changed), ("Gone", [path.name for path in plan.away])) if names]
    return "\n".join([f"Saved as {len(plan.notes)} files: {place}", *(lines or ["Nothing has changed since the last time."]),
                      *(["Compiled scripts are not in it: they are made again when the folder is taken in."] if any(name.endswith(".ncs") for name in files) and not before.files else []),
                      *([] if (place / ".git").exists() else ["It is no git repository yet. The user makes it one with GitHub Desktop (File > Add local repository), or with git init."])])


class Came(NamedTuple):
    both: bothsides.Both
    notes: dict
    was: dict
    asked: list    # the questions, in words
    decided: list  # "mine", "theirs" or None for each of them


def read(files, place, before, words=""):
    """What the folder brings, and what becomes of the module with it. words: what the user has decided, such as "theirs for 1, mine for the rest" """
    there, mine, marks, theirs, broken = listed(place), kept(files), {}, {}, []
    if not there:
        raise ValueError(f"No file of a module lies in {place}. Nothing was taken.")
    for name, path in there.items():
        data = path.read_bytes()
        marks[name] = mark(data)
        try:
            theirs[name] = before.was[name] if name in before.was and before.files.get(name, ["", ""])[1] == marks[name] else as_part(path, data)
        except ValueError as err:
            broken.append(f"{path.relative_to(place).as_posix()}, {err}")
    if broken:
        raise ValueError(f"These files can't be read, so nothing was taken: {'; '.join(broken[:6])}")
    both = bothsides.compared(before.was, mine, theirs)
    asked = [bothsides.asked(name, clash, {**theirs, **mine}) for name, clash in both.asks]
    decided = merging.choices(words, asked)
    if any(decided):
        by = {(name, clash.where, clash.what): whose for (name, clash), whose in zip(both.asks, decided)}
        both = bothsides.compared(before.was, mine, theirs, lambda name, clash: by.get((name, clash.where, clash.what)))
    notes, was = {name: note for name, note in before.files.items() if name in there}, dict(before.was)
    for name in {*both.new, *both.equal, *both.stays} & there.keys():
        other = name in both.joined or name in both.stays
        notes[name], was[name] = ["" if other else mark(both.new.get(name, mine.get(name))), marks[name]], theirs[name] if other else both.new.get(name, mine.get(name))
    return Came(both, notes, was, asked, decided)


def questions(came):
    """Both sides of each that is still open, or "" """
    rows = [f"{n}. {text}: yours {merging.value(clash.mine)} | theirs {merging.value(clash.theirs)}" for n, ((_, clash), text, whose) in enumerate(zip(came.both.asks, came.asked, came.decided), 1) if whose is None]
    if not rows:
        return ""
    more = [f"And {len(rows) - MOST} more of this kind."] if len(rows) > MOST else []
    return "\n".join(["Both of you have changed this, each in another way:", *rows[:MOST], *more, "Nothing was taken yet. Ask the user, both sides of each, then share_work(\"take in the folder: theirs for 1, mine for the rest\"). "
                      "All else that either of you has changed comes together by itself."])


def to_compile(new, after):
    """The scripts that have to be compiled anew: those that came, and all that take one of them in, also over another"""
    codes = {name[:-4]: data.decode("cp1252", "replace") for name, data in after.items() if name.endswith(".nss")}
    takes = {stem: {one.lower() for one in re.findall(r'^\s*#include\s+"([^"]+)"', code, re.M)} for stem, code in codes.items()}
    anew = {name[:-4] for name in new if name.endswith(".nss")}
    while more := {stem for stem, those in takes.items() if stem not in anew and those & anew}:
        anew |= more
    return {stem: filenames.code_of(after[f"{stem}.nss"]) for stem in sorted(anew)}


def taken(module, files, place, words=""):
    """Brings what is new in the folder into the open module, or only shows it -> what to say"""
    before = known(module, place, files)
    came = read(files, place, before, words)
    if open_ := questions(came):
        raise ValueError(open_ if before.files else f"This module was never saved into that folder, so nobody knows who has changed what. {open_}")
    new, gone = came.both.new, [*came.both.gone, *(f"{name[:-4]}.ncs" for name in came.both.gone if name.endswith(".nss") and f"{name[:-4]}.ncs" in files)]
    after = {name: data for name, data in {**files, **new}.items() if name not in gone}
    loose = to_compile(new, after)
    lines = [f"{head}: {len(names)} ({some(names)})" for head, names in (("New", [name for name in new if name not in files]), ("Changed", [name for name in new if name in files and name not in came.both.joined]),
                                                                       ("Changed by both of you, and both changes are in it", came.both.joined), ("Gone", came.both.gone), ("Yours stays, theirs is still in the folder", came.both.stays)) if names]
    told = bench.brought_whole(exchange.Written({name: data for name, data in new.items() if not name.endswith(".nss")}, gone, {}, None, loose)) if new or gone else []
    if bench.trying() is None:
        if new or gone:  # what the engine made of it counts from now on, such as other ends of lines. That goes for scripts that were only compiled again, too, unless the user has changed them since
            now, same = bench.own_files(), {f"{stem}.nss" for stem in loose if came.notes.get(f"{stem}.nss", [""])[0] == mark(after[f"{stem}.nss"])}
            for name in ({*new, *same} - {*came.both.joined}) & now.keys() & came.notes.keys():
                came.notes[name], came.was[name] = [mark(now[name]), came.notes[name][1]], now[name]
        for name in {*new, *gone} & {*new, *before.files}:
            same = before.was.get(name)
            before.old[name] = [*before.old.get(name, [])[1 - STEPS:], [mark(files[name]) if name in files else "", before.files.get(name), mark(same) if same is not None else ""]]
            if same is not None:
                before.kept[mark(same)] = same
        remember(module, place, came.notes, came.was, before.old, before.kept)
    return "\n".join(filter(None, [f"From {place}:", *(lines or ["Nothing there is new to this module."]), *told]))


def module_of(place, name=""):
    """A new module out of a folder that somebody else has saved, such as one that git has fetched -> what to say"""
    came = read({}, place, Known())
    if "module.ifo" not in came.both.new:
        raise ValueError(f"module.ifo isn't in {place}, so it is no whole module. Nothing was made.")
    name = (name or place.name).lower()
    if not re.fullmatch(r"[\w-]{1,32}", name):
        raise ValueError(f"A module can't be called {name!r}: letters, digits and _ only. Say share_work(\"make a module my_name from the folder ...\"). Nothing was made.")
    path = Path(environ.resolve_alias(environ.Alias.MODULES)) / f"{name}.mod"
    if path.exists():
        raise ValueError(f"There is a module {name}.mod already, and it was not written over. Say another name: share_work(\"make a module {name}_2 from the folder ...\"). Nothing was made.")
    modfile.write(path, came.both.new, new=True)
    remember(path, place, came.notes, came.was)
    scripts = sum(one.endswith(".nss") for one in came.both.new)
    return f"Made {path.name} out of {len(came.both.new)} files in {place}. Next: open_module(\"{name}\")" + (f", then compile_script(\"*\"), for its {scripts} scripts aren't compiled yet." if scripts else ".")


def look(module, files, where=""):
    """What a person has to know before they press one of the buttons: where the folder is, what somebody else has changed there, what is new here, and what has to be decided. where: another folder than the one of the last time"""
    place = place_of(where, module, False)
    before = known(module, place, files)
    out = {"folder": str(place), "before": bool(before.files), "git": (place / ".git").exists(), "there": [], "both": [], "here": [], "asks": []}
    if place.is_dir() and (before.files or where):
        came, plan = read(files, place, before), planned(files, place, before)
        both, rows, all_of = came.both, zip(came.both.asks, came.asked), {**{name: data for name, data in before.was.items()}, **files, **came.both.new}
        words = lambda names: [*dict.fromkeys(bothsides.called(bothsides.group_of(name), all_of) for name in sorted(names))]  # an area is one thing for people
        out |= {"there": words({*both.new, *both.gone} - {*both.joined}), "both": words(both.joined), "here": words({path.name.removesuffix(".json") for path in (*plan.write, *plan.away)} - {*both.new}),
                "asks": [{"what": text, "mine": merging.value(clash.mine), "theirs": merging.value(clash.theirs)} for (_, clash), text in rows]}
    return out


def meant(what):
    """What somebody wants with a folder: "save", "take", "new" or "" """
    return next((name for name, words in (("new", NEW), ("save", SAVE), ("take", TAKE)) if words.match(what)), "")


def places(what):
    """[(folder, whether it is written to)] that these words are about, for the user has to allow it if it lies somewhere else"""
    kind = meant(what)
    where = {"new": NEW, "save": SAVE, "take": TAKE}[kind].match(what)["where"] if kind else ""
    if not kind or not where and not bench.open_now():
        return []
    try:
        return [(str(meant_place(where, bench.now().module if bench.open_now() else None)), kind == "save")]
    except ValueError:  # it isn't there any more: the tool says so
        return []


def said(what):
    """What the user wants with a folder -> what to say, or "" if it is about something else"""
    if hit := NEW.match(what):
        return module_of(place_of(hit["where"], None, False), hit["name"] or "")
    saving, taking = SAVE.match(what), TAKE.match(what)
    if not saving and not taking:
        return ""
    if bench.open_wish() and saving:
        raise ValueError("Something is only shown so far and not made yet. First make_it or drop it: the folder holds what is in the module. Nothing was written.")
    if not (bench.open_now() and bench.open_now().module.exists()):
        raise ValueError("It is about the module that is open: open_module first. Nothing was done.")
    if bench.trying() is None:
        bench.jobs().saved()
    module = bench.now().module
    if saving:
        if bench.trying() is not None:
            return "It writes only into that folder, and nothing into the module."
        return saved(module, bench.own_files(), place_of(saving["where"], module, True), bool(saving["over"]))
    return taken(module, bench.own_files(), place_of(taking["where"], module, False), taking["whose"] or "")
