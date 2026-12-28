"""Mobile mode: the user is away from the PC and looks at their phone. After each save that changed something there is one small picture of it, and a preview also becomes a page that holds only
pictures: a finger turns the thing, by day and by night, its movements play, and one walks through an area. A hidden page of the browser takes them all, and nothing opens on the PC.
Whoever serves the agent sends them on: nothing here goes to the internet."""
import contextlib
import functools
import hashlib
import io
import itertools
import json
import math
import queue
import re
import textwrap
import threading
import time
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

import allowed
import browser
import changes
import flags
import phonetags
import scenes
import stage
import switcher
import tryout
import turns
from module_check import load_gff

PAGE = Path(__file__).resolve().parents[1] / "previewer" / "phone" / "index.html"
READING = PAGE.parents[1] / "page" / "reading.js"  # draws what is read, here as there
COLORED = READING.with_name("colored.js")  # text in color, the same
OWN_WINDOW = READING.with_name("ownwindow.js")  # a window of the module's own, the same
ASKED = READING.with_name("asked.js")  # what was asked for with its ticks, the same
TITLE = "Aurora preview"
WAIT = 2  # seconds that the answer to a save waits for its picture. A later one comes with the next answer
ALBUM = 60  # seconds for all sheets of a preview
PREVIEWS, BUILT, MOST = 3, 6, 5 * 2**20  # what the page holds: previews, pictures of what was built, bytes. All of it goes over mobile data
OLDER = 4  # earlier steps of a wish whose tags can still be read
KEPT = 30  # pictures that stay in the folder, for one may just be on its way
LISTED, SMALLS, CELL, ACROSS, DOWN = 600, 300, (120, 80), 10, 10  # the list of all there is: rows, small pictures, dots of one, and how many a sheet of them has
LARGE, SIDE = switcher.SMALL, 5  # the same larger, for a tap on a row: fewer on a sheet, for only that one is loaded then
TEXTS, SCRIPT = 600_000, 12_000  # characters of all that can be read there, and of one script. They lie in a file of their own that is loaded with the first tap
WIDTH = 720  # dots of a plan of places: so its words can be read on a phone
DOORWAY = 2.0  # of a walk: so many meters it still looks into the room
BEFORE, SEEN = (2.6, 5.0), 30  # of a walk: so many meters before what it goes to it stops, and from so far it looks there
STEP, STEPS, ROUND = 1.6, 20, 7  # of a walk: meters between two pictures, how many at most, and those of a look around at its end
SHAPES = {"utc": "creature", "utp": "placeable", "uti": "item"}  # blueprints that one can look at
NAME = re.compile(r"[a-z_]\w{0,20}", re.A)
CLIPS, HEARD = 12, 6  # sounds on that page, and seconds of one. Each is a file that loads when somebody plays it
LINES, LINE = 40, 20  # the same for what is said in conversations
SILENT = "The user can't hear anything on the phone. Tell them what it is called and like, and that they hear it at their PC, or on the page if it is their own or free."
SAYS = f"""Mobile mode, until they are back. No page opens on the PC.
- An answer has a line "PHONE: file | words"? Send that file at once: SendUserFile with status proactive, display render, and those words. No such tool? Write the file and the words.
- preview also names the files of a page for the phone. Put them up as ONE private artifact with publish_files, each "as" its bare name, and send its address. After that update the same one: its slug and
  base_version, shared by nobody. In a new talk list_artifacts finds it by its title, {TITLE!r}. No such tool? The picture is enough.
- Write one or two short sentences. Ask one short question at a time that yes or no answers, and go on with all that doesn't need the answer. Small things you decide yourself, and tell it.
- "#3" is a number on that page (they tap "Numbers" to see them): say "tag 3" to the tools. They say it as the page does, "the conversation Ann (mill.dlg)" or "preview 47"? preview(what=these words) shows it.
- The user can also set tags on that page. New page: after you have published it, declare_capabilities with {{"db": {{"rules": [{{"path": "", "read": "owner", "write": "owner"}}]}}}}; updates keep that. An older page
  without it: declare first, then publish. Before you act on a message, db_list(its slug, "tags") and look_at_tags(from_phone=all that it says). Is "Phone tags ...", "Phone wishes ..." or "Phone leaves out ..." in a message? Hand that over the same way.
- What they want to see comes with their tags. Show it, and make nothing because of it. What they crossed out there comes the same way: leave it out.
- They are back: mobile_mode(false)."""


def with_voices(parts, files):
    """Parts of a page that is read, with the files that the phone has of what is said in them: {the name of a sound: its file}. Those of the page on the PC aren't there"""
    return [{key: with_voices(value, files) if key == "below" else files[one["sound"]] if key == "hear" else value for key, value in one.items() if key != "hear" or one.get("sound") in files} for one in parts]


def as_script(*files):
    """What modules of the page do, as one script: the phone's page is a single file, so nothing is imported there"""
    return re.sub(r"(?m)^import .*\n", "", "\n".join(file.read_text("utf-8") for file in files)).replace("export ", "")


def whole(data="{data}"):
    """The page with all that it needs to draw"""
    code = "const { ticks } = (() => {\n" + ASKED.read_text("utf-8").replace("export ", "") + "\nreturn { ticks };\n})();"
    return PAGE.read_text("utf-8").replace("/*asked.js*/", code).replace("{data}", data)


def way_through(walker, begin=None, stops=()):
    """[[x, y, height, degrees counterclockwise from north]] of a walk past all that is worth seeing, and a look around at its end. walker: walk.Walk, begin: (x, y), else the edge or a door. stops: [(x, y)],
    see viewpoint.tour; without any it goes to the far end of the area. [] if nobody can walk there"""
    wide, high = walker.width * 10, walker.height * 10
    grid = max(1.0, math.sqrt(wide * high / 2500))  # so many steps at most: each has to be looked up
    known = functools.cache(lambda x, y: walker.free(x, y, 0.4) and walker.up(x, y, free=True) is not None)
    begin = walker.nearest(*(begin or (wide / 2, 2)), reach=40)
    if not begin:
        return []
    spot = lambda cell: (begin[0] + cell[0] * grid, begin[1] + cell[1] * grid)

    def reached(first):
        """{each cell one can walk to: the one before it}, the nearest first"""
        came, line = {first: None}, deque([first])
        while line:
            cell = line.popleft()
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                there = cell[0] + a, cell[1] + b
                (x, y), (p, q) = spot(cell), spot(there)
                if there not in came and all(known(round(x + (p - x) * part, 2), round(y + (q - y) * part, 2)) for part in ((0.5, 1) if grid < 2 else (0.25, 0.5, 0.75, 1))):
                    came[there] = cell
                    line.append(there)
        return came

    def to(came, cell):
        out = []
        while cell is not None:
            out.append(spot(cell))
            cell = came[cell]
        return out[::-1]
    came, path, seen = reached((0, 0)), [begin], []  # seen: [(the length of the path up to a stop, what is seen there)]
    here = (0, 0)
    for stop in stops:
        near = [cell for cell in came if math.dist(spot(cell), stop) < BEFORE[1]]
        good = [cell for cell in near if math.dist(spot(cell), stop) >= BEFORE[0]] or near
        if not good:
            continue  # it stands where nobody can go
        here = min(good, key=lambda cell: (abs(math.dist(spot(cell), stop) - sum(BEFORE) / 2) > 1, math.dist(spot(cell), spot(here)), cell))
        path += to(came, here)[1:]
        seen.append((len(path) - 1, stop))
        came = reached(here)
    if not seen:
        round_it = lambda x, y, far: all(known(round(x + far * a, 2), round(y + far * b, 2)) for a, b in ((1, 0), (0.7, 0.7), (0, 1), (-0.7, 0.7), (-1, 0), (-0.7, -0.7), (0, -1), (0.7, -0.7)))
        roomy = next((some for far in (2, 1) if (some := [cell for cell in came if round_it(*spot(cell), far)])), [*came])  # not into a corner between barrels: there one only sees the wall
        path = to(came, max(roomy, key=lambda one: (math.dist((0, 0), one), one)))
    smooth = [path[0], *((sum(p[0] for p in path[n - 1:n + 2]) / 3, sum(p[1] for p in path[n - 1:n + 2]) / 3) for n in range(1, len(path) - 1)), path[-1]][:max(1, len(path))]
    path = [new if known(round(new[0], 2), round(new[1], 2)) else old for new, old in zip(smooth, path)]
    ends = list(itertools.accumulate((math.dist(a, b) for a, b in zip(path, path[1:])), initial=0.0))
    seen = [(ends[n], stop) for n, stop in seen]
    many = min(STEPS, int(ends[-1] / STEP) + 1)
    out = []

    def at(far):
        n = next((n for n in range(1, len(ends)) if ends[n] >= far), len(ends) - 1)
        if not n:
            return path[0]
        part = min(1, (far - ends[n - 1]) / ((ends[n] - ends[n - 1]) or 1))
        return tuple(a + (b - a) * part for a, b in zip(path[n - 1], path[n]))

    def clear(a, b, free=known):
        parts = int(math.dist(a, b) / 0.5) + 1
        return all(free(round(a[0] + (b[0] - a[0]) * n / parts, 2), round(a[1] + (b[1] - a[1]) * n / parts, 2)) for n in range(1, parts))
    ground = lambda x, y: walker.up(x, y, free=True) is not None  # over a table one sees, through a wall one doesn't
    for n in range(many):
        far = ends[-1] * n / max(1, many - 1)
        here = at(far)
        goal = next((stop for end, stop in seen if end >= far - 0.01 and math.dist(here, stop) >= BEFORE[0] - 0.4), None)
        if far <= DOORWAY and seen and math.dist(here, seen[-1][1]) < SEEN and clear(here, seen[-1][1], ground):
            goal = seen[-1][1]  # who comes in looks at what it is all about first, and not at the guard beside the door
        ahead = goal if goal and math.dist(here, goal) < SEEN and clear(here, goal, ground) else next((there for more in (4, 3, 2, 1) if clear(here, there := at(min(ends[-1], far + more)))), here)  # round a corner one doesn't look at the wall
        turn = math.degrees(math.atan2(here[0] - ahead[0], ahead[1] - here[1])) if math.dist(here, ahead) > 0.5 else out[-1][3] if out else 0
        out.append([round(here[0], 2), round(here[1], 2), round(walker.up(*here) or 0, 2), round(turn, 1) % 360])
    return out + [[*out[-1][:3], round(out[-1][3] + n * 360 / ROUND, 1) % 360] for n in range(1, ROUND)]


def names_of(scene):
    """[{"n": 3, "what": "House Guard"}] of all that has a number"""
    out = []
    for flag in flags.of(scene):
        part, (x, y, _) = flags.part_of(flag.part).removeprefix("the "), flag.at
        house = next((place[4] for place in scene.get("places") or () if place[0] <= x <= place[2] and place[1] <= y <= place[3]), "")
        thing = (flag.thing or {}).get("name", "").strip()
        what = part if part and not scene.get("area") else thing or house or "this spot"
        out.append({"n": flag.number, "what": what[:1].upper() + what[1:], **({"words": flag.words} if flag.words else {})})
    return out


def names_under(scene, pieces):
    """What the page calls what lies under a finger: the pieces of what stands alone, or each thing. pieces: as the hidden page told them"""
    things = scene.get("things") or []
    if not pieces:
        return [one.get("name") or "" for one in things]
    own = (things[0].get("name") or "") if things else ""
    names = [flags.part_of([str(name) for name in piece]).removeprefix("the ") if isinstance(piece, list) else "" for piece in pieces]
    return [name[:1].upper() + name[1:] or own for name in names]


def together(names):
    """The names of files as short as one can write them: a-{day.webp, night.webp}"""
    groups = {}
    for name in names:
        groups.setdefault(name.rpartition("-")[0], []).append(name.rpartition("-")[2])
    return ", ".join([*groups.pop("", ()), *(f"{first}-{{{', '.join(ends)}}}" if len(ends) > 1 else f"{first}-{ends[0]}" for first, ends in groups.items())])


def sheets_of(folder, looks, goal, first, cell, across, down):
    """Puts the small pictures of a folder side by side on sheets, for a phone loads one file sooner than a hundred -> the names of the sheets in goal"""
    names = []
    for n in range(0, len(looks), across * down):
        some = looks[n:n + across * down]
        names.append(name := f"{first}-{hashlib.sha1(' '.join(some).encode()).hexdigest()[:8]}.webp")
        if (goal / name).is_file():
            continue
        sheet = Image.new("RGB", (cell[0] * across, cell[1] * down), "#30343d")
        for k, look in enumerate(some):
            with contextlib.suppress(OSError, ValueError), Image.open(folder / f"{look}.jpg") as small:
                sheet.paste(small.convert("RGB").resize(cell, Image.Resampling.LANCZOS), (k % across * cell[0], k // across * cell[1]))
        goal.mkdir(parents=True, exist_ok=True)
        sheet.save(goal / name, "WEBP", quality=70)
    return names


NO_BROWSER = "No browser on this computer can draw without a window (Edge or Chrome does), so there are no pictures"
PATIENCE = (15, 30)  # seconds for the first try of the hidden browser and for the second: a computer with much to do is slow, and now and then a browser hangs as it starts


def of_blueprints(files):
    """{(its code, the kind of its file): its bytes} of all in the palette that one can look at"""
    return {(name[:-4], name[-3:]): data for name, data in files.items() if name[-3:] in SHAPES}


class Phone:
    """page: a browser.Browser, follower: following.Follower, which tells what was saved"""
    def __init__(self, page, follower):
        self.page, self.follower = page, follower
        self.on, self.camera, self.only_small = False, None, False  # only_small: the hidden page is there for the list on the page
        self.numbers, self.waiting = itertools.count(1), {}
        self.texts = lambda room, long: {}  # the list of all there is gives what can be read, see switcher.Switcher.texts
        self.clips = lambda most, seconds, read=False: {}  # and what can be heard
        self.lines, self.sent = [], set()  # what the agent hasn't heard yet, and the files of the page that it was told of
        self.known, self.turn = {}, threading.RLock()  # {module: its blueprints}
        self.sure = set()  # numbers that the agent was asked about, None: it has read what the user set on the phone, and no preview came since
        page.captured, follower.then = self.heard, self.saved

    @property
    def folder(self):
        return allowed.WORKSPACE / "phone"

    # ---- the hidden page ---------------------------------------------------------------------------------------------
    def start(self, small=False):
        """-> what is in the way of taking pictures, or "". small: only those for the list on the page"""
        if self.camera and self.camera.poll() is None and self.page.runs and (small or not self.only_small):
            return ""
        for seconds in PATIENCE:
            if not (trouble := self.begin(small, seconds)) or trouble == NO_BROWSER:
                break
        return trouble

    def begin(self, small, seconds):
        """One try of start"""
        self.stop()
        self.only_small = small
        self.page.start()
        before = self.page.cameras
        self.camera = browser.hidden(f"{self.page.url}?camera{'&small' if small else ''}", self.page.folder / "phone", gently=browser.in_the_way() in (browser.BUSY[2], browser.BUSY[3]))
        if not self.camera:
            return NO_BROWSER
        if small:  # nobody asked for these pictures: they get what limits.ini leaves a small task
            with contextlib.suppress(OSError, AttributeError, TypeError):
                turns.cap(self.camera, turns.limits(turns.SMALL).percent)
        until = time.time() + seconds
        while self.page.cameras <= before:
            if time.time() > until or self.camera.poll() is not None:
                self.stop()
                return "The hidden browser that takes the pictures did not start"
            time.sleep(0.05)
        return ""

    def stop(self):
        if not self.camera:
            return
        with contextlib.suppress(OSError):
            browser.gone(self.camera)
        self.camera = None
        until = time.time() + 1
        while self.page.runs and self.page.cameras and time.time() < until:
            time.sleep(0.02)
        if self.page.cameras:  # else the next preview would think that somebody looks
            self.page.pages, self.page.cameras = self.page.pages - self.page.cameras * self.page.camera_counts, 0

    def rest(self):
        """The hidden page closes, unless the phone needs it"""
        if not self.on:
            self.stop()

    def counts(self, on):
        """Whether the hidden page is somebody who looks: with the phone it is, and all goes on for it as for an open page"""
        if on != self.page.camera_counts:
            self.page.camera_counts = on
            self.page.pages += self.page.cameras * (1 if on else -1)

    def switch(self, on):
        """-> what to tell the agent"""
        if on and self.on and (rest := self.news()):
            return f"Mobile mode is on.{rest}"
        self.on = flags.numbering = on
        self.counts(on)
        if not on:
            self.stop()
            self.lines, self.known = [], {}
            return "They are at the PC again: previews open there as usual, and no pictures are sent any more."
        trouble = self.start()
        return SAYS + (f"\n{trouble}." if trouble else "")

    def heard(self, told):
        """What the hidden page has taken"""
        if isinstance(told, dict) and (box := self.waiting.get(told.get("id"))):
            box.put(told)

    def take(self, scene, photo="", album=False, seconds=20):
        """-> {"photo": its name, "sheets": [{"file" ...}], "looks": what is measured of the photo, see Album.looks}, all in the folder for the phone. scene: its id"""
        told = self.asked(scene, photo, album, seconds, number=True)
        self.folder.mkdir(parents=True, exist_ok=True)
        if isinstance(told.get("flags"), list):
            flags.changed(self.page.folder, scene, flags=flags.clean(told["flags"]))
        sheets = [{**sheet, "file": name} for sheet in told.get("sheets") or () if NAME.fullmatch(str(sheet.get("name"))) and (name := self.moved(f"{scene}-{sheet['name']}.webp"))]
        return {"photo": self.moved(f"{scene}-photo.jpg") if photo else "", "sheets": sheets, "pieces": told.get("pieces"), "looks": (told.get("photo") or {}).get("looks")}

    # ---- the tags that the user set on the phone ---------------------------------------------------------------------------
    def tags(self, text):
        """Takes them out of what the agent read in the store of the page, or the user pasted -> ([(the id of a scene, a number)] of those that are new or different, [what to tell])"""
        some, asked, outs = phonetags.read(text), phonetags.wishes(text), phonetags.left_out(text)
        if not some and not asked and not outs:
            return [], ["No tag of the phone page is in that. Each is a line such as: Phone tags scene-1 | #4 Throne {darker} [day.12.512.433 35.2,14.1,0.9]"]
        new = phonetags.Kept(self.page.folder).fresh(asked)
        wants = [f"The user would like to see: {'; '.join(new.values())}. Show each: preview(what=\"{next(iter(new.values()))}\"). They only want to look, and that is no yes to make anything."] if new else \
            [f"Before that they asked to see: {'; '.join(asked.values())}. Did you not show it yet? Then preview(what=...) does."] if asked else []
        if outs:
            gone = phonetags.Kept(self.page.folder).fresh(outs)
            for scene in dict.fromkeys(scene for scene, _ in gone.values()):  # as if they had said it at the PC, with the next answer
                self.page.heard(" ".join(f'Leave out: "{words}"' for its, words in gone.values() if its == scene), False, scene)
            wants += [f"{'The user crossed out, so leave it out' if gone else 'Crossed out before'}: {'; '.join(dict.fromkeys(words for _, words in (gone or outs).values()))}."]
        if not some:
            self.sure = None
            return [], wants
        entries = {one["scene"]: one for one in (*self.shelved().get("older", {}).values(), *self.shelved()["previews"])}
        try:
            there, said = phonetags.put(self.page.folder, some, entries, lambda scene, rows: self.asked(scene, "", seconds=20 + 2 * len(rows), put=rows).get("put") or [])
        finally:
            self.sure = None
            self.rest()
        for scene in {scene for scene, _ in there} if self.page.runs else ():
            self.page.tell(tags=scene)  # a page that is open at the PC shows them too, and must not write over them
        return there, [*said, *wants] or ([] if there else ["The tags of the phone page are the same as before."])

    def unread(self):
        """What to add if a tag is missing: the user may have set it on the phone, and nobody has read it"""
        return " The user may have set it on the phone page: db_list(its slug, \"tags\") and look_at_tags(from_phone=all that it says). No such store? Ask them to tap \"Copy for the chat\" there, and paste it." \
            if self.on and self.shelved()["previews"] else ""

    def doubt(self, numbers):
        """Why one of these numbers may mean another thing to the user, or "". A number that something got by itself in the newest preview may be one that the user gave on the page before that. Asked only once"""
        if not self.on or self.sure is None or numbers <= self.sure or len(shown := self.shelved()["previews"]) < 2:
            return ""
        before = max((tag["n"] for one in shown[1:] for tag in one["tags"]), default=0)
        own = {number for number in numbers - self.sure if number > before and (hit := flags.found(self.page.folder, number)) and any(row["n"] == number and row.get("auto") for row in hit[0]["flags"])}
        self.sure |= own
        return f"Tag {min(own)} got its number by itself, and nobody has read since then what the user tagged on the phone.{self.unread()} Or call this again if you are sure. Nothing was made." if own else ""

    def small(self, scene):
        """-> the file of a small picture, for the list on the page"""
        self.asked(scene, "small")
        return self.page.folder / "albums" / f"{scene}-photo.jpg"

    def strip(self, scene, seconds=90):
        """-> a picture of what one sees of an area from within, as large as the scene says in shot, see Album.strip"""
        try:
            self.asked(scene, "strip", seconds=seconds)
            path = self.page.folder / "albums" / f"{scene}-photo.jpg"
            with Image.open(path) as file:
                seen = file.convert("RGB")
            path.unlink(missing_ok=True)
            return seen
        finally:
            self.rest()

    def asked(self, scene, photo, album=False, seconds=20, **more):
        """What the hidden page says after it took what it was told to. Its pictures lie in the folder albums then"""
        if trouble := self.start(photo == "small"):
            raise RuntimeError(trouble)
        number, box = next(self.numbers), queue.Queue()
        self.waiting[number] = box
        try:
            with self.page.turn:
                self.page.tell(capture={"scene": scene, "id": number, "photo": photo, "album": album, **more})
            told = box.get(timeout=seconds)
        except queue.Empty:
            raise RuntimeError("it took too long to draw") from None
        finally:
            del self.waiting[number]
        if told.get("trouble"):
            raise RuntimeError(str(told["trouble"]))
        return told

    def moved(self, name):
        """Takes a picture out of the folder of the page -> its new name, or "". A short one, for the agent reads all of them: the end of a scene's id is enough"""
        try:
            (self.page.folder / "albums" / name).replace(self.folder / (short := "-".join(name.split("-")[-2:])))
            return short
        except OSError:
            return ""

    # ---- after a save ------------------------------------------------------------------------------------------------------
    def saved(self, module, files, haks, scene):
        """Is told by the follower, in its thread. scene: of the area where something is new, or "" """
        if not self.on:
            return
        now, before = of_blueprints(files), self.known.get(module)
        self.known[module] = now
        try:
            if not scene and before is not None:
                scene = self.palette(files, haks, [key for key, data in now.items() if before.get(key) != data], before)
            if not scene:
                return
            about = json.loads(flags.file_of(self.page.folder, scene).read_text("utf-8"))
            words = f"{about['title']}: {about['said']}" if about.get("area") else about["said"]
            if photo := self.take(scene, "news" if about.get("area") else "view")["photo"]:
                with self.turn:
                    self.lines.append(f"PHONE: {self.folder / photo} | {words}")
                    self.write(built={"file": photo, "words": words, "time": int(time.time()), "key": f"area:{about['area']}" if about.get("area") else ""})
        except Exception as err:  # what was built is there, with or without a picture
            with self.turn:
                self.lines += [f"PHONE: no picture of this step, {str(err)[:200]}"] * self.on  # not if they came back meanwhile

    def palette(self, files, haks, codes, before):
        """The scene of blueprints that are new or look different, or "" """
        fresh = []
        for code, kind in codes:
            fields = load_gff(files[f"{code}.{kind}"])[0]
            if (old := before.get((code, kind))) is None or changes.look_of(load_gff(old)[0]) != changes.look_of(fields):
                fresh.append((old is None, f"{code}.{kind}", fields))
        if not fresh:
            return ""
        on, pieces, words = scenes.Stage(self.page.folder, haks, None, files), [], []
        for word, some in (("New in the palette", [one for one in fresh if one[0]]), ("Changed", [one for one in fresh if not one[0]])):
            names = [scenes.palette_name(fields) for _, _, fields in some]
            words += [f"{word}: {', '.join(names[:4])}{f' and {len(names) - 4} more' if len(names) > 4 else ''}"] if names else []
        known = {file: fields for _, file, fields in fresh}
        for file in itertools.chain(*tryout.worth_a_look(known, known.get)):
            with contextlib.suppress(ValueError, KeyError, IndexError):  # one without a look
                pieces += tryout.pieces(on, file[-3:], known[file])
        return on.together("palette", "Palette", pieces, ". ".join(words), "saved") if pieces else ""

    def news(self, hurry=False):
        """What to add to the answer of a tool: the pictures of what it saved. hurry: in fast mode there is only one, at the end"""
        if not self.on or hurry:
            return ""
        until = time.time() + WAIT
        while (busy := self.follower.busy or self.follower.wanted) and time.time() < until:
            time.sleep(0.02)
        with self.turn:
            lines, self.lines = self.lines[-3:], []
        if self.follower.trouble:
            lines.append(f"PHONE: no picture of this step, {self.follower.trouble[:200]}")
        if busy and not lines:
            lines.append("PHONE: the picture is still being drawn. Your next call gives it, or mobile_mode(true).")
        return "".join(f"\n{line}" for line in lines)

    # ---- the page for the phone --------------------------------------------------------------------------------------------------
    def preview(self, scene, words=""):
        """Takes all sheets of a preview, and writes the page -> [what to tell the agent]"""
        try:
            about = self.page.about(scene)
            flat = [part for part in about.get("read") or () if part.get("picture")]
            if about.get("read") and not flat:
                return [f"PHONE: {about['title']} can be read on the page for the phone: under \"Everything in your module\", with a tap on its name.", *self.put_up()]
            if about.get("sounds"):
                if any(title == about.get("title") for title, _ in self.playable().values()):
                    return [f"PHONE: {about['title']} can be heard on the page for the phone: under \"Everything in your module\", with a tap on its name.", *self.put_up()]
                return [f"PHONE: {SILENT}"]
            got = self.as_it_is(scene, flat) if flat else self.take(scene, "view", album=True, seconds=ALBUM)
            if beside := [{"by": fact[0], "picture": fact[3]} for fact in about.get("facts") or () if fact[4:] == ["wide"]] + ([self.laid_out(about["plan"])] if about.get("plan") else []):
                got["sheets"] = [*got["sheets"], *self.as_it_is(scene, beside)["sheets"]]
            self.sure = set()
            about = json.loads(flags.file_of(self.page.folder, scene).read_text("utf-8"))  # the numbers are new
        except (RuntimeError, OSError, ValueError) as err:
            return [f"PHONE: no picture, {err}"]
        said = f"Preview {about['number']}: {about['title']}. Shall I make it like this?" if about.get("state") == "preview" else about["title"]
        out = [f"PHONE: {self.folder / got['photo']} | {said}"] if got["photo"] else []
        if not got["sheets"]:
            return out
        return out + self.put_up({"scene": scene, "title": about["title"], "said": words or about.get("said", ""), "number": about.get("number"), "state": about.get("state", ""), "time": int(time.time()),
                                        "photo": got["photo"], "sheets": got["sheets"], "tags": [{**one, **({} if row.get("auto") else {"own": True})} for one, row in zip(names_of(about), about.get("flags") or ())], "names": names_under(about, got["pieces"]), "pieces": got["pieces"],
                                        "inside": bool(about.get("inside")), "ground": about.get("ground") != "none", "places": [place[:5] for place in about.get("places") or ()], "facts": [fact[:2] for fact in about.get("facts") or () if fact[1]][:8], "notes": (about.get("notes") or [])[:5]})

    def as_it_is(self, scene, parts):
        """A preview that is a picture itself, such as a loading screen: nobody has to draw it. parts: those of what can be read that have a picture -> as take() gives it"""
        sheets = []
        self.folder.mkdir(parents=True, exist_ok=True)
        for n, part in enumerate(parts, 1):
            data = (self.page.folder / part["picture"]).read_bytes()
            with Image.open(io.BytesIO(data)) as file:
                size = [*file.size]
            stage.keep(self.folder / (name := f"{scene.rsplit('-', 1)[-1]}-picture{n}.jpg"), data)
            sheets.append({"name": f"picture{n}", "kind": "still", "word": part.get("by") or "Picture", "frames": 1, "columns": 1, "rows": 1, "size": size, "file": name})
        return {"photo": sheets[0]["file"], "sheets": sheets, "pieces": None}

    def laid_out(self, plan):
        """A plan of places, see scenes.Stage.planned, as one picture for a page where nobody can point at a place: each has a number, and below stands what lies there -> as as_it_is() takes it"""
        square, letters, lies = WIDTH // plan["wide"], [ImageFont.load_default(size) for size in (24, 28)], [one for one in plan["places"] if one.get("what")]
        lines = [line for n, one in enumerate(lies, 1) for line in textwrap.wrap(f"{n}  {one['what']}: {one['told'][0]}", 46, subsequent_indent="     ")]
        page = Image.new("RGB", (WIDTH, square * plan["high"] + 24 + 36 * len(lines)), (24, 27, 35))
        pen = ImageDraw.Draw(page)
        for one in plan["places"]:
            left, top, wide, high = (round(value * square) for value in one["at"])
            pen.rounded_rectangle((left + 3, top + 3, left + wide - 3, top + high - 3), 6, (16, 18, 24), (96, 102, 120) if one in lies else (48, 52, 64), 2)
            if one.get("picture"):
                with Image.open(self.page.folder / one["picture"]) as look:
                    look = ImageOps.contain(look.convert("RGBA"), (wide - 12, high - 12), Image.Resampling.LANCZOS)
                page.paste(look, (left + (wide - look.width) // 2, top + (high - look.height) // 2), look)
            if one in lies:
                pen.text((left + 10, top + 5), str(lies.index(one) + 1), (244, 217, 149), letters[0], stroke_width=3, stroke_fill=(16, 18, 24))
        for n, line in enumerate(lines):
            pen.text((14, square * plan["high"] + 14 + 36 * n), line, (226, 224, 216), letters[1])
        data = io.BytesIO()
        page.save(data, "JPEG", quality=90)
        name = f"pictures/{hashlib.sha1(data.getvalue()).hexdigest()[:20]}.jpg"
        stage.keep(self.page.folder / name, data.getvalue())
        return {"by": plan["title"], "picture": name}

    def playable(self, read=False):
        try:
            return self.clips(*((LINES, LINE) if read else (CLIPS, HEARD)), read)
        except Exception:  # a broken file in the module costs its sounds, not the page
            return {}

    def put_up(self, preview=None):
        """-> [what the agent does with the page]"""
        with self.turn:
            names = self.write(preview=preview)
            new, gone = [name for name in names if name not in self.sent or name == "index.html"], sorted(self.sent - {*names})
            first, self.sent = not self.sent, {*names}
        size = sum((self.folder / name).stat().st_size for name in names) / 2**20
        text = f"PHONE PAGE in {self.folder} ({size:.1f} MB), title {TITLE!r}: {together(names)}."
        return [text if first else f"{text} Is it up already? Then update the same artifact with only {together(new)}{', and remove ' + together(gone) if gone else ''}."]

    @property
    def shelf(self):
        return self.page.folder / "phone.json"

    def shelved(self):
        try:
            return json.loads(self.shelf.read_text("utf-8"))
        except (OSError, ValueError):
            return {"previews": [], "built": []}

    def write(self, preview=None, built=None):
        """Puts something new on the page, takes away what is old -> the names of its files"""
        has = self.shelved()
        there = lambda name: bool(name) and (self.folder / name).is_file()
        previews = [preview] * bool(preview) + [one for one in has["previews"] if not preview or one["scene"] != preview["scene"]]
        older, newest = {**has.get("older", {})}, {}  # older: {the scene of an earlier step: what became of it, and what is needed to read a tag that was set there}
        for one in previews:  # an earlier step of the same wish is nothing to compare with
            newest.setdefault((one.get("number"), one["title"]), one)
        for one in previews:
            if (now := newest[one.get("number"), one["title"]]) is not one:
                older[one["scene"]] = {**one, "newer": now["scene"]}
        previews = [one for one in previews if newest[one.get("number"), one["title"]] is one]
        still = {one["scene"] for one in previews}
        newer = lambda scene: scene if scene in still or scene not in older else newer(older[scene]["newer"])  # each step had its next one
        older = {scene: {**one, "newer": now} for scene, one in older.items() if scene not in still and (now := newer(one["newer"])) in still}
        rows = [built] * bool(built) + has["built"]
        previews = [{**one, **self.now(one)} for one in previews if all(there(sheet["file"]) for sheet in one["sheets"])][:PREVIEWS]
        rows = [one for one in rows if there(one["file"])][:KEPT]
        self.folder.mkdir(parents=True, exist_ok=True)
        everything, sheets = self.everything(previews)
        files = lambda: [*(name for one in previews for name in (one["photo"], *(sheet["file"] for sheet in one["sheets"])) if name), *(one["file"] for one in rows[:BUILT]), *sheets]
        while len(previews) > 1 and sum((self.folder / name).stat().st_size for name in files()) > MOST:
            previews.pop()
        kept = {*files(), *(one["file"] for one in rows)}
        for path in self.folder.iterdir():
            if path.suffix in (".jpg", ".webp", ".js", ".wav") and path.name not in kept and time.time() - path.stat().st_mtime > 60:  # a younger one was only just taken
                path.unlink(missing_ok=True)
        stage.keep(self.shelf, json.dumps({"previews": previews, "built": rows, "older": (older := dict([*older.items()][-OLDER:]))}, ensure_ascii=False), same=False)
        data = json.dumps({"previews": [{key: value for key, value in one.items() if key != "pieces"} for one in previews], "built": rows[:BUILT], "older": {scene: one["newer"] for scene, one in older.items()}, "all": everything, "time": int(time.time()), "heard": phonetags.Kept(self.page.folder).heard}, ensure_ascii=False).replace("<", "\\u003c")
        stage.keep(self.folder / "index.html", whole(data), same=False)
        return ["index.html", *files()]

    def everything(self, previews=()):
        """({"module", "groups", "tabs", "rows": [[key, tab, title, words, group, whether it is only shown so far, its file if others have the same name, the number of its small picture or -1]], "read": the
        file with all that can be read, "clips": {key: [[a file, its name, who made it]]} of what can be heard, "texts": kinds that are read, "calls": what a user calls each kind, "away": kinds that only the PC can show, "left": rows that had no room}, the names of its files). The page has no way back
        to this computer, so it is the list as it is now"""
        switch, texts = self.page.folder / "switch", {}
        with contextlib.suppress(Exception):  # a broken file in the module costs its text, not the page
            texts = self.texts(TEXTS, SCRIPT)
        try:
            has = json.loads((switch / "list.json").read_text("utf-8"))
        except (OSError, ValueError):
            return None, []
        waits = sorted(has["rows"], key=lambda row: not row[0].startswith("scene:"))  # all previews, however large the module is
        rows, places = self.with_photos(waits[:LISTED], previews) if previews else waits[:LISTED], {}
        for look in [row[5] for row in rows if row[5]][:SMALLS]:
            places.setdefault(look, len(places))
        small, large = (sheets_of(switch, [*places], self.folder, *how) for how in (("all", CELL, ACROSS, DOWN), ("large", LARGE, SIDE, SIDE)))
        names = [*small, *large]

        def heard(data):
            stage.keep(self.folder / (name := f"heard-{hashlib.sha1(data).hexdigest()[:8]}.wav"), data)
            names.append(name)
            return name
        voices = {key: {name: heard(data) for name, data, _ in some} for key, (_, some) in self.playable(True).items()} if texts else {}
        texts = {key: with_voices(parts, voices.get(key, {})) for key, parts in texts.items()}
        read = ""
        if texts:
            code = f"window.reading = (() => {{\n{as_script(COLORED, OWN_WINDOW, READING)}\nconst look = document.createElement('style');\nlook.textContent = {json.dumps(OWN_WINDOW.with_suffix(".css").read_text("utf-8"))};\ndocument.head.append(look);\nreturn read;\n}})();\nwindow.texts = {json.dumps(texts, ensure_ascii=False)};\n"
            read = f"read-{hashlib.sha1(code.encode()).hexdigest()[:8]}.js"
            stage.keep(self.folder / read, code)
            names.append(read)
        clips = {}
        for key, (_, some) in self.playable().items():
            for title, data, by in some:
                clips.setdefault(key, []).append([heard(data), title, by])
        return {"module": has["module"], "groups": has["groups"], "tabs": has["tabs"], "across": ACROSS, "down": DOWN, "sheets": small, "side": SIDE, "large": large,
                "read": read, "clips": clips, "texts": has.get("reads", []), "calls": {**switcher.THINGS, **switcher.WORDS}, "away": sorted({row[7] for row in rows if row[7]} - {*has.get("reads", [])}), "left": len(waits) - len(rows),
                "rows": [[key, tab, title, said, group, shown, file, places.get(look, -1)] for key, tab, title, said, group, look, shown, _, file in rows]}, names

    def with_photos(self, rows, previews):
        """What is only planned has no small picture in the list, for nobody took one: that of its preview does it. The list had an empty gray box there. rows: see everything, previews: as they are kept"""
        switch, photos, out = self.page.folder / "switch", {}, []
        for one in reversed(previews):
            if photo := one.get("photo"):
                photos |= {f"scene:{one['scene']}": photo, **({f"area:{area}": photo} if (area := self.page.about(one["scene"]).get("area")) and one.get("state") == "preview" else {})}
        for row in rows:
            if not row[5] and (photo := photos.get(row[0])):
                look = f"of-{photo[:-4]}"
                with contextlib.suppress(OSError, ValueError):
                    if not (switch / f"{look}.jpg").is_file():
                        with Image.open(self.folder / photo) as large:
                            ImageOps.fit(large.convert("RGB"), switcher.SMALL, Image.Resampling.LANCZOS, centering=(0.5, 0.45)).save(switch / f"{look}.jpg", "JPEG", quality=84)
                    row = [*row[:5], look, *row[6:]]
            out.append(row)
        return out

    def now(self, one):
        """A preview may be made by now, and what was asked for is known only after its picture"""
        about = self.page.about(one["scene"])
        return {"state": about.get("state", "") if about else one["state"], "asked": about.get("asked") or one.get("asked") or []}

    def ticked(self, scenes):
        """What was asked for is new in these scenes: the page has it before the agent sends its files"""
        if self.on and any(one["scene"] in scenes for one in self.shelved()["previews"]):
            with self.turn:
                self.write()
