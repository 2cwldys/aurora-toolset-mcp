"""Which tools work where there is no Aurora toolset, which don't, and which line of the code needs one: the map for a module that is made without any of its windows.

    runtime\\python.exe aurora_mcp\\without_toolset.py            measures all of it, which takes some minutes, and says what is other than on the page
    runtime\\python.exe aurora_mcp\\without_toolset.py write      writes the tables into docs/WITHOUT_TOOLSET.md
    runtime\\python.exe aurora_mcp\\without_toolset.py TOOL ...   only these, with all that was seen of them

The real tools of the real server are called as on a computer that has no toolset: with a module that is open in the editor for files (byfiles.py), and with none open. What they are called with are the
calls of the kept results (kept.py) that need no installed game, and those below for what no kept result calls. Each time one of them asks for a window, the line of ours that wanted it is written down,
also where the tool goes on without it. A tool for hands is refused by that editor before it begins, so it is let through here, to hear which line it is. Each time that editor does what the toolset does
in its windows, that is written down, too. And each module that comes out of it is looked at from outside (checkup.py). Engine: it imports no library."""
import ast
import contextlib
import functools
import inspect
import linecache
import os
import re
import socket
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

HOME = Path(__file__).resolve().parent
PAGE = HOME.parent / "docs" / "WITHOUT_TOOLSET.md"
BEGINS, ENDS = "<!-- made by without_toolset.py -->", "<!-- until here -->"
STANDS_IN = ("byfiles.py", "paper.py", Path(__file__).name)  # who wants something there wants it for a line outside of them
HANDS_ON = {"act", "do", "background", "now", "jobs", "shown", "expect", "opened", "choose_blueprint"}  # they only do what another function wants of a window: that one is named
WORLD = "test_guests.world"  # the made-up game in which the calls below are played
# USUAL is what somebody has who said nothing about it: what is new is shown first, and here they say yes to it at once. All else is done directly
WAYS = FAST, USUAL, PLAIN, CLOSED = "in fast mode", "at the normal pace", "at the normal pace with previews off", "with no module open"
OPEN = FAST, USUAL, PLAIN
GROUPS = ALONE, PART, TOOLSET, ELSE = "On files alone", "In part", "Needs a toolset", "Needs something else"


class Line(NamedTuple):
    """A place in the code"""
    file: str      # libraries/tilesets/library.py
    function: str  # Jobs.by_import
    words: str     # self.do("menu", command="fileimport")
    number: int = 0

    def __str__(self):
        words = self.words if len(self.words) <= MOST else self.words[:MOST - 4].rstrip() + " ..."
        return f"`{self.file}:{self.number}` `{self.function}: {words}`".replace("|", "\\|")


MOST = 120  # letters of a statement that the page shows


class Tried(NamedTuple):
    tool: str
    when: str        # what is special in this call, in words
    why: str         # why it wasn't done, "" if it was
    line: Line       # and where it ended
    windows: tuple   # the Lines that wanted a window and got none
    by_files: tuple  # (what the editor for files did, such as "Work.renewed", the Line that wanted it), ...
    beside: tuple    # (another program that did a part of it, the Line that wanted it), ...
    fault: str       # what is wrong with the tool itself, not with where it runs
    seconds: float


# ---- what the code can't say itself ------------------------------------------------------------
class Stand(NamedTuple):
    """What the editor for files does in the place of the toolset"""
    file: str       # the toolset's own way: where it is
    function: str
    words: str
    does: str       # what is done there
    less: str = ""  # what doesn't become as in the toolset
    when: str = ""  # in which situation that is too little, so that it still takes a window


CLIMBS = ('self.choose_blueprint("creature", code, then="Edit")', "People get their levels and templates",
          "only the classes and their feats come in. Hit points, skills, spells, challenge rating and templates stay as they were", "levels above the first, or a template")
STANDS = {
    "Work.by_import": Stand("jobs.py", "Jobs.by_import", 'self.do("menu", command="fileimport")', "New things come into the module, through an import"),
    "Work.handed": Stand("jobs.py", "Jobs.handed", 'self.do("tab", tab=area, then="Close")', "Changed areas come into the module. They are closed for that and opened again"),
    "Work.slipped_in": Stand("jobs.py", "Jobs.slipped_in", "handover.put(folder, files)", "Scripts come into the folder where the toolset has the module unpacked"),
    "Work.taken_in": Stand("jobs.py", "Jobs.taken_in", 'self.do("tab", tab=area, then="Close")', "A whole area takes the place of the one there is"),
    "Work.renewed": Stand("jobs.py", "Jobs.renewed", "self.drv.anew(between)", "The module is closed, its file is changed, and it is opened again"),
    "Work.haks_by_window": Stand("jobs.py", "Jobs.haks_by_window", 'self.do("menu", command="module properties")', "Haks come into the list of the module"),
    "Work.start_at": Stand("jobs.py", "Jobs.start_at", 'self.do("button", text="Paint Start Location")', "Players begin there"),
    "Work.choose_blueprint": Stand("jobs.py", "Jobs.renew", 'self.choose_blueprint(kind, code, then="Update Instances")', "All copies become like their blueprint",
                                   "at the normal pace the things that somebody wears are only named in the .git afterwards, as in a blueprint, and not whole"),
    "Work.trained": Stand("jobs.py", "Jobs.trained", *CLIMBS),
    "Work.people": Stand("jobs.py", "Jobs.trained", *CLIMBS),
    "Work.put_down": Stand("jobs.py", "Jobs.put_down", "self.click(area, lambda: self.choose_blueprint(kind, what)", "A thing is clicked into an area",
                           "at the normal pace the .gic gets no note for it, and a waypoint or a sound has the wrong number of its kind in the .git"),
    "Work.build": Stand("jobs.py", "Jobs.build", "self.click(area, lambda: self.choose_building(entry)", "A building is clicked into an area"),
    "Work.hang_doors": Stand("jobs.py", "Jobs.hang_doors", 'self.click(area, functools.partial(self.choose_blueprint, "door", blueprint)', "Doors are clicked into their doorways"),
    "Work.new_area": Stand("jobs.py", "Jobs.new_area", 'self.do("menu", command="area wizard")', "A new area is made in a wizard"),
    "Work.shape_as": Stand("jobs.py", "Jobs.shape_as", 'self.do("button", text="sbTerrain")', "Ground is painted"),
    "Work.atmosphere": Stand("jobs.py", "Jobs.atmosphere", "self.mood_window(area, mood)", "Light, fog, weather and sounds are set",
                             "at the normal pace ShadowOpacity is a field of another type than the toolset writes"),
    "Work.link": Stand("jobs.py", "Jobs.link", 'self.do("button", text="Setup Area Transition")', "Two doors lead to each other"),
    "Work.renamed": Stand("jobs.py", "Jobs.renamed", 'self.edit(path, {"Tag": tag}, number=number)', "A thing gets another tag"),
    "Open.edits": Stand("aurora_mcp.py", "open_script", 'work.do("menu", command="script editor")', "Scripts are written and compiled in the script editor. Here the game's own compiler does it"),
    "Open.save": Stand("driver.py", "Driver.save", 'self.act("save", {})', "The module is saved"),
}
# and what only keeps the books, or belongs to one of those
BOOKS = {"Open.act", "Open.verdict", "Open.areas", "Open.front_area", "Open.nothing_to_save", "Open.question", "Open.save_often", "Open.show_area", "Open.stamp", "Open.start_lost", "Work.any_area", "Work.do"}
# The windows for which there is nothing else yet: (the function that wants one, a part of its statement, how the situation begins, what is done there, whether files could do it, and why)
WINDOWS = (
    ("Jobs.properties", '"module properties"', "", "The settings of the module, in its window", "yes", "they are fields of module.ifo, and guides/module.md says which word is which field"),
    ("Jobs.properties", '"area properties"', "", "The settings of an area, in its window", "yes", "they are fields of its .are and .git, and guides/areas.md says which word is which field"),
    ("Jobs.find_object", "", "for somebody", "The one who speaks is looked for in the toolset's list, and gets the conversation in the window", "yes", "it is one field of the entry in the .git. Fast mode writes it already"),
    ("Jobs.find_object", "", "place, turn", "It is looked for in the toolset's list, and its window is filled in", "yes", "it is an entry in the .git. Fast mode writes these fields already"),
    ("Jobs.find_object", "", "", "It is looked for in the toolset's list, and its window is filled in", "yes", "it is an entry in the .git. What is missing is which word of the window is which field"),
    ("Jobs.blueprint", "", "a setting of a creature", "A copy of the blueprint is opened, and its window is filled in", "yes", "it is a field of the .utc, and guides/creatures.md says which word is which field"),
    ("Jobs.blueprint", "", "name, price", "The same for an item, with its effects", "yes", "they are fields of the .uti. guides/items.md says which, and itempropdef.2da has the rows of the effects"),
    ("Jobs.blueprint", "", "a door", "The same for all that is neither a creature nor an item", "yes", "they are fields of the .utd, .utp, .utm, .uts or .utw. What is missing is which word of the window is which field"),
    ("Jobs.blueprint", "", "", "The blueprint, or a copy of it, is opened, and its window is filled in", "yes", "fast mode writes these files already"),
    ("Jobs.trained", "", "", CLIMBS[1], "partly", "hit points, skills and spells are fields of the .utc, and levels.py reads tables for them. How the toolset reckons the challenge rating and what a template changes stands nowhere here"),
    ("Plan.link", "", "", "Triggers get their goal in the window for it, and a waypoint where players arrive", "yes", "it is two fields of a trigger, as of a door, and the waypoint. What is there knows only doors"),
    ("Jobs.in_the_editor", "", "", "The conversation editor, for entries of the journal and for some gestures", "yes", "they are fields of the .dlg, but nothing here writes the journal itself yet (module.jrl)"),
    ("do_steps", "", "", "Clicks, keys and texts in one go, one after the other", "no", "they are steps of the tools for hands, and each of those says what does its work"),
)
BEHIND = (  # the windows that the source of jobs.py reaches in the editor for files, too, and that nobody ever gets to there: (the function, a part of its statement, why)
    ("Jobs.free_creatures", "self.view(area)", "only after the toolset has refused to save an area because somebody stands in a wall there. The editor for files saves it, and nobody is moved"),
    ("Jobs.locate", "self.do(", "only if a thing that was clicked into an area hangs in a tree, or stands beside its spot. In the files it stands where it was put"),
    ("Jobs.expect", "self.desk.until(", "only while a second script is opened in the script editor. In the editor for files a script is opened by its name"),
)
READ = {"stop_recording": "start_recording"}  # {what can't be measured: what comes first and needs a window already}
NOWHERE = "It isn't on this computer."  # what each toolset says while this measures
DRAWS = "a browser that draws unseen, as each Windows has one"  # nothing has to be fetched for it, so a tool that uses it doesn't need something else
STARTED = "a program of its own, which wasn't started for this"
SERVED = "a server on this computer, such as a local model"
WINDOW = re.compile(r"\bself\.(?:desk\.|drv\.act\(|(?:do|click|tree|view)\()")  # how a job works in a window
BEYOND = re.compile(r"(?<![\w.])(?:online\.fetch|outside\.(?:begin|run)|turns\.run(?:_there)?)\(")  # how somebody in here asks the internet or starts a program


# ---- where in the code something is ------------------------------------------------------------
def line_of(frame, at=None, further=True):
    """The innermost line of the server that is at work, without what only stands in or hands on. at: the step in its code, else where it is now. further: whoever called it will do, too"""
    while frame:
        code, file = frame.f_code, frame.f_code.co_filename.replace("\\", "/")
        name = code.co_qualname.split(".<locals>")[0]
        if "/aurora_mcp/" in file and Path(file).name not in STANDS_IN and name.split(".")[-1] not in HANDS_ON:
            first, last, left, right = list(code.co_positions())[(frame.f_lasti if at is None else at) // 2]
            lines = [line.encode() for line in linecache.getlines(code.co_filename)[first - 1:last]]
            lines[-1] = lines[-1][:right]
            lines[0] = lines[0][left:]
            return Line(file.rpartition("/aurora_mcp/")[2], name, " ".join(b" ".join(lines).decode().split()), first)
        frame, at = frame.f_back if further else None, None
    return None


def line_of_error(err):
    """The same for an error: where it came up"""
    trace, out = err.__traceback__, None
    while trace:  # a frame that is over says no longer where it was, the trace does
        out, trace = line_of(trace.tb_frame, trace.tb_lasti, False) or out, trace.tb_next
    return out


@functools.cache
def functions(file):
    """{Jobs.by_import: (its code with all blanks as one, the number of its first line)} of a file of the server"""
    text, out = (HOME / file).read_text("utf-8"), {}

    def walk(node, within):
        for one in ast.iter_child_nodes(node):
            name = f"{within}{one.name}" if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else ""
            if name and not isinstance(one, ast.ClassDef):
                out[name] = " ".join(ast.get_source_segment(text, one).split()), one.lineno
            walk(one, f"{name}." if isinstance(one, ast.ClassDef) else within)
    walk(ast.parse(text), "")
    return out


def beyond():
    """{library or "engine": [Lines]} of all that asks the internet or starts a program. On paper nobody does that, so it is read and not measured"""
    out = defaultdict(list)
    for path in (*sorted(HOME.glob("*.py")), *sorted((HOME / "libraries").glob("*/*.py"))):
        if path.name.startswith("test_") or path.name in (*STANDS_IN, "outside.py", "turns.py", "kept.py"):  # these are how it is done, and what only tests do
            continue
        file = path.relative_to(HOME).as_posix()
        for name, (code, _) in functions(file).items():
            for hit in BEYOND.finditer(code):
                deep = 0
                for at in range(hit.end() - 1, len(code)):
                    deep += (code[at] in "([{") - (code[at] in ")]}")
                    if not deep:
                        break
                out["engine" if path.parent == HOME else path.parent.name].append(found(file, name, code[hit.start():at + 1]))
    return out


def found(file, function, words):
    """The Line of a statement as it is now, None if it isn't there any more. words: its beginning will do"""
    path = HOME / file
    if not path.is_file():
        return None
    lines = path.read_text("utf-8").splitlines()
    code, first = functions(file).get(function) or ((" ".join(" ".join(lines).split()), 1) if function == path.stem else ("", 1))  # the name of a file stands for what is in no function
    if not code or words not in code:
        return None
    number = next((n for n, line in enumerate(lines[first - 1:], first) if words[:40] in " ".join(line.split())), first)
    return Line(file, function, words, number)


def doors():
    """{function of jobs.py that wants a window: how one gets to it, such as "saved > free_creatures"} in the editor for files, read from the source: calls only show where they themselves come to. What
    comes behind a window doesn't count, for nobody gets there"""
    import byfiles
    order = byfiles.Work.__mro__
    called = {name for path in (*HOME.glob("*.py"), *HOME.glob("libraries/*/*.py")) if not path.name.startswith("test_") and path.name not in (*STANDS_IN, "jobs.py", "plans.py")
              for name in re.findall(r"\b(?:jobs\(\)|work)\.(\w+)\(", path.read_text("utf-8"))}
    todo, out, seen = [(name, order, name) for name in sorted(called)], {}, set()
    while todo:
        name, kinds, way = todo.pop(0)
        fn = next((vars(kind)[name] for kind in kinds if name in vars(kind)), None)
        if not inspect.isfunction(fn) or fn in seen:
            continue
        seen.add(fn)
        its = fn.__qualname__
        code, _ = functions(Path(fn.__code__.co_filename).name).get(its, ("", 0))
        if its.startswith("Jobs.") and WINDOW.search(code):
            out[its] = way
            continue
        behind = order[next((n for n, kind in enumerate(order) if kind.__name__ == its.split(".")[0]), 0) + 1:]
        todo += [(one, behind if above else order, f"{way} > {one}") for above, one in re.findall(r"\b(?:self|(super\(\)))\.(\w+)", code)]
    return out


# ---- the server without a toolset ----------------------------------------------------------------
def in_its_place():
    """{(byfiles.Work or byfiles.Open, a name in it)} of all that does without a window what the toolset's driver and jobs do in one"""
    import aurora_mcp
    import byfiles
    import jobs
    return {(ours, name) for ours, theirs in ((byfiles.Work, jobs.Jobs), (byfiles.Open, aurora_mcp.Driver)) for name in dir(theirs)
            if not name.startswith("__") and callable(getattr(theirs, name)) and callable(getattr(ours, name, None)) and getattr(ours, name) is not getattr(theirs, name)}


@contextlib.contextmanager
def watched():
    """No toolset is on this computer meanwhile, whatever really is. Hears each wish for a window, each time the editor for files did what the toolset does in one, and what it says about a tool for hands,
    which goes on here all the same -> ([Line], [(name, Line)], [text])"""
    import byfiles
    import editors
    before, wished, did, refused, refuses = [], [], [], [], byfiles.Files.refuses

    def put(kind, name, new):
        before.append((kind, name, vars(kind).get(name)))
        setattr(kind, name, new)

    def refusing(self, *given):
        RuntimeError.__init__(self, *given)
        line = line_of(sys._getframe(1))
        if line and not line.words.startswith(("getattr(", "hasattr(")):  # those have an answer for that
            wished.append(line)

    def let_through(self, tool):
        many = len(wished)
        refused.extend(one for one in [refuses(self, tool)] if one)
        del wished[many:]  # it only says so
        return ""

    def noted(kind, name, fn):
        @functools.wraps(fn)
        def noting(self, *given, **more):
            if name == "trained":  # it is asked for everybody, and mostly has nothing to do
                counts = any(left or climb for _, left, climb, *_ in given[0] if left is not None)
            else:  # else it is a part of what is noted already
                counts = Path(sys._getframe(1).f_code.co_filename).name not in (*STANDS_IN, "plans.py")
            if counts:
                did.append((f"{kind.__name__}.{name}", line_of(sys._getframe(1))))
            return fn(self, *given, **more)
        return noting
    try:
        for one in editors.EDITORS:
            if one.windows:  # so nothing of the page depends on what this computer has
                for name, instead in (("lacking", lambda: NOWHERE), ("running", lambda: False), ("holds", lambda module: False)):
                    put(one, name, instead)
        put(byfiles.Files, "refuses", let_through)
        put(byfiles.NoWindow, "__init__", refusing)
        for kind, name in in_its_place():
            put(kind, name, noted(kind, name, getattr(kind, name)))
        yield wished, did, refused
    finally:
        for kind, name, old in reversed(before):
            if old is None:
                delattr(kind, name)
            else:
                setattr(kind, name, old)


@contextlib.contextmanager
def nobody_starts(used):
    """No program is started and no window opens meanwhile, whatever a call wants. used: there it is written down, and who talks with a server on this computer"""
    popen, start, connect = subprocess.Popen.__init__, getattr(os, "startfile", None), socket.socket.connect

    def refuse(self, command, *given, **more):
        used.append((STARTED, line_of(sys._getframe(1))))
        raise OSError(f"No {Path(str(command if isinstance(command, (str, Path)) else command[0])).stem} is started here")

    def connecting(self, address):
        used.append((SERVED, line_of(sys._getframe(1))))
        return connect(self, address)
    subprocess.Popen.__init__, socket.socket.connect = refuse, connecting
    if start:
        os.startfile = lambda path, *given: refuse(None, path)
    try:
        yield
    finally:
        subprocess.Popen.__init__ = popen
        del socket.socket.connect
        if start:
            os.startfile = start


# ---- calls ------------------------------------------------------------------------------------------
REAL = ("open_module", "close_toolset", "scripts_made", "looks_first")  # what paper.opened puts something else in the place of
LIES = "It says that it is done, and the file of the module hasn't got it"
THOUGH = ", though the answer says that it is"  # what the page adds then to what isn't done


def answered(tool, values, proof=None):
    """Calls a tool as a client does -> (why it wasn't done, where that was, what is wrong with the tool itself). proof: whether what it says is true, by the files of the module"""
    import aurora_mcp
    from mcp.server.mcpserver.exceptions import ToolError
    try:
        answer = aurora_mcp.mcp._tool_manager.get_tool(tool).fn(**aurora_mcp.called_so(tool, values))
    except ToolError as err:
        cause = err.__cause__ or err
        ours = isinstance(cause, (ToolError, ValueError, RuntimeError, OSError)) or isinstance(cause, AttributeError) and hasattr(aurora_mcp.Driver, str(cause.name))
        return " ".join(str(err).split()), line_of_error(cause), "" if ours else f"{type(cause).__name__}: {cause}"
    if proof and aurora_mcp.session and not proof(aurora_mcp.session.check.files()):
        return LIES, None, LIES
    text = "\n".join(one for one in (answer if isinstance(answer, (list, tuple)) else [answer]) if isinstance(one, str))
    return next((line for line in text.splitlines() if line.startswith(("STOPPED", "No module is open"))), "") if tool in ("do_steps", "check_haks", "run_skill") else "", None, ""


def played(world, calls, way=FAST, by_then=None):
    """Each call (tool, what is special in it, {value}, and perhaps a proof with the toolset's own way), in the order they are given -> ([Tried], {module: [what is wrong with it afterwards]}).
    In the place of a call a function may stand: what the user does meanwhile. by_then: what such a function keeps for the next way. What is only shown gets their yes at once, unless make_it comes next"""
    import aurora_mcp
    import checkup
    import paper
    import rehearsal
    real, out, used = {name: getattr(aurora_mcp, name) for name in REAL}, [], []

    def heard(whose, stand_in):
        """A stand-in for another program that says when it is used"""
        @functools.wraps(stand_in)
        def used_now(*given, **more):
            used.append((whose, line_of(sys._getframe(1))))
            return stand_in(*given, **more)
        return used_now
    ours = lambda where: Path(where.__file__).parent == HOME  # what a library has in its place there is a matter of its own
    world = world._replace(programs={who: (needs, heard(f"the {who}" + (f" ({', '.join(needs)})" if needs else ""), what)) for who, (needs, what) in world.programs.items()},
                           instead=tuple((where, name, heard(where.__name__.capitalize(), what) if callable(what) and ours(where) else what) for where, name, what in world.instead))
    with nobody_starts(used), paper.opened(world, looks_first=way == USUAL) as module, watched() as (wished, did, refused):
        os.environ["AURORA_TRIAL"] = ""  # as for a user, also where trials run: they give each module another name
        vars(aurora_mcp).update(real)
        aurora_mcp.phone.strip = heard(DRAWS, aurora_mcp.phone.strip)
        os.environ.pop("AURORA_TOOLSET", None)
        aurora_mcp.session, rehearsal.strict = None, False
        if way != CLOSED:
            aurora_mcp.open_module("on_paper")  # it takes the editor for files by itself, for there is no other
        aurora_mcp.fast_mode(way in (FAST, CLOSED))
        files = lambda: {} if way == CLOSED else {path.stem: path.read_bytes() for path in sorted((module.home / "modules").glob("*.mod"))}
        faults = lambda names: {name: checkup.wrong(module.home / "modules" / f"{name}.mod", game=False) for name in names}
        was = files()
        before = {fault for its in faults(was).values() for fault in its}
        for call, after in zip(calls, [*calls[1:], None]):
            if callable(call):
                call(module, {} if by_then is None else by_then)
                continue
            for one in (wished, did, used, refused):
                one.clear()
            began = time.perf_counter()
            why, line, fault = answered(call[0], *call[2:4])
            if way == USUAL and why in ("", LIES) and (one := aurora_mcp.open_wish()) and not (after and after[0] == "make_it"):  # it was only shown
                why, line, fault = answered("make_it", {"number": one.number, "user_said": "yes"}, *call[3:4])
            seconds, asked = time.perf_counter() - began, [*wished]
            if refused:  # the editor has said why. Where it would have stumbled is the line
                asked, why, fault = asked or [line], refused[0], ""
            elif why == LIES:
                line = found(*call[4])
            elif why and way != CLOSED and not asked and not used and line and (fault or "has no attribute" in why):
                asked = [line]  # it takes the module for one that the toolset has open, and stumbles
            out.append(Tried(*call[:2], why, line, *(tuple(dict.fromkeys(one)) for one in (asked, did, used)), fault, seconds))
        changed = [name for name, data in files().items() if data != was.get(name, was.get(name.removesuffix("_agent")))]  # a copy begins as what it is a copy of
        return out, {name: [fault for fault in its if fault not in before] for name, its in faults(changed).items()}


def another_module(module, by_then):
    """The user has a module besides, and the agent has worked in a copy of it: it is as the first calls have made this one"""
    import aurora_mcp
    data = by_then.setdefault("file", (aurora_mcp.session or module).module.read_bytes())
    for name in ("harbor", "harbor_agent"):
        (module.home / "modules" / f"{name}.mod").write_bytes(data)


def two_triggers(module, _):
    """The user has drawn one in each area, which only the toolset can"""
    import aurora_mcp
    from module_check import load_gff, packed
    from nwn import gff
    kept = aurora_mcp.session.check.kept if aurora_mcp.session else {}
    for area in ("hall", "cellar") if kept else ():
        for ending, fields in (("gic", {"Comment": gff.CExoString("")}), ("git", {"Tag": gff.CExoString(f"{area.upper()}_GATE"), "XPosition": gff.Float(5.0), "YPosition": gff.Float(5.0), "Geometry": gff.List([
                gff.Struct(3, PointX=gff.Float(x), PointY=gff.Float(y), PointZ=gff.Float(0.0)) for x, y in ((0, 0), (3, 0), (3, 3), (0, 3))])})):
            root, kind = load_gff(kept[f"{area}.{ending}"])
            root["TriggerList"] = gff.List([gff.Struct(1, **fields)])
            kept[f"{area}.{ending}"] = packed(root, kind)


def a_download(module, by_then):
    """The user got a hak and an .erf from somebody"""
    for file, name in ((module.home / "hak" / "my_things.hak", "gift.hak"), (module.home / "erf" / "gift.erf", "gift.erf")):
        (module.home / "workspace" / name).write_bytes(by_then.setdefault(name, file.read_bytes() if file.is_file() else b""))


def a_tag(module, _):
    """The user puts a tag on something in the page of the last preview"""
    import aurora_mcp
    import flags
    flags.changed(aurora_mcp.DATA / "stage", module.scenes[-1], flags=[{"n": 1, "words": "bigger", "at": [1, 1, 0], "up": [0, 0, 1], "look": "", "part": [], "seen": [1]}])


def fields_in(files, name):
    """The fields of a file of the module, {} if it isn't there"""
    from module_check import load_gff
    return load_gff(files[name])[0] if name in files else {}


IN_ITS_WINDOW = ("jobs.py", "Jobs.blueprint", "self.choose_blueprint(kind, copy_of or name")  # the toolset's own way, for what is only said to be done
HALL, CHEST = "Hall", "Hall > HALL_CHEST"
# What no kept result calls, and what a tool does otherwise in another situation: (tool, that situation, {what it is called with}, and for what may only be said: whether the
# files have it, and the toolset's own way). All of them in this order and in one module
CALLS = [
    ("change_2da", "", {"table": "placeables", "changes": [{"row": "new", "copy_of": 0, "set": {"Label": "Mine"}}], "hak": "my_rules"}),
    ("new_area", "", {"name": HALL, "tileset": "tkeep", "width": 6, "height": 6, "rooms": "an empty hall"}), ("new_area", "", {"name": "Cellar", "tileset": "tkeep", "width": 4, "height": 4}),
    ("place", "", {"area": HALL, "things": [{"kind": "building", "what": "Exit 1", "x": 0, "y": 5}]}), ("place", "", {"area": "Cellar", "things": [{"kind": "building", "what": "Exit 1", "x": 1, "y": 1}]}),
    another_module,
    ("place", "", {"area": HALL, "things": [{"kind": "placeable", "what": "Chest", "x": 25, "y": 25, "tag": "HALL_CHEST"}, {"kind": "creature", "what": "Commoner", "x": 25, "y": 15},
                                            {"kind": "door", "what": "nw_door_normal", "x": 5, "y": 51, "tag": "HALL_DOOR"}]}),
    ("place", "", {"area": "Cellar", "things": [{"kind": "door", "what": "nw_door_normal", "x": 15, "y": 11, "tag": "CELLAR_DOOR"}]}),
    ("link_areas", "", {"area": HALL, "tag": "HALL_DOOR", "to_area": "Cellar", "to_tag": "CELLAR_DOOR"}), two_triggers,
    ("link_areas", "with a trigger instead of a door", {"area": HALL, "tag": "HALL_GATE", "to_area": "Cellar", "to_tag": "CELLAR_GATE"}),
    ("make_script", "", {"name": "lever", "code": "void main()\n{\n    SpeakString(\"Click\");\n}"}), ("change_script", "", {"name": "lever", "changes": [{"old": "Click", "new": "Clack"}]}),
    ("write_script", "", {"name": "lever", "code": "void main() {}"}), ("compile_script", "", {"name": "lever"}),
    ("guide", "", {"topic": "start"}), ("color_chart", "", {"what": "skin"}), ("list_tilesets", "", {}), ("describe_tiles", "", {"tileset": "tkeep"}), ("original_areas", "", {"tileset": "tkeep"}),
    ("read_script", "a script of the game", {"name": "nwscript", "contains": "ActionSit"}), ("read_script", "a script of the module", {"name": "lever"}),
    ("find_blueprints", "", {"kind": "placeable", "contains": "chest"}), ("shape_terrain", "", {"area": HALL, "steps": [{"do": "paint", "what": "Water", "box": [3, 3, 3, 3]}]}),
    # ---- settings
    ("set_properties", "where players begin", {"what": "module", "values": {"Start": "Hall at 25, 20"}}),
    ("set_properties", "another setting of the module", {"what": "module", "values": {"Description": "A keep"}}),
    ("set_properties", "which script runs at an event of the module", {"what": "module", "values": {"OnClientEnter": "lever"}}),
    ("set_properties", "light, weather and size of an area", {"what": HALL, "values": {"Mood": "dark, blue mist"}}),
    ("set_properties", "another setting of an area", {"what": HALL, "values": {"No Rest": True}}),
    ("set_properties", "place, turn and size of a thing", {"what": CHEST, "values": {"x": 26, "facing": 90, "scale": 1.2}}),
    ("set_properties", "the tag of a thing", {"what": CHEST, "values": {"Tag": "OLD_CHEST"}}),
    ("set_properties", "another setting of a thing", {"what": CHEST, "values": {"Locked": True}}),
    ("set_properties", "which script runs when a thing is used", {"what": CHEST, "values": {"OnUsed": "lever"}}),
    ("edit_blueprint", "a creature", {"name": "strong_man", "kind": "creature", "copy_of": "Commoner", "values": {"Skin": "blue", "Strength": 16}},
     lambda files: fields_in(files, "strong_man.utc").get("Str") == 16, IN_ITS_WINDOW),
    ("edit_blueprint", "somebody who is in the module already", {"name": "strong_man", "values": {"Strength": 18}}, lambda files: fields_in(files, "strong_man.utc").get("Str") == 18, IN_ITS_WINDOW),
    ("edit_blueprint", "a setting of a creature that only its window knows", {"name": "tough_man", "kind": "creature", "copy_of": "Commoner", "values": {"Natural AC": 5}},
     lambda files: fields_in(files, "tough_man.utc").get("NaturalAC") == 5, IN_ITS_WINDOW),
    ("edit_blueprint", "name, price and effects of an item", {"name": "my_blade", "kind": "item", "copy_of": "nw_wswls001", "values": {"Item Name": "Frostbite", "Additional Cost": 200},
                                                              "effects": [{"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}]},
     lambda files: len(fields_in(files, "my_blade.uti").get("PropertiesList", ())) == 1, IN_ITS_WINDOW),
    ("edit_blueprint", "a door, placeable, shop, sound or waypoint", {"name": "my_box", "kind": "placeable", "copy_of": "plc_chest1", "values": {"Locked": True}}),
    ("change_armor", "", {"name": "my_mail", "pieces": {"torso": 3}, "copy_of": "nw_aarcl004"}),
    ("write_conversation", "with an entry for the journal", {"name": "talk", "lines": [{"text": "Hello", "quest": "find_it", "quest_entry": 1}], "speaker": "strong_man"}),
    ("write_conversation", "for somebody without a blueprint in the module", {"name": "chat", "lines": [{"text": "Hello"}], "speaker": "Commoner"}),
    # ---- hands and eyes
    ("look", "", {}), ("list_controls", "", {}), ("click", "", {"x": 5, "y": 5}), ("drag", "", {"x": 5, "y": 5, "x2": 9, "y2": 9}), ("scroll", "", {"x": 5, "y": 5, "direction": "up"}),
    ("type_text", "", {"text": "a"}), ("press_key", "", {"keys": "enter"}), ("wait", "", {"seconds": 0}), ("do_steps", "clicks and keys", {"steps": [{"action": "key", "keys": "enter"}]}),
    ("do_steps", "whole tools", {"steps": [{"tool": "read_2da", "table": "placeables"}, {"tool": "look_up", "question": "ActionSit"}]}),
    ("choose_menu", "", {"command": "file save"}), ("choose_popup", "", {"command": "Properties"}), ("save_preview", "", {"name": "hall"}), ("clear_previews", "", {}),
    ("start_recording", "", {}), ("stop_recording", "", {"name": "hall"}), ("read_lists", "", {}), ("choose_item", "", {"path": ["Areas"]}), ("read_form", "", {}), ("set_parameters", "", {"values": {}}),
    ("pick_color", "", {"part": "Skin", "number": 3}), ("choose_file", "", {"name": "a.erf"}), ("read_table", "", {}), ("choose_cell", "", {"row": "Hide"}), ("read_choices", "", {"id": "Tag"}),
    ("set_field", "", {"id": "Tag", "value": "A"}), ("choose_tab", "", {"name": "Classes"}), ("press_button", "", {"text": "OK"}), ("move_camera", "", {"move": "left"}), ("fit_view", "", {"area": HALL}),
    ("calibrate_view", "", {"area": "hall", "southwest": [0, 9], "southeast": [9, 9], "northeast": [9, 0], "northwest": [0, 0]}), ("click_world", "", {"spots": [{"x": 1, "y": 1}], "mode": "tile"}),
    # ---- what is there
    ("area_map", "", {"area": HALL}), ("list_door_slots", "", {"area": HALL}), ("verify_terrain", "", {"area": HALL, "corners": [{"x": 3, "y": 3, "terrain": "Water"}]}), ("save_module", "", {}),
    ("inspect_module", "", {}), ("read_fields", "", {"resource": "module.ifo"}), ("verify_field", "", {"resource": "hall.are", "path": "Tileset", "expected": "tkeep"}),
    ("verify_object", "", {"area": HALL, "match": "HALL_CHEST"}), ("verify_transitions", "", {}), ("verify_loot", "", {"area": HALL}), ("inspect_monsters", "", {"area": HALL}),
    ("verify_creature", "", {"area": HALL, "match": "Commoner"}), ("where_fits", "", {"area": HALL, "what": "Storage Room 1"}), ("review_area", "", {"area": HALL}), ("resume", "", {}),
    ("list_custom_content", "", {}), ("read_2da", "", {"table": "placeables"}), ("study_2da", "", {"table": "placeables"}),
    # ---- models and haks
    ("make_placeable", "", {"hak": "my_things", "code": "my_tower", "name": "Small Tower", "model": "tower.glb", "height": 3}),
    ("make_item", "", {"hak": "my_things", "code": "my_sword", "name": "Tower Sword", "model": "tower.glb", "base": "longsword", "height": 1}),
    ("make_armor", "", {"hak": "my_things", "code": "my_vest", "name": "Wool Vest", "model": "vest.glb"}), ("add_haks", "", {"haks": ["my_rules"], "on_top": True}),
    ("make_hak", "a hak", {"hak": "my_other", "files": ["my_things > my_tower.mdl"]}), ("make_hak", "an .erf with things of the module", {"hak": "gift.erf", "files": [HALL]}),
    ("look_in_hak", "", {"hak": "my_things"}), ("check_haks", "a hak that is named", {"hak": "my_things"}), ("check_haks", "those of the module", {}),
    ("merge_2da", "", {"tables": ["placeables"], "hak": "my_merged", "haks": ["my_rules", "my_things"]}), ("show_in_game", "", {"how": "now", "haks": ["my_things"]}),
    ("verify_custom_content", "", {"haks": ["my_things"]}), a_download, ("install_custom_content", "into the folders of the game", {"source": "gift.hak"}),
    ("install_custom_content", "into the module", {"source": "gift.erf", "into_module": True}), ("make_release", "a module that is named", {"module": "harbor"}), ("make_release", "the open module", {}),
    ("update_original", "", {"module": "harbor", "user_said": "yes, update it"}), ("armor_pieces", "", {"piece": "torso"}), ("repair_model", "", {"model": "tower.glb"}),
    ("study_movements", "", {"what": "c_wolf"}), ("model_for_blender", "", {"what": "plc_chest1"}),
    # ---- what is only shown, other modules, and what it keeps in mind
    ("preview", "what there is in the game", {"what": "plc_chest1"}), a_tag, ("look_at_tags", "", {"number": 1}),
    ("preview", "what a tool would make", {"tool": "make_placeable", "values": {"hak": "my_things", "code": "my_keep", "name": "Keep", "model": "tower.glb"}}),
    ("make_it", "", {"user_said": "yes"}), ("preview", "an area of the module", {"area": HALL}), ("store", "to look into other modules", {"do": "add", "what": "harbor"}),
    ("store", "to take something out of them", {"do": "take", "what": "harbor > Cellar"}), ("store", "to give it an area of the module", {"do": "give", "what": HALL}),
    ("save_skill", "", {"name": "my_row", "description": "one more row", "calls": [1]}), ("run_skill", "", {"name": "my_row"}), ("world", "", {"says": "a cold kingdom"}),
    ("prefer", "", {"what": "preview", "choice": "off"}), ("save_note", "about the module or the toolset", {"text": "a note"}), ("mobile_mode", "", {"on": True}), ("mobile_mode", "", {"on": False}),
    ("close_toolset", "", {"keep_changes": True}), ("open_module", "", {"module": "harbor"}), ("open_module", "a new module", {"module": "fresh", "create": True}),
    ("new_area", "in a new module", {"name": "Yard", "tileset": "tkeep", "width": 4, "height": 4}), ("fast_mode", "", {"on": False}),
]


def cases():
    """All that is called: (its name, a function that makes up its game, [calls])"""
    import kept
    import trips
    yield "calls of its own", lambda: kept.world_of("engine", WORLD)._replace(programs={}), CALLS
    for case in trips.cases():
        yield case.name, functools.partial(kept.world_of, case.name.split("/")[0], case.world), [(tool, "", values) for tool, values in map(kept.meant, case.calls)]


def measured(names=(), say=lambda *_: None):
    """-> ({way: [Tried]}, {way: {"case: module": [what is wrong with it afterwards]}}). names: only the cases in which one of these tools is called"""
    tried, wrong = {way: [] for way in WAYS}, {way: {} for way in WAYS}
    for case, world, calls in cases():
        if names and not any(call[0] in names for call in calls if not callable(call)):
            continue
        by_then, began = {}, time.perf_counter()
        for way in WAYS:
            some, its = played(world(), calls, way, by_then)  # each time a new game: a made-up model that has said all it had to say says nothing any more
            tried[way] += [one for one in some if not names or one.tool in names]
            wrong[way] |= {f"{case}: {module}": faults for module, faults in its.items()}
        say(f"{case}: {len(calls)} calls, {time.perf_counter() - began:.1f} s")
    return tried, wrong


# ---- the page --------------------------------------------------------------------------------------
class Row(NamedTuple):
    tool: str
    library: str    # or "engine"
    group: str      # one of GROUPS
    needs: tuple    # ((in which situation, Line, what is done there, whether files could do it or what does it instead), ...): what isn't done without a window
    stands: tuple   # what the editor for files does for it: ("Work.renewed", ...)
    beside: tuple   # ((another program, Line), ...)
    opened: str     # whether a module has to be open: "yes", "no", or "for a part of it"
    passed: tuple   # the Lines that ask for a window and go on without one
    read: str = ""  # why it was read and not measured


def told(tool, line, when):
    """What is done in that window, and whether files could do it and why. For a tool for hands: what does its work there, as it says itself"""
    import aurora_mcp
    import byfiles
    if line and tool not in byfiles.INSTEAD and (known := next((one[3:] for one in WINDOWS if one[0] == line.function and one[1] in line.words and when.startswith(one[2])), None)):
        return known[0], f"{known[1]}: {known[2]}"
    text = " ".join((aurora_mcp.mcp._tool_manager.get_tool(tool).fn.__doc__ or "").split()).replace("|", "\\|")
    return re.match(r".+?\.(?= [A-Z]|$)|.*", text)[0], byfiles.INSTEAD.get(tool, "nothing says so yet").replace("|", "\\|")


def row_of(tool, library, tried):
    """tried: {way: [Tried]} of this tool"""
    fast, usual, plain, closed = (tried[way] for way in WAYS)
    every, refused = [*fast, *usual, *plain, *closed], lambda one: bool(one.why and (one.windows or one.why == LIES))
    wanted = lambda one: one.line if one.why == LIES else one.windows[-1]
    needs = {(f"{one.when}{THOUGH * (one.why == LIES)}", wanted(one)): None for one in fast if refused(one)}
    for way, some, before in ((USUAL, usual, (fast,)), (PLAIN, plain, (fast, usual))):  # said once: where it begins
        needs |= {(f"{one.when}, {way}".removeprefix(", "), wanted(one)): None for one, *others in zip(some, *before) if refused(one) and not any(map(refused, others))}
    needs |= {(f"{its.when}: {its.less}", found(*its[:3])): None for its in dict.fromkeys(STANDS[name] for one in fast for name, _ in one.by_files if name in STANDS)
              if its.when and not any(line.function == its.function for _, line in needs)}
    if first := READ.get(tool):
        needs = {("", found("aurora_mcp.py", first, "desk.frame")): None}
    beside = {}
    for name, line in (pair for one in every for pair in one.beside):
        beside[name] = beside.get(name) or line
    group = (PART if any(not one.why for one in every) else TOOLSET) if needs else ELSE if {*beside} - {DRAWS, STARTED} else ALONE
    works = [not one.why for one in closed]
    return Row(tool, library, group, tuple((when, line, *told(tool, line, when)) for when, line in needs),
               tuple(dict.fromkeys(name for one in (*fast, *usual, *plain) for name, _ in one.by_files if name not in BOOKS)), tuple(beside.items()),
               "it opens one" if tool == "open_module" else "no" if all(works) else "for a part of it" if any(works) else "yes",
               tuple(dict.fromkeys(line for one in fast if not one.why for line in one.windows)), f"read, not measured: {first} comes first" if first else "")


def all_tools():
    """{tool: its library, or "engine"}"""
    import aurora_mcp
    import shelf
    mine = {one.do.__name__: name for name, library in shelf.SHELF.items() for one in library.tools}
    return {tool: mine.get(tool, "engine") for tool in sorted(aurora_mcp.mcp._tool_manager._tools)}


def rows_of(tried):
    """[Row] of each tool that was called"""
    by_tool = defaultdict(lambda: {way: [] for way in WAYS})
    for way, some in tried.items():
        for one in some:
            by_tool[one.tool][way].append(one)
    return [row_of(tool, library, by_tool[tool]) for tool, library in all_tools().items() if tool in by_tool]


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(row) + " |" for row in rows)] if rows else ["None."]


def page(rows, wrong):
    """The lines between BEGINS and ENDS"""
    import editors
    of = {group: [row for row in rows if row.group == group] for group in GROUPS}
    names = lambda some: ", ".join(row.tool for row in some)
    without = " and ".join(one.title for one in editors.EDITORS if not one.windows)
    beside = lambda row: "; ".join([f"{name}, {line}" for name, line in row.beside] + [f"asks for a window and goes on without one: {line}" for line in row.passed])
    out = [f"**{len(rows)} tools.** On a computer without any toolset, with a module that is open in {without}:", ""]
    out += table(("", "Tools", ""), [[ALONE, str(len(of[ALONE])), "all that they do"], [PART, str(len(of[PART])), names(of[PART])],
                                     [TOOLSET, str(len(of[TOOLSET])), "they are hands and eyes for its windows, and nothing else. Each of them is refused, and says what does its work instead"], [ELSE, str(len(of[ELSE])), names(of[ELSE])]])
    out += ["", f"{sum(row.opened in ('no', 'for a part of it') for row in rows)} of them do all or a part of their work with no module open.", "", *proof(wrong)]
    some = [[row.tool if not n else "", row.library if not n else "", situation(when), str(line), does, could] for row in of[PART] for n, (when, line, does, could) in enumerate(row.needs)]
    out += ["", f"## {PART}", "", "All else that they do works. A row without a name belongs to the tool above it.", "",
            *table(("Tool", "From", "What isn't done", "The line that wants a window", "What is done there", "Could files do it?"), some)]
    some = [[row.tool, row.library, f"{line} ({row.read})" if row.read else str(line or "no line of it"), does, could] for row in of[TOOLSET] for _, line, does, could in row.needs[:1]]
    out += ["", f"## {TOOLSET}", "", "The last column is what the tool itself answers there.", "",
            *table(("Tool", "From", "The line that wants a window", "What is done there", "What does its work in the files"), some)]
    out += ["", f"## {ELSE}", "", *table(("Tool", "From", "What it needs, and the line that asks it", "Needs an open module"), [[row.tool, row.library, beside(row), row.opened] for row in of[ELSE]])]
    some = [[row.tool, row.library, row.opened, ", ".join(f"`{name}`" for name in row.stands), beside(row)] for row in of[ALONE]]
    out += ["", f"## {ALONE}", "", "The names in the fourth column stand in the next table.", "",
            *table(("Tool", "From", "Needs an open module", "What the editor for files does for it", "Another program that it can use"), some)]
    out += ["", "## Windows that nobody comes to", "", "The code has a way to these, too. None of the calls came to them, so the last column is read and not measured.", "",
            *table(("The line that wants a window", "When"), [[str(found("jobs.py", *those)), why] for *those, why in BEHIND])]
    used = Counter(name for row in rows for name in row.stands)
    some = [[f"`{name}`", stand.does, str(found(*stand[:3])), stand.less, str(used[name])] for name, stand in STANDS.items() if used[name]]
    out += ["", "## What the editor for files does in the toolset's place", "", *table(("In `byfiles.py`", "What is done", "The toolset's own way", "What is less than there", "Tools"), some)]
    some = [[library, str(line)] for library, lines in beyond().items() for line in lines]
    return [*out, "", "## Other programs, and the internet", "", "All lines that start a program or ask the internet. They are read and not measured: in a made-up game no program is started, and nobody goes "
            "online. The internet is only asked after the user's yes.", "", *table(("From", "The line"), some)]


def proof(wrong):
    """What checkup.py says about the modules that came out of all this"""
    some = []
    for way in OPEN:
        kinds = Counter(kind for faults in wrong[way].values() for kind in {plainly(fault) for fault in faults})
        some.append([way, str(len(wrong[way])), "; ".join(f"{kind} ({many})" for kind, many in kinds.most_common()) or "nothing"])
    return ["**Are the modules whole that come out of it?** `checkup.py` looks at each of them from outside. What was wrong in the made-up game before the first call doesn't count.", "",
            *table(("Made", "Modules", "What is wrong with them, and with how many"), some)]


def plainly(fault):
    """A fault without the names and numbers of this one module"""
    for one, instead in ((r"[\w-]+(?=\.(?:are|git|gic|dlg|ut[a-z]|ifo|itp|fac|jrl|nss|ncs)\b)", "NAME"), (r"\b\d+\b", "N"), (r"\b(?:Creature |Door |Encounter |Placeable |Sound|Store|Trigger|Waypoint)List", "a list"),
                         (r"(?<=counts ).+(?= among)", "some"), (r"(?<=only a name: ).+", "somebody"), (r"(?<=these have in )\w+", "an area"), (r"\|", r"\\|")):
        fault = re.sub(one, instead, fault)
    return fault


def situation(when):
    return when or "whatever it is called with"


def without_numbers(text):
    """A row without the numbers of lines, which are others after each change"""
    return re.sub(r"(?<=\.py):\d+", "", text)


def written():
    """The lines that the script has written into the page"""
    return PAGE.read_text("utf-8").partition(BEGINS)[2].partition(ENDS)[0].strip().splitlines()


NAMED = re.compile(r"`([\w/]+\.py):\d+` `([\w.]+): ([^`]+)`")  # how a Line stands in the page


def named_in(text):
    """[(file, function, words)] of the lines of code that it names"""
    return sorted({(file, function, words.replace("\\|", "|").removesuffix(" ...")) for file, function, words in NAMED.findall(text)})


def numbered(text):
    """What a person has written, with each line of code where it is now"""
    return NAMED.sub(lambda hit: str(found(hit[1], hit[2], hit[3].replace("\\|", "|").removesuffix(" ...")) or hit[0]), text)


def on_page():
    """[(group, [cells])] of the four tables, one for each of their rows. A cell without a name belongs to the tool above it"""
    out, group = [], ""
    for line in written():
        if line.startswith("## "):
            group = line[3:]
        elif group in GROUPS and line.startswith("|") and not line.startswith(("| Tool ", "|---")):
            out.append((group, [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]))
    return out


def others(tried):
    """What these calls show otherwise than the page, in fast mode -> [lines]. The numbers of lines don't count. The tests ask that of the calls that take no time"""
    page, tool, out = {}, "", []
    for group, cells in on_page():
        tool = cells[0] or tool
        wants = (cells[2], without_numbers(cells[3])) if group == PART else ("", without_numbers(cells[2]).split(" (read")[0]) if group == TOOLSET else ("", "")
        page.setdefault(tool, (group, set()))[1].add(wants)
    for one in tried:
        group, wants = page.get(one.tool, ("nowhere", set()))
        line = one.line if one.why == LIES else one.windows[-1] if one.why and one.windows and one.tool not in READ else None
        if line and (f"{situation(one.when)}{THOUGH * (one.why == LIES)}" if group == PART else "", without_numbers(str(line))) not in wants:
            out.append(f"{one.tool} ({situation(one.when)}) wants a window: {line}. On the page it is under {group}, without that line")
        if not one.why and (group == TOOLSET or situation(one.when) in {when.removesuffix(THOUGH) for when, _ in wants}):
            out.append(f"{one.tool} ({situation(one.when)}) needs no window, and on the page it does")
    return out


def main(given):
    import shelf
    if not shelf.SHELF:
        import aurora_mcp  # noqa: F401  (it opens the shelf)
    write, names = given[:1] == ["write"], [name for name in given if name != "write"]
    tried, wrong = measured(names, print)
    rows, say = rows_of(tried), lambda title, some: print("\n".join([f"\n{title}:", *(f"  {line}" for line in some or ["none"])]))
    if names:
        for way in WAYS:
            for one in tried[way]:
                print(f"\n{one.tool} [{one.when}] {way}, {one.seconds:.1f} s: {one.why[:300] or 'done'}" + "".join(f"\n    {what} {some}" for what, some in (("ended at", one.line), ("FAULT", one.fault)) if some)
                      + "".join(f"\n    asks for a window: {line}" for line in one.windows) + "".join(f"\n    by files: {name} for {line}" for name, line in one.by_files if name not in BOOKS)
                      + "".join(f"\n    beside: {name}, {line}" for name, line in one.beside))
    else:
        say("Not called at all", sorted({*all_tools()} - {row.tool for row in rows}))
        say("Refused by the editor for files, though no line of them wants a window", sorted({f"{one.tool} [{one.when}]" for one in tried[FAST] if one.windows == (None,)}))
        say("What the tools do wrong, wherever they run", sorted({f"{one.tool} [{one.when}] {way}: {one.fault}" for way in WAYS for one in tried[way] if one.fault}))
        say("Refused for another reason than a window", sorted({f"{one.tool} [{one.when}] {way}: {one.why[:160]}" for way in OPEN for one in tried[way] if one.why and not one.windows and one.why != LIES}))
    say("What is wrong with the modules that came out of it", [f"{way}, {module}: {fault}" for way in WAYS for module, faults in wrong[way].items() for fault in faults])
    if names:
        return 0
    lines, before = page(rows, wrong), {without_numbers(line) for line in written()}
    say("New on the page", [line for line in lines if without_numbers(line) not in before])
    say("Not any more", sorted(before - {without_numbers(line) for line in lines}))
    if write:
        text = PAGE.read_text("utf-8")
        PAGE.write_text(f"{text.partition(BEGINS)[0]}{BEGINS}\n" + "\n".join(lines) + f"\n{ENDS}{numbered(text.partition(ENDS)[2])}", "utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.path[:0] = [str(HOME)]
    sys.exit(main(sys.argv[1:]))
