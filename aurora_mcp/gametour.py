"""A walk through a module in the real game: what was made is looked at where players see it, and what stands there is counted. The game starts with a copy of the module in a folder of its own, without sound, in a small
window. The script au_tour leads the player from stop to stop and writes what it finds into a database of the game. Here that file is read, the window is photographed at each stop, and the game that was started is closed.
Nothing of the user's is changed: not their module, not their characters, not their settings. Engine.

    planned(files, haks)            -> [Stop]: the best places to look from, a merchant and somebody to talk to
    walks(files, haks, stops, ...)  -> Walk: the rows that the script wrote, the pictures, and why it ended early if it did
    told(walk, stops, files)        -> lines about what is there, and what isn't
    sheet(walk, stops, files)       -> all its pictures on one"""
import contextlib
import math
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import find_game  # noqa: F401  before nwn.environ
import hakbox
import modfile
import module_check
import owntext
import palette
import progress
import realgame
import scenes
import tilebook
import viewpoint
import walk
from creatures import text
from nwn import environ, gff
from PIL import Image, ImageDraw, ImageFont

SCRIPT, KEEPS, EVENT = "au_tour", "AU_TOUR_NEXT", "Mod_OnClientEntr"
module_check.CHAINS.append({SCRIPT: KEEPS})
HERE = Path(__file__).resolve().parent
NAME = "au_tour"  # of the copy, its database and its table
AREAS, LOOKS, MOST = 3, 2, 12  # so many areas, looks at something in each of them after one at all of it, and stops in all
BEGINS, EACH = 180, 45  # seconds until the player has to be there, and that a stop may take. A long way there is a loading picture
SETTLES = 1.2  # seconds after a row until the picture is taken: the row comes before what it tells of is drawn
BEHIND, NEAR = 2.0, 0.7  # meters: of the camera behind the player, and how near to its line somebody hides what it looks at
FACES = {"creature": 2.5, "placeable": 3.5, "door": 4.0}  # meters between each and the player. The camera is a little farther away
WIDE = {"far": 14.0, "down": 58.0}  # of the camera, for a look at all of it
HEROES = ("fighter.bic", "ranger.bic", "cleric.bic")  # of those that come with the game
COUNTED = {"creature": "Creature List", "placeable": "Placeable List", "door": "Door List", "item": "List", "store": "StoreList"}
QUIET = """[graphics.window]
mode = "windowed"
[graphics.window.windowed]
width = 1280
height = 720
borderless = false
[graphics.window.windowed.position]
mode = "centered"
[graphics.movies]
enabled = false
[graphics.movies.intro]
enabled = false
[graphics.intro.splash]
enabled = false
[graphics.framelimiter]
enabled = true
[graphics.framelimiter.foreground]
target-fps = 30
[graphics.framelimiter.background]
target-fps = 30
[sound.effects]
volume = 0.0
[sound.music]
volume = 0.0
[sound.streams]
volume = 0.0
[sound.voices]
volume = 0.0
[game.auto-pause.on-focus-loss]
enabled = false
"""  # written into the folder of the walk, never into the user's own


class Stop(NamedTuple):
    area: str
    x: float
    y: float
    z: float
    way: float  # as a facing of the game: degrees counterclockwise from the east
    far: float = BEHIND  # of the camera behind the player, who can't be seen
    down: float = 78.0  # 0 looks straight down, 89 straight ahead
    seconds: float = 2.0  # until the row is written
    act: str = "look"
    tag: str = ""  # whom it is about
    hour: str = ""
    called: str = ""  # only for what is told

    def text(self):
        return "|".join([self.area, *(f"{value:.2f}" for value in self[1:8]), self.act, self.tag, self.hour])


class Walk(NamedTuple):
    rows: list  # [{"stop", "what", "area", "there", "name", ...}], as au_tour writes them
    pictures: dict  # {the number of a stop: a picture}
    why: str  # why it ended early, or ""
    seconds: float


def in_the_way(others, x, y, a, b, behind=BEHIND):
    """How many of the others [(x, y)] stand between the camera, that many meters behind the player at a, b, and what is looked at at x, y. Who stands right at it belongs to it"""
    long = math.dist((x, y), (a, b)) or 1
    along, count = ((a - x) / long, (b - y) / long), 0
    for one, two in others:
        away = (one - x) * along[0] + (two - y) * along[1]
        count += NEAR < away < long + behind + NEAR and abs((one - x) * along[1] - (two - y) * along[0]) < NEAR
    return count


def before(ground, x, y, facing=None, far=5.0, others=()):
    """The best place to look at something from -> (x, y, height, the facing of who looks). facing: where it looks to itself, for a face is seen from the front. others: where people stand, who would be in the picture"""
    spots = []
    for step in (0, 1, -1, 2, -2, 3):
        for turn in range(0, 360, 15):
            a, b = x + (far + step) * math.cos(math.radians(turn)), y + (far + step) * math.sin(math.radians(turn))
            if far + step >= 1.5 and ground.up(a, b, free=True) is not None:
                way, reach = turn + 90, max(1, round(far + step) - 1)  # to it, as walk counts: degrees counterclockwise from north
                aside = abs((turn - facing + 180) % 360 - 180) if facing is not None else 0
                spots.append((6 * (ground.open_for(a, b, way, reach) - reach) + 5 * min(3, ground.open_for(a, b, way + 180, 4)) - 3 * abs(step) - aside / 6 - 12 * in_the_way(others, x, y, a, b), a, b, way))
    if not spots:
        a, b, z, way = ground.look_out(x, y)
        return a, b, z, (way + 90) % 360
    _, a, b, way = max(spots)
    return round(a, 2), round(b, 2), round(ground.up(a, b, free=True), 2), (way + 90) % 360


def newest(files, before):
    """The areas in which most has changed since the user's own module, for these are what somebody wants to see. before: its files, {} if there is none"""
    def new(area):
        was, now = (module_check.load_gff(those[f"{area}.git"])[0] if f"{area}.git" in those else {} for those in (before, files))
        return sum(abs(len(now.get(word, ())) - len(was.get(word, ()))) for word in COUNTED.values())
    return sorted((name[:-4] for name in files if name.endswith(".git") and before and (before.get(name) != files[name] or before.get(f"{name[:-4]}.are") != files.get(f"{name[:-4]}.are"))), key=lambda area: (-new(area), area))[:AREAS]


def planned(files, haks=(), areas=()):
    """files: {name: bytes} of the module. areas: the files of those that matter, else where the module begins, and then where most people are"""
    info = module_check.load_gff(files["module.ifo"])[0]
    gits = {name[:-4]: module_check.load_gff(data)[0] for name, data in files.items() if name.endswith(".git") and f"{name[:-4]}.are" in files}
    begin = str(info.get("Mod_Entry_Area", "")).lower()
    order = [one.lower() for one in areas if one.lower() in gits] or sorted(gits, key=lambda one: (one != begin, -len(gits[one].get("Creature List", ())), one))[:AREAS]
    looks, talk, shop = [], None, None
    for area in order:
        git = gits[area]
        ground = walk.Walk(files[f"{area}.are"], tilebook.read(str(module_check.load_gff(files[f"{area}.are"])[0]["Tileset"])), haks, files[f"{area}.git"])
        there = [(kind, entry, *(float(entry.get(f"{axis}Position", entry.get(axis, 0))) for axis in "XY")) for kind, entry in scenes.placed(git)]
        tags = [str(entry.get("Tag", "")) for _, entry, *_ in there]
        people = [(x, y) for kind, _, x, y in there if kind == "creature"]

        def stop(kind, entry, x, y, **more):
            facing = math.degrees(math.atan2(float(entry["YOrientation"]), float(entry["XOrientation"]))) if kind == "creature" and "XOrientation" in entry else None
            tag = str(entry.get("Tag", ""))
            return Stop(area, *before(ground, x, y, facing, FACES[kind], people), tag=tag if tags.count(tag) == 1 and not (kind == "placeable" and entry.get("Static")) else "", called=scenes.palette_name(entry), **more)
        spots = viewpoint.tour(git)[1] or [there[0][2:]] * bool(there)
        middle = spots[-1] if spots else (ground.width * 5, ground.height * 5)
        looks.append(Stop(area, *before(ground, *middle), **WIDE, called="All of it"))
        for spot in spots[-LOOKS:]:
            looks.append(stop(*min(there, key=lambda one: math.dist(one[2:], spot))))
        if not talk:
            talk = next((stop(*one, act="talk", seconds=3.0) for one, tag in zip(there, tags) if one[0] == "creature" and str(one[1].get("Conversation", "")) and tags.count(tag) == 1), None)
        if not shop and (store := next((one for one in git.get("StoreList", ()) if str(one.get("Tag", ""))), None)):
            x, y = float(store["XPosition"]), float(store["YPosition"])
            shop = Stop(area, *before(ground, x, y, others=people), seconds=3.0, act="shop", tag=str(store["Tag"]), called=scenes.palette_name(store))
    last = [one for one in (shop, talk) if one]  # the talk is the very last one, for a jump doesn't end every talk
    return looks[:MOST - len(last)] + last


def with_stops(files, stops):
    """The copy that is walked through: the module with the script in front of what it does when somebody enters"""
    root, kind = module_check.load_gff(files["module.ifo"])
    module_check.in_front(root, EVENT, SCRIPT)
    module_check.with_variables(root, {f"AU_TOUR_{n}": one.text() for n, one in enumerate(stops, 1)})
    root["Mod_Name"], root["Mod_Tag"] = text(NAME), gff.CExoString(NAME)
    return {**files, "module.ifo": module_check.packed(root, kind), **{f"{SCRIPT}{end}": (HERE / "scripts" / f"{SCRIPT}{end}").read_bytes() for end in (".nss", ".ncs")}}


def linked(source, target):
    """The same file at another place, without a second copy of it on the disk where that is possible. The game only reads it"""
    try:
        os.link(source, target)
    except OSError:
        shutil.copyfile(source, target)


def made_ready(home, files, haks, hero=None):
    """The folder in which the game plays: the module, what it needs, one of the heroes that come with the game, and quiet settings"""
    shutil.rmtree(home, ignore_errors=True)  # of a walk that was torn off with the whole program
    for name in ("modules", "hak", "tlk", "localvault", "database"):
        (home / name).mkdir(parents=True)
    modfile.write(home / "modules" / f"{NAME}.mod", files)
    for hak in haks:
        linked(hakbox.hak_path(hak), home / "hak" / f"{hak}.hak")
    if (tlk := str(module_check.load_gff(files["module.ifo"])[0].get("Mod_CustomTlk", "")).strip()) and (path := owntext.path_of(tlk)).is_file():
        linked(path, home / "tlk" / path.name)
    if hero := hero or next((path for name in HEROES if (path := Path(environ.get_install_directory()) / "data" / "lcv" / name).is_file()), None):
        shutil.copyfile(hero, home / "localvault" / "au_tour.bic")
    (home / "settings.tml").write_text(QUIET, "utf-8")


def rows_of(home, after=0):
    """What au_tour has written since. The game has the file open, too, and may keep it for itself: then a copy of it is read, with what lies beside it and isn't in it yet"""
    for path in sorted((home / "database").glob(f"{NAME}*")):
        if not path.name.endswith(("-wal", "-shm", "-journal")):
            with contextlib.suppress(sqlite3.Error, OSError):
                return read_rows(path, after)
            with contextlib.suppress(sqlite3.Error, OSError), tempfile.TemporaryDirectory() as apart:
                for one in path.parent.glob(f"{path.name}*"):
                    if not one.name.endswith("-shm"):
                        shutil.copyfile(one, Path(apart) / one.name)
                return read_rows(Path(apart) / path.name, after, "rw")
    return []


def read_rows(path, after, how="ro"):
    with contextlib.closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode={how}", uri=True, timeout=0.5)) as base:
        base.row_factory = sqlite3.Row
        return [dict(row) for row in base.execute("select * from seen where id > ? order by id", (after,))]


class Window:
    """The window of the game that was started: it is photographed, and closed at the end"""
    def __init__(self, process):
        self.process, self.camera = process, None

    def found(self):
        """Its largest window, or None"""
        if sys.platform != "win32":
            return None
        import win32gui
        import win32process
        mine = []

        def look(hwnd, _):
            if win32gui.IsWindowVisible(hwnd) and win32process.GetWindowThreadProcessId(hwnd)[1] == self.process.pid:
                left, top, right, bottom = win32gui.GetWindowRect(hwnd)
                mine.append(((right - left) * (bottom - top), hwnd))
        win32gui.EnumWindows(look, None)
        return max(mine)[1] if mine else None

    def picture(self):
        if not (hwnd := self.found()):
            return None
        try:
            from capture import Camera
            self.camera = self.camera or Camera()
            return self.camera.picture(hwnd)[0].convert("RGB")
        except (RuntimeError, OSError, ImportError):
            return None

    def closes(self, patience=8):
        """As with the cross at its corner. If it only asks something then, it is ended: it is a game of ours, and nothing in it is worth being kept"""
        if self.process.poll() is None and (hwnd := self.found()):
            import win32con
            import win32gui
            with contextlib.suppress(win32gui.error):
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            with contextlib.suppress(subprocess.TimeoutExpired):
                self.process.wait(patience)
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait(30)


def walks(files, haks, stops, folder, begins=BEGINS, each=EACH, stopped=lambda: False):
    """Starts the game and walks. folder: a new one for all that the game writes, away again afterwards"""
    began, home = time.monotonic(), Path(folder)
    made_ready(home, with_stops(files, stops), haks)
    call = realgame.command(NAME, "play", home)
    rows, pictures, why = [], {}, ""
    progress.say("The game starts")
    process = subprocess.Popen(call, cwd=Path(call[0]).parent if Path(call[0]).is_file() else None, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=realgame.APART)
    window = Window(process)
    try:
        until = time.monotonic() + begins
        while not any(row["what"] == "over" for row in rows):
            for row in rows_of(home, rows[-1]["id"] if rows else 0):
                rows.append(row)
                until = time.monotonic() + each
                if row["what"] == "seen":
                    time.sleep(SETTLES)
                    if image := window.picture():
                        pictures[row["stop"]] = image
                    progress.say(f"Stop {row['stop']} of {len(stops)}")
            if process.poll() is not None:
                why = "The game ended by itself"
            elif stopped():
                why = "It was stopped"
            elif time.monotonic() > until:
                why = f"Nobody came into the module within {begins:g} seconds" if not rows else f"After stop {rows[-1]['stop']} nothing happened any more"
            if why:
                rows += rows_of(home, rows[-1]["id"] if rows else 0)
                break
            time.sleep(0.15)
    finally:
        window.closes()
        gone = time.monotonic() + 20
        while home.exists() and time.monotonic() < gone:  # the game lets go of its files a moment later
            shutil.rmtree(home, ignore_errors=True)
            time.sleep(0.2)
    return Walk(rows, pictures, "" if any(row["what"] == "over" for row in rows) else why, time.monotonic() - began)


def titles(files):
    """{an area: the name that people know}. With its file behind it if two have the same one, and only its file if it has none"""
    out = {name[:-4]: palette.spoken(module_check.load_gff(data)[0].get("Name")) or name[:-4] for name, data in files.items() if name.endswith(".are")}
    many = Counter(out.values())
    return {area: title if many[title] == 1 else f"{title} ({area})" for area, title in out.items()}


def counted(git):
    """How many of each kind a script of the game can find in an area. What is static is only a picture to it"""
    return {kind: sum(not (kind == "placeable" and entry.get("Static")) for entry in git.get(word, ())) for kind, word in COUNTED.items()}


def sheet(done, stops, files, wide=560):
    """The pictures side by side, each with its number and what it is about"""
    names = titles(files)
    rows, across = [], 1 if len(done.pictures) == 1 else 2 if len(done.pictures) < 7 else 3
    for n, image in sorted(done.pictures.items()):
        page = Image.new("RGB", (wide, round(wide * image.height / image.width) + 24), "#14161c")
        page.paste(image.resize((wide, page.height - 24), Image.LANCZOS), (0, 24))
        ImageDraw.Draw(page).text((6, 4), f"{n}  {stops[n - 1].called or stops[n - 1].tag}, {names.get(stops[n - 1].area, stops[n - 1].area)}", "#e8dcc0", ImageFont.load_default(14))
        rows.append(page)
    high = max(page.height for page in rows)
    whole = Image.new("RGB", (across * wide + 8 * (across - 1), -(-len(rows) // across) * (high + 8) - 8), "#000000")
    for n, page in enumerate(rows):
        whole.paste(page, (n % across * (wide + 8), n // across * (high + 8)))
    return whole


def dark(image):
    """Whether nothing can be seen on it"""
    small = image.convert("L").resize((64, 36))
    low, high = small.getextrema()
    return high - low < 12


def told(done, stops, files):
    """-> (lines, whether all of it was right)"""
    first = next((row for row in done.rows if row["what"] == "began"), None)
    lines, wrong = [], [f"{done.why}."] if done.why else []
    if first:
        lines.append(f"Version {first['words'].rpartition(' ')[2]} of the game loaded the module and let a player in.")
    many, names = lambda one, n: f"{n} {one}{'s' * (n != 1)}", titles(files)
    for row in done.rows:
        area = row["area"] if row["what"] != "seen" else stops[row["stop"] - 1].area
        place = names.get(area, area)
        if row["what"] == "area":
            has = {kind: int(n) for kind, n in re.findall(r"(\w+) (\d+)", row["words"])}
            should = counted(module_check.load_gff(files[f"{row['area']}.git"])[0]) if f"{row['area']}.git" in files else {}
            fewer = [f"{many(kind, n)}, but only {has.get(kind, 0)} there" for kind, n in should.items() if has.get(kind, 0) < n]
            still = sum(bool(entry.get("Static")) for entry in module_check.load_gff(files[f"{row['area']}.git"])[0].get("Placeable List", ())) if should else 0
            here = [many(kind, n) for kind, n in should.items() if n] + [f"{many('thing', still)} that only stand{'s' * (still == 1)} there"] * bool(still)
            (wrong if fewer else lines).append(f"{place}: " + (f"the module has {'; '.join(fewer)}." if fewer else f"all is there: {', '.join(here) or 'nothing stands in it'}."))
        elif row["what"] == "never":
            wrong.append(f"{row['words']}: the player never came there.")
        elif row["what"] == "seen":
            stop = stops[row["stop"] - 1]
            who = stop.called or stop.tag or "the place"
            if stop.tag and not row["there"]:
                wrong.append(f"Stop {row['stop']}, {place}: {who} isn't there.")
            elif stop.act == "talk" and not row["talks"]:
                wrong.append(f"Stop {row['stop']}, {place}: {who} doesn't talk.")
            else:
                lines.append(f"Stop {row['stop']}, {place}: {who}" + {"talk": " talks to the player", "shop": " opens the shop"}.get(stop.act, "") + ".")
            if row["stop"] in done.pictures and dark(done.pictures[row["stop"]]):
                wrong.append(f"Stop {row['stop']}: nothing can be seen on its picture.")
    return [*lines, *(f"WRONG: {one}" for one in wrong)], bool(first) and not wrong
