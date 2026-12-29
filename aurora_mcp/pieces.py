"""One placed thing is taken away, or another one like it is put somewhere else, and the same for a whole area. All of it is done in the area's own files, so they work in every toolset and without any: the window of our own toolset does it
with a key or the mouse, and an agent with set_properties and the same words. Engine."""
import copy
import re

from nwn import gff
from nwn.types import Gender, GenderedLanguage, Language

import bychance
import creatures
import fieldbook
import fixed
import meant
import outlines
import palette
import popwords
import release
import whereto
import whole
import windowbook
from module_check import load_gff, packed
from terrain import found_file

GONE, LIKE = ("remove", "takeaway", "delete"), ("copyto", "copy", "copyat")
ROUND, COME = ("corners", "outline", "polygon"), ("spawns", "spawnpoints")  # what the setting may be called, without its spaces


def listed(files, area, listed_in):
    root, kind = load_gff(files[f"{area}.git"])
    return root, kind, list(root.get(listed_in, ()))


def files_with(files, area, root, kind):
    """The area's files with these things in it. What its maker has noted about each goes along"""
    now = packed(root, kind)
    notes = files.get(f"{area}.gic")
    return {f"{area}.git": now, **({f"{area}.gic": whole.in_step(notes, files[f"{area}.git"], now)} if notes else {})}


def without(files, area, listed_in, n):
    root, kind, rows = listed(files, area, listed_in)
    root[listed_in] = gff.List(rows[:n] + rows[n + 1:])
    return files_with(files, area, root, kind)


def moved(entry, x, y, z):
    """Another one like it, there. Where the creatures of an encounter appear is told from the corner of the area and not from the encounter, so that goes along"""
    one = fixed.let_go(copy.deepcopy(entry))
    at = {side: f"{side}Position" if f"{side}Position" in one else side for side in "XYZ"}
    by = {side: value - float(one.get(at[side], 0)) for side, value in zip("XYZ", (x, y, z))}
    one |= {name: gff.Float(float(one.get(name, 0)) + by[side]) for side, name in at.items()}
    for spot in one.get("SpawnPointList", ()):
        spot |= {side: gff.Float(float(spot.get(side, 0)) + by[side]) for side in "XYZ"}
    return one


def also(files, area, listed_in, entry):
    root, kind, rows = listed(files, area, listed_in)
    root[listed_in] = gff.List([*rows, entry])
    return files_with(files, area, root, kind)


def led_there(files, tag):
    """What leads to a thing with this tag, as (area, tag). Without another one that is called so, it leads nowhere once that is gone"""
    ways, others = [], 0
    for name in files:
        if name.endswith(".git"):
            for part, rows in load_gff(files[name])[0].items():
                if isinstance(rows, list):
                    others += sum(str(one.get("Tag", "")).lower() == tag.lower() for one in rows)
                    ways += [(name[:-4], str(one.get("Tag", ""))) for one in rows if str(one.get("LinkedTo", "")).lower() == tag.lower()]
    return ways if others < 1 else []


def rows_of(files):
    """(area, its entry, the name of the list) of all that stands anywhere"""
    return [(name[:-4], one, part) for name in files if name.endswith(".git") for part, rows in load_gff(files[name])[0].items() if isinstance(rows, list) for one in rows]


def tag_of(one, field="Tag"):
    return str(one.get(field, "")).lower()


def area_like(work, area, name):
    """The whole area once more, with all that is in it, under another name. What leads into the first one goes on leading there: so its doors and waypoints that something leads to have tags of their own in the
    second one, and the ways inside of it follow them -> what to say"""
    files, name = work.drv.check.files(), str(name).strip()
    if not name or name.lower() in ("true", "yes"):
        raise ValueError('The new area needs a name of its own: {"Copy To": "New Mill"}. Nothing was changed.')
    code, every = meant.file_name(name, {file[:-4] for file in files if file.endswith(".are")}), rows_of(files)
    goals, tags, new = {tag_of(one, "LinkedTo") for _, one, _ in every} - {""}, {tag_of(one) for _, one, _ in every}, {}
    (ground, look), (root, kind) = load_gff(files[f"{area}.are"]), load_gff(files[f"{area}.git"])
    ground |= {"Name": gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.ENGLISH, Gender.MALE): name}), "Tag": gff.CExoString(name[:32]), "ResRef": gff.ResRef(code)}
    for one in [*root.get("Door List", ()), *root.get("WaypointList", ())]:
        if tag_of(one) in goals:
            old = str(one["Tag"])
            new[old.lower()] = next(tag for n in range(2, 999) if (tag := f"{old[:28]}_{n}").lower() not in tags)
    own = [one for rows in root.values() if isinstance(rows, list) for one in rows]
    for one in own:
        for field in ("Tag", "LinkedTo"):
            if tag_of(one, field) in new and (field == "LinkedTo" or one in [*root.get("Door List", ()), *root.get("WaypointList", ())]):
                one[field] = gff.CExoString(new[tag_of(one, field)])
    notes = files.get(f"{area}.gic")
    work.while_closed({f"{code}.are": packed(ground, look), f"{code}.git": packed(root, kind), **({f"{code}.gic": notes} if notes else {})})
    out = [str(one.get("Tag", "")) for one in own if tag_of(one, "LinkedTo") and tag_of(one, "LinkedTo") not in {tag.lower() for tag in new.values()}]
    if out:
        work.notes.append(f"LOOK: {', '.join(out[:6])} in {name} lead{'s' if len(out) == 1 else ''} where the one in {work.shown(area)} leads, and nothing leads from there into {name} yet")
    return [f"{name} ({code}) is there, as {work.shown(area)} is, with {len(own)} things in it"]


def area_gone(work, area):
    """The whole area with all that is in it. Not the last one, and not the one in which players begin, for nobody could play the module then -> what to say"""
    files, title = work.drv.check.files(), work.shown(area)
    info, kind = load_gff(files["module.ifo"])
    if len(work.drv.areas()) < 2:
        raise ValueError(f"{title} is the only area, and a module needs one. Nothing was changed.")
    if tag_of(info, "Mod_Entry_Area") == area:
        raise ValueError(f'Players begin in {title}. Say first where they shall begin instead: "module", {{"Start": "{next(work.shown(one) for one in work.drv.areas() if one != area)}"}}. Nothing was changed.')
    info["Mod_Area_list"] = gff.List([one for one in info.get("Mod_Area_list", ()) if tag_of(one, "Area_Name") != area])
    every = rows_of(files)
    lost = {tag_of(one) for where, one, _ in every if where == area} - {tag_of(one) for where, one, _ in every if where != area} - {""}
    ways = [f"{one.get('Tag', '')} in {work.shown(where)}" for where, one, _ in every if where != area and tag_of(one, "LinkedTo") in lost]
    work.while_closed({"module.ifo": packed(info, kind)}, gone={f"{area}.{part}" for part in ("are", "git", "gic")})
    if ways:
        work.notes.append(f"LOOK: {', '.join(ways[:6])} led into it, and lead{'s' if len(ways) == 1 else ''} nowhere now")
    return [f"The area {title} is gone, with the {sum(where == area for where, _, _ in every)} things in it"]


def gone_in(values):
    """The one of these settings that takes it all away, or None"""
    return next((name for name in values or () if re.sub(r"[ :.]", "", str(name)).lower() in GONE), None)


def script_changed(files, name, values):
    """A whole script once more under another name, or away with it -> (new files, what to say, files that go). What it says is changed with make_script and change_script"""
    code = name.strip().lower().removesuffix(".nss")
    if f"{code}.nss" not in files:
        there = sorted(file[:-4] for file in files if file.endswith(".nss"))
        raise ValueError(f"There is no script {name.strip()!r} in this module. {'There are: ' + ', '.join(there[:60]) if there else 'It has none yet'}. make_script writes one. Nothing was changed.")
    (key, value), *more = [*values.items()] or [("", "")]
    does = re.sub(r"[\W_]", "", key).lower()
    if more or does not in (*GONE, *LIKE) or does in GONE and str(value).lower() not in ("true", "yes", "1"):
        raise ValueError('A script has {"Remove": true} or {"Copy To": "its name"} here, one of them alone. make_script and change_script change what it says. Nothing was changed.')
    both = [f"{code}.{ending}" for ending in ("nss", "ncs") if f"{code}.{ending}" in files]
    if does in LIKE:
        new = meant.file_name(str(value), {file[:-4] for file in files if file.endswith((".nss", ".ncs"))})
        return {f"{new}{file[-4:]}": files[file] for file in both}, [f"the script {new} is there, as {code} is. Nothing asks for it yet"], []
    asks = sorted(release.references({file: data for file, data in files.items() if file not in both}).get(("ncs", code), ()))
    return {}, [f"the script {code} is gone", *([f"LOOK: {', '.join(asks[:6])} still ask{'s' if len(asks) == 1 else ''} for it"] if asks else [])], both


def blueprint_from(work, name, what):
    """Makes a blueprint of what stands in an area, with all that was changed in it since -> (its kind, its file name, what to say)"""
    area, _, tag = work.in_full(what).partition(">")
    area = work.area(area.strip())
    kind, row, entry = work.one_of(area, tag.strip())
    kind = {"store": "merchant"}.get(kind, kind)
    files, code = work.drv.check.files(), meant.file_name(name)
    if f"{code}.{whole.TURNED[row]}" in files:
        raise ValueError(f"There is a {kind} {code} already. Nothing was changed. Take another name.")
    entry = fixed.let_go(gff.Struct(entry.struct_id, **entry))
    if name.strip().lower() != code and (field := next((one for one in ("FirstName", "LocName", "LocalizedName") if one in entry), "")):
        entry[field] = whole.words(name.strip())
        entry.pop("LastName", None)
    note = str(entry.get("Comment", ""))
    made = whole.as_blueprint(row, entry, code, whole.finder(files, work.haks()), note)
    work.bring_in(made)
    more = f" What it has with a look or a power of its own became {'blueprints, too' if len(made) > 2 else 'a blueprint, too'}: {', '.join(one[:-4] for one in [*made][1:])}." if len(made) > 1 else ""
    return kind, code, f"Saved {code}: a blueprint of {what.strip()} as it stands there now.{more} The one that stands there stays as it is."


FLAT = {"trigger": "utt", "encounter": "ute"}  # lies on the ground, and its blueprint is set in the file: the toolset's window for it asks for nothing more


def flat_one(work, kind, name, copy=False):
    """(kind, file name) of the blueprint of a trigger or an encounter that is called so, or None: then it is something else. kind can be empty. copy: one of the game will do, too"""
    if kind and kind not in FLAT:
        return None
    said, files, found = name.strip().lower(), work.drv.check.files(), []
    for its in ([kind] if kind else FLAT):
        if not copy and not any(file.endswith(f".{FLAT[its]}") for file in files):
            continue  # the module has none of its own, so nobody has to look through the palette
        rows = [(row["resref"].lower(), row["path"][-1].lower()) for row in palette.rows(its, files, tuple(work.haks())) if copy or f"{row['resref'].lower()}.{FLAT[its]}" in files]
        rows += [(file[:-4], (creatures.called(load_gff(data)[0]) or "").lower()) for file, data in files.items() if file.endswith(f".{FLAT[its]}")]
        found += [(its, code) for code in dict.fromkeys(code for code, title in rows if code == said)] or [(its, code) for code in dict.fromkeys(code for code, title in rows if title == said)]
    if not kind and (not found or any(f"{said}.{ending}" in files for ending in KIND_IN.values() if ending not in FLAT.values())):
        return None
    if len(found) == 1:
        return found[0]
    if found:
        raise ValueError(f"{len(found)} blueprints are called {name!r}: {', '.join(f'{its} {code}' for its, code in found)}. Nothing was changed. Give kind, and its file name as name.")
    those = [file[:-4] for file in sorted(files) if file.endswith(f".{FLAT[kind]}")]
    raise ValueError(f"The module has no {kind} blueprint {name!r}. Nothing was changed. {'There are: ' + ', '.join(those[:20]) if those else 'It has none of its own yet'}. copy_of makes one of any other, also of the game.")


def flat_blueprint(work, kind, name, values, copy_of=""):
    """Changes the blueprint of a trigger or an encounter, with its copies in the areas, or makes one as a copy of another -> [what was set, and what else there is to say]"""
    files, haks, ending = work.drv.check.files(), tuple(work.haks()), FLAT[kind]
    if copy_of and f"{name}.{ending}" in files:
        raise ValueError(f"{name} is there already. Nothing was changed. Leave out copy_of to change it, or take another name.")
    data = files.get(f"{copy_of or name}.{ending}") or found_file(f"{copy_of or name}.{ending}", haks)[0]
    work.folder_known(kind, values)
    before, magic = load_gff(data)
    new = gff.Struct(before.struct_id, **before)
    told = fieldbook.set_in(kind, new, dict(values), fieldbook.On(files, haks))
    if copy_of:
        new["TemplateResRef"] = gff.ResRef(name)
    work.bring_in({f"{name}.{ending}": packed(new, magic)})
    return [f"Saved {name}: {', '.join(told) or f'a copy of {copy_of}'}", *(() if copy_of else work.anew({name: before}, kind=kind))]


def blueprint_gone(work, kind, code, ending):
    """A blueprint of the module. Whoever was made after it and stands in an area stays, as in every toolset -> what to say"""
    files, file = work.drv.check.files(), f"{code}.{ending}"
    if file not in files:
        raise ValueError(f"{code} is no {kind} of this module, but one of the game or of a hak, and those can't be taken away. Nothing was changed.")
    title, rest = creatures.called(load_gff(files[file])[0]) or code, {name: data for name, data in files.items() if name != file}
    stands = sum(tag_of(one, "TemplateResRef") == code and KIND_IN.get(part) == ending for _, one, part in rows_of(files))
    asks = sorted(release.references(rest).get((ending, code), ()))
    work.while_closed({}, gone={file})
    if asks:
        work.notes.append(f"LOOK: {', '.join(asks[:6])} still ask{'s' if len(asks) == 1 else ''} for {code}, and get{'s' if len(asks) == 1 else ''} nothing now")
    return [f"The blueprint {title} is gone{f'. The {stands} made after it stay where they stand' if stands > 1 else '. The one made after it stays where it stands' if stands else ''}"]


KIND_IN = {"Creature List": "utc", "Placeable List": "utp", "Door List": "utd", "WaypointList": "utw", "TriggerList": "utt", "Encounter List": "ute", "SoundList": "uts", "StoreList": "utm", "List": "uti"}


def number(files, area, listed_in, entry):
    return listed(files, area, listed_in)[2].index(entry)


def taken_away(work, area, kind, listed_in, entry, title):
    """-> what to say"""
    files = work.drv.check.files()
    new = without(files, area, listed_in, number(files, area, listed_in, entry))
    work.while_closed(new)
    tag = str(entry.get("Tag", ""))
    if tag and (ways := led_there({**files, **new}, tag)):
        work.notes.append(f"LOOK: {', '.join(f'{way} in {work.shown(where)}' for where, way in ways[:6])} led to it, and leads nowhere now")
    return [f"{title} is gone from {work.shown(area)}"]


def with_words(work, area, listed_in, kind, entry, title, words):
    """Words float over it, or none any more, see popwords.py -> (what to say, its number)"""
    files = work.drv.check.files()
    n, (root, form, rows) = number(files, area, listed_in, entry), listed(files, area, listed_in)
    new, how, said = popwords.put(files, kind, rows[n], title, words)
    rows[n] |= how
    work.while_closed({**{name: data for name, data in new.items() if data}, **files_with(files, area, root, form)}, [name for name, data in new.items() if not data])
    work.notes += [one for one in said if one.startswith("LOOK")]
    return [one for one in said if not one.startswith("LOOK")], n


def with_chance(work, area, listed_in, kind, entry, title, said):
    """What lies in it by chance, or nothing any more, see bychance.py -> (what to say, its number)"""
    files = work.drv.check.files()
    n, (root, form, rows) = number(files, area, listed_in, entry), listed(files, area, listed_in)
    new, told = bychance.put(kind, rows[n], title, said, fieldbook.On(files, tuple(work.haks())))
    work.while_closed({**new, **files_with(files, area, root, form)})
    work.notes += [one for one in told if one.startswith("LOOK")]
    return [one for one in told if not one.startswith("LOOK")], n


def with_mark(work, area, listed_in, kind, entry, title, on):
    """It is fixed in place, or let go, see fixed.py -> (what to say, its number)"""
    files = work.drv.check.files()
    n, (root, form, rows) = number(files, area, listed_in, entry), listed(files, area, listed_in)
    told = fixed.put(rows[n], title, fixed.meant(on))
    work.while_closed(files_with(files, area, root, form))
    return [told], n


def with_window(work, area, listed_in, kind, entry, title, said):
    """It opens a window of the module's own, or none any more, see windowbook.py -> (what to say, its number)"""
    files = work.drv.check.files()
    n, (root, form, rows) = number(files, area, listed_in, entry), listed(files, area, listed_in)
    new, told = windowbook.hang(kind, rows[n], title, said, files)
    work.while_closed({**new, **files_with(files, area, root, form)})
    work.notes += [one for one in told if one.startswith("LOOK")]
    return [one for one in told if not one.startswith("LOOK")], n


ALONE = ((popwords.CALLED, with_words), (bychance.CALLED, with_chance), (fixed.CALLED, with_mark), (windowbook.CALLED, with_window))  # settings that no window of the toolset has: they are more than a field, and written on files


def another(work, area, kind, listed_in, entry, title, where):
    """-> (what to say, the area where it is, its number there)"""
    if kind == "door":
        raise ValueError("A door belongs into a doorway: place puts one there. Nothing was changed.")
    name, x, y, up = whereto.handle(str(where))
    to = work.area(name) if name and x is not None else area
    old = float(entry.get("XPosition", entry.get("X", 0))), float(entry.get("YPosition", entry.get("Y", 0)))
    if x is None:
        x, y = work.ground(area).beside(work.meant(area, name, *old), work.room_like(kind, entry))[0]
    high = float(entry.get("ZPosition", entry.get("Z", 0))) - work.on_ground(area, *old)  # as high above the ground as this one
    files = work.drv.check.files()
    new = also(files, to, listed_in, moved(entry, x, y, work.on_ground(to, x, y) + (up or high)))
    work.while_closed(new)
    return [f"Another {title} stands in {work.shown(to)} at {x:.4g}, {y:.4g}"], to, len(listed(new, to, listed_in)[2]) - 1


def drawn_anew(work, area, kind, listed_in, entry, title, corners=None, spawns=None):
    """A trigger or an encounter gets another outline, or its creatures appear elsewhere. All else of it stays, and what leads to it finds it still -> (what to say, its number)"""
    if kind not in outlines.KINDS or spawns is not None and kind != "encounter":
        raise ValueError(f"{'Only an encounter has spots where creatures appear' if kind in outlines.KINDS else f'A {kind} has no outline. A trigger and an encounter have one'}. Nothing was changed.")
    files, size, ground = work.drv.check.files(), [side * 10 for side in work.land(area).size], work.ground(area)
    free = lambda *spot: ground.stands(*spot) is not False
    points = outlines.corners({"corners": outlines.told(corners)}, *size) if corners is not None else outlines.of(entry)
    spots = outlines.appear(outlines.told(spawns), points, free, *size) if spawns is not None else None
    lies = outlines.written({}, points, lambda x, y: work.on_ground(area, x, y), spots if kind == "trigger" else spots or ())
    root, form, rows = listed(files, area, listed_in)
    n, new = rows.index(entry), copy.deepcopy(entry)
    names = [*(["XPosition", "YPosition", "ZPosition", "Geometry"] if corners is not None else []), *(["SpawnPointList"] if spots else [])]
    new.update({name: lies[name] for name in names})
    rows[n] = new
    root[listed_in] = gff.List(rows)
    work.while_closed(files_with(files, area, root, form))
    work.notes += outlines.doubts(str(entry.get("Tag", "")), points, spots, free)
    return [f"{title} has {len(points)} corners now" if corners is not None else f"The creatures of {title} appear at {' or '.join(f'{x:g}, {y:g}' for x, y, _ in spots)}"], n
