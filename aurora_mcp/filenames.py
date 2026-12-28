"""The names that files of a module speak of: a script by its calls, a thing by its fields. And giving them other names, where one is taken. Engine."""
import bisect
import json
import re

from nwn import gff

import footprint
from module_check import named_in

# what a call in a script does with a name: (which of its arguments, how, what kind of name)
CALLS = {"GetObjectByTag": (0, "looks for", "tag"), "GetWaypointByTag": (0, "looks for", "tag"), "GetNearestObjectByTag": (0, "looks for", "tag"), "GetItemPossessedBy": (1, "looks for", "tag"),
         "CreateItemOnObject": (0, "gives", "blueprint"), "CreateObject": (1, "makes", "blueprint"), "ExecuteScript": (0, "runs", "script"), "SetEventScript": (2, "runs", "script"), "ActionStartConversation": (1, "starts", "conversation"),
         "BeginConversation": (0, "starts", "conversation"), "SpeakOneLinerConversation": (0, "starts", "conversation"), "AddJournalQuestEntry": (0, "writes", "quest")}
CALLS |= {f"{do}{of}{kind}": (1, {"Set": "sets", "Get": "reads", "Delete": "clears"}[do], "variable") for do in ("Set", "Get", "Delete") for of in ("Local", "Campaign") for kind in ("Int", "Float", "String", "Object", "Location", "Vector", "Variable", "Json")}
CALLED = re.compile(r"\b(" + "|".join(CALLS) + r")\s*\(")
INCLUDE = re.compile(r'(#include\s+")([^"]+)(?=")')
TEXT = re.compile(r'\b(const\s+)?string\s+(\w+)\s*=\s*"([^"\n]*)"\s*;')


def code_of(data):
    return footprint.without(data.decode("cp1252", "replace").replace("\r\n", "\n").replace("\r", "\n"))


def bare(code):
    """Without its comments, and each line where it was"""
    return re.sub(r'"[^"\n]*"|/\*.*?\*/|//[^\n]*', lambda m: m[0] if m[0][0] == '"' else re.sub(r"[^\n]", " ", m[0]), code, flags=re.S)


def argument(code, at, number):
    """Where one argument of the call stands whose bracket opens before at -> (from, to), or None"""
    depth, began, quoted = 0, at, False
    for n in range(at, min(len(code), at + 600)):
        c = code[n]
        if c == '"':
            quoted = not quoted
        elif quoted:
            continue
        elif depth and c in ")]}":
            depth -= 1
        elif c in "([{":
            depth += 1
        elif not depth and c in ",);":
            if not number:
                return began, n
            if c != ",":
                return None
            number, began = number - 1, n + 1
    return None


def constants(codes):
    """{name: text} of the constants in scripts, which others include"""
    return {m[2]: m[3] for code in codes for m in TEXT.finditer(code) if m[1]}


def calls(plain, known):
    """Each call that does something with a name -> (where it begins, how, kind, name, value, where the name stands)"""
    known = known | {m[2]: m[3] for m in TEXT.finditer(plain)}
    for m in CALLED.finditer(plain):
        number, how, kind = CALLS[m[1]]
        if not (spot := argument(plain, m.end(), number)):
            continue
        said = plain[slice(*spot)].strip()
        part = re.match(r'"([^"]{3,})"\s*\+', said)
        if name := said[1:-1] if re.fullmatch(r'"[^"]*"', said) else known.get(said) or (f"{part[1]}..." if part else ""):
            value = argument(plain, m.end(), 2) if how == "sets" else None
            yield m.start(), how, kind, name, " ".join(plain[slice(*value)].split())[:40] if value else "", spot


def ties_of(code, known):
    """[(line, how, kind, name, value)] of what a script does with names. known: {constant: text}"""
    plain, out = bare(code), []
    starts = [0, *(m.end() for m in re.finditer("\n", plain))]
    line = lambda at: bisect.bisect_right(starts, at)
    for m in INCLUDE.finditer(plain):
        out.append((line(m.start()), "includes", "script", m[2], ""))
    for at, how, kind, name, value, _ in calls(plain, known):
        out.append((line(at), how, kind, name, value))
        if kind == "quest":
            out.append((line(at), "writes", "variable", f"NW_JOURNAL_ENTRY{name}", ""))  # where the game keeps how far a quest is
    return out


def role(key):
    """What the name in a field of a thing, an area or a conversation is: "script", "conversation", "blueprint", or None for a picture or a sound"""
    if key == "Conversation":
        return "conversation"
    if re.match(r"(Mod_)?On[A-Z]|Script|EndConv|Active$", key):
        return "script"
    return "blueprint" if re.search(r"Res(Ref)?$", key) else None


def changed(fields, change):
    """Goes through all fields and what is in them. change(key, value) -> another value, or the same"""
    for key, value in fields.items():
        if isinstance(value, dict):
            changed(value, change)
        elif isinstance(value, list):
            for one in value:
                if isinstance(one, dict):
                    changed(one, change)
        else:
            fields[key] = change(key, value)
    return fields


def renamed(fields, names):
    """The files in names {old: new} get their new names in all fields -> whether there were any"""
    hits = []

    def follow(key, value):
        if not isinstance(value, gff.ResRef) or str(value).lower() not in names or not role(key):
            return value
        hits.append(key)
        return gff.ResRef(names[str(value).lower()])
    changed(fields, follow)
    for rows in tables(fields):
        for row in {id(row): row for _, name, row in named_in(rows) if name in names}.values():
            hits.append("Value")
            row["Value"] = gff.CExoString(" ".join(names.get(one.lower(), one) for one in str(row["Value"]).split()))
    return bool(hits)


def in_window(data):
    """[(how, kind, name)] of what a window of the module's own names: the scripts that its buttons run, the windows that they open, and its pictures. How it is written: windowbook.py"""
    try:
        whole = json.loads(data)
        out = [(how, kind, one[how]) for one in whole["au"]["does"].values() for how, kind in (("runs", "script"), ("opens", "window")) if one.get(how)] if whole.get("au", {}).get("does") else []
        wait = [whole.get("root")]
        while wait:
            one = wait.pop()
            if not isinstance(one, dict):
                continue
            wait += one["children"] if isinstance(one.get("children"), list) else []
            out += [("shows", "picture", its) for kind, field in (("image", "value"), ("button_image", "label")) if one.get("type") == kind and isinstance(its := one.get(field), str) and its]
        return [(how, kind, name.lower()) for how, kind, name in dict.fromkeys(out)]
    except (ValueError, KeyError, AttributeError, TypeError):  # whoever wrote it, it isn't one of these
        return []


def of_window(data):
    """What stands in its bar, or "" """
    try:
        said = json.loads(data).get("title")
    except (ValueError, AttributeError):
        return ""
    return said if isinstance(said, str) else ""


def window_renamed(data, names):
    """The same window, in which scripts and windows have the new names {old: new} -> bytes"""
    if not any(kind in ("script", "window") and name in names for _, kind, name in in_window(data)):
        return data
    whole = json.loads(data)
    for one in whole["au"]["does"].values():
        one |= {how: names[one[how].lower()] for how in ("runs", "opens") if str(one.get(how, "")).lower() in names}
    return json.dumps(whole, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def tables(fields):
    """The variables of all that is in these fields"""
    for key, value in fields.items():
        if key == "VarTable":
            yield value
        elif isinstance(value, dict | list):
            for one in [value] if isinstance(value, dict) else value:
                if isinstance(one, dict):
                    yield from tables(one)


MODEL_FILE = re.compile(r"""(?P<from>\bfrom (?:the )?(?:file |model )?)(?P<long>(?:(?!\bfrom\b)[^"“”,;:\n])+?\.glb)(?![\w-])|(?<![\w"'“-])(?P<alone>(?:[A-ZÀ-Þ][\w'’-]*\s+(?:(?:of|the|and)\s+)*)+[\w'’-]+\.glb)(?![\w-])""")


def as_one(text):
    """A sentence in which the name of a file is one piece: 'boots from "Ranger Boots.glb"'. Without the marks a ranger was read there, and a person with that trade was made. "with Ranger Boots.glb" says
    what it is by its last word, or by the one before "of", so it becomes 'with boots from "Ranger Boots.glb"' """
    def put(hit):
        name = hit["long"] or hit["alone"]
        if not re.search(r"\s", name):
            return hit[0]
        what = "" if hit["from"] else f"{re.sub(r'[^a-zà-þ]', '', re.split(r' of ', name[:-4])[0].split()[-1].lower())} from "
        return f'{hit["from"] or what}"{name}"'
    return MODEL_FILE.sub(put, str(text))
