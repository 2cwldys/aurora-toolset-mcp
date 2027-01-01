"""Areas and people as they would be: the same jobs as in the toolset, with the same rules, but on files that only exist in here. Nothing is opened, clicked or saved."""
import difflib
import collections
import io
import math
import random
import re
import zlib

from nwn import gff
from nwn.types import FileMagic

import creatures
import editors
import fieldbook
import gameplay
import gfftree
import jobs
import levels
import meant
import moods
import outlines
import palette
import placed
import ratings
import shelf
import tilebook
import walk
import whereto
import worlds
from jobs import CALLED, CAME, CHOSEN, ENDINGS, LOOKS, NOT_STILL, Jobs, blamed, doors_near, full_names, made_as, middle_of, names_of, spot_of  # noqa: F401
from land import edge, shape
from module_check import ModuleCheck, load_gff
from scenes import adjusted, sized
from terrain import TILE, door_slots, found_file

# What the toolset's windows still have to do for somebody: the classes before, and the rest as in Jobs.drafted. said: {setting: value} of what levels change and somebody asked for by its number, was:
# what was there of ratings.COUNTED, for the toolset begins from that, or each level would count twice
Undone = collections.namedtuple("Undone", "classes left climb puts dyes said was", defaults=({}, {}))
LISTS = {"creature": "Creature List", "placeable": "Placeable List", "door": "Door List", "item": "List", "waypoint": "WaypointList", "sound": "SoundList", "merchant": "StoreList"}
LIGHTS = (4, 14, 3, 3)  # rows of lightcolor.2da for the two main and the two source lights of a new tile inside
NOBODY = 0xFFFFFFFF


class Kept(ModuleCheck):
    """The files of a module that only exists here"""
    def __init__(self, files):
        self.kept = dict(files)

    def files(self):
        """As they are now. What is written later isn't in it, as with the file of a real module: whoever compares before and after can count on that"""
        return dict(self.kept)


class Still(editors.Session):
    """Stands where the driver of the toolset would, and does nothing"""
    desktop = view = None
    windows = False  # of the toolset: there are none, so what they would do is written into files as far as that goes
    last_save = safe_point = 0

    def __init__(self, files):
        self.check, self.rooms = Kept(files), {}

    def areas(self):
        return [name[:-4] for name in self.check.kept if name.endswith(".are")]

    def front_area(self):
        return None

    def question(self):
        return None

    def save(self):
        return True, ""


def has_them(kind, names):
    """Refuses a setting that such a thing doesn't have as long as it is only shown. After the yes it stopped all that was to come behind it"""
    kind = {"store": "merchant"}.get(kind, kind)
    others = {*CHOSEN, *CALLED["TdlgCreatureEdit"], *creatures.SCORES, "alignment", "blueprintresref", "spells"} if kind == "creature" else ()
    fieldbook.refuse(kind, [name for name in names if creatures.plain(name) not in others])


class Plan(Jobs):
    """files: those of the module, haks: its haks, driver: a Still that has the files already. What is made on the way is in self.drv.check.files() afterwards"""
    def __init__(self, files=None, haks=(), tileset=None, driver=None):
        self.looks = []  # blueprints that the plan needs for a look of a hak, see barelooks.py: no palette lists them yet
        self.its_haks, self.set = tuple(haks), tileset or (lambda name: tilebook.load(name, self.its_haks))
        super().__init__(driver or Still(files or {}), lambda area: self.set(self.drv.check.fields(f"{area}.are", "Tileset")), None)
        self.shaped, self.layouts = None, {}  # the last ground that was planned, {(area, number of a room): how it was furnished}
        self.undone = {}  # {file name: Undone} of who was made in here
        self.starts = {}  # {area: what entry says of it}, if that was found out while its rooms were known

    def haks(self):
        return self.its_haks

    def kept(self, name, root, kind):
        out = io.BytesIO()
        gfftree.write(out, root, kind)
        self.drv.check.kept[name] = out.getvalue()

    # ---- people ----------------------------------------------------------------------------
    def people(self, wanted, look=False, more=None, exactly=False):
        """Their files with the classes they will have, and the hit points and the challenge of these. Spells and templates come from the toolset later, and nobody sees them: they stand in self.undone.
        more: other files that come with them, such as what they say. exactly: what was said is what they have with their levels. Else these add to it"""
        (ready, later), asked = self.drafted(wanted), {code: values for code, values, *_ in wanted}
        for code, left, *_ in later:
            with blamed(code):
                has_them("creature", [*(left or ())])
        self.bring_in(ready | (more or {}))
        for code, left, climb, puts, dyes in later:
            if left is not None:
                now = load_gff(ready[f"{code}.utc"])[0]
                self.undone[code] = Undone(now.get("ClassList"), left, climb, puts, dyes, creatures.raised(asked[code], self.haks()) if exactly or not climb else {},
                                           {name: now[name] for name in ratings.COUNTED if name in now} if climb else {})
        return self.trained(later, ready, {})

    def trained(self, later, ready, files, look=False, go_on=False):
        """What the toolset's windows do for them afterwards, as far as files can tell: their classes, and the hit points and the challenge of these"""
        climbs = [(code, climb) for code, left, climb, *_ in later if left is not None and climb]
        settle, rate = (levels.Feats(self.haks()), ratings.of(self.haks(), self.files())) if climbs else (None, None)
        for code, climb in climbs:
            fields, kind = load_gff(self.drv.check.kept[f"{code}.utc"])
            feats = settle.settled(fields, fields, climb)
            self.kept(f"{code}.utc", ratings.risen(fields, [(number, level) for _, number, level in climb.levels], rate, feats), kind)
        return [(None if left is None else [], None) for _, left, *_ in later]

    def bring_in(self, more=None):
        self.drv.check.kept |= {**{f"{code}.uti": data for code, data in self.made.items()}, **(more or {})}
        self.made = {}

    def any_area(self):
        pass

    def keep_journal(self, data):
        self.bring_in({"module.jrl": data})

    # ---- areas -------------------------------------------------------------------------------
    def new_area(self, name, tileset, width, height):
        """-> its file name"""
        if not (2 <= width <= 32 and 2 <= height <= 32):
            raise ValueError("Width and height are 2 to 32 tiles of 10 m")
        found = tileset if hasattr(tileset, "tiles") else self.set(tileset)
        looks = [look for look in found.shapes.get(shape([(found.usual["default"].lower(), 0)] * 4, ("",) * 4), ()) if not any(up for _, up in found.tiles[look[0]])]
        if not looks:
            raise ValueError(f"{found.title} has no plain tile of its usual ground")
        bare = lambda title: re.sub(r"\W", "", palette.plain(title).lower()) or "planned"
        there, code = self.drv.areas(), bare(name)[:16]
        if code in there:
            if code == bare(name) or (same := next((area for area in there if bare(self.shown(area)) == bare(name)), "")):
                raise ValueError(f"There is an area {code if code == bare(name) else same} already. Give another name, or leave tileset and size out to change that one.")
            # only the end of the name is another one, and a file name has no room for it: "Tower, Level 3" beside "Tower, Level 2"
            last = re.search(r"\d*$", bare(name))[0][-3:]
            code = next(new for n in (*([last] if last else ()), *range(2, 1000)) if (new := f"{code[:16 - len(str(n))]}{n}") not in there)
        deal, under = random.Random(zlib.crc32(code.encode())), found.interior or "underdark" in found.title.lower()  # the toolset deals the looks of plain ground by chance, too
        root = gff.Struct(NOBODY, Name=gff.CExoLocString(NOBODY, {next(iter(_english())): name}), Tag=gff.CExoString(name), Tileset=gff.ResRef(found.file), Width=gff.Int(width), Height=gff.Int(height),
                          Tile_List=gff.List([self.tile(found, *deal.choice(looks)) for _ in range(width * height)]), DayNightCycle=gff.Byte(0 if under else 1), IsNight=gff.Byte(0),
                          Flags=gff.Dword(1 if found.interior else 6 if under else 4), SkyBox=gff.Byte(0 if under else moods.sky_over(found.title, self.haks())),  # 1 inside, 2 below ground, 4 natural
                          **{key: gff.Dword(value) for key, value in (("SunAmbientColor", 0x3C3C3C if under else 0x643232), ("SunDiffuseColor", 0xAAAAAA if under else 0xFFFFFF),
                                                                      ("MoonAmbientColor", 0), ("MoonDiffuseColor", 0xC86464))})
        self.kept(f"{code}.are", root, FileMagic(b"ARE "))
        self.kept(f"{code}.git", gff.Struct(NOBODY, **{key: gff.List() for key in LISTS.values()}), FileMagic(b"GIT "))
        self.made_as = f"{code} ({name}), {found.title}, {width} x {height} tiles"
        return code

    def begin(self, name, tileset="", width=0, height=0, rooms="", mood="", inside_of=""):
        """A new area, with rooms and mood from words, or what lies behind a door -> (its file name, [what was done])"""
        if inside_of:
            return self.inside(name, inside_of, tileset, width, height, rooms, mood)
        asked = mood
        tileset, width, height, rooms, mood, usual, chosen = shelf.planner().begun(self, name, tileset, width, height, rooms, mood)
        mood = asked or worlds.now(name).light(self.set(tileset).interior) or mood
        words = rooms
        piece, rooms = (rooms[2:], "") if rooms.startswith("= ") else ("", rooms)
        steps = [*([{"do": "rooms", "what": rooms}] if rooms else ()), *([{"do": "mood", "what": mood or usual, "place": usual}] if mood or usual else ())]
        area = self.new_area(name, tileset, width, height)
        told = [*(self.one_piece(area, piece)[1] if piece else ()), *(self.shape(area, steps)[1:] if steps else ())]
        if added := [line for more in jobs.MORE for line in more(self, area, words)]:  # what they built was understood after all
            told = [line if (lost := line.removeprefix("Not understood: ")) == line else "Not understood: " + "; ".join(left) if (
                left := [part for part in lost.split("; ") if not any(alike(self.land(area), part) for alike in jobs.ALIKE)]) else "" for line in told]
            built = "\n".join(added)
            told = ["Not understood: " + "; ".join(left) if line.startswith("Not understood: ") and (left := [part for part in line.removeprefix("Not understood: ").split("; ") if not any(
                len(word) > 3 and word in built.lower() for word in part.lower().split()[-1:])]) else "" if line.startswith("Not understood: ") else line for line in told]
            has_room = lambda part: part in built or bool(re.search(r"\bgate\b", part, re.I) and re.search(r"\bgate\b[^;\n]* at tile ", built, re.I)) or bool((road := re.fullmatch(r"an? (\w+)", part)) and re.search(rf"^{road[1]} from (?:tile|the way in)\b", built, re.I | re.M))  # the others found room for it: a house, or a road
            told = [line if not line.startswith("No room for: ") else "No room for: " + ", ".join(left) if (left := [part for part in line.removeprefix("No room for: ").split(", ") if not has_room(part)]) else "" for line in told]
        bare = [] if rooms or piece or not (ground := self.ground(area)).bare() else [self.no_room(area, ground)]  # and its picture is only black
        return area, ["Made and saved: " + self.made_as, *chosen, *filter(None, told), *added, *bare]

    def inside(self, name, where, tileset="", width=0, height=0, plan="", mood=""):
        """The area that lies behind a door: the fitting tileset, its rooms, light and sounds, and the way there and back"""
        area, called, slot = self.doorway(where)
        outside, size = self.tileset(area), self.land(area).size
        ways = {way["tag"]: way["to_area"] for way in gameplay.transitions(self.drv.check.files())[0] if way["from_area"] == area and way["to_area"]}  # some doors of the game are marked as a way and lead nowhere
        if slot["door"] in ways:
            raise ValueError(f"The door {slot['door']} of {area} leads to {ways[slot['door']]} already. Nothing was made.")
        (those, tileset, told), less = shelf.planner().behind(self, name, area, called, tileset, plan, mood), []
        self.notes += told
        file, wide, deep, rooms_in, light = (those or [(tileset, 8, 8, "", "")])[len(ways) % max(1, len(those))]  # not every house of a village is the same one inside
        whole = rooms_in.startswith("= ") and not plan and not width and not height
        if rooms_in.startswith("= ") and not whole:
            wide, deep, rooms_in = 5, 4, ""
        usual = "" if light.startswith("like ") else light  # like the level where the stairs begin
        plan = plan and shelf.planner().whole(name, file, plan)
        if plan:
            try:
                self.tried(name, file, width or wide, height or deep, [{"do": "rooms", "what": plan}])
            except ValueError:
                if not width and not height:  # the usual size is for the usual rooms: six chambers of the next level don't fit into the three tiles of the first one
                    try:
                        side = self.roomy(name, file, plan)
                    except ValueError:  # there is no size for all of it
                        side = 12
                    wide, deep = max(wide, side), max(deep, side)
                *_, plan, _, _, less = shelf.planner().begun(self, name, file, width or wide, height or deep, plan, mood)  # with less rather than not at all, as any other new area
        wide, deep, rooms_in, light = max(2, width or wide), max(2, height or deep), plan or rooms_in, mood or usual and worlds.now(name).light(True) or light
        if not plan and not whole and len(ways) >= len(those) > 0:
            rooms_in += f", plan {len(ways) // len(those) + 1}"
        steps = [*([] if whole or not rooms_in else [{"do": "rooms", "what": rooms_in}]), *([{"do": "mood", "what": light, "place": usual}] if light else [])]
        said = [] if slot["door"] else [f"Outside, {line[0].lower()}{line[1:]}" for line in self.hang_doors(area, {tuple(slot["tile"]): shelf.planner().door(called, outside)})]  # while that area is in front
        try:
            door, there = self.own_tag(area, slot, f"{area[:14]}_to_{re.sub(r'[^a-z0-9]', '', palette.plain(name).lower())[:14]}")
        except RuntimeError as err:
            raise RuntimeError(f"{err}, then call this again. The new area was not made.") from None
        if there != str(door["Tag"]):
            self.renamed(area, door, there)
        new = self.new_area(name, file, wide, deep)
        inner = self.tileset(new)
        if whole:
            entry, more = self.one_piece(new, rooms_in[2:])
            said += more
            goal = shelf.planner().way_out(inner, entry["group"])
        if steps:
            said += self.shape(new, steps)[1:]
            goal = goal if whole else self.shaped.way_in
        back = [s for s in doors_near(door_slots(self.drv.check.files()[f"{new}.are"], inner), self.drv.check.fields(f"{new}.git", "Door List")) if s["door"]]
        back = min(back, key=lambda s: math.dist((s["x"], s["y"]), goal), default=None) if whole else next((s for s in back if goal and tuple(s["tile"]) in goal), None)
        if not back:
            raise RuntimeError(f"{new} is made and saved, but it has no door that leads out, so nothing is linked yet. Place one with place, or draw a trigger, then call link_areas.\n" + "\n".join(said))
        door, here = self.own_tag(new, back, f"{new[:14]}_to_{area[:14]}")
        self.link(new, here, area, there, door)
        return new, [f"OK, made and saved: {new} ({name}), {inner.title}, {wide} x {deep} tiles, lies behind {called} of {area}. The door {there} leads in, and {here} at ({back['x']:g}, {back['y']:g}) m leads out.",
                     *less, *(line for line in said if not line.startswith(CAME))]

    def entry(self, area):
        """Where players should begin in a new area: some steps inside of its way in, or in the middle -> (area, x, y, z, east, north), the last two: which way they look"""
        if area in self.starts:
            return self.starts[area]
        goal, ground, way = self.shaped, self.ground(area), None
        x, y = (side * TILE / 2 for side in self.land(area).size)
        if goal and goal.way_in and goal.size == self.land(area).size:
            tiles, first = goal.way_in, goal.rooms.get(1 if goal.set.interior else 2) or goal.way_in  # outdoors the first one is the way in itself
            door = next((spot_of(one)[:2] for one in self.drv.check.fields(f"{area}.git", "Door List") if any(math.dist(spot_of(one)[:2], ((a + .5) * TILE, (b + .5) * TILE)) < 7.1 for a, b in tiles)), None)
            to = tuple((sum(v) / len(first) + 0.5) * TILE for v in zip(*first))
            x, y = door or tuple((sum(v) / len(tiles) + 0.5) * TILE for v in zip(*tiles))
            if far := math.dist((x, y), to):
                x, y, way = x + 3 * (to[0] - x) / far, y + 3 * (to[1] - y) / far, math.degrees(math.atan2(x - to[0], to[1] - y)) % 360
        try:
            x, y, high, way = ground.look_out(x, y, way)
        except ValueError:  # nobody can stand there: in the middle of a wood, say, with the clearing beside it
            x, y = ground.nearest(x, y, 200) or (x, y)
            high, way = ground.up(x, y) or 0.0, way or 0.0
        return area, x, y, high, -math.sin(math.radians(way)), math.cos(math.radians(way))

    @staticmethod
    def tile(tileset, number, turns, level=0, lights=None):
        lights = lights or (LIGHTS if tileset.interior else (0, 0, 0, 0))
        return gff.Struct(1, Tile_ID=gff.Int(number), Tile_Orientation=gff.Int(turns), Tile_Height=gff.Int(level),
                          **{f"Tile_{key}": gff.Byte(row) for key, row in zip(("MainLight1", "MainLight2", "SrcLight1", "SrcLight2"), lights)})

    def lay(self, area, land, looks=None, only=None):
        """Writes the ground of an area as it is in this Land. Tiles that stay keep their lights. only: change just these tiles, and they keep theirs, too"""
        root, kind = load_gff(self.drv.check.kept[f"{area}.are"])
        for x, y, number, turns, up in land.as_tiles(looks):
            if only is not None and (x, y) not in only:  # ready-made pieces and stairs aren't known to this Land
                continue
            spot = y * land.width + x
            now, level = root["Tile_List"][spot], round(up / land.set.step)
            if (int(now["Tile_ID"]), int(now["Tile_Orientation"]) % 4, int(now.get("Tile_Height", 0))) != (number, turns, level):
                root["Tile_List"][spot] = self.tile(land.set, number, turns, level, [now[f"Tile_{key}"] for key in ("MainLight1", "MainLight2", "SrcLight1", "SrcLight2")] if only is not None else None)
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
        if plan_only:
            return said
        self.lay(area, *self.planned)
        return ["OK, as planned.", *said[1:-1]]

    def furnish(self, area, things):
        return self.place(area, things)[0]

    def furnished(self, area, goal):
        """Furniture into the rooms of a plan, each in the way its words ask for -> [what is told about each]"""
        return shelf.planner().furnished(self, area, goal)

    def bared(self, area, land, tiles):
        """These tiles show as little furniture of their own as they can"""
        root, stands = load_gff(self.drv.check.kept[f"{area}.are"])[0], {tuple(tile) for one in self.standing(area) for tile in one["covers"]}  # a well on the market is no furniture
        if plainer := placed.bare(land, {(x, y): int(root["Tile_List"][y * land.width + x]["Tile_ID"]) for x, y in tiles if (x, y) not in stands}, self.haks()):
            self.lay(area, land, plainer, only=plainer)

    def fitted_out(self, area, words, where="", anew=False):
        """Furniture into a room that is there already. where: a room, see room_called. anew: what stands in it goes first, if it has no script, no conversation and nothing in it
        -> [what is told]"""
        return shelf.planner().fitted_out(self, self.area(area), words, where, anew)

    def hang_doors(self, area, wanted, saving=None):
        slots = [(blueprint, slot) for blueprint, those in self.open_doorways(area, wanted).items() for slot in those]
        self.place(area, [{"kind": "door", "what": blueprint, "x": slot["x"], "y": slot["y"]} for blueprint, slot in slots])
        if saving:
            saving()
        left = [(slot["x"], slot["y"]) for those in self.open_doorways(area, wanted).values() for slot in those] if slots else []
        return [f"Doors: in {len(slots) - len(left)} doorways" + (f". NOT in {left}" if left else "")] if slots else []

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
                root[name] = gff.Float(value) if name == "FogClipDist" else gff.Dword(value) if name.endswith("Color") else gff.Int(value) if name.startswith("Chance") or name == "WindPower" else gff.Byte(value)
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
        table = hakbox.read_table("doortypes", self.haks())[0]
        code = str(table.rows[kind][table.column("TemplateResRef")] or "").lower() if kind < len(table.rows) else ""
        try:
            fields = load_gff(found_file(f"{code}.utd", self.haks())[0])[0]
        except ValueError:
            fields = gff.Struct(NOBODY, Tag=gff.CExoString("Door"))
        fields["Appearance"] = gff.Dword(kind)
        return fields

    def put_down(self, area, kind, what, spots, wishes, exact, at):
        row, z = self.choice(kind, what), spots[0][2]  # its place is at: the spots beside it are for a mouse that finds no ground there, and a file has none
        file = f"{row['resref'].lower()}.{ENDINGS[kind]}"
        fields = load_gff(self.drv.check.kept.get(file) or found_file(file, self.haks())[0])[0]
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
        self.add(area, kind, fields, (*at, z + float(exact.get("z", 0))), turn)
        return row["path"][-1]

    def add(self, area, kind, fields, at, turn):
        """An object into the file of an area, where it stands in meters, turned so many degrees counterclockwise"""
        root, file = load_gff(self.drv.check.kept[f"{area}.git"])
        names = ("XPosition", "YPosition", "ZPosition") if kind not in ("placeable", "door") else ("X", "Y", "Z")
        entry = gff.Struct({"creature": 4, "placeable": 9, "door": 8}.get(kind, 0), **fields | (shelf.own_face(root.get(LISTS[kind], ()), fields, self.haks(), self.drv.check.kept) if kind == "creature" else {}))
        for name, value in zip(names, at):
            entry[name] = gff.Float(value)
        way = radians(turn)
        if kind in ("placeable", "door"):
            entry["Bearing"] = gff.Float(way)
        else:
            entry["XOrientation"], entry["YOrientation"] = gff.Float(-math.sin(way)), gff.Float(math.cos(way))
        root[LISTS[kind]] = gff.List([*root.get(LISTS[kind], []), self.as_placed(LISTS[kind], entry)])
        self.kept(f"{area}.git", root, file)

    def as_placed(self, name, entry):
        """What the toolset would add to it comes when the whole area goes there: whole.area_files. name: of its list"""
        return entry

    def outlined(self, area, thing, linked=False):
        """See Jobs.outlined. A trigger whose name the palette doesn't have is a plain one that is called so, for an encounter one has to know who comes. linked: it gets its goal right after this"""
        kind = "encounter" if thing.get("kind") == "encounter" else "trigger"
        what, rows, size = " ".join(str(thing["what"]).split()), self.blueprints(kind), [side * TILE for side in self.land(area).size]
        code = outlines.NAMES.get(meant.words(what), what.lower()) if kind == "trigger" else what.lower()
        row = next((row for fits in (lambda row: row["resref"].lower() == code, lambda row: meant.words(row["path"][-1]) == meant.words(what)) for row in rows if fits(row)), None)
        if not row and kind == "encounter":
            near = difflib.get_close_matches(what.lower(), [one["path"][-1].lower() for one in rows], 5, 0.5)
            raise ValueError(f"The palette has no encounter {what!r}. " + (f"There are: {', '.join(near)}" if near else 'find_blueprints("encounter") lists them'))
        code = row["resref"].lower() if row else outlines.PLAIN
        if thing.get("next_to"):  # around it, and not beside it: whoever comes to the well sets it off
            name, *spot, _ = whereto.handle(thing["next_to"])
            thing = {**thing, **dict(zip("xy", middle_of(self.meant(area, thing["next_to"], *(side / 2 for side in size))) if name else spot))}
        turn = self.bearing(area, kind, thing["facing"], (float(thing["x"]), float(thing["y"]))) if thing.get("facing") is not None and not thing.get("corners") else 0
        points = outlines.corners(thing, *size, turn)
        rows_of, ending = outlines.KINDS[kind]
        fields = load_gff(self.drv.check.kept.get(f"{code}.{ending}") or found_file(f"{code}.{ending}", self.haks())[0])[0]
        fields["TemplateResRef"] = gff.ResRef(code)
        root, file = load_gff(self.drv.check.kept[f"{area}.git"])
        own = str(fields.get("Tag", "")) if f"{code}.{ending}" in self.drv.check.kept and int(fields.get("Type", 0)) != 1 else ""  # what somebody gave their blueprint, for scripts look for it. A way needs one that nothing else has
        tag = str(thing.get("tag") or own or (self.free_tag("T_", area if row else what) if kind == "trigger" else self.free_tag("E_", row["path"][-1])))
        text = f"{kind} {tag} around ({', '.join(f'{at:g}' for at in outlines.middle(points))}) m, {' x '.join(f'{max(side) - min(side):g}' for side in zip(*points))} m from west to east and from south to north"
        here = lambda one: one["kind"] == kind and one["tag"] == tag and math.dist((one["x"], one["y"]), points[0]) < 0.1
        if any(here(one) for one in self.standing_there(area)):
            return f"{text}, which was there already", lambda *_: "OK"
        fieldbook.set_in(kind, fields, {**({} if row else {"Name": what}), "Tag": tag, **(thing.get("set") or {})}, fieldbook.On(self.files(), self.haks()))
        ground = self.ground(area)
        free = lambda *spot: ground.stands(*spot) is not False
        spots = outlines.appear(thing.get("spawns"), points, free, *size) if kind == "encounter" else None
        root[rows_of] = gff.List([*root.get(rows_of, ()), self.as_placed(rows_of, outlines.written(fields, points, lambda x, y: self.on_ground(area, x, y), spots))])
        self.kept(f"{area}.git", root, file)
        self.notes += outlines.doubts(tag, points, spots, free)
        if spots:
            text += f", they appear at {' or '.join(f'{x:g}, {y:g}' for x, y, _ in spots)}"
            if not fields.get("CreatureList"):
                self.notes.append(f"LOOK: nobody comes in {tag} yet. set_properties({f'{self.shown(area)} > {tag}'!r}, {{\"Creatures\": \"Goblin, Goblin\"}}) says who")
            return text, lambda there=None: any(map(here, there or self.standing_there(area))) and "OK"
        if not int(fields.get("Type", 0)) and not str(fields.get("ScriptOnEnter", "")):
            self.notes.append(f"{tag} does nothing yet. set_properties({f'{self.shown(area)} > {tag}'!r}, {{\"OnEnter\": \"a_script\"}}) runs a script when somebody walks in, and link_areas makes it a way to another area.")
        if int(fields.get("Type", 0)) == 1 and not linked and not str(fields.get("LinkedTo", "")):
            self.notes.append(f"{tag} leads nowhere yet. link_areas({self.shown(area)!r}, {tag!r}, \"the other area\", \"a tag there, or a side such as west\") makes it a way there and back.")
        return text, lambda there=None: any(map(here, there or self.standing_there(area))) and "OK"

    def free_tag(self, first, said):
        """A tag that nothing in the module has, for a link finds its goal by it: these letters, such as T_, and what is said. There has to be room for WP_ before it"""
        taken = {str(one.get("Tag", "")).lower().removeprefix(first.lower()) for area in self.drv.areas() for rows in ("Door List", "WaypointList", "TriggerList", "Encounter List") for one in self.drv.check.fields(f"{area}.git").get(rows, ())}
        return first + meant.file_name(said, taken, 26).upper()

    def blueprints(self, kind):
        return super().blueprints(kind) + [row for ending, row in self.looks if ending == ENDINGS[kind]]

    def place(self, area, things):
        """-> ([what is said about each], [those that can stand there]). What can't is told in self.notes, and the others are placed all the same"""
        area, out, good, asked_for = self.area(area), [], [], things
        things, new = self.blueprints_for(things)
        self.drv.check.kept |= new
        self.looks += [(name[-3:], {"path": ["New", next(iter(full_names(load_gff(data)[0])), name[:-4])], "resref": name[:-4], "tab": "Custom"}) for name, data in new.items()]
        todo, lost, somebody = meant.Sorting(self, area).sort(things)
        for asked, thing in todo:
            try:
                text, _ = self.place_one(area, thing)
                out.append(text)
                good.append(next((one for one, now in zip(asked_for, things) if now is asked), asked))  # as it was said: who makes it later makes its blueprint, too
            except (ValueError, RuntimeError) as err:
                lost.append((asked, str(err)))
        lost += [(asked, f"The palette has nobody of this name. make_person({asked['what']!r}, area=..., x=..., y=...) makes one, and preview shows them first") for asked in somebody]
        self.notes += [f"NOT POSSIBLE, thing {next(n for n, one in enumerate(things, 1) if one is asked)}, {asked.get('what')}: {' '.join(why.replace('Nothing was placed.', ' ').split())}" for asked, why in lost]
        return out, good

    def renamed(self, area, thing, tag):
        root, file = load_gff(self.drv.check.kept[f"{area}.git"])
        next(door for door in root["Door List"] if math.dist(spot_of(door), spot_of(thing)) < 0.01)["Tag"] = gff.CExoString(tag)
        self.kept(f"{area}.git", root, file)

    def link(self, area, tag, to_area, to_tag, door=None):
        if door:
            self.renamed(area, door, tag)
        else:
            area, to_area = self.area(area), self.area(to_area)
            tag, to_tag = self.gate(area, tag, to_area), self.gate(to_area, to_tag, area)
        ends = [(here, mine, "door" if door else self.passage(here, mine)) for here, mine in ((area, tag), (to_area, to_tag))]  # it says what there is, if there is no such one
        for (here, mine, what), (_, its, other) in zip(ends, ends[::-1]):
            root, file = load_gff(self.drv.check.kept[f"{here}.git"])
            one = next(one for one in root["Door List" if what == "door" else "TriggerList"] if str(one["Tag"]) == mine)
            one["LinkedTo"], one["LinkedToFlags"] = (gff.CExoString(its), gff.Byte(1)) if other == "door" else (gff.CExoString(f"WP_{its}"), gff.Byte(2))
            if what == "trigger" and int(one.get("Type", 0)) != 1:
                one |= fieldbook.trigger("Area Transition")
            self.kept(f"{here}.git", root, file)
            if what == "trigger":
                self.arrival(here, mine, one)

    def gate(self, area, said, to_area):
        """The tag of what leads out of an area. Words such as "the road in the east" name a side: a trigger is laid there, across the road that leaves the area or else where most people can walk"""
        side, git = outlines.side_of(said), self.drv.check.fields(f"{area}.git")
        if side is None and outlines.ANY_SIDE.fullmatch(str(said)):
            return self.gate_somewhere(area, to_area)
        if side is None or any(str(one.get("Tag")) == said for rows in ("Door List", "TriggerList") for one in git.get(rows, ())):
            return said
        land, ground = self.land(area), self.ground(area)
        wide, deep, many = land.width * TILE, land.height * TILE, land.size[side % 2]
        at = lambda along, inward: ((along, deep - inward), (wide - inward, along), (along, inward), (inward, along))[side]
        tile = lambda n: ((n, land.height - 1), (land.width - 1, n), (n, 0), (0, n))[side]
        road = lambda n, its: outlines.ROADS.search(land.edge.get(edge(*tile(n), its), ""))
        if roads := [n for n in range(many) if road(n, side)] or [n for n in range(many) if road(n, (side + 2) % 4)]:  # it goes on over the edge, or it ends in the last tile
            low, high = (n := min(roads, key=lambda n: abs(n + 0.5 - many / 2))) * TILE, (n + 1) * TILE
        else:
            runs = [[]]
            for along in range(1, int(many * TILE)):
                runs = [*runs, []] if ground.stands(*at(along, 2)) is False else [*runs[:-1], [*runs[-1], along]]
            if len(most := max(runs, key=len)) < 2:
                raise ValueError(f"Nobody can walk to the {outlines.SIDES[side]} side of {self.shown(area)}, so no way leaves it there. Nothing was linked. shape_terrain opens it, or name another side")
            middle, half = sum(most) / len(most), min(len(most), 2 * TILE) / 2
            low, high = middle - half, middle + half
        there = [at(low, 0), at(high, 0), at(high, 4), at(low, 4)]
        return self.gate_at(area, to_area, there, f"in the {outlines.SIDES[side]}")

    def gate_at(self, area, to_area, there, where):
        """The tag of the way at these corners: one that lies there already, or a new one"""
        git = self.drv.check.fields(f"{area}.git")
        box = [(min(axis), max(axis)) for axis in zip(*there)]
        for one in git.get("TriggerList", ()):
            if int(one.get("Type", 0)) == 1 and all(start <= value <= end for value, (start, end) in zip(outlines.middle(outlines.of(one)), box)):
                if (goal := str(one.get("LinkedTo", "")).removeprefix("WP_")) and not any(str(its.get("Tag")) == goal for rows in ("Door List", "TriggerList") for its in self.drv.check.fields(f"{to_area}.git").get(rows, ())):
                    raise ValueError(f"The way {where} of {self.shown(area)} is {one['Tag']}, and it leads to {goal} already. Nothing was linked. To lead it elsewhere name it by its tag")
                return str(one["Tag"])
        tag = self.free_tag("TO_", to_area)
        self.notes.append(f"In {self.shown(area)}: " + self.outlined(area, {"what": "Area Transition", "corners": there, "tag": tag, "set": {"Name": f"Way to {self.shown(to_area)}"}}, linked=True)[0])
        return tag

    def gate_somewhere(self, area, to_area):
        """The same where nobody has said on which side. A land is often closed all around, by trees or rocks: then the way lies where the ground that people can walk on comes nearest to the edge"""
        git, home = self.drv.check.fields(f"{area}.git"), {str(one.get("Tag")) for rows in ("Door List", "TriggerList") for one in self.drv.check.fields(f"{to_area}.git").get(rows, ())}
        ways = [one for one in git.get("TriggerList", ()) if int(one.get("Type", 0)) == 1]
        if there := next((one for one in ways if str(one.get("LinkedTo", "")).removeprefix("WP_") in home - {""}), None):
            return str(there["Tag"])
        land, ground = self.land(area), self.ground(area)
        size, taken = (land.width * TILE, land.height * TILE), [outlines.middle(outlines.of(one)) for one in ways]
        whole = walk.together(ground, *size)
        at = lambda side, along, inward: ((along, size[1] - inward), (size[0] - inward, along), (along, inward), (inward, along))[side]
        roads = [side for side in range(4) if any(outlines.ROADS.search(land.edge.get(edge(*((n, land.height - 1), (land.width - 1, n), (n, 0), (0, n))[side], side), "")) for n in range(land.size[side % 2]))]
        for inward in range(0, int(min(size) / 2), 2):
            found = []
            for side in range(4):
                runs = [[]]
                for along in range(1, int(size[side % 2])):
                    x, y = at(side, along, inward + 2)
                    runs = [*runs[:-1], [*runs[-1], along]] if (int(x // 2), int(y // 2)) in whole and ground.stands(x, y) is not False else [*runs, []]
                for run in (run for run in runs if len(run) >= 3):
                    middle, half = sum(run) / len(run), min(len(run), 2 * TILE) / 2
                    if all(math.dist(at(side, middle, inward + 2), one) > TILE for one in taken):
                        found.append((not inward and side in roads, len(run), -side, [at(side, middle - half, inward), at(side, middle + half, inward), at(side, middle + half, inward + 4), at(side, middle - half, inward + 4)]))
            if found:
                *_, side, there = max(found)
                return self.gate_at(area, to_area, there, f"in the {outlines.SIDES[-side]}")
        raise ValueError(f"Nobody can walk near any side of {self.shown(area)}, so no way leaves it. Nothing was linked. shape_terrain opens it")

    def arrival(self, area, tag, trigger):
        """Those who come through from the other side of a trigger arrive beside it, looking away from it: at a waypoint, as the toolset makes one. Where somebody has put it already it stays"""
        if any(str(one.get("Tag")) == f"WP_{tag}" for one in self.drv.check.fields(f"{area}.git").get("WaypointList", ())):
            return
        points, ground = outlines.of(trigger), self.ground(area)
        middle = outlines.middle(points)
        spot = outlines.outside(points, [side * TILE for side in self.land(area).size], ground.free) or ground.nearest(*middle) or middle
        if gameplay.inside(*spot, trigger):
            self.notes.append(f"LOOK: there is no free spot beside {tag} in {self.shown(area)}, so whoever arrives there stands in it and is sent back at once. Make it smaller, or clear the ground beside it")
        fields = load_gff(found_file("nw_waypoint001.utw", self.haks())[0])[0]
        fields["TemplateResRef"], fields["Tag"] = gff.ResRef("nw_waypoint001"), gff.CExoString(f"WP_{tag}")
        self.add(area, "waypoint", fields, (*spot, self.on_ground(area, *spot)), math.degrees(math.atan2(middle[0] - spot[0], spot[1] - middle[1])))

    def follow(self, steps):
        """Does once more what a preview has done: [[tool, what it is called with]]"""
        for name, given in steps:
            if name == "new_area":
                self.begin(**given)
            elif name == "shape_terrain":
                self.shape(given["area"], given["steps"])
            elif name == "furnish":
                self.fitted_out(given["area"], given["what"], given.get("where", ""), given.get("anew", False))
            else:
                self.place(given["area"], given["things"])


def radians(turn):
    """Degrees as the toolset writes them, half a turn at most: three quarters of one to the left are a quarter to the right"""
    return math.radians((turn + 180) % 360 - 180)


def moved(entry, x, y, high, turn, looks, notes):
    """What stands in an area on another spot, turned so many degrees, or larger. high, turn: None leaves it, looks: {one of jobs.LOOKS: number}, notes: a list that gets what has to be said of it"""
    for point in entry.get("SpawnPointList", ()):  # these are counted from the corner of the area, and the outline of an encounter from itself
        point |= {side: gff.Float(float(point[side]) + new - old) for side, new, old in zip("XY", (x, y), spot_of(entry))}
    for side, value in zip("XYZ", (x, y, high)):
        if value is not None:
            entry[side if side in entry else f"{side}Position"] = gff.Float(value)
    if turn is not None and "Bearing" in entry:
        entry["Bearing"] = gff.Float(radians(turn))
    elif turn is not None:
        entry["XOrientation"], entry["YOrientation"] = gff.Float(-math.sin(math.radians(turn))), gff.Float(math.cos(math.radians(turn)))
    if looks.keys() & LOOKS.keys():
        if int(entry.get("Static", 0)):
            entry["Static"] = gff.Byte(0)
            notes.append(NOT_STILL.format(creatures.called(entry) or entry.get("Tag", "")))
        now = adjusted(entry)
        ways = [[float(looks.get(f"{word} {axis}", old)) for axis, old in zip("xyz", now.get(key, (0, 0, 0)))] for word, key in (("rotation", "tilt"), ("translation", "off"))]
        entry["VisTransformList"] = sized(*ways, float(looks.get("scale", now.get("scale", [1])[0])))
    return entry


def _english():
    from nwn.types import Gender, GenderedLanguage, Language
    return {GenderedLanguage(Language.ENGLISH, Gender.MALE): ""}
