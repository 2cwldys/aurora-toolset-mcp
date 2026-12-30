"""The whole server on paper: its real tools, with a module that is only files. No toolset runs, no window opens, and nothing of the user's is read or changed: haks, texts, settings and notes lie
in a folder that is gone afterwards. For results that are kept (kept.py), for modules of older versions, and for whoever wants to know quickly what a wish becomes.

    with paper.opened() as module:
        print(module.call("new_area", name="Green", tileset="Rural", rooms="three cottages around a well")[0])
        module.files()   what is in the module now: {name: bytes}

Everything is made at once. With looks_first=True whatever is new is only shown, as for a user who looks at it before (rehearsal.py), and module.yes() makes it.
The game's files are those of the installed game, or made-up ones, a World: then everything is the same on every computer, and GitHub has no game.
While it is open, no tool can change a file elsewhere on this computer: it gets an Elsewhere for it, and WENT tells which one that was, also if the tool goes on.
Scripts are compiled, by the game's own compiler: it comes with the runtime. A made-up game needs an nwscript.nss for that, which says what functions there are; without one the code only goes in.
Not here is what only the toolset does: the spells of a class, and all that is set in its windows. Those tools say so. Engine."""
import contextlib
import functools
import inspect
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

import find_game  # must come before nwn.environ is used
from nwn import environ, gff, resman
from nwn.types import FileMagic
from PIL import Image, ImageDraw

import allowed
import aurora_mcp
import browser
import byfiles
import colortext
import hakbox
import modfile
import newmodule
import online
import outside
import palette
import pitfalls
import rehearsal
import settings
import shelf
import switcher
import terrain
import turns
import whole
from byfiles import NoWindow
from jobs import ENDINGS
from module_check import digest, load_gff, packed

HOME = Path(__file__).resolve().parent.parent
SCRIPTS_MADE = aurora_mcp.scripts_made  # as it is while something is only shown
NOT_COMPILED = b"NCS V1.0"  # stands where the compiled script would be


class World(NamedTuple):
    """A made-up game: what its files, its texts and the module are at the beginning"""
    files: dict = {}   # {name: bytes}
    texts: dict = {}   # {number of a text of the game: words}
    module: dict = {}  # {name: bytes}, besides what an empty module has
    others: dict = {}  # {name: {name: bytes}} of the user's other modules
    programs: dict = {}  # {the name it has in turns.run: (what has to be there, stand-in)}: a program beside the server, such as the texture upscaler. stand-in(command) -> what it prints. What has to be there
    # are folders of this project, such as "upscaler/model", and programs that are looked for by their name, such as "node". No other program is found, whatever this computer has
    beside: dict = {}  # {path in this project: bytes}: what somebody may fetch to lie beside the server, such as submodules/NWNEEGameData/nwscript/game/NAME.nss. Nothing else is there
    instead: tuple = ()  # ((a module, a name in it, what stands there as long as this world is open), ...). Never set such a thing in the function that makes a World: it would stay for all that comes later

    def with_files(self, more):
        """Another game, like this one but for these files. Never write into files: the next test gets the same World"""
        return self._replace(files={**self.files, **more})


def prints(kind, named, **fields):
    """For a World: blueprints {code: name} of one kind, each with these fields, and the palette that lists them -> {name of the file: bytes}"""
    ending, name = ENDINGS[kind], {"creature": "FirstName", "item": "LocalizedName", "trigger": "LocalizedName", "waypoint": "LocalizedName", "encounter": "LocalizedName"}.get(kind, "LocName")
    out = {f"{code}.{ending}": packed(gff.Struct(0xFFFFFFFF, **{"TemplateResRef": gff.ResRef(code), "Tag": gff.CExoString(code), name: whole.words(said), **fields}), FileMagic(f"{ending.upper()} ".encode())) for code, said in named.items()}
    rows = gff.List([gff.Struct(0, NAME=gff.CExoString(said), RESREF=gff.ResRef(code)) for code, said in named.items()])
    return out | {f"{palette.FILES[kind]}palstd.itp": packed(gff.Struct(0xFFFFFFFF, MAIN=rows), FileMagic(b"ITP "))}


class Elsewhere(Exception):
    """A tool wants to change a file that isn't the module's: a fault, no refusal"""


class Module(byfiles.Open):
    """A module in a file that nobody else sees. What the toolset does to it on the way is done to it here, too"""
    def __init__(self, module, home):
        self.home, self.scenes, self.questions = home, [], []  # what the page of the previews got, in turn: the names of its scenes, and the questions with buttons, None when one was taken away
        self.front_one = [self]  # which module is open, see another
        super().__init__(module, home / "data")

    def library(self, data):
        return pitfalls.Library(data / "known_faults.json", lambda *given, **more: "")  # nothing from the web

    def haks(self):
        """{its name: {file: bytes}} of all haks that lie there"""
        return {path.stem: hakbox.contents(path) for path in sorted((self.home / "hak").glob("*.hak"))}

    def call(self, tool, /, **values):
        """What a client gets for it: [texts and pictures]. A refusal comes as the error the client would get"""
        if not (one := aurora_mcp.mcp._tool_manager.get_tool(tool)):
            raise ValueError(f"There is no tool {tool} any more, or it never was there. Whoever took it away knows what does its work now")
        answer = one.fn(**aurora_mcp.called_so(tool, values))
        self.save()  # as with the toolset: some tools read the file of the module
        return list(answer) if isinstance(answer, (list, tuple)) else [answer]

    def yes(self):
        """The user's yes to all that is only shown so far -> what a client gets for it, or [] if nothing waits for a yes. If only their own click counts, it is that"""
        if not (one := aurora_mcp.open_wish()):
            return []
        if aurora_mcp.held.only_click():
            aurora_mcp.recipes.agree(one.number, own=True)
        return self.call("make_it", number=one.number, user_said="yes, make it")

    def on_page(self):
        """[what the page got, as it reads it], the newest one of each title"""
        return [*{one["title"]: one for one in (json.loads((aurora_mcp.page.folder / "scenes" / f"{name}.json").read_text("utf-8")) for name in self.scenes)}.values()]

    def edits(self, script):
        if not self.finds("nwscript.nss"):
            raise NoWindow("The game here has no nwscript.nss, so no script can be compiled in it")
        super().edits(script)

    @contextlib.contextmanager
    def another(self, name):
        """Meanwhile another module is open on the same computer, with the same haks and notes: a new one, or the one of this name as it was left"""
        self.save()
        path = self.home / "modules" / f"{name}.mod"
        if not path.is_file():
            newmodule.make(path)
        aurora_mcp.session = other = Module(path, self.home)
        other.front_one = self.front_one
        self.front_one[0] = other
        try:
            yield other
            other.save()
        finally:
            aurora_mcp.session = self.front_one[0] = self

    # ---- its file: there is nobody whose work could get lost ------------------------------
    def stamp(self):
        return digest(self.check.kept)

    def nothing_to_save(self, seconds=0):
        return True

    def save_often(self):
        return False

    def save(self):
        """Whoever saves wants to read the file, or hands it to a program"""
        self.close()
        return True, ""

    def close(self):
        modfile.write(self.module, self.check.kept, self.head)

    def open(self):
        self.head = modfile.read(self.module.read_bytes())
        self.check.kept = self.head.files
        self.palettes()

    def in_haks(self):
        return super().in_haks() if self.areas() else {}  # without an area the toolset has no palette

    def came(self, name, data):
        return self.opened(data) if name.endswith(".git") else data

    @staticmethod
    def opened(data):
        """The things of an area as the toolset has them once it was open: what somebody only has by its name is an empty thing from then on"""
        root, kind = load_gff(data)
        named = [part[key] for one in whole.lacking(root) for part in (one, *one.get("StoreList", ())) for key in ("Equip_ItemList", "ItemList") if key in part]
        for items in named:
            items[:] = [item if "BaseItem" in item else gff.Struct(item.struct_id, TemplateResRef=gff.ResRef(""), BaseItem=gff.Int(0), Tag=gff.CExoString("")) for item in items]
        return packed(root, kind) if named else data


class Work(byfiles.Work):
    def by_import(self, files, folder, replace, first, ours):
        """The toolset takes it, and then can't save a module that has no area yet"""
        if not self.drv.areas() and not any(name.endswith(".are") for name in files):
            raise RuntimeError(f"Built, but NOT SAVED: the toolset said: 'A module must have at least one area to be valid.' {', '.join(files)} came in before there was an area")
        super().by_import(files, folder, replace, first, ours)


class Paper(byfiles.Files):
    """It is for whoever opens a module here, so it isn't among those that a user can take"""
    name, title = "paper", "a module on paper"
    in_one_go = False  # as with the toolset: kept results, and the trips on docs/SPEED.md, show what its way makes

    def opened(self, module, data, attach=False, mouse=False):
        return Module(module, Path(data).parent)

    def jobs(self, session, tileset, fit):
        return Work(session)

    def closed(self, session, keep):
        session.close()
        return ""


Module.editor = Paper()


# ---- the program while a module on paper is open ---------------------------------------------
@functools.cache
def game():
    """The files of the installed game, without what lies in the user's own folders"""
    return resman.create(include_user=False)


def functions(entry):
    """All functions in what a library hangs up: one, or several in a tuple. Its own ones, not what the engine wraps around them to note who made something: that is the same function for all"""
    entry = inspect.unwrap(getattr(entry, "func", entry))  # functools.partial
    return [entry] if hasattr(entry, "__code__") else [one for part in entry for one in functions(part)] if isinstance(entry, (tuple, list)) else []


def ours():
    """The names in each file of this program that is loaded, {name: what it stands for}, without the tests and what runs them"""
    here = str(HOME / "aurora_mcp")
    spaces = [vars(module) for name, module in list(sys.modules.items()) if str(getattr(module, "__file__", None) or "").startswith(here) and name.split(".")[0] not in ("__main__", "paper", "kept", "digests")
              and not name.startswith("test_")]
    hung = [*(tool.do for library in shelf.SHELF.values() for tool in library.tools), *(one for hook in shelf.HOOKS.values() for entry in hook for one in functions(entry))]
    return [*{id(space): space for space in (*spaces, *(one.__globals__ for one in hung if "__file__" in one.__globals__))}.values()]  # a library.py is no module that others find


def forget():
    """What was read once and kept: another game, other haks and another language hold something else under the same names"""
    for space in (*ours(), vars(environ)):
        for value in list(space.values()):
            if hasattr(value, "cache_clear"):
                value.cache_clear()
    for made in terrain.answered:
        made.clear()


@contextlib.contextmanager
def as_before():
    """Afterwards everything that the program keeps in mind is as it was, also what was put in the place of something else"""
    things = (aurora_mcp.page, aurora_mcp.recipes, aurora_mcp.phone, aurora_mcp.follower, aurora_mcp.hold, aurora_mcp.step_before, shelf.bench)
    names = [(space, {name: value for name, value in space.items() if not name.startswith("__")}) for space in (*ours(), *map(vars, things))]
    held = {id(value): (value, list(value.items()) if isinstance(value, dict) else list(value)) for _, its in names for value in its.values() if isinstance(value, (dict, list, set))}
    outside = dict(os.environ)
    try:
        yield
    finally:
        forget()
        for now, before in names:
            now.update(before)
        for value, before in held.values():
            value.clear()
            if isinstance(value, dict):
                for key, one in before:
                    value[key] = one
            else:
                list.extend(value, before) if isinstance(value, list) else value.update(before)  # not by its own extend: a Hook would sign each function once more
        os.environ.clear()
        os.environ.update(outside)


def everywhere(old, new):
    """Puts something in the place of a function, in each file that took it by its name"""
    for space in ours():
        for name, value in list(space.items()):
            if value is old:
                space[name] = new


def told_there(tell, **what):
    """The list of all there is tells its page that it is a new one, and on paper there is none. But the hidden page that takes pictures of the previews has to hear what it shall take"""
    return tell(**what) if aurora_mcp.page.runs else None


def refused(what):
    def refuse(*given, **more):
        raise NoWindow(f"{what} on paper")
    return refuse


MAY, WENT, SHARED = [], [], []  # the folders and files that may change while a module on paper is open, what somebody wanted to change besides, and the folder for temporary files, looked up once for all


def fence(event, given):
    """Python tells what the program is about to do, and this hears it from the first module on paper on: such a hook can't be taken off again. Free are the folder of the module, and what somebody has
    made for themselves meanwhile in the folder for temporary files"""
    if not MAY or event != "os.mkdir" and event not in allowed.CHANGES:
        return
    temporary, = SHARED
    for path in allowed.CHANGES[event](*given) if event != "os.mkdir" else given[:1]:
        file = None if isinstance(path, int) else allowed.real(os.fsdecode(path))
        if file in (None, temporary) or any(allowed.inside(file, place) for place in MAY) or "__pycache__" in file.parts or str(file).lower().endswith(("\\nul", "/dev/null")):
            continue
        if file.parent == temporary and (event == "os.mkdir" or event == "open" and given[2] & os.O_EXCL) and not file.exists():
            MAY.append(file)
            continue
        WENT.append(str(file))
        raise Elsewhere(f"No tool may change {file}, which isn't the module's")


@contextlib.contextmanager
def fenced(home):
    if fence not in FENCES:
        FENCES.append(fence)
        sys.addaudithook(fence)
    SHARED[:] = [allowed.real(tempfile.gettempdir())]  # the first time it tries out whether it can write there, so before anybody listens
    MAY[:], WENT[:] = [allowed.real(home)], []
    try:
        yield
    finally:
        MAY.clear()


FENCES = []


def scripts_made(scripts, at_once=8):
    """Without a nwscript.nss nobody can compile: then the code goes in as it is"""
    if isinstance(aurora_mcp.session, rehearsal.OnStage) or aurora_mcp.now().finds("nwscript.nss"):
        return SCRIPTS_MADE(scripts, at_once)
    aurora_mcp.now().take({**{f"{name}.nss": colortext.script_file(code.replace("\r\n", "\n")) for name, code in scripts.items()}, **{f"{name}.ncs": NOT_COMPILED for name in scripts}})
    return []


def sketched(about):
    """Stands where a browser would draw a strip, see phone.Phone.strip: on the color of the light there who is in the area as bars, and what stands there as boxes, as far to the right as on the map and
    the lower the nearer to its south. The same on every computer. about: the scene as the page reads it"""
    wide, high = about["shot"]
    (west, south, _), (east, north, _) = about["size"]
    page = Image.new("RGB", (wide, high), about["light"][about["strip"].get("light", "day")]["around"])
    for thing in about.get("things", ()):
        if kind := thing.get("is"):
            x, y = (thing["at"][0] - west) / (east - west) * wide, (0.95 - 0.6 * (thing["at"][1] - south) / (north - south)) * high
            half, tall, color = (high / 40, high / 4, "#e8c08a") if kind[0] == "creature" else (high / 14, high / 9, "#7a5a3c")
            ImageDraw.Draw(page).rectangle([round(v) for v in (x - half, y - tall, x + half, y)], color)
    return page


def standing_in(world):
    """No program of this computer has to be there for a made-up game, and none is started for it: whoever starts one gets its stand-in, or hears that there is none"""
    def run(command, who, *given, **more):
        if who not in world.programs:
            raise NoWindow(f"No {who} is started for a module on paper")
        done = subprocess.CompletedProcess(command, 0, world.programs[who][1](command), "")
        done.waited = 0
        return done
    everywhere(turns.run, run)
    everywhere(turns.run_there, run)
    everywhere(outside.which, lambda *names: None)


def moved(home, world=None):
    """All that the program writes for itself goes into that folder: its data, previews, settings and permissions. world: what is installed beside the server is only there if this one has it"""
    places = {HOME / "aurora_mcp" / "agent_data": home / "data", HOME / "previews": home / "previews", HOME / "workspace": home / "workspace", HOME / "settings.txt": home / "settings.txt",
              HOME / "permissions.txt": home / "permissions.txt", aurora_mcp.DATA: home / "data", shelf.bench.data: home / "data", allowed.WORKSPACE: home / "workspace",
              settings.FILE: home / "settings.txt", allowed.FILE: home / "permissions.txt"}  # those of the last two lines lie elsewhere where tests run
    places |= {HOME / name: home / name for name in ("upscaler", "submodules", "nwntilemaker")} if world else {}
    for name in (one for those, _ in (world.programs.values() if world else ()) for one in those):
        if "/" in name:
            (home / name).mkdir(parents=True)
        else:  # no .exe: a virus scanner opens each new one
            for file in (home / "programs" / name, home / "programs" / f"{name}.cmd"):
                file.touch(0o755)
    for name, data in (world.beside if world else {}).items():
        (home / name).parent.mkdir(parents=True, exist_ok=True)
        (home / name).write_bytes(data)
    for space in (*ours(), *map(vars, (aurora_mcp.page, aurora_mcp.recipes, shelf.bench))):
        for name, path in list(space.items()):
            if isinstance(path, Path) and (here := next((place for place in places if path == place or place in path.parents), None)):
                space[name] = places[here] / path.relative_to(here)
    aurora_mcp.recipes.path = home / "data" / "stage" / aurora_mcp.recipes.path.name  # where tests have moved the data meanwhile, it lies where the data were before
    aurora_mcp.OPT_OUT, aurora_mcp.PAGE_SAID, find_game.SETTINGS = home, None, home / "settings.txt"


@contextlib.contextmanager
def opened(world=None, module=None, looks_first=False):
    """-> a Module that is open in the server. world: a made-up game, or None for the installed one. module: the path of a .mod to begin with a copy of, else it is new and empty. looks_first: whatever
    is new is only shown, until yes()"""
    with tempfile.TemporaryDirectory(prefix="paper_", ignore_cleanup_errors=True) as folder, as_before():
        home = Path(folder).resolve()
        for name in ("hak", "tlk", "modules", "data", "game", "programs"):
            (home / name).mkdir()
        for name in ("NWN_USER_DIRECTORY", "NWN_CODEPAGE", "AURORA_TRIAL_HAK"):  # the last gives the user's hak another name: nothing of the user's is here
            os.environ.pop(name, None)
        os.environ.update(NWN_HOME=str(home), NWN_LANGUAGE="en", AURORA_PREVIEW="address" if looks_first else "off", **({"NWN_ROOT": str(home / "game"), "PATH": str(home / "programs")} if world else {}))
        forget()
        moved(home, world)
        files = world.files if world else None
        everywhere(terrain.game_files, lambda: game() if files is None else files)
        everywhere(turns.game, lambda: "")  # whatever else runs on this computer, and what its owner does there, is nothing to a module on paper
        everywhere(turns.others, lambda kind: [])  # nor is who waits for the graphics card, and to look there would write beside the module
        everywhere(browser.in_the_way, lambda: "")
        everywhere(aurora_mcp.offered, lambda name, given: "")  # whether the page would ask for image help depends on what this computer has and what its owner said once
        if world:
            for where, name_, what in world.instead:
                setattr(where, name_, what)
            everywhere(palette.game_text, lambda number: world.texts.get(int(number), ""))
            standing_in(world)
            aurora_mcp.phone.strip = lambda scene, *given: sketched(aurora_mcp.page.about(scene))
        path = home / "modules" / "on_paper.mod"
        path.write_bytes(Path(module).read_bytes()) if module else newmodule.make(path)
        for name, its in (world.others if world else {}).items():
            modfile.write(home / "modules" / f"{name}.mod", its)
        aurora_mcp.session = open_one = Module(path, home)
        if world and world.module:
            open_one.take(world.module)
            open_one.close()
        now = open_one.front_one
        aurora_mcp.looks_first, rehearsal.strict = lambda: looks_first, True
        aurora_mcp.page.show = lambda scene, *given, **more: (now[0].scenes.append(scene), (None, ""))[1]  # nobody looks at it
        aurora_mcp.page.ask = lambda question, how="": now[0].questions.append(question) or ""
        aurora_mcp.page.tell = functools.partial(told_there, aurora_mcp.page.tell)
        aurora_mcp.hand = switcher.Switcher(aurora_mcp.page, aurora_mcp.phone, aurora_mcp.recipes, aurora_mcp.lock.locked)  # the one before knows what was in another module, and writes its list there
        aurora_mcp.meanwhile = lambda do: do()  # whoever looks at what was asked finds it at once
        aurora_mcp.held.SOON.update(stop=0, yes=0)  # who answers here needs no time to think
        aurora_mcp.let_go()
        aurora_mcp.hold.over()
        aurora_mcp.step_before.taken()
        aurora_mcp.scripts_made = scripts_made
        aurora_mcp.close_toolset, aurora_mcp.open_module = lambda keep_changes: now[0].close(), lambda module, **more: now[0].open()
        online.fetch = refused("Nothing is fetched from the internet")
        allowed.go_online = refused("Nobody goes to the internet")
        with fenced(home):
            yield open_one
