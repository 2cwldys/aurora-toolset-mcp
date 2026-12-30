"""Terrain: turns map positions into clicks, and reads painted tiles back out of the saved area."""
import configparser
import contextlib
import functools
import inspect
import math
import os
import re
import sys
import threading
import time
from pathlib import Path

from nwn import erf, environ, key, resman

from hakfile import Hak
from module_check import load_gff

TILE = 10.0  # meters
CORNERS = ("topleft", "topright", "bottomright", "bottomleft")  # clockwise
EDGES = ("top", "right", "bottom", "left")  # clockwise too


def in_turn(read, turn=threading.RLock()):
    """A reader of the library nwn goes to a place in its open file, then reads. The page's list reads in a thread of its own, and between the two steps it would move the place: classes.2da came back as
    the table of spells"""
    @functools.wraps(read)
    def alone(self, name):
        with turn:
            return read(self, name)
    return alone


for reader in (key.Reader, erf.Reader):
    if not hasattr(reader.read_file, "__wrapped__"):
        reader.read_file = in_turn(reader.read_file)


# ---- world position <-> screen pixel ----------------------------------
def solve(rows, answer):
    n = len(rows)
    grid = [list(map(float, r)) + [float(a)] for r, a in zip(rows, answer)]
    for col in range(n):
        best = max(range(col, n), key=lambda r: abs(grid[r][col]))
        if abs(grid[best][col]) < 1e-9:
            raise ValueError("Those points don't define a view. Use four corners, no three in a line.")
        grid[col], grid[best] = grid[best], grid[col]
        for r in range(n):
            if r != col:
                f = grid[r][col] / grid[col][col]
                grid[r] = [a - f * b for a, b in zip(grid[r], grid[col])]
    return [grid[i][n] / grid[i][i] for i in range(n)]


class View:
    """Maps ground positions in meters to screen pixels, from four known points (handles perspective)."""
    def __init__(self, world, pixels, size, lens=None):
        """lens: (x, y) of the middle of the view and its focal length, in pixels, when looking straight down."""
        if len(world) != 4 or len(pixels) != 4:
            raise ValueError("Exactly four points are needed")
        rows, answer = [], []
        for (x, y), (u, v) in zip(world, pixels):
            rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
            answer += [u, v]
        self.h, self.size, self.lens = solve(rows, answer), size, lens
        self.scale = math.dist(pixels[0], pixels[1]) / math.dist(world[0], world[1])  # pixels for a meter
        # Turning direction must agree, or two corners were swapped.
        turns = [self._turn(*(pixels[(i + k) % 4] for k in range(3))) for i in range(4)]
        if not (all(t > 0 for t in turns) or all(t < 0 for t in turns)):
            raise ValueError("The four pixels cross over each other. Give the corners in order around the area.")

    @staticmethod
    def _turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])

    def pixel(self, x, y, z=0):
        """z: height of the ground there, in meters. From above, raised ground seems further from the middle."""
        if not (0 <= x <= self.size[0] * TILE and 0 <= y <= self.size[1] * TILE):
            raise ValueError(f"({x}, {y}) m is outside this {self.size[0]}x{self.size[1]} tile area")
        a, b, c, d, e, f, g, h = self.h
        w = g * x + h * y + 1
        u, v = (a * x + b * y + c) / w, (d * x + e * y + f) / w
        if z and self.lens:
            away = self.lens[2] / self.scale  # of the camera, in meters
            u, v = (middle + (at - middle) * away / (away - z) for at, middle in zip((u, v), self.lens))
        return round(u), round(v)


def meters(spot, mode):
    x, y = float(spot["x"]), float(spot["y"])
    if mode == "corner":
        return x * TILE, y * TILE
    if mode == "tile":
        return (x + 0.5) * TILE, (y + 0.5) * TILE
    if mode == "meters":
        return x, y
    raise ValueError("mode must be corner, tile or meters")


# ---- tilesets ---------------------------------------------------------
class Tileset:
    def __init__(self, data):
        conf = configparser.ConfigParser(strict=False, interpolation=None, allow_no_value=True)
        conf.read_string(data.decode("cp1252", "replace"))
        self.tiles, self.groups, self.terrains, self.crossers, self.doors, self.group_tiles = {}, [], [], [], {}, []
        self.edges, self.models, self.icons = {}, {}, {}
        self.group_numbers, self.called = [], {}  # texts of the groups' names in dialog.tlk; {terrain or crosser: its name in the palette}
        self.usual = {key: conf.get("GENERAL", key, fallback="") for key in ("default", "border", "floor")}
        number = conf.get("GENERAL", "DisplayName", fallback="") or ""
        self.title_number, self.own_title = int(number) if number.isdigit() else -1, conf.get("GENERAL", "UnlocalizedName", fallback="") or ""
        self.name = conf.get("GENERAL", "Name", fallback="")
        self.heights = conf.get("GENERAL", "HasHeightTransition", fallback="0") == "1"
        self.step = float(conf.get("GENERAL", "Transition", fallback="5") or 5)  # meters between two height levels
        self.interior = conf.get("GENERAL", "Interior", fallback="0") == "1"
        for section in conf.sections():
            kind, digits = section.rstrip("0123456789"), section[len(section.rstrip("0123456789")):]
            part = conf[section]
            if not digits:
                continue
            if door := re.fullmatch(r"TILE(\d+)DOOR\d+", section):  # meters from the middle of the tile, and degrees
                self.doors.setdefault(int(door[1]), []).append(
                    [float(part.get(k) or 0) for k in ("x", "y", "z", "orientation")] + [int(part.get("type") or 0)])
            if kind == "TERRAIN":
                self.terrains.append(part.get("name", ""))
            elif kind == "CROSSER":
                self.crossers.append(part.get("name", ""))
            elif kind == "GROUP":
                self.groups.append({"name": part.get("name", ""), "rows": int(part.get("rows") or 1),
                                    "columns": int(part.get("columns") or 1)})
                self.group_numbers.append(int(number) if (number := part.get("strref") or "").isdigit() else -1)
                self.group_tiles.append([int(part.get(f"tile{i}") or -1) for i in
                                         range(self.groups[-1]["rows"] * self.groups[-1]["columns"])])
            elif kind == "TILE":
                self.tiles[int(digits)] = [((part.get(c) or "").lower(), int(part.get(c + "height") or 0))
                                           for c in CORNERS]
                self.models[int(digits)] = (part.get("model") or "").lower()
                self.icons[int(digits)] = (part.get("imagemap2d") or "").lower()
                self.edges[int(digits)] = [(part.get(e) or "").lower() for e in EDGES]
        self.own_names = [g["name"] for g in self.groups]
        self.entries = [{"path": ["Groups" if g["rows"] * g["columns"] > 1 else "Features", g["name"]], "group": n, "number": None}
                        for n, g in enumerate(self.groups)]  # tilebook.load gives the palette's own instead

    @functools.cached_property
    def shapes(self):
        """{shape: [(tile, quarter turns)]} of what the terrain brushes can use: every tile that is no part of a feature or group."""
        from land import shape, turned
        out, built = {}, {tile for ids in self.group_tiles for tile in ids}
        for number, corners in self.tiles.items():
            if number not in built:
                for turns in range(4):
                    out.setdefault(shape(turned(corners, turns), turned(self.edges[number], turns)), []).append((number, turns))
        return out


def door_slots(are_data, tileset):
    """Every place in the area where its tiles take a door: position in meters, facing in degrees."""
    root, _ = load_gff(are_data)
    out = []
    for index, tile in enumerate(root["Tile_List"]):
        col, row, turn = index % int(root["Width"]), index // int(root["Width"]), int(tile["Tile_Orientation"]) % 4
        for x, y, z, facing, kind in tileset.doors.get(int(tile["Tile_ID"]), ()):
            for _ in range(turn):  # quarter turns counterclockwise
                x, y = -y, x
            out.append({"x": round((col + 0.5) * TILE + x, 2), "y": round((row + 0.5) * TILE + y, 2),
                        "z": round(z + int(tile.get("Tile_Height", 0)) * tileset.step, 2),
                        "facing": round(facing + 90 * turn) % 360, "tile": [col, row], "generic": kind == 0, "type": kind})
    return out


def buildings(are_data, tileset):
    """The tileset's features and groups that stand complete in the area: name, the tile that was clicked, quarter turns."""
    root, _ = load_gff(are_data)
    width, height = int(root["Width"]), int(root["Height"])
    placed = {(i % width, i // width): (int(t["Tile_ID"]), int(t["Tile_Orientation"]) % 4) for i, t in enumerate(root["Tile_List"])}
    out, taken, there = [], set(), {tile for tile, _ in placed.values()}
    order = sorted(range(len(tileset.groups)), key=lambda g: -len(tileset.group_tiles[g]))  # the largest first
    for group in order:
        info, ids = tileset.groups[group], tileset.group_tiles[group]
        parts = [(i % info["columns"], i // info["columns"], tile) for i, tile in enumerate(ids) if tile >= 0]
        if not parts or not {tile for *_, tile in parts} <= there:  # most of the hundreds that a tileset has
            continue
        for (col, row), here in placed.items():
            for turn in range(4):
                if parts[0][:2] == (0, 0) and here != (parts[0][2], turn):
                    continue
                spots = {(col + dx, row + dy): (tile, turn) for x, y, tile in parts for dx, dy in [turned_by(x, y, turn)]}
                if not taken & set(spots) and all(placed.get(s) == want for s, want in spots.items()):
                    taken |= set(spots)
                    out.append({"name": info["name"], "group": group, "tile": [col, row], "turns": turn, "covers": sorted(spots)})
    return out


def turned_by(x, y, turns):
    """Where a tile of a building comes to lie by quarter turns, seen from the one that was clicked"""
    for _ in range(turns % 4):
        x, y = -y, x
    return x, y


def doors_near(slots, doors):
    """Adds to each slot the tag of the door standing in it."""
    for slot in slots:
        slot["door"] = next((str(d["Tag"]) for d in doors if math.dist((slot["x"], slot["y"]), (d["X"], d["Y"])) < 1.5), None)
    return slots


@functools.cache
def game_files():
    loose_sign()  # from now on it is known when one of the single files changes
    return resman.create()


LOOSE = ("PORTRAITS", "PORTRAITSINSTALL", "DEVELOPMENT", "OVERRIDE", "OVERRIDELOCINSTALL", "AMBIENT", "AMBIENTINSTALL", "MUSIC", "MUSICINSTALL")  # in the order of resman.create, before the archives of the game
loose = {"seen": -9.0, "sign": ()}


def loose_folders():
    """The folders in which the user can lay single files, and which the game reads before its own archives"""
    with contextlib.suppress(OSError):  # who only has the game and never started it has no folder of their own
        return [Path(environ.resolve_alias(environ.Alias[one])) for one in LOOSE]
    return []


def loose_sign():
    """Another one as soon as somebody lays a file into one of these folders, changes one or takes one away. Then the list of the game's files is read anew, for it is made only once.
    Looked at once in two seconds at most: there can be thousands of files"""
    if time.monotonic() - loose["seen"] < 2:
        return loose["sign"]
    now = []
    for folder in loose_folders():
        with contextlib.suppress(OSError), os.scandir(folder) as there:
            files = [one.stat() for one in there if one.is_file()]
            now.append((str(folder), len(files), sum(one.st_size for one in files), sum(one.st_mtime_ns for one in files)))
    now = tuple(now)
    if now != loose["sign"] and loose["seen"] > 0:
        for cached in (game_files, game_sign):
            getattr(cached, "cache_clear", lambda: None)()  # a test puts a game of its own in their place
    loose.update(seen=time.monotonic(), sign=now)
    return now


def game_file(name, haks=()):
    """Find a resource in the module's haks (first one wins), then the base game."""
    return found_file(name, haks)[0]


@functools.cache
def is_wet(models):
    """Whether one of these tiles shows water: its model names a texture of it"""
    for name in models:
        try:
            if re.search(rb"[a-z0-9_]*water[a-z0-9_]*", game_file(f"{name}.mdl").lower()):
                return True
        except ValueError:  # it lies in a hak, or nowhere
            continue
    return False


def wet(tileset):
    """{the grounds that are water, whatever they are called}: in the game's sewers that is the "pit", and under its ships all is sea, called by the coast that one sees from there"""
    own = {name.lower() for name in tileset.terrains}
    deep = own if str(getattr(tileset, "file", "")).lower() == "tss13" else {name for name in own if re.search("pit|chas", name)}
    whole = {name: tuple(sorted(tileset.models[n] for n, corners in tileset.tiles.items() if all(corner == name for corner, _ in corners) and tileset.models.get(n)))[:2] for name in deep}
    return {name for name in own if "water" in name} | {name for name, models in whole.items() if models and is_wet(models)}


over = {}  # {file: bytes} that counts more than any hak while a wish is only shown, see rehearsal.py


def found_file(name, haks=()):
    """-> (its contents, where it is from)"""
    if name in over:
        return over[name], "what is only shown so far"
    for hak in haks:
        archive = Hak(Path(environ.resolve_alias(environ.Alias.HAK)) / f"{hak}.hak")
        if name in archive:
            return archive[name], f"the hak {hak}"
    try:
        base = game_files()
    except OSError as err:
        raise ValueError(f"{name} isn't in the module's haks, and the game's own files weren't found: {err}") from None
    if name not in base:
        raise ValueError(f"{name} wasn't found in the module's haks or the base game")
    try:
        return base[name], "the base game"
    except OSError as err:  # somebody took it out of the override folder a moment ago: the list of the files is made only once
        getattr(game_files, "cache_clear", lambda: None)()
        raise ValueError(f"{name} was among the game's files a moment ago and can't be read any more: {err.strerror or err}") from None


@functools.cache
def game_sign(name):
    """Where a file of the game may lie, and how large and how old each of these is: what it goes by, for whoever wants to know whether it is still the same. To open all of the game for that takes a quarter of a second.
    The places are those of resman.create"""
    homes = [folder / name for folder in loose_folders()]
    install = environ.get_install_directory() / "data"
    there = [*homes, environ.get_install_language_directory() / "data" / "nwn_base_loc.key", install / "nwn_retail.key", install / "nwn_base.key"]
    return tuple((str(path), now.st_size, now.st_mtime_ns) for path in there if path.is_file() and (now := path.stat()))


def sign_of(name, haks=()):
    """What found_file(name, haks) goes by, without reading it: as long as this is the same, so is that"""
    if name in over:
        return over[name],
    for hak in haks:
        archive = Hak(Path(environ.resolve_alias(environ.Alias.HAK)) / f"{hak}.hak")
        if name in archive:
            now = Path(archive.path).stat()
            return archive.path, now.st_size, now.st_mtime_ns
    return game_sign(name) if hasattr(game_files, "cache_info") else (found_file(name)[0],)  # else it is a game that a test made up


MOST = 6000  # so many answers of one function are kept
answered = []  # what each function under while_same has made: {what it was asked: [(what that goes by, its answer)]}


def while_same(*endings, of=None):
    """For a function of (the name of a model or a picture, ..., haks) that reads nothing but the files of it that end so, ".mdl": its answer stays as long as these are the same files, also when a hak
    was written or another one came along. of: a function of (name, haks) under while_same itself, if the work goes by nothing but its answer. Whoever made a barrel had one file more in their hak, and
    for it all tiles of the area were read again. functools.lru_cache goes above it: that one is quick, and is emptied when a hak changes"""
    def around(work):
        asks, made = inspect.signature(work), {}
        answered.append(made)

        @functools.wraps(work)
        def once(*given, **more):
            if not of and work.__globals__.get("found_file") is not found_file:  # a test gives it files of its own, and may change them without a sign
                return work(*given, **more)
            said = asks.bind(*given, **more)
            said.apply_defaults()
            told = dict(said.arguments)
            haks, name = told.pop("haks"), next(iter(told.values()))
            try:
                now = getattr(sys.modules.get(of.__module__), of.__name__, of)(name, haks) if of else tuple(lies_in(f"{name}{ending}", haks) for ending in endings)
            except (ValueError, OSError):  # no game on this computer
                return work(*given, **more)
            for before, answer in made.get(tuple(told.values()), ()):
                if before is now or not of and before == now:
                    return answer
            answer = work(*given, **more)
            made[tuple(told.values())] = [(now, answer), *made.pop(tuple(told.values()), ())][:2]  # two: with a hak and without it
            if len(made) > MOST:
                made.pop(next(iter(made)), None)
            return answer
        return once
    return around


def lies_in(name, haks):
    """The same as sign_of for whoever asks of thousands of files: it doesn't look for one of the game's in each folder where it may lie, but goes by all of these folders together. None: it is nowhere"""
    if name in over:
        return over[name]
    for hak in haks:
        archive = Hak(Path(environ.resolve_alias(environ.Alias.HAK)) / f"{hak}.hak")
        if name in archive:
            now = os.stat(archive.path)
            return archive.path, now.st_size, now.st_mtime_ns, now.st_ino  # one that was written twice within a tick of the clock is another file all the same
    if hasattr(game_files, "cache_info"):
        return str(environ.get_install_directory()), loose_sign()
    return game_files()[name] if name in game_files() else None  # a game that a test made up


def read_corners(are_data, tileset):
    """-> (width, height, {(x, y): (terrain, height)}, mismatched corners). (0, 0) is the southwest corner."""
    root, _ = load_gff(are_data)
    width, height = int(root["Width"]), int(root["Height"])
    seen, clashes = {}, set()
    for index, tile in enumerate(root["Tile_List"]):
        col, row = index % width, index // width
        corners = tileset.tiles.get(int(tile["Tile_ID"]))
        if corners is None:
            continue
        turn, lift = int(tile["Tile_Orientation"]) % 4, int(tile.get("Tile_Height", 0))
        # Each orientation step turns the tile a quarter counterclockwise.
        corners = corners[turn:] + corners[:turn]
        for (dx, dy), (name, high) in zip(((0, 1), (1, 1), (1, 0), (0, 0)), corners):
            spot, value = (col + dx, row + dy), (name, high + lift)
            if seen.setdefault(spot, value) != value:
                clashes.add(spot)
    return width, height, seen, sorted(clashes)
