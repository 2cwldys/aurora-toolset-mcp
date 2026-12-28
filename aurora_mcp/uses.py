"""Where something is used: who carries an item, which door leads into an area, who says a conversation, what runs a script, who belongs to a faction. What a file says by a name counts, and in a script each string that is
the whole name. A name that a script puts together, or that only a hak or a server knows, isn't found: so nothing found doesn't mean that it can go. Pure. Engine."""
import functools
import re

import colortext
import creatures
import everywhere
import filenames
import reading
from filelist import named
from module_check import NAMES, load_gff

STRING = re.compile(r'//[^\n]*|/\*.*?\*/|"([^"\n]*)"', re.S)
SILENT = {"Tag", "Mod_Tag", "Comment", "Comments", "Area_Name"}  # what something is called itself, and what nobody but the builder reads. The list of all areas says nothing either
INSIDE = {"ItemList", "Equip_ItemList"}
MANY = re.compile(r"\s*[;,|]\s*")  # "wolf1;wolf2" in a variable or a script are two. Those with only a space between are in module_check.NAMES
SPOKEN = re.compile(r"\b(?:\w*Speak\w*|FloatingText\w*|SendMessage\w*|Print\w*|WriteTimestampedLogEntry)\s*\([^()]*$")  # what is said there is a word, and no name
FACTION = {"FactionID", "Faction"}
HOW = {"Conversation": "says it", "LinkedTo": "leads there", "KeyName": "opens with it", "Quest": "a line is about it", "Speaker": "says a line", "Mod_Entry_Area": "players begin there", "EquippedRes": "wears or holds it",
       "FactionID": "belongs to it", "Faction": "belongs to it"}
PRINT = {"creature": "utc", "placeable": "utp", "door": "utd", "waypoint": "utw", "trigger": "utt", "encounter": "ute", "sound": "uts", "store": "utm", "item": "uti"}
ENDS = {"dlg": "talk", "nss": "script", "jui": "window", "are": "area", **{one: "blueprint" for one in everywhere.PRINTS}}
ORDER = ("area", "thing", "module", "blueprint", "talk", "line", "window", "script")
MOST = 200
LINE = 120  # letters of a line of a script


def _values(node, way=()):
    """(the way to it, its field, the value) of all below a node"""
    for field, value in node.items():
        if isinstance(value, dict):
            yield from _values(value, (*way, field))
        elif isinstance(value, list):
            for n, one in enumerate(value):
                if isinstance(one, dict):
                    yield from _values(one, (*way, field, n))
        elif field not in SILENT and isinstance(value, str | int) and value != "":
            yield (*way, field), field, value


@functools.lru_cache(maxsize=2000)
def _said(name, data):
    """[(way, field, value)] of a file, or [((line,), all of that line, string)] of a script"""
    if not name.endswith(".nss"):
        root = load_gff(data)[0]
        return tuple((way, field, value if isinstance(value, int) else str(value)) for way, field, value in _values(root))
    text, out = colortext.read(data.decode(colortext.WHOLE)), []
    for hit in STRING.finditer(text):
        begin, end = text.rfind("\n", 0, hit.start()) + 1, text.find("\n", hit.end())
        if hit[1] and not SPOKEN.search(text[begin:hit.start()]):
            out.append(((text.count("\n", 0, hit.start()) + 1,), " ".join(text[begin:end if end >= 0 else None].split()), hit[1]))
    return tuple(out)


def _variable(way, field, root):
    """The name of the variable that this value is in, or "" """
    if field != "Value" or "VarTable" not in way:
        return ""
    for part in way[:-1]:
        root = root[part]
    return str(root.get("Name", ""))


def _kind_there(name, way):
    """What a name of a blueprint in this place is one of: "uti" in what somebody carries"""
    if INSIDE & {*way} or way[-1] in ("InventoryRes", "EquippedRes"):
        return "uti"
    if name.endswith(".git") and way[0] in everywhere.LISTS:
        return PRINT.get(everywhere.LISTS[way[0]])
    return "utc" if "CreatureList" in way else None


def meant(files, key):
    """What stands for it elsewhere -> {"title", "file": names of files, "end": which kind of file that is, "tags", "quest", "faction", "ways": tags of the doors and waypoints of an area}"""
    kind, _, code = key.partition(":")
    out = {"title": code, "file": "", "end": "", "tags": set(), "ways": {}, "quest": "", "faction": None}
    gone = ValueError(f"{key} isn't in the module any more")
    if kind in ("blueprint", "talk", "script", "window"):
        if code not in files:
            raise gone
        stem, _, end = code.rpartition(".")
        out |= {"title": named(code, files), "file": stem, "end": end}
        if kind == "blueprint":
            out["tags"] = {str(load_gff(files[code])[0].get("Tag", "")).lower()} - {""}
    elif kind == "area":
        if f"{code}.are" not in files:
            raise gone
        out |= {"title": named(f"{code}.are", files), "file": code, "end": "are", "tags": {str(load_gff(files[f"{code}.are"])[0].get("Tag", "")).lower()} - {""}}
        things = load_gff(files[f"{code}.git"])[0] if f"{code}.git" in files else {}
        out["ways"] = {str(one.get("Tag", "")).lower(): reading.titled(one) for name in ("Door List", "WaypointList") for one in things.get(name, ()) if one.get("Tag")}
    elif kind == "thing":
        area, its, n = code.split("/")
        rows = load_gff(files[f"{area}.git"])[0].get(next(name for name, one in everywhere.LISTS.items() if one == its), ()) if f"{area}.git" in files else ()
        if int(n) >= len(rows):
            raise gone
        out |= {"title": reading.titled(rows[int(n)]), "tags": {str(rows[int(n)].get("Tag", "")).lower()} - {""}}
    elif kind == "quest":
        out |= {"title": code, "quest": code.lower()}
    elif kind == "faction":
        out["faction"] = int(code)
    else:
        raise ValueError(f"{key} is nothing that something else could use")
    return out


def _how(name, way, field, one, its):
    """How this place uses it, or "" if it means something else"""
    if one["faction"] is not None:
        return HOW[field] if field in FACTION and its == one["faction"] else ""
    if not isinstance(its, str):
        return ""
    its = its.lower()
    if one["quest"]:
        return HOW[field] if field == "Quest" and its == one["quest"] else ""
    role = filenames.role(field)
    if role == "script":
        return reading.event(field) if one["end"] == "nss" and its == one["file"] else ""
    if role == "conversation":
        return HOW[field] if one["end"] == "dlg" and its == one["file"] else ""
    if role == "blueprint":
        if its != one["file"] or _kind_there(name, way) != one["end"]:
            return ""
        return HOW.get(field) or ("sells it" if "StoreList" in way else "wears or holds it" if "Equip_ItemList" in way else "has it" if INSIDE & {*way} else "sends it out" if "CreatureList" in way else "stands")
    if field == "Mod_Entry_Area":
        return HOW[field] if one["end"] == "are" and its == one["file"] else ""
    if its in one["tags"] and field in HOW:
        return HOW[field]
    return "leads there" if field == "LinkedTo" and its in one["ways"] else ""


def used(files, key):
    """{"title", "rows": [[key of who uses it, their name, how, the file]], "many": how many there are in all}"""
    one, rows = meant(files, key), {}
    names = {one["file"].lower() if one["end"] else "", one["quest"], *one["tags"]} - {""}
    own = {f"{one['file']}.{one['end']}", *({f"{one['file']}.git"} if one["end"] == "are" else ())} if one["end"] else set()
    for name in sorted(files):
        end = name.rpartition(".")[2]
        if end == "jui" and name not in own:
            for how, sort, its in filenames.in_window(files[name]):
                if its == one["file"].lower() and one["end"] == {"script": "nss", "window": "jui"}.get(sort):
                    rows.setdefault((f"window:{name}", f"a button {how} it"), [named(name, files), name])
        if end not in everywhere.TREES | {"nss"} or name in own:
            continue
        if end == "nss":
            for (line,), whole, said in _said(name, files[name]):
                if {*MANY.split(said.lower())} & (names | {*one["ways"]}):
                    how = "takes it in" if whole.startswith("#include") else f"line {line}: {whole if len(whole) <= LINE else whole[:LINE] + '...'}"
                    if how != "takes it in" or one["end"] == "nss":
                        rows.setdefault((f"script:{name}", how), [name[:-4], name])
            continue
        root = lines = None
        for way, field, its in _said(name, files[name]):
            how = _how(name, way, field, one, its)
            if not how and names and field == "Value" and isinstance(its, str) and names & {*MANY.split(its.lower()), *its.lower().split()}:
                root = root or load_gff(files[name])[0]
                called = _variable(way, field, root)
                how = f"its variable {called}" if called and (called in NAMES or names & {*MANY.split(its.lower())}) else "a value for its script" if "ActionParams" in way and its.lower() in names else ""
            if not how:
                continue
            lines = everywhere.lines_of(name, files[name]) if lines is None else lines
            root = root or load_gff(files[name])[0]
            whose = everywhere.place_of(name, way, lines)[0]
            if whose == key:
                continue
            if whose.startswith("thing:"):  # nobody finds "a guard" without the area
                there = root[way[0]][way[1]]
                rows.setdefault((whose, f"{how} in {named(f'{name[:-4]}.are', files)}" if how == "stands" else f"{how}, in {named(f'{name[:-4]}.are', files)}"), [creatures.called(there) or reading.titled(there), name])
            else:
                rows.setdefault((whose, how), [named(name if end != "git" else f"{name[:-4]}.are", files), name])
        if end == "uti" and one["end"] == "nss" and str(load_gff(files[name])[0].get("Tag", "")).lower() == one["file"]:
            rows.setdefault((f"blueprint:{name}", "runs it when somebody uses the item"), [named(name, files), name])
    out = [[whose, who, how, file] for (whose, how), (who, file) in rows.items()]
    out.sort(key=lambda row: (ORDER.index(row[0].partition(":")[0]) if row[0].partition(":")[0] in ORDER else len(ORDER), row[1].lower(), row[0]))
    return {"title": one["title"], "rows": out[:MOST], "many": len(out)}


def key_of(files, what):
    """What somebody calls it -> its key: "guard.utc", "greet.nss", an area, the tag of a quest, or the tag or the name of a thing in an area"""
    said = what.strip().strip("\"'").lower()
    stem, _, end = said.rpartition(".")
    if said in files and end in ENDS:
        return f"area:{stem}" if end == "are" else f"{ENDS[end]}:{said}"
    areas = [name[:-4] for name in files if name.endswith(".are")]
    if hit := next((one for one in areas if said in (one.lower(), named(f"{one}.are", files).lower())), None):
        return f"area:{hit}"
    if "module.jrl" in files and (hit := next((str(one["Tag"]) for one in load_gff(files["module.jrl"])[0].get("Categories", ()) if said == str(one.get("Tag", "")).lower()), None)):
        return f"quest:{hit}"
    for area in areas:
        for name, kind in everywhere.LISTS.items():
            for n, one in enumerate(load_gff(files[f"{area}.git"])[0].get(name, ()) if f"{area}.git" in files else ()):
                if said in (str(one.get("Tag", "")).lower(), reading.titled(one).lower()):
                    return f"thing:{area}/{kind}/{n}"
    those = sorted(name for name in files if name.rpartition(".")[0] == said and name.rpartition(".")[2] in ENDS)
    if len(those) == 1:
        return key_of(files, those[0])
    raise ValueError(f"Nothing in the module is called {what!r}." + (f" There are {', '.join(those)}: say which." if those else " Say a file such as guard.utc or greet.nss, an area, the tag of a quest, or the tag of a thing in an area."))


def told(files, what):
    """The same for an agent"""
    got = used(files, key_of(files, what))
    if not got["rows"]:
        return f"Nothing in the module names {got['title']}. A name that a script puts together, or that a hak or a server uses, isn't known here, so ask before it is taken away."
    return "\n".join([f"{got['title']} is used in {got['many']} places:", *(f"- {who} ({file}): {how}" for _, who, how, file in got["rows"][:80]), *([f"... and {got['many'] - 80} more"] if got["many"] > 80 else [])])
