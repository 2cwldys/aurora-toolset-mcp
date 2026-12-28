"""A text in all of a module: where it stands, and another one in its place. In names, descriptions, lines of talks, the journal, tags, variables, comments, windows of its own and scripts"""
import functools
import re

import find_game  # noqa: F401  (must come before nwn.environ is used)
from nwn import gff

import colortext
import talkbook
import windowbook
from module_check import load_gff, packed

LISTS = {"Creature List": "creature", "Placeable List": "placeable", "Door List": "door", "WaypointList": "waypoint", "TriggerList": "trigger", "Encounter List": "encounter", "SoundList": "sound", "StoreList": "store", "List": "item"}
PRINTS = {"utc", "utp", "utd", "uti", "utm", "uts", "utt", "utw", "ute"}
TREES = PRINTS | {"dlg", "are", "git", "ifo", "jrl", "fac"}
TEXTS = {"nss", "jui"}  # scripts and windows of the module's own have no fields
TAGS = {"Tag", "LinkedTo", "KeyName", "Speaker", "KeyTag"}  # what another thing is found by: only as a whole, for GUARD in GUARD_CAPTAIN is somebody else
SPOKEN = {"FirstName": "name", "LastName": "last name", "LocName": "name", "LocalizedName": "name", "Description": "description", "DescIdentified": "description", "Text": "line", "Name": "name",
          "Comment": "comment", "Comments": "comment", "Mod_Name": "name", "Mod_Description": "description", "Tag": "tag", "FactionName": "name", "LinkedTo": "leads to", "KeyName": "key", "Speaker": "speaker"}
FIXED = re.compile(r"Mod_(Hak|CustomTlk|MinGameVer)")  # files and versions, which are no words
MOST = 200  # lines that an answer has


def _texts(node, way=()):
    """(what holds it, its name there, the text, the way to it) of every text below a node"""
    for name, value in node.items():
        if isinstance(value, gff.CExoLocString):
            for tongue, text in value.entries.items():
                yield value.entries, tongue, text, (*way, name)
        elif isinstance(value, gff.CExoString) and not FIXED.match(name):
            yield node, name, str(value), (*way, name)
        elif isinstance(value, dict):
            yield from _texts(value, (*way, name))
        elif isinstance(value, list):
            for n, one in enumerate(value):
                if isinstance(one, dict):
                    yield from _texts(one, (*way, name, n))


@functools.lru_cache(maxsize=4000)
def _read(name, data):
    """((way, text), ...) of a file, or of its lines with their numbers"""
    if name.endswith(".nss"):
        return tuple(((n,), line) for n, line in enumerate(colortext.read(data.decode(colortext.WHOLE)).splitlines(), 1))
    if name.endswith(windowbook.ENDING):
        try:
            return tuple(((way, what), text) for _, _, text, way, what in windowbook.texts(windowbook.read(data)))
        except ValueError:  # whoever made it, nobody can read it
            return ()
    return tuple((way, text) for _, _, text, way in _texts(load_gff(data)[0]) if text)


def place_of(name, way, lines):
    """(key of what has it in our window, what it is there)"""
    code, _, end = name.rpartition(".")
    if end == "jui":
        return f"part:{name}/{way[0]}" if way[0] else f"window:{name}", way[1]
    if "VarTable" in way:
        way = (*way[:-1], "variable")
    word = SPOKEN.get(way[-1], str(way[-1])) if end != "nss" else f"line {way[0]}"
    if end == "nss":
        return f"script:{name}", word
    if end == "dlg":
        return (f"line:{name}/{lines[way[:2]]}" if way[:2] in lines else f"talk:{name}"), word
    if end in ("git", "are"):
        kind = LISTS.get(way[0]) if end == "git" else None
        return (f"thing:{code}/{kind}/{way[1]}", word if len(way) == 3 else f"{word} of what is in it") if kind else (f"area:{code}", word)
    if end in ("jrl", "fac") and len(way) > 2:
        return (f"quest:{lines[way[1]]}" if end == "jrl" else f"faction:{way[1]}"), word
    return (f"blueprint:{name}" if end in PRINTS else "module"), word


def lines_of(name, data):
    """How our window calls what has only a number in its file: {(list, number) of a line: the way to it} of a talk, {number: tag} of the quests"""
    if name.endswith(".dlg"):
        return talkbook.Talk(data).first()
    return {n: str(one.get("Tag", "")) for n, one in enumerate(load_gff(data)[0].get("Categories", ()))} if name.endswith(".jrl") else {}


def _cut(text, at, long):
    """The words around a place in a text"""
    begin, end = max(0, at - 14), at + long + 90  # few words before it, so that it is seen in a narrow row, too
    while begin and text[begin - 1].isalnum():
        begin -= 1
    return ("…" if begin else "") + " ".join(text[begin:end].split()) + ("…" if end < len(text) else "")


def found(files, text):
    """[[key, what it is there, the words around it, the file]] and how many there are in all. In the order of the files, scripts last"""
    asked = text.strip().lower()
    if len(asked) < 2:
        raise ValueError("Search for at least 2 characters")
    out, many = [], 0
    for name in sorted((one for one in files if one.rpartition(".")[2] in TREES | TEXTS), key=lambda one: (one.endswith(".nss"), one)):
        hits = [(way, said) for way, said in _read(name, files[name]) if asked in said.lower()]
        many += len(hits)
        lines = lines_of(name, files[name]) if hits and len(out) < MOST else {}
        for way, said in hits[:max(0, MOST - len(out))]:
            shown = colortext.plain(said)
            out.append([*place_of(name, way, lines), _cut(shown, max(0, shown.lower().find(asked)), len(asked)), name])
    return out, many


def told(files, text):
    """The same as lines, for an agent"""
    rows, many = found(files, text)
    return "\n".join([f"{file}: {what}: {said}" for _, what, said, file in rows] + ([f"... and {many - len(rows)} more. Search for something longer"] if many > len(rows) else []))


def _whole(old):
    """Only whole words: "cat" isn't in "catalog" """
    return re.compile((r"(?<!\w)" if re.match(r"\w", old) else "") + re.escape(old) + (r"(?!\w)" if re.search(r"\w$", old) else ""))


def replaced(files, old, new):
    """({file: its new bytes}, {script: its new text}, how many places). Letter by letter as old is written, whole words. A tag only where it is all of the tag"""
    if len(old.strip()) < 2:
        raise ValueError("Give at least 2 characters to look for. Nothing was changed.")
    wanted, trees, scripts, many = _whole(old), {}, {}, 0
    for name, data in files.items():
        end = name.rpartition(".")[2]
        if end == "nss":
            text, times = wanted.subn(lambda _: new, colortext.read(data.decode(colortext.WHOLE)))
            if times:
                scripts[name[:-4]] = text.replace("\r\n", "\n")
                many += times
        elif end == "jui" and any(wanted.search(text) for _, text in _read(name, data)):
            window = windowbook.read(data)
            for holder, key, text, _, _ in windowbook.texts(window):
                if times := len(wanted.findall(text)):
                    holder[key] = wanted.sub(lambda _: new, text)
                    many += times
            trees[name] = windowbook.written(window)
        elif end in TREES and any(wanted.search(text) for _, text in _read(name, data)):
            root, form = load_gff(data)
            before = many
            for holder, key, text, way in list(_texts(root)):
                times = int(text == old) if way[-1] in TAGS else len(wanted.findall(text))
                if times:
                    said = new if way[-1] in TAGS else wanted.sub(lambda _: new, text)
                    holder[key] = gff.CExoString(said) if isinstance(holder.get(key), gff.CExoString) else said
                    many += times
            if many > before:
                trees[name] = packed(root, form)
    return trees, scripts, many


def left(files, old):
    """Where the words stand otherwise written, which replaced leaves as they are"""
    wanted = _whole(old)
    return sum(1 for name, data in files.items() if name.rpartition(".")[2] in TREES | TEXTS for _, text in _read(name, data) if old.lower() in text.lower() and not wanted.search(text))
