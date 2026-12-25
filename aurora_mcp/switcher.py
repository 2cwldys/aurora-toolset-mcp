"""Everything at hand on the preview page: a list of all that the open module has, by tabs, and a click draws it. No agent is asked, and nothing of it is said in the talk.

The page asks (browser.Browser.wants), a thread of its own answers. It reads the files that were saved last, and what is only shown so far, never the toolset. The small pictures come from the pages
themselves, and from a hidden one that takes them one after the other while nothing else is in work. All of it is kept in the folder of the page, so it is there again tomorrow.

What there is to list comes from Kinds. The engine has areas, people and things; libraries bring theirs with the hook SHOWS."""
import hashlib
import itertools
import json
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Callable, NamedTuple

from PIL import Image

import browser
import content
import flags
import following
import plans
import scenes
import stage
import tilebook
import tryout
import turns
from module_check import LISTS, ModuleCheck, load_gff, plain
from shelf import Hook

SMALL = 240, 160  # dots of a small picture
CALM = 3  # seconds after a tool, before a small picture is taken
IDLE = 20  # seconds without a small picture to take, after which the hidden page is closed
RESTS = 1.0  # after each piece of work for a small picture, as long as that took
LOOKED_AT = {"utc": "person", "uti": "thing", "utp": "thing", "utd": "thing"}  # blueprints that one can look at
PLACED = {"creature": "utc", "placeable": "utp", "door": "utd"}  # what is listed as well if only the game has its blueprint
ENDINGS = {**PLACED, "item": "uti", "sound": "uts", "store": "utm", "trigger": "utt", "waypoint": "utw", "encounter": "ute"}
GROUPS = "Newest", "Placed", "Only in the palette", "All the others"
NEWEST, IN_USE, UNUSED, OTHERS = range(4)
FRESH = 20  # rows of a tab that stand above the alphabet, because they are new or look different
FORM = 2  # of what About keeps: another number, and all is read anew


class Row(NamedTuple):
    """Something in the list"""
    code: str
    title: str
    said: str  # a few words below it. The engine adds where it stands
    look: object  # bytes or text that is another when it looks different
    where: object = None  # the areas where it stands, () for one that lies only in the palette, None if that is no question. The engine finds it for a code that is a file, like "crows.uts"


class Kind(NamedTuple):
    """What a tab holds, or a part of it"""
    name: str  # "spell"
    tab: str  # "Spells". Kinds of the same tab stand together
    none: str  # what an empty tab says: "No spell of your own yet. Ask for one: ..."
    rows: Callable  # rows(files, haks, find) -> [Row]. files: {name: bytes} of the module as it was saved, with what is only shown so far; find(file): its bytes, also from the haks and the game, or None
    drawn: Callable  # drawn(on, code, title, **more) -> the id of its scene. on: a scenes.Stage; more goes into on.together(...), on.listen(...) or on.written(...)
    drawable: bool = True  # whether it has a small picture


SHOWS = Hook("switcher.SHOWS", tools=False)  # Kinds of libraries


class Halted(Exception):
    """Something more important began"""


class Gentle(scenes.Stage):
    """Draws only while nobody needs the computer: what is done so far is kept, and it goes on there"""
    rests = staticmethod(lambda: None)

    def model(self, *given, **more):
        self.rests()
        return super().model(*given, **more)


def digest(*parts):
    return hashlib.sha1(b"\0".join(part if isinstance(part, bytes) else str(part).encode() for part in parts)).hexdigest()[:20]


def counted(many, word):
    return f"{many} {word}{'' if many == 1 else 's'}"


def listed(names, most=2):
    """Harbor, Old Mill and 3 more"""
    names = [*names]
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def borne(entry):
    """The codes of what somebody wears or carries, a chest holds or a store sells"""
    for field in ("Equip_ItemList", "ItemList", "StoreList"):
        for one in entry.get(field, ()):
            if field == "StoreList":
                yield from borne(one)
            elif code := str(one.get("EquippedRes") or one.get("InventoryRes") or one.get("TemplateResRef") or "").lower():
                yield code


class About:
    """What the list says about a file, read once for each state of it"""
    def __init__(self, path):
        self.path = path
        try:
            self.known = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            self.known = {}
        self.used, self.fresh = {}, False

    def of(self, name, data):
        key = digest(FORM, name[-3:], data)
        if key not in self.known:
            self.known[key], self.fresh = self.read(name, data), True
        self.used[key] = self.known[key]
        return self.known[key]

    def read(self, name, data):
        try:
            fields = load_gff(data)[0]
        except Exception:  # a broken one is no reason to list nothing
            return {}
        if name.endswith(".are"):
            return {"title": plain(fields.get("Name", "")) or name[:-4], "size": [int(fields.get("Width", 0)), int(fields.get("Height", 0))]}
        if name.endswith(".git"):
            stands, bears = Counter(), Counter()
            for field in LISTS:
                for entry in fields.get(field, ()):
                    title = scenes.palette_name(entry)
                    stands[LISTS[field], str(entry.get("TemplateResRef") or "").lower(), title] += 1
                    bears.update((code, title) for code in borne(entry))
            return {"stands": [[*key, many] for key, many in stands.items()], "bears": [[*key, many] for key, many in bears.items()]}
        level = sum(int(one.get("ClassLevel", 0)) for one in fields.get("ClassList", ())) if name.endswith(".utc") else 0
        return {"title": scenes.palette_name(fields), **({"level": level} if level else {})}

    def keep(self):
        """Forgets what nothing used, so that it doesn't grow for ever"""
        if self.fresh:
            stage.keep(self.path, json.dumps(self.used if len(self.known) > 20000 else self.known, ensure_ascii=False), same=False)
            self.fresh = False


# ---- what the engine lists ------------------------------------------------------------------------------------------------
def areas(files, about):
    for name in sorted(files):
        if name.endswith(".are"):
            code, said = name[:-4], about.of(name, files[name])
            git = files.get(f"{code}.git", b"")
            people = sum(many for kind, _, _, many in (about.of(f"{code}.git", git) if git else {}).get("stands", ()) if kind == "creature")
            size = said.get("size", [0, 0])
            yield Row(code, said.get("title") or code, f"{size[0]} × {size[1]} tiles" + (f", {counted(people, 'creature')}" if people else ""), digest(files[name], git))


class Places:
    """Where all that has a file stands: {"crows.uts": {area: how often}}, the same for who has it, and its name there"""
    def __init__(self, files, about):
        self.stand, self.who, self.names = {}, {}, {}
        for name in sorted(files):
            if name.endswith(".git"):
                area = about.of(f"{name[:-4]}.are", files[f"{name[:-4]}.are"]).get("title") or name[:-4] if f"{name[:-4]}.are" in files else name[:-4]
                said = about.of(name, files[name])
                for kind, code, title, many in said.get("stands", ()):
                    if code:
                        self.stand.setdefault(f"{code}.{ENDINGS[kind]}", Counter())[area] += many
                        self.names.setdefault(f"{code}.{ENDINGS[kind]}", title)
                for code, title, many in said.get("bears", ()):
                    self.who.setdefault(f"{code}.uti", Counter())[title] += many

    def of(self, row):
        """The same row with where it stands, if that is a question"""
        if row.where is not None or "." not in row.code:
            return row
        most = 1 if row.said else 2  # it is one line
        areas, who = self.stand.get(row.code, {}), self.who.get(row.code, {})
        words = ", ".join(filter(None, (row.said, f"in {listed(areas, most)}" if areas else f"with {listed(who, most)}" if who else "")))
        return row._replace(said=words[:1].upper() + words[1:], where=(*areas, *who))


def blueprints(files, about, places):
    """[(kind, Row)] of all that the module has in its palette, and of what stands in its areas and comes from the game"""
    for name in sorted(files):
        if (kind := LOOKED_AT.get(name[-3:])) and name[-4] == ".":
            said = about.of(name, files[name])
            yield kind, Row(name, said.get("title") or name[:-4], f"Level {said['level']}" if said.get("level") else "", files[name])
    for name in sorted(places.stand):
        if name[-3:] in PLACED.values() and name not in files:
            yield LOOKED_AT[name[-3:]], Row(name, places.names[name] or name[:-4], "From the game", f"game {name}")


class Switcher:
    """page: a browser.Browser, camera: a phone.Phone, whose hidden page takes the small pictures, busy: whether a tool works, recipes: a browser.Recipes"""
    def __init__(self, page, camera, recipes, busy=lambda: False):
        self.page, self.camera, self.recipes, self.busy = page, camera, recipes, busy
        self.turn, self.thread = threading.Condition(), None
        self.wants, self.near = [], []  # what the page asked for, and the keys of the rows that are seen there
        self.state, self.stamp, self.worked = None, None, 0.0  # what was saved last, and when a tool was done
        self.rows, self.there = {}, set()  # {key: (Kind, Row, look, whether it is only shown so far)}, and the looks that have a small picture
        self.made, self.shows = {}, {}  # {what it was drawn from: the id of its scene}, {the id of a scene: (key, look)}
        self.numbers, self.trouble, self.skipped, self.drawing = itertools.count(1), "", set(), ""  # drawing: the key of the row whose small picture is in work
        self.about = None
        page.wants, page.pictured = self.wanted, self.pictured

    @property
    def folder(self):
        return self.page.folder / "switch"

    # ---- told by the tools ------------------------------------------------------------------------------------------------
    def after(self, driver, haks=lambda: (), wish=None):
        """After a step, and when the page opens. Costs nothing without a page or if nothing is another"""
        self.worked = time.time()
        if not self.page.runs:
            return
        module = driver.module if driver and driver.module.exists() else None
        stamp = (str(module), driver.stamp() if module else None, (wish.number, len(wish.steps)) if wish else None, len(self.recipes.all()))
        if stamp == self.stamp:
            return
        files = driver.check.files() if module else {}  # read here and not in the thread: the toolset must never find its file in use
        new = {"module": str(module) if module else "", "files": files, "haks": tuple(haks()) if module else (), "changes": dict(wish.changes) if wish else {}, "tried": dict(wish.files) if wish else {},
               "over": wish.over if wish else "", "number": wish.number if wish else 0, "open": bool(module)}
        self.state, self.stamp = new, stamp
        self.ask({"list": True})

    def wanted(self, what):
        """What the page asks for"""
        if not isinstance(what, dict):
            return
        if isinstance(near := what.get("near"), list):
            self.near = [str(key) for key in near[:40]]
        if what.get("list") or isinstance(what.get("draw"), str):
            self.ask(what)
        else:
            self.ask(None)

    def ask(self, what):
        with self.turn:
            if what and what.get("draw"):
                self.wants = [one for one in self.wants if not (one.get("draw") and one.get("ask") == what.get("ask"))]  # who goes on with the arrows wants only the last one
            if what and what not in self.wants:
                self.wants.append(what)
            self.turn.notify()
        if not self.thread or not self.thread.is_alive():
            self.thread = threading.Thread(target=self.work, daemon=True)
            self.thread.start()

    # ---- the thread ---------------------------------------------------------------------------------------------------------
    def work(self):
        idle = 0.0
        while True:
            with self.turn:
                if not self.wants:
                    self.turn.wait(1 if self.smalls_wait() or idle else None)
                what = self.wants.pop(next((n for n, one in enumerate(self.wants) if one.get("draw")), 0)) if self.wants else None  # a click goes first
            try:
                if what and what.get("draw"):
                    self.draw(str(what["draw"]), str(what.get("ask") or "")[:40])
                elif what:
                    self.list()
                elif self.may() and turns.quiet() and (key := self.next_small()):
                    idle = time.time()
                    self.small(key)
                elif idle and time.time() - idle > IDLE:
                    idle = 0.0
                    self.camera.rest()
                self.trouble = ""
            except Halted:
                pass
            except Exception as err:  # nothing that is built depends on this list
                self.trouble = f"{type(err).__name__}: {err}"

    # ---- the list -------------------------------------------------------------------------------------------------------------
    def files(self, state):
        return {**state["files"], **state["changes"]}

    def kinds(self):
        own = [Kind("area", "Areas", "No area yet. Say to your agent: \"a small fishing village\".", None, self.area_drawn),
               Kind("person", "People and creatures", "Nobody yet. Say to your agent: \"an old dwarf guard with a red beard\".", None, self.blueprint_drawn),
               Kind("thing", "Items and things", "Nothing of your own yet. Say to your agent: \"a rusty sword with a green glow\".", None, self.blueprint_drawn)]
        return [*own, *SHOWS]

    def list(self):
        """Writes the list for the page, and tells it"""
        state = self.state = self.state or self.last_time()
        self.folder.mkdir(parents=True, exist_ok=True)
        self.about = self.about or About(self.folder / "about.json")
        files, on = self.files(state), self.on(state)
        kinds, found, places = self.kinds(), [], Places(files, self.about)
        engine = {kind.name: kind for kind in kinds[:3]}
        found += [(engine["area"], row) for row in areas(files, self.about)]
        found += [(engine[kind], row) for kind, row in blueprints(files, self.about, places)]
        for kind in kinds[3:]:
            try:
                found += [(kind, row) for row in kind.rows(files, on.haks, on.pictures.find)]
            except (ValueError, KeyError, IndexError, OSError):  # a table or hak that is missing: the rest is listed
                pass
        self.about.keep()
        since = self.since(state["module"], {f"{kind.name}:{row.code}": digest(kind.name, row.look) for kind, row in found})
        rows, tabs = {}, list(dict.fromkeys(kind.tab for kind in kinds))
        for kind, row in found:
            rows[f"{kind.name}:{row.code}"] = kind, places.of(row), digest(kind.name, row.look), self.only_shown(kind, row, state)
        there = self.there = {path.stem for path in self.folder.glob("*.jpg")}
        fresh = {key for tab in tabs for key in sorted((key for key, (kind, _, _, shown) in rows.items() if kind.tab == tab and (since[key] or shown)), key=lambda key: -since[key])[:FRESH]}
        same = Counter((kind.tab, row.title.lower()) for kind, row, _, _ in rows.values())  # who shares a name is told apart by the file
        out = []
        for key, (kind, row, look, shown) in rows.items():
            group = NEWEST if key in fresh else OTHERS if row.where is None else IN_USE if row.where else UNUSED
            out.append([key, tabs.index(kind.tab), row.title, row.said, group, look if look in there else "", 1 if shown else 0, "" if kind.drawable else kind.name, row.code.partition(".")[0] if same[kind.tab, row.title.lower()] > 1 else ""])
        out.sort(key=lambda row: (row[4], -since[row[0]] if row[4] == NEWEST else 0, row[2].lower(), row[0]))
        self.rows = {row[0]: rows[row[0]] for row in out}
        nones = {kind.tab: kind.none for kind in reversed(kinds)}
        stage.keep(self.folder / "list.json", json.dumps({
            "module": Path(state["module"]).name, "open": state["open"], "groups": GROUPS, "tabs": [*([tab, nones[tab]] for tab in tabs), ["Previews", "Nothing waits for your yes."]],
            "rows": [*out, *([key, len(tabs), *more] for key, *more in self.previews(state))]}, ensure_ascii=False), same=False)
        self.page.tell(list=next(self.numbers))

    def only_shown(self, kind, row, state):
        if not state["changes"]:
            return False
        names = (row.code,) if "." in row.code else (f"{row.code}.are", f"{row.code}.git") if kind.name == "area" else ()
        return any(name in state["changes"] for name in names)

    def previews(self, state):
        """[[key, title, words, group, small picture, 1, "", ""]] of what the user has not said yes to, the newest first"""
        out = []
        for one in reversed(self.recipes.all()):
            if one.get("made"):
                continue
            for scene in dict.fromkeys(reversed([*one.get("scenes", ()), one["scene"]])):
                try:
                    about = json.loads(flags.file_of(self.page.folder, scene).read_text("utf-8"))
                except (OSError, ValueError):  # tidied away
                    continue
                if about.get("state") == "preview":
                    out.append([f"scene:{scene}", about["title"], f"Preview {one['number']}" + (", asked just now" if one["number"] == state["number"] else ""), OTHERS, scene if self.shrunk(self.page.folder / "shots" / f"{scene}.jpg", scene) else "", 1, "", ""])
        return out

    def since(self, module, looks):
        """{key: when it began to look like that}, 0 for what was there when the list saw this module first"""
        path = self.folder / "since.json"
        try:
            has = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            has = {}
        before, now = has.get("modules", {}).get(module), int(time.time())
        old = before or {}
        new = {key: old[key] if old.get(key, [""])[0] == look else [look, now if before is not None else 0] for key, look in looks.items()}
        if module and (new != before or has.get("last") != module):
            others = [*(name for name in has.get("modules", {}) if name != module)][-9:]
            stage.keep(path, json.dumps({"last": module, "modules": {**{name: has["modules"][name] for name in others}, module: new}}), same=False)
        return {key: when for key, (_, when) in new.items()}

    def last_time(self):
        """The module of the last time, as it was saved, while none is open"""
        empty = {"module": "", "files": {}, "haks": (), "changes": {}, "tried": {}, "over": "", "number": 0, "open": False}
        try:
            path = Path(json.loads((self.folder / "since.json").read_text("utf-8"))["last"])
            check = ModuleCheck(path)
            return {**empty, "module": str(path), "files": check.files(), "haks": tuple(content.in_module(check)[0])} if path.is_file() else empty
        except (OSError, ValueError, KeyError, RuntimeError):
            return empty

    # ---- drawing ----------------------------------------------------------------------------------------------------------------
    def on(self, state, kind=scenes.Stage):
        haks = tuple(filter(None, (state["over"], *state["haks"])))
        return kind(self.page.folder, haks, state["tried"], self.files(state))

    def mark(self, look, state, shown):
        """What a scene is good for: another hak may have changed its models"""
        return digest(look, tilebook.stamps(state["haks"]), state["number"] if shown else "")

    def scene_of(self, key, gently=None):
        """-> the id of the scene that shows it, a new one only if there is none yet"""
        kind, row, look, shown = self.rows[key]
        state = self.state
        mark = self.mark(look, state, shown)
        if (had := self.made.get(mark)) and flags.file_of(self.page.folder, had).is_file():
            return had
        on = self.on(state, Gentle if gently else scenes.Stage)
        if gently:
            on.rests = gently
        more = {"state": "preview", "number": state["number"]} if shown else {"state": "saved", "where": Path(state["module"]).name}
        scene = kind.drawn(on, row.code, row.title, **more, picked=f"{kind.tab}: {row.title}")
        self.made[mark], self.shows[scene] = scene, (key, look)
        return scene

    def area_drawn(self, on, code, title, **more):
        plan = plans.Plan(on.own, on.haks)
        found, (are, git) = plan.tileset(code), (load_gff(on.own[f"{code}.{ending}"])[0] for ending in ("are", "git"))
        rooms = {"rooms": following.rooms_of(plan, code)} if found.interior else {}
        return on.area(code, title, are, git, found, person=on.person(), **rooms, **more)

    def blueprint_drawn(self, on, code, title, **more):
        fields = on.fields(code)
        if fields is None:
            raise ValueError(f"{code} is nowhere")
        return on.together(code[:-4], title, tryout.pieces(on, code[-3:], fields, title, both=True), **more)

    def draw(self, key, ask):
        """The page that asked shows it, the others stay as they are"""
        try:
            if key not in self.rows:
                self.list()
            if key not in self.rows:
                raise ValueError("It is not there any more")
            self.page.tell(picked=self.scene_of(key), key=key, ask=ask)
        except (ValueError, KeyError, IndexError, OSError, RuntimeError) as err:
            self.page.tell(lost=f"{self.rows[key][1].title if key in self.rows else 'This'} can't be shown: {str(err)[:160]}", key=key, ask=ask)

    # ---- small pictures ----------------------------------------------------------------------------------------------------------
    def shrunk(self, path, name, anew=False):
        """Makes a small picture of a large one -> whether there is one"""
        small = self.folder / f"{name}.jpg"
        if small.is_file() and not anew:
            return True
        try:
            with Image.open(path) as page:
                page = page.convert("RGB")
        except (OSError, ValueError):
            return False
        wide, high = page.size
        part = min(wide / SMALL[0], high / SMALL[1])
        left, top = (wide - SMALL[0] * part) / 2, (high - SMALL[1] * part) / 2
        page.resize(SMALL, Image.Resampling.LANCZOS, (left, top, wide - left, high - top)).save(small, "JPEG", quality=80)
        self.there.add(name)
        return True

    def pictured(self, scene, path):
        """A page has drawn a scene: if it shows something of the list, that has its small picture now"""
        if scene in self.shows:
            key, look = self.shows[scene]
        else:
            about = self.page.about(scene)
            key = f"area:{about.get('area')}"
            if about.get("state") not in ("live", "saved") or key not in self.rows:
                return
            look = self.rows[key][2]
        self.folder.mkdir(parents=True, exist_ok=True)
        if self.shrunk(path, look, anew=True):
            self.page.tell(small={key: look})

    @property
    def seen(self):
        """Whether somebody looks: at the page, or at the one for the phone"""
        return self.page.watched or self.camera.on

    def smalls_wait(self):
        return self.page.runs and self.seen and self.next_small()

    def next_small(self):
        """The key of a row without a small picture: first what the user has before them, then the newest"""
        return next((key for key in (*self.near, *self.rows) if self.lacks(key)), None)

    def lacks(self, key):
        return key in self.rows and self.rows[key][0].drawable and (key, self.rows[key][2]) not in self.skipped and self.rows[key][2] not in self.there

    def passed(self):
        """Whether the user has scrolled on from what is being drawn, and others are before them now: an area can take long. What is done of it is kept"""
        return self.drawing not in self.near and any(map(self.lacks, self.near))

    def may(self):
        """Whether nobody needs the computer now: no tool works or was just done, somebody looks at the page, no game runs, and nothing else fills the screen"""
        return not self.busy() and time.time() - self.worked > CALM and self.seen and not self.wants and browser.in_the_way() not in (browser.BUSY[2], browser.BUSY[3], browser.BUSY[4]) and not turns.game()

    def rests(self):
        """Between two models: gives way at once, else works only half of the time"""
        now = time.time()
        time.sleep(min(2, max(0.01, (now - self.began) * RESTS)))
        self.began = time.time()
        if not self.may() or self.passed():
            raise Halted

    def small(self, key):
        look, self.began, self.drawing = self.rows[key][2], time.time(), key
        try:
            scene = self.scene_of(key, gently=self.rests)
            self.rests()
            self.shrunk(self.camera.small(scene), look)
        except Halted:
            raise
        except Exception:  # it has no look, or can't be drawn: a click tells why
            self.skipped.add((key, look))
            return
        self.page.tell(small={key: look})
        self.rests()
