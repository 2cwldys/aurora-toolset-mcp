"""Whole jobs in one call: the steps between are always the same, so no model has to think about each of them.

Every step still goes through Driver.act, so the stop key, the log and the questions of the toolset work as always."""
import json
import math
import re
import time

import content
import palette
from module_check import objects_in
from popups import describe
from terrain import TILE, buildings, door_slots, doors_near

# kind: (icon above the palette, folder in the module's list)
KINDS = {"creature": ("tbCreatures", "Creatures"), "door": ("tbDoors", "Doors"), "item": ("tbItems", "Items"),
         "merchant": ("tbStores", "Merchants"), "placeable": ("tbPlaceables", "Placeables"), "sound": ("tbSounds", "Sounds"),
         "waypoint": ("tbWaypoints", "Waypoints")}


class Jobs:
    def __init__(self, driver, tileset, fit):
        """tileset: gives an area's Tileset. fit: looks straight down on an area and calibrates."""
        self.drv, self.desk, self.tileset, self.fit = driver, driver.desktop, tileset, fit

    # ---- small helpers -----------------------------------------------------
    def do(self, name, **data):
        self.drv.act(name, data)
        self.desk.panic.sleep(0.15)

    def area(self, name):
        """The file name of an area, also from the name people see."""
        wanted = name.lower().removesuffix(".are").strip()
        areas = self.drv.areas()
        if wanted in areas:
            return wanted
        shown = {a: self.shown(a) for a in areas}
        hits = [a for a, text in shown.items() if text.lower() == wanted]
        if len(hits) != 1:
            raise ValueError(f"No area {name!r} in the saved module. Areas: " + ", ".join(f"{a} ({t})" for a, t in shown.items()))
        return hits[0]

    def shown(self, area):
        return str(self.drv.check.fields(f"{area}.are", "Name"))

    def view(self, area):
        """Set up the view, unless it still is."""
        drv = self.drv
        if not (drv.view and drv.view_area == area == drv.front_area()) or self.desk.view_moved(drv.view_mark):
            self.fit(area)

    def tree(self, module):
        """The module's list on the left, or the palette on the right."""
        for hwnd, kind, _ in self.desk.lists():
            if kind == "TTreeView":
                top = [row[-1] for row in self.desk.branch(hwnd, [])]
                if ("Areas" in top) == module and "Plot Wizard" not in top:
                    return hwnd
        raise RuntimeError("The list isn't there. Is another window open? Look.")

    def waiting(self):
        if asked := self.drv.question():
            raise RuntimeError(f"Not finished. {describe(asked)}")

    def saved(self):
        passed, why = self.drv.save()
        if not passed:
            raise RuntimeError(f"Built, but NOT SAVED: {why}")

    def choose_building(self, what):
        """Put a feature or group of the tileset on the brush."""
        self.do("button", text="sbTerrain")
        hwnd = self.tree(False)
        rows = [row for top in ("Features", "Groups") for row in self.desk.branch(hwnd, [top])]
        found = best(rows, [part.strip() for part in what.split(">")])
        if len(found) != 1:
            raise ValueError(f"{'Several are' if found else 'Nothing is'} called {what!r} in this tileset. Nothing was placed. Name one: "
                             + ", ".join(r[-1] for r in found or rows))
        self.do("choose", path=found[0])
        return found[0][-1]

    def blueprints(self, kind):
        return palette.rows(kind, self.drv.check.files(), content.in_module(self.drv.check)[0])

    def right_kind(self, kind, what):
        """People and models say item for a barrel. If only one other kind has exactly this name, that is meant."""
        named = lambda k: any(what.strip().lower() in (r["resref"].lower(), r["path"][-1].lower()) for r in self.blueprints(k))
        if best(self.blueprints(kind), [part.strip() for part in what.split(">")], lambda r: r["path"]) or named(kind):
            return kind
        others = [k for k in KINDS if k != kind and named(k)]
        return others[0] if len(others) == 1 else kind

    def choose_blueprint(self, kind, what):
        """Put an object on the brush, by its name, 'Folder > Name' or blueprint name."""
        rows = self.blueprints(kind)
        exact = [r for r in rows if r["resref"].lower() == what.strip().lower()]
        found = exact or best(rows, [part.strip() for part in what.split(">")], lambda r: r["path"])
        spots = {(r["tab"], *r["path"]) for r in found}
        if not found:
            words = [w for w in what.lower().split() if len(w) > 2]
            near = [r for r in rows if any(w in r["path"][-1].lower() for w in words)]
            raise ValueError(f"No {kind} is called {what!r}. Nothing was placed. " + (
                f"Similar: {listed(near)}" if near else "find_blueprints lists them."))
        if len(spots) > 1:
            raise ValueError(f"Several fit {what!r}: {listed(found)}. Nothing was placed. Name one, or give its blueprint name.")
        choice = found[0]
        same = [r for r in rows if (r["tab"], r["path"]) == (choice["tab"], choice["path"])]
        self.do("button", text=KINDS[kind][0])
        if any("Custom" in names for _, names, _ in self.desk.tabs()):
            self.do("tab", tab=choice["tab"])
        self.do("choose", path=choice["path"], number=same.index(choice) + 1 if len(same) > 1 else None)
        return choice["path"][-1]

    # ---- placing -------------------------------------------------------------
    def place(self, area, things):
        area, done = self.area(area), []
        try:
            for thing in things:
                if thing.get("next_to") and done:
                    self.saved()  # it may stand next to something from this same call
                done.append(self.place_one(area, thing))
        except Exception as err:
            if done:
                self.saved()
                raise RuntimeError(f"Placed and saved: {'; '.join(text for text, _ in done)}. Then: {err}") from err
            raise
        self.saved()
        return [f"{check() or 'NOT FOUND in the saved module, look at it'}: {text}" for text, check in done]

    def place_one(self, area, thing):
        kind = thing.get("kind", "building")
        if thing.get("next_to") and kind != "building":
            x, y = self.next_to(area, thing["next_to"], thing.get("x"), thing.get("y"))
        elif thing.get("x") is None or thing.get("y") is None:
            raise ValueError(f"{thing['what']} needs x and y" + (", in tiles. next_to is only for objects." if kind == "building" else ", or next_to"))
        else:
            x, y = float(thing["x"]), float(thing["y"])
        wishes = {**({"Tag": thing["tag"]} if thing.get("tag") else {}), **(thing.get("set") or {})}
        size = [self.drv.check.fields(f"{area}.are", side) for side in ("Width", "Height")]
        if kind == "building":
            if not (0 <= x < size[0] and 0 <= y < size[1]):
                raise ValueError(f"Tile ({x:g}, {y:g}) is outside {area}, which has {size[0]} x {size[1]} tiles, counted from 0")
            self.view(area)
            name = self.choose_building(thing["what"])
            turns = int(thing.get("turns") or 0) % 4
            self.do("click_world", spots=[{"x": int(x), "y": int(y)}], mode="tile", turns=turns or None)
            return f"{name} at tile ({x:g}, {y:g})" + (f", turned {turns}x" if turns else ""), lambda: any(
                b["tile"] == [int(x), int(y)] and b["turns"] == turns for b in self.standing(area)) and "OK"
        if kind not in KINDS:
            raise ValueError(f"kind is building, {', '.join(KINDS)}, not {kind!r}")
        kind = self.right_kind(kind, thing["what"])
        folder = KINDS[kind][1]
        if kind == "door":
            x, y = self.free_slot(area, x, y)
        self.view(area)
        rows, old = ["Areas", self.shown(area), folder], self.objects(area, kind)
        before = self.names(rows)
        name = self.choose_blueprint(kind, thing["what"])
        self.do("click_world", spots=[{"x": x, "y": y}], mode="meters")
        self.waiting()
        if wishes:
            new = list(self.names(rows))
            for old in before:
                if old in new:
                    new.remove(old)
            if len(new) != 1 or self.names(rows).count(new[0]) != 1:
                raise RuntimeError(f"{name} was placed, but {', '.join(wishes)} not set: it can't be told from others of the same tag")
            self.edit([*rows, new[0]], wishes)
        return f"{kind} {name} at ({x:g}, {y:g}) m" + (f", {json.dumps(wishes)}" if wishes else ""), lambda: landed(
            old, self.objects(area, kind), (x, y), wishes.get("Tag"))

    def next_to(self, area, name, x=None, y=None):
        """A spot beside a building or object, on the side of the middle of the area."""
        boxes = [(b["name"], (min(c for c, _ in b["covers"]) * TILE, min(r for _, r in b["covers"]) * TILE,
                              (max(c for c, _ in b["covers"]) + 1) * TILE, (max(r for _, r in b["covers"]) + 1) * TILE)) for b in self.standing(area)]
        boxes += [(o["tag"], (o["x"] - 1, o["y"] - 1, o["x"] + 1, o["y"] + 1)) for o in objects_in(self.drv.check.files()[f"{area}.git"])]
        middle = lambda box: ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
        hits = best([[n, box] for n, box in boxes], [name], lambda row: row[:1])
        if not hits:
            raise ValueError(f"Nothing in {area} is called {name!r}, so nothing was placed next to it. If it is still to be built, build it first. "
                             f"There are: {', '.join(sorted({n for n, _ in boxes if n}))}")
        if len(hits) > 1 and (x is None or y is None):
            raise ValueError(f"{area} has {len(hits)} that fit {name!r}: " + ", ".join(f"{n} at ({middle(b)[0]:.0f}, {middle(b)[1]:.0f}) m" for n, b in hits)
                             + ". Nothing was placed. Give x and y in meters as well: the nearest one counts.")
        box = min((b for _, b in hits), key=lambda b: math.dist(middle(b), (x, y)) if x is not None and y is not None else 0)
        size = [TILE * self.drv.check.fields(f"{area}.are", side) for side in ("Width", "Height")]
        return beside(box, middle(box), size, 1) or middle(box)

    def objects(self, area, kind):
        """(tag, x, y) of everything of a kind in the saved area."""
        return [(o["tag"], o["x"], o["y"]) for o in objects_in(self.drv.check.files()[f"{area}.git"])
                if o["kind"] == kind or kind == "merchant"]

    def names(self, path):
        return [row[-1] for row in self.desk.branch(self.tree(True), path)]

    def standing(self, area):
        return buildings(self.drv.check.files()[f"{area}.are"], self.tileset(area))

    def free_slot(self, area, x, y):
        """Doors stand only where a building or wall has a place for one: the nearest free one."""
        slots = doors_near(door_slots(self.drv.check.files()[f"{area}.are"], self.tileset(area)),
                           self.drv.check.fields(f"{area}.git", "Door List"))
        near = sorted((math.dist((s["x"], s["y"]), (x, y)), s["x"], s["y"]) for s in slots if not s["door"])
        if not near or near[0][0] > 1.5 * TILE:
            raise ValueError(f"No free place for a door within 15 m of ({x:g}, {y:g}). Free ones: "
                             f"{[(a, b) for _, a, b in near] or 'none'}. A building must be saved first.")
        return near[0][1:]

    # ---- properties ------------------------------------------------------------
    def properties(self, what, values):
        """what: 'module', 'area NAME', or an object as 'AREA > TAG'."""
        if what.strip().lower() == "module":
            self.do("menu", command="module properties")
        elif ">" not in what:
            self.drv.show_area(self.area(what.strip().removeprefix("area ")))
            self.do("menu", command="area properties")
        else:
            area, tag = (part.strip() for part in what.split(">", 1))
            area = self.area(area)
            self.drv.show_area(area)
            top = ["Areas", self.shown(area)]
            hits = [[*top, folder[-1], name] for folder in self.desk.branch(self.tree(True), top)
                    for name in self.names([*top, folder[-1]]) if name.lower() == tag.lower()]
            if len(hits) != 1:
                raise ValueError(f"{len(hits)} objects in {area} have the tag {tag!r}. inspect_module '{area}.git' lists them.")
            return self.edit(hits[0], values, save=True)
        return self.fill(values, save=True)

    def edit(self, path, values, save=False):
        self.do("choose", path=path, then="Properties")
        return self.fill(values, save)

    def fill(self, values, save=False):
        """Fill in the open properties window, tab by tab, and close it with OK. All of it or nothing."""
        for _ in range(40):  # it may still be opening
            if self.desk.form()["class"] != "TfrmFrame":
                break
            self.desk.panic.sleep(0.25)
        else:
            raise RuntimeError("No properties window opened. Look.")
        self.waiting()
        left, seen, done = dict(values), {}, []
        try:
            for tab in next((names for _, names, _ in self.desk.tabs()), [None]):
                if tab:
                    self.do("tab", tab=tab)
                names = {f.get("name") or f.get("label") or f.get("part") for f in self.desk.fields() if f["kind"] != "button"}
                seen[tab] = sorted(names - {"", None})
                for name in list(left):
                    if len(self.desk.field_hits(name)) == 1:
                        value = left.pop(name)
                        self.do("field", id=name, value=str(value))
                        done.append(f"{name} = {value}")
                if not left:
                    break
            if left:
                raise ValueError(f"No setting called {', '.join(map(repr, left))}. Nothing was changed. There are: " + "; ".join(
                    f"{tab}: {', '.join(names)}" for tab, names in seen.items() if names))
        except (ValueError, RuntimeError):
            if not self.drv.question():
                self.do("button", text="Cancel")
            raise
        self.do("button", text="OK")
        self.waiting()
        if save:
            self.saved()
        return done

    # ---- areas -----------------------------------------------------------------
    def new_area(self, name, tileset, width, height):
        if not (2 <= width <= 32 and 2 <= height <= 32):
            raise ValueError("Width and height are 2 to 32 tiles of 10 m")
        before = set(self.drv.areas())
        self.do("menu", command="area wizard")
        self.do("field", id="eName", value=name)
        names = [row[-1] for hwnd, kind, _ in self.desk.lists() if kind == "TListBox" for row, _ in self.desk.list_rows(hwnd)]
        hit = best([[n] for n in names], [tileset])
        if len(hit) != 1:
            self.do("button", text="Cancel")
            raise ValueError(f"No single tileset {tileset!r}. Nothing was made. Tilesets: {', '.join(names)}")
        self.do("choose", path=hit[0])
        self.do("button", text="Next")
        self.do("field", id="Width", value=str(width))
        self.do("field", id="Height", value=str(height))
        self.do("button", text="Next")
        self.do("button", text="Finish")
        self.desk.panic.sleep(1)
        self.waiting()
        self.saved()
        new = sorted(set(self.drv.areas()) - before)
        if not new:
            raise RuntimeError("The wizard finished, but the saved module has no new area. Look.")
        size = [self.drv.check.fields(f"{new[0]}.are", side) for side in ("Width", "Height")]
        return f"{new[0]} ({name}), {hit[0][0]}, {size[0]} x {size[1]} tiles"

    # ---- links -------------------------------------------------------------------
    def link(self, area, tag, to_area, to_tag):
        area, to_area = self.area(area), self.area(to_area)
        kind, other = self.passage(area, tag), self.passage(to_area, to_tag)
        self.drv.show_area(area)
        self.do("choose", path=["Areas", self.shown(area), {"door": "Doors", "trigger": "Triggers"}[kind], tag], then="Properties")
        self.do("tab", tab="Area Transition")
        self.do("button", text="Setup Area Transition")
        self.do("field", id="Target Area", value=self.shown(to_area))
        self.do("field", id="rbTargetTrigger" if other == "trigger" else "rbTargetDoor", value="true")
        self.do("field", id="rbBothWays", value="true")
        self.do("choose", path=[to_tag])
        self.do("button", text="OK")
        if (asked := self.drv.question()) and "requires that the current area be saved" in asked[1]:
            self.do("button", text="Yes")
        self.waiting()
        self.do("button", text="OK")
        self.waiting()
        self.saved()
        moved = [self.move_out(a, t) for a, t, k in ((area, tag, kind), (to_area, to_tag, other)) if k == "trigger"]
        if any(moved):
            self.saved()

    def passage(self, area, tag):
        for kind, rows in (("door", "Door List"), ("trigger", "TriggerList")):
            found = [o for o in self.drv.check.fields(f"{area}.git", rows) if str(o["Tag"]) == tag]
            if len(found) > 1:
                raise ValueError(f"{len(found)} {kind}s in {area} have the tag {tag}. Give each its own first.")
            if found:
                return kind
        raise ValueError(f"{area} has no door or trigger with the tag {tag} in the saved module")

    def move_out(self, area, tag):
        """The toolset puts the arrival waypoint into the trigger, which would send players straight back."""
        way = next((w for w in self.drv.check.fields(f"{area}.git", "WaypointList") if str(w["Tag"]) == f"WP_{tag}"), None)
        zone = next(t for t in self.drv.check.fields(f"{area}.git", "TriggerList") if str(t["Tag"]) == tag)
        if not way:
            return False
        xs = [zone["XPosition"] + p["PointX"] for p in zone["Geometry"]]
        ys = [zone["YPosition"] + p["PointY"] for p in zone["Geometry"]]
        spot = beside((min(xs), min(ys), max(xs), max(ys)), (way["XPosition"], way["YPosition"]),
                      [TILE * self.drv.check.fields(f"{area}.are", side) for side in ("Width", "Height")])
        if not spot:
            return False
        self.drv.show_area(area)
        self.do("choose", path=["Areas", self.shown(area), "Waypoints", f"WP_{tag}"], then="Adjust Location")
        self.do("field", id="ePositionX", value=f"{spot[0]:.2f}")
        self.do("field", id="ePositionY", value=f"{spot[1]:.2f}")
        self.do("button", text="OK")
        return True


def landed(old, now, spot, tag=None):
    """Where the newly placed object stands, or None if there is none."""
    left = list(old)
    new = [o for o in now if not (o in left and not left.remove(o)) and tag in (None, o[0])]
    if not new:
        return None
    _, x, y = min(new, key=lambda o: math.dist(o[1:], spot))
    away = math.dist((x, y), spot)
    return "OK" if away < 2 else f"OK, but it stands at ({x:.1f}, {y:.1f}), {away:.1f} m away, because something is in the way"


def beside(box, at, size, gap=2.5):
    """A spot next to the box, on the side of the middle of the area. None if the point is outside already."""
    left, low, right, high = box
    if not (left <= at[0] <= right and low <= at[1] <= high):
        return None
    middle = (size[0] / 2, size[1] / 2)
    spots = [(left - gap, at[1]), (right + gap, at[1]), (at[0], low - gap), (at[0], high + gap)]
    return min((s for s in spots if 1 < s[0] < size[0] - 1 and 1 < s[1] < size[1] - 1), key=lambda s: math.dist(s, middle), default=None)


def listed(rows, most=40):
    """Blueprints in words, for the model."""
    text = "; ".join(f"{' > '.join(r['path'])} [{r['resref']}{', CR ' + format(r['cr'], 'g') if 'cr' in r else ''}]" for r in rows[:most])
    return text + (f"; and {len(rows) - most} more" if len(rows) > most else "")


def best(rows, path, names=lambda row: row):
    """The rows whose end fits the path best: the same words, then the same beginning, then containing it."""
    plain = lambda text: " ".join(re.sub(r"0*(\d+)", r" \1 ", text.lower().replace("_", " ")).split())  # Garden01 is Garden 1
    wanted, folders = plain(path[-1]), [plain(p) for p in path[:-1]]
    rows = [r for r in rows if all(f in [plain(n) for n in names(r)[:-1]] for f in folders)]
    for fits in (lambda n: n == wanted, lambda n: n.startswith(wanted + " "), lambda n: wanted in n):
        if hits := [r for r in rows if fits(plain(names(r)[-1]))]:
            return hits
    return []


def ready(desk, areas, name, seconds=90):
    """Wait until the toolset has the module open and lists its areas. It lists them a moment before it is done. Whoever acts in
    that moment makes it forget the file, and it asks for a name when saving. The file's name in its title comes last."""
    end, again, tries = time.time() + seconds, time.time() + 6, 0
    while time.time() < end:
        try:
            desk.settle()
            if desk.question():  # such as "did not close properly": it opens nothing until that is answered
                return False
            if not desk.shows_module(name):
                desk.panic.sleep(0.1)
                continue
            if tries < 4 and time.time() > again and not any(kind == "TTreeView" for _, kind, _ in desk.lists()):
                # The panel was switched off, and the toolset remembers that. It ignores the first command after starting.
                desk.choose_menu("modulecontents", anyway=True)
                again, tries = time.time() + 2, tries + 1
                continue
            for hwnd, kind, _ in desk.lists():
                if kind == "TTreeView" and "Areas" in [row[-1] for row in desk.branch(hwnd, [])]:
                    if len(desk.branch(hwnd, ["Areas"])) >= areas:
                        return True
        except RuntimeError:
            pass
        desk.panic.sleep(0.25)
    return False
