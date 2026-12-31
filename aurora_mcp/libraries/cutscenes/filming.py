"""A cutscene in an area: where the camera stands for each shot and how it moves, when everybody says and does their part, and how all of that is kept. Each scene is a row of variables of its area that anybody can read
and change in the toolset, see scripts/au_scene.nss. directing.py has read the words. Library "cutscenes"."""
import math
import re
import zlib
from pathlib import Path
from typing import NamedTuple

from nwn import gff

import colortext
import directing
import filmtype
import lining
import naming
import notices
import posting
import scenes
import waves
import whole
from module_check import in_front, taken_out, variables_of, with_variables

SCRIPTS, SCRIPT, HEAD, HERE, ACTOR, TAG = Path(__file__).with_name("scripts"), "au_scene", "AU_SCENE_", "AU_SCENE_HERE", "AU_ACTOR", "AU_SCENE_AT_"
SKIP = "Mod_OnCutsnAbort"
KEEPS = {field: f"AU_SCENE_NEXT_{when.upper()}" for events in posting.FIELDS.values() for when, field in events.items()} | {SKIP: "AU_SCENE_NEXT_SKIP"}  # {event: the variable with the script that stood there before}
MOST = 80        # moments of one scene
FARTHEST = 25.0  # meters: farther the game takes no camera away from what it looks at
WALKS, RUNS = 2.0, 4.0  # meters in a second
TALKING = {"!": 10, "?": 9, "": 8}  # how somebody moves who says a sentence with that at its end
IVORY = "f3e4bd"  # the color of a title, if nobody says one
LOW = {"sit": 1.1, "kneel": 1.0, "sleep": 0.6, "lie": 0.6}  # meters: so high is the face of whoever does that, see AU_DO of the library life
MOVES = {number: name for _, number, _, name in directing.DOES.values()} | {8: "tlknorm", 9: "tlkplead", 10: "tlkforce", 11: "tlklaugh"}  # {number: how a model calls that movement}
WHOLE = re.compile(r"^(?:the\s+)?(?:(?:whole|entire)\s+)?(?:area|room|hall|chamber|place|scene|landscape|surroundings|land|village|town|crypt|cave|forest|castle|everything|everybody|all\s+of\s+it)$", re.I)
ENTRANCE = re.compile(r"^(?:the\s+)?(?:entrance|way\s+(?:in|out)|exit|entry)$", re.I)
AT = re.compile(r"^(?:at\s+)?(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)$")
SIDES = {"north": 180, "south": 0, "east": 90, "west": 270, "northeast": 135, "northwest": 225, "southeast": 45, "southwest": 315}  # from there the camera looks this way, in degrees from north against the clock
SHOWN = 6.0      # meters around what the camera looks at in which one sees who speaks


EVERYBODY = re.compile(r"^(?:all(?:\s+of\s+them)?|(?:all\s+)?(?:the\s+)?people|everybody|everyone|the\s+crowd|they\s+all)$", re.I)


def seen_at(git, entry):
    """Where somebody is seen -> (x, y, z): who sits on a throne was placed behind it, and goes to it in the game"""
    if "XPosition" in entry:
        _, seat = scenes.posed(entry, [*(git.get("Placeable List") or ()), *(git.get("WaypointList") or ())])
        if seat is not None:
            entry = seat
    return tuple(float(entry.get(f"{axis}Position", entry.get(axis, 0)) or 0) for axis in "XYZ")


def resting(aim):
    """What somebody does who doesn't stand: "sit", or "" """
    does = str(variables_of(aim.entry).get("AU_DO", "")) if aim.entry is not None and aim.kind == "somebody" else ""
    return does if does in LOW else ""


class Aim(NamedTuple):
    """What a camera looks at, or where somebody goes to"""
    name: str
    x: float
    y: float
    room: float = 0.5     # meters from its middle to its edge
    front: object = None  # degrees from north against the clock, None if it has none
    entry: object = None  # the fields of a thing or of somebody
    kind: str = "place"   # somebody, thing, door, building, place, whole, hero


class View(NamedTuple):
    way: float
    far: float
    pitch: float
    high: float


def script_files():
    return {f"{SCRIPT}.nss": (SCRIPTS / f"{SCRIPT}.nss").read_bytes().replace(b"\r\n", b"\n"), f"{SCRIPT}.ncs": (SCRIPTS / f"{SCRIPT}.ncs").read_bytes()}


# ---- what is there ----------------------------------------------------------------------------------------------
def fields(row):
    """{name: value} of a row, its text among them"""
    head, mark, text = row.partition(" | text=") if not row.startswith("text=") else ("", "text=", row[5:])
    return dict(part.split("=", 1) for part in head.split(" | ") if "=" in part) | ({"text": text} if mark else {})


def row_of(values):
    clean = lambda value: re.sub(r"\s*\|\s*", " ", str(value))
    return " | ".join([*(f"{name}={clean(value)}" for name, value in values.items() if value not in ("", None) and name != "text"), *([f"text={values['text']}"] if values.get("text") else [])])


def scenes_of(git):
    """{number: (its head, [its moments])} of an area, each as {name: value}"""
    own = variables_of(git)
    return {int(hit[1]): (head := fields(str(value)), [fields(str(own.get(f"{name}_{n}", ""))) for n in range(1, int(head.get("many", 0)) + 1)]) for name, value in own.items() if (hit := re.fullmatch(r"AU_SCENE_(\d+)", name))}


def starters(are, git):
    """[(posting.Holder, [the numbers of the scenes that it starts])]"""
    out = [(posting.Holder("area", are, git, ""), numbers(git))] if numbers(git) else []
    for key in ("TriggerList", "Placeable List", "Door List", "Creature List"):
        out += [(posting.Holder(posting.kind_of(one, key), one, one, re.sub(r"^Scene: ", "", posting.name_of(one)), waves.spot(one)), numbers(one)) for one in git.get(key) or () if numbers(one)]
    return out


def numbers(entry):
    return [int(one) for one in str(variables_of(entry).get(HERE, "")).split() if one.isdigit()]


def actors(git):
    """{number: the fields of who has it}"""
    return {int(number): one for key in ("Creature List", "Placeable List", "Door List") for one in git.get(key) or () if (number := variables_of(one).get(ACTOR))}


# ---- where the camera stands --------------------------------------------------------------------------------------
class Set:
    """The area as a place to film in"""
    def __init__(self, site):
        self.site, self.ground, self.told, self.placed = site, site.lairs.ground, [], {}  # placed: {id of the fields of somebody: where they stand by now}
        self.hero = None

    def spots(self, entry):
        return self.placed.get(id(entry)) or (seen_at(self.site.git, entry)[:2] if "XPosition" in entry else waves.spot(entry))

    def aims(self, words):
        """All that these words mean -> [Aim]. ValueError says what there is"""
        name = " ".join(words.split())
        if hit := AT.match(name):
            return [Aim(name, float(hit[1]), float(hit[2]))]
        if directing.HERO.match(name):
            return [self.player()]
        if ENTRANCE.match(name) and self.site.lairs.ways.starts:
            return [Aim(name, *self.site.lairs.ways.starts[0][:2])]
        if hit := re.fullmatch(r"room (\d+)", posting.bare(name)):
            tiles = [*self.site.lairs.rooms.get(int(hit[1]), ())]
            if tiles:
                x, y = (sum(tile[n] + 0.5 for tile in tiles) / len(tiles) * 10 for n in (0, 1))
                return [Aim(name, x, y, min(12.0, 5 * math.sqrt(len(tiles))), None, None, "whole")]
        try:
            those = posting.things(self.site, name)
        except (ValueError, LookupError):
            those = self.many(name)
        if those:
            out = []
            for one in those:
                key = {"somebody": "creature", "door": "door"}.get(one.kind, "placeable")
                x, y = self.spots(one.events)
                out.append(Aim(one.name or posting.bare(name), x, y, 0.5 if one.kind == "somebody" else self.room(x, y), lining.facing(key, one.events), one.events, one.kind))
            return out
        if WHOLE.match(name) or posting.is_the_area(self.site, name):
            return [self.all()]
        x, y, _, (left, low, right, high) = self.site.boxes(name)[0]
        x, y = x + (left + right) / 2, y + (low + high) / 2
        return [Aim(posting.bare(name), x, y, max(right - left, high - low) / 2, None, None, "building")]

    def many(self, name):
        """The people of whom somebody speaks as one: "the guards", "both guards", "everybody" """
        folk = [one for one in posting.holders_of(self.site.git, "Creature List")]
        if EVERYBODY.match(name):
            return folk
        one = naming.singular(re.sub(r"^(?:all\s+(?:of\s+)?|both\s+|the\s+|two\s+|three\s+|four\s+)+", "", name.lower()))
        return [holder for holder in folk if re.search(rf"\b{re.escape(one)}\b", holder.name, re.I)] if one else []

    def room(self, x, y):
        """Meters from the middle of a thing to its edge"""
        ground = next((thing[3] for thing in getattr(self.ground, "things", ()) if math.dist(thing[:2], (x, y)) < 0.02), None)
        return round(min(6.0, max(map(abs, ground))), 2) if ground else 0.4

    def all(self):
        wide, high = (int(self.site.are.get(name, 4)) * 10 for name in ("Width", "Height"))
        seen = [one for one in self.site.lairs.ways.far] if self.ground else []
        spots = [self.site.lairs.ways.spot(one) for one in seen]
        x, y = (sum(spot[n] for spot in spots) / len(spots) for n in (0, 1)) if spots else (wide / 2, high / 2)
        return Aim(self.site.title, x, y, min(wide, high) / 3, None, None, "whole")

    def player(self):
        """Where the players stand when it begins, as far as one can know that: at what they have used, or where they come in"""
        if not self.hero:
            starts = self.site.lairs.ways.starts
            self.hero = Aim("the player", *(starts[0][:2] if starts else (5.0, 5.0)), 0.5, None, None, "hero")
        return self.hero

    def up(self, x, y):
        return (self.ground.up(x, y) if self.ground else None) or 0.0

    def stands(self, x, y):
        return not self.ground or bool(self.ground.stands(x, y))

    def open_(self, aim, way, most):
        """So far behind the camera's back there is no wall, from the edge of what it looks at"""
        if not self.ground:
            return most
        turn, far = math.radians(way), aim.room + 0.5
        while far < most and self.ground.up(aim.x + far * math.sin(turn), aim.y - far * math.cos(turn), free=True) is not None:
            far += 0.5
        return min(far, most)

    def view(self, aim, moment):
        """Where the camera is for a picture of that -> View. The way is the one that it looks to, in degrees from north against the clock"""
        near = moment.near
        if aim.kind in ("somebody", "hero"):
            far = {"very close": 1.3, "close": 1.9, "speaks": 3.2, "far": 14.0}.get(near, 4.5)
            pitch, high = {"far": 72}.get(near, 82), LOW.get(resting(aim), 1.5)
        elif aim.kind in ("whole", "building"):
            far = {"very close": 6.0, "close": 9.0, "far": FARTHEST}.get(near, min(FARTHEST, 10 + 1.4 * aim.room))
            pitch, high = 55 if aim.kind == "whole" else 68, 2.0
        else:
            far = {"very close": 1.6, "close": 2.6, "far": 15.0}.get(near, 4.5) + 1.3 * aim.room
            pitch, high = {"far": 65}.get(near, 72), min(2.2, max(0.7, aim.room))
        far = min(FARTHEST, moment.far or far)
        if moment.high:
            pitch, high, far = {"top": (4, high, max(far, 9.0)), "above": (38, high, max(far, 8.0) if not (near or moment.far) else far), "below": (89, 0.5, far)}[moment.high]
        front = aim.front if aim.front is not None else 180.0
        if moment.side in SIDES:
            ways = [SIDES[moment.side]]
        elif moment.side:
            ways = {"behind": [front, front + 15, front - 15], "front": [front + 180], "left": [front - 90], "right": [front + 90], "side": [front - 90, front + 90]}[moment.side]
        else:  # a little from the side: straight into the face looks like a picture for a passport
            ways = [front + 180 + turn for turn in (25, -25, 0, 45, -45, 65, -65, 90, -90, 120, -120, 150, -150, 180)]
        way = next((one for one in ways if self.open_(aim, one, far) >= far), None)
        if way is None:
            way = max(ways, key=lambda one: self.open_(aim, one, far))
            free = self.open_(aim, way, far)
            if aim.kind in ("somebody", "hero", "thing", "door") and not moment.far and not moment.high:  # before the wall, and not behind it
                far = min(far, max(free, 2.2 + aim.room if near != "very close" else 1.6))
        return View(way % 360, round(far, 2), pitch, high)

    def before(self, aim, view):
        """The spot of the one whose camera it is: nobody can stand in an altar, so it is the first free one on the side of the camera -> (x, y), how far that is from the middle"""
        turn = math.radians(view.way)
        for step in range(int(min(view.far, aim.room + 4) * 4) + 1):
            x, y = aim.x + step / 4 * math.sin(turn), aim.y - step / 4 * math.cos(turn)
            if self.stands(x, y):
                return (x, y), step / 4
        near = self.ground.nearest(aim.x, aim.y) or (aim.x, aim.y)
        return near, 0.0

    def beside(self, aim, many=1):
        """Where people stop who walk there"""
        if not self.ground:
            return [(aim.x + n, aim.y) for n in range(many)]
        box = (aim.x, aim.y, 0.0, (-aim.room, -aim.room, aim.room, aim.room))
        return self.ground.beside(box, many=many) if aim.kind != "place" or not self.stands(aim.x, aim.y) or many > 1 else [(aim.x, aim.y)]


def spot_text(set_, x, y):
    return f"{x:.2f},{y:.2f},{set_.up(x, y):.2f}"


def number(value):
    return f"{round(value, 2):g}"


# ---- when everything happens -----------------------------------------------------------------------------------------
class Editor:
    """Puts the moments of a scene behind and beside each other -> rows"""
    def __init__(self, set_, plain=False):
        self.set, self.plain, self.rows, self.used = set_, plain, [], {}
        self.aim = self.seen = None      # what the camera looks at now, and its View in the end
        self.began = self.ends = 0.0     # of the shot that is on
        self.last = self.line = self.all = 0.0  # when the last moment began, when the last line ends, when everything until now is done
        self.busy, self.dark, self.black, self.twin = {}, False, False, False
        self.stood = set()               # who sat before and walks by now
        self.near = None                 # (the row of the shot that is on, how many meters nearer it stands than its View says), if it can go along with whoever it shows

    def add(self, do, begin, lasts, **values):
        self.rows.append({"do": do, "from": number(begin), "for": number(lasts), **values})
        self.last, self.all = begin, max(self.all, begin + lasts)
        return self.rows[-1]

    def actor(self, aim):
        """The number of somebody or something for the script"""
        if aim.kind == "hero":
            self.twin = True
            return "0"
        self.used[id(aim.entry)] = aim.entry
        if not (had := variables_of(aim.entry).get(ACTOR)):
            had = next(n for n in range(1, 999) if n not in actors(self.set.site.git))
            with_variables(aim.entry, {ACTOR: had})
        return str(had)

    # ---- the camera -------------------------------------------------------------------------------
    def shot(self, moment):
        begin = max(self.ends, self.all) if self.rows else 0.0
        how, aims = moment.how, self.set.aims(moment.on) if moment.on else [self.aim] if self.aim else [self.set.all()]
        aim = self.together(aims) if len(aims) > 1 and re.search(r"(?<!s)s$|\ball\b|\bboth\b", moment.on) else aims[0]
        same = self.aim and self.seen and (aim.x, aim.y) == (self.aim.x, self.aim.y) and not (moment.near or moment.far or moment.high or moment.side)
        view = self.seen if same and how in ("in", "out", "up", "down", "circle") else self.set.view(aim, moment)
        pace = {"slow": 1.6, "fast": 0.55}.get(moment.pace, 1.0)
        to, values, usual = view, {}, 4.0
        if how == "circle":
            to, usual, values = view._replace(way=view.way + moment.turns), max(4.0, 11.0 * moment.turns / 360), {"even": "1"}
            if view.far < 5 and not same:
                view = view._replace(far=5.0 + aim.room, pitch=70)
                to = to._replace(far=view.far, pitch=70)
        elif how == "in":
            view = view if same else view._replace(far=min(FARTHEST, view.far * 2))
            to = view._replace(far=max(1.6, view.far * 0.45))
        elif how == "out":
            to = view._replace(far=min(FARTHEST, view.far * 2.6), pitch=min(view.pitch, 70))
        elif how == "up":
            to = view._replace(pitch=min(view.pitch, 40), far=min(FARTHEST, view.far * 1.6))
        elif how == "down":
            view = view if same and view.pitch < 60 else view._replace(pitch=35, far=min(FARTHEST, view.far * 1.7))
            to = self.set.view(aim, moment._replace(high=""))._replace(way=view.way)
        elif how == "follow":
            usual = 6.0
        begins = None
        if how == "travel":
            try:
                begins = self.set.aims(moment.start)[0] if moment.start else None
            except (ValueError, LookupError):  # "along the carpet": a way of which nothing depends
                self.set.told.append(f"There is no {posting.bare(moment.start)} here, so the camera sets off where it was.")
                begins = None
            begins = begins or self.aim or next(iter(self.set.aims("the entrance")), None)
            if math.dist((begins.x, begins.y), (aim.x, aim.y)) < 2:
                begins = None
        lasts = moment.lasts or usual * pace
        if begins:
            values, lasts, view, to, x, y = self.travels(begins, aim, moment, pace)
        else:
            (x, y), step = self.set.before(aim, view) if how != "follow" else ((aim.x, aim.y), 0.0)
            less = lambda one: max(1.2, one - step) if how != "circle" and view.pitch > 45 else one
            view, to = view._replace(far=less(view.far)), to._replace(far=less(to.far))
        if how == "follow" or how == "circle" and aim.entry is not None:
            values["follow"] = "1"
        if aim.kind == "hero" or aim.entry is not None and (aim.kind == "somebody" and not resting(aim) or "follow" in values):  # who sits is in the middle of a chair, and nobody can stand there
            values["on"] = self.actor(aim)
        values |= {"at": spot_text(self.set, x, y), "high": number(view.high), "way": number((view.way + 90) % 360), "far": number(view.far), "pitch": number(view.pitch)}
        if to != view:
            values |= {f"to_{name}": number(value) for name, value, old in (("way", (view.way + 90) % 360 + to.way - view.way, (view.way + 90) % 360), ("far", to.far, view.far), ("pitch", to.pitch, view.pitch), ("high", to.high, view.high)) if value != old}
        row = self.add("shot", begin, lasts, **values)
        self.near = (row, math.dist((aim.x, aim.y), (x, y))) if "on" in values and not begins and how != "circle" else None
        self.began, self.ends, self.aim, self.seen, self.last = begin, begin + lasts, aim, to, begin
        self.all = max(self.all, begin)
        return {"in": "zooms in on", "out": "moves back from", "up": "rises over", "down": "comes down to", "circle": "circles", "follow": "follows", "travel": "goes to", "look": "looks at"}[how], aim.name

    def along(self, aim, x, y):
        """Whoever walks away while the camera looks at them would leave the picture: so it goes with them"""
        if not self.near or self.aim is None or aim.entry is not self.aim.entry or aim.kind != self.aim.kind:
            return
        row, step = self.near
        row |= {"follow": "1", "at": spot_text(self.set, aim.x, aim.y)} | {name: number(float(row[name]) + step) for name in ("far", "to_far") if name in row}
        self.near, self.aim = (row, 0.0), self.aim._replace(x=x, y=y)

    def travels(self, begins, aim, moment, pace):
        """The camera sets off at one place and goes to another. It looks where it goes"""
        way = math.degrees(math.atan2(-(aim.x - begins.x), aim.y - begins.y)) % 360
        view = self.set.view(aim, moment)
        there, _ = self.set.before(aim, view._replace(way=way))
        x, y = self.set.ground.nearest(begins.x, begins.y) or (begins.x, begins.y) if self.set.ground else (begins.x, begins.y)
        meters = self.meters((x, y), there)
        lasts = moment.lasts or min(14.0, max(4.0, meters / 3)) * pace
        if meters / lasts > 7.5:
            self.set.told.append(f"From {begins.name} to {aim.name} are {meters:.0f} m: no camera goes that far in {lasts:g} seconds, so it takes {meters / 7.5:.0f}.")
            lasts = round(meters / 7.5, 1)
        start = View(way, min(view.far, 7.0), 70, max(view.high, 1.5))
        return {"to": spot_text(self.set, *there), "meters": number(meters)}, lasts, start, view._replace(way=way + ((view.way - way + 180) % 360 - 180) * (abs((view.way - way + 180) % 360 - 180) < 100)), x, y

    def meters(self, a, b):
        """On foot. Where a wall stands in between it is farther than it looks"""
        ways, straight = self.set.site.lairs.ways, math.dist(a, b)
        if not self.set.ground or not ways.far:
            return straight
        steps = max(1, int(straight / 0.5))
        blocked = sum(not self.set.stands(a[0] + (b[0] - a[0]) * n / steps, a[1] + (b[1] - a[1]) * n / steps) for n in range(steps + 1))
        return straight * (1.0 if not blocked else 1.25)

    def together(self, aims):
        """Several people as one picture"""
        x, y = (sum(aim[n] for aim in aims) / len(aims) for n in (1, 2))
        wide = max(math.dist((x, y), (aim.x, aim.y)) for aim in aims)
        turns = [aim.front for aim in aims if aim.front is not None]
        front = math.degrees(math.atan2(sum(math.sin(math.radians(one)) for one in turns), sum(math.cos(math.radians(one)) for one in turns))) % 360 if turns else None
        return Aim(aims[0].name, x, y, wide + 0.5, front, None, "thing")

    def sees(self, aim, within=SHOWN):
        """Whether the camera shows somebody already. If nobody said where it is, it goes to who speaks or acts"""
        return bool(self.aim) and (self.aim.kind == "whole" or math.dist((self.aim.x, self.aim.y), (aim.x, aim.y)) < within + self.aim.room or self.seen.far > 12)

    # ---- all others ---------------------------------------------------------------------------------
    def when(self, moment, *who):
        """When something begins: once these people have time, and once the picture is there"""
        seen = self.ends - 1.0 if self.rows and any(row["do"] == "shot" and "to" in row and float(row["from"]) == round(self.began, 2) for row in self.rows) else self.began + 0.5  # a camera that is still on its way shows nobody yet
        begin = max([seen if self.aim else 0.0, self.last + (0.5 if self.rows else 0.0), *(self.busy.get(one, 0.0) for one in who)])
        return max(begin, self.all if moment.then else 0.0)

    def take(self, moment):
        """-> [what is told about it]"""
        do = moment.do
        if do == "shot":
            verb, name = self.shot(moment)
            return f"the camera {verb} {name}"
        if do == "waits":
            end = max(self.all, self.began + (0.5 if self.aim else 0.0)) + moment.lasts
            self.ends = self.all = self.line = end
            return ""
        if do in ("dark", "bright"):
            if not self.rows and not self.aim:
                self.black = self.dark = True
                if do == "dark":
                    return "the screen is dark"
            begin, lasts = max(self.ends, self.all) if self.aim or self.rows else 0.0, moment.lasts or {"slow": 3.0, "fast": 0.5}.get(moment.pace, 1.5)
            self.dark = do == "dark"
            if do == "bright":  # what comes next is what one sees then
                self.rows.append({"do": do, "from": number(begin + 0.1), "for": number(lasts)})
                self.ends = begin
                return "the screen gets bright"
            self.add(do, begin, lasts)
            self.ends = begin + lasts
            return "the screen gets dark"
        if do == "music":
            self.add(do, self.when(moment), 0.0, play=moment.how)
            return {"stop": "the music stops", "battle": "the battle music begins", "play": "the music plays"}[moment.how]
        if do == "sound":
            self.add(do, self.when(moment), 1.5, sound=directing.NOISES[moment.how][1])
            return f"one hears {moment.how}"
        if do == "text":
            begin = max(self.when(moment), self.line + 0.3 if self.line else 0.0)
            row = notices.whole(moment.row._replace(when="enter", seconds=moment.lasts or moment.row.seconds, after=0.0, often="always", who="one", at=moment.row.at or ("middle" if self.dark else "top")))
            lasts = row.seconds or notices.long_enough(moment.text)
            if (said := colortext.plain(moment.text)) and not self.plain and row.how in ("screen", "black") and filmtype.readable(said):
                self.add("title", begin, lasts, at=next((one for one in ("top", "bottom") if one in row.at), "middle") if moment.row.at else "middle", color=moment.row.color or IVORY, text="\n".join(filmtype.lines(said, filmtype.BIG)))
            else:
                self.add(do, begin, lasts, text=notices.row(row))
            self.line = begin + lasts
            return f"\"{notices.short(moment.text)}\" stands on the screen"
        if do == "effect":
            aim = self.set.aims(moment.on)[0] if moment.on else self.aim or self.set.all()
            if not self.sees(aim, 10):
                self.shot(directing.Moment("shot", on=moment.on))
            self.add(do, self.when(moment), 2.0, effect=directing.EFFECTS[moment.how][1], at=spot_text(self.set, aim.x, aim.y), **({"on": self.actor(aim)} if aim.kind in ("somebody", "hero") else {}))
            return f"{moment.how}{f' at {aim.name}' if moment.on else ''}"
        return self.deed(moment)

    def lettered(self, name, text, seen=False):
        """What somebody says, as the script takes it. seen: what they do, where the game has no movement for it"""
        if self.plain or not filmtype.readable(text) or not filmtype.readable(name):
            return {"text": f"*{text}*" if seen else text}
        return {"name": filmtype.plain(name), **({"color": "c9bfae"} if seen else {}), "text": "\n".join(filmtype.lines(f"({text})" if seen else text, filmtype.SMALL))}

    def deed(self, moment):
        if not moment.who:
            raise ValueError(f"Who {'says ' + chr(34) + notices.short(moment.text) + chr(34) if moment.text else moment.how or moment.do}? Say the name. Nothing was changed.")
        aims = self.set.aims(moment.who)
        many = [aim for aim in aims if aim.kind in ("somebody", "hero")]
        if not many:
            raise ValueError(f"{moment.who} is nobody who could {moment.do.rstrip('s') if moment.do != 'does' else 'do that'}: it is a thing. Nothing was changed.")
        if not (re.search(r"(?<!s)s$|\ball\b|\bboth\b|\bpeople\b|\bmen\b|\bwomen\b|\bchildren\b", moment.who, re.I) and len(many) > 1 and moment.do != "says"):
            many = many[:1]
        goal = self.set.aims(moment.on)[0] if moment.on else None
        if not self.sees(many[0], SHOWN if moment.do == "says" else 9):
            self.shot(directing.Moment("shot", on=moment.who, near="" if moment.do == "says" else "", far=0.0 if moment.do == "says" else 7.0, then=moment.then))
        spots = self.set.beside(goal, len(many)) if moment.do == "walks" else []
        begin = self.when(moment, *(id(aim.entry) for aim in many))
        if moment.do == "says":
            begin = max(begin, self.line + 0.3 if self.line else 0.0)
        for n, aim in enumerate(many):
            sits = resting(aim) if id(aim.entry) not in self.stood else ""  # whoever sits on a throne stays there: each movement would make them stand up
            looks = {"at": spot_text(self.set, goal.x, goal.y), **({"on": self.actor(goal)} if goal.kind in ("somebody", "hero") else {})} if goal and moment.do != "walks" and not sits else {}
            if moment.do == "says":
                text = colortext.plain(moment.text)
                lasts = moment.lasts or max(2.5, notices.long_enough(text))
                move = 11 if moment.how.startswith("laugh") else TALKING.get(text.strip()[-1:], 10 if moment.how.startswith(("shout", "yell", "roar", "cr", "command")) else 8)
                self.add("says", begin, lasts, who=self.actor(aim), move="" if sits else move, **looks, **self.lettered(aim.name, text))
                self.line = begin + lasts
            elif moment.do == "walks":
                x, y = spots[n]
                meters = self.meters((aim.x, aim.y), (x, y))
                lasts = max(1.0, meters / (RUNS if moment.run else WALKS))
                self.add("walks", begin + 0.2 * n, lasts, who=self.actor(aim), at=spot_text(self.set, x, y), **({"run": "1"} if moment.run else {}))
                self.along(aim, x, y)
                self.stood.add(id(aim.entry))
                if aim.entry is not None:
                    self.set.placed[id(aim.entry)] = (x, y)
                if lasts > 15 and not n:
                    self.set.told.append(f"{aim.name} needs {lasts:.0f} seconds for those {meters:.0f} m.")
            elif moment.do == "faces":
                lasts = 1.0
                if sits:
                    continue
                self.add("faces", begin, lasts, who=self.actor(aim), **looks)
            else:
                _, move, seconds, _ = directing.DOES[moment.how]
                lasts, shown = moment.lasts or seconds or 2.5, self.lettered(aim.name, moment.how, True) if moment.how in directing.SHOWS or sits else {}
                self.add("says" if shown else "does", begin + 0.15 * n, lasts, who=self.actor(aim), move="" if sits else move, **looks, **shown)
            self.busy[id(aim.entry)] = begin + lasts
        name = many[0].name if len(many) == 1 else moment.who
        if moment.do == "says":
            return f"{name}{f' to {goal.name}' if goal else ''}: \"{notices.short(moment.text)}\""
        there = f" {'to' if moment.do in ('walks', 'faces') else 'before'} {goal.name}" if goal else ""
        words = {"walks": "run" if moment.run else "walk", "faces": "turn"}.get(moment.do)
        return f"{name} {f'{words}s' if len(many) == 1 else words}{there}" if words else f"{name} {moment.how}{there}" if len(many) == 1 else f"{name}: {moment.how}{there}"


def edited(set_, script):
    """-> (the rows, the head's values, [what happens when, in words])"""
    editor, lines = Editor(set_, script.plain), []
    for moment, after in zip(script.moments, [*script.moments[1:], None], strict=True):
        had = len(editor.rows)
        if after and after.do == "says" and after.who == moment.on and moment.do == "shot" and moment.how in ("look", "in", "travel") and not (moment.near or moment.far or moment.high):
            moment = moment._replace(near="speaks")  # nearer, so that one sees who it is
        said = editor.take(moment)
        if said:
            at = float(editor.rows[had]["from"]) if len(editor.rows) > had else 0.0
            lines.append((round(at, 1), said))
    end = max(editor.ends, editor.all)
    if not editor.dark:
        editor.add("dark", end, 1.0)
        end += 1.0
    rows = sorted(editor.rows, key=lambda one: float(one["from"]))
    if len(rows) > MOST:
        raise ValueError(f"That are {len(rows)} moments, and one scene has room for {MOST}. Make two of it. Nothing was changed.")
    lines.sort(key=lambda one: one[0])
    return rows, {"lasts": number(end + 0.3), "many": len(rows), "black": "1" if editor.black else "", "twin": "1" if editor.twin else ""}, lines


# ---- it is written down -----------------------------------------------------------------------------------------------------
def begins_at(site, starts, told):
    """What starts the scene -> posting.Holder or None, if only a talk or a script does"""
    if not starts.when:
        return None
    when = starts.when
    if when in ("enter", "leave") and not posting.is_the_area(site, starts.of):
        name = " ".join(starts.of.split())
        for holder, _ in starters(site.are, site.git):
            if holder.kind == "place" and posting.bare(holder.name) == posting.bare(name):
                return holder
        holder = posting.strip_at(site, name)
        taken = {str(one.get("Tag", "")) for one in site.git.get("TriggerList") or ()}
        holder.events["Tag"] = gff.CExoString(next(tag for n in range(1, 999) if (tag := f"{TAG}{n}") not in taken))
        holder.events["LocalizedName"] = whole.words(f"Scene: {name}")
        return holder._replace(name=name)
    try:
        return posting.where(site, starts, told)[0]
    except ValueError:
        if when != "used" or not (spots := [aim for aim in Set(site).aims(starts.of) if aim.kind not in ("somebody", "hero", "whole")]):
            raise
        told.append(f"{spots[0].name} is a part of the ground that nobody can click, so it begins when a player comes up to it.")
        return begins_at(site, starts._replace(when="enter"), told)


def put(site, script, words):
    """Writes a scene into the area. One that starts the same way, or has the same name, is made anew -> [what is told]"""
    told = []
    if not script.moments:
        raise ValueError(f"What happens in it? Say it one after the other: make_cutscene(area, \"when they enter for the first time: the camera circles the altar, then it looks at the priest, who says 'You are too late.'\"). Nothing was changed.{' Not understood: ' + '; '.join(script.lost) + '.' if script.lost else ''}")
    set_ = Set(site)
    holder = begins_at(site, script.starts, told)
    if holder and holder.kind != "area":
        set_.hero = Aim("the player", *(set_.beside(Aim("", *holder.spot, set_.room(*holder.spot)))[0] if holder.kind != "place" else holder.spot), 0.5, None, None, "hero")
    when = posting.fitting(script.starts.when, holder) if holder and holder.kind in ("thing", "door", "somebody") else "enter" if holder and script.starts.when == "used" else script.starts.when
    rows, more, lines = edited(set_, script)
    there = scenes_of(site.git)
    old = next((n for n, (head, _) in there.items() if script.name and head.get("name", "").lower() == script.name.lower()), None) or next((n for one, those in starters(site.are, site.git) if holder and one.keeps is holder.keeps for n in those if there[n][0].get("when") == when), None)
    n = old or next(n for n in range(1, 99) if n not in there)
    if old:
        cleared(site, old, holder)
    name = script.name or (there[old][0].get("name", "") if old else "") or f"Scene {n}"
    head = {"name": name, "when": when if holder else "", "often": script.starts.often or ("once" if not holder or when in ("enter", "leave") else "always" if when in ("used", "opened") and script.starts.often else "once"), **more, "keeps": "1" if script.fixed else "", "bars": "1" if script.bars else "",
            "who": "area" if script.starts.who in ("area", "all") else "", "id": f"{zlib.crc32(f'{site.code}|{n}|{name}|{words}'.encode()):08x}"}
    with_variables(site.git, {f"{HEAD}{n}": row_of(head)} | {f"{HEAD}{n}_{at}": row_of(one) for at, one in enumerate(rows, 1)})
    if holder:
        with_variables(holder.keeps, {HERE: " ".join(map(str, sorted({*numbers(holder.keeps), n})))})
        in_front(holder.events, posting.FIELDS[holder.kind][when], SCRIPT, holder.keeps)
        told += posting.fit(holder, when) if holder.kind in ("thing", "door") else []
    unused(site.git)
    out = [f"\"{name}\", {'anew, ' if old else ''}{float(more['lasts']):.0f} seconds, {start_told(head, holder)}{', and nobody can end it early' if script.fixed else ', [Esc] ends it'}:", *(f"- {int(at) // 60}:{at % 60:04.1f} {line}" for at, line in lines)]
    if not holder:
        out.append(f"Nothing starts it yet. Say when: \"when they enter\", \"when they open the chest\", \"when they come to the bridge\". Or a line of a talk does: the action script {SCRIPT} with the parameter AU_SCENE={name}.")
    if script.lost:
        out.append(f"Not understood: {'; '.join(script.lost)}.")
    return out + told + set_.told


def start_told(head, holder):
    often = {"always": "each time", "once": "once for each player", "ever": "once for each character, for ever"}[head["often"]]
    when = notices.told(notices.Notice(text="x", when=head["when"], how="chat", often="always"), posting.of_whom(holder, None)).split(",")[0] if holder and head["when"] else "when a talk or a script starts it"
    return f"{when}, {often}"


def unused(git):
    """A number stays only on those that a scene still needs"""
    needs = {one.get(key) for _, rows in scenes_of(git).values() for one in rows for key in ("who", "on")}
    for n, one in actors(git).items():
        if str(n) not in needs:
            with_variables(one, {ACTOR: None})


def cleared(site, n, stays=None):
    """Takes a scene away. stays: what will start the next one, so it is needed"""
    own = variables_of(site.git)
    with_variables(site.git, {name: None for name in own if re.fullmatch(rf"AU_SCENE_{n}(?:_\d+)?", name)})
    for holder, those in starters(site.are, site.git):
        if n not in those:
            continue
        left = [one for one in those if one != n]
        with_variables(holder.keeps, {HERE: " ".join(map(str, left)) or None})
        for field in posting.FIELDS[holder.kind].values() if not left else ():
            taken_out(holder.events, field, SCRIPT, holder.keeps)
        if holder.kind == "place" and not left and not (stays and stays.keeps is holder.keeps):
            site.git["TriggerList"] = gff.List([one for one in site.git["TriggerList"] if one is not holder.events])
    unused(site.git)


def removed(site, words):
    """Takes the scenes away that somebody means -> [what is told]"""
    there, starts = scenes_of(site.git), {n: holder for holder, those in starters(site.are, site.git) for n in those}
    if not there:
        raise ValueError(f"{site.title} has no cutscene. Nothing was changed.")
    low = words.lower()
    picked = [n for n, (head, _) in there.items() if head.get("name", "").lower() in low] or [n for n, holder in starts.items() if holder.name and posting.bare(holder.name) in low] or ([*there] if len(there) == 1 or posting.ALL.search(words) or re.search(r"\bcut-?scenes\b", low) else [])
    if not picked:
        raise ValueError(f"Which one? {' '.join(listed(site.are, site.git, site.title))} Nothing was changed.")
    names = [there[n][0].get("name", str(n)) for n in picked]
    for n in picked:
        cleared(site, n)
    return [f"Gone from {site.title}: {', '.join(names)}. What was in those events before is there again."]


def listed(are, git, title):
    there, starts = scenes_of(git), {n: holder for holder, those in starters(are, git) for n in those}
    return [f"{title} has {len(there)} cutscene{'' if len(there) == 1 else 's'}{':' if there else '.'}", *(f"- \"{head.get('name', n)}\": {float(head.get('lasts', 0)):.0f} seconds, {len(rows)} moments, {start_told(head, starts.get(n))}." for n, (head, rows) in sorted(there.items()))]


# ---- for the page --------------------------------------------------------------------------------------------------------------
def lettered_row(row):
    """How a line or a title looks there: with the same slots as in the game"""
    big = row["do"] == "title"
    face, said = (filmtype.BIG, row.get("text", "").split("\n")) if big else (filmtype.SMALL, row.get("text", "").split("\n"))
    out = {"lines": [filmtype.spelled(one, face) for one in said], "color": f"#{row.get('color') or 'ffffff'}"}
    if not big:
        return out | {"name": filmtype.spelled(row["name"], face)}
    return out | {"at": row.get("at", "middle")} | ({"below": filmtype.ornament(max(map(len, out["lines"])))} if row.get("at", "middle") == "middle" else {})


def reels(are, git, folder=None):
    """scenes.REELS: what the preview page plays as a film. Ways are degrees from north against the clock there, and down is how steep the camera looks"""
    out, who = [], actors(git)
    starts = {n: holder for holder, those in starters(are, git) for n in those}
    three = lambda text: [round(float(one), 2) for one in text.split(",")]
    for n, (head, rows) in sorted(scenes_of(git).items()):
        moments = []
        for row in rows:
            one = {"do": row.get("do", ""), "from": float(row.get("from", 0)), "for": float(row.get("for", 0))}
            one |= {name: three(row[name]) for name in ("at", "to") if row.get(name) and row["do"] != "title"} | {name: row[name] for name in ("who", "on", "text", "play", "sound") if row.get(name)} | {name: True for name in ("run", "follow", "even") if row.get(name) == "1"}
            if one["do"] == "shot":
                way, far, pitch, high = (float(row.get(name, usual)) for name, usual in (("way", 90), ("far", 6), ("pitch", 75), ("high", 1.4)))
                one |= {"view": [way - 90, 90 - pitch, far, high], "ends": [float(row.get("to_way", way)) - 90, 90 - float(row.get("to_pitch", pitch)), float(row.get("to_far", far)), float(row.get("to_high", high))]}
            if one["do"] == "text":
                notice = notices.of_row(row["text"])
                one["shows"] = {"text": notice.text, "how": notice.how, "at": notice.at, "seconds": notice.seconds or one["for"], "color": f"#{notice.color or 'ffffff'}", "fades": f"#{notice.fades}" if notice.fades else "", "chat": False, "title": notice.title}
            if one["do"] == "title" or one["do"] == "says" and row.get("name"):
                one |= {"film": lettered_row(row)}
            if row.get("move"):
                one["move"] = MOVES.get(int(row["move"]), "")
            moments.append(one)
        spot = lambda one: [round(v, 2) for v in seen_at(git, one)]
        out.append({"name": head.get("name", f"Scene {n}"), "when": start_told(head, starts.get(n)), "lasts": float(head.get("lasts", 0)), "black": head.get("black") == "1", "bars": head.get("bars") == "1", "moments": moments, **({"letters": filmtype.for_page(folder)} if folder and any("film" in one for one in moments) else {}),
                    "actors": {str(number): spot(one) for number, one in who.items() if any(str(number) in (row.get("who"), row.get("on")) for row in rows)}})
    return out
