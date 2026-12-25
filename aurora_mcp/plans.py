"""Areas and people as they would be: the same jobs as in the toolset, with the same rules, but on files that only exist in here. Nothing is opened, clicked or saved."""
import io
import math
import random
import re
import zlib

from nwn import gff
from nwn.types import FileMagic

import furniture
import gameplay
import insides
import interiors
import jobs
import meant
import moods
import palette
import rooms
import tilebook
import walk
from jobs import CAME, ENDINGS, LOOKS, Jobs, doors_near, names_of, spot_of  # noqa: F401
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
        self.check, self.rooms = Kept(files), {}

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
        self.shaped, self.layouts = None, {}  # the last ground that was planned, {(area, number of a room): how it was furnished}

    def haks(self):
        return self.its_haks

    def kept(self, name, root, kind):
        out = io.BytesIO()
        gff.write(out, root, kind)
        self.drv.check.kept[name] = out.getvalue()

    # ---- people ----------------------------------------------------------------------------
    def people(self, wanted, look=False, more=None):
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

    def begin(self, name, tileset="", width=0, height=0, rooms="", mood="", inside_of=""):
        """A new area, with rooms and mood from words, or what lies behind a door -> (its file name, [what was done])"""
        if inside_of:
            return self.inside(name, inside_of, tileset, width, height, rooms, mood)
        chosen = []
        if tileset and insides.INDOORS.search(rooms) and not self.set(tileset).interior and (inner := insides.under_roof(name, rooms, mood)):
            chosen = [f"{self.set(tileset).title} is a tileset for outside and has no rooms such as {insides.INDOORS.search(rooms)[0]!r}, so this is the inside, in another tileset. The place outside is an area of its own"]
            tileset, width, height = inner, 0, 0
        if not (tileset and width and height):
            tileset, width, height, rooms, mood, more = self.left_open(name, tileset, width, height, rooms, mood)
            chosen += more
        words = rooms
        piece, rooms = (rooms[2:], "") if rooms.startswith("= ") else ("", rooms)
        usual = insides.usual(tileset, f"{rooms} {name}") if rooms or mood else ""
        steps = [*([{"do": "rooms", "what": rooms}] if rooms else ()), *([{"do": "mood", "what": mood or usual, "place": usual}] if mood or usual else ())]
        area = self.new_area(name, tileset, width, height)
        told = [*(self.one_piece(area, piece)[1] if piece else ()), *(self.shape(area, steps)[1:] if steps else ())]
        if added := [line for more in jobs.MORE for line in more(self, area, words)]:  # what they built was understood after all
            told = [line if (lost := line.removeprefix("Not understood: ")) == line else "Not understood: " + "; ".join(left) if (
                left := [part for part in lost.split("; ") if not any(alike(self.land(area), part) for alike in jobs.ALIKE)]) else "" for line in told]
        return area, ["Made and saved: " + self.made_as, *chosen, *filter(None, told), *added]

    def inside(self, name, where, tileset="", width=0, height=0, plan="", mood=""):
        """The area that lies behind a door: the fitting tileset, its rooms, light and sounds, and the way there and back"""
        area, called, slot = self.doorway(where)
        outside, size = self.tileset(area), self.land(area).size
        ways = {way["tag"]: way["to_area"] for way in gameplay.transitions(self.drv.check.files())[0] if way["from_area"] == area}
        if slot["door"] in ways:
            raise ValueError(f"The door {slot['door']} of {area} leads to {ways[slot['door']]} already. Nothing was made.")
        given = ""
        if tileset and not (self.set(tileset) or outside).interior and not insides.ONWARD.search(called):  # behind the door of a house nobody stands on a meadow
            given, tileset = tileset, insides.under_roof(name, plan or name, mood)
        those = [one for _, some in insides.BEHIND for one in some if one[0] == tileset.lower()] if tileset else insides.choices(called, outside)
        if insides.ONWARD.search(called) and not (those and tileset):
            those = insides.below(name, outside, called) or ([insides.level(called, outside, *size, self.shown(area))] if tileset in ("", outside.file) else [])
        if not those and not tileset:
            raise ValueError(f"What is behind {called!r}? Give tileset, width, height and rooms as well. Nothing was made.")
        if given and given.lower() != tileset.lower():
            self.notes.append(f"{given} is a tileset for outside, and this lies behind a door, so it is the inside, in another tileset")
        file, wide, deep, rooms_in, light = (those or [(tileset, 8, 8, "", "")])[len(ways) % max(1, len(those))]  # not every house of a village is the same one inside
        whole = rooms_in.startswith("= ") and not plan and not width and not height
        if rooms_in.startswith("= ") and not whole:
            wide, deep, rooms_in = 5, 4, ""
        wide, deep, rooms_in, light, usual = max(2, width or wide), max(2, height or deep), plan or rooms_in, mood or light, "" if light.startswith("like ") else light
        if not plan and not whole and len(ways) >= len(those) > 0:
            rooms_in += f", plan {len(ways) // len(those) + 1}"
        steps = [*([] if whole or not rooms_in else [{"do": "rooms", "what": rooms_in}]), *([{"do": "mood", "what": light, "place": usual}] if light else [])]
        said = [] if slot["door"] else [f"Outside, {line[0].lower()}{line[1:]}" for line in self.hang_doors(area, {tuple(slot["tile"]): insides.door(called, outside)})]  # while that area is in front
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
            goal = insides.front(inner, entry["group"])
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
                     *(line for line in said if not line.startswith(CAME))]

    def entry(self, area):
        """Where players should begin in a new area: some steps inside of its way in, or in the middle -> (area, x, y, z, east, north), the last two: which way they look"""
        goal, ground, way = self.shaped, self.ground(area), None
        x, y = (side * TILE / 2 for side in self.land(area).size)
        if goal and goal.way_in and goal.size == self.land(area).size:
            tiles, first = goal.way_in, goal.rooms.get(1) or goal.way_in
            door = next((spot_of(one)[:2] for one in self.drv.check.fields(f"{area}.git", "Door List") if any(math.dist(spot_of(one)[:2], ((a + .5) * TILE, (b + .5) * TILE)) < 7.1 for a, b in tiles)), None)
            to = tuple((sum(v) / len(first) + 0.5) * TILE for v in zip(*first))
            x, y = door or tuple((sum(v) / len(tiles) + 0.5) * TILE for v in zip(*tiles))
            if far := math.dist((x, y), to):
                x, y, way = x + 3 * (to[0] - x) / far, y + 3 * (to[1] - y) / far, math.degrees(math.atan2(x - to[0], to[1] - y)) % 360
        try:
            x, y, high, way = ground.look_out(x, y, way)
        except ValueError:  # nobody can stand there
            high, way = 0.0, way or 0.0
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
        if not plan_only:
            self.lay(area, *self.planned)
        return ["OK, as planned.", *said[1:-1]]

    def furnish(self, area, things):
        return self.place(area, things)[0]

    def furnished(self, area, goal):
        """Furniture into the rooms of a plan, each in the way its words ask for. Ready-made ones have their own. -> [what is told about each]"""
        name, mood, kept, store = self.shown(area), goal.mood or "", self.drv.check.kept, furniture.Store(self.haks(), self.drv.check.kept)
        recipes = interiors.recipes(goal, name)
        self.bared(area, goal, set().union(*(goal.rooms[n] for n in recipes)))
        if not recipes or rooms.EMPTY.search(goal.said.lower().replace("without", "no")):
            return []
        doors = [spot_of(door)[:2] for door in load_gff(kept[f"{area}.git"])[0].get("Door List", [])]
        first = goal.way_in and tuple((sum(v) / len(goal.way_in) + 0.5) * TILE for v in zip(*goal.way_in))
        ground, out = walk.Walk(kept[f"{area}.are"], goal.set, self.haks()), []
        for n, recipe in recipes.items():
            if made := interiors.furnish(ground, goal.rooms[n], doors, goal.kinds[n].said, name, f"{goal.said} {mood}", store, first or None, asks=goal.kinds[n].asks, recipe=recipe):
                self.layouts[area, n] = made
                kept[f"{area}.git"] = interiors.written(kept[f"{area}.git"], [thing.told() for thing in made.new], store)
                left = ", ".join(f"{many} {role}" for role, many, _ in made.missing)
                out.append(f"Room {n} is furnished as {interiors.article(made.kind)}, {made.style}: {interiors.in_words(made.new)}" + (f". NO ROOM was left for {left}" if left else "") + f". Spots: {interiors.spots(made)}")
        return out

    def bared(self, area, land, tiles):
        """These tiles show as little furniture of their own as they can"""
        root = load_gff(self.drv.check.kept[f"{area}.are"])[0]
        if plainer := interiors.bare(land, {(x, y): int(root["Tile_List"][y * land.width + x]["Tile_ID"]) for x, y in tiles}, self.haks()):
            self.lay(area, land, plainer, only=plainer)

    def fitted_out(self, area, words, where="", anew=False):
        """Furniture into a room that is there already, see interiors.wished. where: a room, see room_called. anew: what stands in it goes first, if it has no script, no
        conversation and nothing in it -> [what is told]"""
        area, kept = self.area(area), self.drv.check.kept
        store, goal, name = furniture.Store(self.haks(), kept), self.land(area), self.shown(area)
        recipe, asks, lost = interiors.wished(words, self.blueprints("placeable"))
        if not recipe and not asks:
            raise ValueError(f"No furniture and no kind of room is known in {words!r}. Say it such as \"a kitchen\", \"two bookcases and a desk in the corner\". Names in the palette work, too: find_blueprints. "
                             f"make_thing makes what nobody has. Nothing was changed.")
        n, tiles, near = self.room_called(area, where, recipe, anew)
        there = interiors.standing(kept[f"{area}.git"], walk.Walk(kept[f"{area}.are"], goal.set, self.haks()), store)[0]
        inside = lambda x, y, tiles: (int(x // TILE), int(y // TILE)) in tiles
        out, those = [], [thing for thing in there if not recipe and interiors.near_it(thing, asks)]
        if those and not any(inside(thing.x, thing.y, tiles) for thing in those):  # "two statues beside the throne": in the room where the throne is, whatever number was given
            n, tiles, near = self.room_called(area, f"{those[0].x}, {those[0].y}")
            out += [f"In room {n}, for there is the {those[0].role}"] * bool(where)
        if anew:
            root, kind = load_gff(kept[f"{area}.git"])
            its = lambda one: inside(float(one["X"]), float(one["Y"]), tiles)
            stay = [one for one in root.get("Placeable List", ()) if not (its(one) and interiors.plain(one, store))]
            left = sum(map(its, stay))
            gone = len(root.get("Placeable List", ())) - len(stay)
            out += [f"{gone} thing{' that stood there is' if gone == 1 else 's that stood there are'} gone" +
                    (f", {left} stay{'s' * (left == 1)}: a script, a conversation or something in {'it' if left == 1 else 'them'}" if left else "")] * bool(gone or left)
            root["Placeable List"] = gff.List(stay)
            self.kept(f"{area}.git", root, kind)
            if goal.set.interior and n:
                self.bared(area, goal, tiles)
        doors = [spot_of(door)[:2] for door in load_gff(kept[f"{area}.git"])[0].get("Door List", [])]
        ground = walk.Walk(kept[f"{area}.are"], goal.set, self.haks())
        there, busy = interiors.standing(kept[f"{area}.git"], ground, store)
        made = interiors.furnish(ground, tiles, doors, words, name, "", store, near, asks=asks, recipe=recipe or False, there=there, busy=busy)
        if not made:
            raise ValueError(f"There is too little open floor in room {n} of {name}. Nothing was changed.")
        if not made.new:
            if have := made.had or [thing for thing in there if made.room.cell(thing.x, thing.y) in made.room.high and thing.role in {role for role, *_ in made.missing}]:
                return [f"OK, nothing to do: room {n} of {name} has that already, {', '.join(f'{thing.role} at {thing.x:.1f}, {thing.y:.1f}' for thing in have[:4])}. Nothing was changed; anew=true furnishes it afresh."]
            raise ValueError(f"No room is left in room {n} of {name} for {', '.join(role.partition('=')[0] for role, *_ in made.missing) or words}. anew=true takes away what stands there. Nothing was changed.")
        self.layouts[area, n] = made
        kept[f"{area}.git"] = interiors.written(kept[f"{area}.git"], [thing.told() for thing in made.new], store, made.gone)
        middle = tuple((sum(v) / len(tiles) + 0.5) * TILE for v in zip(*tiles))
        out.insert(0, f"OK, saved: {f'room {n} of ' if n else ''}{name}, middle at x {middle[0]:.0f}, y {middle[1]:.0f}, has {'now' if anew else 'more'}, {made.style}: {interiors.in_words(made.new)}. Spots: {interiors.spots(made)}")
        if made.gone:
            out.append(f"Made way for it: {interiors.in_words(made.gone)}")
        if made.missing:
            out.append(f"NO ROOM was left for {', '.join(f'{many} {role.partition(chr(61))[0]}' for role, many, _ in made.missing)}")
        if lost:
            out.append(f"Not understood: {'; '.join(lost)}. find_blueprints looks in the palette, make_thing makes what nobody has")
        return out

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
        todo, lost, somebody = meant.Sorting(self, area).sort(things)
        for asked, thing in todo:
            try:
                text, _ = self.place_one(area, thing)
                out.append(text)
                good.append(asked)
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
            elif name == "furnish":
                self.fitted_out(given["area"], given["what"], given.get("where", ""), given.get("anew", False))
            else:
                self.place(given["area"], given["things"])


def _english():
    from nwn.types import Gender, GenderedLanguage, Language
    return {GenderedLanguage(Language.ENGLISH, Gender.MALE): ""}
