"""What of a module nothing else in it names: scripts that never run, conversations that nobody says, blueprints that stand nowhere, areas to which no way leads. A name counts as used wherever it is written, also in
the text of a script, for that is how scripts create things. So a thing may be told as used that isn't, but hardly the other way round. Engine."""
import re

import filenames
from filelist import CALLED, named
from module_check import load_gff

WORD = re.compile(rb"[a-z0-9_]{1,32}")
RUN = re.compile(rb"[!-~]+")  # letters and signs without a space
STRING = re.compile(rb'//[^\n]*|/\*.*?\*/|"([^"\n]*)"', re.S)
ASIDE = (".itp", ".ncs", ".gic")  # the lists of the palette hold every blueprint, a compiled script says what its text says, and comments use nothing
WHY = {"nss": "nothing runs it or takes it in", "dlg": "nobody says it", "jui": "nobody opens it", "are": "no door and no script leads there, and players don't begin there"}
TAGGED = ("uti", "utp", "utd", "utm", "utc", "utw", "uts", "utt", "ute")
ORDER = ("are", "dlg", "nss", "jui", *TAGGED)


def words(file, data):
    """The names that a file refers to, in small letters. "greet" in "Please greet him" is none, so of a script only its strings count, and of the others what is a whole value: before it stands how long it is"""
    if file.endswith(".jui"):
        return {name for _, _, name in filenames.in_window(data)}
    data = data.lower()
    if file.endswith(".nss"):
        whole = [one for one in STRING.findall(data) if one and b" " not in one]
    else:
        whole = []
        for run in RUN.finditer(data):
            start, text = run.start(), run[0]
            for long in (data[start - 1] if start else 0, int.from_bytes(data[max(0, start - 4):start], "little")):  # the name of a file has one byte for that, a text has four
                if 0 < long <= len(text):
                    whole.append(text[:long])
    return {word.decode() for one in whole for word in WORD.findall(one)}  # "wolf1;wolf2" are two


def tag_of(data):
    return str(load_gff(data)[0].get("Tag", "")).lower()


def found(files):
    """[(file, its title, why)]: areas first, then conversations, scripts and blueprints, each kind by its names"""
    said = {}  # name: the things that name it. The three files of an area are one thing
    for file, data in files.items():
        if not file.endswith(ASIDE):
            stem, _, kind = file.rpartition(".")
            whose = f"{stem}.are" if kind == "git" else file
            for word in words(file, data):
                said.setdefault(word, set()).add(whose)
    named_by_others = lambda file, *names: any(said.get(name, set()) - {file} for name in names if name)
    entry = str(load_gff(files["module.ifo"])[0].get("Mod_Entry_Area", "")).lower() if "module.ifo" in files else ""
    out = []
    for file, data in files.items():
        stem, _, kind = file.rpartition(".")
        if kind not in CALLED and kind not in ORDER:
            continue
        if kind == "are":
            if stem == entry or reached(file, stem, files, said):
                continue
        elif named_by_others(file, stem) or kind in TAGGED and named_by_others(file, tag_of(data)) or kind == "nss" and item_with(stem, files, said):
            continue
        out.append((file, named(file, files), WHY.get(kind, "it stands nowhere, nobody carries it, and no script names it")))
    return sorted(out, key=lambda one: (ORDER.index(one[0][-3:]) if one[0][-3:] in ORDER else len(ORDER), one[1].lower(), one[0]))


def item_with(stem, files, said):
    """The game runs a script with the tag of an item when somebody uses that"""
    return any(file.endswith(".uti") and tag_of(files[file]) == stem for file in said.get(stem, ()))


def reached(file, stem, files, said):
    """Whether something elsewhere leads into an area: the tag of the area or of a door or a waypoint in it stands elsewhere. module.ifo lists all areas, so it says nothing"""
    others = lambda name: any(one not in (file, "module.ifo") for one in said.get(name, ()))
    git = load_gff(files[f"{stem}.git"])[0] if f"{stem}.git" in files else {}
    tags = {tag for kind in ("Door List", "WaypointList") for one in git.get(kind, ()) if (tag := str(one.get("Tag", "")).lower()) != str(one.get("TemplateResRef", "")).lower()}  # nobody has given it one of its own
    return others(stem) or others(tag_of(files[file])) or any(others(tag) for tag in tags - {""})


def told(files):
    """For an agent"""
    those = found(files)
    if not those:
        return "Everything in this module is used by something else in it."
    return "\n".join([f"{len(those)} things that nothing else in this module names. A name that a script puts together, or that a hak or a server uses, isn't known here, so ask before anything is taken away:",
                      *(f"- {CALLED.get(file[-3:], 'area')} {title}{f' ({file})' if title != file[:-4] else f' ({file[-3:]})'}: {why}" for file, title, why in those)])
