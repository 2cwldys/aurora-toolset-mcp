"""Sets a ready part up: puts it down, or makes it of a door or a thing that stands there already, gives it its values, a number and a tag of its own where its scripts tell it from others by them, and puts the sign beside it that
belongs to it. Nothing is written before everything that was said has been found"""
import math
import re
from collections import Counter
from typing import NamedTuple

import doorways
import doorwords
import goods
import jobs
import meant
import ownparts
import partwords
import readyparts
from creatures import text
from jobs import full_names, spot_of
from module_check import load_gff, variables_of, with_variables
from nwn import gff
from terrain import found_file

TAKES = {"door": ("Locked", "Lockable", "KeyRequired", "KeyName", "AutoRemoveKey", "OpenLockDC", "CloseLockDC", "Plot"),  # what a door or a thing gets from the part that it becomes. Its look, its name and where it leads stay
         "placeable": ("Useable", "HasInventory", "Static", "Plot", "Locked", "Lockable", "KeyRequired", "KeyName")}
ENDS = {".uti": "item", ".utc": "creature", ".utp": "thing"}
WORTH = {"price": "the price", "time": "for how long", "chance": "the chance", "most": "at most", "thing": "what it gives", "goal": "where it leads", "text": "what it says"}
STANDS = "Nothing was changed."


class Ready(NamedTuple):
    """The ready parts of a module"""
    parts: dict
    topics: list
    kits: list


def ready(files):
    return Ready(ownparts.parts_of(files), readyparts.topics_for(files), readyparts.kits_for(files))


def opened(module):
    """The same module, with the names of its areas and things in one language: a world whose maker writes in two has both in each field"""
    module.called = {area: ownparts.named(module.root(f"{area}.are")) if f"{area}.are" in module.files else () for area in module.titles}
    module.titles = {area: names[-1] if names else area for area, names in module.called.items()}
    return module


def area_names(module):
    return tuple(dict.fromkeys(name for area, names in module.called.items() for name in (*names, area)))


def area_called(module, words):
    """An area by its file name or by its title in any language, "" if there is none"""
    bare = lambda text: re.sub(r"^the\s+", "", text.strip().lower())
    return next((area for area, names in module.called.items() if bare(words) and bare(words) in (area.lower(), *map(bare, names))), "")


def everything(module, kinds=tuple(ownparts.LISTS)):
    """(area, kind, entry) of all that is placed"""
    for area in sorted(module.titles):
        root = module.git(area)
        for kind in kinds:
            for entry in root.get(ownparts.LISTS[kind]) or ():
                yield area, kind, entry


# ---- values -------------------------------------------------------------------------------------------------------------------------------
def spoken_time(seconds):
    for name, unit in (("week", 7 * partwords.DAY), ("day", partwords.DAY), ("hour", partwords.HOUR), ("minute", 60)):
        if seconds >= unit:
            return f"{round(seconds / unit, 1):g} {name}{'s' * (round(seconds / unit, 1) != 1)}"
    return f"{seconds:g} seconds"


def pace(module):
    """How many times faster the calendar of the module goes than a clock: an hour of the game takes 2 minutes unless its owner says otherwise"""
    return 60 / (int(module.root("module.ifo").get("Mod_MinPerHour") or 0) or 2) if "module.ifo" in module.files else 30


def thing_called(module, words, part):
    """(blueprint, name) of an item that is called so, those of the module first. What the part gives anyway stays, if its own name says that it is this: "a vein of iron". A name that nothing has is a fault, for the part would give
    nothing"""
    said, own = partwords.bare(words), {name[:-4]: ownparts.named(load_gff(data)[0]) for name, data in module.files.items() if name.endswith(".uti")}
    now = str(part.of("thing")[0].value or "").lower()
    for code, names in own.items():
        if any(goods.plain(name) == goods.plain(said) for name in names):
            return code, names[-1]
    if now and exists(module, now) and any(readyparts.alike(said, name) >= 1 for name in part.names):
        return now, own[now][-1] if own.get(now) else now
    if any(f"{said.lower()}{end}" in module.files for end in ENDS):
        return said.lower(), said
    for wares in (tuple(goods.of_the_module(module.files)), goods.of_the_game(module.haks)):
        if codes := goods.called(said, wares) or goods.by_words(said, wares):
            ware = next(ware for ware in wares if ware.code == codes[0])
            return ware.code, ware.name
    raise ValueError(f"No item is called {said!r}, so it would give nothing. make_item makes one, or name one that exists: find_blueprints lists them. {STANDS}")


def values_for(module, order, part):
    """-> ({name: value} for one part, {role: how it is told}, the roles that it has no setting for)"""
    out, told, lost = {}, {}, []
    for role, value in order.says().items():
        if role == "goal":
            continue
        those = part.of(role)
        if not those:
            lost.append(role)
            continue
        one = those[0]
        if role == "time":
            fast = pace(module)
            lasts = value / fast if one.real and order.real is False else value * fast if order.real and not one.real else value
            value = max(1, round(lasts / one.unit))
            told[role] = f"{spoken_time(lasts)} of real time, for so its scripts count" if one.real else f"{spoken_time(lasts)} of the game's calendar, which are {spoken_time(lasts / fast)} for a player"
        elif role == "thing":
            value, told[role] = thing_called(module, value, part)
        else:
            told[role] = f"{value} gold" if role == "price" else f"{value} %" if role == "chance" else str(value)
        out[one.name] = value if one.kind == "number" else str(value)
    for name, value in order.named.items():
        if one := next((one for one in part.settings if one.name == name), None):
            if one.kind == "number" and not isinstance(value, int):
                raise ValueError(f"{name} is a number, and {value!r} is none. {STANDS}")
            out[name] = value if one.kind == "number" else str(value)
            told[name] = f"{value}"
    return out, told, lost


def next_number(module, part):
    """{name: number}: the first that no other of its kind has"""
    texts, numbers = readyparts.identity(part)
    if not texts:
        return {}
    taken = set()
    for _, _, entry in everything(module, ("door", "placeable", "trigger")):
        had = variables_of(entry)
        if all(had.get(one.name) == one.value for one in texts) and isinstance(had.get(numbers[0].name), int):
            taken.add(had[numbers[0].name])
    return {numbers[0].name: next(n for n in range(1, 100000) if n not in taken)}


def own_tag(module, words, front=""):
    """A tag that nothing in the module has. It is short: scripts put more in front of it, and a name in the database has room for 32 letters. front: what the scripts look for at its beginning"""
    taken = {str(entry.get("Tag") or "").lower() for _, _, entry in everything(module)}
    if front:
        taken = {tag.removeprefix(f"{front.lower()}_") for tag in taken}
    return f"{front}_{meant.file_name(words, taken, 14)}".upper().removeprefix("_") if front else meant.file_name(words, taken, 16).upper()


# ---- where ---------------------------------------------------------------------------------------------------------------------------------
def area_for(module, order):
    """The area that is spoken of, or the only one, or the one where the thing stands that it goes beside"""
    if said := order.area:
        if not (code := area_called(module, said)):
            raise ValueError(f"No area is called {said!r}. There are: {', '.join(module.titles.values())}. {STANDS}")
        return code
    if len(module.titles) == 1:
        return next(iter(module.titles))
    if order.beside:
        if there := [code for code in sorted(module.titles) if module.plan.finds(code, order.beside)]:
            if len(there) > 1:
                raise ValueError(f"{order.beside!r} is in {' and in '.join(module.titles[code] for code in there[:6])}. Say in which area it goes. {STANDS}")
            return there[0]
        raise ValueError(f"Nothing is called {order.beside!r} in any area. {STANDS}")
    raise ValueError(f"In which area? There are: {', '.join(module.titles.values())}. {STANDS}")


def door_meant(module, words, codes, at=None):
    """(area, its Spot, what to say about it) of a door that is there. at: the point that was named with it"""
    if at:
        near = sorted(((math.dist(at, (one.x, one.y)), code, one) for code in codes for one in doorways.spots(module.plan, code) if one.door), key=lambda one: one[0])
        if not near or near[0][0] > 3:
            raise ValueError(f"No door hangs at {at[0]:g}, {at[1]:g} in {', '.join(module.titles[code] for code in codes)}." + (f" The next one is at {near[0][2].x:g}, {near[0][2].y:g}." if near else "") + f" {STANDS}")
        return near[0][1], near[0][2], []
    wish, why = doorwords.read(words)._replace(plan=None), []
    for code in codes:
        try:
            those, said = doorways.which(module.plan, code, wish)
        except ValueError as err:
            why.append(str(err))
            continue
        if those := [one for one in those if one.door]:
            return code, those[0], said
    raise ValueError(why[0] if len(why) == 1 else f"No door is known as {words!r} in {', '.join(module.titles[code] for code in codes)}. {STANDS}")


def thing_meant(module, words, codes, at=None):
    """(area, number in its Placeable List) of a thing that is there, the one next to the point that was named with it"""
    those = [(math.dist(at, (float(entry["X"]), float(entry["Y"]))) if at else 0, code, n) for code in codes for n, entry in enumerate(module.git(code).get("Placeable List") or ())
             if any(partwords.fits(words, name) for name in (*full_names(entry), str(entry.get("Tag") or "")))]
    if not those:
        raise ValueError(f"Nothing that stands in {', '.join(module.titles[code] for code in codes)} is called {partwords.bare(words)!r}. {STANDS}")
    return min(those, key=lambda one: one[0])[1:]


def floor_of(module, area):
    """The ground of an area, where nothing goes on top of a light, a sign of smoke or a waypoint either: nobody bumps into those, so plan.ground leaves their spots free, and two portals would be one"""
    ground, half = module.plan.ground(area), (-0.4, -0.4, 0.4, 0.4)
    marks = [tuple(float(one[axis]) for axis in ("XPosition", "YPosition")) for one in module.git(area, False).get("WaypointList") or ()]
    ground.things += [(x, y, 0, half) for x, y in (*ground.small, *marks)]
    for one in module.git(area, False).get("WaypointList") or ():
        if str(one.get("Tag", "")).startswith("AU_PLOT_"):  # a house of a player will stand there, see building.py
            wide = float(variables_of(one).get("AU_ROOM", 40)) / 10 * 0.7
            ground.things.append((float(one["XPosition"]), float(one["YPosition"]), 0, (-wide, -wide, wide, wide)))
        elif str(one.get("Tag", "")).startswith("AU_RISES_"):  # and here a store front or a storage, once players have founded a town, see founding.py
            ground.things.append((float(one["XPosition"]), float(one["YPosition"]), 0, (-1.2, -1.2, 1.2, 1.2)))
    return ground


def spots_for(module, order, area, code, many):
    ground, room = floor_of(module, area), module.plan.room_of("placeable", code)
    if order.at:
        return [order.at, *[spot for spot in ground.row(many, *order.at, room) if spot != order.at]][:many], None
    if order.beside:
        near = module.plan.meant(area, order.beside, spread=True)
        return ground.beside(near, room, many), jobs.middle_of(near)
    spots = ground.somewhere(many, room)
    if len(spots) < many:
        raise ValueError(f"{module.titles[area]} has no free floor for {many} of it. {STANDS}")
    return spots, None


def goal_for(module, words, area):
    """-> (the tag that a way leads to, where that is in words, None or (area, the thing beside which a waypoint has to be made))"""
    place, _, there = words.partition(" in ")
    code = area_called(module, there or words)
    if there and not code:
        raise ValueError(f"No area is called {there!r}. There are: {', '.join(module.titles.values())}. {STANDS}")
    tags = Counter(str(entry.get("Tag") or "") for _, _, entry in everything(module))
    if tags.get(words) == 1:
        return words, words, None
    if code and not there:
        return "", module.titles[code], (code, "")
    if at := next((one for one in dict.fromkeys([code] if code else [area, *sorted(module.titles)]) if module.plan.finds(one, place)), ""):
        return "", f"{place} in {module.titles[at]}", (at, place)
    raise ValueError(f"Nothing is called {words!r}, so it would lead nowhere. {STANDS}")


# ---- putting it down ---------------------------------------------------------------------------------------------------------------------
def placed(module, area, part, spot, turn, values, tag="", title=""):
    """One of a part at a spot"""
    fields = load_gff(module.files[part.file])[0]
    fields["TemplateResRef"] = gff.ResRef(part.code)
    dress(fields, values, tag, title)
    put(module, area, part.kind, fields, spot, turn)


def put(module, area, kind, fields, spot, turn=0):
    """Into the file of the area as it is by now: the plan has files, and the module has some of them open"""
    module.plan.drv.check.kept |= module.done()
    module.plan.add(area, kind, fields, (*spot, module.plan.on_ground(area, *spot)), turn)
    module.open.pop(f"{area}.git", None)
    module.changed.discard(f"{area}.git")


def dress(fields, values, tag, title):
    with_variables(fields, values)
    if tag:
        fields["Tag"] = gff.CExoString(tag)
    if title:
        fields["LocName" if "LocName" in fields else "LocalizedName"] = text(title)


def becomes(module, entry, part, values, tag, title):
    """A door or a thing that is there does what the part does. A script of somebody else at one of these events is in the way: both can't run"""
    new, name = load_gff(module.files[part.file])[0], next(iter(full_names(entry)), "") or str(entry.get("Tag") or "it")
    if str(entry.get("OnFailToOpen") or "").lower() == "au_barred":
        doorways.free_again(entry)  # one that led nowhere was locked by the library life, with a script of its own
    for event, script in part.events.items():
        if (old := str(entry.get(event) or "").lower()) not in ("", script):
            raise ValueError(f"{name} already runs the script {old} at {event}, where this part needs {script}. Only one of them can stand there. Take the old one out, or name another. {STANDS}")
    for event, script in part.events.items():
        entry[event] = gff.ResRef(script)
    for field in TAKES[part.kind]:
        if field in new:
            entry[field] = new[field]
    if str(new.get("Conversation") or ""):
        entry["Conversation"] = new["Conversation"]
    own = {name: value for name, value in variables_of(entry).items() if name in variables_of(new)}  # what somebody has set at it before stays
    dress(entry, {**variables_of(new), **own, **values}, tag, title)
    return name


def laid(module, order):
    """Does what an order says -> [what to tell]"""
    all_ = ready(module.files)
    part, topic, others = readyparts.meant(order, all_.parts, all_.topics)
    if not part:
        raise ValueError(f"This module has no ready part for {order.what or 'this'!r}. {what_there_is(all_)} {STANDS}")
    if order.of and part.kind not in TAKES:
        raise ValueError(f"{part.name} is a {part.kind}, so nothing that is there can become it. {STANDS}")
    if part.kind not in ("door", "placeable"):
        raise ValueError(f"{part.name} is a {part.kind}. " + {"trigger": f"place puts it around something: {{\"kind\": \"trigger\", \"what\": \"{part.code}\", \"next_to\": \"...\"}}", "creature": f"place puts people down: \"what\": \"{part.code}\"",
                                                             "waypoint": f"place puts it down: \"kind\": \"waypoint\", \"what\": \"{part.code}\""}.get(part.kind, f"Its blueprint is {part.code}") + f". {STANDS}")
    if part.kind == "door" and not order.of:
        raise ValueError(f"{part.name} is a door, and hangs in a doorway. Say which door becomes it: \"the door of the mill becomes {'a home for rent' if topic is readyparts.TOPICS[0] else part.name}\". {STANDS}")
    family = [part, *readyparts.partners(part, all_.parts)[:1]]
    values, told, lost = {}, {}, []
    for one in family:
        its, said, without = values_for(module, order, one)
        values[one.file] = its
        told |= said
        lost.append(set(without))
    nowhere = set.intersection(*lost)
    codes = [area_for(module, order)] if not order.of or order.area else sorted(module.titles)
    where = codes[0]
    way = goal_for(module, order.goal, where) if order.goal and part.of("goal") else None
    if order.goal and not way:
        nowhere.add("goal")
    # from here on something is written
    out, tag = [], ""
    if way:
        tag = way[0]
        if way[2]:
            at, thing = way[2]
            ground = floor_of(module, at)
            spot = (ground.beside(module.plan.meant(at, thing, spread=True)) if thing else ground.somewhere(1) or [None])[0]
            if spot is None:
                raise ValueError(f"{module.titles[at]} has no free floor to come out at. {STANDS}")
            tag = own_tag(module, f"to {thing or module.titles[at]}")
            fields = load_gff(found_file("nw_waypoint001.utw", module.haks)[0])[0]
            fields["TemplateResRef"], fields["Tag"] = gff.ResRef("nw_waypoint001"), gff.CExoString(tag)
            put(module, at, "waypoint", fields, spot)
        values[part.file][part.of("goal")[0].name] = tag
        told["goal"] = way[1]
    many = 1 if order.of else order.many
    for n in range(many):
        number = next_number(module, part)
        for one in family:
            values[one.file] |= {name: value for name, value in number.items() if name not in order.named}
        its_tag = ""
        if "kept by its tag" in part.traits:
            if ownparts.scripts_of(module.files).begins(part.tag):
                its_tag = own_tag(module, order.title or part.name, part.tag)
            elif ownparts.scripts_of(module.files).names(part.tag):
                out += [f"All {part.name}s share what is in them: the scripts of the module look for the tag {part.tag}, so it keeps that."] if not n and any(str(e.get("Tag") or "") == part.tag for _, _, e in everything(module)) else []
            else:
                its_tag = own_tag(module, order.title or part.name)
        if order.of:
            if part.kind == "door":
                where, spot, said = door_meant(module, order.of, codes, order.at)
                entry = doorways.at_spot(module.git(where, changes=True), spot)
                out += said
                side = beside_door(module, where, spot)
            else:
                where, at = thing_meant(module, order.of, codes, order.at)
                entry = module.git(where, changes=True)["Placeable List"][at]
                side = None
            old = next((one for one in all_.parts.values() if one.events and one.events == ownparts.events_of(entry)), None)
            if old and old.events == part.events and readyparts.identity(part)[0]:  # it is one already: its number stays, and its sign
                number = {name: variables_of(entry).get(name) for name in number}
                for one in family:
                    values[one.file] |= {name: value for name, value in number.items() if value}
            name = becomes(module, entry, part, values[part.file], its_tag, order.title)
            at = spot_of(entry)[:2]
            out.append(f"{name} at ({at[0]:g}, {at[1]:g}) in {module.titles[where]} is now: {part.name}{told_number(number)}{f', tag {its_tag}' if its_tag else ''}.")
        else:
            spots, near = spots_for(module, order, where, part.code, many) if not n else (spots, near)
            at = spots[n]
            turn = module.plan.bearing(where, "placeable", math.degrees(math.atan2(near[0] - at[0], at[1] - near[1])) if near else 180, at)
            placed(module, where, part, at, turn, values[part.file], its_tag, order.title)
            side = None
            out.append(f"{part.name} at ({at[0]:g}, {at[1]:g}) in {module.titles[where]}{told_number(number)}{f', tag {its_tag}' if its_tag else ''}.")
        for other in family[1:]:
            if other.kind != "placeable":
                out.append(f"STILL OPEN: {other.name} belongs to it. Say which door becomes it, with the same number: {', '.join(f'{name} = {value}' for name, value in number.items())}.")
            elif sign := of_this_number(module, other, number):
                with_variables(sign[1], {name: value for name, value in values[other.file].items() if name not in number})
                module.changed.add(f"{sign[0]}.git")
                out.append(f"Its {other.name} was there already, and has the new values.")
            else:
                ground, room = floor_of(module, where), module.plan.room_of("placeable", other.code)
                spot = side or ground.beside((*at, 0, (-0.5, -0.5, 0.5, 0.5)), room)[0]
                placed(module, where, other, spot, module.plan.bearing(where, "placeable", 180, spot), values[other.file])
                out.append(f"{other.name} beside it at ({spot[0]:g}, {spot[1]:g}).")
    out += [f"{WORTH.get(role, role).removeprefix('the ').capitalize() if role in WORTH else role}: {value}." for role, value in told.items()]
    out += [f"NOT SET, for {part.name} has no setting for it: {WORTH[role]} ({order.says()[role]})." for role in sorted(nowhere)]
    out += [f"NOT SET: no setting of {part.name} is called {name}. It has: {', '.join(one.name for one in part.settings) or 'none'}." for name in order.named if not any(name in values[one.file] for one in family)]
    if topic:
        out += [topic.how, *(f"Mind: {one}." for one in topic.care)]
    out += still_open(module, family, values)
    if others and not order.of:
        out.append(f"Others that could be meant: {', '.join(dict.fromkeys(f'{one.name} ({one.code})' for one in others[:5]))}.")
    return out


def told_number(number):
    return f", number {next(iter(number.values()))}" if number else ""


def of_this_number(module, part, number):
    """(area, entry) of the one that has this number already, or None"""
    texts, _ = readyparts.identity(part)
    for area, _, entry in everything(module, (part.kind,)):
        had = variables_of(entry)
        if ownparts.events_of(entry) == part.events and all(had.get(one.name) == one.value for one in texts) and all(had.get(name) == value for name, value in number.items()):
            return area, entry
    return None


def beside_door(module, area, spot):
    """Where a sign stands: beside the doorway, on the side from which players come"""
    ground, way = floor_of(module, area), math.radians(spot.facing)
    paths = module.plan.ways(area)
    for far, aside in ((far, aside) for aside in (1.8, 2.4, 3.2) for far in (0.8, 1.4, 2.2)):  # never before it: people have to get through
        sides = [(spot.x + s * far * math.sin(way) + a * math.cos(way), spot.y - s * far * math.cos(way) + a * math.sin(way)) for s in (1, -1) for a in (aside, -aside)]
        if free := [tuple(round(axis, 2) for axis in one) for one in sides if ground.free(*one, 0.3) and ground.up(*one, free=True) is not None]:
            return min(free, key=lambda one: paths.meters(*one))
    return None


def still_open(module, family, values):
    """What nobody has said yet, and what counts until then"""
    out = []
    for part in family:
        for one in part.settings:
            if one.name in values[part.file] or one.role not in WORTH:
                continue
            if one.role in ("goal", "thing") and not nothing(one.value):
                if one.role == "thing" and exists(module, one.value) or one.role == "goal" and any(str(entry.get("Tag") or "") == one.value for _, _, entry in everything(module)):
                    out.append(f"As its blueprint has it: {WORTH[one.role]}: {one.value} ({one.name}).")
                    continue
            if one.role in ("goal", "thing"):
                out.append(f"STILL OPEN: {WORTH[one.role]} ({one.name}). Until then {part.name} does nothing.")
            elif one.value is not None:
                value = spoken_time(one.value * one.unit) + (" of real time" if one.real else " of the game's calendar") if one.role == "time" and isinstance(one.value, (int, float)) else one.value
                out.append(f"As its blueprint has it: {WORTH[one.role]}: {value} ({one.name}).")
    return out


def nothing(value):
    return value in (None, "", 0)


def exists(module, code):
    """Whether a blueprint of this name is in the module, its haks or the game"""
    for end in ENDS:
        if f"{str(code).lower()}{end}" in module.files:
            return True
        try:
            found_file(f"{str(code).lower()}{end}", module.haks)
            return True
        except ValueError:
            continue
    return False


# ---- areas --------------------------------------------------------------------------------------------------------------------------------
def usual(module):
    """{event: script} that at least two and more than half of the areas have"""
    seen = Counter((event, script) for area in module.titles if f"{area}.are" in module.files for event, script in ownparts.events_of(module.root(f"{area}.are")).items() if f"{script}.nss" in module.files or f"{script}.ncs" in module.files)
    return {event: script for (event, script), many in seen.items() if many > 1 and many * 2 > len(module.titles) and not script.startswith(ownparts.OURS)}


def area_ready(module, area):
    """The scripts that the other areas of the module have, for one that was made without them"""
    name, those, out = f"{area}.are", usual(module), []
    if not those:
        raise ValueError(f"The areas of this module have no script in common, so nothing is missing in {module.titles[area]}. {STANDS}")
    fields = module.root(name)
    for event, script in those.items():
        old = str(fields.get(event) or "").lower()
        if old == script:
            out.append(f"{event}: {script} is there already.")
        elif old:
            out.append(f"NOT CHANGED: {event} runs {old} here, and {script} in most other areas. If both shall run, a script that runs both has to stand there.")
        else:
            fields[event] = gff.ResRef(script)
            module.changed.add(name)
            out.append(f"{event} runs {script} now, as in the other areas.")
    return [f"{module.titles[area]}:", *out]


# ---- telling ----------------------------------------------------------------------------------------------------------------------------
def what_there_is(all_):
    rows, _ = readyparts.sorted_out(all_.parts, all_.topics)
    return f"It has: {'; '.join(topic.title for topic, _ in rows)}." if rows else "It brings along no parts of its own."


def told_part(part):
    said = "; ".join(f"{one.name}: {WORTH.get(one.role, {'which': 'which one it is', 'switch': 'on or off', 'number': 'a number', 'unknown': 'nothing in its scripts says what for'}[one.role] if one.role not in WORTH else '')}"
                     f"{f' (now {one.value})' if one.value not in (None, '') else ''}" for one in part.settings)
    return f"{part.name} ({part.kind} {part.code}){f': {said}' if said else ''}"


def told(module, what):
    """Answers a question about the ready parts"""
    all_ = ready(module.files)
    if not all_.parts:
        return ["This module brings along no ready parts: no blueprint of it runs a script of its own. The other tools of this server make such things: make_system, make_writs, make_quest, make_shop, make_door."]
    order = partwords.read(what.rstrip("? "), area_names(module))
    rows, rest = readyparts.sorted_out(all_.parts, all_.topics)
    if hits := [(topic, those) for topic, those in rows if topic.said.search(what)]:
        topic, those = hits[0]
        first = readyparts.meant(order._replace(what=re.sub(r"^.*?\b(?:make|set up|put|is|are|have|does)\b", "", order.what)), all_.parts, all_.topics)[0]
        those = sorted(those, key=lambda one: one is not first)
        family = [those[0], *readyparts.partners(those[0], all_.parts)[:1]]
        return [f"{topic.title.capitalize()}: {topic.how}", *(f"Mind: {one}." for one in topic.care), *map(told_part, family), *([f"There are {len(those)}: {', '.join(dict.fromkeys(one.name for one in those[:20]))}."] if len(those) > 1 else []),
                *([f'Say for example: "{topic.example}".'] if topic.example else [])]
    names = lambda those: ", ".join(list(dict.fromkeys(one.name for one in those))[:8])
    return [*(f"{kit.title}: {kit.about}" for kit in all_.kits), f"This module brings along {len(all_.parts)} ready parts:", *(f"- {topic.title} ({len(those)}): {names(those)}" for topic, those in rows),
            *([f"- others: {', '.join(list(dict.fromkeys(one.name for one in rest if one.kind in ('door', 'placeable', 'trigger')))[:30])}"] if any(one.kind in ("door", "placeable", "trigger") for one in rest) else []),
            "Ask about one of them, or say what shall be made of it and where."]
