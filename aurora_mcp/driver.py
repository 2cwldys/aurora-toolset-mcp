"""One building session: the toolset window, the module being built, and what has been learned."""
import collections
import functools
import json
import re
import shutil
import time
from pathlib import Path

import allowed
import colortext
import compiler
import copies
import editors
import handover
import health
import nextdoor
import online
import pitfalls
import popups
from panic import KEY, PanicStop
from roomsense import Known
from module_check import ModuleCheck, normal_code
from skills import Memory, anchor
from terrain import View, meters

ANSWERS = {"button", "key", "click", "wait"}  # what may be done while a question is waiting
HANDS = {"button", "click", "drag", "field", "key", "type"}  # what could finish an Open or Save window without looking at its folder
TYPING = {"type", "key", "write_script"}


class Halted(Exception):
    pass


OFTEN = 120  # seconds: unsaved work never gets much older than this


def is_start(data):
    """Whether this button takes the start location on the brush"""
    return "startlocation" in re.sub(r"\W", "", str(data.get("text", "")).lower())


def in_words(name, data):
    """An action for the logbook of pitfalls, such as "choose Areas, Millbrook 2" """
    values = [", ".join(map(str, v)) if isinstance(v, list) and not any(isinstance(part, (dict, list)) for part in v) else str(v) for v in data.values() if isinstance(v, (str, int, float, list))]
    return f"{name} {' '.join(value[:40] for value in values if len(value) < 200)}".strip()[:80]


class Driver(editors.Session):
    def __init__(self, desktop, module, data):
        self.desktop, self.module, self.data = desktop, Path(module), Path(data)
        self.written = self.stamp()  # the file as this editor knows it
        self.check, self.memory = ModuleCheck(self.module), Memory(data)
        self.log_file = Path(data) / "actions.jsonl"
        if self.log_file.exists() and self.log_file.stat().st_size > 1_000_000:
            self.log_file.write_text("".join(self.log_file.read_text("utf-8").splitlines(True)[-2000:]), "utf-8")
        self.known_areas = None, []
        self.last_save, self.last_act = time.time(), ""
        self.backups, self.flaws, self.backed_up = Path(data) / "backups", copies.flaws(self.module) if self.module.exists() else set(), time.time()
        self.pitfalls, self.recent = pitfalls.Logbook(Path(data) / "pitfalls.json", pitfalls.Library(Path(data) / "known_faults.json", functools.partial(online.fetch, what="faults")),
                                                      health.built(getattr(desktop, "exe", None))), collections.deque(maxlen=3)
        self.stumbles, self.news, self.damaged = 0, [], None  # faults of the toolset so far, what is still to be told about them, and why it can't go on
        self.troubles = 0  # how often it stumbled for a reason nobody knows
        self.call, self.done, self.safe_point = (0, ""), {}, 0  # which tool is at work, which ones have changed something since the last save, and a save that changed nothing of the plan
        self.rooms = Known(Path(data) / "rooms.json", self.module.stem.removesuffix("_agent"))
        self.replaced, self.started = set(), None  # areas that were taken in anew since the toolset was started, and the one where the start location was placed since then
        self.start_brush, self.anew, self.opening_mended = False, None, ""  # anew: starts the toolset anew -> the new Driver
        self.bare = 0.0  # when the toolset last refused to save, for the module has no area yet
        self.pitfalls.helped("a new start of the toolset")  # the last session ended after one
        self.opening = None  # what to say once the module is open, while it isn't yet
        self.owed = {}  # {name: bytes} of what the toolset left out of its last save and gets with the next one
        self.codes, self.seen, self.view, self.view_area, self.halted = {}, {}, None, None, False  # seen: what was saved when code was entered

    # ---- acting --------------------------------------------------------
    def act(self, name, data):
        """Do one action and record it, so it can become part of a skill."""
        if self.halted or self.desktop.panic.pressed.is_set():
            self.halted = True
            raise Halted("The user stopped you.")
        self.still_there()
        self.question()  # closes what the toolset says about a fault of its own: it would lie over everything
        data = {k: v for k, v in data.items() if v is not None}
        self.bare = self.bare if name in ("save", "button") else 0.0  # something was done, perhaps an area was made
        points = [self.desktop.to_screen((data[a], data[b]))
                  for a, b in (("x", "y"), ("x2", "y2")) if a in data and b in data]
        spots = [anchor(p, self.desktop.window_at(p)) for p in points]  # before acting: a click may close it
        front = self.desktop.front() if name in TYPING else None
        self.recent.append(in_words(name, data))
        self.guarded(name, data, points)
        if name not in ("camera", "tab", "choose", "save"):
            self.done[self.call[0]] = self.call[1]
        if name == "button":
            self.start_brush = is_start(data)
        elif self.start_brush and name in ("click", "click_world"):
            self.started = self.front_area()
            self.replaced.discard(self.started)
        kept = {k: v for k, v in data.items() if k not in ("x", "y", "x2", "y2")}
        self.last_act = name
        number = self.memory.record({"name": name, "input": kept, "points": spots, "front": front})
        with self.log_file.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"action": number, "name": name, "input": data}) + "\n")
        return number

    def guarded(self, name, data, points):
        if self.started and (name == "tab" and data.get("then") == "Close" and data["tab"] or name == "popup" and str(data.get("command")).lower() == "close" and self.front_area()) == self.started:
            raise RuntimeError(f"Nothing was done. The start location was placed in {self.started} since the toolset was started. If that area is closed now, the toolset loses it and breaks. "
                               "Leave it open, or place the start location in another open area first.")
        if name == "button" and is_start(data) and self.start_lost():
            raise RuntimeError("Nothing was done. The area with the start location was closed or replaced since the toolset was started, and it would break if the start location were placed now. "
                               "set_properties(\"module\", {\"Start\": \"AREA at X, Y, facing south\"}) does it: it starts the toolset anew first.")
        try:
            if settle := getattr(self.desktop, "settle", None):
                settle()
            if name not in ANSWERS and (waiting := self.question()):
                raise RuntimeError(f"Nothing was done. {popups.describe(waiting)}")
            if name in HANDS and str(data.get("text", data.get("keys", ""))).strip().lower() not in ("cancel", "esc") and self.in_file_window():
                raise RuntimeError("Nothing was done. An Open or Save window is in front: finish it with choose_file, which checks the folder, or press_button('Cancel').")
            try:
                self.perform(name, data, points)
            except pitfalls.Covered:  # nothing was done yet. If the box of a fault lay over it, that is closed now
                before = self.stumbles
                if self.question() or self.stumbles == before:
                    raise
                self.perform(name, data, points)
        except Exception as err:
            if isinstance(err, PanicStop):
                self.halted = True
                raise Halted(f"The user pressed the panic key ({KEY}).") from err
            if type(err).__name__ == "FailSafeException":
                self.halted = True
                raise Halted("The user stopped you by moving the mouse into a corner.") from err
            raise

    def in_file_window(self):
        there = getattr(self.desktop, "file_window", None)
        return bool(there and there())

    def rest(self, seconds):
        getattr(self.desktop, "rest", self.desktop.panic.sleep)(seconds)

    def question(self):
        """What the toolset asks now, or None. A fault of its own is closed, and kept in mind: see mended(). What is harmless and only in the way gets its answer at once: popups.ASKS"""
        ask = getattr(self.desktop, "question", None)  # only background mode can read windows
        if not ask:
            return None
        for _ in range(9):  # they can come one after the other
            if (asked := ask()) and pitfalls.read(asked[1]):
                self.desktop.heal()
                asked = ask()
            if not asked or not hasattr(self.desktop, "answer") or not (known := popups.known(asked[1])) or not known.alone or known.button not in asked[2]:
                break
            self.desktop.answer(known.button)
            getattr(self.desktop, "settle", lambda: None)()  # an area may be saved or opened now
            self.news.append(f"The toolset asked: {' '.join(asked[1].split())} The program answered {known.button}: {known.means}.")
        self.mended()
        return asked

    def mended(self):
        """Takes note of the faults of the toolset that were closed meanwhile"""
        faults, self.desktop.faults = getattr(self.desktop, "faults", []), []
        if not faults:
            return
        if any(fault.address not in pitfalls.QUIET for fault in faults):
            self.stumbles += len(faults)
            self.view = None  # an area may be gone
        where, doing = functools.partial(pitfalls.place, self.desktop.exe) if getattr(self.desktop, "exe", None) else None, " > ".join(self.recent)
        pid, alone = getattr(self.desktop, "pid", None), allowed.may_go_online("faults")
        tight, guests = (health.full(pid), health.guests(health.parts(pid))) if pid else ("", [])
        measured = "; ".join([*([tight] if tight else []), *(f"{who} sits in the toolset, which is known to break it. Ask the user to turn it off for nwtoolset.exe" if bad else
                                                             f"{who} sits in the toolset and may have a part in it" for who, bad in guests if bad or any(fault.type == "graphics" for fault in faults))])
        for fault, times in collections.Counter(faults).items():
            if tight and fault.type in pitfalls.COUNTS:
                fault = fault._replace(type="full")
            for _ in range(times):
                entry = self.pitfalls.note(fault, doing, where)
            if fault.address in pitfalls.QUIET:
                continue
            why = pitfalls.known(fault, pitfalls.about(entry))
            if alone and not (why and why.sure):
                self.pitfalls.look_up(fault, 5)
            text = pitfalls.told(fault, entry, times, measured, self.pitfalls.built, alone)
            self.troubles += fault.type in pitfalls.COUNTS and not (why and why.sure)
            if not pitfalls.TYPES[fault.type].closes or self.troubles > 1:
                self.damaged = text + ("\nIt is the second one since the toolset was started, so what it holds in its memory isn't trusted any more." if pitfalls.TYPES[fault.type].closes else "")
                raise RuntimeError(self.damaged)
            self.news.append(text)

    def start_lost(self):
        """Whether the area that holds the start location was replaced since the toolset was started, or closed after it was placed there. The toolset still holds on to it
        then, and breaks as soon as it is placed again: https://github.com/Beamdog/nwn-issues/issues/709"""
        try:
            holder = self.started or str(self.check.fields("module.ifo", "Mod_Entry_Area")).lower()
            return holder in self.replaced or bool(self.started) and holder not in self.desktop.area_tabs(self.areas())[0]
        except (AttributeError, ValueError, RuntimeError):
            return False

    def still_there(self):
        """The toolset can end by itself, or be damaged. Then everything else would only wait for it"""
        if self.damaged:
            raise RuntimeError(self.damaged)
        code = getattr(self.desktop, "ended", lambda: None)()
        if code is None:
            return
        said = pitfalls.ENDS.get(code, f"code {code:X}" if code not in (0, -1) else "")
        text = f"THE TOOLSET IS GONE. {f'It ended by itself: {said}' if said else 'Somebody has closed it, or it ended by itself'}."
        if said and code != 1:  # not closed by somebody
            self.pitfalls.note(pitfalls.Fault(f"The toolset ended by itself: {said}", "ended"), " > ".join(self.recent))
            self.damaged = text
        raise RuntimeError(f"{text} {self.module.name} is whole, as it was saved at {self.saved_at()}. open_module starts it again; do again what came after that.")

    def whole(self):
        """After each save: a module that came out broken is replaced by the last whole one. Of a whole one a copy is kept"""
        for _ in range(5):
            if not (broken := copies.flaws(self.module) - self.flaws):
                break
            self.rest(0.3)  # it may still be writing
        if broken:  # copies.mend puts the last whole one back as soon as the toolset is stopped
            room = shutil.disk_usage(self.module.parent).free
            self.damaged = f"THE TOOLSET SAVED THE MODULE BROKEN: {'; '.join(sorted(broken)[:6])}." + (
                f" The disk is full, only {room >> 20} MB are left: the user has to make room first." if room < 2 * self.module.stat().st_size + 2**24 else "")
            raise RuntimeError(self.damaged)
        self.backed_up = copies.keep(self.module, self.backups, self.backed_up)

    def saved_at(self):
        return time.strftime("%H:%M:%S", time.localtime(self.last_save))

    def perform(self, name, data, points):
        """points are real screen pixels. Also used to replay skills."""
        desk, held = self.desktop, data.get("held")
        if self.moves_camera(name, data):
            self.view = None
        if name == "click":
            desk.click(points[0], data.get("button", "left"), data.get("count", 1), held)
        elif name == "drag":
            desk.drag(points[0], points[1], held, data.get("button", "left"))
        elif name == "scroll":
            desk.scroll(points[0], data["direction"], data["amount"], held)
        elif name == "type":
            desk.type(colortext.written(data["text"]))
        elif name == "key":
            if re.sub(r"left|right|\s", "", str(data["keys"]).lower()) == "ctrl+o" and desk.front() == "TfrmFrame":
                raise ValueError("Opening another module here is locked. Use open_module.")
            desk.press(data["keys"], data.get("repeat", 1))
        elif name == "wait":
            desk.panic.sleep(min(float(data["seconds"]), 30))
        elif name == "write_script":
            self.enter_code(data["script"], data["code"])
        elif name == "save":
            desk.save()
        elif name == "menu":
            desk.choose_menu(data["command"])
        elif name == "popup":
            desk.choose_popup(data["command"])
        elif name == "choose":
            if data.get("then"):
                desk.right_click_choose(data["path"], data["then"], data.get("number"))
            elif data.get("onto"):
                desk.drag(desk.row_spot(data["path"], data.get("number")), desk.to_screen(data["onto"]))
            else:
                desk.click(desk.row_spot(data["path"], data.get("number")), data.get("button", "left"), data.get("count", 1), held)
        elif name == "wear":  # without a path: what is in the slot goes into the trash can
            slot = desk.drawn_spot(data["slot"])
            desk.drag(desk.row_spot(data["path"], data.get("number")) if data.get("path") else slot, slot if data.get("path") else desk.drawn_spot("imTrash"))
        elif name == "tab":
            desk.choose_tab(data["tab"], data.get("then"))
        elif name == "field":
            desk.set_field(desk.field_id(data["id"]), data["value"])
        elif name == "cell":
            self.said = desk.choose_cell(data["row"], data.get("column"), data.get("value"), data.get("table"),
                                         data.get("button", "left"), data.get("count", 1), data.get("number"))
        elif name == "parameters":
            self.said = f"The table holds {desk.set_parameters(data['values'])}."
        elif name == "color":
            desk.pick_color(data["part"], int(data["number"]))
        elif name == "file":
            self.said = desk.choose_file(data["name"], data.get("folder"), data.get("replace", False))
        elif name == "button":
            if str(data["text"]).strip().lower() in ("sbfileopen", "open an existing module"):
                raise ValueError("Opening another module here is locked. Use open_module.")
            desk.press_button(data["text"], int(data.get("number", 1)))
        elif name == "camera":
            desk.camera(data["move"], int(data.get("amount", 1)), *([True] if data.get("fine") else []))
        elif name == "click_world":
            self.click_world(data["spots"], data["mode"], data.get("keep_active", False), data.get("outline", False),
                             data.get("turns", 0), data.get("button", "left"))
        else:
            raise ValueError(f"Unknown action {name}")

    @staticmethod
    def moves_camera(name, data):
        held = str(data.get("held", "")).lower()
        keys = str(data.get("keys", "")).lower()
        return (name == "scroll" and "ctrl" not in held
                or name == "drag" and (data.get("button", "left") != "left" or "ctrl" in held or held == "a")
                or name == "camera"
                or name == "key" and ("num" in keys or "kp_" in keys or keys == "f11"))

    def enter_code(self, script, code):
        code = code.expandtabs(4)
        got = self.desktop.replace_editor_text(code)
        if normal_code(got) != normal_code(code):
            raise RuntimeError("The text read back doesn't match what was entered. The cursor may not be in the code "
                               f"area. Read back {len(got)} characters, starting {got[:120]!r}")
        self.codes[script.lower().removesuffix(".nss")] = code

    def verdict(self, script, within=15):
        """What the compiler said about this script, see compiler.result"""
        return compiler.result(self.desktop.pid, script, within, getattr(self.desktop, "compiled", ()))

    # ---- the area view -------------------------------------------------
    def set_view(self, corners, size, on_screen=False, lens=None):
        """corners: screenshot pixels of the area's SW, SE, NE, NW corners."""
        pixels = list(corners) if on_screen else [self.desktop.to_screen(c) for c in corners]
        owners = {self.desktop.window_at(p)["hwnd"] for p in pixels}
        if len(owners) != 1:
            raise ValueError("Those corners aren't all in one window")
        w, h = size[0] * 10, size[1] * 10
        self.view = View([(0, 0), (w, 0), (w, h), (0, h)], pixels, size, lens)
        self.view_window = anchor(pixels[0], self.desktop.window_at(pixels[0]))
        self.view_mark, self.view_area = self.desktop.view_mark(pixels), self.front_area()

    def areas(self):
        if self.known_areas[0] != self.stamp():
            self.known_areas = self.stamp(), [name[:-4] for name in self.check.files() if name.endswith(".are")]
        return self.known_areas[1]

    def front_area(self):
        tabs = getattr(self.desktop, "area_tabs", None)  # only background mode can read them
        return tabs(self.areas())[1] if tabs else None

    def show_area(self, area):
        """Bring the area to the front, opening it if needed."""
        tabs = getattr(self.desktop, "area_tabs", None)
        if not tabs or self.front_area() == area:
            return
        from background import Busy
        deadline = time.time() + 90  # a large area with many objects loads for a while, and answers nothing meanwhile
        for _ in range(3):
            before = self.stumbles
            try:
                if area in tabs(self.areas())[0]:
                    self.act("tab", {"tab": area})
                else:
                    path = ["Areas", str(self.check.fields(f"{area}.are", "Name"))]
                    if hasattr(self.desktop, "follow"):  # the list at the left is filled a moment after a module was opened
                        self.desktop.until(lambda: any(kind == "TTreeView" and self.desktop.follow(hwnd, path) for hwnd, kind, _ in self.desktop.lists()), 10)
                    self.act("choose", {"path": path, "count": 2})
            except Busy:
                pass
            while time.time() < deadline and self.stumbles == before:  # a fault cuts the loading off: then once more
                self.rest(0.25)
                try:
                    if self.front_area() == area:
                        return self.rest(0.5)
                    self.question()
                except Busy:
                    continue
            if time.time() > deadline:
                break
        raise RuntimeError(f"{area} didn't come to the front. Open it with a double-click in the left list.")

    def click_world(self, spots, mode, keep_active, outline=False, turns=0, button="left"):
        if self.view is None:
            raise RuntimeError("The view isn't calibrated, or the camera moved since. Call calibrate_view first.")
        if self.view_area and self.front_area() != self.view_area:
            raise RuntimeError(f"Nothing was clicked: the view was set up for {self.view_area}, and another area is in front now. "
                               "Call fit_view with the area you want to work on.")
        if not 1 <= len(spots) <= 100:
            raise ValueError("Give 1 to 100 spots")
        if outline and len(spots) < 3:
            raise ValueError("An outline needs at least 3 corners")
        if turns and (mode != "tile" or len(spots) > 1 or not 1 <= turns <= 3):
            raise ValueError("turns is 1 to 3, for one feature or building at a time, with mode 'tile'")
        places = [self.view.pixel(*meters(s, mode), float(s.get("z") or 0)) for s in spots]
        # Check every spot before clicking any, so a bad one can't leave half a job.
        for place in places:
            now = anchor(place, self.desktop.window_at(place))
            if (now["class"], now["size"]) != (self.view_window["class"], self.view_window["size"]):
                self.view = None
                raise RuntimeError("A different window is covering the area view. Nothing was clicked.")
        if self.desktop.view_moved(self.view_mark):
            self.view = None
            raise RuntimeError("The area view changed since it was calibrated (camera, window or area). Nothing was "
                               "clicked. Call calibrate_view again.")
        for _ in range(turns):  # a right-click turns what is on the brush. Without a brush it opens a menu instead
            self.desktop.click(places[0], "right", 1, None)
            self.rest(0.3)
            if self.question_menu():
                self.desktop.press("escape")
                raise RuntimeError("Nothing was placed: no feature or building is on the brush. Choose it in the palette first.")
        if keep_active and len(places) > 1:  # shift keeps the brush, and has to stay down between them. The last one puts it away
            self.desktop.click(places[0], button, 1, "shift", then=places[1:-1])
            self.rest(0.15)
            places = places[-1:]
        for index, place in enumerate(places):
            self.desktop.click(place, button, 2 if outline and index == len(places) - 1 else 1, None)
            self.rest(0.15)
        self.rest(0.3)
        self.view_mark = self.desktop.view_mark(self.view_mark["points"])  # painting changes the picture too

    def question_menu(self):
        popup = getattr(self.desktop, "popup", None)
        return bool(popup and popup()[0])

    # ---- saving --------------------------------------------------------
    def save(self, timeout=60):
        if time.time() - self.bare < 20 and not self.areas():  # it would only show the same window again
            return False, popups.advice("A module must have at least one area to be valid.")
        if theirs := self.written and nextdoor.left(self.data, self.module, self.written, self.stamp()):
            return False, (f"the user has it open in their own toolset, too, and has changed there: {'; '.join(theirs)[:400]}. The Aurora toolset doesn't know that and would write over it. "
                           "Call close_toolset(keep_changes=false) and open_module again: then both work on the same files. After that do once more what wasn't saved yet")
        self.check.before_save()
        were = {**self.check.files(), **self.check.took} if self.module.exists() else {}
        unmarked = self.module.exists() and self.nothing_to_save()  # saved anyway, but without waiting long for it
        old, before, again = self.stamp(), self.stumbles, True
        self.act("save", {})
        deadline = time.time() + timeout
        while self.stamp() == old:
            self.desktop.panic.check()
            if again and self.stumbles > before:  # it stumbled before it wrote anything
                again = False
                self.act("save", {})
            if not self.desktop.takes_mouse and self.desktop.form()["class"] == "TdlgModuleSelect":
                self.act("button", {"text": "Cancel"})  # never save under another name: that could be another module
                return False, ("the toolset asked for a file name, so it has lost track of its file. That window was cancelled. "
                               "Tell the user, then close_toolset and open_module again.")
            if refused := self.refused():
                self.bare = time.time() if popups.without_area(refused) else 0.0
                return False, refused
            if unmarked and time.time() > deadline - timeout + 2:
                return True, f"Nothing to save: {self.module.name} has no changes since the last save."
            if time.time() > deadline:
                return False, (f"{self.module.name} didn't change on disk. Either there was nothing to save, a dialog is "
                               "waiting, or the main window isn't in front (in the script editor Ctrl+S saves the "
                               "script only).")
            self.rest(0.5)
        while True:  # wait for the write to finish
            last = self.stamp()
            time.sleep(0.06 if getattr(self.desktop, "fast", False) else 0.7)
            if self.stamp() == last and not getattr(self.desktop, "in_progress", bool)():
                break
        if refused := self.refused():  # the module is written, but without the area
            return False, refused
        self.whole()
        self.check.after_save()
        now = self.check.files()
        if (lost := handover.left_out(were, now)) and (folder := handover.folder_of(self.module, now)):
            handover.put(folder, lost)  # nobody can write into the module while it is open. The next save packs what lies there, see Jobs.give_back
        self.owed = lost
        self.last_save, self.done, self.written = time.time(), {}, self.stamp()
        self.pitfalls.helped("closing the message")
        said = "" if self.desktop.takes_mouse else self.desktop.output()
        return True, f"{self.module.name} saved. " + (f"The toolset says: {said[-600:]!r}. " if said else "") + f"In it: {self.check.changes()}"

    def refused(self):
        """What the toolset says instead of saving, or None. A mere message is closed: it would only be in the way."""
        find = getattr(self.desktop, "stuck_objects", lambda wait: [])
        if not (asked := self.question()):
            find(0)
            return None
        if asked[2] != ["OK"]:
            return popups.describe(asked)
        self.act("button", {"text": "OK"})
        if "temporary" in asked[1]:  # harmless
            return None
        self.stuck = find(2) if "invalid locations" in asked[1] else []
        return f"the toolset said: {asked[1]!r} (That window is closed.) {popups.advice(asked[1])}" + (f" It is: {', '.join(self.stuck)}." if self.stuck else "")

    def nothing_to_save(self, seconds=1.5):
        """The main window's title ends in * while something is unsaved. It may take a moment to appear."""
        if self.desktop.takes_mouse:
            return False
        end = time.time() + seconds
        while time.time() < end:
            window = self.desktop.form()
            if window["class"] != "TfrmFrame" or window["title"].rstrip().endswith("*"):
                return False
            self.desktop.panic.sleep(0.1)
        return True

    def save_often(self):
        """Between two steps: save by itself if there is unsaved work and the last save is a while ago. Never in the middle of
        something: not with a window open, nor right after something was chosen, which may be on the brush."""
        desk = self.desktop
        if (desk.takes_mouse or self.halted or time.time() - self.last_save < OFTEN or not self.module.exists()
                or self.last_act in ("choose", "menu", "popup", "button", "tab")):
            return False
        window = desk.form()
        if window["class"] != "TfrmFrame" or not window["title"].rstrip().endswith("*") or self.question() or desk.popup()[0] or not self.areas():  # without an area it can't be saved
            return False
        passed, self.save_trouble = self.save(timeout=20)
        return passed

    def stamp(self):
        return nextdoor.state_of(self.module)
