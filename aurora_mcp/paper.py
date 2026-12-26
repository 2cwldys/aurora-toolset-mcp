"""The whole server on paper: its real tools, with a module that is only files. No toolset runs, no window opens, and nothing of the user's is read or changed: haks, texts, settings and notes lie
in a folder that is gone afterwards. For results that are kept (kept.py), for modules of older versions, and for whoever wants to know quickly what a wish becomes.

    with paper.opened() as module:
        print(module.call("new_area", name="Green", tileset="Rural", rooms="three cottages around a well")[0])
        module.files()   what is in the module now: {name: bytes}

Everything is made at once. With looks_first=True whatever is new is only shown, as for a user who looks at it before (rehearsal.py), and module.yes() makes it.
The game's files are those of the installed game, or made-up ones, a World: then everything is the same on every computer, and GitHub has no game.
While it is open, no tool can change a file elsewhere on this computer: it gets an Elsewhere for it, and WENT tells which one that was, also if the tool goes on.
Scripts are compiled, by the game's own compiler: it comes with the runtime. A made-up game needs an nwscript.nss for that, which says what functions there are; without one the code only goes in.
Not here is what only the toolset does: hit points and spells of a class, and all that is set in its windows. Those tools say so. Engine."""
import contextlib
import functools
import inspect
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

import find_game  # must come before nwn.environ is used
from nwn import environ, erf, gff, resman
from nwn.types import FileMagic
from PIL import Image, ImageDraw

import allowed
import aurora_mcp
import browser
import compiler
import content
import creatures
import hakbox
import handover
import levels
import newmodule
import online
import outside
import palette
import pitfalls
import plans
import rehearsal
import shelf
import skills
import switcher
import terrain
import turns
import whole
from jobs import ENDINGS, Jobs
from module_check import digest, load_gff, packed, read_module
from panic import PanicKey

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


class NoWindow(AttributeError, RuntimeError):
    """A tool wants something of the toolset's windows"""


class Nobody(PanicKey):
    """Nobody presses it here, and nothing takes its time"""
    def sleep(self, seconds):
        pass


class Desk:
    """Stands where the toolset's windows would be. The only one that is there is the script editor, with one script in it"""
    fast = takes_mouse = False
    pid, panic = 1, Nobody()
    script, said, compiled = "", None, ()  # which one is open there, and what the compiler said about it

    @staticmethod
    def _find_pid():  # the tools ask whether the module is open
        return 1

    def form(self):
        return {"class": "TdlgScriptEditor" if self.script else "TfrmFrame", "title": "On paper"}

    def tabs(self):
        return [(0, [self.script], 0)] if self.script else []

    def until(self, true, seconds=0):
        return true()

    def __getattr__(self, name):
        raise NoWindow(f"This is done in a window of the toolset ({name}), and a module on paper has none")


class Module(plans.Still):
    """Stands where the driver of the toolset would, with a module in a file"""
    opening = opening_mended = started = half = damaged = asked = guarded = None  # guarded: does recorded clicks, and there is nothing to click
    halted = False

    def __init__(self, module, home):
        super().__init__(read_module(module))
        self.module, self.home, self.desktop, self.front, self.skeletons = module, home, Desk(), None, {}
        self.memory, self.log_file, self.news, self.said, self.codes, self.seen, self.replaced = skills.Memory(home / "data"), home / "data" / "actions.jsonl", [], [], {}, {}, set()
        self.pitfalls = pitfalls.Logbook(home / "data" / "pitfalls.json", pitfalls.Library(home / "data" / "known_faults.json", lambda *given, **more: ""))  # its own, and nothing from the web
        self.scenes, self.questions = [], []  # what the page of the previews got, in turn: the names of its scenes, and the questions with buttons, None when one was taken away
        self.front_one = [self]  # which module is open, see another
        vars(self.check).update(path=module, ahead={}, stale={}, fresh=set(), baseline=digest(self.check.kept))

    def files(self):
        return self.check.files()

    def stamp(self):
        """Another one after each change, for whoever follows the work"""
        return digest(self.check.kept)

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

    # ---- what tools ask the driver -------------------------------------------------------
    def front_area(self):
        return self.front or next(iter(self.areas()), None)

    def show_area(self, area):
        self.front = area

    def question(self):
        return self.asked

    def nothing_to_save(self, seconds=0):
        return True

    def save_often(self):
        return False

    def start_lost(self):
        return False

    def act(self, name, data):
        desk = self.desktop
        if name == "button" and self.asked:
            self.asked = None  # it was answered
        elif desk.script and name == "write_script":
            self.codes[data["script"].lower().removesuffix(".nss")] = data["code"]
        elif desk.script and name == "key" and data["keys"] == "f7":
            desk.said = self.compiled(desk.script, self.codes.get(desk.script, ""))
        elif desk.script and name == "button" and data["text"] == "Exit":
            desk.script = ""
        else:
            raise NoWindow(f"This is done in a window of the toolset ({name}), and a module on paper has none")
        return 0

    # ---- its scripts ---------------------------------------------------------------------
    def finds(self, name):
        """A script of the module, its haks or the game"""
        try:
            return self.check.kept.get(name.lower()) or terrain.found_file(name.lower(), content.in_module(self.check)[0])[0]
        except ValueError:
            return None

    def edits(self, script):
        """Opens it in the script editor"""
        if not self.finds("nwscript.nss"):
            raise NoWindow("This made-up game has no nwscript.nss, so no script can be compiled in it")
        self.desktop.script, self.desktop.said = script, None

    def compiled(self, script, code):
        """The code goes into the module, and the game's own compiler says what it thinks of it -> as compiler.result reads it in the toolset"""
        from nwn.nwscript import comp
        self.check.kept[f"{script}.nss"] = code.replace("\r\n", "\n").encode("cp1252", "replace")
        try:
            self.check.kept[f"{script}.ncs"] = comp.Compiler(self.finds, debug_info=False).compile(script)[0]
        except comp.CompilationError as err:
            told = re.sub(r" \[[^]]*\]", "", err.message.split("\n")[0]).strip()  # where its reading of the code stood says nothing to people
            return f"1 Errors. Script '{script}' isn't compiled", [told] if told else [], ()
        return f"0 Errors. Script '{script}' compiled successfully", [], ()

    # ---- its file ------------------------------------------------------------------------
    def save(self):
        """Whoever saves wants to read the file, or hands it to a program"""
        self.close()
        return super().save()

    def close(self):
        """The file becomes what is in here"""
        with self.module.open("wb") as handle, erf.Writer(handle, FileMagic(b"MOD ")) as out:
            for name, data in self.check.kept.items():
                out.add_file_data(name, data)

    def open(self):
        self.check.kept = read_module(self.module)
        self.palettes()

    def take(self, files):
        """Files come into the module as the toolset's import brings them: it enters new areas into its list, and lists new blueprints in the palette"""
        self.check.kept |= {name: self.opened(data) if name.endswith(".git") else data for name, data in files.items()}
        info, kind = load_gff(self.check.kept["module.ifo"])
        there = [str(one["Area_Name"]).lower() for one in info.get("Mod_Area_list", [])]
        if new := [name[:-4] for name in files if name.endswith(".are") and name[:-4] not in there]:
            info["Mod_Area_list"] = gff.List([*info.get("Mod_Area_list", []), *(gff.Struct(6, Area_Name=gff.ResRef(area)) for area in new)])
            self.check.kept["module.ifo"] = packed(info, kind)
        self.palettes()

    @staticmethod
    def opened(data):
        """The things of an area as the toolset has them once it was open: what somebody only has by its name is an empty thing from then on"""
        root, kind = load_gff(data)
        named = [part[key] for one in whole.lacking(root) for part in (one, *one.get("StoreList", ())) for key in ("Equip_ItemList", "ItemList") if key in part]
        for items in named:
            items[:] = [item if "BaseItem" in item else gff.Struct(item.struct_id, TemplateResRef=gff.ResRef(""), BaseItem=gff.Int(0), Tag=gff.CExoString("")) for item in items]
        return packed(root, kind) if named else data

    def folders(self, file):
        """The folders of a palette of the game, without what is in them -> [entries], fresh ones each time"""
        def bare(entries):
            return [gff.Struct(entry.struct_id, **{key: value for key, value in entry.items() if key != "LIST"}, **({"LIST": gff.List(bare(entry["LIST"]))} if "LIST" in entry else {}))
                    for entry in entries if "RESREF" not in entry]
        if file not in self.skeletons:
            try:
                self.skeletons[file] = load_gff(terrain.found_file(f"{file}palstd.itp")[0])[0].get("MAIN", [])
            except ValueError:  # a made-up game needs none
                self.skeletons[file] = []
        return bare(self.skeletons[file])

    def palettes(self):
        """The toolset lists the blueprints of the module and of its haks under Custom, each in the folder with its number"""
        every = {}
        for hak in reversed(content.in_module(self.check)[0]) if self.areas() else ():  # without an area the toolset has no palette
            every |= hakbox.contents(path) if (path := hakbox.hak_path(hak)).is_file() else {}
        every |= self.check.kept
        for kind, file in palette.FILES.items():
            if not (own := {name[:-4]: load_gff(data)[0] for name, data in sorted(every.items()) if name.endswith(f".{ENDINGS[kind]}")}):
                continue
            tree, by_number = self.folders(file), {}
            todo = [*tree]
            while todo:
                entry = todo.pop()
                todo += entry.get("LIST", [])
                by_number[int(entry.get("ID", -1))] = entry
            for code, fields in own.items():
                name = next((text for field in ("FirstName", "LocName", "LocalizedName") for text in getattr(fields.get(field), "entries", {}).values()), code)
                row = gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef(code), **({"CR": gff.Float(fields.get("ChallengeRating", 0))} if kind == "creature" else {}))
                if folder := by_number.get(int(fields.get("PaletteID", -1))):
                    folder["LIST"] = gff.List([*folder.get("LIST", []), row])
                elif not {*by_number} - {-1}:  # the palette of a made-up game may have no folders. Else the toolset shows it nowhere, and says nothing
                    tree.append(row)
            self.check.kept[f"{file}palcus.itp"] = packed(gff.Struct(0xFFFFFFFF, MAIN=gff.List(tree)), FileMagic(b"ITP "))


class Work(plans.Plan):
    """The jobs in such a module: a Plan puts into the files what the toolset would click together, and all else is done as in the toolset"""
    haks, place, furnish, begin, fitted_out, furnished, resize, bring_in, start, start_in, add_haks = (
        getattr(Jobs, name) for name in ("haks", "place", "furnish", "begin", "fitted_out", "furnished", "resize", "bring_in", "start", "start_in", "add_haks"))

    def __init__(self, module):
        super().__init__(tileset=aurora_mcp.tileset_named)
        self.drv, self.desk = module, module.desktop

    def do(self, name, **data):
        self.drv.act(name, data)

    def add(self, area, kind, fields, at, turn):
        """With a click the toolset puts a whole thing there, and all that it wears or holds is whole, too"""
        super().add(area, kind, whole.with_things(fields, whole.finder(self.drv.check.kept, tuple(self.haks()))), at, turn)

    def people(self, wanted, look=False, more=None):
        done = super().people(wanted)
        if more:
            self.bring_in(more)
        return done

    def trained(self, later, ready, files, look=False, go_on=False):
        """The classes, and the feats that come with them: which ones the toolset's window would have chosen doesn't matter"""
        settle, before = levels.Feats(self.haks()), {code: load_gff(self.drv.check.kept[f"{code}.utc"])[0] for code, left, climb, *_ in later if left is not None and climb}
        out = super().trained(later, ready, files, look, go_on)
        for code, _, climb, *_ in later:
            if code in before:
                fields, kind = load_gff(self.drv.check.kept[f"{code}.utc"])
                fields["FeatList"] = creatures.feat_list(settle.settled(before[code], fields, climb))
                self.drv.check.kept[f"{code}.utc"] = packed(fields, kind)
        return out

    def by_import(self, files, folder, replace, first, ours):
        """Without replace nothing that is there becomes another. Of our own somebody only wants the palettes read anew then, the work of others comes in"""
        if not self.drv.areas() and not any(name.endswith(".are") for name in files):
            raise RuntimeError(f"Built, but NOT SAVED: the toolset said: 'A module must have at least one area to be valid.' {', '.join(files)} came in before there was an area")
        self.drv.take(files if replace else {} if ours else {name: data for name, data in files.items() if name not in self.drv.check.kept})

    def handed(self, files):
        self.drv.take(files)

    def taken_in(self, area, made, start=None):
        self.drv.take(made)
        if start:
            self.start_at(area, *start)
        return []

    def renewed(self, between=None):
        self.drv.close()
        if between:
            between()
        self.drv.open()

    def start_at(self, area, x, y, facing=0.0):
        info, kind = load_gff(self.drv.check.kept["module.ifo"])
        info["Mod_Entry_Area"] = gff.ResRef(area)
        for name, value in zip(("X", "Y", "Z", "Dir_X", "Dir_Y"), (x, y, self.on_ground(area, x, y), -math.sin(math.radians(facing)), math.cos(math.radians(facing)))):
            info[f"Mod_Entry_{name}"] = gff.Float(value)
        self.drv.check.kept["module.ifo"] = packed(info, kind)

    def haks_by_window(self, new, there, on_top):
        info, kind = load_gff(self.drv.check.kept["module.ifo"])
        info["Mod_HakList"] = gff.List([gff.Struct(8, Mod_Hak=gff.CExoString(hak)) for hak in (new + there if on_top else there + new)])
        self.drv.check.kept["module.ifo"] = packed(info, kind)
        self.drv.palettes()

    def choose_blueprint(self, kind, what, then=None):
        """Only one of its commands can be done to files: all copies become like their blueprint"""
        if then != "Update Instances":
            raise NoWindow(f"{what} would be changed in a window of the toolset, and a module on paper has none. preview(tool=\"edit_blueprint\", values={{...}}) works")
        from jobs import NOT_COPIED, copies_in
        new = load_gff(self.drv.check.kept[f"{what}.{ENDINGS[kind]}"])[0]
        for name in [one for one in self.drv.check.kept if one.endswith(".git")]:
            root, form = load_gff(self.drv.check.kept[name])
            for its_kind, entry in copies_in(root):
                if its_kind == kind and str(entry.get("TemplateResRef") or entry.get("ResRef") or "").lower() == what:
                    entry.update({key: value for key, value in new.items() if key not in NOT_COPIED - {"Equip_ItemList"}})
            self.drv.check.kept[name] = packed(root, form)
        self.drv.asked = "", "Finished updating", ["OK"]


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
    aurora_mcp.now().take({**{f"{name}.nss": code.replace("\r\n", "\n").encode("cp1252", "replace") for name, code in scripts.items()}, **{f"{name}.ncs": NOT_COMPILED for name in scripts}})
    return []


def sketched(about):
    """Stands where a browser would draw a strip, see phone.Phone.strip: on the color of the light there who is in the area as bars, and what stands there as boxes, as far to the right as on the map and
    the lower the nearer to its south. The same on every computer. about: the scene as the page reads it"""
    wide, high = about["shot"]
    (west, south, _), (east, north, _) = about["size"]
    page = Image.new("RGB", (wide, high), about["light"][about["strip"].get("light", "day")]["around"])
    for thing in about["things"]:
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
              HOME / "permissions.txt": home / "permissions.txt", aurora_mcp.DATA: home / "data", shelf.bench.data: home / "data", allowed.WORKSPACE: home / "workspace"}  # the last three lie elsewhere where tests run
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
            with (home / "modules" / f"{name}.mod").open("wb") as handle, erf.Writer(handle, FileMagic(b"MOD ")) as out:
                for file, data in its.items():
                    out.add_file_data(file, data)
        aurora_mcp.session = open_one = Module(path, home)
        if world and world.module:
            open_one.take(world.module)
            open_one.close()
        staged, now = aurora_mcp.jobs, open_one.front_one  # while something is only shown, its own jobs do it
        aurora_mcp.jobs = lambda: staged() if isinstance(aurora_mcp.session, rehearsal.OnStage) else Work(now[0])
        aurora_mcp.looks_first, rehearsal.strict = lambda: looks_first, True
        aurora_mcp.shown = lambda text, pause=0, near=False: [text]
        aurora_mcp.page.show = lambda scene, *given, **more: (now[0].scenes.append(scene), (None, ""))[1]  # nobody looks at it
        aurora_mcp.page.ask = lambda question, how="": now[0].questions.append(question) or ""
        aurora_mcp.page.tell = functools.partial(told_there, aurora_mcp.page.tell)
        aurora_mcp.hand = switcher.Switcher(aurora_mcp.page, aurora_mcp.phone, aurora_mcp.recipes, aurora_mcp.lock.locked)  # the one before knows what was in another module, and writes its list there
        aurora_mcp.meanwhile = lambda do: do()  # whoever looks at what was asked finds it at once
        aurora_mcp.held.SOON.update(stop=0, yes=0)  # who answers here needs no time to think
        aurora_mcp.let_go()
        aurora_mcp.hold.over()
        aurora_mcp.step_before.taken()
        aurora_mcp.scripts_made, aurora_mcp.open_script = scripts_made, lambda script: now[0].edits(script)
        compiler.result = lambda pid, script, within=15, before=(): now[0].desktop.said
        aurora_mcp.close_toolset, aurora_mcp.open_module = lambda keep_changes: now[0].close(), lambda module, **more: now[0].open()
        handover.folder_of, handover.put = lambda *given: now[0], lambda place, new: place.take(new)
        online.fetch = refused("Nothing is fetched from the internet")
        allowed.go_online = refused("Nobody goes to the internet")
        with fenced(home):
            yield open_one
