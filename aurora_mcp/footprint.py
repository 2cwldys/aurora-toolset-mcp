"""Which version made or changed something: one short line in its comment, "Aurora toolset MCP, update 74 | weapons 1.0 | 2026-12-25". So a fault can be traced to where it came from.
Only the engine writes and reads it, here. Whoever reads a file with module_check.load_gff doesn't see the line, and a file that was changed has none until it goes out: so a later change
replaces it, and what people wrote stays."""
import contextlib
import functools
import re
import time
from pathlib import Path

import colortext
import settings

NOTES = Path(__file__).resolve().parents[1] / "patchnotes"
LINE = re.compile(r"\s*Aurora toolset MCP(?:, update \d+)?(?: \| [\w ]+? \d[\d.]*)? \| \d{4}-\d\d-\d\d")
OF_LIBRARY = re.compile(r" \| [\w ]+? \d[\d.]* \| ")
SIGN = b"Aurora toolset MCP"
ORIGIN = re.compile(r"Brought from ([^\r\n|>]{1,60}) > ([\w.]{1,20}) \| \d{4}-\d\d-\d\d(?P<own> \| own)?")  # in what came from another module, which others may have made: it never gets a line of ours
FIELDS = "Comment", "Comments"  # of blueprints, of areas
settings.KNOWN["version line"] = ({"on": "a short line in the comment of what is made or changed: the update, the library and the day", "off": "nothing is written there"}, "Seeing later which version made something")
working = [""]  # "weapons 1.0" while a library works, the last one counts
worked = {}  # {"rooms 1.0": True} of each library that did something in this call of a tool, in their order: a file keeps only the last one


@functools.cache
def update():
    """The number of the newest patch note, 0 without them"""
    return max((int(path.name[:4]) for path in NOTES.glob("[0-9][0-9][0-9][0-9]-*.md")), default=0)


@contextlib.contextmanager
def by(library, counts=True):
    """While a library makes something. None: the engine itself. The outermost one begins a call. counts=False: whether it did anything is seen afterwards, see did"""
    if len(working) == 1:
        worked.clear()
    working.append(f"{library.name} {library.version}" if library else "")
    if counts:
        did()
    try:
        yield
    finally:
        working.pop()


def did():
    """The library that works now did something in this call"""
    if working[-1]:
        worked.pop(working[-1], None)  # again: then it is the last one
        worked[working[-1]] = True


@contextlib.contextmanager
def by_the_last():
    """While the engine writes what a library planned: the last one that did something in this call"""
    working.append(working[-1] or next(reversed(worked), ""))
    try:
        yield
    finally:
        working.pop()


def line():
    """The line for what is made now, or "" if the user wants none"""
    if settings.of("version line") == "off":
        return ""
    return " | ".join(filter(None, ("Aurora toolset MCP" + (f", update {update()}" if update() else ""), working[-1], time.strftime("%Y-%m-%d"))))


def without(text):
    """A comment as people wrote it"""
    return LINE.sub("", text) if SIGN.decode() in text else text


def clean(fields):
    """Takes the line out of what was read from a file"""
    for name in FIELDS:
        if SIGN.decode() in (text := str(fields.get(name, ""))):
            fields[name] = type(fields[name])(without(text))
    return fields


def found(data):
    """The line in a file of a module, or """""
    hit = LINE.search(data.decode("cp1252", "replace")) if SIGN in data else None
    return hit[0].strip() if hit else ""


def marked(files, again=False, before=()):
    """{name: bytes} with the line in each blueprint, area, script and own model that has none. The others stay as they are. again: in place of the one that is there. before: {name: bytes} as they were: what
    a library made keeps its line when the engine itself changes something in it, such as the way out of an area"""
    if not (now := line()):
        return files
    was = {name: old for name in files if name in before and OF_LIBRARY.search(old := found(before[name]))} if before and not working[-1] else {}
    return {name: with_line(name.lower(), data, was.get(name, now), again) for name, data in files.items()}


def origin(data):
    """(the module that a file was brought from, its name there), or None"""
    hit = ORIGIN.search(data.decode("cp1252", "replace")) if b"Brought from " in data else None
    return (hit[1], hit[2]) if hit else None


def of_others(data):
    """The module of somebody else that a file came from, or "". What the user made there themselves is no matter for whoever publishes it"""
    hit = ORIGIN.search(data.decode("cp1252", "replace")) if b"Brought from " in data else None
    return hit[1] if hit and not hit["own"] else ""


def own_words(comment):
    """A comment without the note of the module that the thing came from. A name like "Red Keep" in there is no wish for red, and no keep"""
    return re.sub(rf"\s*{ORIGIN.pattern}", "", str(comment))


def wish_in(comment, mark=""):
    """The one line of a comment that says what a library was asked for, without the mark that it begins with. All else in there is somebody's own, and nothing that was wished for"""
    return parted(comment, mark)[1]


def with_wish(comment, wish, mark=""):
    """The comment with other words in that line. What somebody wrote there stays, and so does the note of the module that the thing came from"""
    before, _, after = parted(comment, mark)
    return "\r\n".join(filter(None, (before, mark + wish, after)))


def parted(comment, mark):
    """-> (what stands before that line, the line without its mark, what stands behind it)"""
    text, note = own_words(comment), ORIGIN.search(str(comment))
    before, _, rest = text.rpartition(mark) if mark else ("", "", text)
    if mark and mark not in text:
        before, rest = text, ""
    wish, _, after = rest.partition("\n")
    return before.strip(), wish.strip(), "\r\n".join(filter(None, (after.strip(), note and note[0])))


def said(module):
    """The name of a module as it stands in a note"""
    return re.sub(r"[^ -=?-{}~]", "", module)[:60].strip() or "another module"


def from_module(name, data, module, old, own=False):
    """The same file with a note of where it came from: whoever publishes the module has to know. old: its name there, own: whether that module is the user's work. The first note stays"""
    if origin(data) or name[-4:-2] != ".u" and name[-4:] not in (".are", ".nss"):
        return data
    now = f"Brought from {said(module)} > {old} | {time.strftime('%Y-%m-%d')}{' | own' * own}"
    return data.rstrip() + at_the_end(data, now) if name.endswith(".nss") else noted(data, now, "Comments" if name.endswith(".are") else "Comment")


def at_the_end(script, now):
    """What comes after the text of a script, with the line ends that it has itself: git shows a file with both kinds as changed from top to bottom"""
    end = "\r\n" if b"\r\n" in script else "\n"
    return f"{end}{end}// {now}{end}".encode("cp1252")


def bare(data):
    """The text of a script without any of these notes"""
    return re.sub(rf"(?m)^// {ORIGIN.pattern}[ \t]*\r?$", "", scriptless(data))


def with_line(name, data, now, again):
    if not again and found(data) or origin(data):
        return data
    if name.endswith(".mdl"):  # as text, and written by us: those of others begin with a line of their program
        return f"# {now}\n".encode("ascii") + data if data.startswith(b"newmodel") else data
    if name.endswith(".nss"):  # at the end: the compiler tells its faults by the number of the line
        return scriptless(data).encode("latin1") + at_the_end(data, now)
    return noted(data, now) if name[-4:-2] == ".u" or name.endswith(".are") else data


def noted(data, now, new=""):
    """A blueprint or an area with these words at the end of its comment. new: the field to make if it has none"""
    from module_check import load_gff, packed
    try:
        fields, kind = load_gff(data)
    except Exception:  # noqa: BLE001  it goes its way as it is: whoever takes it says what is wrong with it
        return data
    field = next((one for one in FIELDS if one in fields), None)
    if not field:
        if not new:
            return data
        from nwn import gff
        fields[field := new] = gff.CExoString("")
    text = str(fields[field])
    fields[field] = type(fields[field])(f"{text}\r\n{now}" if text else now)
    return packed(fields, kind)


def on_script(code):
    """The text of a script with the line of now instead of the one it had"""
    now, code = line(), re.sub(rf"(?m)\s*^//{LINE.pattern}[ \t]*$", "", colortext.in_script(code))
    return f"{code.rstrip()}\n\n// {now}\n" if now else code


def same(one, other):
    """Whether two files of a module differ in nothing but that line"""
    if one == other or one is None or other is None or SIGN not in one and SIGN not in other:
        return one == other
    from module_check import load_gff, packed
    try:
        return packed(*load_gff(one)) == packed(*load_gff(other))
    except Exception:  # noqa: BLE001  it is text
        return scriptless(one).strip() == scriptless(other).strip()


def scriptless(data):
    """The text of a script, or of a model, without the line. latin1 keeps every byte"""
    return re.sub(rf"(?m)\s*^(?://|#){LINE.pattern}[ \t]*\r?$", "", data.decode("latin1")).rstrip()
