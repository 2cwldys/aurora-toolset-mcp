"""The editor for files: it needs no toolset at all. The module that is open is its files, held in here. The jobs change these and saving writes them into the module, so nothing is clicked and nothing has
to be drawn.

    Files    the Editor (editors.py), which a user takes with the setting "editor: files", or gets where the Aurora toolset isn't
    Open     the Session: a module that is open
    Work     its jobs: a Plan writes what the Aurora toolset would click together, and all else is done as there

The module on paper is made from it (paper.py), for wishes that are only tried. Whoever makes one more says how a file is written (Open.written) and how a script is compiled (Open.compiled), if it does
that its own way. See "Editors" in docs/ENGINE.md. Engine."""
import contextlib
import functools
import math
import os
import re
import time
from pathlib import Path
from typing import NamedTuple

import find_game  # noqa: F401  (must come before nwn.environ is used)
from nwn import gff
from nwn.types import FileMagic

import colortext
import content
import copies
import editors
import footprint
import hakbox
import modfile
import nextdoor
import online
import palette
import pitfalls
import plans
import sheets
import skills
import stage
import terrain
import tilebook
import walk
import whole
import wholescript
from jobs import ENDINGS, Jobs
from module_check import digest, load_gff, packed
from panic import PanicKey
from roomsense import Known

KIND_OF = {ending: kind for kind, ending in ENDINGS.items()}  # of the files that a palette lists
INCLUDES = re.compile(r'^\s*#include\s+"(\w+)"', re.M | re.I)
PIECES = "each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing"
DRAWS = 'area_map("AREA", picture_too=true) shows the area, place puts things at their meters, and shape_terrain changes the ground'
SEEN = 'preview(area="AREA > way in") shows it as a player sees it'
INSTEAD = {  # each tool that works in a window: what does its work in here
    "click": PIECES, "drag": PIECES, "scroll": PIECES, "type_text": PIECES, "press_key": PIECES, "choose_popup": PIECES, "press_button": PIECES, "choose_tab": PIECES,
    "choose_menu": 'save_module() saves, set_properties("module", {...}) and set_properties("area NAME", {...}) change what stands in its windows for settings, and ' + PIECES,
    "choose_item": 'place("AREA", [{"kind": "placeable", "what": "Barrel", "x": 12, "y": 8}]) puts something there, and edit_blueprint("NAME", values={...}) changes a blueprint',
    "set_field": 'set_properties("AREA > TAG", {"SETTING": "VALUE"}) and edit_blueprint("NAME", values={"SETTING": "VALUE"}) set it by its name',
    "choose_cell": 'edit_blueprint("NAME", values={"Discipline": 8, "Dodge": true}) sets skills and feats by their names',
    "set_parameters": 'write_conversation takes them with the line of a conversation: "if_values" and "do_values"',
    "pick_color": 'edit_blueprint("NAME", values={"Skin": "red", "Cloth 1": 22}) takes words and numbers',
    "choose_file": 'install_custom_content("THE PATH", into_module=true) brings a file in',
    "read_form": 'inspect_module("NAME.utc") shows all that is set',
    "read_lists": 'find_blueprints("creature", "guard") lists blueprints, and inspect_module() what is in the module',
    "read_table": 'inspect_module("NAME.utc") shows skills and feats, and read_2da("feat", "dodge") the tables of the game',
    "read_choices": 'a value that edit_blueprint or set_properties doesn\'t know is answered with those there are, and read_2da("appearance", "wolf") looks them up',
    "list_controls": "inspect_module() lists what is in the module",
    "move_camera": DRAWS, "fit_view": DRAWS, "calibrate_view": DRAWS, "click_world": DRAWS, "save_preview": SEEN, "start_recording": SEEN, "stop_recording": SEEN,
}
for step, its_tool in {"type": "type_text", "key": "press_key", "menu": "choose_menu", "popup": "choose_popup", "choose": "choose_item", "tab": "choose_tab", "button": "press_button", "cell": "choose_cell",
                       "field": "set_field", "camera": "move_camera"}.items():
    INSTEAD[step] = INSTEAD[its_tool]  # so they are called as steps of do_steps


STEPS = 200  # so many can be undone


class Step(NamedTuple):
    """What one call has changed, to be undone and done again"""
    call: float   # which one it was, for one call may save more than once
    words: str    # what it was about
    before: dict  # {file: its bytes, or None where there was none}
    after: dict
    order: tuple  # (the names of all files before, and after), for the module becomes the same to the last byte
    head: tuple   # what else stood in the file, before and after


class NoWindow(AttributeError, RuntimeError):
    """A tool wants something of the toolset's windows"""


class Nobody(PanicKey):
    """Nobody presses it here, and nothing takes its time"""
    def sleep(self, seconds):
        pass


class Desk:
    """Stands where the windows of an editor would be. The only one that is there is the script editor, with one script in it"""
    fast, takes_mouse, shielded = False, False, True  # nobody's mouse is touched
    pid, panic = 1, Nobody()
    script, said, compiled = "", None, ()  # which one is open there, and what the compiler said about it

    def __init__(self, owner):
        self.owner = owner  # who has no windows, in the middle of a sentence

    def form(self):
        return {"class": "TdlgScriptEditor" if self.script else "TfrmFrame", "title": "On paper"}

    def tabs(self):
        return [(0, [self.script], 0)] if self.script else []

    def until(self, true, seconds=0):
        return true()

    def none(self, name):
        return NoWindow(f"This is done in a window of the toolset ({name}), and {self.owner} has none")

    def __getattr__(self, name):
        raise self.none(name)


class Open(plans.Still):
    """A module that is open in here. It answers all that tools and jobs ask of a module that is open, see editors.Session and driver.Driver"""
    opening = opening_mended = started = half = damaged = asked = guarded = None  # guarded: does recorded clicks, and there is nothing to click
    voids = ()  # (script, function, what it was announced with) of the module that were compiled as void, see wholescript
    halted, save_trouble, moved = False, "", ()  # moved: who had to get out of a wall, to be told with the next answer
    saves, coming = 0, None  # how often it was written, and the state that it is just getting

    def __init__(self, module, data):
        self.module, self.desktop, self.front, self.skeletons, self.data = Path(module), Desk(self.editor.title), None, {}, Path(data)
        with nextdoor.alone(self.module):
            self.head, self.state = modfile.read(self.module.read_bytes()), state_of(self.module)  # and what else stood in the file, for it has to stay there
        super().__init__(self.head.files)
        data = Path(data)
        self.memory, self.log_file, self.news, self.said, self.codes, self.seen, self.replaced = skills.Memory(data), data / "actions.jsonl", [], [], {}, {}, set()
        self.lines = {}  # {file: the line in it that says which version made it}, for whoever changes it reads it without
        self.noted = {}  # {area: (its .git, its .gic)} as they belonged together last, see notes_of
        self.past, self.at, self.doing = [], 0, (0.0, "")  # its Steps, how many of them are done, and what is done just now: (which call, its words)
        self.pitfalls, self.rooms = pitfalls.Logbook(data / "pitfalls.json", self.library(data)), Known(data / "rooms.json", self.module.stem.removesuffix("_agent"))
        self.backups, self.backed_up, self.on_disk = data / "backups", time.time(), dict(self.check.kept)
        vars(self.check).update(path=self.module, ahead={}, stale={}, fresh=set(), baseline=digest(self.check.kept))

    def library(self, data):
        """What others wrote about faults"""
        return pitfalls.Library(data / "known_faults.json", functools.partial(online.fetch, what="faults"))

    def files(self):
        return self.check.files()

    def stamp(self):
        """Another one after each change that is saved, for whoever follows the work"""
        return str(self.state)

    # ---- what tools ask the driver -------------------------------------------------------
    def front_area(self):
        return self.front or next(iter(self.areas()), None)

    def show_area(self, area):
        self.front = area

    def question(self):
        return self.asked

    def start_lost(self):
        return False

    def act(self, name, data):
        desk = self.desktop
        if name == "button" and self.asked:
            self.asked = None  # it was answered
        elif name == "wait":
            pass  # for nothing takes its time in here
        elif name == "write_script":
            self.edits(data["script"].lower().removesuffix(".nss"))
            self.codes[desk.script] = data["code"]
        elif desk.script and name == "key" and data["keys"] == "f7":
            desk.said = self.compiled(desk.script, self.codes.get(desk.script, ""))
        elif desk.script and name == "button" and data["text"] == "Exit":
            desk.script = ""
        else:
            raise desk.none(name)
        return 0

    # ---- its scripts ---------------------------------------------------------------------
    def verdict(self, script, within=0):
        """What the compiler said about the script that is open"""
        return self.desktop.said

    def finds(self, name):
        """A script of the module, its haks or the game"""
        try:
            return self.check.kept.get(name.lower()) or terrain.found_file(name.lower(), content.in_module(self.check)[0])[0]
        except ValueError:
            return None

    def edits(self, script):
        """Opens it in the script editor, as it is in the module"""
        self.desktop.script, self.desktop.said = script, None
        self.codes[script] = self.check.kept.get(f"{script}.nss", b"").decode(colortext.WHOLE)

    def compiled(self, script, code):
        """The code goes into the module, and the game's own compiler says what it thinks of it -> as compiler.result reads it in the toolset. Whatever takes this script in is compiled again: else it would
        go on with what stood here before"""
        self.check.kept[f"{script}.nss"] = colortext.script_file(code.replace("\r\n", "\n"))
        comp, lacks = self.compiler()
        if lacks:
            return self.answer(script, f"Nobody could compile it: {lacks}. Its code is in the module as {script}.nss, but the game does nothing with it before somebody compiles it. The Aurora toolset does so "
                                       f"with Build > Build Module. Tell the user")
        self.voids = ()
        if said := self.through(comp, script):
            return self.answer(script, said)
        again = {one: self.through(comp, one) for one in self.takes_in(script)}
        summary, *rest = self.answer(script)
        if f"{script}.ncs" not in self.check.kept:
            summary = f"0 Errors. Script '{script}' has no main() and no StartingConditional(): it is an include, runs nothing by itself, and others take it in with #include \"{script}\""
        for words, those in (("Compiled again, for they take it in: ", [one for one, said in again.items() if not said]), ("LOOK, these take it in and don't compile any more: ", [f"{one} ({said})" for one, said in again.items() if said])):
            summary += f". {words}{', '.join(those)}" if those else ""
        for name, does, value in self.voids:
            summary += f". LOOK: {does}() in {name}.nss is announced with {value} and written with void, so it was taken as void. Write the same in both places"
        return summary, *rest

    def compiler(self):
        """(the game's compiler, why there is none here)"""
        try:
            from nwn.nwscript import comp  # a part of it is made for each kind of computer, and there are some without
            return comp, "" if self.finds("nwscript.nss") else "the game's own nwscript.nss wasn't found"
        except (ImportError, OSError) as err:
            return None, f"the game's compiler doesn't run here ({err})"

    def through(self, comp, script, keep=True):
        """What the compiler says against a script, or "". keep: what it makes of it goes into the module. Of an include it makes nothing"""
        try:
            made = (ready := wholescript.Whole(comp, self.finds)).compile(script)
            self.voids = [*dict.fromkeys([*self.voids, *(one for one in ready.taken if f"{one[0]}.nss" in self.check.kept)])]
            if keep:
                self.check.kept[f"{script}.ncs"] = made
        except comp.CompilationError as err:
            said = re.sub(r" \[[^]]*\]", "", err.message.split("\n")[0]).strip()  # where its reading of the code stood says nothing to people
            if "NO FUNCTION MAIN" not in said:
                return said or f"{script}.nss(1): ERROR: THERE IS NO CODE IN IT"
            if keep:
                self.check.kept.pop(f"{script}.ncs", None)
        return ""

    def every_script(self):
        """Compiles all scripts of the module again, as after a new version of an include -> what is to be told. One that doesn't compile keeps what it was before, so that nothing stops working by it"""
        comp, lacks = self.compiler()
        if lacks:
            raise ValueError(f"Nobody could compile them: {lacks}")
        kept = self.check.kept
        names, before = sorted(name[:-4] for name in kept if name.endswith(".nss")), {name: data for name, data in kept.items() if name.endswith(".ncs")}
        wrong = [said for name in names if (said := self.through(comp, name))]
        runs = [name for name in names if f"{name}.ncs" in kept]
        new = [name for name in runs if kept[f"{name}.ncs"] != before.get(f"{name}.ncs")]
        alone = sorted(name[:-4] for name in before if f"{name[:-4]}.nss" not in kept)
        good = len(names) - len(wrong)
        told = [f"{'COMPILED' if not wrong else 'NOT ALL COMPILED'}: {good} of {len(names)} scripts are in order" + (f", {len(wrong)} not:" if wrong else ".")]
        told += wrong
        told.append(f"Other than before: {', '.join(new)}." if new else "None is other than before.")
        if alone:
            told.append(f"Without their code, so they stay as they are: {', '.join(alone)}.")
        return "\n".join(told)

    def takes_in(self, script):
        """The scripts of this module that are something by themselves and take this one in, also by way of another include"""
        takes = {name[:-4]: {one.lower() for one in INCLUDES.findall(data.decode(colortext.WHOLE))} for name, data in self.check.kept.items() if name.endswith(".nss")}
        found, new = set(), {script}
        while new := {name for name, those in takes.items() if those & new} - found - {script}:
            found |= new
        return sorted(name for name in found if f"{name}.ncs" in self.check.kept)

    def faults_in(self, script):
        """What the compiler says against a script as it is in the module now, for a window. [] if there is no compiler here"""
        comp, lacks = self.compiler()
        said = "" if lacks else self.through(comp, script, keep=False)
        return [said] if said else []

    @staticmethod
    def answer(script, *faults):
        """faults: a line for each, such as "gate_open.nss(5): ERROR: NO SEMICOLON AFTER EXPRESSION" """
        return (f"{len(faults)} Errors. Script '{script}' " + ("isn't compiled" if faults else "compiled successfully"), [one for one in faults if one], ())

    # ---- its file ------------------------------------------------------------------------
    def notes_of(self, area):
        """What the maker wrote about the things in an area (.gic). A note only has the place of its thing in the lists, so it follows that one first"""
        kept, ground, notes = self.check.kept, f"{area}.git", f"{area}.gic"
        was, its = self.noted.get(area) or (self.on_disk.get(ground), self.on_disk.get(notes))
        if was and its and kept.get(notes) == its and kept[ground] != was:  # who has written others did it for what stands there now
            kept[notes] = whole.in_step(its, was, kept[ground])
        self.in_step(area)
        return kept.get(notes)

    def in_step(self, area):
        """The notes of an area belong to what stands there now"""
        self.noted[area] = self.check.kept.get(f"{area}.git"), self.check.kept.get(f"{area}.gic")

    def touched(self, before=None):
        """The areas that are new or other than at the last save. before: other files to compare them with"""
        kept, before = self.check.kept, self.on_disk if before is None else before
        return [name[:-4] for name in kept if name.endswith(".are") and f"{name[:-4]}.git" in kept and any(kept[f"{name[:-4]}.{part}"] != before.get(f"{name[:-4]}.{part}") for part in ("are", "git"))]

    def freed(self, before=None):
        """New ground may come under somebody, or a library puts them too near to a wall, and then they stand in it. The toolset never saves such an area, and Jobs.free_creatures moves them there. Here they go to
        the nearest free spot, too, and so does the place where players begin. Whoever stood in a wall at the last save already stays: that is the user's. before: see came_in
        -> [what is to be told]"""
        kept, before, haks, said, (info, head) = self.check.kept, self.on_disk if before is None else before, self.its_haks(), [], load_gff(self.check.kept["module.ifo"])
        spot = lambda one, start="": tuple(round(float(one.get(f"Mod_Entry_{side}" if start else f"{side}Position", 0)), 3) for side in "XY")
        for area in self.touched(before):
            ground, (root, kind) = load_gff(kept[f"{area}.are"])[0], load_gff(kept[f"{area}.git"])
            try:
                paths = walk.Walk(kept[f"{area}.are"], tilebook.load(str(ground["Tileset"]), haks), haks)
            except (KeyError, ValueError):  # its tileset isn't there, so nobody knows where one can walk
                continue
            begins = [info] if str(info.get("Mod_Entry_Area", "")).lower() == area and paths.stuck(*spot(info, "start")) else []
            lost = [one for one in root.get("Creature List", ()) if paths.stuck(*spot(one))]
            if lost and f"{area}.git" in before:
                was, theirs = walk.Walk(before[f"{area}.are"], paths.set, haks), [(str(one.get("Tag", "")), spot(one)) for one in load_gff(before[f"{area}.git"])[0].get("Creature List", ())]
                lost = [one for one in lost if (str(one.get("Tag", "")), spot(one)) not in theirs or not was.stuck(*spot(one))]
            if not lost and not begins or paths.bare():  # a new area inside is all wall before it gets rooms
                continue
            full, gone = walk.Walk(kept[f"{area}.are"], paths.set, haks, kept[f"{area}.git"]), {spot(one) for one in lost}
            full.things = [one for one in full.things if tuple(round(side, 3) for side in one[:2]) not in gone]  # their own old spot is in nobody's way
            for one, start in [*((one, "") for one in lost), *((one, "start") for one in begins)]:
                old, who = spot(one, start), "where players begin" if start else str(one.get("Tag", ""))
                if not (near := full.nearest(*old)):
                    said.append(f"LOOK: {who} at ({old[0]:g}, {old[1]:g}) m in {area} is in a wall, and there is no free ground near. Tell the user.")
                    continue
                x, y = new = full.row(1, *near, told=False)[0]
                full.fill([new], walk.ROOM, people=True)
                one |= {f"Mod_Entry_{side}" if start else f"{side}Position": gff.Float(value) for side, value in zip("XYZ", (x, y, full.up(x, y) or 0))}
                said.append(f"MOVED {who} from ({old[0]:g}, {old[1]:g}) to ({x:g}, {y:g}) m in {area}: nobody can stand on the ground there. Tell the user.")
            kept[f"{area}.git"], kept["module.ifo"] = packed(root, kind), packed(info, head) if begins else kept["module.ifo"]
        return said

    def came_in(self, before):
        """A place that is made whole is written into the module's file while that is closed, and no save has looked at who stands there. before: the files as they were then"""
        self.moved = [*self.moved, *self.freed(before)]

    def finished(self):
        """What is still to be done to the files before they are written"""
        self.moved = [*self.moved, *self.freed()]
        self.rounded_off()

    def rounded_off(self):
        """What the changes since the last save have left open: an area has all that the toolset writes into one, a file has the line about who made it again, and the head of the module shows its new
        description, as the toolset does it while it saves"""
        kept, before = self.check.kept, self.on_disk
        find = whole.finder(kept, self.its_haks())
        for area in self.touched():
            self.notes_of(area)
            if line := footprint.found(kept[f"{area}.are"]):  # what reads a file takes its line out
                self.lines[f"{area}.are"] = line
            kept.update(whole.area_files(kept, area, find, int(load_gff(before[f"{area}.are"])[0].get("Version", 0)) + 1 if f"{area}.are" in before else 1))
        self.noted = {}
        for name in [name for name, data in kept.items() if data != before.get(name) and not footprint.found(data)]:
            if line := self.lines.get(name) or footprint.found(before.get(name, b"")):
                kept[name] = footprint.with_line(name, kept[name], line, True)
        if (info := kept.get("module.ifo")) and info != (old := before.get("module.ifo")):
            now = load_gff(info)[0].get("Mod_Description")
            if not old or now != load_gff(old)[0].get("Mod_Description"):
                self.head = modfile.described(self.head, now)

    def written(self, files, path):
        """Makes a module of these files. path is nobody's yet -> what to say about it, or "" """
        modfile.write(path, files, self.head, surely=True)
        return ""

    def nothing_to_save(self, seconds=0):
        return self.check.kept == self.on_disk  # the same objects as a rule, so this takes no time

    def save_often(self):
        """Nothing that a call has changed stays only in here"""
        if not self.halted and not self.nothing_to_save():
            passed, said = self.save()
            self.save_trouble = "" if passed else said
        return False

    def elsewhere(self):
        """Whether another program has written the file since it was read"""
        return (there := state_of(self.module)) != self.state and there != self.coming

    def others(self):
        """What another server of ours has done to the file since it was read: [words]. None if it was somebody else, and [] if nobody did"""
        return nextdoor.left(self.data, self.module, self.state, state_of(self.module)) if self.elsewhere() else []

    def catch_up(self, drop=False):
        """What others of us have done is taken in, as one step that can be undone here like any other -> their words. Nothing of our own is lost by it, for each step was saved at once.
        drop: what this call has changed and could not save, because they were quicker. Then it is done again on what is there now"""
        if not self.elsewhere() or not (drop or self.nothing_to_save()) or not self.others():
            return []
        doing = self.doing
        with nextdoor.alone(self.module):
            if words := self.others():
                self.check.kept, self.codes = dict(self.on_disk), {}
                self.doing = 0.0, "; ".join(words)[:300]
                try:
                    self.open()
                finally:
                    self.doing = doing
        return words or []

    def save(self):
        """All that was changed goes into the file, and can be undone"""
        if self.nothing_to_save():
            return True, f"Nothing to save: {self.module.name} has no changes since the last save."
        was, head = self.on_disk, self.head
        passed, said = self.put_down(self.finished)
        if passed:
            self.remember(was, head)
        return passed, said

    def put_down(self, first=lambda: None, words=""):
        """A new file is made beside the old one, looked at, and then takes its place. So whatever goes wrong on the way, the old one is whole. first: what is still to be done to the files.
        words: what was done, for others of us who have the module open. Whether it is still the file that was read is asked while none of them can write"""
        try:
            with nextdoor.alone(self.module):
                return self.put_in_place(first, words or self.doing[1])
        except RuntimeError as err:
            return False, f"{self.module.name} couldn't be written: {err}. It is as it was at the last save"

    def put_in_place(self, first, words):
        name, kept = self.module.name, self.check.kept
        if self.others():
            return False, f"another agent or the user's own toolset wrote {name} at the same moment, so nothing was written over it. Do it once more: it is read anew first"
        if self.elsewhere():
            return False, (f"another program has changed {name} since it was opened here, so nothing was written over it. close_toolset(keep_changes=false) and open_module take it as it is now. "
                           "What was made in here since the last save is lost then: do it again")
        new = half_made(self.module)
        try:
            first()
            said, unseen = self.written(kept, new), modfile.along(kept, self.head)
            there, *_, others = modfile.read(new.read_bytes())
            if wrong := sorted(one for one in {*kept, *there} if kept.get(one) != there.get(one)) + [f"{name} (its kind has the number {number})" for name, number, _ in {*unseen} ^ {*others}]:
                return False, f"{len(wrong)} files didn't come out as they are in here: {', '.join(wrong[:8])}. {name} is as it was at the last save"
            self.coming = state_of(new)
            nextdoor.leave(self.data, self.module, self.state, self.coming, words)
            stage.patient(lambda: os.replace(new, self.module))
            self.state = self.coming
        except (OSError, RuntimeError, ValueError) as err:
            return False, f"{name} couldn't be written: {err}. It is as it was at the last save"
        finally:
            self.coming = None
            new.unlink(missing_ok=True)
        self.check.baseline, self.on_disk, self.last_save, self.saves = digest(self.on_disk), dict(kept), time.time(), self.saves + 1
        self.backed_up = copies.keep(self.module, self.backups, self.backed_up)
        return True, f"{name} saved. {said}In it: {self.check.changes()}"

    # ---- undo ----------------------------------------------------------------------------
    def remember(self, was, head):
        """One more step that can be undone. What was undone before it can't be done again then"""
        now, (call, words) = self.check.kept, self.doing
        names = {name for name in {*was, *now} if was.get(name) != now.get(name)}
        one = Step(call, words, {name: was.get(name) for name in names}, {name: now.get(name) for name in names}, (tuple(was), tuple(now)), (head, self.head))
        del self.past[self.at:]
        if call and self.past and self.past[-1].call == call:
            last = self.past.pop()
            one = Step(call, words, one.before | last.before, last.after | one.after, (last.order[0], one.order[1]), (last.head[0], one.head[1]))
        self.past = [*self.past, *([one] if one.before != one.after else [])][-STEPS:]  # a call that was taken back in its middle is no step
        self.at = len(self.past)

    def goes_on(self, had):
        """This module was closed and opened again in the middle of a call, for a hak that only counts from then on. had: how it was open before. All of its steps can still be undone, and what was
        done to the file meanwhile is a part of this call"""
        self.past, self.at, self.doing, self.saves, self.moved = had.past, had.at, had.doing, had.saves + 1, had.moved
        if had.on_disk != self.on_disk:
            self.remember(had.on_disk, had.head)
            self.came_in(had.on_disk)

    def can(self, way):
        """The words of the step that "undo" or "redo" is about, or None"""
        at = self.at - 1 if way == "undo" else self.at
        return self.past[at].words or "the last change" if 0 <= at < len(self.past) else None

    def turned(self, way):
        """One step back ("undo") or forth ("redo") -> its words. All files are then as they were, to the last byte. A ValueError changes nothing"""
        if (words := self.can(way)) is None:
            raise ValueError(f"There is nothing to {way}: each step since the module was opened here is kept, and {'none is left' if self.past else 'there was none yet'}.")
        back = way == "undo"
        one, kept, had, head = self.past[self.at - 1 if back else self.at], self.check.kept, dict(self.check.kept), self.head
        files = {name: data for name, data in {**kept, **(one.before if back else one.after)}.items() if data is not None}
        kept.clear()
        kept.update((name, files[name]) for name in one.order[not back])
        self.head, self.noted, self.codes = one.head[not back], {}, {}
        passed, why = self.put_down(words=f"{'Undone' if back else 'Done again'}: {words}")
        if not passed:
            kept.clear()
            kept.update(had)
            self.head = head
            raise ValueError(why)
        self.at += -1 if back else 1
        return words

    def as_it_was(self, files):
        """A step was refused in its middle, and parts of it are in the file: all files are as they were before it, to the last byte"""
        was, head, kept = self.on_disk, self.head, self.check.kept
        kept.clear()
        kept.update(files)
        self.noted, self.codes = {}, {}
        if not self.nothing_to_save():
            passed, why = self.put_down()
            if not passed:
                raise RuntimeError(why)
            self.remember(was, head)

    def close(self):
        """What is in here is in the file"""
        passed, why = self.save()
        if not passed:
            raise RuntimeError(why)

    def open(self):
        """What is in the file is in here"""
        before, was, head = self.check.kept, self.on_disk, self.head
        self.head = modfile.read(self.module.read_bytes())
        self.check.kept = self.head.files
        self.on_disk, self.state, self.noted = dict(self.check.kept), state_of(self.module), {}
        if was != self.on_disk:  # what was put into the file while it was closed is a step like any other
            self.remember(was, head)
        self.palettes({name for name in {*before, *self.check.kept} if before.get(name) != self.check.kept.get(name)})
        self.palettes()

    def take(self, files):
        """Files come into the module as the toolset's import brings them: it enters new areas into its list, and lists new blueprints in the palette"""
        self.check.kept |= {name: self.came(name, data) for name, data in files.items()}
        self.lines |= {name: footprint.found(data) for name, data in files.items()}
        info, kind = load_gff(self.check.kept["module.ifo"])
        there = [str(one["Area_Name"]).lower() for one in info.get("Mod_Area_list", [])]
        if new := [name[:-4] for name in files if name.endswith(".are") and name[:-4] not in there]:
            info["Mod_Area_list"] = gff.List([*info.get("Mod_Area_list", []), *(gff.Struct(6, Area_Name=gff.ResRef(area)) for area in new)])
            self.check.kept["module.ifo"] = packed(info, kind)
        self.palettes(files)

    def drop(self, names):
        """Files go out of the module, and what was a blueprint out of its palette"""
        for name in names:
            self.check.kept.pop(name, None)
        self.palettes(names)

    def came(self, name, data):
        """A file as it is once it came in"""
        return data

    # ---- its palettes --------------------------------------------------------------------
    def folders(self, file):
        """The folders of a palette of the game, without what is in them -> [entries], fresh ones each time"""
        def bare(entries):
            return [gff.Struct(entry.struct_id, **{key: value for key, value in entry.items() if key != "LIST"}, **({"LIST": gff.List(bare(entry["LIST"]))} if "LIST" in entry else {}))
                    for entry in entries if "RESREF" not in entry]
        if file not in self.skeletons:
            try:
                self.skeletons[file] = load_gff(terrain.found_file(f"{file}palstd.itp", self.its_haks())[0])[0].get("MAIN", [])
            except ValueError:  # a made-up game needs none
                self.skeletons[file] = []
        return bare(self.skeletons[file])

    def its_haks(self):
        return tuple(content.in_module(self.check)[0])

    def in_haks(self):
        """{blueprint: (its .hak, whether this program wrote that)} of the haks of the module. Of two the upper one counts"""
        out = {}
        for path in map(hakbox.hak_path, self.its_haks()):
            if mine := [name for name in hakbox.files_of(path, missing=()) if name[-3:] in KIND_OF]:
                ours = hakbox.ours(path)
                out |= {name: (path, ours) for name in mine if name not in out}
        return out

    def palettes(self, names=None):
        """The rows of these blueprints become as the blueprints are: new, changed or gone, each at its place by name in the folder with its number. All other rows stay. Without names it is what the
        toolset's Refresh Palette is for: what the module and its haks have, and no palette lists. A hak of ours may have other things under the same names by now, so its rows are made anew"""
        kept = self.check.kept
        haks = self.in_haks() if names is None or any(name[-3:] in KIND_OF and name not in kept for name in names) else {}
        for kind, file in palette.FILES.items():
            its = f".{ENDINGS[kind]}"
            if not (some := [name for name in (names if names is not None else {**haks, **kept}) if name.endswith(its)]):
                continue
            there = kept.get(f"{file}palcus.itp")
            tree = load_gff(there)[0].get("MAIN", gff.List()) if there else self.folders(file)
            if names is None:
                listed = {str(row["RESREF"]).lower() for entries in lists_of(tree) for row in entries if "RESREF" in row}
                some = [name for name in some if name[:-4] not in listed or name not in kept and haks[name][1]]
            if not some:
                continue
            read = {path: hakbox.contents(path) if ours else hakbox.Hak(path) for path, ours in {haks[name] for name in some if name not in kept and name in haks}}
            fields = {name[:-4]: load_gff(data)[0] if (data := kept.get(name) or name in haks and read[haks[name][0]][name]) else None for name in some}
            old, by_number = {}, {}
            for entries in lists_of(tree):
                old |= {str(one["RESREF"]).lower(): one for one in entries if "RESREF" in one and str(one["RESREF"]).lower() in fields}
                entries[:] = [one for one in entries if str(one.get("RESREF", "")).lower() not in fields]
                by_number |= {int(one["ID"]): one for one in entries if "RESREF" not in one and "ID" in one}
            for code, its_fields in sorted(fields.items()):
                if its_fields is None:
                    continue
                row, number = self.row(kind, code, its_fields), int(its_fields.get("ID" if kind == "merchant" else "PaletteID", -1))
                if folder := by_number.get(number):
                    folder["LIST"] = put_in(folder.get("LIST", ()), row)
                elif not by_number:  # the palette of a made-up game may have no folders. Else the toolset shows it nowhere, and says nothing
                    tree = put_in(tree, row)
            kept[f"{file}palcus.itp"] = packed(gff.Struct(0xFFFFFFFF, MAIN=gff.List(slim(tree))), FileMagic(b"ITP "))

    def row(self, kind, code, fields):
        """How a palette lists a blueprint"""
        name = next((fields[field] for field in ("FirstName", "LocName", "LocalizedName") if field in fields), None)
        text = next(filter(None, getattr(name, "entries", {}).values()), "")
        row = gff.Struct(0, STRREF=gff.Dword(name.strref)) if not text and palette.text_of(getattr(name, "strref", 0xFFFFFFFF)) else gff.Struct(0, NAME=gff.CExoString(text or code))
        row["RESREF"] = gff.ResRef(code)
        if kind == "creature":
            row["CR"], row["FACTION"] = gff.Float(fields.get("ChallengeRating", 0)), gff.CExoString(self.faction(int(fields.get("FactionID", 0))))
        return row

    def faction(self, number):
        those = load_gff(data)[0].get("FactionList", ()) if (data := self.check.kept.get("repute.fac")) else ()
        return str(those[number].get("FactionName", "")) if number < len(those) else ""


def lists_of(tree):
    """All lists of a palette: the first one, and those of its folders. They may be changed on the way"""
    todo = [tree]
    while todo:
        entries = todo.pop()
        yield entries
        todo += [one["LIST"] for one in entries if "LIST" in one]


def slim(entries):
    """A palette as the toolset writes it: a folder in which nothing lies has no list"""
    for one in entries:
        if "LIST" in one and not slim(one["LIST"]):
            del one["LIST"]
    return entries


def put_in(entries, row):
    """The entries of a folder and a new one before the first that comes after it by its name. The others keep their order, whoever made it"""
    by = lambda one: (palette.in_order(palette.shown(one)), str(one["RESREF"]).lower())
    at = next((n for n, one in enumerate(entries) if "RESREF" in one and by(one) > by(row)), len(entries))
    return gff.List([*entries[:at], row, *entries[at:]])


def half_made(module):
    """Where a module lies while it is written. A program that is given it goes by its ending"""
    return module.with_name(f"{module.stem}.new.mod")


state_of = nextdoor.state_of


@contextlib.contextmanager
def from_outside(module, had):
    """The file is written in here while it is closed for a moment. had: how it was open. Nobody else of us writes it meanwhile, and they hear what it was: without that they took it for another program,
    and asked the user"""
    if not isinstance(had, Open):
        yield
        return
    with nextdoor.alone(module):
        before = state_of(module)
        yield
        if (now := state_of(module)) != before:
            nextdoor.leave(had.data, module, before, now, had.doing[1])


class Work(sheets.Sheets):
    """The jobs in such a module: a Plan puts into the files what the toolset would click together, its settings have Sheets, and all else is done as in the toolset"""
    haks, place, furnish, begin, fitted_out, furnished, resize, bring_in, start, start_in, add_haks, people = (
        getattr(Jobs, name) for name in ("haks", "place", "furnish", "begin", "fitted_out", "furnished", "resize", "bring_in", "start", "start_in", "add_haks", "people"))

    def __init__(self, module):
        super().__init__(tileset=lambda name: tilebook.load(name, tuple(self.haks())), driver=module)

    def as_placed(self, name, entry):
        """With a click the toolset puts a whole thing there, and all that it wears or holds is whole, too. What else it adds when it saves the area is there at once"""
        return whole.placed(name, entry, whole.finder(self.drv.check.kept, tuple(self.haks())))

    def trained(self, later, ready, files, look=True, go_on=False):
        """Nobody opens a window only for its picture here"""
        return Jobs.trained(self, later, ready, files, False, go_on)

    def by_import(self, files, folder, replace, first, ours):
        """Without replace nothing that is there becomes another. Of our own somebody only wants the palettes read anew then, the work of others comes in"""
        if ours and not replace:
            self.drv.palettes()
        else:
            self.drv.take(files if replace else {name: data for name, data in files.items() if name not in self.drv.check.kept})

    def keep_journal(self, data):
        self.handed({"module.jrl": data})

    def handed(self, files):
        self.drv.take(files)
    slipped_in = handed

    def while_closed(self, files, gone=()):
        self.drv.take(files)
        self.drv.drop(gone)

    def put_back(self, before):
        self.drv.as_it_was(before)

    def taken_in(self, area, made, start=None):
        self.drv.take(made)
        if start:
            self.start_at(area, *start)
        return []

    def renewed(self, between=None):
        self.drv.close()
        before = self.drv.on_disk
        if between:
            with from_outside(self.drv.module, self.drv):
                between()
        self.drv.open()
        self.drv.came_in(before)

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


class Files(editors.Editor):
    """Works on files alone. Whoever makes one from it says who it is and what it lacks, and gives it an Open of its own"""
    name, title = "files", "the editor for files"
    about = "it needs no toolset at all, and changes the files in your module by itself, on every computer. It has no window to watch or to click in"
    in_one_go = True
    opens = Open

    def lacking(self):
        return ""

    def refuses(self, tool):
        if tool not in INSTEAD:
            return ""
        said = f"{Desk(self.title).none(tool)}. Nothing was done. Here {INSTEAD[tool]}."
        if other := next((one for one in editors.EDITORS if one.windows), None):
            how = ", which isn't on this computer" if other.lacking() else f': prefer("editor", "{other.name}"), if the user wants that'
            said += f" {other.title[0].upper()}{other.title[1:]} has it{how}."
        return said

    def shows(self, session):
        return session.module.is_file()

    def opened(self, module, data, attach=False, mouse=False):
        if attach or mouse:
            raise editors.NotThere(f"There is no program of {self.title} that could run already, and it touches neither mouse nor keyboard. open_module({module.stem!r}) alone opens it. Nothing was changed.")
        with nextdoor.alone(module):
            half_made(module).unlink(missing_ok=True)  # somebody pulled the plug while it was written
        return self.opens(module, data)

    def jobs(self, session, tileset, fit):
        return Work(session)

    def closed(self, session, keep):
        if keep:
            session.close()
        return "" if keep else "none, for each step was saved at once. open_module(back_to=\"30 minutes\") goes back"


Open.editor = Files()
editors.EDITORS.append(Open.editor)
