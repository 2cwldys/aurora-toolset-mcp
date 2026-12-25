"""Areas and people as they would be: the same jobs as in the toolset, with the same rules, but on files that only exist in here. Nothing is opened, clicked or saved."""
import io
import math
import random
import re
import zlib

from nwn import gff
from nwn.types import FileMagic

import moods
import palette
import tilebook
from jobs import ENDINGS, LOOKS, Jobs, names_of, spot_of  # noqa: F401
from land import shape
from module_check import ModuleCheck, load_gff
from scenes import sized
from terrain import TILE, door_slots, found_file

LISTS = {"creature": "Creature List", "placeable": "Placeable List", "door": "Door List", "item": "List", "waypoint": "WaypointList", "sound": "SoundList", "merchant": "StoreList"}
LIGHTS = (4, 14, 3, 3)  # rows of lightcolor.2da for the two main and the two source lights of a new tile inside
NOBODY = 0xFFFFFFFF


class Kept(ModuleCheck):
    """The files of a module that only exists here"""
    def __init__(self, files):
        self.kept = dict(files)

    def files(self):
        return self.kept


class Still:
    """Stands where the driver of the toolset would, and does nothing"""
    desktop = view = None
    last_save = safe_point = 0

    def __init__(self, files):
        self.check = Kept(files)

    def areas(self):
        return [name[:-4] for name in self.check.kept if name.endswith(".are")]

    def front_area(self):
        return None

    def question(self):
        return None

    def save(self):
        return True, ""


class Plan(Jobs):
    """files: those of the module, haks: its haks. What is made on the way is in self.drv.check.files() afterwards"""
    def __init__(self, files=None, haks=(), tileset=None):
        self.its_haks, self.set = tuple(haks), tileset or (lambda name: tilebook.load(name, self.its_haks))
        super().__init__(Still(files or {}), lambda area: self.set(self.drv.check.fields(f"{area}.are", "Tileset")), None)

    def haks(self):
        return self.its_haks

    def kept(self, name, root, kind):
        out = io.BytesIO()
        gff.write(out, root, kind)
        self.drv.check.kept[name] = out.getvalue()

    # ---- people ----------------------------------------------------------------------------
    def people(self, wanted, look=False):
        """Their files with the classes they will have. Hit points, spells and templates come from the toolset later, and nobody sees them"""
        ready, later = self.drafted(wanted)
        self.bring_in(ready)
        for code, _, climb, *_ in later:
            if climb:
                fields, kind = load_gff(ready[f"{code}.utc"])
                fields["ClassList"] = gff.List([gff.Struct(2, Class=gff.Int(number), ClassLevel=gff.Short(level)) for _, number, level in climb.levels])
                self.kept(f"{code}.utc", fields, kind)
        return [(None if left is None else [], None) for _, left, *_ in later]

    def bring_in(self, more=None):
        self.drv.check.kept |= {**{f"{code}.uti": data for code, data in self.made.items()}, **(more or {})}
        self.made = {}

    def any_area(self):
        pass

    # ---- areas -------------------------------------------------------------------------------
    def new_area(self, name, tileset, width, height):
        """-> its file name"""
        if not (2 <= width <= 32 and 2 <= height <= 32):
            raise ValueError("Width and height are 2 to 32 tiles of 10 m")
        found = tileset if hasattr(tileset, "tiles") else self.set(tileset)
        looks = [look for look in found.shapes.get(shape([(found.usual["default"].lower(), 0)] * 4, ("",) * 4), ()) if not any(up for _, up in found.tiles[look[0]])]
        if not looks:
            raise ValueError(f"{found.title} has no plain tile of its usual ground")
        code = re.sub(r"\W", "", palette.plain(name).lower())[:16] or "planned"
        if code in self.drv.areas():
            raise ValueError(f"There is an area {code} already. Give another name, or leave tileset and size out to change that one.")
        deal, under = random.Random(zlib.crc32(code.encode())), found.interior or "underdark" in found.title.lower()  # the toolset deals the looks of plain ground by chance, too
        root = gff.Struct(NOBODY, Name=gff.CExoLocString(NOBODY, {next(iter(_english())): name}), Tag=gff.CExoString(name), Tileset=gff.ResRef(found.file), Width=gff.Int(width), Height=gff.Int(height),
                          Tile_List=gff.List([self.tile(found, *deal.choice(looks)) for _ in range(width * height)]), DayNightCycle=gff.Byte(0 if under else 1), IsNight=gff.Byte(0),
                          Flags=gff.Dword(1 if found.interior else 6 if under else 4),  # 1 inside, 2 below ground, 4 natural
                          **{key: gff.Dword(value) for key, value in (("SunAmbientColor", 0x3C3C3C if under else 0x643232), ("SunDiffuseColor", 0xAAAAAA if under else 0xFFFFFF),
                                                                      ("MoonAmbientColor", 0), ("MoonDiffuseColor", 0xC86464))})
        self.kept(f"{code}.are", root, FileMagic(b"ARE "))
        self.kept(f"{code}.git", gff.Struct(NOBODY, **{key: gff.List() for key in LISTS.values()}), FileMagic(b"GIT "))
        self.made_as = f"{code} ({name}), {found.title}, {width} x {height} tiles"
        return code

    @staticmethod
    def tile(tileset, number, turns, level=0, lights=None):
        lights = lights or (LIGHTS if tileset.interior else (0, 0, 0, 0))
        return gff.Struct(1, Tile_ID=gff.Int(number), Tile_Orientation=gff.Int(turns), Tile_Height=gff.Int(level),
                          **{f"Tile_{key}": gff.Byte(row) for key, row in zip(("MainLight1", "MainLight2", "SrcLight1", "SrcLight2"), lights)})

    def lay(self, area, land, looks=None):
        """Writes the ground of an area as it is in this Land. Tiles that stay keep their lights"""
        root, kind = load_gff(self.drv.check.kept[f"{area}.are"])
        for x, y, number, turns, up in land.as_tiles(looks):
            spot = y * land.width + x
            now, level = root["Tile_List"][spot], round(up / land.set.step)
            if (int(now["Tile_ID"]), int(now["Tile_Orientation"]) % 4, int(now.get("Tile_Height", 0))) != (number, turns, level):
                root["Tile_List"][spot] = self.tile(land.set, number, turns, level)
        self.kept(f"{area}.are", root, kind)

    def resize(self, area, steps, plan_only=False):
        return [part.replace("OK, saved: ", "OK, as planned: ", 1) for part in super().resize(area, steps, plan_only)]

    def taken_in(self, area, made, start=None):
        self.drv.check.kept |= made
        return []

    def start(self, words):
        return ["Players begin there."]  # the first area of a module; where exactly only counts in the real one

    def start_in(self, area):
        return None

    def shape_as(self, area, goal, notes, plan_only=False):
        said = super().shape_as(area, goal, notes, plan_only=True)
        if not plan_only:
            self.lay(area, *self.planned)
        return ["OK, as planned.", *said[1:-1]]

    def furnish(self, area, things):
        return self.place(area, things)[0]

    def hang_doors(self, area, wanted, saving=None):
        slots = [(blueprint, slot) for blueprint, those in self.open_doorways(area, wanted).items() for slot in those]
        self.place(area, [{"kind": "door", "what": blueprint, "x": slot["x"], "y": slot["y"]} for blueprint, slot in slots])
        if saving:
            saving()
        return [f"Doors: in {len(slots)} doorways"] if slots else []

    def atmosphere(self, area, goal):
        """Light and sounds, written as the toolset would save them"""
        root, kind = load_gff(self.drv.check.kept[f"{area}.are"])
        lights = dict(goal.lights)
        if goal.mood:
            mood = self.mood_of(area, goal)
            if mood.chosen is not None and not mood.outside:
                lights = moods.scatter(mood.chosen, goal.tiles(), area, self.haks()) | self.whole(area, mood.dealt) | lights
                root["LightingScheme"] = gff.Byte(mood.chosen)
            for name, value in mood.fields.items():
                root[name] = gff.Float(value) if name == "FogClipDist" else gff.Dword(value) if name.endswith(("Color", "ShadowOpacity")) else gff.Int(value) if name.startswith("Chance") or name == "WindPower" else gff.Byte(value)
            things, its = load_gff(self.drv.check.kept[f"{area}.git"])
            things["AreaProperties"] = gff.Struct(100, **{**dict(things.get("AreaProperties", {})), **{name: gff.Int(row) for name, row in mood.sounds.items()}})
            self.kept(f"{area}.git", things, its)
        for (x, y), lit in lights.items():
            tile = root["Tile_List"][y * int(root["Width"]) + x]
            for part, row in zip(("MainLight1", "MainLight2", "SrcLight1", "SrcLight2"), lit):
                tile[f"Tile_{part}"] = gff.Byte(row)
        self.kept(f"{area}.are", root, kind)
        return [f"Lights of {len(lights)} tiles, {sum(any(lit[:2]) for lit in lights.values())} of them lit"] if lights else []

    def build(self, area, land, entry, x, y, turns):
        land.put(entry["group"], x, y, turns)
        self.lay(area, land)
        covered = set(land.covers(entry["group"], x, y, turns))
        for slot in door_slots(self.drv.check.kept[f"{area}.are"], land.set):  # doors that belong to a building come with it, all others are placed
            if tuple(slot["tile"]) in covered and slot["type"]:
                fields = self.door_of(slot["type"])
                self.add(area, "door", fields, (slot["x"], slot["y"], slot["z"]), slot["facing"])
        return entry["path"][-1]

    def door_of(self, kind):
        import hakbox
        table = hakbox.read_table("doortypes", self.its_haks)[0]
        code = str(table.rows[kind][table.column("TemplateResRef")] or "").lower() if kind < len(table.rows) else ""
        try:
            fields = load_gff(found_file(f"{code}.utd", self.its_haks)[0])[0]
        except ValueError:
            fields = gff.Struct(NOBODY, Tag=gff.CExoString("Door"))
        fields["Appearance"] = gff.Dword(kind)
        return fields

    def put_down(self, area, kind, what, spots, wishes, exact, at):
        row, (x, y, z) = self.choice(kind, what), spots[0]
        file = f"{row['resref'].lower()}.{ENDINGS[kind]}"
        fields = load_gff(self.drv.check.kept.get(file) or found_file(file, self.its_haks)[0])[0]
        fields["TemplateResRef"] = gff.ResRef(row["resref"].lower())
        if "Tag" in wishes:
            fields["Tag"] = gff.CExoString(str(wishes["Tag"]))
        if "facing" in exact:
            turn = self.bearing(area, kind, exact["facing"], at)
        elif kind == "door":
            turn = next((slot["facing"] for slot in door_slots(self.drv.check.kept[f"{area}.are"], self.tileset(area)) if math.dist((slot["x"], slot["y"]), at) < 0.1), 0)
        else:
            turn = 0
        if exact.keys() & LOOKS.keys():
            fields["VisTransformList"] = sized(*(tuple(float(exact.get(f"{word} {axis}", 0)) for axis in "xyz") for word in ("rotation", "translation")), float(exact.get("scale", 1)))
        self.add(area, kind, fields, (*(at if kind == "door" else (x, y)), z + float(exact.get("z", 0))), turn)
        return row["path"][-1]

    def add(self, area, kind, fields, at, turn):
        """An object into the file of an area, where it stands in meters, turned so many degrees counterclockwise"""
        root, file = load_gff(self.drv.check.kept[f"{area}.git"])
        names = ("XPosition", "YPosition", "ZPosition") if kind not in ("placeable", "door") else ("X", "Y", "Z")
        entry = gff.Struct({"creature": 4, "placeable": 9, "door": 8}.get(kind, 0), **fields)
        for name, value in zip(names, at):
            entry[name] = gff.Float(value)
        way = math.radians(turn)
        if kind in ("placeable", "door"):
            entry["Bearing"] = gff.Float(way)
        else:
            entry["XOrientation"], entry["YOrientation"] = gff.Float(-math.sin(way)), gff.Float(math.cos(way))
        root[LISTS[kind]] = gff.List([*root.get(LISTS[kind], []), entry])
        self.kept(f"{area}.git", root, file)

    def place(self, area, things):
        """-> ([what is said about each], [those that can stand there]). What can't is told in self.notes, and the others are placed all the same"""
        area, out, good = self.area(area), [], []
        for number, thing in enumerate(things, 1):
            try:
                text, _ = self.place_one(area, thing)
                out.append(text)
                good.append(thing)
            except (ValueError, RuntimeError) as err:
                self.notes.append(f"NOT POSSIBLE, thing {number}, {thing.get('what')}: {' '.join(str(err).replace('Nothing was placed.', ' ').split())}")
        return out, good

    def renamed(self, area, thing, tag):
        root, file = load_gff(self.drv.check.kept[f"{area}.git"])
        next(door for door in root["Door List"] if math.dist(spot_of(door), spot_of(thing)) < 0.01)["Tag"] = gff.CExoString(tag)
        self.kept(f"{area}.git", root, file)

    def link(self, area, tag, to_area, to_tag, door=None):
        if door:
            self.renamed(area, door, tag)
        for here, mine, its in ((area, tag, to_tag), (to_area, to_tag, tag)):
            root, file = load_gff(self.drv.check.kept[f"{here}.git"])
            door = next(one for one in root["Door List"] if str(one["Tag"]) == mine)
            door["LinkedTo"], door["LinkedToFlags"] = gff.CExoString(its), gff.Byte(1)
            self.kept(f"{here}.git", root, file)

    def follow(self, steps):
        """Does once more what a preview has done: [[tool, what it is called with]]"""
        for name, given in steps:
            if name == "new_area":
                self.begin(**given)
            elif name == "shape_terrain":
                self.shape(given["area"], given["steps"])
            else:
                self.place(given["area"], given["things"])


def _english():
    from nwn.types import Gender, GenderedLanguage, Language
    return {GenderedLanguage(Language.ENGLISH, Gender.MALE): ""}
