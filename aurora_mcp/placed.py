"""What stands in a room: read from an area and written into it, and told in words. Engine."""
import collections
import io
import math

from nwn import gff

import fixed
import furniture
import gfftree
import space
from arrange import SERVED, Thing
from creatures import text as localized
from land import shape
from module_check import load_gff
from scenes import sized


def written(git_data, things, store, gone=()):
    """The objects of an area with these pieces of furniture, too. gone: the Things of it that made way"""
    (root, kind), gone = load_gff(git_data), {thing.entry for thing in gone}
    placed = [one for n, one in enumerate(root.get("Placeable List", [])) if n not in gone]
    for thing in things:
        entry = gff.Struct(9, **store.fields(thing["what"]))
        entry["TemplateResRef"] = gff.ResRef(thing["what"])
        entry["X"], entry["Y"], entry["Z"], entry["Bearing"] = (gff.Float(value) for value in (thing["x"], thing["y"], thing["z"], math.radians(thing["turn"])))
        if thing["scale"] != 1:
            entry["VisTransformList"], entry["Static"] = sized(times=thing["scale"]), gff.Byte(0)
        if thing.get("role") in SERVED:
            entry["VarTable"] = gff.List([*entry.get("VarTable", ()), gff.Struct(0, Name=gff.CExoString(furniture.GOES_FOR), Type=gff.Dword(3), Value=gff.CExoString(thing["role"]))])
            entry["LocName"] = localized(thing["role"].capitalize())  # who points at it reads what it is there, and not "Table"
        if thing.get("called"):
            shows(entry, thing["called"])
        placed.append(entry)
    root["Placeable List"] = gff.List(placed)
    out = io.BytesIO()
    gfftree.write(out, root, kind)
    return out.getvalue()


def shows(entry, name):
    """A picture or a statue gets the name of whom it shows. Those of the game are fixed, and nobody can point at them: who comes near can read this one"""
    entry["LocName"], entry["Description"] = localized(name), localized(f"{name}.")
    entry["Static"], entry["Useable"], entry["Plot"] = gff.Byte(0), gff.Byte(1), gff.Byte(1)


def renamed(git_data, names):
    """The same for those that stand there already. names: {which one of the placed objects: its name}"""
    root, kind = load_gff(git_data)
    for n, name in names.items():
        shows(root["Placeable List"][n], name)
    out = io.BytesIO()
    gfftree.write(out, root, kind)
    return out.getvalue()


def plain(entry, store):
    """Whether a placed object is no more than furniture: without a script, a conversation or something in it that a piece of the game such as a barrel hasn't by itself"""
    does = lambda fields: {key: str(value) for key, value in fields.items() if (key.startswith("On") and key != "OnTop" or key == "Conversation") and str(value)}
    code, own = str(entry.get("TemplateResRef", "")).lower(), does(entry)
    if own and code in furniture.ROLE_OF:
        try:
            own = {key: value for key, value in own.items() if does(store.fields(code)).get(key) != value}
        except ValueError:  # the blueprint is gone
            pass
    return not own and not entry.get("ItemList")


def standing(git_data, ground, store):
    """What is in an area already -> ([its furniture as Things], [(x, y, meters)] where somebody stands or shall walk)"""
    root, things, busy = load_gff(git_data)[0], [], []
    for n, entry in enumerate(root.get("Placeable List", ())):
        x, y, z = (float(entry.get(axis, 0)) for axis in "XYZ")
        if found := store.standing(entry):
            thing = Thing.placed(*found, x, y, z, math.degrees(float(entry.get("Bearing", 0))), z if (floor := ground.up(x, y)) is None or floor > z else floor)
            things.append(thing._replace(entry=n if plain(entry, store) and not fixed.is_so(entry) else None))
    for key, wide in (("Creature List", 1.2), ("WaypointList", 1.0)):
        busy += [(float(entry.get("XPosition", 0)), float(entry.get("YPosition", 0)), wide) for entry in root.get(key, ())]
    return things, busy


# what other things and people are placed at, the most important first
SPOTS = ("throne", "altar", "bar", "counter", "stove", "forge", "anvil", "campfire", "fireplace", "large bed", "tomb", "fountain", "desk", "lectern", "alchemy")


def spots(layout):
    """Where one would put others things and people: "throne 37.1, 35; fireplace 20, 47; open floor 8 x 10 m around 27, 35" """
    where = lambda x, y: f"{round(x, 1):g}, {round(y, 1):g}"
    out = [f"{role} {' and '.join(where(thing.x, thing.y) for thing in those[:2])}" for role in SPOTS if (those := [thing for thing in layout.things if thing.role == role])][:5]
    free = {cell for cell in layout.room.high if cell not in layout.taken and layout.room.away[cell] > 0.3}
    if free:
        x1, y1, x2, y2 = space.largest_box(free)
        wide, deep = (x2 - x1 + 1) * space.STEP, (y2 - y1 + 1) * space.STEP
        if min(wide, deep) >= 2:
            out.append(f"open floor {wide:.0f} x {deep:.0f} m around {where((x1 + x2 + 1) * space.STEP / 2, (y1 + y2 + 1) * space.STEP / 2)}")
    return "; ".join(out)


def article(kind):
    return f"{'an' if kind[0] in 'aeiou' else 'a'} {kind}" if kind != "barracks" else kind


SMALL = ("plate", "cup", "candle", "bottle", "food", "roast", "flowers", "open book", "books", "crystal ball", "scales")


def in_words(things):
    """What stands in a room, the large things first: "1 throne, 9 long tables, 32 benches, ..." """
    many = collections.Counter(thing.role.partition("=")[0] for thing in things if thing.role not in SMALL) or collections.Counter(thing.role for thing in things)
    return ", ".join(counted(role, n) for role, n in many.items()) or "nothing"


def counted(role, many, more=False):
    """1 table, 3 tables. more: some stand there already: 3 more tables"""
    word = role.partition("=")[0]
    return f"{many} {'more ' * bool(more)}{word if many == 1 else furniture.some_of(word)}"


def left_over(made, where=lambda its: ""):
    """What found no room in it, a rooms' layout: "8 more pillars, 1 throne". "Has 2 nets" and "NO ROOM was left for 2 nets" were one answer, and who read it didn't know whether there were any"""
    there = {thing.role for thing in made.new}
    return ", ".join(f"{counted(role, many, role in there)} {where(its)}".strip() for role, many, its in made.missing)


def bare(land, tiles, haks=()):
    """{tile: the look of it with the least furniture of its own}, for a room that gets its own. tiles: {tile: its number now}. Those with doorways stay"""
    out = {}
    for (x, y), number in tiles.items():
        fits = [look for look in land.set.shapes.get(shape(land.corners_of(x, y), land.edges_of(x, y)), ()) if not land.set.doors.get(look[0])]
        if (x, y) not in land.fixed and not land.set.doors.get(number) and fits:
            best = min(fits, key=lambda look: (clutter(land.set.models.get(look[0], ""), haks), look))
            if clutter(land.set.models.get(best[0], ""), haks) < clutter(land.set.models.get(number, ""), haks):
                out[x, y] = best
    return out


def clutter(model, haks=()):
    """How much stands around in a tile: m2 of seats, tables and other flat things that belong to it, and of floor that nobody can walk on"""
    cells = space.floor(model, 0, haks) or ()
    ground = sorted(z for z in cells if z is not None)
    low = ground[len(ground) // 2] if ground else 0
    return round(sum(size for high, size, *_ in space.flats(model, haks) if 0.25 < high - low < 1.5) + (len(cells) - len(ground)) * space.STEP ** 2, 1)
