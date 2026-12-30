"""What an existing tileset holds and how it is meant to be used: from its own file, its palette in the toolset, the small pictures the
game has of every tile, and the areas its makers built with it. Reads only."""
import functools
import re
import statistics
from collections import Counter
from pathlib import Path

from nwn import environ, erf, key, resman

import palette
import terrain
from land import shape
from module_check import load_gff, objects_in
from shelf import Hook
from terrain import Tileset, buildings, found_file, game_files, while_same

NONE = ("", "", "", "")
MODULES = ("mod/*.mod", "nwm/*.nwm")  # the original campaigns, in the game's data folder
USED = Path(__file__).with_name("used.txt")
ABOUT = Hook("tilebook.ABOUT")  # what libraries add when a whole tileset is described: about(tileset, haks) -> a line or ""
MANY = 90  # more buildings than this are only listed by name, unless one asks for some of them


# ---- reading a tileset with its palette ------------------------------------
def stamps(haks):
    """Changes when one of the haks does, or a single file in the user's override and its like, so that a tileset that was built again is read again."""
    loose = terrain.loose_sign()
    if not haks:
        return loose
    folder = Path(environ.resolve_alias(environ.Alias.HAK))
    return *loose, *(p.stat().st_mtime_ns if (p := folder / f"{hak}.hak").is_file() else 0 for hak in haks)


def load(name, haks=()):
    """A Tileset whose buildings and brushes have the names people see in the toolset's palette."""
    haks, now = tuple(haks), stamps(haks)
    if last.setdefault(haks, now) != now:
        last[haks] = now
        for cached in forget:
            cached.cache_clear()
    return _load(name.lower().removesuffix(".set"), haks, now)


def by_name(name, haks=()):
    """A tileset by its code or by the name people see. A ValueError says which there are"""
    haks = list(haks)
    try:
        return load(name, haks)
    except ValueError:
        every_ = {n: title(n, haks) for n in every(haks)}
        hits = [n for n, one in every_.items() if one.lower() == name.lower()] or [n for n, one in every_.items() if name.lower() in one.lower()]
        if len(hits) == 1:
            return load(hits[0], haks)
        raise ValueError(f"{'Several tilesets are' if hits else 'No tileset is'} called {name!r}: " + "; ".join(f"{n} {every_[n]}" for n in hits or every_)) from None


def title(name, haks=()):
    """The name that people see, without reading all of the tileset: that takes a tenth of a second, and a game has dozens"""
    haks = tuple(haks)
    return _title(name.lower().removesuffix(".set"), haks, stamps(haks))


@functools.lru_cache(maxsize=400)
def _title(name, haks, _):
    head = re.search(r"(?ims)^\s*\[GENERAL\](.*?)(?=^\s*\[|\Z)", found_file(f"{name}.set", haks)[0].decode("cp1252", "replace"))
    said = {key.strip().lower(): value.strip() for key, _, value in (line.partition("=") for line in (head[1] if head else "").splitlines())}
    number = said.get("displayname", "")
    return palette.text_of(int(number) if number.isdigit() else -1) or said.get("unlocalizedname") or name


last, forget = {}, []  # {haks: when they were written}; what was read from the haks and has to be read again if one changes


@functools.lru_cache(maxsize=16)
def _load(name, haks, _):
    return known_set(name, haks, haks)


@while_same(".set", "palstd.itp")
def known_set(name, seen_from, haks=()):
    """seen_from: the haks once more, for a Tileset says itself in which ones it was found"""
    return read(name, haks)


def read(name, haks=(), files=None):
    """The same without keeping it. files: {name: bytes} that are in no hak yet"""
    data = lambda file: (files or {}).get(file) or found_file(file, haks)[0]
    tileset = Tileset(data(f"{name}.set"))
    tileset.file, tileset.haks = name, haks
    tileset.title = palette.text_of(tileset.title_number) or tileset.own_title or name
    try:
        root = load_gff(data(f"{name}palstd.itp"))[0].get("MAIN", [])
    except (ValueError, OSError):
        root = []  # without a palette file: the names in the tileset are all there is
    named(tileset, root)
    return tileset


def named(tileset, root):
    """Joins the palette with the tileset. An entry of the palette names the model of the first tile of its building."""
    own = [palette.text_of(number) or g["name"] for g, number in zip(tileset.groups, tileset.group_numbers)]
    entries, used = [], set()
    for path, resref in walked(root, []):
        if len(path) == 2 and path[0] == "Terrain":
            tileset.called[resref] = path[-1]
            continue
        starts = [n for n, ids in enumerate(tileset.group_tiles) if ids and tileset.models.get(ids[0]) == resref]
        starts = starts or [n for n, ids in enumerate(tileset.group_tiles) if resref in {tileset.models.get(t) for t in ids if t >= 0}]
        alike = [n for n in starts or range(len(own)) if plain(path[-1]) in (plain(own[n]), plain(tileset.groups[n]["name"]))]
        found = alike or starts
        group = next((n for n in found if n not in used), found[0] if found else None)
        if group is not None:
            used.add(group)
            entries.append({"path": path, "group": group})
    if not root:
        entries = [{"path": ["Groups" if g["rows"] * g["columns"] > 1 else "Features", own[n]], "group": n} for n, g in enumerate(tileset.groups)]
    again = Counter(tuple(e["path"]) for e in entries)
    count = Counter()
    for entry in entries:
        count[tuple(entry["path"])] += 1
        entry["number"] = count[tuple(entry["path"])] if again[tuple(entry["path"])] > 1 else None  # which of several with the same name
        tileset.groups[entry["group"]] = {**tileset.groups[entry["group"]], "name": entry["path"][-1]}
    tileset.entries = entries


def walked(rows, path):
    for row in rows:
        name = palette.plain(row.get("NAME", "")) or palette.text_of(int(row.get("STRREF", 0xFFFFFFFF))) or str(row.get("RESREF", ""))
        if "RESREF" in row:
            yield [*path, name], str(row["RESREF"]).lower()
        yield from walked(row.get("LIST", []), [*path, name])


def plain(text):
    return " ".join(text.lower().split())


def shown(entry):
    """How to ask for exactly this building"""
    return " > ".join(entry["path"]) + (f" #{entry['number']}" if entry["number"] else "")


def find(tileset, what):
    """The palette's entries that fit a name: 'Inn', 'City > House 1 2x2', 'Snowdrift #2', or the name in the tileset's file."""
    from jobs import best  # jobs uses this file too
    name, _, number = what.partition("#")
    parts = [part.strip() for part in name.split(">")]
    exact = [e for e in tileset.entries if [plain(n) for n in e["path"]] == [plain(n) for n in parts]]
    hits = [[e] for e in exact] or best([[*e["path"], e] for e in tileset.entries], parts, lambda row: row[:-1])
    if not hits:
        hits = best([[tileset.own_names[e["group"]], e] for e in tileset.entries], parts[-1:], lambda row: row[:-1])
    found = [row[-1] for row in hits]
    if number.strip().isdigit():
        found = [e for e in found if e["number"] == int(number)]
    return found


# ---- which tilesets there are -------------------------------------------------
def every(haks=()):
    """[name of each .set], from the haks and the game, and what is only shown so far"""
    names = {n[:-4].lower() for n in (*base(), *terrain.over) if n.lower().endswith(".set")}
    for hak in haks:
        path = Path(environ.resolve_alias(environ.Alias.HAK)) / f"{hak}.hak"
        if path.is_file():
            with path.open("rb") as file:
                names |= {n[:-4].lower() for n in erf.Reader(file).filenames if n.lower().endswith(".set")}
    return sorted(names)


def summary(tileset):
    ground = [tileset.called.get(t.lower(), t) for t in tileset.terrains]
    made = len(original(tileset.file))
    return (f"{tileset.file}: {tileset.title}, {'indoors' if tileset.interior else 'outdoors'}{', with hills' if tileset.heights else ''}. "
            f"{', '.join(ground)}. {len(tileset.entries)} buildings and features." + (f" The game's makers used it for {made} areas." if made else ""))


# ---- what it can do ---------------------------------------------------------------
def ground_rules(tileset):
    """How the terrains, heights and crossers go together, worked out from the tiles themselves."""
    say = lambda name: tileset.called.get(name, name)
    shapes, lines = tileset.shapes, []
    names = [t.lower() for t in tileset.terrains]
    patterns = {"one corner": (1, 0, 0, 0), "along a side": (1, 1, 0, 0), "corner to corner": (1, 0, 1, 0), "three corners": (1, 1, 1, 0)}
    usual = tileset.usual.get("default", "").lower()
    lines.append(f"A new area is {say(usual) or 'the first terrain'} everywhere"
                 + (f", its border counts as {say(b)}" if (b := tileset.usual.get("border", "").lower()) and b != usual else "") + ".")
    alone = [t for t in names if shape([(t, 0)] * 4, NONE) in shapes]
    never = [say(t) for t in names if t not in alone]
    if never:
        lines.append(f"Only in or beside buildings, not as open ground: {', '.join(never)}.")
    touching = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            has = [word for word, bits in patterns.items() if shape([(b if bit else a, 0) for bit in bits], NONE) in shapes]
            if has:
                touching[(a, b)] = [word for word in patterns if word not in has]
    if touching:
        lines.append("Can lie side by side: " + "; ".join(
            f"{say(a)} and {say(b)}" + (f" (but no tile for {b_words(missing, say(b), say(a))})" if missing else "") for (a, b), missing in touching.items()) + ".")
    apart = [f"{say(a)} and {say(b)}" for i, a in enumerate(names) for b in names[i + 1:]
             if a in alone and b in alone and (a, b) not in touching]
    if apart:
        lines.append(f"Never side by side, leave another ground between them: {'; '.join(apart[:20])}{' ...' if len(apart) > 20 else ''}.")
    if tileset.heights:
        slopes = [t for t in names if all(shape([(t, bit) for bit in bits], NONE) in shapes for bits in patterns.values())]
        some = [t for t in names if t not in slopes and any(shape([(t, bit) for bit in bits], NONE) in shapes for bits in patterns.values())]
        lines.append(f"Hills: one level is {tileset.step:g} m. "
                     + (f"{', '.join(map(say, slopes))} can rise and fall in any shape." if slopes else "No ground can do that in every shape.")
                     + (f" Only in some shapes: {', '.join(map(say, some))}." if some else ""))
    else:
        lines.append("Flat: the ground can't be raised or lowered.")
    for what in [c.lower() for c in tileset.crossers]:
        on, between, bends, climbs, over, ends = set(), set(), set(), False, set(), False
        for corners, edges in shapes:
            if what not in edges:
                continue
            kinds, high = {name for name, _ in corners}, {h for _, h in corners}
            count = edges.count(what)
            if len(high) > 1:
                climbs = climbs or edges in ((what, "", what, ""), ("", what, "", what))
                continue
            (on if len(kinds) == 1 else between).add(" and ".join(sorted(map(say, kinds))))
            others = {e for e in edges if e} - {what}
            if others and count == 2:
                over |= others
            if not others:
                ends = ends or count == 1
                bends |= {{3: "T-junctions", 4: "crossroads"}.get(count, "")} | ({"bends"} if count == 2 and edges[0] != edges[2] else set())
        words = [f"on {', '.join(sorted(on))}" if on else "", f"where {'; '.join(sorted(between)[:6])} meet" if between else "",
                 "with " + ", ".join(sorted(b for b in bends if b)) if bends - {""} else "", "can end anywhere" if ends else "never just ends",
                 "climbs one level at a time" if climbs else "", f"crosses {', '.join(sorted(map(say, over)))}" if over else ""]
        lines.append(f"{say(what)} (a path): " + (", ".join(w for w in words if w) if on or between or climbs else "only as part of buildings") + ".")
    return lines


def b_words(missing, b, a):
    """Which borders between two kinds of ground have no tile"""
    return " or ".join({"one corner": f"a single corner of {b}", "three corners": f"a single corner of {a}", "along a side": "a straight border",
                        "corner to corner": "two corners across from each other"}[word] for word in missing)


def building(tileset, entry, used=None):
    """One building in a line: its size, doors, and the ground it needs."""
    info, wants = tileset.groups[entry["group"]], needs(tileset, entry["group"])
    doors = sum(len(tileset.doors.get(t, ())) for t in tileset.group_tiles[entry["group"]])
    return (f"{shown(entry)}: {info['columns']}x{info['rows']}" + (f", {doors} door{'s' * (doors > 1)}" if doors else "")
            + (f", stands on {wants}" if wants else "") + (f" ({used}x)" if used else ""))


def needs(tileset, group):
    """The ground a building needs, if it isn't just the usual one"""
    info, ids = tileset.groups[group], tileset.group_tiles[group]
    say = lambda name: tileset.called.get(name, name)
    tiles = [t for t in ids if t in tileset.tiles]
    ground = Counter(name for t in tiles for name, _ in tileset.tiles[t])
    steep = any(len({h for _, h in tileset.tiles[t]}) > 1 for t in tiles)
    place = {(i % info["columns"], i // info["columns"]): t for i, t in enumerate(ids) if t in tileset.tiles}
    joins = [f"{say(what)} at its {side}" for (x, y), t in place.items()
             for what, side, (dx, dy) in zip(tileset.edges[t], ("north", "east", "south", "west"), ((0, 1), (1, 0), (0, -1), (-1, 0)))
             if what and (x + dx, y + dy) not in place]
    usual = tileset.usual.get("default", "").lower()
    wants = ([", ".join(say(n) for n, _ in ground.most_common(4))] if set(ground) - {usual} else []) + (["a slope"] if steep else []) + list(dict.fromkeys(joins))[:4]
    return " + ".join(wants)


def describe(tileset, what=""):
    lines = [summary(tileset), "", *ground_rules(tileset), ""]
    entries = find(tileset, what) or [e for e in tileset.entries if what.lower() in shown(e).lower()] if what else tileset.entries
    if what and not entries:
        lines.append(f"No building or feature fits {what!r}. ")
        entries = tileset.entries
    if not what or len(entries) > MANY or len(entries) == len(tileset.entries):
        lines.append("Sizes are in tiles, wide x deep; (4x) is how often the game's makers used it. where_fits finds the places, place builds. describe_tileset with pictures shows them from above.")
    if len(entries) > MANY:
        folders = {}
        for entry in entries:
            folders.setdefault(" > ".join(entry["path"][:-1]), []).append(entry["path"][-1] + (f" #{entry['number']}" if entry["number"] else ""))
        return "\n".join(lines + [f"{folder}: {'; '.join(names)}" for folder, names in folders.items()]
                         + ["Ask again with what = a word or a folder for sizes, doors and the ground they need."])
    used = use(tileset.file)
    return "\n".join(lines + [building(tileset, e, used.get(e["group"])) for e in entries])


# ---- the original campaigns as examples --------------------------------------------
@functools.cache
def originals():
    """{tileset: [{module, file, name, width, height}]} of every area in the game's own modules"""
    out = {}
    folder = Path(environ.get_install_directory()) / "data"
    for path in sorted(p for pattern in MODULES for p in folder.glob(pattern) if p.is_file()):
        try:
            with path.open("rb") as file:
                archive = erf.Reader(file)
                for name in archive.filenames:
                    if name.lower().endswith(".are"):
                        root = load_gff(archive[name])[0]
                        out.setdefault(str(root["Tileset"]).lower(), []).append({
                            "module": path, "file": name[:-4].lower(), "name": said(root.get("Name")) or name[:-4],
                            "width": int(root["Width"]), "height": int(root["Height"])})
        except (ValueError, KeyError, OSError):
            continue  # not a module this can read
    return out


def said(text):
    """A name in the game's own files: written out, or a number in dialog.tlk"""
    number = getattr(text, "strref", None)
    return palette.plain(text or "") if getattr(text, "entries", None) or number is None else palette.text_of(int(number))


def base():
    """The game's own files, or nothing where the game isn't found"""
    try:
        return game_files()
    except Exception:
        return {}


def shipped():
    """What everybody has who has the game: the same without the folders of this user, where music, portraits and overrides of their own lie"""
    files = base()
    return resman.ResMan(*(one for one in files.maps if isinstance(one, key.Reader))) if isinstance(files, resman.ResMan) else files


def original(name):
    try:
        return originals().get(name, [])
    except Exception:  # the game's folder is unknown: there are no examples then
        return []


def parts(area):
    """(its .are, its .git) of an original area"""
    with area["module"].open("rb") as file:
        archive = erf.Reader(file)
        files = {n.lower(): n for n in archive.filenames}
        return archive[files[f"{area['file']}.are"]], archive[files[f"{area['file']}.git"]] if f"{area['file']}.git" in files else None


def use(name):
    """Counter {building's number: how often the game's makers used it}"""
    return Counter(used().get(name.lower(), {}))


@functools.cache
def used():
    """{tileset: {building's number: times}}, counted once for all, see count_all"""
    out = {}
    for line in USED.read_text("utf-8").splitlines():
        if line and not line.startswith("#"):
            name, *those = line.split()
            out[name] = {int(number): int(times) for number, _, times in (one.partition("=") for one in those)}
    return out


def count_all():
    """The lines of that file, from the areas of the game's own modules"""
    lines = ["# How often the makers of the game used each building or feature of a tileset, in the areas of its own modules: number in the .set file = times.",
             "# Written by: python -c \"import find_game, tilebook; tilebook.USED.write_text(tilebook.count_all(), 'utf-8')\""]
    for name in sorted(originals()):
        try:
            tileset, count = load(name), Counter()
        except (ValueError, OSError):
            continue  # a tileset of a hak that isn't there
        for area in original(name):
            count.update(found["group"] for found in buildings(parts(area)[0], tileset))
        if count:
            lines.append(" ".join([name, *(f"{number}={times}" for number, times in sorted(count.items()))]))
    return "\n".join(lines) + "\n"


def examples(tileset, contains=""):
    """The original areas made with a tileset, in words."""
    areas = [a for a in original(tileset.file) if contains.lower() in f"{a['name']} {a['file']} {a['module'].stem}".lower()]
    if not areas:
        return f"The game's own modules have no area {'like ' + repr(contains) + ' ' if contains else ''}with {tileset.file} ({tileset.title})."
    middle = statistics.median(a["width"] * a["height"] for a in areas)
    return "\n".join([f"{len(areas)} original areas with {tileset.file} ({tileset.title}), usually about {middle:g} tiles in all. Give area to look at one:",
                      *(f"{a['file']}: {a['name']}, {a['width']}x{a['height']}, {a['module'].stem}" for a in areas[:60]),
                      *([f"... and {len(areas) - 60} more: use contains"] if len(areas) > 60 else [])])


def example(tileset, name):
    """-> (one original area in words, its .are, its .git)"""
    from land import Land
    wanted = name.lower().removesuffix(".are").strip()
    hits = [a for a in original(tileset.file) if wanted in (a["file"], a["name"].lower())]
    if not hits:
        raise ValueError(f"No original area {name!r} with {tileset.file}. " + examples(tileset, name))
    are, git = parts(hits[0])
    stands = Counter(b["name"] for b in buildings(are, tileset))
    things = Counter(palette_name(t) for t in objects_in(git) if t["kind"] == "placeable") if git else {}
    words = [f"{hits[0]['name']} ({hits[0]['file']}, {hits[0]['module'].stem}), {hits[0]['width']}x{hits[0]['height']} tiles. "
             "It is an example to learn from, not a part of the open module.", Land(are, tileset).picture()]
    if stands:
        words.append("Buildings and features: " + ", ".join(f"{n}x {b}" if n > 1 else b for b, n in stands.most_common()))
    if things:
        words.append("Placeables: " + ", ".join(f"{n}x {t}" if n > 1 else t for t, n in things.most_common(40)))
    return "\n".join(words), are, git


def palette_name(thing):
    return thing["resref"] or thing["tag"]
