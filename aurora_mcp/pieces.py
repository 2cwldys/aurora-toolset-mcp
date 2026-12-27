"""One placed thing is taken away, or another one like it is put somewhere else. Both are done in the area's own files, so they work in every toolset and without any: the window of our own toolset does it
with a key or the mouse, and an agent with set_properties and the same words. Engine."""
import copy

from nwn import gff

import whereto
import whole
from module_check import load_gff, packed

GONE, LIKE = ("remove", "takeaway", "delete"), ("copyto", "copy", "copyat")  # what the setting may be called, without its spaces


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
    one = copy.deepcopy(entry)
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
