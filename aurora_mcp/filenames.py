"""The names that files of a module speak of: a script by its calls, a thing by its fields. And giving them other names, where one is taken. Engine."""
import bisect
import re

from nwn import gff

import footprint

# what a call in a script does with a name: (which of its arguments, how, what kind of name)
CALLS = {"GetObjectByTag": (0, "looks for", "tag"), "GetWaypointByTag": (0, "looks for", "tag"), "GetNearestObjectByTag": (0, "looks for", "tag"), "GetItemPossessedBy": (1, "looks for", "tag"),
         "CreateItemOnObject": (0, "gives", "blueprint"), "CreateObject": (1, "makes", "blueprint"), "ExecuteScript": (0, "runs", "script"), "SetEventScript": (2, "runs", "script"), "ActionStartConversation": (1, "starts", "conversation"),
         "BeginConversation": (0, "starts", "conversation"), "AddJournalQuestEntry": (0, "writes", "quest")}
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


def rewritten(code, known, names):
    """A script in which the files in names {old: new} have their new names. What only looks alike stays: a tag, a text that somebody says, a comment"""
    plain = bare(code)
    spots = [(m.start(2), m.end(2), names[m[2].lower()]) for m in INCLUDE.finditer(plain) if m[2].lower() in names]
    for _, _, kind, name, _, (begin, end) in calls(plain, known):
        if kind in ("script", "blueprint", "conversation") and name.lower() in names:
            spots.append((begin + len(plain[begin:end]) - len(plain[begin:end].lstrip()), begin + len(plain[begin:end].rstrip()), f'"{names[name.lower()]}"'))
    for begin, end, new in sorted(set(spots), reverse=True):
        code = code[:begin] + new + code[end:]
    return code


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


def named(names):
    """For changed: the files in names {old: new} get their new names"""
    return lambda key, value: gff.ResRef(names[str(value).lower()]) if isinstance(value, gff.ResRef) and str(value).lower() in names and role(key) else value
