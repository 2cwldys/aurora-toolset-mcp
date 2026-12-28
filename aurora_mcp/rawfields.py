"""Every value of a file of the module as it stands there, by its path: "HitPoints", "ClassList/0/ClassLevel". For what no window has a place for, such as a field that another program knows, or one that is wrong. A new
value keeps the kind that the field has, and one that doesn't fit there is refused with what would. Pure: whoever calls it writes the files. Engine."""
import copy
import difflib
import math
import re

from nwn import gff

import colortext
import merging
import textform
import tongues
import whole
from module_check import LISTS, load_gff, packed

NUMBERS = {gff.Byte: (0, 0xFF), gff.Char: (-0x80, 0x7F), gff.Word: (0, 0xFFFF), gff.Short: (-0x8000, 0x7FFF), gff.Dword: (0, 0xFFFFFFFF), gff.Int: (-0x80000000, 0x7FFFFFFF), gff.Dword64: (0, (1 << 64) - 1),
           gff.Int64: (-(1 << 63), (1 << 63) - 1)}
KINDS = {kind.FIELD_KIND.name.lower(): kind for kind in (*NUMBERS, gff.Float, gff.Double, gff.CExoString, gff.ResRef, gff.CExoLocString, gff.List)}
CALLED = {"text": gff.CExoString, "string": gff.CExoString, "name": gff.CExoLocString, "words": gff.CExoLocString, "file": gff.ResRef, "number": gff.Int, "tick": gff.Byte}  # as people say it
NEW = re.compile(r"\s*(?P<kind>\w+)\s*:\s*(?P<value>.*)", re.S)
SHOWN = 400  # entries of a list
ROWS = {kind: name for name, kind in LISTS.items()}  # "placeable": "Placeable List"
NUMBERED = {("fac", "FactionList"): "a faction is known by its number in all of the module, and the ones behind it would move up", ("dlg", "EntryList"): "a line is known by its number, and the ones behind it would move up",
            ("dlg", "ReplyList"): "a line is known by its number, and the ones behind it would move up", ("are", "Tile_List"): "each tile has its number, and the ones behind it would move up"}  # what may not go out of there


def kind_of(value):
    return "struct" if isinstance(value, gff.Struct) else "list" if isinstance(value, list) else value.FIELD_KIND.name.lower()


def shown(value):
    """What people read of a value. Of a list, a struct or mere bytes only how much it is"""
    if isinstance(value, gff.Struct) or isinstance(value, list) or isinstance(value, bytes | bytearray):
        return len(value)
    if isinstance(value, gff.CExoLocString):
        return colortext.read(colortext.own_words(value)) or (f"#{int(value.strref)}" if int(value.strref) != textform.NOTHING else "")
    return textform.short(value) if isinstance(value, gff.Float) else str(value) if isinstance(value, str) else float(value) if isinstance(value, float) else int(value)


def step(value, part, whole):
    """One step down -> (the name or the number as it is, what stands there)"""
    if isinstance(value, list):
        if not part.isdigit() or int(part) >= len(value):
            raise ValueError(f"There is no {part!r} in {whole}: it has {len(value)} entries" + (f", 0 to {len(value) - 1}" if value else "") + ". Nothing was changed.")
        return int(part), value[int(part)]
    if not isinstance(value, dict):
        raise ValueError(f"There is nothing below a single value: {whole}. Nothing was changed.")
    name = part if part in value else next((one for one in value if one.lower() == part.lower()), None)
    if name is None:
        near = difflib.get_close_matches(part.lower(), {one.lower(): one for one in value}, 4, 0.5)
        there = [one for one in value if one.lower() in near] or list(value)[:40]
        raise KeyError(f"There is no field {part!r}. {'Similar' if near else 'There are'}: {', '.join(there)}")
    return name, value[name]


def parts_of(path):
    return [part.strip() for part in str(path).split("/") if part.strip()]


def follow(root, path):
    value = root
    for part in parts_of(path):
        _, value = step(value, part, path)
    return value


def places_of(key, files):
    """Where in which files the thing stands that a window calls so -> [(file, path)], an area has two"""
    kind, _, code = key.partition(":")
    if kind == "module":
        return [("module.ifo", "")]
    if kind == "area":
        return [(f"{code}.are", ""), (f"{code}.git", "")]
    if kind == "thing":
        area, its, n = code.split("/")
        return [(f"{area}.git", f"{ROWS[its]}/{int(n)}")]
    if kind == "quest":
        rows = load_gff(files["module.jrl"])[0].get("Categories", ()) if "module.jrl" in files else ()
        return [("module.jrl", f"Categories/{n}") for n, one in enumerate(rows) if str(one.get("Tag", "")).lower() == code.lower()][:1]
    if kind == "faction":
        return [("repute.fac", f"FactionList/{int(code)}")] if "repute.fac" in files else []
    return [(code, "")] if kind in ("blueprint", "talk") else []


def seen(files, key, opened=(), lengths=None):
    """What a window shows of it: {"kinds": all there are, "places": [{"file", "path", "levels": {path: rows and more, for the place itself and for each that is open}}]}. lengths: {path: how many entries of it}"""
    out = []
    for file, base in places_of(key, files):
        if file not in files:
            continue
        root, levels = load_gff(files[file])[0], {}
        for path in [base, *(one[len(file) + 1:] for one in opened if one.startswith(f"{file}/"))]:
            try:
                levels[path] = rows_of(follow(root, path), most=(lengths or {}).get(f"{file}/{path}", SHOWN))
            except (ValueError, KeyError):  # it was open, and is gone
                continue
        if base in levels:
            out.append({"file": file, "path": base, "levels": levels})
    if not out:
        raise ValueError("There are no raw fields of this")
    return {"kinds": list(KINDS), "places": out}


def level(files, file, path="", start=0):
    """What stands in one place of a file: {"rows": [[its name, its kind, what it says, what it is if it is an entry of a list]], "more": how many follow}"""
    return rows_of(follow(load_gff(files[file])[0], path), start)


def rows_of(value, start=0, most=SHOWN):
    if isinstance(value, list):
        some = value[start:start + most]
        return {"rows": [[str(start + n), "struct", len(one), merging.title(one) if isinstance(one, dict) else ""] for n, one in enumerate(some)], "more": len(value) - start - len(some)}
    if not isinstance(value, dict):
        raise ValueError("There is nothing below a single value")
    return {"rows": [[name, kind_of(one), shown(one), ""] for name, one in value.items()], "more": 0}


def made(kind, said, was=None):
    """A value of this kind out of what somebody said. was: what stood there"""
    name = kind.FIELD_KIND.name.lower()
    if kind in NUMBERS:
        low, high = NUMBERS[kind]
        text = {"true": "1", "yes": "1", "false": "0", "no": "0"}.get(str(said).strip().lower(), str(said).strip())
        try:
            number = int(text, 0) if re.fullmatch(r"[-+]?0x[0-9a-fA-F]+", text) else int(float(text)) if re.fullmatch(r"[-+]?\d+\.0*", text) else int(text)
        except ValueError:
            raise ValueError(f"it is a whole number ({name}), and {said!r} is none") from None
        if not low <= number <= high:
            raise ValueError(f"it is a {name}, so it goes from {low} to {high}, and {said} is outside")
        return kind(number)
    if kind in (gff.Float, gff.Double):
        try:
            number = float(str(said).strip())
        except ValueError:
            raise ValueError(f"it is a number, and {said!r} is none") from None
        if not math.isfinite(number) or kind is gff.Float and abs(number) > 3.4e38:
            raise ValueError(f"{said} is no number that fits there")
        return kind(number)
    if kind is gff.ResRef:
        text = str(said).strip()
        if not re.fullmatch(r"[\w\-]{0,16}", text, re.A):
            raise ValueError(f"it is the name of a file without its ending: up to 16 letters, digits and _, not {said!r}")
        return gff.ResRef(text)
    if kind is gff.CExoLocString:
        if hit := re.fullmatch(r"\s*#(\d+)\s*", str(said)):  # a text of the talk table
            return gff.CExoLocString(int(hit[1]), {})
        return tongues.say(was, str(said))
    if kind is gff.CExoString:
        return gff.CExoString(str(said))
    raise ValueError(f"a {name} has no value of its own: change what is in it")


def changed(files, what, values):
    """what: "ada.utc", or a place in it: "hall.git > Creature List/0". values: {path: new value}, {path: "int: 5"} for a field that isn't there yet, {"Remove": path}, {"Copy": path of an entry of a list: another one
    like it stands at the end} -> ({file: bytes}, [what to say])"""
    file, _, base = (one.strip() for one in what.strip().partition(">"))
    file = file.lower()
    if file not in files:
        near = difflib.get_close_matches(file, files, 5, 0.6)
        raise ValueError(f"There is no file {file!r} in the module." + (f" Similar: {', '.join(near)}." if near else "") + " It is said with its ending, such as ada.utc, hall.git or module.ifo. Nothing was changed.")
    if file.rpartition(".")[2] in ("nss", "ncs", "ndb"):
        raise ValueError(f"{file} has no fields: read_script and make_script are for it. Nothing was changed.")
    root, form = load_gff(files[file])
    told = []
    for key, said in values.items():
        does = re.sub(r"[\W_]", "", key).lower()
        path = "/".join(parts_of(f"{base}/{said if does in ('remove', 'copy') else key}"))
        above, last = path.rpartition("/")[::2]
        try:
            home = follow(root, above)
            if does == "remove":
                name, _ = step(home, last, path)
                if why := isinstance(home, list) and NUMBERED.get((file[-3:], above)):
                    raise ValueError(f"it can't go out: {why}")
                del home[name]
                told.append(f"{path} is gone")
                continue
            if does == "copy":
                name, one = step(home, last, path)
                if not isinstance(home, list):
                    raise ValueError(f"{path} is no entry of a list, so there can't be a second one")
                home.append(copy.deepcopy(one))
                told.append(f"{above}/{len(home) - 1} is another one like {path}")
                continue
            try:
                name, was = step(home, last, path)
            except KeyError as err:
                hit = NEW.fullmatch(str(said))
                kind = hit and (KINDS.get(hit["kind"].lower()) or CALLED.get(hit["kind"].lower()))
                if not kind:
                    raise ValueError(f"{err.args[0]}. For a new one say its kind, too: {{\"{path}\": \"int: 5\"}}, one of {', '.join(KINDS)}") from None
                home[last] = gff.List() if kind is gff.List else made(kind, hit["value"])
                told.append(f"{path} is new: {shown(home[last])}")
                continue
            home[name] = made(type(was), said, was)
            told.append(f"{path} is {shown(home[name])!r} now, and was {shown(was)!r}")
        except (ValueError, KeyError) as err:
            why = str(err.args[0]).removesuffix(" Nothing was changed.").removesuffix(".")
            raise ValueError(f"{path}: {why}. Nothing was changed.") from None
    if file.endswith(".are") and int(root.get("Width", 0)) * int(root.get("Height", 0)) != len(root.get("Tile_List", ())):
        raise ValueError(f"{file}: it would have {len(root.get('Tile_List', ()))} tiles and {root.get('Width', 0)} x {root.get('Height', 0)} places for them, and no program opens that. "
                         f'set_properties("{file[:-4]}", {{"Size": "20 x 16"}}) makes an area larger or smaller. Nothing was changed.')
    new = {file: packed(root, form)}
    if file.endswith(".git") and (notes := files.get(f"{file[:-4]}.gic")):  # there each thing has its comment, by its number
        new[f"{file[:-4]}.gic"] = whole.in_step(notes, files[file], new[file])
    return new, [f"{file}: {'; '.join(told)}"]
