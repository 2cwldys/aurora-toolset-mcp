"""Where a door or a trigger leads, chosen from a list by whoever has the toolset of our own before them: every door, way out and waypoint of the module, and the steps that join two of them. Tags are the business of
the game: two doors with the same one lead nobody anywhere, so the engine gives each its own here. Engine"""
import re
from collections import Counter

import palette
from module_check import load_gff

ENDS = (("door", "Door List", ("LocName",)), ("trigger", "TriggerList", ("LocalizedName",)), ("waypoint", "WaypointList", ("LocalizedName",)))
KEY = re.compile(r"(?:thing:)?(\w+)/(door|trigger|waypoint)/(\d+)")
MOST = 32  # letters of a tag


def places(files):
    """{"hall/door/0": (its area, what the area is called, its kind, its fields)}"""
    out = {}
    for name in sorted(files):
        if name.endswith(".git"):
            area, git = name[:-4], load_gff(files[name])[0]
            title = palette.spoken(load_gff(files[f"{area}.are"])[0].get("Name")) if f"{area}.are" in files else ""
            for kind, rows, _ in ENDS:
                out |= {f"{area}/{kind}/{n}": (area, title or area, kind, one) for n, one in enumerate(git.get(rows, ()))}
    return out


def tag(one):
    return str(one.get("Tag", ""))


def called(kind, one):
    return next((text for _, _, fields in (row for row in ENDS if row[0] == kind) for field in fields if (text := palette.spoken(one.get(field)))), "") or tag(one) or kind


def other_side(key, there):
    """The keys of all that it leads to: more than one if several have the tag"""
    one = there[key][3]
    kind, goal = {1: "door", 2: "waypoint"}.get(int(one.get("LinkedToFlags", 0) or 0)), str(one.get("LinkedTo", "")).lower()
    return [other for other, (_, _, its, fields) in there.items() if goal and its == kind and tag(fields).lower() == goal]


def beside(key, there):
    """The trigger to which this waypoint belongs: who comes through it arrives there"""
    area, _, kind, one = there[key]
    mine = tag(one).lower().removeprefix("wp_")
    return next((other for other, (its, _, what, fields) in there.items() if kind == "waypoint" and what == "trigger" and its == area and tag(one).lower().startswith("wp_") and tag(fields).lower() == mine), "")


def one_of(files, key):
    there, hit = places(files), KEY.fullmatch(key)
    if not hit or (key := key.removeprefix("thing:")) not in there or hit[2] == "waypoint":
        raise ValueError(f"{key} is no door and no trigger of the module")
    return there, key


def listed(files, key):
    """{"rows": [[key, its name, where it stands and where it leads now]], "now": the key it leads to}. A waypoint that belongs to a way out isn't in it, for one chooses the way itself"""
    there, key = one_of(files, key)
    now, *more = other_side(key, there) or [""]
    name = lambda one: called(there[one][2], there[one][3])
    rows = []
    for other, (_, area, kind, one) in there.items():
        if other == key or beside(other, there) or kind == "trigger" and int(one.get("Type", 0)) != 1:
            continue
        leads = [] if kind == "waypoint" else other_side(other, there)
        goal = there[beside(leads[0], there) or leads[0]] if leads else None
        rows.append([other, name(other), f"{area} at {spot(one)}, {'only there and not back' if kind == 'waypoint' else f'leads to {called(goal[2], goal[3])} in {goal[1]}' if goal else 'leads nowhere yet'}"])
    return {"rows": [["", "Nowhere", ""], *sorted(rows, key=lambda row: (there[row[0]][0] == there[key][0], there[row[0]][1], row[1]))], "now": beside(now, there) or now if now and not more else ""}


def goals(files, area):
    """{"door/0": what the area behind it is called} for all doors and ways out of an area that lead into another one"""
    there, out = places(files), {}
    for key, (its, _, kind, _) in there.items():
        if its == area and kind != "waypoint" and (leads := other_side(key, there)) and there[leads[0]][0] != area:
            out[key.partition("/")[2]] = there[leads[0]][1]
    return out


def spot(one):
    """Where it stands, for two of one name"""
    return ", ".join(f"{one.get(axis, one.get(f'{axis}Position', 0)):.0f}" for axis in "XY")


def free(there, area, kind, taken):
    """A tag that nothing in the module has"""
    begins, n = re.sub(r"\W+", "_", area).upper()[:MOST - 12], 1
    while f"{begins}_{'WAY' if kind == 'trigger' else 'DOOR'}_{n}".lower() in taken:
        n += 1
    return f"{begins}_{'WAY' if kind == 'trigger' else 'DOOR'}_{n}"


def joined(files, key, other, find=lambda name: None):
    """{"steps": [the calls that join both], "says": what comes of it}. other: "" for nowhere, or a waypoint, which leads nobody back. find(name): the fields of a blueprint, or None"""
    there, key = one_of(files, key)
    path = lambda one: "{0} > {1}/{2}".format(*one.split("/"))
    area, title, kind, one = there[key]
    if not other:
        return {"steps": [{"tool": "set_properties", "what": path(key), "values": {"Destination Tag": ""}}], "says": f"{called(kind, one)} leads nowhere"}
    if other not in there or other == key:
        raise ValueError(f"{other} is no door, no way out and no waypoint of the module")
    count = Counter(tag(fields).lower() for _, _, _, fields in there.values())
    usual = lambda end: tag(find(f"{str(there[end][3].get('TemplateResRef', '')).lower()}.{'utt' if there[end][2] == 'trigger' else 'utd'}") or {}).lower()  # the next door of this kind will have it, too
    steps, tags = [], {}
    for end in (key, other):
        its = tags[end] = tag(there[end][3])
        if not its or count[its.lower()] > 1 or there[end][2] != "waypoint" and its.lower() == usual(end) or there[end][2] == "trigger" and count[f"wp_{its.lower()}"] > 1:
            tags[end] = free(there, there[end][0], there[end][2], {*count, *(name.lower() for name in tags.values())})
            steps.append({"tool": "set_properties", "what": path(end), "values": {"Tag": tags[end]}})
    goal = there[other]
    if goal[2] == "waypoint":
        steps.append({"tool": "set_properties", "what": path(key), "values": {"Destination Tag": tags[other], "Waypoint": True}})
    else:
        steps.append({"tool": "link_areas", "area": area, "tag": tags[key], "to_area": goal[0], "to_tag": tags[other]})
    return {"steps": steps, "says": f"{called(kind, one)} leads to {called(goal[2], goal[3])} in {goal[1]}{'' if goal[2] == 'waypoint' else ' and back'}"}
