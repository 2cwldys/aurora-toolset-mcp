"""Results that are kept: what a wish became once, as a short text that a person can read (digests.py). Before each push they are made anew, and what is different now is told in words, such as
"hak my_things > chest.mdl: 412 triangles, was 398; leather 2 is gone". So nothing new breaks something old unseen, and whoever changes a result on purpose says why.

    runtime\\python.exe aurora_mcp\\kept.py check [NAME ...]             makes them anew and compares. NAME: rules/ice_burst, or rules for all of that library, or engine for those of the engine
    runtime\\python.exe aurora_mcp\\kept.py look NAME                    both side by side, with pictures, in one page. It says where that lies, and opens nothing
    runtime\\python.exe aurora_mcp\\kept.py accept NAME ... "why"        from now on the new result is the right one. The reason stands in the file, so git shows it
    runtime\\python.exe aurora_mcp\\kept.py new NAME "what it shows" CALL ... [--world WORLD] [--shown-first] [--user WORDS]

    --without-game, --with-game     only those that need no installed game, or only the others
    --drawn                         only those that keep how their previews look, and a hidden browser draws these. new, accept: that is kept, too
    --part 1/2                      only every second one, beginning with the first: so two can share the work
    --at COMMIT                     check with the code of that commit: since when is it so? Only the code is the old one, the case and what measures are today's
    --thorough                      check: whether each still shows what it says, too. accept: finds that out anew. It takes minutes

A case is a file: aurora_mcp/libraries/LIBRARY/kept/NAME.txt, aurora_mcp/kept/NAME.txt for the engine, aurora_mcp/kept/together/NAME.txt for a wish that takes several libraries:

    # A ball of blue fire as a spell of wizards
    world: test_spellbook.world
    call: make_rule(what="Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage")
    also: shown first, and made after a yes
    user: a ball of blue fire
    shows: rules make_rule
    accepted: after update 76, 2026-12-25, 1a2b3c4d: the first one
    ---
    the digest

world: a function without arguments that makes up a small game (paper.World), in a test file of the library or of the engine: test_smallgame.world has rooms, furniture and people. Or "none" if nothing
of a game is needed. These run everywhere, on GitHub, too. Or "installed" for the real game: those run where it is, and are named as left out elsewhere. call: a tool as a client calls it, one line for each, never the library's own functions. All of it is made at
once. also: with that line it is played a second time, the way of a user who looks first (rehearsal.py): nothing may be made before the yes, and then the very same. user: what the user said, if it is told
beside each call, as the program of a local agent does: then the digest also has what is told of it while all is only shown. drawn: how the first picture of each
preview looks, in numbers with limits (looks.py). A browser has to draw it, which takes ten seconds and more, so only --drawn looks at it. One that is too dark, or shows the back of a wall, is never kept, whatever
the reason. shows is found out, not written:
the tools and hooks of libraries without which the result would be another one. Each thing that a library adds needs a case that shows it (lacks).
All of it happens on paper (paper.py): no toolset runs, and a tool that wants to change any file but those of its module makes the case red. Nothing of the game may stand in a digest but names and
numbers. Engine: it knows no library."""
import argparse
import ast
import base64
import contextlib
import difflib
import functools
import html
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import zlib
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
APART = {"engine": HERE / "kept", "together": HERE / "kept" / "together"}  # the cases that belong to no single library
INSTALLED, NONE = "installed", "none"
MEASURE = ("kept.py", "paper.py", "digests.py", "looks.py")  # what makes and compares a result
SAME = {"true": True, "false": False, "null": None}  # as clients write them
MOST = 24  # differences of one case that are told
SHOWN_FIRST = "shown first, and made after a yes"
BROKE = "broke"  # so begins what is no result, but a fault of the program
NO_BROWSER = "need a browser that draws unseen, and there is none here"
NOT_SO = {"with": "need the installed game", "without": "can do without the game", "drawn": "keep how their previews look. accept NAME \"why\" --drawn does that from now on"}
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Case(NamedTuple):
    name: str        # rules/ice_burst
    path: Path
    words: str       # what it shows, for people
    world: str
    calls: tuple
    also: tuple      # (SHOWN_FIRST,): it is made that way, too, and must be the same
    shows: tuple     # the parts of libraries that it would miss: "rules make_rule", "villages jobs.MORE"
    accepted: tuple  # why its result is the right one, the newest last
    digest: str
    user: str = ""   # what the user said, told beside each call
    drawn: tuple = ()  # how its previews look: "TITLE | the numbers, as looks.told writes them"


class Made(NamedTuple):
    digest: str
    ran: frozenset   # the parts of libraries that ran for it
    pictures: tuple  # (title, picture) of all there is to see, if somebody wants to look
    drawn: dict | None = None  # {title: looks.Seen} of its previews. None: nobody drew them


class Enough(Exception):
    """An answer is another one already, so nobody needs the rest"""


# ---- their files -----------------------------------------------------------------------------
def folder_of(library):
    return APART.get(library) or HERE / "libraries" / library / "kept"


def read(path):
    path = Path(path)
    library = next((name for name, folder in APART.items() if folder == path.parent), path.parent.parent.name)
    head, _, digest = path.read_text("utf-8").partition("\n---\n")
    words, told = [], {"world": [], "call": [], "also": [], "user": [], "drawn": [], "shows": [], "accepted": []}
    for row in head.splitlines():
        if row.startswith("#"):
            words.append(row[1:].strip())
        elif (found := re.match(r"(world|call|also|user|drawn|shows|accepted): *(.+)", row)) and (found[1] != "also" or found[2].strip() == SHOWN_FIRST):
            told[found[1]].append(found[2].strip())
        elif row.strip():
            raise ValueError(f"{path.name}: nobody knows what {row!r} is. Before the line --- stand # words, world:, call:, also: {SHOWN_FIRST}, user:, drawn:, shows: and accepted:")
    if not told["call"] or len(told["world"]) != 1:
        raise ValueError(f"{path.name}: it needs one line world: and at least one line call:")
    return Case(f"{library}/{path.stem}", path, " ".join(words), told["world"][0], tuple(told["call"]), tuple(told["also"][:1]), tuple(one for row in told["shows"] for one in row.split(", ")), tuple(told["accepted"]), digest.strip("\n"), " ".join(told["user"]), tuple(told["drawn"]))


def written(case):
    rows = [f"# {case.words}", f"world: {case.world}", *(f"call: {one}" for one in case.calls), *(f"also: {one}" for one in case.also), *([f"user: {case.user}"] if case.user else []), *(f"drawn: {one}" for one in case.drawn), *([f"shows: {', '.join(case.shows)}"] if case.shows else []), *(f"accepted: {one}" for one in case.accepted), "---", case.digest, ""]
    case.path.parent.mkdir(parents=True, exist_ok=True)
    case.path.write_text("\n".join(rows), "utf-8", newline="\n")


def libraries():
    return [*APART, *sorted(path.parent.name for path in HERE.glob("libraries/*/library.py"))]


def cases(names=()):
    """All of these: rules/ice_burst, or rules for each of that library. Without names every one"""
    every = [read(path) for library in libraries() for path in sorted(folder_of(library).glob("*.txt"))]
    if lost := [name for name in names if not any(name in (case.name, case.name.split("/")[0]) for case in every)]:
        near = difflib.get_close_matches(lost[0], [case.name for case in every], 4, 0.4) or [case.name for case in every]
        raise ValueError(f"No result is kept under {', '.join(lost)}. There are: {', '.join(near[:12])}")
    return [case for case in every if not names or {case.name, case.name.split("/")[0]} & {*names}]


# ---- what libraries add ----------------------------------------------------------------------
class Part(NamedTuple):
    library: str
    hook: list | None  # None: it is a tool
    entry: object
    does: tuple        # its functions


def parts():
    """{"rules make_rule": Part, "villages jobs.MORE": Part, "wishes jobs.LACKS 2": Part} of all libraries on the shelf"""
    import paper
    import shelf
    out = {f"{library.name} {tool.do.__name__}": Part(library.name, None, tool, (tool.do,)) for library in shelf.SHELF.values() for tool in library.tools}
    for library in shelf.SHELF.values():
        for name, entries in library.hung.items():
            hook, some = shelf.HOOKS[name], [(entry, does) for entry in entries if (does := tuple(paper.functions(entry)))]  # a plain word can't run
            for number, (entry, does) in enumerate(some if getattr(hook, "tools", True) else (), 1):  # what only the page asks for is in no answer of a tool
                out[f"{library.name} {name}" + (f" {number}" if number > 1 else "")] = Part(library.name, hook, entry, does)
    return out


def lacks(library, every=None):
    """[in plain words what nobody would notice if it broke]: each tool of a library, and all that it hangs up in the engine, needs a case that shows it, and what draws itself for the preview one that is
    shown first. For the tests, and for shelving.check"""
    every = cases() if every is None else every
    shown, seen = ({one for case in some for one in case.shows} for some in (every, [case for case in every if case.also]))
    how = "Keep the result of a wish that needs it, called as an agent calls it: runtime\\python.exe aurora_mcp\\kept.py new"
    return [f"no kept result shows its {name.split(' ', 1)[1]}{'' if part.hook is None else ' (' + ', '.join(one.__name__ for one in part.does) + ')'}, so nobody would notice when it breaks. {how} {library}/NAME \"what it shows\" 'TOOL(...)'"
            for name, part in parts().items() if part.library == library and name not in shown] + [
        f"no kept result shows its {part.entry.do.__name__} before it is made, though it draws that itself (sees). With the preview on, which is the usual way, nobody would notice when it breaks. {how} ... --shown-first"
        for name, part in parts().items() if part.library == library and part.hook is None and part.entry.sees and name in shown - seen]


@contextlib.contextmanager
def watched(functions):
    """-> a set that gets the code of each of these functions when it runs"""
    ran, look = set(), sys.monitoring
    codes = {one.__code__ for one in functions}
    look.use_tool_id(look.PROFILER_ID, "kept")
    try:
        look.register_callback(look.PROFILER_ID, look.events.PY_START, lambda code, _: ran.add(code))
        for code in codes:
            look.set_local_events(look.PROFILER_ID, code, look.events.PY_START)
        yield ran
    finally:
        for code in codes:
            look.set_local_events(look.PROFILER_ID, code, 0)
        look.register_callback(look.PROFILER_ID, look.events.PY_START, None)
        look.free_tool_id(look.PROFILER_ID)


# ---- making them -----------------------------------------------------------------------------
def meant(call):
    """'new_area(name="Green", width=12)' -> ("new_area", {"name": "Green", "width": 12})"""
    def plain(node):
        if isinstance(node, ast.Name) and node.id in SAME:
            return SAME[node.id]
        if isinstance(node, (ast.List, ast.Tuple)):
            return [plain(one) for one in node.elts]
        if isinstance(node, ast.Dict) and None not in node.keys:
            return {plain(key): plain(value) for key, value in zip(node.keys, node.values)}
        return ast.literal_eval(node)
    try:
        node = ast.parse(call.strip(), mode="eval").body
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.args and all(one.arg for one in node.keywords):
            return node.func.id, {one.arg: plain(one.value) for one in node.keywords}
    except (SyntaxError, ValueError, TypeError):
        pass
    raise ValueError(f"A call looks like make_rule(what=\"Ice Burst: ...\", hak=\"my_things\"), each value with its name in front. This doesn't: {call}")


def file_of_world(library, world):
    """The file with tests that makes up this game: one of the library, or one of the engine, which are for all"""
    if world in (INSTALLED, NONE):
        return None
    name, own = f"{world.rpartition('.')[0]}.py", HERE if library in APART else folder_of(library).parent
    return HERE / name if (HERE / name).is_file() and not (own / name).is_file() else own / name


def world_of(library, world):
    """The made-up game of a case, None for the installed one. Asked anew each time, for some stand in for more than files, such as a local model that knows three answers"""
    import paper
    if world in (INSTALLED, NONE):
        return None if world == INSTALLED else paper.World()
    path, name = file_of_world(library, world), world.rpartition(".")[2]
    if not path.is_file():
        raise ValueError(f"There is no {path.name} beside the folder kept, where {name}() would make up a game")
    module = sys.modules.get(path.stem)
    if not module or Path(getattr(module, "__file__", None) or "").resolve() != path:
        spec = importlib.util.spec_from_file_location(path.stem, path)
        module = sys.modules[path.stem] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return getattr(module, name)()


def tidy(text, home):
    """An answer without the folders of this computer: they are others elsewhere, and nobody's business"""
    for folder, name in ((home, "HOME"), (HOME, "PROJECT"), (os.environ.get("NWN_ROOT"), "GAME")):
        for form in dict.fromkeys((str(folder).replace("\\", "\\\\"), str(folder), str(folder).replace("\\", "/"))) if folder else ():
            text = re.sub(re.escape(form), name, text, flags=re.IGNORECASE)  # Windows doesn't mind, and some of its answers are in small letters
    return re.sub(r"\b(?:HOME|PROJECT|GAME)[\\/][^\s\"'<>|]*", lambda found: re.sub(r"\\+", "/", found[0]), text)


@contextlib.contextmanager
def leaves_nothing():
    """What a made-up game puts into the environment, such as the address of its local model, is gone afterwards. The study pages are left out, wherever it runs: an answer names the page of the wiki that
    tells more, and whoever writes a page would change it"""
    before = dict(os.environ)
    os.environ["AURORA_STUDY"] = "none"
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(before)


@contextlib.contextmanager
def says(server, words):
    """Meanwhile these words of the user come along with each call"""
    if not words:  # nor does an older server need to know of this
        yield
        return
    before, server.told_along = server.told_along, lambda call: (words, "a client")
    try:
        yield
    finally:
        server.told_along = before


@leaves_nothing()
def made(case, look=False, without=None, shown_first=False, until="", draws=False):
    """What it becomes with today's code. look: with pictures. without: the name of a part of a library that isn't there this time. shown_first: all of it is only shown, and then made after a yes.
    until: its digest. As soon as an answer isn't the one that stands there: Enough. draws: a hidden browser draws its previews, if there is one"""
    import allowed
    import aurora_mcp
    import content
    import digests
    import looks
    import paper
    from mcp.server.mcpserver.exceptions import ToolError
    from PIL import Image
    world, out, seen = world_of(case.name.split("/")[0], case.world), [], []
    refusals, faults = (ToolError, ValueError, RuntimeError, OSError), (UnicodeError, allowed.OnlyATrial)

    def answered(step, tool, do):
        """Notes what a client gets for one call"""
        try:
            answer, how = do(), "said"
        except ToolError as err:  # that it isn't done, and why, is a result, too. A fault of the program is none
            meant_so = err.__cause__ is None or isinstance(err.__cause__, refusals) and not isinstance(err.__cause__, faults)
            answer, how = [str(err)], "refused" if meant_so else BROKE
        out.append(f"{how} {step}")
        for part in answer:
            if data := getattr(part, "data", None):
                picture = Image.open(io.BytesIO(data))
                out.extend(digests.deeper(digests.seen("picture", picture)))
                seen.append((f"{tool} {step}", picture.convert("RGB")))
            else:
                out.extend(f"  - {' '.join(row.split())}" for row in tidy(str(part), module.home).splitlines() if row.strip())

    with paper.opened(world, looks_first=shown_first) as module, says(aurora_mcp, case.user):
        every, before = parts(), dict(module.files())
        if without:
            every[without].hook.remove(every[without].entry)
        with watched([one for part in every.values() for one in part.does]) as ran:
            for number, call in enumerate(case.calls, 1):
                tool, values = meant(call)
                answered(number, tool, functools.partial(module.call, tool, **values))
                if until and digests.compare("\n".join(until.splitlines()[:len(out)]), "\n".join(out)):
                    raise Enough
            if shown_first:
                if early := [*sorted(name for name, data in module.files().items() if before.get(name) != data), *(f"{name}.hak" for name in module.haks())]:
                    out.append(f"{BROKE} the promise\n  - made before the user had said yes: {', '.join(early[:8])}")
                answered("after the yes", "make_it", module.yes)
        out += [f"{BROKE} the fence\n  - {tidy(file, module.home)} isn't the module's, and a tool wanted to change it" for file in paper.WENT]
        files, haks = module.files(), module.haks()
        texts = {path.name: path.read_bytes() for path in sorted((module.home / "tlk").glob("*.tlk"))}
        for title, lines in (("module", digests.Teller(files, content.in_module(module.check)[0], before).files_told(files)), *((f"hak {name}", digests.Teller(files, (name,)).files_told(its)) for name, its in haks.items()),
                             *((f"texts {name}", digests.Teller().texts(name, data)) for name, data in texts.items()), ("page", [line for scene in module.on_page() for line in digests.on_page(scene)])):
            out += [title, *digests.deeper(lines)] if lines else []
        previews = looks.taken(aurora_mcp, module.scenes) if draws and looks.can_be_drawn() else None
        if look:
            seen += [(f"preview {title}", one.picture) for title, one in (previews or {}).items()]
            seen += drawn(module, {name for name, data in files.items() if before.get(name) != data}, haks)
    if case.user and not shown_first:  # what they get to read of it before their yes, played once more from the beginning
        import demands
        told = [row for row in made(case, without=without, shown_first=True).digest.splitlines() if row.strip().startswith((f"- {demands.ASKED}", "refused", BROKE))]
        out += ["said while it was only shown", *(told or ["  - nothing"])]
    return Made("\n".join(out), frozenset(name for name, part in every.items() if any(one.__code__ in ran for one in part.does)), tuple(seen), previews)


def drawn(module, new_ones, haks):
    """[(title, picture)] of the areas that are new or changed, and of what is painted in the haks"""
    import gamepictures
    from mcp.server.mcpserver.exceptions import ToolError
    from PIL import Image
    out = []
    for name in sorted(name for name in new_ones if name.endswith(".are")):
        with contextlib.suppress(ToolError):
            out += [(name, Image.open(io.BytesIO(part.data)).convert("RGB")) for part in module.call("area_map", area=name[:-4], picture_too=True) if getattr(part, "data", None)]
    for hak, its in haks.items():
        for name, data in sorted(its.items()):
            if name.endswith((".tga", ".dds", ".png", ".jpg")):
                with contextlib.suppress(ValueError, OSError):
                    out.append((f"{hak} {name}", gamepictures.read_picture(data, f".{name.rsplit('.', 1)[-1]}").convert("RGBA")))
    return out


def matters(case, first, name):
    """Whether it becomes something else without this part of a library. first: what was made with all of them"""
    import digests
    if parts()[name].hook is None:
        return True  # a tool that it calls
    try:
        return bool(digests.compare(first.digest, made(case, without=name, until=first.digest).digest))
    except Exception:  # without it nothing comes of it at all, or its first answer tells it
        return True


def shown(case, first, believed=(), settled=()):
    """The parts of libraries without which it would become something else, as they stand in its file. Each costs one more making, up to the first answer that is another one, but for those that are believed, for it showed them before,
    and those that are settled, for another result shows them"""
    return tuple(name for name in sorted(first.ran) if name in believed or name not in settled and matters(case, first, name))


def whole(case, now):
    """What is kept is a result, not a fault, and nothing that nobody can see"""
    at = now.digest.splitlines()
    if (broke := next((n for n, row in enumerate(at) if row.startswith(f"{BROKE} ")), None)) is not None:
        raise ValueError(f"The program has a fault there, and a fault is mended, not kept: {at[broke + 1].strip(' -')}")
    if ugly := [f"  {title}: {one}" for title, seen in (now.drawn or {}).items() for one in seen.faults]:
        raise ValueError("\n".join([f"{case.name}: a preview like that helps nobody, so it is mended, not kept:", *ugly]))
    if apart := both_ways(case, now):
        raise ValueError("\n".join([f"{case.name}: what was shown isn't what is made. That is a fault, and a fault is mended, not kept:", *(f"  {one}" for one in apart[:MOST])]))
    return now


def game_is_here():
    import find_game  # noqa: F401  it looks for the game, and tells the others by the environment
    from nwn import environ
    try:
        return bool(environ.get_install_directory())
    except FileNotFoundError:
        return False


# ---- comparing -------------------------------------------------------------------------------
def mark(digest, drawn=()):
    """Shows whether a digest, and how its previews look, is still what somebody gave a reason for"""
    return f"{zlib.crc32(chr(10).join([*(row.rstrip() for row in digest.strip().splitlines()), *drawn]).encode()):08x}"


def other_looks(case, now):
    """[what is different or ugly about the first picture of each preview, in words], if somebody drew them"""
    import looks
    if now.drawn is None:
        return []
    kept = {title: looks.kept(numbers) for title, _, numbers in (row.rpartition(" | ") for row in case.drawn)}
    return [f"the preview {title}: {one}" for title in dict.fromkeys([*kept, *now.drawn]) for one in (
        [*now.drawn[title].faults, *(looks.apart(kept[title], now.drawn[title].look) if title in kept else ["how it looks isn't kept yet"])] if title in now.drawn else ["it isn't shown any more"])]


def differences(case, now):
    """[what is different, in words], [] if it is as it was kept. now: the Made of today"""
    import digests
    said = re.search(r", ([0-9a-f]{8}): ", case.accepted[-1]) if case.accepted else None
    byhand = [] if said and said[1] == mark(case.digest, case.drawn) else ["the text of its result was changed by hand, and nobody said why. Take the change back, or accept it with a reason"]
    past = [f"it no longer goes through {name}" for name in case.shows if name not in now.ran]
    return byhand + other_looks(case, now) + digests.compare(case.digest, now.digest) + past  # what one can see comes first


def without_answers(digest):
    """What lies in the module, in haks and in texts, and what broke: all but what the tools answered"""
    out, keep = [], True
    for row in digest.splitlines():
        keep = keep if row.startswith(" ") else not re.match("(said|refused) |page$", row)
        out += [row] if keep else []
    return "\n".join(out)


def both_ways(case, now):
    """What is shown is what is made: [what is different, in words, if all of it is only shown at first and made after a yes]. now: the Made of today, which was made at once"""
    import digests
    if not case.also:
        return []
    later = made(case, shown_first=True).digest
    before, after = (dict(re.findall(r"^refused (.+)\n  - (.+)$", digest, re.M)) for digest in (now.digest, later))
    apart = [*(f"refused {step}: {why}" for step, why in after.items() if step not in before), *digests.compare(without_answers(now.digest), without_answers(later))]
    return [f"{SHOWN_FIRST}: {one}" for one in apart]


def compared(case, commit=None, thorough=False, draws=False):
    """[what is different today, in words]. commit: with the code of that one. thorough: also whether it still shows what it says. draws: also how its previews look, if that is kept.
    What can't even be made is told like the rest, and stops nobody else"""
    draws = draws and bool(case.drawn)
    try:
        now = made_at(commit, case, draws=draws) if commit else made(case, draws=draws)
        idle = [name for name in case.shows if name in now.ran and not matters(case, now, name)] if thorough else ()
        return [*differences(case, now), *(() if commit else both_ways(case, now)),
                *(f"it would be the same without {name} by now, so it shows that no longer. accept --thorough finds out what it shows" for name in idle)]
    except ValueError as err:
        return [f"it can't be made: {err}"]
    except Exception as err:
        last = traceback.extract_tb(err.__traceback__)[-1]
        return [f"it can't be made: {type(err).__name__}: {err} ({Path(last.filename).name}, line {last.lineno})"]


def chosen(names=(), only=""):
    """only: "with" the game, "without" it, or "drawn", which keep how their previews look. -> (the cases that can be made here, {why: those that are left out})"""
    import looks
    import shelf
    every, out, left = [case for case in cases(names) if not only or (bool(case.drawn) if only == "drawn" else (case.world == INSTALLED) == (only == "with"))], [], {}
    here, draws = not any(case.world == INSTALLED for case in every) or game_is_here(), only != "drawn" or looks.can_be_drawn()
    for case in every:
        gone = sorted({one.split()[0] for one in case.shows} - {path.parent.name for path in shelf.FOLDER.glob("*/library.py")})  # one with a fault is there, and then this is red
        why = f"need the library {' and '.join(gone)}, which isn't there" if gone else "need the installed game, and it isn't here" if case.world == INSTALLED and not here else "" if draws else NO_BROWSER
        if why:
            left.setdefault(why, []).append(case.name)
        else:
            out.append(case)
    return out, left


def left_out(left):
    return "\n".join(f"left out: {len(names)} kept results {why}: {', '.join(names)}" for why, names in left.items())


def red(case, words):
    """What to say of one that isn't as it was"""
    many = [*(f"  {one}" for one in words[:MOST]), *([f"  ... and {len(words) - MOST} more"] if len(words) > MOST else [])]
    return "\n".join([f"FAIL: {case.name} is not what was kept", f"  ({case.words})", *many,
                      f"  Nobody wanted that? Mend it. It is wanted? kept.py look {case.name} shows both, kept.py accept {case.name} \"why\" keeps the new one"])


def check(names=(), only="", say=print, at=None, thorough=False, part=(1, 1)):
    """Makes them anew and compares -> whether all are as they were kept. only: see chosen. part: (1, 2) is every second one, beginning with the first"""
    began, (some, left), bad = time.time(), chosen(names, only), []
    if names and only and not some and not left:  # "0 of 0 are as they were" sounds as if somebody had looked
        raise ValueError(f"Nothing was looked at: none of these {NOT_SO[only]}")
    some = some[part[0] - 1::part[1]]
    for case in some:
        start = time.time()
        words = compared(case, at, thorough, only == "drawn")
        bad += [(case, words)] if words else []
        say(f"  {'RED  ' if words else 'green'} {time.time() - start:5.1f} s  {case.name}")
    for case, words in bad:
        say(f"\n{red(case, words)}")
    say(f"\n{len(some) - len(bad)} of {len(some)} kept results are as they were ({time.time() - began:.0f} s)")
    if only != "drawn" and (many := sum(bool(case.drawn) for case in some)):
        say(f"{many} of them also keep how their previews look. Only check --drawn looks at that")
    if left:
        say(left_out(left))
    return not bad


# ---- keeping them ----------------------------------------------------------------------------
def update():
    """The number of the newest patch note"""
    return max((int(path.name[:4]) for path in (HOME / "patchnotes").glob("[0-9][0-9][0-9][0-9]-*.md")), default=0)


def reason(why, digest, drawn=()):
    if len(re.findall(r"\w+", why)) < 2:
        raise ValueError(f"Say why it is right like this, in a few words, for whoever wonders later. {why!r} doesn't")
    return f"after update {update()}, {time.strftime('%Y-%m-%d')}, {mark(digest, drawn)}: {' '.join(why.split())}"


def rows_of(case, now, draws):
    """How its previews look, as it stands in its file. draws: somebody wants that to be kept"""
    import looks
    if draws and now.drawn is None:
        raise ValueError(f"{case.name}: how its previews look can't be kept here. Such results {NO_BROWSER}")
    if draws and not now.drawn:
        raise ValueError(f"{case.name}: none of its calls shows a preview. Let the last one do it: 'preview(area=\"NAME\")'")
    return case.drawn if now.drawn is None else tuple(f"{title} | {looks.told(one.look)}" for title, one in now.drawn.items())


def accept(names, why, say=print, thorough=False, draws=False):
    """The result of today is the right one for these. What they showed is believed, and of the rest only that is looked for which no other result shows, unless thorough.
    draws: from now on how their previews look is kept, too"""
    reason(why, "")
    some, left = chosen(names)
    for case in some:
        now = whole(case, made(case, draws=draws or bool(case.drawn)))
        rows = rows_of(case, now, draws)
        words, others = differences(case, now), {one for other in cases() if other.name != case.name for one in other.shows}
        shows = shown(case, now) if thorough else shown(case, now, case.shows, others)
        if words:
            written(case._replace(digest=now.digest, shows=shows, drawn=rows, accepted=(*case.accepted[-4:], reason(why, now.digest, rows))))
            say("\n".join([f"{case.name} is kept as it is now:", *(f"  {one}" for one in words[:MOST])]))
        elif shows != case.shows:
            written(case._replace(shows=shows))
            say(f"{case.name} is as it was kept, and shows {', '.join(shows) or 'nothing of a library'}")
        else:
            say(f"{case.name} is as it was kept. Nothing to accept")
        if rows and now.drawn is None:
            say(f"  How its previews look stays as it was kept, for such results {NO_BROWSER}")
    if left:
        say(left_out(left))
    return not left


def new(name, words, calls, world=NONE, say=print, shown_first=False, user="", draws=False):
    """Keeps the result of these calls -> its Case. draws: also how its previews look"""
    import digests
    library, _, short = name.partition("/")
    if library not in libraries() or not re.fullmatch(r"[a-z]\w{1,39}", short, re.A):
        raise ValueError(f"A name is LIBRARY/NAME, with small letters, digits and _, such as rules/ice_burst. Before the / stands one of {', '.join(libraries())}. Not {name!r}")
    path = folder_of(library) / f"{short}.txt"
    if path.exists():
        raise ValueError(f"{name} is there already: check compares it, accept takes the new result")
    if not calls or not words.strip():
        raise ValueError("Say what it shows, in a few words, and which tools are called: 'make_rule(what=\"...\")'")
    calls = [call.strip().replace("\r", "").replace("\n", "\\n") for call in calls]  # one line in the file for each
    for call in calls:
        meant(call)
    if world == INSTALLED and not game_is_here():
        raise ValueError("The game isn't here")
    case = Case(name, path, " ".join(words.split()), world, tuple(calls), (SHOWN_FIRST,) if shown_first else (), (), (), "", " ".join(user.split()))
    first = whole(case, made(case, draws=draws))
    case = case._replace(drawn=rows_of(case, first, draws))
    written(case)
    try:  # once more in a process of its own: there sets have another order, and nothing was made before it
        second = elsewhere(case, draws=draws)
        unsteady = other_looks(case, second) + digests.compare(first.digest, second.digest) + ([f"it holds the date of today, {time.strftime('%Y-%m-%d')}"] if time.strftime("%Y-%m-%d") in first.digest else [])
        if unsteady:
            raise ValueError("\n".join(["The same words gave two results, so there is nothing to keep. Find out what isn't steady: chance, time, or the order of something", *(f"  {one}" for one in unsteady[:MOST])]))
        case = case._replace(digest=first.digest, shows=shown(case, first), accepted=(reason("the first one", first.digest, case.drawn),))
    except BaseException:
        path.unlink()
        raise
    written(case)
    own = "" if library in APART or any(one.split()[0] == library for one in case.shows) else f"\nIt would be the same without the library {library}. If it shows something of the engine, it belongs there: engine/{short}."
    say(f"{path.read_text('utf-8')}\nKept in {path.relative_to(HOME).as_posix()}. Read it: is all of it right, is what matters in it, and nothing of the game but names and numbers?{own}"
        + ("" if world == INSTALLED else "\nThen: runtime\\python.exe aurora_mcp\\trips.py write. docs/SPEED.md has a line for each of them, and a test looks whether it does"))
    return case


# ---- with the code of another day ------------------------------------------------------------
def git(*args):
    return subprocess.run(["git", "-C", str(HOME), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, creationflags=NO_WINDOW).stdout.strip()


def elsewhere(case, home=None, look=False, draws=False):
    """What it becomes in a process of its own, with the code that lies in that folder. The game is told to it by the environment"""
    import looks
    import turns
    from PIL import Image
    game_is_here()
    with tempfile.TemporaryDirectory(prefix="kept_", ignore_cleanup_errors=True) as folder:
        done = turns.run([sys.executable, "-X", "utf8", "-W", "ignore", str((home or HOME) / "aurora_mcp" / "kept.py"), "make", case.name, folder, *(["--look"] if look else []), *(["--drawn"] if draws else [])], "a kept result", 600, home or HOME)
        if done.returncode:
            raise ValueError(((done.stderr or done.stdout).strip().splitlines() or ["it said nothing"])[-1])
        out = Path(folder)
        pictures = [(path.stem.split("_", 1)[1], Image.open(io.BytesIO(path.read_bytes()))) for path in sorted(out.glob("*.png"))]
        previews = json.loads((out / "drawn.json").read_text("utf-8"))
        return Made((out / "digest.txt").read_text("utf-8"), frozenset((out / "ran.txt").read_text("utf-8").splitlines()), tuple(pictures),
                    None if previews is None else {title: looks.Seen(looks.kept(numbers), faults, None) for title, (numbers, faults) in previews.items()})


def made_at(commit, case, look=False, draws=False):
    """What it becomes with the code of that commit. The project of that day lies in a folder that is gone afterwards"""
    world = file_of_world(case.name.split("/")[0], case.world)
    with tempfile.TemporaryDirectory(prefix="kept_", ignore_cleanup_errors=True) as folder:
        copy = Path(folder) / "copy"
        git("worktree", "add", "--detach", "--force", str(copy), commit)
        try:
            for path in (*(HERE / name for name in MEASURE), case.path, *(world.parent.glob("test_*.py") if world else ())):  # a made-up game may take from the tests beside it
                there = copy / path.relative_to(HOME)
                there.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, there)
            return elsewhere(case, copy, look, draws)
        except ValueError as err:
            raise ValueError(f"the code of {commit[:9]} can't make it: {err}") from None
        finally:
            with contextlib.suppress(subprocess.CalledProcessError):
                git("worktree", "remove", "--force", str(copy))


def make(name, folder, look=False, draws=False):
    """For elsewhere: writes what it becomes into a folder"""
    import looks
    done, folder = made(next(case for case in cases([name]) if case.name == name), look, draws=draws), Path(folder)
    (folder / "digest.txt").write_text(done.digest, "utf-8", newline="\n")
    (folder / "ran.txt").write_text("\n".join(sorted(done.ran)), "utf-8", newline="\n")
    (folder / "drawn.json").write_text(json.dumps(None if done.drawn is None else {title: [looks.told(one.look), one.faults] for title, one in done.drawn.items()}), "utf-8")
    for number, (title, image) in enumerate(done.pictures if look else ()):
        image.save(folder / f"{number:03}_{re.sub(r'[^A-Za-z0-9 .-]+', ' ', title).strip()}.png")


# ---- both side by side -----------------------------------------------------------------------
PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{name}</title>
<style>
:root {{ color-scheme: light dark }}
body {{ font: 15px/1.5 system-ui, sans-serif; margin: 2rem auto; max-width: 1500px; padding: 0 1rem }}
code, .row {{ font: 12.5px/1.5 Consolas, ui-monospace, monospace }}
.both {{ display: grid; grid-template-columns: 1fr 1fr; gap: 0 1.5rem; align-items: start }}
.row {{ white-space: pre-wrap; overflow-wrap: anywhere; min-height: 1.5em; align-self: stretch }}
.other {{ background: #ffc83d55 }}
figure {{ margin: 0 0 1rem }} img {{ max-width: 100%; max-height: 70vh; background: repeating-conic-gradient(#8884 0 25%, #0000 0 50%) 0 0/16px 16px }}
</style>
<h1>{name}</h1><p>{words}</p><p>{calls}</p>
<h2>{title}</h2><ul>{differences}</ul>
<div class="both"><h2>Kept {then}</h2><h2>Today</h2>{pictures}{rows}</div>
</html>
"""


def page(case, now, then, words):
    """The digest that is kept and the one of today line beside line, with their pictures. then: the pictures of the kept one"""
    import digests
    old, fresh, rows = case.digest.splitlines(), now.digest.splitlines(), []
    known = [next((other for other in fresh if digests.same(row, other)), row) for row in old]  # what only a rounding parts counts as equal
    for kind, i, j, k, l in difflib.SequenceMatcher(None, known, fresh, False).get_opcodes():
        left, right = old[i:j], fresh[k:l]
        for n in range(max(len(left), len(right))):
            rows += [f"<div class=\"row{'' if kind == 'equal' else ' other'}\">{html.escape(some[n]) if n < len(some) else ''}</div>" for some in (left, right)]

    def shown_one(seen):
        out = io.BytesIO()
        seen[1].save(out, "png")
        return f'<figure><img alt="" src="data:image/png;base64,{base64.b64encode(out.getvalue()).decode()}"><figcaption>{html.escape(seen[0])}</figcaption></figure>'
    pairs = [(some[n] if n < len(some) else None) for n in range(max(len(then), len(now.pictures))) for some in (then, now.pictures)]
    return PAGE.format(name=html.escape(case.name), words=html.escape(case.words), calls="<br>".join(f"<code>{html.escape(call)}</code>" for call in case.calls), title="What is different" if words else "Nothing is different",
                       differences="".join(f"<li>{html.escape(one)}</li>" for one in words), then=html.escape(case.accepted[-1] if case.accepted else ""),
                       pictures="".join(shown_one(one) if one else "<figure></figure>" for one in pairs), rows="".join(rows))


def look(name, say=print):
    """Writes the page -> its path. Pictures are never kept: those of the kept result are drawn with the code of the commit that keeps it"""
    case, then = cases([name])[0], ()
    now = made(case, True, draws=bool(case.drawn))
    try:
        if commit := git("log", "-1", "--format=%H", "--", str(case.path)):
            then = made_at(commit, case, True, bool(case.drawn)).pictures
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        say(f"There are no pictures of the kept one: {err}")
    words = [*differences(case, now), *both_ways(case, now)]
    path = HOME / "previews" / "kept" / f"{case.name.replace('/', '_')}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page(case, now, then, words), "utf-8")
    say("\n".join([f"{case.name}: {'as it was kept' if not words else 'not what was kept'}", *(f"  {one}" for one in words[:MOST]), f"Both side by side: {path}"]))
    return path


# ---- as a program ----------------------------------------------------------------------------
def main(given=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    does = parser.add_subparsers(dest="what", required=True)
    one = does.add_parser("check")
    one.add_argument("names", nargs="*")
    one.add_argument("--at", help="a commit whose code makes them")
    group = one.add_mutually_exclusive_group()
    group.add_argument("--with-game", dest="only", action="store_const", const="with", default="")
    group.add_argument("--without-game", dest="only", action="store_const", const="without")
    group.add_argument("--drawn", dest="only", action="store_const", const="drawn", help="only those that keep how their previews look, and a hidden browser draws these")
    one.add_argument("--thorough", action="store_true")
    one.add_argument("--part", type=lambda text: tuple(map(int, text.split("/"))), default=(1, 1))
    does.add_parser("look").add_argument("name")
    one = does.add_parser("accept")
    one.add_argument("names", nargs="+", help='NAME ... "why"')
    one.add_argument("--thorough", action="store_true")
    one.add_argument("--drawn", action="store_true", help="from now on how their previews look is kept, too")
    one = does.add_parser("new")
    one.add_argument("name")
    one.add_argument("words")
    one.add_argument("calls", nargs="+")
    one.add_argument("--world", default=NONE)
    one.add_argument("--shown-first", action="store_true", help="it must also become the same if it is only shown first, and made after a yes")
    one.add_argument("--user", default="", help="what the user said, told beside each call: then the digest also has what is told of it while all is only shown")
    one.add_argument("--drawn", action="store_true", help="how its previews look is kept, too")
    one = does.add_parser("make")  # for elsewhere
    one.add_argument("name")
    one.add_argument("folder")
    one.add_argument("--look", action="store_true")
    one.add_argument("--drawn", action="store_true")
    args = parser.parse_args(given)
    sys.path[:] = [str(HERE), *(path for path in sys.path if Path(path).name != HERE.name)]  # only the files of this folder count, also in a copy that lies elsewhere
    os.environ.setdefault("AURORA_TRIAL", "zz_")  # a second lock besides the one of paper.py: nothing in the folders of the real game changes, see allowed.py
    import turns
    try:
        with turns.turn(turns.BIG, f"kept results {args.what}", print):
            if not os.environ.get(turns.WITHIN):
                turns.cap(None, turns.limits(turns.BIG).percent)
            if args.what == "check":
                return 0 if check(args.names, args.only, at=args.at, thorough=args.thorough, part=args.part) else 1
            if args.what == "look":
                look(args.name)
            elif args.what == "accept":
                if len(args.names) < 2:
                    raise ValueError('Say which, and why: accept rules/ice_burst "the text of a spell names its school now"')
                return 0 if accept(args.names[:-1], args.names[-1], thorough=args.thorough, draws=args.drawn) else 1
            elif args.what == "new":
                new(args.name, args.words, args.calls, args.world, shown_first=args.shown_first, user=args.user, draws=args.drawn)
            else:
                make(args.name, args.folder, args.look, args.drawn)
    except (ValueError, TimeoutError) as err:
        print(err)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
