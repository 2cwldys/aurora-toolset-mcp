"""What is different in an area between two states of a module: what stands there newly, what moved, looks different or is gone, and where the ground is another. The preview
page marks it, so that nobody has to look for it."""
import math
from collections import Counter
from typing import NamedTuple

import outlines
from module_check import LISTS, load_gff, plain
from scenes import adjusted, palette_name

NAMED = 4  # so many names of a kind are told
MANY = 0.4  # of all tiles: beyond that the whole ground is another
SAME = 0.05  # meters
SITS = 1.5  # meters: whoever sits or drinks is shown at the chair or table, and the module has them beside it
# beginnings of the fields that say how something looks or what it is called. The toolset adds others when it saves, and nobody sees those
SEEN = ("animationstate", "appearance", "armorpart", "baseitem", "bodypart", "cloth", "color", "equip", "firstname", "gender", "generictype", "lastname", "leather", "locname", "localizedname",
        "metal", "modelpart", "phenotype", "tail_new", "tailtype", "wings_new", "wingtype", "xpart")
UNSEEN = {"sound", "waypoint", "trigger", "encounter", "store", "item"}  # a player sees no picture of these, so their kind is told as well
MOOD = ("sun", "moon", "fog", "chance", "daynight", "isnight", "lighting", "shadow", "skybox", "wind", "music", "ambient")  # fields of the .are beside its tiles


class Thing(NamedTuple):
    kind: str
    code: str
    tag: str
    name: str
    at: tuple  # x, y, z in meters
    turn: float
    look: str
    outline: tuple = ()  # the corners of what is ground and no thing, each x, y, z in meters


class News(NamedTuple):
    new: list = []  # each a Thing as it is now
    moved: list = []
    changed: list = []
    gone: list = []
    tiles: list = []  # [x, y, steps up] that are another now
    ground: str = ""  # what is to be said about the ground as a whole
    mood: bool = False
    fresh: bool = False  # the area was not there before

    def __bool__(self):
        return any(self)

    @property
    def words(self):
        if self.fresh:
            return "A new area"
        parts = [f"{word}: {counted(rows)}" for word, rows in (("New", self.new), ("Moved", self.moved), ("Changed", self.changed), ("Gone", self.gone)) if rows]
        if self.ground or self.tiles:
            parts.append(self.ground or f"Ground: {len(self.tiles)} {'tile' if len(self.tiles) == 1 else 'tiles'}")
        if self.mood:
            parts.append("Light, weather or sounds changed")
        return ". ".join(parts)

    def for_page(self, things, step):
        """What the page marks: {"words", "marks": [[the number of the thing in the picture or -1, x, y, z, and the corners of what is only an outline on the ground]], "tiles": [[x, y, meters up]]}.
        step: meters of one step up"""
        numbers, marks = {}, []
        for n, thing in enumerate(things):
            if thing.get("is"):
                numbers.setdefault(tuple(thing["is"]), []).append((n, thing["at"]))
        for one in () if self.fresh else (*self.new, *self.moved, *self.changed):
            far, n = min(((math.dist(at, one.at), n) for n, at in numbers.get((one.kind, one.code, one.tag), ())), default=(SITS, -1))
            marks.append([n if far < (SITS if one.kind == "creature" else SAME) else -1, *one.at, *([one.outline] if one.outline else [])])
        return {"words": self.words, "marks": marks, "tiles": [[x, y, round(up * step, 2)] for x, y, up in self.tiles]}


def counted(things):
    """King Aldric, 2 × Castle Guard and 3 more"""
    names = Counter(f"{one.kind} {one.name}" if one.kind in UNSEEN and one.kind not in one.name.lower() else one.name for one in things).most_common()
    names = sorted(names[:NAMED], key=lambda row: row[1])  # those there is only one of are what one wants to hear first
    told = [name if many == 1 else f"{many} × {name}" for name, many in names]
    left = len(things) - sum(many for _, many in names)
    return ", ".join(told) + (f" and {left} more" if left else "")


def look_of(value):
    """All that is seen of a thing, as text"""
    def picked(part):
        if isinstance(part, dict):
            return {key: picked(one) for key, one in part.items() if key.lower().startswith(SEEN)}
        return [picked(one) for one in part] if isinstance(part, list) else part
    return repr((sorted(picked(plain(value)).items()), adjusted(value)))


def things_in(git):
    """Everything that stands in an area, from its .git"""
    out = []
    for field, kind in LISTS.items():
        for entry in git.get(field, ()):
            at = tuple(round(float(entry.get(f"{axis}Position", entry.get(axis, 0)) or 0), 2) for axis in "XYZ")
            turn = math.degrees(math.atan2(float(entry.get("YOrientation", 1)), float(entry.get("XOrientation", 0)))) if kind == "creature" else math.degrees(float(entry.get("Bearing", 0) or 0))
            out.append(Thing(kind, str(entry.get("TemplateResRef", entry.get("ResRef")) or "").lower(), str(entry.get("Tag") or ""), palette_name(entry), at, round(turn) % 360, look_of(entry), tuple(outlines.of(entry, "XYZ"))))
    return out


def paired(before, now):
    """-> (moved, changed, new, gone) of what is not the same in both"""
    left, fresh = Counter(before), []
    for one in now:
        if left[one]:
            left[one] -= 1
        else:
            fresh.append(one)
    left, moved, changed = list(left.elements()), [], []
    here = lambda a, b: a.kind == b.kind and a.code == b.code and math.dist(a.at, b.at) < SAME
    for one in list(fresh):
        if old := next((other for other in left if here(one, other)), None):
            left.remove(old)
            fresh.remove(one)
            (changed if (one.look, one.name) != (old.look, old.name) else moved if one.turn != old.turn else []).append(one)  # else only something that nobody sees
    ways = sorted((math.dist(one.at, other.at), n, m) for n, one in enumerate(fresh) for m, other in enumerate(left) if (one.kind, one.code, one.tag) == (other.kind, other.code, other.tag))
    ours, theirs = set(), set()
    for _, n, m in ways:
        if n not in ours and m not in theirs:
            ours.add(n)
            theirs.add(m)
            moved.append(fresh[n])
    return moved, changed, [one for n, one in enumerate(fresh) if n not in ours], [other for m, other in enumerate(left) if m not in theirs]


def between(before, now):
    """before, now: the bytes of an area's (.are, .git), before is None if there was none"""
    if before is None:
        return News(fresh=True)
    if before == now:
        return News()
    (old, new), (had, has) = ([load_gff(state[n])[0] for state in (before, now)] for n in (0, 1))
    moved, changed, fresh, gone = paired(things_in(had), things_in(has))
    size = lambda are: (int(are["Width"]), int(are["Height"]))
    spot = lambda tile: (int(tile["Tile_ID"]), int(tile["Tile_Orientation"]) % 4, int(tile.get("Tile_Height", 0)))
    tiles, ground = [], ""
    if size(old) != size(new):
        ground = "The area is {} × {} tiles now".format(*size(new))
    else:
        wide = size(new)[0]
        tiles = [[n % wide, n // wide, spot(tile)[2]] for n, (other, tile) in enumerate(zip(old["Tile_List"], new["Tile_List"])) if spot(other) != spot(tile)]
        if len(tiles) > max(4, MANY * len(new["Tile_List"])):
            tiles, ground = [], "The ground is another"
    other = lambda a, b, begins="": any(plain(value) != plain(b[key]) for key, value in a.items() if key in b and key.lower().startswith(begins))  # what only one has was added by the toolset
    return News(fresh, moved, changed, gone, tiles, ground, other(old, new, MOOD) or other(had.get("AreaProperties") or {}, has.get("AreaProperties") or {}))
