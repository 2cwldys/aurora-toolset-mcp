"""Puts plots into a module on which players build houses of their own: free ground for them, a sign and a waypoint for each, the inside that each house is a copy of, and what is needed for building. buildwords.py understands the sentence,
scripts/au_build_do_inc.nss does it in the game. What players have built lies in the campaign database au_town, and nothing here touches that"""
import math
import re

from nwn import gff
from nwn.types import FileMagic

import buildwords
import doorways
import living
import module_check
import partsetup
import towns
import whole
from buildwords import Rules
from jobs import full_names
from module_check import packed, variables_of, with_variables
from terrain import TILE

WIDE = {3: 6.9, 2: 5.6, 1: 4.8}  # so many meters around the middle are free, for each size of a plot: a tower, a round house, a small one. Roofs reach farther than walls
SMALL = {3: "any house, up to a tower", 2: "small and middling houses", 1: "small houses"}
PRICE, UPKEEP, USUAL, MOST = 500, 50, 4, 40
INSIDE, SIGN = "Inside of a Built House", ("au_t_plot", "Building Plot", 88, "Click on it to buy the plot, to bring material, or to work on the house.")
OUT, CHEST = ("au_t_out", "Way Out", 15036, "It leads back to the street."), ("au_t_chest", "Chest", 8, "What lies in it is safe over a restart. All who may come into the house can take it.")
SHOWN = {**{row: (name, True) for row, name in ((15366, "House"), (15367, "House"), (15368, "House"), (15369, "House"), (15370, "House"), (15371, "House"), (15372, "Tower"))}, 627: ("Scaffolding", False), 628: ("Scaffolding", False),
         108: ("Woodpile", False), 635: ("Log", False), 343: ("Rubble", False), 730: ("Rubble", False), 731: ("Rubble", False), 15197: ("Smoke", False), 151: ("Flames", False)}  # rows of placeables.2da that a script puts up
STRONG = {15369: 400, 15370: 400, 15371: 400, 15372: 800}  # hit points, 200 for the others
MATERIAL = {"au_m_beam": ("Wooden Beam", 40, 114, "For the frame of a house."), "au_m_board": ("Oak Boards", 20, 117, "For walls and roofs."), "au_m_iron": ("Iron Nails and Hinges", 20, 105, "Nothing holds without them."),
            "au_m_rope": ("Linen Rope", 15, 103, "For the scaffolding."), "au_m_stone": ("Cut Stone", 25, 62, "For the foundation of a house."), "au_m_mortar": ("Mortar", 20, 125, "It holds stones together."),
            "au_m_glass": ("Window Glass", 30, 24, "For the windows of a house."), "au_m_paint": ("Paint", 25, 95, "The last thing that a house needs."), "au_m_pie": ("Meat Pie", 10, 99, "Hungry workers don't build.")}
WARES = {"MIX": "mortar quicklime varnish glue plaster resin cement", "ART": "glass paint carving curtain picture statue tapestry window candle"}
SCRIPTS = ("au_build_inc.nss", "au_build_do_inc.nss", "au_build_if_inc.nss")
WATER = re.compile(r"\b(?:river|lake|sea|shore|water\w*|stream|brook|creek|pond|canal|bank|coast)\b", re.I)


# ---- what is there ---------------------------------------------------------------------------------------------------------------
def plots_of(module, key=None):
    """[(area, its sign)]. key: only those of this settlement, "" for those that belong to none"""
    return [(area, one) for area in sorted(module.titles) for one in module.git(area).get("Placeable List") or () if (had := variables_of(one)).get("AU_FRONT") == "plot" and key in (None, had.get("AU_TOWN", ""))]


def rules_of(module):
    had = towns.info(module)
    return Rules(**{field: int(had.get(f"AU_BUILD_{field.upper()}", 0)) for field in Rules._fields})


def number_of(one):
    return str(variables_of(one).get("AU_FRONT_KEY", ""))


# ---- blueprints ------------------------------------------------------------------------------------------------------------------
def thing(code, name, look, about, hit=15, used=True):
    fields = towns.blueprint("board")
    fields |= {"TemplateResRef": gff.ResRef(code), "Tag": gff.CExoString(code.upper()), "LocName": whole.words(name), "Description": whole.words(about), "Appearance": gff.Dword(look), "HP": gff.Short(hit), "CurrentHP": gff.Short(hit),
               "Comment": gff.CExoString("The library persistent made it: it belongs to the plots on which players build")}
    if not used:
        fields |= {"Useable": gff.Byte(0), "OnUsed": gff.ResRef(""), "Conversation": gff.ResRef("")}
    return fields


def material(code):
    name, worth, icon, about = MATERIAL[code]
    return gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), BaseItem=gff.Int(29), LocalizedName=whole.words(name), Description=whole.words(about), DescIdentified=whole.words(about), Tag=gff.CExoString(code.upper()), Charges=gff.Byte(0),
                      Cost=gff.Dword(worth), Stolen=gff.Byte(0), StackSize=gff.Word(1), Plot=gff.Byte(0), AddCost=gff.Dword(worth), Identified=gff.Byte(1), Cursed=gff.Byte(0), ModelPart1=gff.Byte(icon), PropertiesList=gff.List(),
                      PaletteID=gff.Byte(23), Comment=gff.CExoString("The library persistent made it: players build houses with it"))


def blueprints():
    out = {f"{code}.utp": packed(thing(code, *rest), FileMagic(b"UTP ")) for code, *rest in (SIGN, OUT, CHEST)}
    for row, (name, house) in SHOWN.items():
        fields = thing(f"au_b_{row}", name, row, "", STRONG.get(row, 200) if house else 15, house)
        if house:
            fields["OnDeath"] = gff.ResRef(towns.SCRIPT)
        out[f"au_b_{row}.utp"] = packed(fields, FileMagic(b"UTP "))
    return out | {f"{code}.uti": packed(material(code), FileMagic(b"UTI ")) for code in MATERIAL}


# ---- free ground -----------------------------------------------------------------------------------------------------------------
class Land:
    """An area from above, a point for each meter: where a house can stand without being in anybody's way. All of the ground around it can be walked on, so nobody is ever cut off by a house"""
    def __init__(self, module, area):
        self.ground, self.land = partsetup.floor_of(module, area), module.plan.land(area)
        wide, high = int(self.ground.width * TILE), int(self.ground.height * TILE)
        self.up = {}  # (x, y): how high the ground is, only where somebody can walk
        ways = {(x, y) for x in range(self.ground.width) for y in range(self.ground.height) if any(self.land.edges_of(x, y))}  # roads and streams
        for x in range(1, wide):
            for y in range(1, high):
                if (int(x // TILE), int(y // TILE)) not in ways and self.ground.stands(x, y) is not False and (up := self.ground.up(x, y, free=True)) is not None and not self.ground.wet(x, y):
                    self.up[x, y] = up
        self.lines = [[(float(one["XPosition"]) + float(p["PointX"]), float(one["YPosition"]) + float(p["PointY"])) for p in one.get("Geometry") or ()] for one in module.git(area).get("TriggerList") or ()]

    def spots(self, room):
        """[(x, y)] that have so much free ground around them, flat enough for a house"""
        far = math.ceil(room)
        around = sorted(((a, b) for a in range(-far, far + 1) for b in range(-far, far + 1) if math.hypot(a, b) <= room + 0.3), key=lambda one: -math.hypot(*one))  # the edge first: most fail there
        return [(float(x), float(y)) for (x, y), up in self.up.items() if self.ground.free(float(x), float(y), room) and all(abs(self.up.get((x + a, y + b), 99) - up) <= 0.25 for a, b in around)
                and all(self.apart(line, x, y) > room for line in self.lines)]

    @staticmethod
    def apart(line, x, y):
        """Meters to a trigger: a house on the way out of an area would close it"""
        if not line:
            return 99
        xs, ys = zip(*line, strict=True)
        return math.hypot(max(min(xs) - x, 0, x - max(xs)), max(min(ys) - y, 0, y - max(ys)))


def chosen(spots, many, room, near):
    """So many of these spots, those nearest to one of the points first, with a way between any two"""
    out = []
    for spot in sorted(spots, key=lambda one: (round(min(math.dist(one, at) for at in near)), one)):
        if len(out) == many:
            break
        if all(math.dist(spot, other) >= 2 * room + 1.5 for other in out):
            out.append(spot)
    return out


def goal(module, area, near, land):
    """The points by which the plots shall lie"""
    middle = [(land.ground.width * TILE / 2, land.ground.height * TILE / 2)]
    if not near:
        return middle
    bare = re.sub(r"^the\s+", "", near, flags=re.I)
    if WATER.search(bare) and (shore := module.plan.shore(area, bare)):
        return shore
    if side := re.match(r"(north|south)?(east|west)?(?:ern part)?$", bare, re.I):
        name = side[0].lower()
        return [(middle[0][0] * (1.9 if "east" in name else 0.1 if "west" in name else 1), middle[0][1] * (1.9 if "north" in name else 0.1 if "south" in name else 1))]
    if re.search(r"\b(?:road|street|path|way)\b", bare, re.I) and (ways := [((x + 0.5) * TILE, y * TILE) if side == "h" else (x * TILE, (y + 0.5) * TILE) for (x, y, side), what in land.land.edge.items() if re.search(r"road|street|path", what, re.I)]):
        return ways
    if module.plan.finds(area, bare):
        x, y, turn, box = module.plan.meant(area, bare, *middle[0])
        return [(x, y)]
    raise ValueError(f"Nothing in {module.titles[area]} is called {near!r}. {towns.STANDS}")


# ---- what is written -------------------------------------------------------------------------------------------------------------
def begins(module, order):
    """The rules of building, and the scripts at the events of the module"""
    had = towns.info(module)
    old = rules_of(module)._asdict() if "AU_BUILD_COST" in had else Rules()._asdict()
    new = old | dict(order.rules)
    towns.wired(module)
    with_variables(module.root(towns.FILE), {f"AU_BUILD_{field.upper()}": value for field, value in new.items() if value or had.get(f"AU_BUILD_{field.upper()}") is not None or field in ("town", "war")}
                   | {f"AU_GOODS_{kind}": words for kind, words in {**towns.WARES, **WARES}.items() if f"AU_GOODS_{kind}" not in had})


def placed(module, area, key, many, near, size, price, upkeep):
    """-> [what was done]"""
    out, land = [], Land(module, area)
    points = goal(module, area, near, land)
    middle = land.ground.width * TILE / 2, land.ground.height * TILE / 2
    best = ()
    for which in ((size,) if size else (3, 2, 1)):
        spots = chosen(land.spots(WIDE[which]), many, WIDE[which], points)
        if len(spots) > len(best):
            best, chose = spots, which
        if len(spots) == many:
            break
    if not best:
        raise ValueError(f"{module.titles[area]} has no flat, free ground for a house, {2 * WIDE[size or 1]:.0f} m across. A larger area, or one with fewer trees, has. {towns.STANDS}")
    taken = {number_of(one) for _, one in plots_of(module)} | {str(one.get("Tag", ""))[8:] for where in module.titles for one in module.git(where).get("WaypointList") or () if str(one.get("Tag", "")).startswith("AU_PLOT_")}
    for x, y in best:
        number = next(one for n in range(1, 999) if (one := f"{key or 'LAND'}_P{n}") not in taken)
        taken.add(number)
        dx, dy = middle[0] - x, middle[1] - y
        turn = (270 if dx > 0 else 90) if abs(dx) > abs(dy) else (0 if dy > 0 else 180)  # counterclockwise from north: the door looks to where most people are
        way = math.radians(turn)
        ahead, aside = WIDE[chose] - 0.6, 2.0
        spot = round(x - ahead * math.sin(way) + aside * math.cos(way), 2), round(y + ahead * math.cos(way) + aside * math.sin(way), 2)
        fields = thing(*SIGN)
        fields.pop("PaletteID"), fields.pop("Comment")
        fields |= {"Tag": gff.CExoString(number), "LocName": whole.words(f"Building Plot {number.rsplit('P', 1)[-1]}")}
        with_variables(fields, {"AU_FRONT": "plot", "AU_FRONT_KEY": number, "AU_PRICE": price, "AU_RENT": upkeep, "AU_SIZE": chose} | ({"AU_TOWN": key} if key else {}))
        partsetup.put(module, area, "placeable", fields, spot, module.plan.bearing(area, "placeable", turn, spot))
        its = module.git(area, changes=True)
        its["WaypointList"] = gff.List([*(its.get("WaypointList") or ()), living.waypoint(f"AU_PLOT_{number}", x, y, module.plan.on_ground(area, x, y), turn, {"AU_ROOM": round(WIDE[chose] * 10)}, f"The middle of the house on plot {number}. Its door looks to where this points")])
        out.append(f"Plot {number} at {x:.0f}, {y:.0f} m in {module.titles[area]}, with room for {SMALL[chose]}.")
    if len(best) < many:
        out.append(f"STILL OPEN: there is room for {len(best)} plots of {many}{' ' + near if near else ''}. A larger area has more.")
    return out


def furnished(module, area):
    """The inside that houses are copies of: where one comes in, the way out, and a chest"""
    ground = partsetup.floor_of(module, area)
    those = {str(variables_of(one).get("AU_FRONT", "")) for one in module.git(area).get("Placeable List") or ()}
    walls = []
    for x in range(1, int(ground.width * TILE)):
        for y in range(1, int(ground.height * TILE)):
            if ground.free(x, y, 0.8):
                shut = [turn for turn, (a, b) in ((0, (0, 1)), (90, (-1, 0)), (180, (0, -1)), (270, (1, 0))) if not ground.stands(x + 1.4 * a, y + 1.4 * b)]
                if len(shut) == 1:
                    walls.append((x, y, shut[0]))
    spots = walls or [(x, y, 0) for x, y in ground.somewhere(2, 0.8)]
    if not spots:
        raise ValueError(f"{module.titles[area]} has no floor, so it can't be the inside of a house. {towns.STANDS}")
    its = module.git(area, changes=True)
    if "out" not in those and (door := next((one for one in its.get("Door List") or () if not str(one.get("LinkedTo", ""))), None)):  # a door that leads nowhere is the best way out
        if str(door.get("OnFailToOpen") or "").lower() == "au_barred":
            doorways.free_again(door)
        module_check.in_front(door, "OnFailToOpen", towns.SCRIPT)
        with_variables(door, {"AU_FRONT": "out"})
        door |= {"Locked": gff.Byte(1), "Lockable": gff.Byte(1), "KeyRequired": gff.Byte(1), "Plot": gff.Byte(1), "OpenLockDC": gff.Byte(100), "LocName": whole.words("Way Out")}
        module.plan.drv.check.kept |= module.done()
        those.add("out")
        spots = [min(spots, key=lambda one: math.dist(one[:2], (float(door["X"]), float(door["Y"])))), *spots]
    # the door is by the southernmost wall, the chest at the wall farthest from it
    x, y, turn = min(spots, key=lambda one: (one[2] != 180, one[1], one[0])) if "out" not in those else spots[0]
    way = math.radians(turn)
    far = max(spots, key=lambda one: math.dist(one[:2], (x, y)))
    for front, (code, *rest), spot, side in (("out", OUT, (round(x - 0.5 * math.sin(way), 2), round(y + 0.5 * math.cos(way), 2)), (turn + 180) % 360), ("chest", CHEST, far[:2], (far[2] + 180) % 360)):
        if front in those:
            continue
        fields = thing(code, *rest)
        fields.pop("PaletteID"), fields.pop("Comment")
        with_variables(fields, {"AU_FRONT": front})
        partsetup.put(module, area, "placeable", fields, spot, module.plan.bearing(area, "placeable", side, spot))
    its = module.git(area, changes=True)
    if not any(str(one.get("Tag", "")) == "AU_B_IN" for one in its.get("WaypointList") or ()):
        a, b = x + 0.9 * math.sin(way), y - 0.9 * math.cos(way)
        its["WaypointList"] = gff.List([*(its.get("WaypointList") or ()), living.waypoint("AU_B_IN", a, b, module.plan.on_ground(area, a, b), (turn + 180) % 360, {}, "Whoever comes into a built house stands here")])
    with_variables(module.root(towns.FILE), {"AU_BUILD_INSIDE": area})
    module.changed.add(towns.FILE)


def gone(module, key=None, most=0):
    """Takes plots away, the last ones first. key: only those of this settlement. most: so many"""
    those = plots_of(module, key)[::-1][:most or None]
    for area, one in those:
        its = module.git(area, changes=True)
        its["Placeable List"] = gff.List([other for other in its["Placeable List"] if other is not one])
        its["WaypointList"] = gff.List([other for other in its.get("WaypointList") or () if str(other.get("Tag", "")) != f"AU_PLOT_{number_of(one)}"])
    if those:
        done_with(module)
    return len(those)


def done_with(module):
    """When the last plot is gone, its rules go, too. A plot of a town that nobody has founded yet has no sign, only its waypoint, and counts"""
    if "AU_BUILD_COST" in towns.info(module) and not any(str(one.get("Tag", "")).startswith("AU_PLOT_") for area in module.titles for one in module.git(area).get("WaypointList") or ()):
        module.changed.add(towns.FILE)
        with_variables(module.root(towns.FILE), {f"AU_GOODS_{kind}": None for kind in WARES} | ({} if towns.keys(module) or towns.info(module).get("AU_SITES") else {f"AU_GOODS_{kind}": None for kind in towns.WARES}), lambda name: name.startswith("AU_BUILD_"))
        towns.unwired(module)


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def told(module, key=None):
    those = plots_of(module, key)
    if not those:
        return []
    rules, each = rules_of(module), lambda name: " or ".join(dict.fromkeys(str(variables_of(one).get(name, 0)) for _, one in those))
    down = ["whoever owns it"] + ["the leaders of the settlement, three days after they have decided it"] * bool(rules.town and key != "") + ["enemies in a war, within the hour of a raid"] * bool(rules.war and key != "") + ["a dungeon master"]
    return [f"- {len(those)} plots on which players build houses of their own: {each('AU_PRICE')} gold, then {each('AU_RENT')} gold of upkeep for each real week. {rules.most} for each player.",
            f"- A small house takes material worth {rules.cost} gold in four stages, a large one twice as much, a tower four times. Each stage of a small one takes {rules.work} days of work.",
            f"- A house can be torn down by {', '.join(down[:-1])} and {down[-1]}. For 30 days without upkeep it stands, then the plot is free again."]


def looked_over(module):
    """[(area or "", what is wrong)]"""
    out, those = [], plots_of(module)
    if not those:
        return out
    marks = {str(one.get("Tag", "")) for area in module.titles for one in module.git(area).get("WaypointList") or ()}
    out += [(area, f"the waypoint AU_PLOT_{number_of(one)} is missing, so no house can stand on that plot") for area, one in those if f"AU_PLOT_{number_of(one)}" not in marks]
    out += [(area, f"the sign of the plot {number_of(one)} has another tag, so its house doesn't find it") for area, one in those if str(one.get("Tag", "")) != number_of(one)]
    for area in sorted({area for area, _ in those}):  # whoever puts something there later doesn't see that a house comes
        git = module.git(area)
        for mark in git.get("WaypointList") or ():
            if str(mark.get("Tag", "")).startswith("AU_PLOT_"):
                near = [one for one in git.get("Placeable List") or () if math.dist((float(one["X"]), float(one["Y"])), (float(mark["XPosition"]), float(mark["YPosition"]))) < 3]
                out += [(area, f"{next(iter(full_names(one)), 'something')} stands on the plot {str(mark['Tag'])[8:]}, where the house of a player will be") for one in near[:1]]
    inside = str(towns.info(module).get("AU_BUILD_INSIDE", ""))
    if inside not in module.titles:
        out.append(("", "the houses that players build have no inside: AU_BUILD_INSIDE names no area"))
    elif not any(str(one.get("Tag", "")) == "AU_B_IN" for one in module.git(inside).get("WaypointList") or ()):
        out.append((inside, "the waypoint AU_B_IN is missing, so nobody can come into a built house"))
    if not any(variables_of(one).get("AU_FRONT") == "vault" for area in module.titles for one in module.git(area).get("Placeable List") or ()):
        out.append(("", "there is no storage, so nobody gets back what lay in a house that is gone"))
    return out


__all__ = ["blueprints", "buildwords", "gone", "looked_over", "placed", "told"]
