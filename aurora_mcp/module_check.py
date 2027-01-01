"""Reads the saved .mod so the agent can prove what its clicks really changed.

This file only ever READS the module. All building happens in the toolset.
"""
import contextlib
import hashlib
import io
import json
import re
import struct
import threading
import time

from nwn import erf, gff

import brief
import colortext
import footprint
import gfftree
import modfile  # noqa: F401  it mends erf.Reader
from shelf import Hook

LISTS = {
    "Creature List": "creature", "Placeable List": "placeable", "Door List": "door",
    "WaypointList": "waypoint", "SoundList": "sound", "StoreList": "store",
    "TriggerList": "trigger", "Encounter List": "encounter", "List": "item",
}
ENTRY_POINT = re.compile(r"\b(void\s+main|int\s+StartingConditional)\s*\(")
FULL = set()  # names of fields that have 16 letters by themselves, such as ScriptUserDefine, as soon as one was met


def normal_code(text):
    """Compare code by content: ignore line endings, tabs and trailing spaces."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").expandtabs(4).split("\n")
    return "\n".join(line.rstrip() for line in lines).strip()


def without_comments(code):
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", code, flags=re.S)


def read_module(path, tries=10):
    """All resources in the module. Retries, as the toolset may be mid-save."""
    for attempt in range(tries):
        try:
            with open(path, "rb") as handle:
                archive = erf.Reader(io.BytesIO(handle.read()))
            return {name: archive.read_file(name) for name in archive.filenames}
        except Exception as err:
            if attempt == tries - 1:
                raise RuntimeError(f"Could not read {path}: {err}") from err
            time.sleep(0.5)


SETTLED = 10**8  # nanoseconds: the clock of Windows gives two quick saves the same time, so a file as young as that may have changed though nothing about it tells
AT_HAND = threading.local()  # .read: {the path of a module: (the state of its file, what is in it)}, only while one call of a tool goes on


@contextlib.contextmanager
def read_once():
    """Meanwhile an open module is read again only if its file has changed: one call of a tool asks for its files a hundred times and more, and all of it came from the disk each time. Afterwards nothing
    of it is held, for a module may have a hundred megabytes"""
    if hasattr(AT_HAND, "read"):  # a tool that calls another one
        yield
        return
    AT_HAND.read = {}
    try:
        yield
    finally:
        del AT_HAND.read


def digest(files):
    return {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}


def load_gff(data):
    """-> (its fields, its kind). They belong to who asked, and may be changed. The line that says which version made it isn't among them, see footprint.py"""
    fields, kind = gfftree.read(data)
    return footprint.clean(fields), kind


def packed(fields, kind):
    """The bytes of such a file. The package nwn cuts the name of a field off after 16 letters without a word, and the game looks for it in vain: here that is a ValueError"""
    out = io.BytesIO()
    gfftree.write(out, fields, kind)
    data = out.getvalue()
    at, count = struct.unpack_from("<II", data, 24)  # the names of all fields, each once
    if full := {name for n in range(count) if (name := data[at + 16 * n:at + 16 * n + 16])[-1]} - FULL:
        if long := sorted({name for one in structs_in(fields) for name in one if len(name) > 16}):
            raise ValueError(f"The name of a field has 1 to 16 letters. These don't: {', '.join(long[:8])}")
        FULL.update(full)
    return data


def structs_in(fields):
    """The fields of a file, and those of everything in it"""
    todo = [fields]
    while todo:
        yield (one := todo.pop())
        todo += [part for value in one.values() if isinstance(value, (dict, list)) for part in (value if isinstance(value, list) else [value])]


def with_variables(entry, values, gone=lambda name: False):
    """Sets local variables of a thing, an area or somebody: {name: a whole number, a number with a point or a text}. None takes one away, and so does gone(name) with an old one"""
    rows = [one for one in entry.get("VarTable") or () if str(one["Name"]) not in values and not gone(str(one["Name"]))]
    rows += [gff.Struct(0, Name=gff.CExoString(name), Type=gff.Dword(1 if isinstance(value, int) else 2 if isinstance(value, float) else 3),
                        Value=gff.Int(value) if isinstance(value, int) else gff.Float(value) if isinstance(value, float) else gff.CExoString(value)) for name, value in values.items() if value is not None]
    if rows:
        entry["VarTable"] = gff.List(rows)
    else:
        entry.pop("VarTable", None)


def variables_of(entry):
    """{name: value} of its local variables"""
    return {str(one["Name"]): one["Value"] for one in entry.get("VarTable") or ()}


CHAINS = Hook("module_check.CHAINS", tools=False)  # {script: the variable in which it keeps the one that stood there before it, or {event: variable}}: scripts of libraries that take a place and run the old one first


NAMES = {}  # {variable: the ending of the files that it names, with a space between several}: a thing needs them as much as those in its fields, see named_in


def named_in(rows):
    """[(ending, name, the row it is in)] of the files that a VarTable names: those of NAMES, and the scripts that others keep there, see CHAINS"""
    chained = {name for one in CHAINS for keeps in one.values() for name in ([keeps] if isinstance(keeps, str) else keeps.values())} if rows else ()
    kinds = [(NAMES.get(str(one.get("Name"))) or ("ncs" if str(one.get("Name")) in chained else ""), one) for one in rows]
    return [(kind, name, one) for kind, one in kinds if kind and isinstance(one.get("Value"), str) for name in str(one["Value"]).lower().split()]


def keeps_in(script, event):
    """The variable in which this script keeps the one before it, or "" if it runs no other"""
    found = next((one[script] for one in CHAINS if script in one), "")
    return found if isinstance(found, str) else found.get(event, "")


def scripts_of(entry, event, keeps=None):
    """The scripts that run with an event of a thing or of somebody, the one that stands there first, and behind it those that it runs before its own work. keeps: who has the variables, if that isn't entry: an area has its
    scripts in one file and its variables in the other"""
    out, had, name = [], variables_of(entry if keeps is None else keeps), str(entry.get(event) or "").lower()
    while name and name not in out:
        out.append(name)
        name = str(had.get(keeps_in(name, event)) or "").lower()
    return out


ROW = 6  # The game has room for eight scripts that run one inside another. The last of a row is mostly one of its own, and that runs up to two more: x2_def_spawn, nw_c2_default9, x3_name_gen


def fits(row, event, script):
    """Whether one more script finds room in a row where each runs the one before it. One too many would be left out by the game, and nobody would see which"""
    if len(row) >= ROW:
        raise ValueError(f"{len(row)} scripts run one inside another at {event} already ({', '.join(row)}), and the game has room for no more: {script} doesn't fit in. Nothing was changed there. "
                         "Take one of them off first, or let one script of the user's do what two do now: one that calls several in turn needs only two places.")


def set_script(entry, event, script):
    """Puts a script into an event. One of a library that runs another first stays in front, and this one takes the place of what it ran until now"""
    front = [name for name in scripts_of(entry, event) if keeps_in(name, event)]
    if script not in front and front:
        fits(front, event, script)
        with_variables(entry, {keeps_in(front[-1], event): script})
    elif not front:
        entry[event] = gff.ResRef(script)


def hung(entry, event, script):
    """Puts a script of the user's into an event, "" takes theirs away -> what they should hear, if one of ours is there. That one stays in front and runs theirs: else what it does would be lost without a
    word, such as what lies in a chest by chance"""
    ours = [name for name in scripts_of(entry, event) if keeps_in(name, event)]
    if not ours or script in ours:
        entry[event] = entry[event] if ours else gff.ResRef(script)
        return ""
    set_script(entry, event, script or None)
    return f"{', '.join(ours)} stays at {event}{f' and runs {script} first' if script else ''}"


def in_front(entry, event, script, keeps=None):
    """Puts a script that runs another first (CHAINS) in front of what runs with an event -> whether it is new there. Where it is in the row already it stays: in front of one that runs it, both would call each other for ever"""
    if script in (row := scripts_of(entry, event, keeps)):
        return False
    if not (name := keeps_in(script, event)):
        raise ValueError(f"{script} keeps no other script at {event}: its library has to say in module_check.CHAINS in which variable it does. What stood there before would be lost.")
    fits(row, event, script)
    with_variables(entry if keeps is None else keeps, {name: row[0] if row else None})
    entry[event] = gff.ResRef(script)
    return True


def taken_out(entry, event, script, keeps=None):
    """Takes such a script out of an event, wherever in the row it stands: what it ran is run by the one in front of it now -> whether it was there"""
    if script not in (row := scripts_of(entry, event, keeps)):
        return False
    at = row.index(script)
    behind = row[at + 1] if at + 1 < len(row) else ""
    with_variables(entry if keeps is None else keeps, {keeps_in(script, event): None} | ({keeps_in(row[at - 1], event): behind or None} if at else {}))
    if not at:
        entry[event] = gff.ResRef(behind)
    return True


def objects_in(git_data):
    root, _ = load_gff(git_data)
    found = []
    for list_name, kind in LISTS.items():
        for entry in root.get(list_name, []):
            def pick(*names):
                return next((entry[n] for n in names if n in entry), None)
            found.append({
                "kind": kind,
                "tag": str(pick("Tag") or ""),
                "resref": str(pick("TemplateResRef", "ResRef") or ""),
                "x": round(float(pick("XPosition", "X") or 0), 2),
                "y": round(float(pick("YPosition", "Y") or 0), 2),
                "z": round(float(pick("ZPosition", "Z") or 0), 2),
            })
    return found


def plain(value):
    """GFF value -> something JSON can hold."""
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    if isinstance(value, bytes):
        return value.hex()
    if isinstance(value, float):
        return round(float(value), 4)
    if isinstance(value, int):
        return int(value)
    if isinstance(value, gff.CExoLocString) and len(value.entries) == 1:
        return next(iter(value.entries.values()))  # a text of its own; a number beside it is only the original's
    return str(value)


def follow(value, path):
    """Walk a path such as 'Creature List/0/Tag'."""
    for part in [p for p in (path or "").split("/") if p]:
        if isinstance(value, list):
            if not part.isdigit() or int(part) >= len(value):
                raise ValueError(f"{part!r} isn't a valid index; the list has {len(value)} entries (from 0)")
            value = value[int(part)]
        elif isinstance(value, dict):
            if part not in value:
                raise ValueError(f"No field {part!r}. Fields here: {', '.join(value)}")
            value = value[part]
        else:
            raise ValueError(f"{part!r}: there is nothing below this value")
    return value


class ModuleCheck:
    def __init__(self, path):
        self.path = path
        self.ahead = {}  # files the toolset has taken in and not saved yet
        self.took = {}  # the same for the next save alone: what stands in them is meant so, also what is not there any more
        self.stale = {}  # script -> .ncs hash that didn't change when its source did
        self.fresh = set()  # scripts that the compiler has just taken: if their .ncs is the same as before, only comments changed
        self.baseline = digest(self.files()) if path.exists() else {}

    def files(self):
        try:
            about = self.path.stat()
        except FileNotFoundError:
            raise RuntimeError(f"{self.path.name} hasn't been saved yet") from None
        state, read = (about.st_mtime_ns, about.st_size, about.st_ino), getattr(AT_HAND, "read", {})
        if read.get(self.path, [None])[0] != state:  # asked before it is read: if the toolset saves just now, the state is another one the next time
            read[self.path] = state if time.time_ns() - about.st_mtime_ns > SETTLED else None, read_module(self.path)
        return {**read[self.path][1], **self.ahead}

    def before_save(self):
        """Call just before saving, so 'changed' means 'changed by the latest save'."""
        self.baseline = digest(self.files()) if self.path.exists() else {}

    def after_save(self):
        self.ahead, self.took, fresh, self.fresh = {}, {}, self.fresh, set()
        now = digest(self.files())
        for name, new in now.items():
            if name.endswith(".nss"):
                ncs = name[:-4] + ".ncs"
                old = self.baseline.get(name)
                if old and old != new and ncs in now and self.baseline.get(ncs) == now[ncs] and name[:-4] not in fresh:
                    self.stale[name[:-4]] = now[ncs]

    def fields(self, name, path=None):
        files, name = self.files(), name.lower()
        if name not in files:
            raise ValueError(f"{name} is not in the saved module")
        root, _ = load_gff(files[name])
        if path in LISTS and name.endswith(".git") and path not in root:
            return []  # an area without a trigger may be saved without the list for them
        value = follow(root, path)
        return colortext.own_words(value) if isinstance(value, gff.CExoLocString) and value.entries else plain(value)

    def verify_field(self, name, path, expected):
        actual = self.fields(name, path)
        if isinstance(actual, (int, float)):
            try:
                same = abs(float(actual) - float(expected)) < 0.01
            except ValueError:
                same = False
        else:
            same = colortext.same(str(expected), str(actual))
        return same, f"{name} {path} is {json.dumps(actual)}" + ("" if same else f", not {expected!r}")

    def inspect(self, name=None):
        files = self.files()
        if name:
            name = name.lower()
            own = getattr(getattr(self, "path", None), "stem", "").lower().removesuffix("_agent")
            if name not in files and own and name.removesuffix(".mod").removesuffix("_agent") == own:  # small models give the name of the module, and mean all of it
                name = None
        if name:
            if name not in files:
                close = [n for n in files if name.split(".")[0] in n][:20]
                return f"{name} is not in the saved module. Similar names: {close}"
            data = files[name]
            if name.endswith(".nss"):
                return data.decode("cp1252", "replace")[:12000]
            if name.endswith(".git"):
                return brief.table(objects_in(data))
            try:
                return (f"{line}\n" if (line := footprint.found(data)) else "") + json.dumps(plain(load_gff(data)[0]), ensure_ascii=False)[:12000]
            except Exception:
                return f"{name}: {len(data)} bytes, not a readable text or GFF resource"
        areas = []
        for res, data in files.items():
            if res.endswith(".are"):
                root, _ = load_gff(data)
                git = files.get(res[:-4] + ".git")
                areas.append({
                    "area": res[:-4], "tag": str(root.get("Tag", "")),
                    "tileset": str(root.get("Tileset", "")),
                    "size": f"{int(root.get('Width', 0))} x {int(root.get('Height', 0))}",
                    "objects": len(objects_in(git)) if git else 0,
                })
        scripts = sorted(n[:-4] for n in files if n.endswith(".nss"))
        return f"The latest save: {self.changes(60)}\n{len(areas)} areas:\n{brief.table(areas)}\n{len(scripts)} scripts: {', '.join(scripts) or 'none'}"[:12000]

    def changes(self, most=15):
        """What the latest save changed, in short"""
        now, old = digest(self.files()), self.baseline
        kinds = {"new": sorted(set(now) - set(old)), "changed": sorted(n for n in now if n in old and now[n] != old[n]), "gone": sorted(set(old) - set(now))}
        return "; ".join(f"{word} {', '.join(names[:most])}" + (f" and {len(names) - most} more" if len(names) > most else "") for word, names in kinds.items() if names) or "nothing changed"

    def verify_script(self, name, expected=None):
        """-> (passed, explanation)"""
        name = name.lower().removesuffix(".nss")
        files = self.files()
        source, compiled = files.get(name + ".nss"), files.get(name + ".ncs")
        if source is None:
            return False, f"{name}.nss is not in the saved module. Was the MODULE saved, not just the script?"
        text = source.decode(colortext.WHOLE)
        if expected is not None and normal_code(text) != normal_code(colortext.in_script(expected)):
            return False, f"{name}.nss was saved, but its text differs from what was entered."
        if not ENTRY_POINT.search(without_comments(text)):
            return True, f"{name}.nss is saved. It has no main() or StartingConditional(), so it's an include and compiles to nothing."
        if compiled is None or not compiled.startswith(b"NCS V1.0"):
            return False, f"{name}.nss is saved but there is no compiled {name}.ncs. Compiling failed or didn't run."
        if self.stale.get(name) == hashlib.sha256(compiled).hexdigest():
            return False, (f"{name}.nss changed but {name}.ncs is identical to before, so the compiled "
                           "file may be stale. Compile again and read the compiler message on screen. "
                           "If only comments changed, this is expected: say so to the user.")
        return True, f"{name}.nss is saved and compiled ({len(compiled)} byte .ncs)."

    def verify_object(self, area, match, x=None, y=None, tolerance=1.0):
        files = self.files()
        git = files.get(area.lower().removesuffix(".git") + ".git")
        if git is None:
            return False, f"No area with resref {area!r} in the saved module."
        hits = [o for o in objects_in(git) if match.lower() in (o["tag"].lower(), o["resref"].lower())]
        if not hits:
            return False, f"No object with tag or resref {match!r} in {area}."
        if (x is None) != (y is None):
            return False, "Give both x and y, or neither."
        if x is None:
            return True, f"Found: {json.dumps(hits[:10])}"
        near = [o for o in hits if abs(o["x"] - x) <= tolerance and abs(o["y"] - y) <= tolerance]
        if near:
            return True, f"Found within {tolerance} m: {json.dumps(near[:10])}"
        return False, f"Object exists but not at ({x}, {y}): {json.dumps(hits[:10])}"
