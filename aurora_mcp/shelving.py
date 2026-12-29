"""For people and agents who make a library: a new one that works at once, and a check that says in plain words what a library still lacks.
    runtime\\python.exe aurora_mcp\\shelf.py new lanterns        makes aurora_mcp/libraries/lanterns with a tool, its code, a guide and a test. It never writes over anything
    runtime\\python.exe aurora_mcp\\shelf.py check [lanterns]    without a name: the engine and all of them
The tests use the same check (test_layers.py). Engine."""
import ast
import builtins
import collections
import contextlib
import functools
import hashlib
import inspect
import json
import os
import re
import symtable
import time
import types
import typing
from pathlib import Path
from typing import NamedTuple

import allowed
import shelf
import turns

HOME = Path(__file__).resolve().parent
NAME = re.compile(r"[a-z]\w{0,29}", re.A)
WIKI = re.compile(r"\A<!-- wiki: [^|]+\|[^|]+\|[^|]+\|[^|]+(\|[^|]+)?-->\r?\n# ")
SHORT, LONG = 800, 6000  # characters of a tool's description: what is read again in every talk, and all of it
LARGE = 1_000_000        # bytes of a file
# What a game or a hak is made of. Ours may be among it, but then somebody has to say so
PARTS = {".mdl", ".wok", ".pwk", ".dwk", ".tga", ".dds", ".plt", ".txi", ".mtr", ".wav", ".bmu", ".mp3", ".ogg", ".2da", ".set", ".itp", ".ssf", ".tlk", ".ncs", ".hak", ".erf", ".mod", ".bif", ".key",
         ".are", ".git", ".gic", ".utc", ".uti", ".utp", ".utd", ".ute", ".utm", ".uts", ".utt", ".utw", ".dlg", ".jrl", ".fac", ".glb", ".blend", ".zip", ".7z", ".exe", ".dll"}
PRIVATE = re.compile(r"[a-z]:[\\/]+users[\\/]+(?!name\b|you\b|user\b|public\b|somebody\b)\w+|/home/(?!name\b|you\b|user\b)\w+/|\b[\w.+-]{2,}@(?!example\.)[\w-]+\.(?:com|net|org|de|fr|uk|io)\b", re.I)
# Nobody who says one of these needs a library for something special
PLAIN = ("open my module", "make a new area", "yes", "thank you, that looks good", "what can you do?", "save it", "please make it larger and a bit darker", "go on", "undo the last step", "where is the file?")
# The files that work in the windows of the Aurora toolset, and the actions of a hand there. A library that uses them does nothing in any other editor, see editors.py
WINDOWS = {"background", "capture", "delphi", "driver", "file_window", "forms", "labels", "pointer", "shield", "tables", "toolset", "toolset_window"}
HANDS = {"button", "cell", "choose", "click", "color", "drag", "field", "file", "key", "menu", "popup", "scroll", "tab", "type", "wear"}
OUTSIDE = {"urllib.request": "online.fetch", "http.client": "online.fetch", "requests": "online.fetch", "httpx": "online.fetch", "socket": "online.fetch"}


class Read(NamedTuple):
    """What a source shows to all who ask"""
    imports: tuple  # the names of the modules, whole: urllib.request
    hands: tuple    # what of an editor it takes: .desk, .desktop, .act("click"), .do("button")
    twice: tuple    # the names that are given twice


@functools.lru_cache(None)
def read(source):
    """Each source is read once, and in one go: there are more than a thousand, and four rules ask each of them -> Read"""
    imports, hands, double, stores = [], set(), set(), {}
    todo = collections.deque([(ast.parse(source), ())])
    while todo:
        node, classes = todo.popleft()  # classes: those that it stands in
        kind = type(node)
        if kind is ast.Import:
            imports += [one.name for one in node.names]
        elif kind is ast.ImportFrom:
            imports += [node.module] if node.module and not node.level else []
        elif kind is ast.Attribute:
            if node.attr in ("desk", "desktop"):
                hands.add(f".{node.attr}")
            if classes and type(node.ctx) is ast.Store and type(node.value) is ast.Name and node.value.id == "self":
                for one in classes:
                    stores[one].add(node.attr)
        elif kind is ast.Call:
            if type(node.func) is ast.Attribute and node.func.attr in ("act", "do") and node.args and getattr(node.args[0], "value", None) in HANDS:
                hands.add(f".{node.func.attr}(\"{node.args[0].value}\")")
        elif kind is ast.ClassDef or kind is ast.Module:
            names, methods = given_in(node)
            double |= {name for name in names if names.count(name) > 1}
            if methods:
                classes = (*classes, frozenset(methods))
                stores.setdefault(classes[-1], set())
        for name in node._fields:
            value = getattr(node, name, None)
            if type(value) is list:
                todo += [(one, classes) for one in value if isinstance(one, ast.AST)]
            elif name != "ctx" and isinstance(value, ast.AST):
                todo.append((value, classes))
    return Read(tuple(imports), tuple(sorted(hands)), tuple(sorted(double.union(*(methods & its for methods, its in stores.items())))))


def given_in(scope):
    """The names that the lines of a file or of a class give -> ([all], {the methods of a class})"""
    names, methods = [], set()
    for node in scope.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not any(isinstance(one, ast.Attribute) and one.attr in ("setter", "getter", "deleter") for one in node.decorator_list):  # they belong to a property
                names.append(node.name)
                methods |= {node.name} if isinstance(scope, ast.ClassDef) and not node.decorator_list else set()
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id not in {one.id for one in ast.walk(node.value) if isinstance(one, ast.Name)}:  # not X = more(X)
            names.append(node.targets[0].id)
    return names, methods


def imported(source, whole=False):
    """The names of all modules that a source imports, also those inside of functions. whole: urllib.request, not only urllib"""
    return [name if whole else name.split(".")[0] for name in read(source).imports]


def by_hand(source):
    """What a source does in the windows of an editor: [the files it takes for that, .desk, .desktop, .act("click"), .do("button")]"""
    return sorted({*imported(source)} & WINDOWS | {*read(source).hands})


def brought(source):
    """The same as a set, and an empty one if it can't be read: that is a fault of its own, which slips tells"""
    try:
        return frozenset(imported(source))
    except (SyntaxError, ValueError):
        return frozenset()


def brings(home=HOME):
    """{the name of each file of the engine: what it imports}. Every library asks for that, so whoever checks them all hands it over"""
    return {path.name: brought(text_of(path)) for path in sorted(home.glob("*.py")) if not path.stem.startswith("test_")}


def unknown(source):
    """The names that a source uses and nothing gives it, such as those of a file that it forgot to import"""
    top = symtable.symtable(source, "x", "exec")
    given, used = {*dir(builtins), "__file__", "__name__"}, set()

    def look(table):
        for one in table.get_symbols():
            if one.is_global() and not one.is_local() or table is top:
                if one.is_assigned() or one.is_imported() or one.is_namespace():
                    given.add(one.get_name())
                if one.is_referenced():
                    used.add(one.get_name())
        for inner in table.get_children():
            look(inner)
    look(top)
    return sorted(used - given)


def twice(source):
    """The names that are given twice, at the top of a file or in one class: the second one replaces the first without a word, for everybody who uses it.
    self.NAME = ... replaces a method, too, as soon as that line has run"""
    return [*read(source).twice]


def slips(name, source):
    """What is wrong with a file of code, whosever it is"""
    lost, same = unknown(source), twice(source)
    return [*([f"{name} uses {', '.join(lost)}, and nothing gives it that name: is an import missing?"] if lost else ()),
            *([f"{name} gives the name {', '.join(same)} twice, and only the last one counts: call one of them differently"] if same else ())]


# ---- what a library still lacks ----------------------------------------------------
def files_in(folder):
    return [path for path in sorted(folder.rglob("*")) if path.is_file() and "__pycache__" not in path.parts]


def text_of(path):
    return path.read_text("utf-8-sig", errors="replace")


def private(path, folder):
    found = PRIVATE.search(text_of(path)) if path.suffix.lower() not in PARTS else None
    return [f"{path.relative_to(folder).as_posix()} holds something private, {found[0]!r}: take it out"] if found else []


def in_its_files(folder):
    """What the files themselves show, also if the library can't be opened"""
    out, all_ = [], [path for path in files_in(folder) if path.parent != folder / "study"]  # its page in the wiki is for unexplained: whoever changes that starts none of the tests that call this
    notes = "\n".join(text_of(path).lower() for path in all_ if path.stem.lower() in ("license", "licence", "sources"))
    if not (folder / "library.py").is_file():
        return [f"library.py is missing. Is it a new library? shelf.py new {folder.name} makes one with everything in it"]
    if not NAME.fullmatch(folder.name):
        out.append("its folder needs a simple name: small letters, digits and _, a letter first")
    if not list(folder.glob("test_*.py")):
        out.append(f"it has no tests: test_{folder.name}.py is missing")
    for path in all_:
        name = path.relative_to(folder).as_posix()
        if path.suffix.lower() in PARTS and path.name.lower() not in notes:
            out.append(f"{name} looks like a part of a game or a program. Only what you made or may pass on belongs here: then name the file in a LICENSE.txt beside library.py, with who made it and its license")
        if path.stat().st_size > LARGE:
            out.append(f"{name} has {path.stat().st_size / 1e6:.1f} MB: everybody would have to load it. Make it while it runs, or let the user load it")
        out += private(path, folder)
        if path.suffix != ".py":
            continue
        try:
            source = path.read_text("utf-8")
            out += slips(name, source)
            brings = {*imported(source, whole=True)}
        except (SyntaxError, UnicodeDecodeError) as err:
            out.append(f"{name} can't be read: {err}")
            continue
        if not path.name.startswith("test_") and (past := sorted(brings & {*OUTSIDE})):
            out.append(f"{name} goes online by itself with {', '.join(past)}. {OUTSIDE[past[0]]} does it, and asks the user first: see Net in docs/ENGINE.md")
        if not path.name.startswith("test_") and (hands := by_hand(source)):
            out.append(f"{name} works in the windows of one editor with {', '.join(hands)}, and in another one it would do nothing. bench.jobs() does it in each of them: see Editors in docs/ENGINE.md")
    for path in sorted((folder / "guides").glob("*.md")):
        if not WIKI.match(text_of(path)):
            out.append(f"guides/{path.name} has to begin with its line for the wiki, and then a title: <!-- wiki: icon | title | one line about it | part of the wiki -->")
    return out


def catches_all(pattern):
    """Whether these words are said in nearly every talk, so that they choose nothing"""
    found = re.compile(pattern, re.I)
    return bool(found.search("")) or sum(bool(found.search(one)) for one in PLAIN) > 2


def in_its_sheet(library):
    """What it says about itself, once it is open"""
    out = [] if library.what.strip() else ["it doesn't say in one line what it is for: the third argument of Library"]
    if [one for one in library.tools if not one.always] and library.words == "(?!)":
        out.append('it has tools and no words, so a local model never gets them in front: words=r"\\blanterns?\\b"')
    for what, pattern in (("words", library.words), *((f"the part {part[0]!r}", part[1]) for part in library.parts)):
        if catches_all(pattern):
            out.append(f"{what} fits nearly everything that a user says: {pattern!r}. Name only what is special about it")
    if "editors.EDITORS" not in library.hung and (asks := [path.name for path in files_in(library.folder) if path.suffix == ".py" and not path.name.startswith("test_") and "editors" in brought(text_of(path))]):
        out.append(f"{asks[0]} asks who has the module open, and brings no editor itself. What it does has to work in each of them: see Editors in docs/ENGINE.md")
    own = {one.do.__name__ for one in library.tools}
    for what, _, how, *_ in library.parts:
        if own and not any(name in how for name in own):
            out.append(f"the part {what!r} doesn't say with which of its tools: {how!r}")
    if library.alive and len(library.alive) != 2:
        out.append('alive has two texts: ["a quest", "make_quest, one sentence"]')
    if not isinstance(library.traps, dict) or not all(isinstance(text, str) and 0 < len(text) <= 300 for text in library.traps.values()):
        out.append('traps has a short text for each tool: {"make_lantern": "It needs a wall: next_to a door is best"}, 300 characters at most')
    for one in library.tries:
        if not (isinstance(one, tuple) and len(one) == 2 and str(one[0]).strip() and isinstance(one[1], dict) and one[1] and all(callable(check) for check in one[1].values())):
            out.append(f'tries has wishes with their checks: ("a wish in plain words", {{"a lantern": lambda old, new: bool(new.what(".*lantern"))}}), not {one!r}')
    for one in library.tools:
        name, about, takes = one.do.__name__, inspect.getdoc(one.do) or "", {*inspect.signature(one.do).parameters}
        first = about.split("\n\n")[0]
        if not about:
            out.append(f"{name} says nothing about itself: the first text in it is what an agent reads")
        if len(first) > SHORT or len(about) > LONG:
            out.append(f"the text of {name} is too long: {len(first)} characters are read again in every talk, and {SHORT} are the most. What comes after an empty line is only read when an agent asks for it")
        if lost := sorted({*re.findall(r"\{(\w+)", one.doing), *one.less} - takes):
            out.append(f"{name} has no argument {', '.join(lost)}, which its doing or less names")
        if one.means and not one.sees:
            out.append(f"{name} says with means what preview shall show, and has no sees that does it")
        if one.asks and one.asks[0] not in library.online:
            out.append(f"{name} asks for {one.asks[0]!r}, which isn't in online")
    return out


def hints(name):
    """What would be good to have, and is no fault"""
    library = shelf.SHELF.get(name)
    lost = [one for one in library.ahead_of if one not in shelf.SHELF and one not in shelf.BROKEN] if library else []
    return [*([f"ahead_of names {' and '.join(lost)}, and there is no such library here"] if lost else []), *(['no wish shows yet that a local model can use it: tries=[("a wish in plain words", {"what must be right then": check})] in its library.py, see docs/ENGINE.md'] if library and not library.tries else [])]


def around(library, home=HOME, engine=None):
    """What others do with it, and it with others. engine: its files, as brings gives them"""
    out, own = [], {path.stem for path in library.folder.glob("*.py") if path.stem != "library"}
    for name, brings_in in (brings(home) if engine is None else engine).items():
        if used := sorted(own & brings_in):
            out.append(f"{name} imports {', '.join(used)} from it. That file belongs to the engine, which works without any library: hang it up in one of the hooks of docs/ENGINE.md, or hand it over as an argument")
    others = {path.stem: one.name for one in shelf.SHELF.values() if one is not library for path in one.folder.glob("*.py") if path.stem != "library"}
    used = {others[name] for path in library.folder.glob("*.py") if not path.stem.startswith("test_") for name in brought(text_of(path)) if name in others}
    if lost := sorted(used - {*library.needs}):
        out.append(f"it uses the library {' and '.join(lost)}: say needs=({', '.join(map(repr, lost))},) in library.py, so that it is opened first")
    if idle := sorted({*library.needs} - used):
        out.append(f"it says that it needs {' and '.join(idle)}, and imports nothing of it")
    return out


def unseen(name):
    """What of it no kept result shows yet"""
    import kept  # it opens the whole server's shelf: only who asks for this waits for that
    return kept.lacks(name)


def unexplained(name, home=HOME):
    """What its page in the wiki lacks: people read there what one can do with it, and agents study it. The tests of the docs ask the same, so the check of a library leaves it to who calls it by hand"""
    import study
    library = shelf.SHELF.get(name)
    if not library or not study.files(home):
        return []
    pages = [path for path in map(Path.resolve, study.files(home)) if library.folder in path.parents]  # Windows has a short name for a long folder, too: RUNNER~1 is runneradmin
    own = {*(one.do.__name__ for one in library.tools), *library.guides, *(path.name for path in pages)}
    return [said for path in pages for said in private(path, library.folder)] + [one for one in study.wrong(home) if one.split(" ")[0] in own or f"libraries/{name}/" in one.split(" ")[0]]


def sample(name, kind, words):
    """Something of that kind to call a tool with, as somebody would who says these words"""
    origin, inner = typing.get_origin(kind), typing.get_args(kind)
    if name in ("area", "to_area"):
        return "Castle Hall"
    if origin in (typing.Union, types.UnionType):
        return sample(name, inner[0], words)
    if origin is typing.Literal:
        return inner[0]
    if list in (origin, kind):
        return [sample(name, inner[0], words)] if inner else [words]
    if dict in (origin, kind):
        return {"what": words}
    return {bool: False, int: 1, float: 1.0}.get(kind, [1] * len(inner) if origin is tuple else words)


def too_early(tools):
    """Each of these functions is called as a tool before anything is there, on paper and in a made-up game: without a module, in an area that isn't made yet, and with what is the work of others. It does
    it, says what comes first, or says what it doesn't understand, but it never just falls over -> [what is wrong]"""
    import aurora_mcp  # the whole server: only who asks for this waits for that
    import paper
    import test_smallgame
    game, out = test_smallgame.with_castles(), []  # so that "Castle Hall" says what kind of place it is
    for fn in tools:
        name, takes = fn.__name__, inspect.signature(fn, eval_str=True).parameters
        for how, words in (("while no module is open", "an old king in a castle hall"), ("before its area is there", "an old king in a castle hall"), ("with the name of an area", "Castle Hall")):
            with paper.opened(game, looks_first=True) as module:
                if how == "while no module is open":
                    aurora_mcp.session = None
                try:
                    module.call(name, **{one: sample(one, more.annotation, words) for one, more in takes.items() if more.default is more.empty or one == "area"})
                except Exception as err:
                    why, said = err.__cause__ or err, " ".join(str(err).split())
                    if isinstance(why, KeyError) or not isinstance(why, (ValueError, RuntimeError, aurora_mcp.ToolError, allowed.NotAllowed)):
                        out.append(f"{name} just falls over when it is called {how}: {said[:200]}. Say what comes first, or let the engine do it: bench.first(\"new_area\", ...)")
                    elif how == "before its area is there" and "Castle Hall" in said and "new_area" not in said:
                        out.append(f"{name} says that the area isn't there, and not what comes first: {said[:200]}. whereto.no_area has the words for it")
    return list(dict.fromkeys(out))


def why_closed(name):
    """Why a library can't be opened. If a name is taken, the other one may be the one that is new, so that is named, too"""
    why = shelf.BROKEN.get(name, "nobody knows why")
    taken = [tuple(one.split(" ", 1)) for one in why.partition("these are there already: ")[2].split(", ") if one]
    if not taken:
        return f"it can't be opened: {why}"
    owner = {one: f"the library {library.name}" for library in shelf.SHELF.values() for one in shelf.names_of(library)}
    return f"it takes names that are there already: {', '.join(f'{kind} {one} of {owner.get((kind, one), "the engine")}' for kind, one in taken)}. Each name is there only once: call the new one differently"


def check(name, folder=shelf.FOLDER, home=HOME, engine=None):
    """[what is wrong with this library, in plain words], or []"""
    here = Path(folder) / name
    if not here.is_dir():
        return [f"there is no folder {name} in {Path(folder).name}"]
    out = in_its_files(here)
    if (here / "library.py").is_file():
        shelf.load(Path(folder))
        if name in shelf.SHELF:
            out += in_its_sheet(shelf.SHELF[name]) + around(shelf.SHELF[name], home, engine) + (unseen(name) + too_early([one.do for one in shelf.SHELF[name].tools]) if Path(folder) == shelf.FOLDER else [])
        else:
            out.append(why_closed(name))
    return out


def engine(home=HOME):
    """[what is wrong with the files of the engine, in plain words], or []. That one of them imports a library is told by the library, see around"""
    out = []
    for path in sorted(home.glob("*.py")):
        if not path.stem.startswith("test_"):
            try:
                out += slips(path.name, path.read_text("utf-8"))
            except (SyntaxError, UnicodeDecodeError) as err:
                out.append(f"{path.name} can't be read: {err}")
    return out


def every(folder=shelf.FOLDER, home=HOME):
    """{the name of each library, and "" for the engine: what is wrong with it}. This is the whole rule"""
    files = brings(home)
    return {"": engine(home), **{path.name: check(path.name, folder, home, files) for path in sorted(folder.iterdir()) if path.is_dir() and any(files_in(path))}}



HANDED = "AURORA_RULE"  # the folder of a full check, in which one program leaves its answer for the next, see run_all in harness.py


def once():
    """every() for those who ask it of our own shelf in a full check: the first works it out, and whoever asks meanwhile or later in that check gets the same answer. It takes a minute and a half, and two asked.
    An answer counts only for the files it was made from. Outside of a full check this is every()"""
    if not (there := os.environ.get(HANDED)):
        return every()
    note, made_from = Path(there, "rule.json"), as_they_are()
    with Path(there, "rule.lock").open("a+b") as file:  # it is free again when this program ends, however it ends
        while True:
            try:
                turns.lock(file)
                break
            except OSError:
                time.sleep(0.2)
        with contextlib.suppress(OSError, ValueError, KeyError):
            said = json.loads(note.read_text("utf-8"))
            if said["made from"] == made_from:
                return said["wrong"]
        wrong = every()
        note.write_text(json.dumps({"made from": made_from, "wrong": wrong}), "utf-8")
        return wrong


def as_they_are():
    """One word for all files that the rule looks at, as they lie there now"""
    those = [*sorted(HOME.glob("*.py")), *files_in(shelf.FOLDER)]
    return hashlib.sha256(repr([(path.relative_to(HOME).as_posix(), (now := path.stat()).st_size, now.st_mtime_ns) for path in those]).encode()).hexdigest()


# ---- a new one ---------------------------------------------------------------------
LIBRARY = '''"""{Title}: what this library brings along"""
import {name}
from shelf import Library

here = Library(__file__, "1.0", "{title} from a sentence", words=r"\\b{pattern}\\b", parts=[["{title}", r"\\b{pattern}\\b", "make_{name}, one sentence for each"]],
               tries=[("a large red {title}", {{"something new stands there": lambda old, new: len(new.things) > len(old.things)}})])


@here.tool()
def make_{name}(what: str) -> str:
    """Say in one or two sentences what this makes, with an example in the user's own words: "a large red one". An agent reads this text in every talk, so keep it short.

    What comes after an empty line is read only by an agent that asks for it: everything else about the tool."""
    return {name}.made(what)
'''
CODE = '''"""{Title} from words. The tables hold what it knows: something new is one more line in them. It uses the engine and is never imported by it."""
import re

COLORS = {{"red": "#a03028", "blue": "#3050a0", "green": "#3a7a3a"}}
SIZES = {{"small": 0.7, "large": 1.5}}


def understood(what):
    """What a sentence says -> {{"color": .., "size": .., "rest": the words that nothing here knows}}"""
    words = re.findall(r"[a-z]+", what.lower())
    known = lambda table: next((word for word in words if word in table), "")
    color, size = known(COLORS), known(SIZES)
    return {{"color": color, "size": SIZES.get(size, 1.0), "rest": [word for word in words if word not in (color, size, "a", "an", "the", "one")]}}


def made(what):
    """Here the work begins. bench (from shelf import bench) lends what the server has: bench.jobs() places, bench.brought_in() writes into a hak, bench.put() finds a place. See docs/ENGINE.md"""
    if not what.strip():
        raise ValueError("Say what it shall be, such as 'a large red one'")
    said = understood(what)
    return f"Understood: {{said['color'] or 'no color'}}, {{said['size']:g}} times as large" + (f". Not known: {{', '.join(said['rest'])}}" if said["rest"] else "") + ". Nothing is made yet."
'''
GUIDE = '''<!-- wiki: 📘 | {Title} | {Title} from a sentence | The world -->
# {Title}
`make_{name}(what="a large red one")`: what it makes, and what one can say.

- What to do first, and what comes after it.
- What often goes wrong, and how one sees it.
'''
STUDY = '''<!-- study: feature | 📘 | {Title} | {Title} from a sentence | {name}, make_{name} | -->
# {Title}

What somebody who builds a module gets from it, in one or two sentences. Below them the best picture that you have of it.

## Say it like this

> *"a large red {title}"*

What one can say, and what comes of it: a short table with the words that it knows.

## Step by step

1. What to say first.
2. What is shown then, before anything is made: a picture of the preview.
3. What is there after the yes, and where one finds it.

## When it goes wrong

- **What one sees.** Why that is so, and what helps.

## For agents

- `make_{name}(what="a large red one")`: when to call it, and what to do before and after it.
- What a small local model gets wrong here at first, and how it is said so that it doesn't.
'''
TEST = '''"""Tests of the library {name}"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import {name}  # noqa: E402
import shelving  # noqa: E402
import trips  # noqa: E402


class {Class}(unittest.TestCase):
    def test_a_sentence_is_understood(self):
        self.assertEqual({name}.understood("a large red one"), {{"color": "red", "size": 1.5, "rest": []}})
        self.assertIn("Not known: purple", {name}.made("purple"))
        with self.assertRaises(ValueError):
            {name}.made(" ")

    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("{name}"), [])

    def test_fast_mode_makes_no_trip_too_many(self):
        """Counted with the kept results of this library, once docs/SPEED.md has them: trips.py write"""
        self.assertEqual(trips.too_many("{name}"), [])


if __name__ == "__main__":
    unittest.main()
'''


def new(name, folder=shelf.FOLDER, home=HOME):
    """Makes the folder of a library that works at once -> its path"""
    if not NAME.fullmatch(name):
        raise ValueError(f"{name!r} can't be the name of a library: small letters, digits and _, a letter first, such as lanterns")
    there = Path(folder) / name
    if there.exists():
        raise FileExistsError(f"There is a folder {name} already. Nothing was changed.")
    shelf.load(Path(folder))
    taken = {*(("file", path.stem) for path in Path(home).glob("*.py")), *(("guide", path.stem) for path in Path(home).glob("guides/*.md")), *(one for library in shelf.SHELF.values() for one in shelf.names_of(library))}
    server = Path(home) / "aurora_mcp.py"
    taken |= {("tool", one) for one in re.findall(r"(?m)^@tool\n(?:@.*\n)*def (\w+)", server.read_text("utf-8"))} if server.is_file() else set()
    if same := [" ".join(one) for one in (("file", name), ("guide", name), ("tool", f"make_{name}")) if one in taken]:
        raise FileExistsError(f"These names are taken: {', '.join(same)}. Take another one. Nothing was changed.")
    title = name.replace("_", " ").strip()
    words = {"name": name, "title": title, "Title": title.capitalize(), "Class": "".join(part.capitalize() for part in name.split("_")) or "Tests",
             "pattern": title.replace(" ", "[ _]").removesuffix("s") + "s?"}
    for inner in ("guides", "study"):
        (there / inner).mkdir(parents=True)
    for file, text in (("library.py", LIBRARY), (f"{name}.py", CODE), (f"guides/{name}.md", GUIDE), (f"study/{name}.md", STUDY), (f"test_{name}.py", TEST)):
        (there / file).write_text(text.format(**words), "utf-8", newline="\n")
    return there


def main(words):
    if len(words) == 2 and words[0] == "new":
        try:
            there = new(words[1])
        except (ValueError, FileExistsError) as err:
            print(err)
            return 1
        name = there.name
        print(f"""Made {there}
  library.py  what it brings: its tools, the words that call for it, what it asks the user
  {name}.py  its code. More files are fine; each needs a name that nobody has yet
  guides/{name}.md  what an agent reads before it uses it
  study/{name}.md  its page in the wiki, for people and for agents: a draft with the parts that belong on it. It lacks pictures, and your words
  test_{name}.py  its tests:  runtime\\python.exe {there.relative_to(HOME.parent).joinpath(f'test_{name}.py')}
Keep what it makes, one result for each of its tools, so that it is noticed when that changes later:
  runtime\\python.exe aurora_mcp\\kept.py new {name}/first "a {name.replace('_', ' ').removesuffix('s')} from a sentence" 'make_{name}(what="a large red one")'
and count what it costs in the toolset, in the usual way and in fast mode:  runtime\\python.exe aurora_mcp\\trips.py write
It works already: the server finds it by itself. What it may use of the engine, and all hooks: docs/ENGINE.md
When you are done:    runtime\\python.exe aurora_mcp\\shelf.py check {name}""")
        return 0
    if len(words) in (1, 2) and words[0] == "check":
        found = {words[1]: check(words[1])} if words[1:] else every()
        found = {name: wrong + unexplained(name) for name, wrong in found.items()}
        for name, wrong in found.items():
            print(f"{name or 'The engine'}: " + ("nothing is missing" if not wrong else "".join(f"\n  - {one}" for one in wrong)) + "".join(f"\n  (Good to have: {one})" for one in hints(name)))
        return 1 if any(found.values()) else 0
    print(__doc__)
    return 2
