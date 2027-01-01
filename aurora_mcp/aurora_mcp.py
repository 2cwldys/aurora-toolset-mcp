"""MCP server that lets Claude build in the real Aurora toolset.

It moves the mouse and keyboard in nwtoolset.exe, and reads the saved module only to check the result.
Run it from an MCP client (Claude Desktop, Claude Code). See README.md.
"""
from collections import namedtuple
import collections
import contextlib
import contextvars
import copy as copying
import difflib
import functools
import inspect
import io
import itertools
import json
import math
import os
import random
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Annotated, Any, Literal, NamedTuple, NotRequired, get_args

import anyio
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

import PIL.Image
import PIL.ImageOps
from mcp.server.elicitation import ElicitationResult
from mcp.server.mcpserver import Context, Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.resolve import Elicit, Resolve
from mcp_types import CallToolResult, ClientCapabilities, ElicitationCapability, TextContent
import find_game  # must come before nwn.environ is used
import filelist
import filenames
import shelf
import skeletons
from nwn import environ, gff
from nwn.types import FileMagic

import allfiles
import allowed
if os.environ.get(allowed.TRIAL):
    allowed.trial_only(os.environ[allowed.TRIAL])  # before anything else can write
import asides
import asking
import barelooks
import brief
import browser
import catalog
import closelook
import colors
import colortext
import compiler
import changes
import content
import copies
import creatures
import demands
import dialogs
import dictation
import drafts
import earshot
import editors
import everywhere
import gameplay
import guests
import hakbox
import hakfile
import handover
import hearing
import held
import flags
import folders
import following
import footprint
import furniture
import haklist
import gamesounds
import inbox
import ingame
import lookup
import meant
import modelbox
import modelpack
import moods
import moonglow  # noqa: F401  it hangs itself up in look_up
import projects  # noqa: F401  so does this
import nearest
import naming
import newmodule
import nextdoor
import offers
import oldnames
import online
import ownsets
import owntext
import ownscripts
import paintbox
import palette
import pieces
import panels
import panic
import parcel
import phone as phones
import phonetags
import pitfalls
import plans
from jobs import COMPASS, ENDINGS, Jobs, NotAsPlanned, lacking, listed  # noqa: F401  Jobs: the tests change one of its jobs
from land import Land
from module_check import digest, load_gff, normal_code, objects_in, packed, read_module, read_once
import popups
import present
import preview as pictures_of
import progress
import reading
import gametour
import realgame
import reference
import rehearsal
import roomsense
import roundtrip
import release
import rulebook
import scenes
import scriptwizard
import seen
import settings
import skills
import slips
import spelling
import store as storage
import study
import switcher
import talkbook
import terrain
import setbook
import talktable
import tilebook
import toolroom
import triage as remedies
import toolset  # it hangs itself up in editors.EDITORS, as the usual one
import byfiles  # noqa: F401  and so does this one, after it
import tilesense
import tryout
import turns
import unused
import uses
import viewpoint
import walk
import ways
import wardrobe
import whatswrong
import whereto
import wikipages
import wikisearch
import worlds
from original import Original, stamp
from copies import back_up, working_copy
from driver import Driver, Halted
from terrain import buildings, door_slots, doors_near, found_file, read_corners

HERE = Path(__file__).resolve().parent
DATA = HERE / "agent_data"
tilesense.NOTES = DATA / "tile_notes"
PREVIEWS = HERE.parent / "previews"
OPT_OUT = HERE.parent  # where the user may put dont_ask.txt
shelf.load()  # the libraries, before anything that lists what there is
Topic = Literal[("start", "windows", "terrain", "areas", "caves", "transitions", "objects", "monsters", "creatures", "encounters", "loot", "items", "module", "world",
                 "conversations", "colors", "custom_content", "haks", "models", "scripts", "nwscript", "events", "own_windows", "recipes", "pitfalls", *shelf.guides())]
GUIDES = get_args(Topic)
for library in shelf.SHELF.values():
    allowed.ONLINE.update(library.online)
    reference.PLACES.update(library.places)
settings.KNOWN["editor"] = {one.name: one.about for one in editors.EDITORS}, "Which program builds in your modules"
Point = tuple[int, int]

mcp = MCPServer("aurora-toolset", instructions=(
    "Builds Neverwinter Nights modules by operating the real Aurora toolset in the background. "
    "Call guide('start') before anything else: it names the guide for each task. What is new is SHOWN ONLY at first: go on with the whole wish as if it was there, ask the user once, and make_it after their yes. x and y are pixels in the latest full picture. After building, call save_module and a verify tool, "
    "and report only what a check confirmed. If a tool says STOPPED, the user stopped you: call resume, which asks them, and do nothing else. If an answer carries words from the "
    "user, adjust to them before the next step if they are about this module. Keep the toolset and its windows open between requests; close it only when asked. "
    "The work is in a copy, NAME_agent.mod: ask the user to test it, and use update_original only as it says."))
lock = drafts.Gate()
recording: pictures_of.Recorder | None = None
session: editors.Session | None = None
worlds.named.append(lambda: session.module.stem if session and session.module else "")


class Permission(BaseModel):
    answer: Literal["Only now", "Always this folder", "No"] = Field(title="May it?")


class Online(BaseModel):
    answer: Literal["Only now", "Always", "No"] = Field(title="May it?")


WRITES = {"choose_file", "open_module", "prefer"}  # they also save where they are told to
PLACES = {}  # {tool of a library: places(given) -> [(path, whether it is written to)]}, for one whose words name a folder in the middle of a sentence
ONLINE = {  # the only tools that go to the internet, for what, when, and with which words if they aren't its argument words. Libraries add theirs
          "guide": ("faults", lambda given: given["topic"].strip().lower().startswith("fault"))}


def net_of(name, given):
    """What this call may ask the internet for, or "" """
    what = ONLINE.get(name, ("",))[0]
    return what(given) if callable(what) else what


def answer_of(said):
    """What the user answered in their program -> it, "" if they closed the question, or None if they were not asked"""
    if said is None or said.action == "accept" and said.data is None:
        return None
    return said.data.answer if said.action == "accept" else ""


def can_ask(ctx):
    """Whether the user's program can show them a question. If not, the tool refuses, and says what the user can do instead"""
    return ctx.session.check_client_capability(ClientCapabilities(elicitation=ElicitationCapability()))


def asked_so(fn, ask, form, name):
    """A question of the server itself, which goes to the user past the model -> what a tool has as its parameter. ask(ctx, **what the tool gets) -> Elicit or None"""
    kind = inspect.Parameter.KEYWORD_ONLY
    ask.__signature__ = inspect.Signature([inspect.Parameter("ctx", kind, annotation=Context), *(inspect.Parameter(one, kind) for one in inspect.signature(fn).parameters)])
    ask.__annotations__, ask.__qualname__ = {"ctx": Context, "return": Elicit[form] | None}, f"{name}_{fn.__name__}"
    return Annotated[ElicitationResult[form], Resolve(ask)]


def outside_of(name, given):
    """[(path, whether it is written to, whether it is a folder itself)] of what the user has to allow before this tool may go there"""
    also = [(path, write, not allowed.place(path).is_file()) for path, write in (PLACES[name](given) if name in PLACES else ())]
    return [one for one in (*((path, name in WRITES, False) for path in allowed.named_in(given)), *also) if not allowed.may(one[0], one[1])]


def asks_first(fn):
    """What the user, not the model, is asked before a tool goes anywhere outside of its own folders, or to the internet"""
    form = Online if fn.__name__ in ONLINE else Permission

    def ask(ctx, **given):
        outside = outside_of(fn.__name__, given)
        _, when, *words = ONLINE.get(fn.__name__, ("", None))
        what = net_of(fn.__name__, given)
        net = what and not allowed.may_go_online(what) and when(given)
        if not (net or outside and form is Permission) or not can_ask(ctx):
            return None
        return Elicit(allowed.question_online(words[0](given) if words else given.get("words"), what) if net else allowed.question([path for path, *_ in outside], any(write for _, write, _ in outside)), form)
    return asked_so(fn, ask, form, "permission")


def asks_them(fn):
    """The same for what only their own word decides: how it goes on after a stop, and with "yes: button" whether anything is made"""
    form = held.Now if fn.__name__ == "resume" else held.Yes

    def ask(ctx, **given):
        if said_along(ctx) or by_their_hand(ctx):  # their program knows already
            question = ""
        elif fn.__name__ != "resume":
            question = click_for(fn.__name__, given, told_along(ctx)[0], anew=not getattr(ctx, "input_responses", None))
        else:  # words that an agent brings along are looked at first, unless only a click counts
            question = stop_told() if hold.on and not hold.word and (held.only_click() or not str(given.get("user_said") or "").strip()) else ""
        return Elicit(question, form) if question and can_ask(ctx) else None
    return asked_so(fn, ask, form, "word")


def allowed_now(name, given, said):
    """Notes what the user answered. Then nothing outside may be left among what the tool was given"""
    outside, net = outside_of(name, given), net_of(name, given)  # net: what it may have asked the internet for
    answer = getattr(getattr(said, "data", None), "answer", None)
    if net and not outside:  # without a yes the tool does what it can without the internet
        allowed.stay_offline(net, said is not None and (said.action != "accept" or answer == "No"))
        if answer in ("Only now", "Always"):
            allowed.go_online(net, answer == "Always")
        return
    if outside and said is not None and (said.action == "decline" or answer == "No"):
        raise ToolError(f"The user did not allow {'; '.join(path for path, *_ in outside[:6])}. Nothing was done. Don't try another way there: ask them what to do instead.")
    for path, write, whole_ in outside:
        if answer:
            allowed.allow(path, write, answer.startswith("Always"), whole_)
        allowed.opened(path, write, whole_)


heeded = set()  # what the user was told of others who work in an area: once is enough for steps that are made at once
MORE = {}  # tool -> all about it, if its description is only the beginning
TAGGED = {"place", "furnish", "make_person", "make_thing", "make_it", "set_properties", "preview"}  # they take the user's numbered tags as places
UNASKED = "NOTHING WAS MADE YET."  # the local agent knows it by these words


def height_of(area, x, y):
    """How high the ground is there, or None if the area is only a plan"""
    return jobs().on_ground(area, x, y) if session and area in now().areas() else None


def in_place(shape):
    """A schema in which each kind of thing that is named only once is written where it is named"""
    kinds, text = shape["$defs"], json.dumps(shape)
    once = {f"#/$defs/{name}": kind for name, kind in kinds.items() if text.count(f'"#/$defs/{name}"') == 1}

    def placed(part):
        if isinstance(part, list):
            return [placed(one) for one in part]
        if not isinstance(part, dict):
            return part
        return placed(once[part["$ref"]]) if part.get("$ref") in once else {key: placed(value) for key, value in part.items()}
    left = {name: placed(kind) for name, kind in kinds.items() if f"#/$defs/{name}" not in once}
    return {**{key: placed(value) for key, value in shape.items() if key != "$defs"}, **({"$defs": left} if left else {})}


def slim(shape):
    """A schema without what says nothing: that something left out is empty, that it may be null, or that it is a text, a number or a yes"""
    if isinstance(shape, list):
        return [slim(part) for part in shape]
    if not isinstance(shape, dict):
        return shape
    shape = in_place(shape) if "$defs" in shape else shape
    more = shape.get("additionalProperties")
    if isinstance(more, dict) and "anyOf" in more and all(kind.keys() == {"type"} for kind in more["anyOf"]):  # any simple value: that says nothing
        shape = {key: value for key, value in shape.items() if key != "additionalProperties"}
    if more is True:  # that is so anyway
        shape = {key: value for key, value in shape.items() if key != "additionalProperties"}
    kept = {key: value if key == "default" else slim(value) for key, value in shape.items()
            if (key != "default" or value not in (None, "", False, [], {})) and not (key == "title" and isinstance(value, str) and "properties" in shape)}
    if kinds := [kind for kind in kept.pop("anyOf", []) if kind != {"type": "null"}]:
        kept = {**kinds[0], **kept} if len(kinds) == 1 else kept if len(kinds) > 2 and all(kind.keys() == {"type"} for kind in kinds) else {"anyOf": kinds, **kept}
    if (parts := kept.get("prefixItems")) and all(part == parts[0] for part in parts):  # such as x and y
        kept["items"] = kept.pop("prefixItems")[0]
    return kept


def far(call):
    """Tells the client that waits for this call how far it is -> for progress.py, or None if nobody can hear it"""
    return progress.rising(lambda *so_far: anyio.from_thread.run(call.report_progress, *so_far)) if call else None


calling = "", ""  # what the user said, if the client that calls now tells it, and what that client calls itself
vouched = ""  # what the user has just said to a question, if the program that calls knows it from them: a local agent's window, where they typed it. No model can write that


def told_along(call):
    """What a client says beside its call: the user's words, which the program of a local agent sends along so that no model has to repeat them, and its own name -> (words, name)"""
    try:
        return " ".join(str((call.request_context.meta or {}).get("wish") or "").split())[:6000], str(call.session.client_params.client_info.name)[:60]
    except (AttributeError, LookupError, ValueError):  # called from a test or from the server itself
        return "", ""


their_word = None  # what they answered in their program to the question of this call: "Yes", "No", "" if they closed it, or None if nobody asked
themselves = ""  # what the user has just done in the window of our own toolset, in its words. There is nobody else who would have to see it first or to agree


def by_their_hand(call):
    """Those words, if this call comes from that window: toolset/engine.mjs starts this server for it alone, with AURORA_HAND. In every other server whoever says so isn't heard: no agent gets around a
    preview or a question that way"""
    with contextlib.suppress(AttributeError, LookupError, ValueError):
        if os.environ.get("AURORA_HAND") == "1" and (words := (call.request_context.meta or {}).get("hand")):
            return " ".join(str(words).split())[:200]
    return ""


in_step = False  # whether a call is at work already. One that makes others, such as do_steps or make_it, is one step


def said_short(name, given):
    """What undo and the other window call a step: "person Mirna: a cook (Hall)", also if it was shown first and is made now, or is one of several"""
    steps = [(name, given)]
    if name == "make_it" and (one := recipes.get(given.get("number") or 0, module=str(its_module() or ""))):
        steps = one["steps"]
        if not steps or steps[0][0] not in ("furnish", "place", "shape_terrain"):  # these have the name of the area in which something is new
            return str(one["title"])
    if name == "do_steps":
        steps = [(one["tool"], one) for one in given.get("steps") or () if isinstance(one, dict) and isinstance(one.get("tool"), str)] or steps
    return rehearsal.in_short(*steps[0]).strip() + (f", and {len(steps) - 1} more" if steps[1:] else "")


@contextlib.contextmanager
def one_step(name, given, call):
    """What is done in here is undone together, and was done by the user if it comes from their own window"""
    global in_step, themselves
    if in_step or drafts.who.get():
        yield
        return
    in_step, themselves = True, by_their_hand(call)
    if hasattr(session, "doing"):
        session.doing = time.monotonic(), themselves or said_short(name, given)
    try:
        yield
    finally:
        in_step, themselves = False, ""


def read_anew(drop=False):
    """Before each step: what the window of our own toolset has changed in this module since the last one, or what an agent has, if this is the server of that window -> what to say about it"""
    if not isinstance(session, byfiles.Open) or not (words := session.catch_up(drop)):
        return ""
    who = "An agent has" if os.environ.get("AURORA_HAND") == "1" else "In their own toolset the user has meanwhile"
    return f"\n({who} changed this module: {'; '.join(words)[:600]}. It is in here now, and back_to=\"undo\" takes back that, too.)"


PATIENT = 30  # seconds in which a step is tried again while another agent is quicker each time. 8 were too few on a busy computer: with twenty changes each, one of two gave up


def in_whole(attempt):
    """A step on a module that others of us have open, too. If they were quicker and wrote it in the middle of this step, nothing of theirs is written over: it is done again on what is there now"""
    begun, times = time.monotonic(), 0
    while True:
        one, had, wrong, answer = session, getattr(session, "saves", 0), None, None
        try:
            answer = attempt()
        except Exception as err:
            wrong = err
        if isinstance(session, byfiles.Open) and not session.nothing_to_save():
            if not wrong:
                session.save_often()
            if session.elsewhere() and session.others():
                times += 1
                begins = session.saves == had  # else a part of it is in the file already, and would be there twice
                read_anew(drop=True)
                if begins and (times < 4 or time.monotonic() - begun < PATIENT):
                    session.save_trouble = ""
                    time.sleep(random.uniform(0.01, 0.05) * times)
                    continue
                raise ToolError(f"NOT DONE: another agent or the user's own toolset wrote {session.module.name} at the same moment. {'Nothing of this step' if begins else 'Only the first part of this step'} is in it, "
                                "and all of theirs is. Do it once more.")
        if wrong:
            raise wrong
        if isinstance(session, byfiles.Open) and one and session.module == one.module and session.saves > had and os.environ.get("AURORA_HAND") != "1":
            page.window.asked("written", module=session.module.stem.removesuffix("_agent"))  # so it is seen there at once
        return answer


def said_along(call):
    """The user's answer to a question, which the program of a local agent sends along with resume and make_it because they typed or pressed it there -> it, or \"\""""
    with contextlib.suppress(AttributeError, LookupError, ValueError):
        return " ".join(str((call.request_context.meta or {}).get("said") or "").split())[:2000]
    return ""


def why_not(err):
    """What went wrong, in words that a model can read"""
    return str(err) if isinstance(err, (ToolError, allowed.NotAllowed, Halted)) else f"{type(err).__name__}: {err}"


# ---- the user's word holds, see held.py ---------------------------------------------------
def module_name(path):
    """What the user calls a module, whether it is their own or the agent's copy of it, "" for none"""
    return re.split(r"[\\/]", str(path or ""))[-1].lower().removesuffix(".mod").removesuffix("_agent")


hold, step_before = held.Stop(lambda: DATA / "stopped", lambda: module_name(its_module())), held.Before(lambda: DATA / "backups")
doing = ""  # what is at work now, in words for people
unheard = []  # [(what resume said last, whether it had waited so long that nobody may have got it)], until something else is called
by_hand = 0.0  # until then, on the clock that nobody can set, the user's click counts for what changes something without a preview
clicked_for = 0.0, ""  # when they clicked for that, and what they had wished, if their program tells it
in_call = contextvars.ContextVar("in_call", default="")  # the tool that runs here


def its_key():
    """The stop key of the toolset that is open. None if none is, and on the stage, where no windows are"""
    return getattr(getattr(session, "desktop", None), "panic", None)


def stopped_there():
    """Whether the toolset itself was stopped: by the key, or by the mouse in a corner"""
    return bool(session) and (session.halted is True or (pressed := getattr(its_key(), "pressed", None)) is not None and pressed.is_set() is True)


def holds(name="", given=None):
    """While the user has stopped everything, only what reads goes on -> what the user has said and nobody may have heard, for the answer of this call"""
    if not hold.on and stopped_there():
        hold.begin()
    if name == "resume" or name not in held.STILL:  # who only reads doesn't say yet in which module they are at work, and nothing is done by it
        hold.look(module_name((given or {}).get("module")) if name == "open_module" else "")
    if name in held.STILL:
        return ""
    if hold.on:
        raise ToolError(hold.refusal(name))
    late, unheard[:] = [told for told, late in unheard if late], []
    return "".join(f"\n\nIn case your program had given up waiting for the answer of resume: {told}" for told in late)


def pressed_now():
    """The stop key, from its own thread, whatever is at work. The user may have several agents: who has no toolset open and did nothing for a while isn't meant, and must not stand still an hour later
    -> whether it was meant"""
    if doing or session or time.monotonic() - at_work < MEANT or hold.on:
        hold.begin(doing, again=True)
        return True
    let_go()
    return False


@contextlib.contextmanager
def within(name):
    before = in_call.set(name)
    try:
        yield
    finally:
        in_call.reset(before)


ended_at = float("-inf")  # when a job was last ended like that


def ends_here():
    """A long job that only plans or computes ends at its next step, too, once the user has stopped everything. Whoever then writes down how far it came isn't disturbed"""
    global ended_at
    if hold.on and in_call.get() and in_call.get() not in held.STILL and time.monotonic() - ended_at > 1:
        ended_at = time.monotonic()
        raise Halted("The user stopped you.")


at_work, MEANT = float("-inf"), 600.0  # when this server was called last, and for how many seconds the key means it after that
panic.HEARS.append(pressed_now)
progress.ENDS.append(ends_here)


def let_go():
    """The toolset obeys again"""
    for key in {*panic.WATCHED[-1:], its_key()} - {None}:
        key.clear()
    if session:
        session.halted = False


def changes_nothing(name, given, own):
    """Whether this call leaves alone all that the user has made. own: the shelf.Tool, if it is one of a library"""
    if name in held.EACH:
        return not {"open_module": given.get("back_to"), "triage": given.get("mend"), "close_toolset": not given.get("keep_changes")}.get(name, True)
    if name == "do_steps":
        return all("tool" in step for step in given.get("steps") or ())  # each of them is asked for itself
    if name == "store":
        return given.get("do") != "take"
    if name == "run_skill":  # a script is shown first by itself, and its rest was agreed to. Recorded clicks are work by hand
        return bool(scripts().read(str(given.get("name"))))
    return name in held.FREE | LOOKS or bool(own and (own.looks is True or own.beside)) or only_looks(name, given, own)


def still_by_hand(words=None):
    """Whether the click for work by hand still counts: for one wish, as long as it goes on. words: the wish of this call, if their program tells it"""
    since, wished = clicked_for
    words = calling[0] if words is None else words
    return time.monotonic() < min(by_hand, since + (held.WORK if words else held.UNTOLD[1]) if since else by_hand) and wished == words


asked_about = {}  # {number of a preview: its steps when the user was asked whether it shall be made}


def in_letters(one):
    """All steps of a preview, for whoever wants to know whether they are still the same"""
    return json.dumps(one["steps"], sort_keys=True, default=str)


def click_for(name, given, words=None, anew=False):
    """What the user is asked before this, if only their own click counts: "" if nothing has to be asked, or if it is shown first and gets its click there. words: see still_by_hand. anew: they have not
    been asked yet, for a client is asked in two rounds, and this is called in both"""
    own = library_tool(name)
    if name == "show_in_game" and given.get("how") in STARTS:
        return may_play(saved_one("").stem, given["how"]) if session and not hold.on and not realgame.why_not(saved_one("").stem, module_haks()) else ""
    if not held.only_click() or hold.on or isinstance(session, rehearsal.OnStage) or changes_nothing(name, given, own):
        return ""
    if name == "make_it":
        one = previewed(given.get("number") or 0)
        if not one or one.get("own") or not_again(one, given.get("area")):
            return ""
        if anew or one["number"] not in asked_about:  # a question that their program gave up on says nothing about this one
            asked_about[one["number"]] = in_letters(one)
        return f"Shall this be made? Preview {one['number']}: {one['title']}"
    if name in held.EACH:
        return {"open_module": f"Shall {given.get('module')} go back to how it was: {given.get('back_to')}? How it is now is kept, too.", "close_toolset": "Shall the toolset be closed, and what isn't saved in it be lost?",
                "triage": f"Shall this be mended in the agent's copy of {given.get('module') or 'the open module'}: {to_be_mended(given)}? How it is now is kept, too.",
                "update_original": f"Shall the agent's copy take the place of your own module {given.get('module')}? You should have played the copy. A backup of yours is made first."}[name]
    return "" if may_be_step(name) or still_by_hand(words) else asks_to(name, given)


def asks_to(name, given):
    words = rehearsal.in_short(name, given).strip()
    words += f" {', '.join(str(value) for value in given.values() if isinstance(value, (str, int, float)) and value not in ('', True, False))}"[:90] if words == name.replace("_", " ") else ""
    return f"Your agent wants to do something that it can't show you first: {words.strip()}. May it work like that, for this wish?"


def clicked_first(name, given, own, word):
    """With "yes: button" in settings.txt nothing changes before the user's own click. What can be shown gets it on its preview. For all else they are asked here -> None, or a ToolError. word: what
    they answered in their program"""
    global by_hand, clicked_for, their_word
    if themselves or not held.only_click() or isinstance(session, rehearsal.OnStage) or changes_nothing(name, given, own) or any(rehearsal.same(step, name, given) for step in left_over()):
        return
    answer = None if (theirs := answer_of(word)) is None else theirs == "Yes"
    if name == "make_it":
        if (one := previewed(given.get("number") or 0)) and not one.get("own") and not not_again(one, given.get("area")):
            more = asked_about.pop(one["number"], in_letters(one)) != in_letters(one)
            if answer and more:  # they said yes to what it was then
                answer = None
            if answer or answer is None and vouched:
                recipes.agree(one["number"], vouched or "yes", own=True)
            elif answer is None:
                waits_for_yes(one)
            if not recipes.get(one["number"]).get("own"):
                raise ToolError(f"{UNASKED} " + (said_no() if answer is False else f"{'It has changed while they were asked. ' if more else ''}The user's own click is still missing: only that counts as their yes, "
                                                 f"never what you write. Preview {one['number']} is on the page{its_address()}, with the button Make it. End your turn now: ask them to press it there and to tell you when "
                                                 "they have."))
        return
    pause = held.PAUSE if calling[0] else held.UNTOLD[0]
    if name not in held.EACH and still_by_hand():
        by_hand = time.monotonic() + pause
        return
    if answer is None:
        answer = clicked_there(click_for(name, given) or asks_to(name, given))
    if not answer:
        raise ToolError("NOTHING WAS DONE. " + (said_no() if answer is False else "The user has to press a button for this, and nobody has yet. End your turn now: tell them what you want to do and why, and "
                                                f"that a question waits for them {f'on the page{its_address()}' if page.runs else 'in their program'}. After their next message call this again."))
    their_word = "Yes"
    if name not in held.EACH:
        by_hand, clicked_for = time.monotonic() + pause, (time.monotonic(), calling[0])


def its_address():
    """Where the page is, for an agent whose user has to open it. Not while somebody sees it: whoever has the address could press its buttons"""
    return f" ({page.url})" if page.runs and not page.watched else ""


def said_no():
    return "The user said no. Don't try another way: ask them in one sentence what they want instead."


def waits_for_yes(one):
    """The preview is on the page, and its button Make it is waited for as long as a program gives a tool time"""
    if page.scene != one["scene"] or not page.pages:
        page.show(one["scene"], how="address" if settings.of("preview") == "address" else "browser", picture=False)
    page.says(f"Your agent waits for you. Shall preview {one['number']} be made? Then press Make it.")
    progress.say(f"Waits for your click on Make it, at preview {one['number']}")
    until = time.monotonic() + held.WAITS
    while time.monotonic() < until and not (recipes.get(one["number"]) or {}).get("own") and not hold.on and not somebody_waits():
        time.sleep(0.2)


asked_now = 0  # the number of the question on the page
clicks = {}    # {its number: the button that they pressed}
choices = {}   # {the number of a choice between pictures: (its title, what the agent calls with the number that they take, how many there are, which of its arguments takes words about one of them, or "")}
undecided = ""  # the number of the one that they have not answered yet, see to_choose
waits_for = set()  # those of them for which a tool waits just now


def clicked_there(question):
    """Asks on the page, and waits -> True, False, or None if nobody has pressed anything"""
    global asked_now
    asked_now += 1
    number = str(asked_now)
    page.ask({"id": number, "title": "May your agent do this?", "text": question, "answers": [["yes", "Yes"], ["no", "No"]], "words": ""}, how=settings.of("preview"))
    progress.say("Waits for your click on the preview page")
    until = time.monotonic() + held.WAITS
    while time.monotonic() < until and number not in clicks and not hold.on:
        time.sleep(0.1)
    if not hold.on:
        page.ask(None)
    return {"yes": True, "no": False}.get(clicks.pop(number, None))


def pressed_there(ask, answer, words):
    """The user pressed a button of a question on the page, took one of several pictures, or used a switch"""
    if ask == "stop":
        if hold.answered(answer, words) and PAGE_SAID:  # a local agent's program listens there while it does nothing
            inbox.leave(words or held.ANSWERS.get(answer, words), PAGE_SAID)
    elif ask.startswith("offer "):
        if told := offers.answered(ask.removeprefix("offer "), answer):
            left_there(f"On the preview page: {told}")
        if page.question and page.question["id"] == ask:
            page.ask(None)
        page.switch()
    elif ask in choices and ask not in waits_for:  # they took their time, and the tool didn't wait so long
        title, then, _, changes = choices[ask]
        about = f"{changes}={json.dumps(words, ensure_ascii=False)}" if changes and words.strip() else ""
        if answer == "more":
            left_there(f"On the preview page the user wants others of {title!r}: make the same call once more{f', with {about}' if about else ''}.")
        else:
            left_there(f"On the preview page the user {f'wants number {answer} of {title!r} changed' if about else f'takes number {answer} of {title!r}'}: {then.format(', '.join(filter(None, [answer, about])))}")
    else:
        clicks[ask] = f"{answer}: {words.strip()}" if words.strip() else answer


def left_there(text):
    """What the user said or did on the page, for the next answer to the agent"""
    if PAGE_SAID:
        inbox.leave(text, PAGE_SAID)
    else:
        on_the_page.append(text)


def offered(name, given):
    """Beside a preview the page asks once whether a library shall help with it, if the user hasn't decided that yet, see offers.py -> a line for the agent, or "" """
    if fast_until or dry is not None or isinstance(session, rehearsal.OnStage) or not (card := offers.card(name, given)):
        return ""
    page.ask(card)
    return (f"\nOFFERED: {card['title']} {card['text']} " + ("The page asks the user, and you hear what they say there. Don't wait for it." if page.watched else "Ask them once, in your own words, together with your next question.")
            + f" After a yes in the chat: prefer({card['id'].removeprefix('offer ')!r}, \"on\").")


def choose(title, rows, then, more="", said="", changes=""):
    """Several pictures side by side on the page, of which the user takes one. rows: [(PIL.Image, what it is)], then: what the agent calls with the number, if they take it later than this waits, such as
    "imagine(take={})", more: the words of a button for others, said: what it is about, changes: the argument of that call which takes words about one of them, if they can have one changed
    -> ("2", "more", "2: a bigger head" to have the second one changed, "more: a curved blade" for others like that, or "" if nobody has said anything so far; what is to be told about the page)"""
    global asked_now, undecided
    how = settings.of("preview")
    if fast_until or dry is not None:
        return "", ""
    asked_now += 1
    undecided = ask = f"take {asked_now}"
    choices[ask] = title, then, len(rows), changes
    if how == "off":  # they see the pictures in the chat only, and may take one there
        return "", ""
    scene = stage_for().choice(title, rows, ask, more, bool(changes), said=said)
    _, told = page.show(scene, how="" if phone.on else how, picture=False)
    if phone.on or not (page.is_open or told):
        return "", "\n".join(phone.preview(scene)) if phone.on else ""
    waits_for.add(ask)
    try:
        progress.say("Waits until you take a picture on the preview page")
        until, before = time.monotonic() + held.WAITS, len(on_the_page)
        while time.monotonic() < until and ask not in clicks and len(on_the_page) == before and not hold.on:
            time.sleep(0.1)
    finally:
        waits_for.discard(ask)
    if answer := clicks.pop(ask, ""):
        undecided = ""
    return answer, told


def to_choose():
    """The choice between several pictures that the user has not answered yet, for a client whose program hears their words before a model does: small models hang "the second picture" on a wall.
    -> {"title", "then": what is called with the number, "of": how many, "changes": the argument of that call for what shall be different about it, if it can be changed} or {}"""
    return {key: value for key, value in zip(("title", "then", "of", "changes"), choices[undecided]) if value != ""} if undecided in choices else {}


def went_on(name):
    """This tool is called now. They took one with it or want others, or something is made without that: then "the second one" means something else"""
    global undecided
    if undecided in choices and (choices[undecided][1].startswith(f"{name}(") or may_be_step(name)):
        undecided = ""


def answered_there(word):
    """What the user answered when their program asked them how it goes on after a stop"""
    if theirs := answer_of(word):
        hold.answered(next(key for key, text in held.ANSWERS.items() if text == theirs), word.data.words)


def unsaved():
    """Whether something stands in the toolset that is not in the module's file yet"""
    with contextlib.suppress(Exception):
        return session.desktop.form()["title"].rstrip().endswith("*") is True
    return False


def step_begins(name, own, given):
    """Keeps how the module is now, if this call may change it"""
    if in_steps.get() or isinstance(session, rehearsal.OnStage) or not (module := its_module()) or changes_nothing(name, given, own):
        return
    one = recipes.get(given.get("number") or 0) if name == "make_it" else None
    theirs = False
    if isinstance(session, Driver) and not step_before.goes_on(module):  # what is not saved now, the user has done in the toolset: a step of ours will save it along with its own work
        theirs = unsaved()
    with contextlib.suppress(OSError):  # no room, or somebody reads it: then this step has no way back of its own, and the backups are there
        step_before.begins(module, f"preview {one['number']}, {one['title']}" if one else rehearsal.in_short(name, given), one["number"] if one else 0, theirs)


def step_ended():
    """After each call. While everything is stopped, the question on the page then knows which step can be taken back"""
    if isinstance(session, rehearsal.OnStage) or not (module := its_module()):
        return
    with contextlib.suppress(OSError):
        step_before.ended(module)
    if hold.on:
        stop_on_page()


def stop_told():
    """What was stopped, and what can be taken back, in words for the user"""
    step = step_before.there(its_module())
    return (f"You stopped everything{f', in the middle of: {hold.during}' if hold.during else ''}. Nothing goes on until you have said how."
            + (f" The last step that changed your module: {step.told}. Before it the module was as at {time.strftime('%H:%M', time.localtime(step.when))}." if step else ""))


def stop_on_page(_=None, how=""):
    """The question how it goes on lies over an open page until it is answered. how: as in Browser.ask"""
    with page.turn:  # what is so now, and not when somebody began to wait for the page
        step = step_before.there(its_module()) if hold.on else None
        page.ask({"id": "stop", "title": "Stopped", "text": stop_told(), "answers": [[key, text] for key, text in held.ANSWERS.items() if key != "back" or step],
                  "words": "What shall be different? (if you like)"} if hold.on and not hold.word else None, how)


def meanwhile(do):
    """Does this in a thread of its own, so nobody waits for it"""
    threading.Thread(target=do, daemon=True).start()


hold.hears.append(lambda _: meanwhile(stop_on_page))  # the page may be drawing something large, and whoever pressed the key waits for the tone


def beside_all(own, given, permission, call):
    """A tool that only thinks or waits, for the local model or for somebody at work. The others go on meanwhile, and it touches neither the module nor a window"""
    name = own.do.__name__
    if drafts.who.get():
        raise ToolError(f"{name} isn't for helpers. Do your own task.")
    late = holds(name, given)
    with progress.told_to(far(call)), within(name):
        try:
            allowed_now(name, given, permission)
            answer = own.do(**given)
        except Exception as err:
            raise ToolError(why_not(err)) from err
    with lock.if_free() as free:
        said = late + (heard() if free else "")
    return [*answer, said] if said and isinstance(answer, list) else f"{answer}{said}" if said else answer


def with_the_nearest(answer, given):
    """An answer that lost words, and behind it what the game has nothing of and what comes nearest, see nearest.py"""
    said = answer if isinstance(answer, str) else "\n".join(one for one in answer if isinstance(one, str)) if isinstance(answer, list) else ""
    lost = [*itertools.chain(*lost_in(said)), *nearest.unused_in(said)] if re.search(r"Not used|Not understood|did not use|No shape is known", said) else []

    def names():
        with contextlib.suppress(Exception):  # without a module nobody knows them, and then all are named
            own, haks = own_files(), tuple(module_haks())
            return {row["path"][-1].lower() for kind in ("item", "creature") for row in palette.rows(kind, own, haks)}
    more = [line for line in nearest.told(lost, json.dumps(given, default=str, ensure_ascii=False), names) if line not in said] if lost else []
    return answer if not more else [*answer, "\n".join(more)] if isinstance(answer, list) else "\n".join([answer, *more])


CODE = {"code", "changes", "scripts"}  # what is written into a script as it is: colors in its texts are found there, see colortext.in_script


def color_in_words(answer):
    """An answer with every color in it as words: nobody can read the game's own signs for it, or write them again"""
    if isinstance(answer, str):
        return colortext.read(answer)
    return type(answer)(map(color_in_words, answer)) if type(answer) in (list, tuple) else answer


in_steps = contextvars.ContextVar("in_steps", default=False)  # whether do_steps calls, which has the lock already


def tool(fn, library=None):
    """One action at a time, with errors the model can actually read. Every tool is read again in every talk, so what comes after an empty line in its description
    is only given by guide(its name). library: whose it is, None: the engine's"""
    own = next((one for one in library.tools if one.do is fn), None) if library else None
    sheet, names = library.sheet(own) if own else None, list(inspect.signature(fn).parameters)
    usual = {name: one.default for name, one in inspect.signature(fn).parameters.items() if one.default is not one.empty}

    @functools.wraps(fn)
    def run(*args, permission=None, word=None, call=None, **kwargs):
        global fast_until, calling, vouched, doing, at_work, their_word
        given, in_color = colortext.named({name: value if name in CODE else colortext.within(value) for name, value in {**dict(zip(names, args)), **kwargs}.items()})
        given |= {key: filenames.as_one(given[key]) for key in ("who", "what") if isinstance(given.get(key), str) and ".glb" in given[key]}
        at_work = time.monotonic()
        went_on(fn.__name__)
        if own and own.beside:
            return beside_all(own, given, permission, call)
        with contextlib.nullcontext() if in_steps.get() else lock, progress.told_to(far(call)), read_once(), within(fn.__name__), one_step(fn.__name__, given, call):
            helper, begun, late = drafts.who.get(), time.time(), ""  # helper: it isn't the user's agent who calls, see drafts.py. late: what the user said after a stop, if nobody may have heard it
            calling, vouched = (calling, vouched) if helper else (told_along(call), said_along(call))
            if not helper:
                if fn.__name__ == "resume":
                    answered_there(word)
                late = holds(fn.__name__, given)
                doing = "" if fn.__name__ in held.STILL else rehearsal.in_short(fn.__name__, given).strip()
                step_begins(fn.__name__, own, given)
                if not in_steps.get():
                    is_here(present.in_words(fn.__name__, given, {fn.__name__: own.doing} if own and own.doing else None), calling[1])
            late += "" if helper else read_anew()
            if fast_until and time.time() > fast_until:  # it was forgotten: the next request starts at the normal pace
                set_pace(False)
            if fn.__name__ in TAGGED and flags.mentioned(given):  # "next to my 3rd tag"
                if doubt := phone.doubt(flags.numbers(given)):
                    raise ToolError(doubt)
                try:
                    given = flags.read({**usual, **{name: copying.deepcopy(value) for name, value in given.items()}}, DATA / "stage", fn.__name__ == "make_person", height_of)
                except ValueError as err:
                    raise ToolError(f"{err}{phone.unread() if 'There is no tag' in str(err) else ''}") from None
            known = slips.Deaf if themselves else mishaps()
            given, meant_so = known.meant(fn.__name__, given)
            worlds.begin(lambda: str(given.get("name" if fn.__name__ == "new_area" else "area") or (session.front_area() if session else "") or ""))
            dialogs, files, only_shown = {}, {**own_files()} if may_be_step(fn.__name__) and not helper else {}, None

            def do(given=given):
                place = None if isinstance(session, rehearsal.OnStage) else place_first(fn.__name__, given)
                if place:  # and nobody wants to see it first
                    try:
                        first("new_area", **place)
                    except (ToolError, ValueError, RuntimeError):  # the words don't say what kind of place it is: then the tool asks, as ever
                        place = None
                try:
                    with footprint.by(library):
                        answer = fn(**{k: area_file(v) if k in ("area", "to_area") else copying.deepcopy(v) for k, v in given.items()})
                except (ToolError, ValueError) as error:
                    if not place:
                        raise
                    raise ToolError(f"{error}\n{place['name']} was not there, so the engine made it first. It stays; the rest was not done.") from error
                if not place:
                    return answer
                told = f"{place['name']} was not there, so the engine made it first."
                return f"{told}\n{answer}" if isinstance(answer, str) else [told, *answer] if isinstance(answer, (list, tuple)) else answer

            if isinstance(session, Driver) and not helper:
                session.call = session.call[0] + 1, fn.__name__
                if left_open:
                    tidied({**dialogs_open()}, fn.__name__)
                dialogs = dialogs_open() if fn.__name__ in JOBS else {}
            try:
                if why := wants_windows(fn.__name__):
                    raise ToolError(why)
                allowed_now(fn.__name__, given, permission)
                their_word = answer_of(word)
                try:
                    answer = drafted(helper, fn.__name__, given, do) if helper else (only_shown := shown_first(fn.__name__, given, do)) or clicked_first(fn.__name__, given, own, word) or \
                        in_whole(lambda: in_one_trip(fn.__name__, given) or done_and_handed_on(fn.__name__, given, do))
                except Exception as err:
                    if helper or hold.on or not (anew := started_anew(fn.__name__, begun)):
                        raise
                    if not anew[1]:
                        raise ToolError(f"{err}{anew[0]}") from err
                    answer = do()  # nothing of it is in the module yet, so it is done once more, in a toolset that is whole
                    note = f"\n(On the way {brief_of(err)}{anew[0]} This was then done again, from the beginning.)"
                    answer = [*answer, note] if isinstance(answer, list) else f"{answer}{note}"
            except Exception as err:
                if not helper:
                    if isinstance(session, Driver) and not session.halted and not hold.on and fn.__name__ in JOBS:
                        tidied(dialogs, fn.__name__)
                    follow_along(given)
                    if not hold.on and stopped_there():
                        hold.begin(doing)
                    if hold.on and fn.__name__ != "resume":  # no fault of anybody, and nothing to try again
                        raise ToolError(f"{why_not(err)}\n{hold.refusal()}") from err
                raise ToolError(with_the_nearest(why_not(err), given) + known.failed(fn.__name__, given, err) + late + ("" if helper else heard())) from err
            finally:
                if calm := getattr(session and session.desktop, "calm", None):
                    calm()
                if not helper:
                    doing, at_work = "", time.monotonic()
                    step_ended()
                    if not in_steps.get():
                        is_here()
            if isinstance(session, Driver) and session.last_save > begun and not (helper or hold.on or in_steps.get()):
                with contextlib.suppress(Exception):  # the work is done and saved. What fails here comes with the next call
                    jobs().give_back()
            if fast_until:
                fast_until = time.time() + FAST_IDLE
                if own and own.looks is not True and isinstance(answer, (list, tuple)):  # nobody looks at what a maker shows then
                    answer = "\n".join(one for one in answer if isinstance(one, str))
            said = meant_so + (f"\nIn color: {', '.join(colortext.read(colortext.colored(name)) for name in in_color)}." if in_color else "") + known.went(fn.__name__, given, answer) + late + ("" if helper else heard() + saved_by_itself())
            said += in_the_world(given, fn.__name__ in JOBS or fn.__name__ == "preview" or bool(own and own.whole))
            if not only_shown and not helper:
                said += caught_up(fn.__name__, given)
                if may_be_step(fn.__name__):
                    said += "".join(f"\n{line}" for line in others_there(fn.__name__, files, own_files()) if not (line in heeded or heeded.add(line)))
                    remember(fn.__name__, given, files, answer if isinstance(answer, str) else "\n".join(one for one in answer if isinstance(one, str)))
                follow_along(given)
            said += "" if helper else phone.news(hurry=bool(fast_until)) + goes_on_beside() + offered(fn.__name__, given)
            at_hand()
            count_again()
            if not helper:
                step_ended()  # it may have been saved in between, just now
                said += f"\n{hold.refusal()}" if hold.on else ""  # they pressed it while this was done, and it came to its end
            if said:
                answer = [*answer, said] if isinstance(answer, list) else f"{answer}{said}"
            return color_in_words(with_the_nearest(answer, given))
    along = {"call": Context}  # what the server itself gives along, never the model
    if names:
        along["permission"] = asks_first(fn)
    if fn.__name__ == "resume" or fn.__name__ not in held.FREE | held.STILL and not (own and (own.looks is True or own.beside)):
        along["word"] = asks_them(fn)
    before = inspect.signature(fn)
    run.__signature__ = before.replace(parameters=[*before.parameters.values(), *(inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, annotation=what) for name, what in along.items())])
    run.__annotations__ = {**fn.__annotations__, **along}
    words, _, more = inspect.getdoc(fn).replace("{places}", ". ".join(f"{where}: {place.about}" for where, place in reference.PLACES.items())).partition("\n\n")
    if more:
        MORE[fn.__name__] = f"# {fn.__name__}\n{words}\n\n{more}"
    hint = f"guide('{fn.__name__}')"
    mcp.tool(description=words + (f"\nMore: {hint}." if more and hint not in words else ""), structured_output=False, meta=sheet)(run)
    made = mcp._tool_manager.get_tool(fn.__name__)
    made.parameters = slim(made.parameters)
    return fn


WHOLE = {"place", "shape_terrain", "set_properties", "edit_blueprint", "new_area", "link_areas", "write_conversation", "write_script", "change_script", "make_script", "compile_script"}  # they need no window that somebody opened before
JOBS = WHOLE | {"make_person", "make_thing", "furnish", "make_sound", "build_into", "area_map", "save_module"}


def in_the_world(given, makes):
    """What the palette of the user's world decided in this step, and, if it makes something, what of the wish never belongs there"""
    out = [worlds.told()]
    if makes and (world := worlds.now()):
        words = " ".join(str(value) for name, value in given.items() if name not in ("area", "to_area", "next_to", "hak", "code", "script", "tag", "to_tag", "permission", "user_said"))
        out += [f"NOTE: in this world there is never {text!r}, so the user said, and here is {word!r}. Did they ask for it just now? Then it is right. Else change it." for text, word in world.against(words)]
    return "".join(f"\n{line}" for line in out if line)


def goes_on_beside():
    """What libraries have to tell of what goes on beside this talk, such as a helper at work"""
    out = []
    for news in shelf.NEWS:
        with contextlib.suppress(Exception):  # it is only news: the answer counts
            out.append(news())
    return "".join(f"\n{line}" for line in out if line)


def windowless():
    """The editor that has the module open, if it has no windows. Of what is only shown there is none"""
    return editor if (editor := getattr(session, "editor", None)) and not editor.windows else None


def wants_windows(name):
    """Why a tool that works in windows can't be used in the open module. Nothing: it can"""
    return editor.refuses(name) if (editor := windowless()) else ""


def halts(err):
    """Whether the user has stopped it, and it is no fault. A job may have put what it had made until then around that"""
    while err and not isinstance(err, Halted):
        err = err.__cause__
    return bool(err) or hold.on or stopped_there()


def parts_of(err):
    """All that a job says which was stopped or failed on its way, on one line: what it had made until then stands in it"""
    return " ".join(str(err).split())[:900]


def brief_of(err):
    """The first line of what went wrong"""
    text = str(err).split("\n")[0]
    return text[:1].lower() + text[1:400] if text[:4] != "THE " else text[:400]


def dialogs_open():
    """{handle: when} of the toolset's own dialogs, without its main window and its questions"""
    see = getattr(session and session.desktop, "windows", None)
    return {one["hwnd"]: time.time() for one in see() if one["class"].startswith("Tdlg")} if see else {}


def tidied(before, name):
    """A whole job that failed leaves no window open behind which nothing else can be done: small models never find out of it. before: the dialogs that were open when it began. Those are the
    user's or belong to a tool that works in windows, and stay. If the toolset is still busy, this is done when the next whole job begins"""
    if name not in JOBS:
        left_open.clear()  # somebody works in it now
        return
    left_open.update({hwnd: when for hwnd, when in dialogs_open().items() if hwnd not in before})
    with contextlib.suppress(RuntimeError, ValueError, KeyError):
        for _ in range(5):
            there = dialogs_open()
            for hwnd in [one for one, when in left_open.items() if one not in there or time.time() - when > 300]:
                del left_open[hwnd]
            if not left_open or session.desktop.form()["hwnd"] not in left_open or session.question():
                break
            session.act("button", {"text": "Cancel"})


left_open = {}  # {the handle of a dialog that a failed job left: when}


def started_anew(name="", begun=0.0):
    """When the toolset is damaged or has ended by itself, it is stopped and started again with the module as it was saved last -> (what to say about it, whether the
    tool that was in work since begun can be done again), or None if it is whole"""
    drv = session
    if not (drv and getattr(drv, "damaged", None)) or drv.halted:
        return None
    before = [tool for call, tool in drv.done.items() if call != drv.call[0]]
    try:
        if drv.desktop.ended() is None:
            drv.desktop.stop()
        text = open_again(drv.module)
        if (asked := now().question()) and "did not close properly" in asked[1]:  # its own copy of the damaged session: the saved module counts
            now().act("button", {"text": "No"})
            text = finish_opening()
    except Exception as err:
        return f"\nIt could not be started again: {err}. {drv.module.name} is whole, as it was saved at {drv.saved_at()}.", False
    now().call = drv.call
    back = " " + now().opening_mended if now().opening_mended else ""
    again = name in WHOLE and not before and (drv.last_save <= begun or drv.safe_point == drv.last_save) and time.time() - begun < 300
    lost = "" if again else f" What came after that is to be done again: {', '.join([*before, name])}."
    return f"\nIT WAS STARTED AGAIN: {drv.module.name} is open as it was saved at {drv.saved_at()}.{back}{lost}", again


staying = None  # the module that is opened itself, not a copy of it: the one that was open a moment ago


def open_again(module, had=None):
    """The same file as before, also when it is a new module of the user's own that has no copy. had: how it was open, if that goes on"""
    global staying
    staying = module
    try:
        said = open_module(str(module))
    finally:
        staying = None
    if isinstance(had, byfiles.Open) and isinstance(session, byfiles.Open) and session.module == had.module:
        session.goes_on(had)
    return said


def saved_or_loose(drv):
    """Saves before the toolset is closed -> ("" or why that didn't work, None). Without an area it never works: then ("", {name: bytes}) of what isn't in the file yet, for that goes into the closed one"""
    good, why = drv.save()
    return ("" if good else why, None) if good or not popups.without_area(why) else ("", handover.loose(drv.module, drv.check.files()))


def reopened(between=None):
    """Saves, and starts the toolset anew with the same module, for some things it can only do once. between: what is to be done while it is closed -> the new session"""
    drv = now()
    why, loose = ("", None) if drv.nothing_to_save(0.4) else saved_or_loose(drv)
    if why:
        raise RuntimeError(why)
    drv.desktop.close(loose is None)
    for _ in range(40):
        if drv.desktop.ended() is not None:
            break
        time.sleep(0.1)
    if loose:
        handover.into_module(drv.module, loose)
    fault = None
    try:
        if between:
            between()
    except Exception as err:  # noqa: BLE001  the user has their module open again in any case
        fault = err
    open_again(drv.module)
    session.rooms = drv.rooms
    if fault:
        raise fault
    if now().opening:
        raise RuntimeError("The toolset was started anew, but isn't ready yet. Use wait and look, then do this again")
    return now()


fast_until, FAST_IDLE = 0, 180


def set_pace(on):
    global fast_until
    fast_until = time.time() + FAST_IDLE if on else 0
    if session:
        session.desktop.fast = on


def saved_by_itself():
    """Saving often must not depend on a model remembering it."""
    try:
        if session and session.save_often():
            return "\n(Saved in between, so nothing gets lost.)"
        trouble, moved, session.save_trouble, session.moved = getattr(session, "save_trouble", ""), getattr(session, "moved", ()), "", ()
        return "".join(f"\n{one}" for one in moved) + (f"\n(NOT SAVED in between: {trouble})" if trouble else "")
    except Exception:  # it will be tried again after the next step
        return ""


def follow_along(given):
    """A preview page that is open shows what was just saved. given: what the tool was called with"""
    if phone.on and fast_until:  # nobody sits at the PC, and the phone gets one picture at the end
        return
    try:
        follower.after(session, str(given.get("area") or ""), module_haks)
    except (OSError, RuntimeError):  # it is being saved just now: the next step shows it
        pass


def area_file(name):
    """An area's file name, also from the name people see. Anything else stays as it is: the tool then says what is wrong."""
    try:
        areas = now().areas()
        if name and str(name).lower().removesuffix(".are").strip() not in areas:
            return whereto.area_called(name, {a: colortext.plain(str(session.check.fields(f"{a}.are", "Name"))) for a in areas}) or name
    except Exception:
        pass  # no module is open, or it can't be read right now
    return name


presence = present.Here(DATA)  # who this server works for, for our own toolset


def boxes():
    """Where the user's words lie: for whoever comes first, and for this agent alone"""
    return DATA / "inbox", PAGE_SAID or presence.box


def is_here(does="", client=""):
    """Tells our own toolset who works here, and at what. Whoever only has this server started and never calls isn't at work"""
    if not presence.serves or os.environ.get("AURORA_HAND") == "1" or not (client or presence.about):
        return
    presence.says(does=does, module=module.stem if (module := its_module()) else "", **({"name": present.called(client), "model": os.environ.get("AURORA_ITS_MODEL", "").split(" ")[0]} if client else {}))


def listens():
    """From now on somebody works with this server: a test or a kept result that only calls its tools tells nobody. A local agent hears its box from the beginning, also while it does nothing"""
    presence.serves = True
    if PAGE_SAID:
        presence.box = PAGE_SAID
        presence.says(name="Local agent", model=os.environ.get("AURORA_ITS_MODEL", "").split(" ")[0], wakes=True, does="")


def heard():
    """What the user left since the last answer, with tell.cmd or in our own toolset"""
    said = [*(text for box in boxes() for text in inbox.take(box)), *(on_the_page.pop(0) for _ in range(len(on_the_page)))]
    return "".join(f"\n\nTHE USER SAYS, WHILE YOU WORK: {text}" for text in said) + (
        "\nIf this is about the open module: adjust before your next step and keep what is already right. If it is about "
        "something else: finish this step, save_module, and answer that apart from this work." if said else "")


def none_open(for_what=""):
    """What to do when no module is open. A small model takes this word by word, so it holds the very calls"""
    there = []
    with contextlib.suppress(OSError):
        folder = Path(environ.resolve_alias(environ.Alias.MODULES))
        there = [file.stem for file in sorted(folder.glob("*.mod"), key=lambda file: -file.stat().st_mtime) if not file.stem.endswith("_agent")]
    return (f"No module is open. Did the user name one? open_module(\"ITS NAME\"){' (there are: ' + ', '.join(there[:12]) + ')' if there else ''}. They named none and want something new: "
            f"open_module(\"{newmodule.named(for_what, 'my_module')}\", create=true) makes a new one. Then call this again.")


def now() -> editors.Session:
    ends_here()  # every part of a long plan comes by here
    if session is None:
        raise ToolError(none_open())
    return session


def picture(image, limit=700_000):
    """JPEG small enough for clients that cap tool results at about 1 MB."""
    for quality in (88, 75, 60, 40):
        buf = io.BytesIO()
        image.save(buf, "JPEG", quality=quality)
        if buf.tell() <= limit:
            break
    return Image(data=buf.getvalue(), format="jpeg")


eyes, calm = seen.Eyes(), False  # calm: no pictures, for what is done was looked at before


def windows():
    """[(number, box in the picture)] of what the toolset has open"""
    desk = now().desktop
    return [(win["hwnd"], tuple(desk._box(win["rect"]))) for win in desk.windows()]


def shown(text, pause=0.4, near=False):
    """The answer to an action: what was done, any question the toolset asks now, and a picture of what changed."""
    if isinstance(session, rehearsal.OnStage) or session and not session.editor.windows:
        return [text]
    fast = getattr(session.desktop, "fast", False) if session else False
    time.sleep(0.05 if fast else pause)
    try:
        if waiting := now().question():
            text += "\n" + popups.describe(waiting)
        text, now().news = "\n".join([text, *now().news]), []
        if about := getattr(now().desktop, "about_file_window", str)():
            text += "\n" + about
        if fast or calm:
            return [text]
        desk = now().desktop
        getattr(desk, "at_rest", int)()
        parts, words = eyes.news(desk.screenshot(), windows(), getattr(desk, "view_box", lambda: None)(), near)
        return [f"{text}\n{words}".strip(), *(picture(part) for part, _ in parts)]
    except Exception as err:
        return [f"{text}\n(No picture: {err})"]


def act(name, near=False, **data):
    number = now().act(name, data)
    return shown(f"Done (action {number}).", near=near)


def checked(result):
    passed, why = result
    if passed:
        now().memory.mark_verified()
    return ("PASSED: " if passed else "FAILED: ") + why


# ---- session ----------------------------------------------------------
@tool
def guide(topic: Topic | str) -> str:
    """How to do one kind of task. Read 'start' first; it also lists saved skills and notes. A tool's name gives all about it, 'study' the long lessons."""
    topic = oldnames.today(topic.strip().lower(), tools=mcp._tool_manager._tools)[0]
    if topic.startswith("fault"):
        return about_fault(topic[5:].strip(" :"))
    if re.match(r"study\b", topic):
        return study.told(topic[5:].strip())
    if topic.startswith("pitfalls "):  # of these tools only, in short: a local agent asks for those it has in front
        return "\n".join([*mishaps().lines({*topic.split()[1:]}, 4, 450), *traps_of(topic.split()[1:])]) or "(none so far)"
    if topic == "who":  # which library does what
        return shelf.who(sorted((one.name for one in mcp._tool_manager.list_tools() if one.name in STEPS and not library_tool(one.name)), key=lambda name: name != "new_area"))
    if topic in MORE:
        return "\n".join([MORE[topic], *traps_of([topic])])
    if topic not in GUIDES:
        if known := mcp._tool_manager.get_tool(topic):
            return known.description
        raise ToolError(f"There is no guide {topic!r}. There are: {', '.join(GUIDES)}, and one for each of {', '.join(sorted(MORE))}.")
    text = shelf.without_notes(shelf.guides().get(topic, HERE / "guides" / f"{topic}.md").read_text("utf-8")).replace("{libraries}", shelf.listed()).replace("{strongest}", shelf.strongest()).replace("{workspace}", str(allowed.WORKSPACE))
    if topic == "colors":
        return text.replace("{color_names}", ", ".join(colortext.NAMED)).replace("{color_styles}", ", ".join(colortext.STYLES))
    if topic == "pitfalls":
        often = sorted([(entry["times"], book.line(sign, entry)) for book in (logbook(),) for sign, entry in book.seen.items()] + [(row["times"], line) for row, line in mishaps().told_of()], key=lambda one: -one[0])[:5]
        title, _, text = text.partition("\n")
        text = title + "\n## What went wrong most often on this computer\n" + ("\n".join(line for _, line in often) or "(Nothing so far.)") + "\n\n" + text
        return text.replace("{types}", pitfalls.kinds()) + "\n## Seen on this computer\n" + ("\n".join(logbook().lines()[:30]) or "(No fault so far.)")
    if topic == "start" and (who := windowless() if session else its_editor()[0]) and not who.windows:
        title, _, text = text.partition("\n")
        text = (f"{title}\n**Here {who.title} builds, and not the Aurora toolset: {who.about}.** So leave out guide windows, and all that clicks, types or reads forms: those tools are refused, and say what to "
                f"call instead. Everything else below is the same.\n{text}")
    if topic == "start":
        from skills import Memory
        memory = session.memory if session else Memory(DATA)
        text += f"\n# Saved scripts and skills\n" + "\n".join([*map(ownscripts.told, scripts().all().values()), *([memory.catalog()] if memory.skills or not scripts().all() else [])]) + f"\n\n# Notes from earlier sessions\n{memory.notes() or '(none yet)'}"
    if longer := study.about(topic):
        text = f"{text.rstrip()}\n\nLonger, with a worked example: guide('study {longer}')."
    return text


@functools.cache
def slips_in(path):
    return slips.Slips(path, known_about, lambda: web_kept().helped())


def mishaps():
    """The calls that were refused or did nothing on this computer, and what worked instead"""
    return slips_in(DATA / "pitfalls.json")


def traps_of(tools):
    """What libraries say about how one goes wrong with these tools"""
    return [f"- {name}: {library.traps[name]}" for library in shelf.SHELF.values() for name in tools if name in library.traps]


def logbook():
    """The faults of the toolset that came up on this computer"""
    return session.pitfalls if session else pitfalls.Logbook(DATA / "pitfalls.json", pitfalls.Library(DATA / "known_faults.json", functools.partial(online.fetch, what="faults")))


def about_fault(words):
    """All that is known here about a fault of the toolset, and what others have written about it, if the user allows to look"""
    book, trouble = logbook(), ""
    try:
        allowed.online("faults")
    except allowed.NotAllowed as err:
        book, trouble = pitfalls.Logbook(book.path, None, book.built), f"\nNot looked up on the internet: {err}"
    try:
        text = book.explained(words)
    finally:
        allowed.stay_offline(what="faults")
    if text:
        return text + trouble
    raise ToolError(f"No fault {words!r} came up here. Give its whole message, such as guide(\"fault Access violation at address ...\"), or none for the last one." + (
        "" if book.seen else " So far there was none."))


def area_list():
    drv = now()
    named = []
    for area in drv.areas():
        root = drv.check.fields(f"{area}.are")
        named.append(f"{area} ({root.get('Name', '')}, {root.get('Tileset') or 'no tileset'}, {root.get('Width', 0)} x {root.get('Height', 0)} tiles)")
    return f"{len(named)} areas: " + ", ".join(named) + "." if named else "It has no areas yet."


def module_path(module):
    path = Path(module).expanduser()
    if path.suffix.lower() != ".mod":
        path = path.with_name(path.name + ".mod")
    path = path.with_name(allowed.as_trial(path.name))
    place = path if path.is_absolute() else Path(environ.resolve_alias(environ.Alias.MODULES)) / path
    allowed.opened(module if path.is_absolute() else place, write=True)
    return place


def its_editor(runs=False):
    """The program that is taken for the next module -> (it, why it isn't the one that the user wants, if so). runs: it is open already"""
    try:
        return editors.chosen(settings.of("editor"), runs)
    except LookupError as err:
        raise ToolError(str(err)) from None


def set_aside(editor):
    """Another module comes, or another editor: what is open in one without windows is saved and closed, for that takes no time. -> what to say about it"""
    if session.editor.windows:
        if session.editor is not editor and session.editor.shows(session):
            raise ToolError(f"{session.module.name} is still open in {session.editor.title}, and now {editor.title} is wanted. close_toolset(keep_changes=true) closes it, then call this again.")
        return ""
    try:
        session.editor.closed(session, True)
    except RuntimeError as err:
        raise ToolError(f"{session.module.name} is still open, and couldn't be saved: {err}. close_toolset(keep_changes=false) lets go of it, then call this again.") from None
    return f" {session.module.name} was saved and closed before."


@tool
def open_module(module: str, create: bool = False, attach: bool = False, use_real_mouse: bool = False, back_to: str = ""):
    """Start the toolset. module is a path, or a name in the modules folder. Works on a copy called NAME_agent.mod.
    back_to="20 minutes" (or "14:30", "last"): that copy as a backup of then has it. "undo", "redo": one step, with editor files.
    create=true makes a new, empty module of that name, when the user wants a new one or named none. Then new_area.
    attach=true: a toolset that has the copy open already.
    use_real_mouse=true takes over the user's mouse and keyboard: only when they agreed to it. Normally they keep theirs."""
    global session
    path, before = module_path(module), ""
    if back_to.strip().lower() in ("undo", "redo"):
        return one_back(path, back_to.strip().lower())
    if back_to:
        return taken_back(path, back_to)
    beside = not attach and not create and os.environ.get("AURORA_HAND") != "1" and page.window.has(path)  # the user has it open in our own toolset: then both work on its files, and nobody writes over the other
    editor, instead = (session.editor, "") if session and path == staying else (next(one for one in editors.EDITORS if one.name == "files"), "") if beside else its_editor(attach)
    if create:
        if session and session.module == path and session.editor.shows(session):
            return shown(f"{path.name} is made and open already. Go on there.", 0)
        if path.exists() or path.with_name(f"{path.stem}_agent.mod").exists():
            raise ToolError(f"There is a module {path.stem} already. open_module(\"{path.stem}\") opens it. For a new one take another name, such as {free_name(path)!r}.")
        target = path
    elif attach:
        target = path if path.stem.endswith("_agent") else path.with_name(path.stem + "_agent.mod")
        if not target.exists() and path.exists() and newmodule.ours(path, DATA):
            target = path  # made here and still open under its own name
        if not target.exists():
            raise ToolError(f"{target} doesn't exist, so it can't be the open module")
    else:
        target = path
    if session and not create and not attach:
        ours = path.stem.removesuffix("_agent") == session.module.stem.removesuffix("_agent")
        if ours and (session.editor is editor or instead) and session.editor.shows(session):  # instead: nobody asked for the other editor, so what is open stays where it is
            return shown(f"{session.module.name} is still open, with everything as you left it. Go on there.{known_of_it()}", 0)
    if session and not attach:
        before = set_aside(editor)
    if not attach:
        if editor.running():
            raise ToolError("The toolset is already open. Ask the user to save and close it, or use attach=true if it "
                            "has the _agent copy open.")
        if other := next((one for one in editors.EDITORS if one is not editor and one.holds(path if path.stem.endswith("_agent") or path == staying else path.with_name(f"{path.stem}_agent.mod"))), None):
            raise ToolError(f"{other.title[0].upper()}{other.title[1:]} has the agent's copy of {path.stem} open, and would write over what is done here as soon as it saves. Ask the user to close it there, "
                            "then call this again. Nothing was changed.")
        if path == staying:
            back_up(path, DATA / "backups")
            mended = copies.put_right(target, DATA / "backups")
        elif not create:
            mine = Original(path, DATA, OPT_OUT)
            fresh = not mine.copy.exists()
            target = working_copy(path, DATA / "backups")
            mended = copies.put_right(target, DATA / "backups")
            if fresh:
                mine.remember(original=stamp(mine.original))
        if create:
            newmodule.make(target, DATA)
        guests.let_go(DATA / "backups")
        pictures_of.tidy(PREVIEWS)
    progress.say(f"{editor.title[0].upper()}{editor.title[1:]} opens {target.name}")
    broken = () if attach or create else sorted(copies.flaws(target))
    if any(not one.endswith((".are is missing", ".git is missing")) for one in broken):  # nothing opens that. An area that lacks a file may open, with a box of the toolset
        raise ToolError(f"{target.name} can't be opened: {'; '.join(broken[:4])}. triage(module=\"{path.stem}\") says what is still whole in it and what mends it. Nothing was opened.")
    try:
        colortext.called.clear()  # those are the names of another module
        session = editor.opened(target, DATA, attach=attach, mouse=use_real_mouse)
    except editors.NotThere as err:
        raise ToolError(str(err)) from None
    session.editor = editor  # also of one that is made from another and forgot to say so
    if attach:
        back_up(target, DATA / "backups")
    session.anew, session.opening_mended = reopened, "" if create or attach else mended
    session.desktop.fast = bool(fast_until)
    waits = wish and wish.steps and wish.module is None  # a thing that was shown before there was a module
    note = f"Made {target.name}, a new and empty module of the user's own.{'' if waits else ' Make its first area now, with new_area.'}" if create else f"Working on {target.name}."
    if not create and path != target and path.exists() and path.stat().st_mtime > target.stat().st_mtime:
        note += f" WARNING: {path.name} was changed after this copy was made; tell the user the copy lacks those changes."
    if session.opening_mended:
        note += f" WARNING: {session.opening_mended} Tell the user."
    if broken:
        note += f" WARNING: {'; '.join(broken[:4])}. triage() says what mends it."
    if instead:
        note += f" {instead} Tell the user."
    if not editor.windows:
        note += (f" It is open in {editor.title}, so there is nothing to click: each tool that needs a window is refused, and says what to call instead. look, area_map and preview draw the area. "
                 "Each step is saved at once.")
    if beside:
        note += " The user has it open in their own toolset, too: what you show and make appears there, and what they change by hand is told to you before your next step."
    note += before
    if not session.desktop.takes_mouse and not session.desktop.shielded:
        note += " The toolset may briefly move the user's pointer; it is put back at once."
    if use_real_mouse:
        return shown(f"{note} It may still be loading: use wait and look until it is ready.", 2)
    session.opening = note
    return finish_opening()


def world_told():
    """What is known of the world that the open module belongs to, for the beginning of a talk"""
    if known := worlds.read(session.module.stem):
        return f"\nWhat the user said about its world. The tools take from it what a wish leaves open:\n{known.short()}"
    return "\nNothing is known of its world yet. When the user tells what kind of world it is or how things shall look in it, keep that with world()."


def known_of_it():
    """What a talk should know about the open module: its world, and what libraries know of it"""
    out = [world_told(), settings.not_understood()]
    for opened in shelf.OPENED:
        with contextlib.suppress(Exception):  # the module is open, whatever becomes of that
            out.append(opened())
    return out[0] + "".join(f"\n{text}" for text in out[1:] if text)


def free_name(path):
    return next(name for n in range(2, 1000) if not path.with_name(f"{(name := f'{path.stem}_{n}')}.mod").exists() and not path.with_name(f"{name}_agent.mod").exists())


def one_back(path, way):
    """Undoes the last step in the module that is open, or does it again. Only what works on files alone knows each step"""
    if not session or session.module.stem.removesuffix("_agent") != path.stem.removesuffix("_agent"):
        raise ToolError(f"{path.stem} isn't open, and steps are only kept as long as a module is. back_to=\"20 minutes\" goes by its backups. Nothing was changed.")
    if not hasattr(session, "turned"):
        raise ToolError(f"{session.editor.title} keeps its own steps: press_key(\"ctrl+z\") in its window, or back_to=\"20 minutes\" for all of it. Nothing was changed.")
    try:
        words = session.turned(way)
    except ValueError as err:
        raise ToolError(f"{str(err).rstrip('.')}. Nothing was changed.") from None
    more = session.can(way)
    return shown(f"{'Undone' if way == 'undo' else 'Done again'}: {words}. All files are as they were {'before' if way == 'undo' else 'after'} it. {f'The next {way}: {more}.' if more else f'There is nothing more to {way}.'}")


def taken_back(path, words):
    """Puts the agent's copy of a module back to how it was, and opens it. How it is now is kept, too"""
    copy, backups = path if path.stem.endswith("_agent") else path.with_name(path.stem + "_agent.mod"), DATA / "backups"
    try:
        when, file = copies.as_it_was(copy, backups, words)
    except (ValueError, OSError) as err:
        raise ToolError(str(err)) from None
    return put_back(copy, file.read_bytes(), when)


def put_back(copy, data, when):
    """The agent's copy becomes what it was then, and is opened. How it is now is kept, too"""
    had = session if session and session.module == copy else None
    if had:
        close_toolset(True)
    kept = back_up(copy, DATA / "backups") if copy.exists() else None  # what comes back is in data already, for this may push a backup out
    with nextdoor.alone(copy):
        before = byfiles.state_of(copy)
        copy.write_bytes(data)
        nextdoor.leave(DATA, copy, before, byfiles.state_of(copy), f"all of it is back to how it was at {copies.spoken(when)}")
    answer = open_again(copy, had)
    said = f"{copy.name} is back to how it was at {copies.spoken(when)}." + (f" How it was just now is kept as {kept.name}: back_to=\"last\" returns to it." if kept else "")
    return [said, *answer] if isinstance(answer, list) else f"{said} {answer}"


looked_into = {}  # {the file of a module: the faults as they were told last}, for a number means that one, whatever has changed meanwhile


def of_which(module):
    """-> (the file that triage is about, the user's own one if that is another). Without a name it is the open module, else the one that was worked in last"""
    if not module:
        last = max(Path(environ.resolve_alias(environ.Alias.MODULES)).glob("*_agent.mod"), key=lambda one: one.stat().st_mtime, default=None)
        if not (path := its_module() or last):
            raise ToolError("Which module? No one is open, and none was worked in yet: triage(module=\"NAME\").")
        module = str(path)
    mine = Original(path := module_path(module), DATA, OPT_OUT)
    file = path if path.stem.endswith("_agent") or path == its_module() else mine.copy if mine.copy.exists() else path
    if not file.is_file():
        near = difflib.get_close_matches(path.stem, [one.stem for one in path.parent.glob("*.mod")] if path.parent.is_dir() else [], 3, 0.5)
        raise ToolError(f"There is no module {path}." + (f" Is it {' or '.join(near)}?" if near else ""))
    return file, mine.original if mine.original != file and mine.original.is_file() else None


def case_of(file, own):
    """All that is wrong with it"""
    made = [(one["when"], one["title"]) for one in recipes.all() if one.get("made") and one.get("module") == str(file)]
    progress.say(f"Looks into {file.name}")
    try:
        return remedies.Case(file, DATA / "backups", own, steps=made)
    except OSError as err:
        raise ToolError(f"{file.name} can't be read: {err.strerror or err}. Another program may hold it: ask the user to close it there. Nothing was changed.") from None


def to_be_mended(given):
    """What the user is asked about: the faults with these numbers"""
    with contextlib.suppress(ToolError, OSError):
        told, which = looked_into.get(str(of_which(given.get("module"))[0]), ()), str(given.get("mend"))
        if some := [told[int(n) - 1].words for n in re.findall(r"\d+", which) if 0 < int(n) <= len(told)] or [one.words for one in told if one.how and one.safe]:
            return "; ".join(some[:5]) + (f" and {len(some) - 5} more" if len(some) > 5 else "")
    return str(given.get("mend"))


@tool
def triage(module: str = "", mend: str = "") -> str:
    """When something is broken or got lost, also in a file that nothing can open: what stops it, what players run into, what looks odd, what mends each. Moonglow is asked, too, if it is here. Only reads.
    mend="2, 3" or "all", after the user's yes: mends that in the agent's copy.

    module: its name, or nothing for the one that is open or was worked in last. It says first whether the user's own module is untouched: that one is never written to.
    Each fault has a number, where it is, and its remedy: triage(mend="2"), another tool with its values, or a question for the user. "all" leaves out what the user has to decide, such as a hak
    that is asked for no longer. A backup is made before, all is looked at again, and if anything else would be broken with it, nothing is changed.
    Lost parts come from the latest save that has them whole, and only those: everything else stays as it is now. The answer also says what going back to an earlier save would lose.
    It finds what stands in the files. A script that does the wrong thing, or a story that can't go on, only shows in the running game."""
    file, own = of_which(module)
    told, opened = looked_into.get(str(file), ()), session if session and session.module == file else None
    if not mend or str(file) not in looked_into:
        case = case_of(file, own)
        looked_into[str(file)] = case.faults
        unsaved = " What isn't saved yet isn't looked at: save_module() first." if opened and not session.nothing_to_save(0.2) else ""
        hidden = ingame.hiding([str(one["Mod_Hak"]) for one in load_gff(case.files["module.ifo"])[0].get("Mod_HakList", ())]) if "module.ifo" in case.files else ()
        return "\n".join(filter(None, [
            f"{'NOTHING WAS MENDED YET, for nobody has seen what is wrong. Tell the user, then call it again. ' * bool(mend)}{remedies.opens(case, newmodule.ours(file, DATA))}{unsaved}", remedies.of_their_own(case, Original(file, DATA, OPT_OUT).known()), case.told(), *case.second(),
            f"IN THE WAY: {len(hidden)} files in the game's folder development are shown instead of those in the module's haks: {', '.join(hidden[:8])}. show_in_game(\"off\") takes ours away." if hidden else "",
            *(f"NEVER SAVED: what a toolset that was cut off had open lies in {folder}." for folder in sorted((DATA / "backups").glob("not_closed_*"))[-1:] if folder.stat().st_mtime > file.stat().st_mtime)]))
    if holds_it := next((one for one in editors.EDITORS if one.holds(file) and not (opened and session.editor is one)), None):
        raise ToolError(f"{holds_it.title[0].upper()}{holds_it.title[1:]} has {file.name} open, and would write over what is mended. Ask the user to close it there, then call this again. Nothing was changed.")
    if opened:
        close_toolset(True)
    if file == own or not (file.stem.endswith("_agent") or newmodule.ours(file, DATA)):  # the user's own one has no copy yet
        mine = Original(file, DATA, OPT_OUT)
        file, own = copies.working_copy(file, DATA / "backups"), file
        mine.remember(original=stamp(mine.original))
    try:
        case = case_of(file, own)
        said, written = remedies.mended(case, remedies.again(told, case, mend))
    except ValueError as err:
        raise ToolError(f"{str(err).rstrip('.')}. Nothing was changed.") from None
    finally:
        if opened:
            open_again(file, opened)  # all steps before it can still be undone, and this one, too
    looked_into[str(file)] = case_of(file, own).faults if written else case.faults
    return f"{said}\n{f'{file.name} is open again.' if opened else f'open_module("{Original(file, DATA, OPT_OUT).original.stem}") opens it.'}"


def goes_on_here():
    """What was shown while no module was open goes on in the one that is opened now, for it only goes into a hak -> a line for the agent, or "" """
    if not (wish and wish.steps and wish.module is None and its_module()):
        return ""
    wish.module = its_module()
    recipes.note(wish.number, module=str(wish.module))
    return f"\nSHOWN ONLY. {UNASKED} Preview {wish.number} was shown before, and goes on in this module: {wish.told()}. All that you add joins it. Add no area unless the user asked for one."


def finish_opening():
    drv = now()
    if drv.editor.ready(drv):
        note, drv.opening = drv.opening, None
        if hidden := ingame.hiding(module_haks()):
            note += (f" WARNING: {len(hidden)} files in the game's folder development differ from those in the module's haks, and the toolset shows them instead: {', '.join(hidden[:8])}. "
                     "show_in_game(\"off\") takes away those that were put there with it.")
        return shown(f"{note} It is ready. {area_list()}{known_of_it()}{goes_on_here()}")
    asked = drv.question()
    if asked and (copy := drv.editor.cut_off(drv, asked)):
        drv.opening += f" The last toolset of the agent was cut off. What it hadn't saved, if anything, is kept in {copy}. Tell the user."
        return finish_opening()
    if asked:
        return shown("The module is NOT open yet: the toolset asks something first. It opens after press_button.")
    return shown(f"{drv.opening} It is still loading: use wait and look until it is ready.")


@tool
def fast_mode(on: bool) -> str:
    """Only when the user asks for speed ("quickly", "fast mode", "just get it done"), for that one request: pauses become very short, answers
    come without pictures; look still gives one. Saving, checks and questions stay. Turn it off when the request is done.

    It also ends by itself after three minutes without a step."""
    set_pace(on)
    if not on:
        return "Normal pace again."
    waiting = f" Preview {open_wish().number} is only shown so far: make_it({open_wish().number}) makes it, before anything else." if open_wish() else ""
    return ("Fast mode, for this request only. So: decide yourself where the user left something open, use the one-call tools with everything "
            "in one call, and give several of them to one do_steps: [{\"tool\": \"new_area\", ...}, {\"tool\": \"make_person\", ...}], which brings all of it in at once, don't describe your steps, look only if an answer is not OK. Never skip a question that would delete or overwrite "
            f"something. At the end say in short what was done, and call fast_mode(false).{waiting}")


@tool
def mobile_mode(on: bool) -> str:
    """true when the user is away from the PC or on their phone, false when they are back. For this session. Each saved change then comes with a small picture to
    send them, preview also makes a page for the phone, and nothing opens on the PC."""
    return phone.switch(on)


@tool
def resume(user_said: str = "") -> str:
    """After a stop: asks the user how it goes on. user_said: what they wrote since, letter by letter, never your words."""
    global agreed_until, by_hand
    agreed_until = by_hand = 0.0  # a new message is a new wish
    if not hold.on:
        let_go()
        word = held.meant(vouched)
        if vouched and word.choice == "back":  # a local agent that they stopped with Esc: they say the same after it
            return went_back(word)
        return f"They have said that already, in case you never heard it. {unheard[0][0]}" if unheard and not vouched else "Ready."
    if vouched:
        hold.answered("", vouched)
    written, began, its = user_said.strip(), time.monotonic(), hold.module
    why = hold.says(user_said) if written and not (hold.word and held.only_click()) else ""
    if not hold.word:
        waits_for_word(patient=not written)
    if not hold.word:
        raise ToolError(still_stopped(why))
    let_go()
    word, since = hold.word, hold.when
    said = f" Their words: {word.words!r}." if word.words else ""
    if word.choice == "back":
        try:
            told = went_back(word)
        except Exception as err:  # their word is kept until it is done
            raise ToolError(f"The user wants the last step back, and that did not work: {why_not(err)}\nEverything stays stopped. Call resume once more: it tries again. Does it fail again? Then tell them.") from err
        if hold.when == since:  # else they have pressed the key once more meanwhile
            hold.over()
    else:
        hold.over()
        step_before.going = None  # they don't want it back any more
        told = (f"The user says: go on.{said} Go on where you were stopped." if word.choice == "on" else f"The user says {word.words!r} to what you asked them. Do just that." if held.YES.match(word.words) else
                (f"The user wants something else.{said} That comes first: do it, and keep what is right." if said else
                 "The user wants something else, and hasn't said what. Ask them in one sentence, and wait for their answer.") + called_off(its))
    unheard[:] = [(told, time.monotonic() - began > held.LATE)]
    return told


def still_stopped(why=""):
    """What an agent hears if the user has not said yet how it goes on. why: what was wrong with the words that it brought"""
    hold.hurry.heard()  # what comes right behind this is no answer either
    step, clicks = step_before.there(its_module()), held.only_click() or hold.hurry.lost
    where = f"press a button on the preview page{its_address()}"
    wrote, hold.aside = "; ".join(map(repr, hold.aside)), []
    return (f"{why}{' ' if why else ''}{f'They wrote {wrote}: that says nothing about how it goes on. Answer it in words. ' if wrote else ''}Everything stays stopped: the user has not said yet how it goes on. End your turn now. "
            f"Say what is done and what isn't, and ask: shall you go on, do something else, or take the last step back{f' ({step.told})' if step else ''}? "
            + (f"They {where}. After their next message call resume again." if clicks else f"They {where}, or write it to you. After their message: resume(user_said=\"their words, letter by letter\")."))


def called_off(its=""):
    """The user wants something else: their yes to what is not made yet counts no longer, and neither does the one to the rest of a script -> what to say about it. its: the module in which they were stopped,
    for after a new start none may be open yet. If nobody knows it, all of them are meant"""
    global stopped
    stopped, its = 0, module_name(its_module()) or its
    gone = [f"preview {number}" for number in recipes.call_off(lambda module: not its or module_name(module) == its)[-1:]]
    for name, one in halfway.items():
        gone += [f"the script {name}"] if one.agreed else []
        halfway[name] = one._replace(agreed=False)
    return f" Their yes to {' and '.join(gone)} counts no longer: ask again before you make the rest of it." if gone else ""


def waits_for_word(patient=True):
    """Waits for a button on the page, or for tell.cmd, if the user can see that they are asked. A chat stays free: whoever wants to write there isn't kept waiting. patient: they have not written there"""
    clicks = held.only_click() or hold.hurry.lost
    if clicks:  # then there has to be a button
        stop_on_page(how="address" if settings.of("preview") == "address" else "browser")
    progress.say("Waits for you: how shall it go on?")
    until = time.monotonic() + (held.WAITS if clicks else held.WAITS / 2 if page.watched and patient else 0)
    while True:
        if not clicks and (said := inbox.take(DATA / "inbox", since=hold.when)):  # what they left before they stopped it is no answer to that. It stays there, and comes along as ever
            hold.answered("", " ".join(said))
        if hold.word or time.monotonic() >= until:
            return
        hold.came.wait(0.2)


def went_back(word):
    said = f" Their words: {word.words!r}." if word.words else ""
    return f"{stepped_back()}{said} Don't do it once more in the same way. If they haven't said what was wrong with it, ask them in one sentence."


def stepped_back():
    """The module becomes what it was before the last step that changed it, and is opened -> what to say. How it was just now is kept, too"""
    if not (step := step_before.there(its_module())):
        name = its_module().stem.removesuffix("_agent") if its_module() else "NAME"
        return f"The user wants the last step back, but none of yours is kept that changed the module, or somebody has saved it since. open_module({json.dumps(name)}, back_to=\"20 minutes\") goes back in time: ask them to when."
    step_before.going = step  # the toolset closes on the way. If something fails after that, the next try still has to know which step it was
    said = put_back(step.module, step_before.file(step.module).read_bytes(), step.when)
    step_before.taken()
    if step.number and (one := recipes.get(step.number)):
        recipes.note(step.number, made=False, done=0, tried=0, yes="", own=False, half="", failed=None)
        page.unmade(one["scene"])
    return f"The user has taken the last step back, and it is done. That was: {step.told}. {said if isinstance(said, str) else said[0]}"


@tool
def close_toolset(keep_changes: bool) -> str:
    """Close the toolset and answer its questions about unsaved scripts, areas and the module: keep_changes=true saves everything, false throws unsaved work away.
    Ask the user which, unless they said. Only when they want it closed or another module: otherwise save_module and leave it open for their next request."""
    global session, recording
    drv, loose = background() and now(), None
    if keep_changes and drv.desktop.form()["title"].rstrip().endswith("*"):
        _, loose = saved_or_loose(drv)  # first of all: it can still stumble while it closes
    asked = drv.editor.closed(drv, keep_changes and loose is None)
    session = None
    if recording:  # never finished, so nobody asked for it
        recording.done.set()
        recording = None
    pictures_of.tidy(PREVIEWS)
    if drv.editor.gone(drv):
        guests.let_go(DATA / "backups")
    if loose:
        handover.into_module(drv.module, loose)
    return f"Closed. Questions answered with {'Yes' if keep_changes else 'No'}: {asked or 'none'}"


# ---- whole jobs in one call ------------------------------------------
class Thing(TypedDict):
    what: str  # its name in the palette, such as "Orchard" or "Barrel", or its blueprint name, such as "plc_chest1"
    x: NotRequired[float]
    y: NotRequired[float]
    next_to: NotRequired[str]
    kind: NotRequired[Literal["building", "creature", "door", "encounter", "item", "merchant", "placeable", "sound", "trigger", "waypoint"]]
    size: NotRequired[list[float]]  # trigger: meters [from west to east, from south to north] around x and y, or around next_to
    corners: NotRequired[list]  # trigger of another shape: [[x, y], ...]. Without what they are in the schema: each talk pays for it, and a wrong one is told
    spawns: NotRequired[list]  # encounter: [[x, y], ...] or [[x, y, where they look]], where its creatures appear
    turns: NotRequired[Literal[0, 1, 2, 3]]
    tag: NotRequired[str]
    prepare: NotRequired[bool]  # building: raise or paint the ground there first, if it needs a slope or another terrain
    facing: NotRequired[str | float]  # where its front looks: "south", 90 (counterclockwise from north), or the name of something there
    scale: NotRequired[float]
    tilt: NotRequired[list[float]]  # degrees it leans [to its front, to its left]: [90, 0] lies on its front
    z: NotRequired[float]  # meters above the ground, such as 0.9 for a candle on a table


def jobs():
    if isinstance(session, rehearsal.OnStage):
        return rehearsal.Staged(session.plan)
    background()
    return now().editor.jobs(now(), lambda area: tileset_named(now().check.fields(f"{area}.are", "Tileset")), fit)


@tool
def place(area: str, things: list[Thing]):
    """Puts things into an area and checks them. kind "building" (the default) is any feature or group of the
    tileset: x and y are TILES from the southwest, turns: quarters counterclockwise. Others, of the palette: METERS (a tile is 10 m), or next_to names
    something there: {"kind": "placeable", "what": "Barrel", "next_to": "Well"}. A door goes to the nearest free doorway. "look:12": a hak's look.

    A trigger is a piece of ground: whoever walks in sets off its script (set_properties, OnEnter) or comes to another area (link_areas). what: any name for it. size: meters from west to east and from
    south to north, around x and y or next_to. Another shape: corners [[x, y], ...] instead. {"kind": "trigger", "what": "Ghost at the altar", "next_to": "Altar", "size": [6, 4], "tag": "T_ALTAR"}
    An encounter of the palette is laid the same way: its creatures come when somebody walks in. spawns [[x, y], ...]: where they appear, out of sight if you can. The one farthest from whoever walks in
    counts. Without them it is one spot in the middle."""
    work = jobs()
    things, wheres, said = where_said(work, area, things)
    if not things:
        raise ToolError(" ".join(said).replace("NOT PLACED", "Nothing was placed", 1))
    things, looks = work.with_looks(area, things)
    text = work.place(area, things) + said + looks
    wishes = [(thing, wheres.get(id(thing)) or whereto.of_thing(work.area(area), thing)) for thing in work.somebody]
    if not wishes:
        return shown("\n".join(text))
    try:  # nobody in the palette is called so
        more, pictures = persons([str(thing["what"]) for thing, _ in wishes], [where for _, where in wishes], things=[thing for thing, _ in wishes])
    except (ToolError, ValueError, RuntimeError) as err:  # the others stand there already
        more, pictures = [f"NOT PLACED: {', '.join(repr(thing['what']) for thing, _ in wishes)}. The palette has nobody of this name, and {err}"], []
    return shown("\n".join(text + more)) + pictures


@tool
def furnish(area: str, what: str, where: str = "", anew: bool = False):
    """Furnishes a room that is there already, each piece where it makes sense: at the wall, chairs at their table, doorways and ways free. what: a whole room ("a poor
    kitchen"), or pieces and their places ("a long table, two statues beside the throne, a chest in the corner, four stools at the bar"). where: "bedroom", "the last chamber", "each cell", a room's number, a thing in it, or "x, y" in meters. What is there stays; anew=true clears it first.

    Styles come from the words, the name of the area and what stands there: royal, rich, plain, poor, holy, dark, dwarven, elven, drow, goblin. "no rugs" leaves something out.
    Kinds of rooms: dining hall, throne room, kitchen, bedroom, guest room, library, study, classroom, theater, barracks, armory, smithy, temple, crypt, prison, treasury, laboratory, tavern, shop,
    storage, council, entrance hall, music room, living room, workshop, stable, camp, lair. area_map lists the rooms with their numbers. Outside, where is needed: a spot or a thing.
    New rooms of new_area are furnished already.
    A name of the palette works for what, too."""
    return shown("\n".join(jobs().fitted_out(area, what, where, anew)))


class Ground(TypedDict):
    do: Literal["paint", "raise", "lower", "level", "path", "erase", "remove", "clear", "look", "rooms", "mood", "light", "size", "tileset"]
    what: NotRequired[str]  # paint: a terrain such as "Water". path: what crosses tiles, such as "Road", "Stream", "Corridor".
    # look: what the tiles should show, a word from describe_tiles such as "trees" or "rocks"; "varied" for no repeats, "bare" for nothing
    # rooms: "a crypt with six chambers, one large". mood: "dark, blue mist". light: "torchlight", "dim blue", "none". size: "20 x 16"
    share: NotRequired[float]  # look: only this part of the tiles, such as 0.3, so that it looks grown and not planted
    box: NotRequired[list[int]]  # paint, raise, lower, level, clear, look, light, rooms: [x1, y1, x2, y2], the CORNERS of the grid from x1 to x2 and y1 to y2
    corners: NotRequired[list[list[int]]]  # or single corners [[x, y], ...]. level: [[x, y, its level], ...] too
    height: NotRequired[int]  # raise, lower: how many levels, 1 if left out. level: the height, or the usual one there if left out
    tiles: NotRequired[list[list[int]]]  # path: TILES to pass, at least start and end; the way between is found.
    # erase: tiles whose roads, streams or walls go. remove: one tile of each building or feature that goes
    room: NotRequired[int | list[int]]  # clear, look, light: all tiles of a room, by its number in a step "rooms" of the same call, or by one of its tiles


@tool
def shape_terrain(area: str, steps: list[Ground], plan_only: bool = False):
    """QUICKEST way to shape the ground: water, trees and other terrain, hills and cliffs, flat building ground, roads, streams, walls, whole caves and houses. What is impossible changes nothing, and the answer says why. plan_only only shows it. rooms plans chambers, doors and stairs from words, mood and light as in new_area. size makes a finished area larger or smaller.
    Example: [{"do": "raise", "box": [6, 4, 9, 7]}, {"do": "path", "what": "Road", "tiles": [[0, 2], [7, 5]]}]

    A road from low to high ground makes a hill walkable. The toolset strews rocks, bushes and trees at random: clear gives tiles their plainest look, look chooses
    what they show. size stands alone or is the first step, and all that is in the area stays.
    size: {"do": "size", "what": "20 x 16"} (the old ground stays in the southwest), "20 x 16, the old ground in the middle", "4 more in the west, 2 in the north". The steps
    after it count in tiles of the new size, so one call makes room for a harbor and paints it. Smaller: "8 x 8", and "8 x 8, drop what lies outside" if the user said so.
    tileset: {"do": "tileset", "what": "Rural Winter"} lays the same area in another one, first step too. "Rural Winter, water as snow" if one ground shall be another.
    rooms: {"do": "rooms", "what": "a cave with five chambers, one large, a small pool, stairs down in the north", "box": [0, 0, 16, 16]}. Without a box it is the whole
    area. It names each room with its number, its middle in meters and the rooms next to it. Words: number and size of rooms, bedroom, kitchen, library, jail, taproom;
    lake, chasm, pit, lava, a bridge, tracks, ledges (Underdark); maze, in a row, loops; entrance in the south, stairs up; "over a chasm" for islands with bridges; "plan 2" for another one.
    mood: {"do": "mood", "what": "stormy night"}, or "like Old Cave" (an area of this module or of the game's own). light: {"do": "light", "what": "red glow", "room": 3}, a
    color, dim or bright, torchlight, lava, mushrooms, moonlight, none; for a box, tiles, or everywhere.
    look: what is "ramp" gives a slope the look that can be walked up, if it has one, "another" the next one that fits, "tile 214" that one, on all tiles of a box where its edges fit.
    clear, look and light without a place are for the whole area.
    It is checked against the tileset's own tiles first.
    Heights are levels from 0, each a steep step. A path finds its own way, and climbs where the tileset has a ramp.
    Look at a plan before you build something larger."""
    work = jobs()
    text = "\n".join(work.shape(area, steps, plan_only))
    if plan_only:
        goal, looks = work.planned
        return [text, picture(tilesense.draw(goal.finished().as_tiles(looks), goal.set, goal.width, goal.height, room=1000))]
    return shown(text)


@tool
def where_fits(area: str, what: str, near: list[int] | None = None) -> str:
    """Every tile and turn where a feature or building of the tileset fits the saved ground: free, inside, right terrain and height, matching
    roads. For cave mouths, ramps, gates, bridges and large buildings. near: [x, y] of a tile, to list the closest first."""
    work = jobs()
    land = work.land(work.area(area))
    entry = work.building(land, what)
    group, info = entry["group"], land.set.groups[entry["group"]]
    return f"{tilebook.shown(entry)}, {info['columns']} wide and {info['rows']} deep. " + work.fitting(land, group, *(near or (None, None)), most=24)


@tool
def find_blueprints(kind: Literal["creature", "door", "encounter", "item", "merchant", "placeable", "sound", "trigger", "waypoint"],
                    contains: str) -> str:
    """Names in the palette that contain a word: with folder, blueprint name and, for creatures, challenge rating (CR,
    their strength). For place: what = the name, or the blueprint name if several have the same name."""
    rows = jobs().blueprints(kind)
    found = [r for r in rows if contains.lower() in " > ".join(r["path"]).lower() or contains.lower() in r["resref"].lower()]
    other = guests.whose(module_haks(), own_files(), contains, [ENDINGS[kind]], part=True).strip() if its_module() else ""
    looks = [r for r in barelooks.rows(kind, own_files(), module_haks()) if contains.lower() in " > ".join(r["path"][1:]).lower() and r["path"][-1] not in other] if its_module() else []  # what other brings has its tag and its settings, too
    return "\n".join(filter(None, [listed(found, 80), listed(looks, 80) and f"Without a blueprint, place makes it. what = \"look:NUMBER\":\n{listed(looks, 80)}", other])) or f"No {kind} contains {contains!r}. Features and buildings of the tileset are not blueprints: call place " \
        "with kind building and the name. Folders: " + ", ".join(sorted({' > '.join(r['path'][:-1]) for r in rows}))


@tool
def set_properties(what: str, values: dict[str, str | int | float | bool] | None = None, wears: list[str] | None = None):
    """QUICKEST way to change settings, saved at once. what is "module", an area such as "millbrook", or a placed object as "millbrook
    > ITS_TAG" ("... > CHAIR at 30, 41" is one of several, "... > all chairs in room 3" each). values by the labels in the window: {"No Rest": true, "Name": "Old Mill", "Tag": "MILL"}. An unknown
    label changes nothing and lists all. Placed objects also move, turn and grow: {"X": 12.5, "Y": 30}, {"Next To": "Well"}, {"Facing": "south"} (or
    90, or a name it shall look at), {"Scale": 1.5}. Colors, classes and wears as in edit_blueprint: {"Skin": "red"}, ["armor: black"]. Larger area:
    {"Size": "20 x 16"}; start: "module", {"Start": "Millbrook at the Well"}.

    {"Z": 0.9} lifts a placed object to that height in meters. {"Fixed in Place": true}: nobody moves it until it is let go.
    Many at once: "Hall > every chest", "all placeables but the well", "all creatures in room 3" or "in the kitchen", "everything within 8 m of 30, 40", "all locked doors"; "everywhere > all doors"
    is each area. The words are looked for in names, tags and blueprints. With {"Static": true} what players use stays as it is.
    Several of one area: "Hall > CHAIR; CHAIR_2; creature/1", {"Arrange": "in one row, evenly apart"}, "facing one way", "mirrored", "in a circle": the last one named stays. Other values go to each.
    Quests: "journal > RATS", {"Name": "Rats in the cellar", "10": "Kill the rats.", "20 end": "They are dead."}; factions: "faction > Wolves", {"Parent": "Hostile", "Commoner": "neutral"}.
    An area: {"Size": "4 more in the west"}, {"Turn": "left"}, with all in it, see shape_terrain; {"Mood": "stormy night"}: light, fog, weather, music, sounds from words.
    Start: "Millbrook at the Well, facing south", "Old Mill > DOOR_TAG", "Millbrook at 45, 30", or only "Millbrook".

    {"Remove": true} takes a placed object away. {"Copy To": "30, 41"} puts another one like it there, also "Old Mill at 5, 6" or beside a thing by its name.
    A whole area: "Old Mill", {"Copy To": "New Mill"} makes another one like it with all that is in it, {"Remove": true} takes it away.
    A trigger or an encounter: {"Corners": "10, 10; 20, 10; 10, 16"} draws its outline anew, {"Spawns": "30, 30; 12, 32"} says where the creatures of an encounter appear.
    A script: "script > open_gate", {"Copy To": "open_door"} or {"Remove": true}.
    A window in the game, such as a notice board: "window > board", {"New": "notice", "Title": "Notice board"}, "window > board > 2.1", {"Words": "I will go", "Runs": "hunt"}; what opens it: "Hall > SIGN", {"Opens A Window": "board"}, see guide('own_windows').
    A word in the whole module, scripts too: "everywhere", {"Old Mill": "New Mill"}. look_up(where="module") finds it.
    A value no window has, as read_fields names it: "file > hall.git > Creature List/0", {"HitPoints": 12, "Remove": "Comment", "New": "int: 5"}.
    One line of a talk: "conversation > smith > 1.2", the second answer to the first line, {"Text": "No.", "If": "has_ring", "Add": "Then farewell."}, see guide('conversations')."""
    if not values and not wears:
        raise ToolError("Give values, or wears for a creature")
    if what.strip().lower() == "everywhere" and not wears and what.strip().lower() not in jobs().drv.areas():
        return shown("\n".join(renamed(values)))
    if what.strip().lower() == "spelling" and values and not wears and "spelling" not in jobs().drv.areas():
        return shown("\n".join(respelled(values)))
    if values and "ClassList" in jobs().fields_of(what):  # {"Armor": "black plate"} is what it wears
        values, wears = meant.worn(values, wears)
    wears, forged, pictures = armed(wears, who=(what.rpartition(">")[2].strip(), lambda: jobs().fields_of(what)))
    work = jobs()
    done = with_talks(lambda: work.properties(what, values or {}, wears))
    done = done if any(len(part) > 200 for part in done) else ["Set and saved: " + ", ".join(done)]
    return shown("\n".join([*done, *work.notes, *forged])) + pictures


def renamed(values):
    """Other words in all of the module, {old: new} -> [what to say]. The scripts are compiled anew, and one that does not compile with them is named"""
    work, said = jobs(), []
    for old, new in values.items():
        try:
            trees, scripts, many = everywhere.replaced(now().check.files(), str(old), str(new))
        except ValueError as err:
            raise ToolError(str(err)) from err
        if not many:
            raise ToolError("\n".join([*said, f"{old!r} stands nowhere in the module as a whole word, written like that. Nothing was changed."]))
        if trees:
            work.while_closed(trees)
        failed = scripts_made(scripts) if scripts else []
        said.append(f"{old!r} is {new!r} now in {many} places: {', '.join([*sorted(trees), *(f'{one}.nss' for one in sorted(scripts))])}")
        said += failed
        if others := everywhere.left(now().check.files(), str(old)):
            said.append(f"LOOK: in {others} texts it stands otherwise written or as a part of a longer word. Those stay as they were: look_up({str(old)!r}, where=\"module\")")
    work.saved()
    return said


def respelled(values):
    """{"Tavren": "Tavern"} is put right wherever players read it, {"Tavren": True} is right as it is, in each module -> [what to say]"""
    work, said = jobs(), []
    try:
        right, words = spelling.meant(values)
    except ValueError as err:
        raise ToolError(str(err)) from err
    if right:
        spelling.allow(right)
        said.append(f"{', '.join(right)}: right from now on, in each module. The list is {spelling.ALLOWED} in the agent's data")
    if words:
        trees, many = spelling.put_right(now().check.files(), words)
        if lacking := [word for word in words if not many[word]]:
            raise ToolError("\n".join([*said, f"{', '.join(map(repr, lacking))} stands in nothing that players read, written like that. No text was changed."]))
        work.while_closed(trees)
        work.saved()
        said += [f"{word!r} is {other!r} now in {many[word]} {'place' if many[word] == 1 else 'places'}" for word, other in words.items()] + [f"Changed: {', '.join(sorted(trees))}. Tags, comments and scripts stay as they were"]
    return said


def sounds_of(values, kind):
    """What edit_blueprint shall set besides the sounds, and those, or None"""
    key = next((key for key in values or () if key.strip().lower() == "sounds"), None)
    return ({name: value for name, value in values.items() if name != key}, gamesounds.wanted_in(values[key], kind)) if key else (values, None)


def sounding(kind, name, wanted, hak="my_things"):
    """Gives a creature or a placeable of the module other sounds, also its copies -> [what to say]"""
    file, own = f"{name.lower()}.{ENDINGS[kind]}", own_files()
    before = load_gff(own[file])[0]
    files, fields, told = gamesounds.given_to(kind, name.lower(), before, wanted, functools.cache(functools.partial(table_for, hak)), tuple(module_haks()))
    said = brought_in(hak, files, {file: gamesounds.with_fields(own[file], fields)})
    return [told, said, *jobs().renew({name.lower(): before}, kind)]


class Effect(TypedDict):
    effect: str  # as in the item window, with > between levels: "Enhancement Bonus", "Damage Bonus > Cold"
    value: NotRequired[str]  # such as "+3" or "1d6 Damage". Left out, it is the lowest
    extra: NotRequired[str]  # the second list some effects have


@tool
def edit_blueprint(name: str, kind: Literal["", "creature", "door", "encounter", "item", "merchant", "placeable", "sound", "trigger", "waypoint"] = "",
                   values: dict[str, str | int | float | bool] | None = None, copy_of: str | None = None,
                   effects: list[Effect] | None = None, remove_effects: list[str] | None = None, wears: list[str] | None = None):
    """QUICKEST way to change a blueprint of the module, with its copies in the areas, or to make one:
    copy_of any blueprint, also a standard one, or somebody placed: "Tavern > ADA". name: its file name or the one people see. values by the labels in its window: {"Item Name": "Frostbite", "Additional Cost": 200}. Items:
    effects adds, [{"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}], remove_effects takes away.
    COLORS by words, not by repainting: creatures {"Skin": "red", "Hair": "black", "Tattoo": "blue"}; armor, helmets, cloaks {"Color": "black", "Metal 2":
    "gold"}; weapons also Glow, Runes, Gem.
    Creatures: {"Classes": "Fighter 6, Blackguard 4"} brings hit points, feats, skills and spells. wears dresses them: ["black full plate with gold trim", "left
    hand: Torch", "armor: dark red" (dyes what it wears), "no helmet"].

    Creatures: skills and feats by name, {"Hide": 8, "Cleave": true}. Creatures and placeables: {"Sounds": "attack: 14, growl; death: 15"}, {"Sounds": "open: 14;
    close: creak"}, see find_sounds. More colors: {"Cloth": "dark red"}, {"Blade": "black steel"}.
    Weapons: {"Color": "gold", "Glow": "green", "Runes": "glowing blue", "Gem": "ruby"}.
    {"Remove": true} takes the blueprint away. What was made after it stays where it stands."""
    if folders.meant(name):
        work = jobs()
        return shown("\n".join([folders.changed(work, name, kind, values), *work.notes]))
    if copy_of and ">" in copy_of:  # "Tavern > ADA": somebody who stands there
        kind, name, told = pieces.blueprint_from(jobs(), name, copy_of)
        if not any((values, effects, remove_effects, wears)):
            return shown(told)
        done = edit_blueprint(name, kind, values, None, effects, remove_effects, wears)
        return [f"{told}\n{done[0]}", *done[1:]] if isinstance(done, list) else f"{told}\n{done}"
    if flat := pieces.flat_one(jobs(), kind, copy_of or name, copy=bool(copy_of)):  # a trigger or an encounter
        if effects or remove_effects or wears:
            raise ToolError(f"No {flat[0]} has effects or wears something. Nothing was changed.")
        if not copy_of and (gone := pieces.gone_in(values)):
            return blueprint_away(gone, values, *flat)
        name, values = titled_copy(flat[0], name, values) if copy_of else (flat[1], values)
        work = jobs()
        return shown("\n".join([*pieces.flat_blueprint(work, flat[0], name, values or {}, copy_of and flat[1]), *work.notes]))
    if copy_of:
        kind = kind or jobs().called("", copy_of, copy=True)[0]
        name, values = titled_copy(kind, name, values)
    else:
        kind, name = jobs().called(kind, name)
        if gone := pieces.gone_in(values):
            return blueprint_away(gone, values, kind, name, effects or remove_effects or wears)
    if kind == "creature":
        values, wears = meant.worn(values, wears)
    values, heard = sounds_of(values, kind)
    if heard:
        done = edit_blueprint(name, kind, values, copy_of, effects, remove_effects, wears) if any((values, copy_of, effects, remove_effects, wears)) else [""]
        return ["\n".join(filter(None, [done[0] if isinstance(done, list) else done, *sounding(kind, name, heard)])), *(done[1:] if isinstance(done, list) else ())]
    wears, forged, pictures = armed(wears, who=(name, lambda: jobs().source(kind, copy_of or name)))
    if kind == "item" and (look := new_look(values, copy_of or "")):  # {"Glow": "green"}
        title = str((values or {}).get("Item Name") or (copy_of and wardrobe.titled(name.replace("_", " "))) or name)
        name, forged, pictures = forge(look[0], title, look[2])
        values, copy_of = {k: v for k, v in values.items() if k not in look[1] and k != "Item Name"}, None
        if not values and not effects and not remove_effects:
            return ["\n".join(forged), *pictures]
    work = jobs()
    said = [f"Saved {name}: " + ", ".join(work.blueprint(kind, name, values or {}, copy_of, effects or (), remove_effects or (), wears)), *work.notes, *forged]
    return shown("\n".join([*said, *outdone(f"{name}.{ENDINGS[kind]}")])) + pictures


def blueprint_away(gone, values, kind, name, more=False):
    if len(values) > 1 or str(values[gone]).lower() not in ("true", "yes", "1") or more:
        raise ToolError(f'{{"{gone}": true}} takes the blueprint away, and stands alone. Nothing was changed.')
    work = jobs()
    return shown("\n".join(["Set and saved: " + ", ".join(pieces.blueprint_gone(work, kind, name.lower(), ENDINGS[kind])), *work.notes]))


def titled_copy(kind, name, values):
    """(file name, settings) of a copy that is called like this: "King Harald" and "Frostbite" are what people see, "my_wolf" and "NW_WOLF2" are names of files"""
    code, name = meant.file_name(name), name.strip()
    return code, dict(values or {}) if name.lower() == code and (name == code or name.isupper()) else {{"creature": "First Name", "item": "Item Name"}.get(kind, "Name"): name, **(values or {})}


def outdone(file):
    """What to say if the game never takes this file of the module"""
    return guests.outdone([hak.lower() for hak in module_haks()], {name: data for name, data in own_files().items() if name == file.lower()})


@tool
def color_chart(what: Literal["skin", "hair", "cloth", "leather", "tattoo", "metal1", "metal2"]):
    """The toolset's chart of 176 colors with their numbers, as they look on what wears them. Words such as "dark red" mostly do without it."""
    return [picture(colors.chart({"leather": "cloth", "tattoo": "cloth"}.get(what, what), tuple(module_haks()) if session else ()))]


@tool
def new_area(name: str, tileset: str = "", width: int = 0, height: int = 0, rooms: str = "", mood: str = "", inside_of: str = ""):
    """Make a new area and save it. A clear name is enough: "Castle Dining Hall", "Village School", "Forest Cave". tileset ("Rural", "Castle Interior"; a wrong one lists
    them all), width and height in tiles of 10 m (2 to 32): leave out what the user didn't name. rooms plans an inside with its furniture, or a place outside: "a royal dining hall with two thrones, a
    kitchen", "a cave with five chambers, a lake with a bridge, the last one is a prison, a chest in each", "a village with a road, an inn and a stream". mood gives light, fog, weather, music and sounds: "dark, blue mist, dripping water".
    inside_of makes what lies behind a door, a cave mouth or stairs, linked both ways: "millbrook > Cave at 3, 4", "old_mine > Stairs Down". The rest then comes by
    itself: give only what shall be different."""
    if session is None:
        raise ToolError(none_open(name))
    if tileset:
        tileset = tileset_by(tileset).file
    work = jobs()
    work.heard = calling[0]
    return shown("\n".join(work.begin(name, tileset, width, height, rooms, mood, inside_of)[1]))


@tool
def write_conversation(name: str, lines: list[dict[str, Any] | str], speaker: str = ""):
    """QUICKEST: a whole talk, saved and given to its speaker, by name or tag. lines: what they may say first, the first whose condition is true,
    so one without comes last. Each line is {"text": .., "replies": [..]}: after an NPC's line the player's choices, after a player's line what
    the NPC says next. Optional: "if", "do": scripts of the module or the game, none invented, "if_values", "do_values": their parameters {"name": "value"}, "animation": "Greeting", "quest": its name,
    "quest_entry": "1: what the journal says", "2 end: ..", "sound": "a_wav". Colors: guide('colors').
    Example: [{"text": "Welcome! A bed?", "replies": [{"text": "Yes.", "replies": [{"text": "<emote>*nods*</emote> Sleep well."}]}, {"text": "No."}]}]"""
    before = {**now().check.files()} if compiler.TALKS else {}
    return shown("\n".join([*with_talks(lambda: jobs().conversation(name, lines, speaker)), *played_through(before)]))


def with_talks(does):
    """Does it. Before the yes, the page shows what is said by then in each talk that it has written, and each window as the game draws it"""
    before = {**now().check.kept} if isinstance(session, rehearsal.OnStage) else None
    said = does()
    if before is not None:
        session.pages += read_first(before, session.check.kept)
    return said


def read_first(before, after):
    """[(title, its scene)] of the talks that a step has written, for the user to read before the yes: nothing else shows what somebody is going to say"""
    out, on = [], stage_for(own=after)
    for name in [file for file, data in after.items() if file.endswith(".dlg") and before.get(file) != data]:
        ties, code = reading.Ties({}, None), name[:-4]
        ties.talks[code] = [(creatures.called(fields), "says it", file) for file, data in after.items() if file[-4:] in (".utc", ".utp", ".utd") and before.get(file) != data
                            and str((fields := load_gff(data)[0]).get("Conversation", "")).lower() == code]
        who = ties.who(code)
        title = f"What {colortext.colored(who[0])} says" if len(who) == 1 else f"The talk {code}"
        out.append((colortext.plain(title), on.written(f"talk {code}", {"title": title, "read": reading.talk(on, name, ties), "state": "preview", "number": recipes.next()})))
    for name in [file for file, data in after.items() if file.endswith(".jui") and before.get(file) != data]:
        title = f"The window {filenames.of_window(after[name]) or name[:-4]}"
        out.append((title, on.written(f"window {name[:-4]}", {"title": title, "read": reading.window(on, name, None), "state": "preview", "number": recipes.next()})))
    return out


@tool
def link_areas(area: str, tag: str, to_area: str, to_tag: str):
    """Link two doors or triggers both ways by their tags, and check all links of the module. A side such as "east" instead of a tag lays a trigger across the road there.

    A road that leads to the next area: link_areas("Village", "east", "Forest", "west"). A tag must be unique. Players arrive beside a trigger, not in it. Both ends have to be placed and saved. A side may be said in words, such as "the road in the east", and "any side" finds one."""
    work = jobs()
    work.link(area, tag, to_area, to_tag)
    return shown("\n".join(["Linked and saved.", *work.notes, *(life.unbarred(work, area, to_area) if (life := shelf.life()) else ()), verify_transitions()]))


# ---- seeing -----------------------------------------------------------
@tool
def look(region: tuple[int, int, int, int] | None = None):
    """Picture of the whole toolset. Give region [left, top, right, bottom] to enlarge that part; x and y for actions always
    refer to the full picture."""
    if now() and windowless():
        return area_map(now().front_area(), picture_too=True) if now().front_area() else [area_list()]
    desk = now().desktop
    return [picture(desk.zoom(region) if region else eyes.all(desk.screenshot(), windows()))]


@tool
def list_controls() -> str:
    """Windows, buttons, boxes and lists that Windows can name, with positions as [left, top, right, bottom]."""
    return now().desktop.controls()


# ---- hands ------------------------------------------------------------
@tool
def click(x: int, y: int, button: Literal["left", "right", "middle"] = "left", count: Literal[1, 2, 3] = 1,
          held: str | None = None):
    """Click. count=2 double-clicks. held is a modifier such as 'shift' or 'ctrl'."""
    return act("click", x=x, y=y, button=button, count=count, held=held)


@tool
def drag(x: int, y: int, x2: int, y2: int, button: Literal["left", "right", "middle"] = "left",
         held: str | None = None):
    """Drag from (x, y) to (x2, y2)."""
    return act("drag", x=x, y=y, x2=x2, y2=y2, button=button, held=held)


@tool
def scroll(x: int, y: int, direction: Literal["up", "down", "left", "right"], amount: int = 3, held: str | None = None):
    """Turn the mouse wheel over a spot."""
    return act("scroll", x=x, y=y, direction=direction, amount=amount, held=held)


@tool
def type_text(text: str):
    """Type into the focused box. For code use write_script."""
    return act("type", text=text)


@tool
def press_key(keys: str, repeat: int = 1):
    """Press a key or combination: 'enter', 'ctrl+s', 'f7', 'num5', 'delete'."""
    return act("key", keys=keys, repeat=repeat)


@tool
def wait(seconds: float):
    """Wait, then return a picture."""
    return act("wait", seconds=seconds)


LATER = {"set_properties", "edit_blueprint", "make_it"}  # what they change is there already


STEP_KEYS = {"click": {"x", "y"}, "drag": {"x", "y", "x2", "y2"}, "scroll": {"x", "y", "direction", "amount"},
             "type": {"text"}, "key": {"keys"}, "wait": {"seconds"},
             "menu": {"command"}, "popup": {"command"}, "tab": {"tab"}, "field": {"id", "value"},
             "button": {"text"}, "cell": {"row"}, "choose": {"path"}, "camera": {"move"}}


ALONE = {"do_steps", "make_it", "fast_mode", "mobile_mode", "open_module", "close_toolset"}  # what comes after these depends on their answer


BY_HAND = 300  # how many things somebody can move at once in the window of our own toolset, see toolset/page/many.js


@tool
def do_steps(steps: list[dict[str, Any]]):
    """Several steps at once. What fails is told, the others are done. Whole tools, in fast mode made in one go: [{"tool":"new_area","name":"Inn"},{"tool":"make_person",...}].
    Or "action" (click, drag, scroll, type, key, wait, menu, popup, choose, tab, button, cell, field, camera) and its fields, with one picture at the end:
    [{"action":"click","x":40,"y":60},{"action":"key","keys":"enter"}].

    At the normal pace whole tools are shown first, each as a step of one preview. Not as a step: make_it, open_module, close_toolset, fast_mode, mobile_mode, do_steps and helpers, for what follows depends on
    their answer."""
    most = BY_HAND if themselves else 40
    if not 1 <= len(steps) <= most:
        raise ToolError(f"Give 1 to {most} steps")
    for number, step in enumerate(steps, 1):
        if "tool" in step:
            name = str(step["tool"])
            if by_itself(name) or not mcp._tool_manager.get_tool(name):
                raise ToolError(f"Step {number}: {f'{name} needs a call of its own' if by_itself(name) else f'there is no tool {name}'}. Nothing was done.")
            try:
                called_so(name, call_in(step)[1])
            except (ToolError, ValueError) as err:
                raise ToolError(f"Step {number}, {name}: {err}\nNothing was done.") from None
            continue
        needed = STEP_KEYS.get(step.get("action"))
        if needed is None or needed - set(step):
            raise ToolError(f"Step {number} is incomplete or unknown: {step}. Nothing was done.")
        if why := wants_windows(step["action"]):
            raise ToolError(f"Step {number}: {why}")
    steps, halls = with_halls(steps)
    n, last, text, pictures, missed, cut, early = 0, 0, [], [], {}, [], Ahead(steps)

    def briefly(tool, said):
        if themselves or sum("tool" in step for step in steps) < asides.LEAST:
            return said
        said, less = asides.short(tool, said)
        cut.extend([tool] * less)
        return said

    def ends(line):
        line += " Left out here: numbers of tiles, and how each thing is changed later." * bool(cut)
        return shown("\n".join([*text, line])) if last else ["\n".join([*text, line]), *pictures[-1:]]
    while n < len(steps):
        early.goes_on(n)
        try:
            if "tool" in steps[n] and (why := leans_on(steps, n, missed)):
                many, missed[n] = 1, why
                text.append(f"Step {n + 1}: NOT DONE: {why}")
            elif "tool" in steps[n]:
                early.ready(n)
                many, said = tools_done([call_in(step) for step in itertools.takewhile(lambda step: "tool" in step, steps[n:])])
                text += [f"Step {k}: " + briefly(steps[k - 1]["tool"], "\n".join(one for one in (*part, halls.get(k)) if isinstance(one, str))) for k, part in enumerate(said, n + 1)]
                pictures += [one for part in said for one in part if not isinstance(one, str)]
            else:
                many, last = 1, now().act(steps[n]["action"], {k: v for k, v in steps[n].items() if k != "action"})
                time.sleep(0.25)
        except Exception as err:
            if n + 1 == len(steps) and not missed or not goes_on_after(err, steps[n]):
                return ends(f"STOPPED at step {n + 1} of {len(steps)}: {err}")
            many, missed[n] = 1, str(err)
            text.append(f"Step {n + 1}: NOT DONE: {err}")
        n += many
        if n < len(steps) and somebody_waits():
            return ends(f"PAUSED after step {n} of {len(steps)}: the user has something to say. The rest was not done.")
    if missed:
        several = len(missed) > 1
        return ends(f"{len(steps) - len(missed)} of {len(steps)} steps done. NOT DONE: step{'s' * several} {', '.join(str(k + 1) for k in missed)}. Put {'them' if several else 'it'} right and send only {'those' if several else 'that one'} again.")
    return ends(f"All {len(steps)} steps done" + ("." if text else f" (actions {last - len(steps) + 1} to {last})."))


def with_halls(steps):
    """-> (the same steps, {number of a step: what to say}): a new area inside of which nobody named the rooms is all wall, and takes nothing of what another step puts into it. So it gets a hall"""
    out, told = [*steps], {}
    for n, step in enumerate(steps):
        if step.get("tool") != "new_area" or not step.get("tileset") or step.get("rooms") or step.get("inside_of"):
            continue
        name = str(step.get("name") or "").lower()
        those = [other for other in steps[n + 1:] if name and str(other.get("area") or "").lower() in (name, area_code(name)) or name and name in str(other.get("what") or "").lower()]
        try:
            inside = bool(those) and not any(other.get("tool") == "shape_terrain" for other in those) and tileset_by(step["tileset"]).interior
        except ToolError:  # the step itself says what is wrong
            continue
        if inside:
            out[n] = step | {"rooms": "an empty hall"}
            told[n + 1] = "Nobody named its rooms, and something comes into it, so it got an empty hall."
    return out, told


def area_code(name):
    """The file name that a new area of this name gets, see Plan.new_area"""
    return re.sub(r"\W", "", palette.plain(name).lower())[:16]


def goes_on_after(err, step):
    """Whether the other steps can still be done after this one failed: it was a whole tool that has changed nothing, and nobody waits for an answer"""
    return "tool" in step and not themselves and not isinstance(err, Halted) and isinstance(err, (ToolError, ValueError)) and "A WINDOW IS WAITING" not in str(err) and bool(
        windowless() or re.search(r"Nothing was (?:changed|placed|done|made)", str(err)))


TAKES = re.compile(r"(?:remove|delete|erase|clear|take_?\s?away|replace)", re.I)


def takes_away(given):
    """Whether something in what a tool is called with takes away what is there, however deep it stands: {"values": {"Remove": True}}, {"steps": [{"do": "erase"}]}"""
    if isinstance(given, dict):
        return any(value not in (None, False, "", [], {}) and (TAKES.match(str(key)) or key == "do" and TAKES.match(str(value)) or takes_away(value)) for key, value in given.items())
    return isinstance(given, (list, tuple)) and any(map(takes_away, given))


def leans_on(steps, n, missed):
    """Why a step must not be done after what failed before it. Its area isn't there: one that names none would land in another. It takes something away: moving a chest is a copy there and then a
    remove here, and without the copy the chest would be lost. It goes on with the same thing: the name is given before the look"""
    tool, before = steps[n]["tool"], lambda k: f"step {k + 1}, which was not done"
    if missed and (takes_away(call_in(steps[n])[1]) or TAKES.search(tool)):
        return f"it takes something away, and that waits for {before(max(missed))}"
    same = next((k for k in missed if (what := steps[n].get("what")) and tool in LATER and (steps[k].get("what"), steps[k].get("area")) == (what, steps[n].get("area"))), None)
    if same is not None:
        return f"it goes on with the same thing as {before(same)}"
    newest = next((k for k in range(n - 1, -1, -1) if steps[k].get("tool") == "new_area"), None)
    if newest is None or tool == "new_area":
        return ""
    area = str(steps[n].get("area") or "").lower()
    if not area and newest in missed and "area" in mcp._tool_manager.get_tool(tool).fn_metadata.arg_model.model_fields:
        return f"it belongs into the area of {before(newest)}"
    lost = next((k for k in missed if area and steps[k].get("tool") == "new_area" and area in (name := str(steps[k].get("name") or "").lower(), area_code(name))), None)
    return f"its area is that of {before(lost)}" if lost is not None else ""


def by_itself(name):
    """Whether a tool is no step for do_steps: what follows depends on its answer, or it waits for a helper, and nobody could work meanwhile. In fast mode some of those begin with it early, see Ahead"""
    return name in ALONE or bool((own := library_tool(name)) and own.beside and not (own.ahead and hurried()))


class Ahead:
    """What takes long in a step that is still to come, such as painting, goes on beside the steps before it. One after the other, for each wants the whole graphics card"""
    def __init__(self, steps):
        self.those = [(n, own.ahead, call_in(step)[1]) for n, step in enumerate(steps) if "tool" in step and (own := library_tool(str(step["tool"]))) and own.ahead] if hurried() else []
        self.at, self.busy = -1, None

    def goes_on(self, n):
        """The next one from this step on begins, once the one before it has had its turn"""
        if self.at >= n or not (one := next((one for one in self.those if one[0] >= n), None)):
            return

        def early():
            with contextlib.suppress(Exception):  # the step itself says what is wrong
                one[1](one[2])
        self.at, self.busy = one[0], threading.Thread(target=early, daemon=True)
        self.busy.start()

    def ready(self, n):
        """It is the turn of this step: what was begun for it is waited for"""
        if self.at == n:
            self.busy.join()


def call_in(step):
    """A step of do_steps that is a whole tool -> [tool, what it is called with]"""
    return [str(step["tool"]), {key: value for key, value in step.items() if key != "tool"}]


def tools_done(calls):
    """The first of these calls [[tool, what it is called with]], and as many after it as can come into the module together, if nobody has to see them first -> (how many, [what to say] for each)"""
    if in_one_go() and not looks_first() and len(calls) > 1 and its_module() and not open_wish() and not left_over() and not held.only_click():
        calls = [*itertools.takewhile(lambda one: not (one[0] in TAGGED and flags.mentioned(one[1])), calls)]
        steps = [[name, mishaps().meant(name, as_step(given))[0]] for name, given in calls]
        for name, given in steps:
            allowed_now(name, given, None)
        many, said, made = made_together(steps)
        if many:
            in_it_now(made)
            follow_along(steps[many - 1][1])
            return many, [[*part, *filter(None, [in_the_world(given, name not in LOOKS).strip()])] for part, (name, given) in zip(said, steps)]
    (name, given), token = calls[0], in_steps.set(True)
    try:
        answer = mcp._tool_manager.get_tool(name).fn(**given)
    finally:
        in_steps.reset(token)
    return 1, [answer if isinstance(answer, (list, tuple)) else [answer]]


@tool
def write_script(name: str, code: str):
    """Replace ALL text in the script tab that is in front. Open the script editor first. name: as it is or will be
    saved. verify_script then compares both."""
    drv = now()
    drv.seen[name.lower().removesuffix(".nss")] = saved_script(name)
    drv.check.fresh.discard(name.lower().removesuffix(".nss"))
    untouched.setdefault(name.lower().removesuffix(".nss"), saved_script(name) or "")
    return act("write_script", script=name, code=colortext.in_script(code) if themselves else footprint.on_script(code))  # what somebody writes with their own hand has no line of ours


untouched = {}  # script -> what it was before the agent's changes, until they compile: hints are only about what it wrote


def saved_script(name):
    if not session:
        return None
    data = now().check.files().get(name.lower().removesuffix(".nss") + ".nss")
    return None if data is None else data.decode(colortext.WHOLE).replace("\r\n", "\n")


def script_text(name):
    """The newest text of a script. -> (text, where it is from)"""
    drv, name = session, name.lower().removesuffix(".nss")  # the game's own can be read before a module is open
    saved = saved_script(name)
    if drv and name in drv.codes and saved == drv.seen.get(name):  # entered since, and nobody else saved another version
        return drv.codes[name].replace("\r\n", "\n"), "what you entered last, not saved in the module yet"
    if saved is not None:
        return saved, "the saved module"
    try:
        data, origin = found_file(name + ".nss", content.in_module(drv.check)[0] if drv else ())
    except ValueError as err:
        try:
            if other := reference.script(name):
                return other
        except ValueError as several:
            raise ToolError(str(several)) from err
        raise ToolError(f"There is no script {name} in the module, its haks or the base game.") from err
    return data.decode(colortext.WHOLE).replace("\r\n", "\n"), origin


def script_meant(name):
    """(its name, what to say about it first, (text, where it is from)) of a script that was asked for by its name, or by what it does"""
    try:
        return name, "", script_text(name)
    except ToolError as err:
        said = next(filter(None, (meant(name, module_haks(), DATA) for meant in reference.MEANT)), None)
        if not said:
            raise
        if not said[0]:
            raise ToolError(f"{err} {said[1]}") from err
        return said[0], f"{said[1]}\n", script_text(said[0])


@tool
def read_script(name: str, contains: str | None = None, first_line: int = 1) -> str:
    """Read any script with line numbers: from the module, its haks or the game, such as 'nw_c2_default7' or the include 'nw_i0_generic'. contains: only the lines
    with that text and a few around them, such as a function's name; 'nwscript' holds every engine function. Long ones come in parts: first_line starts further down."""
    name, about, (text, origin) = script_meant(name)
    lines = text.split("\n")
    if contains:
        hits = [n for n, line in enumerate(lines) if contains.lower() in line.lower()]
        rows = sorted({n for hit in hits[:25] for n in range(max(0, hit - 3), min(len(lines), hit + 4))})
        head = f"{len(hits)} lines contain {contains!r}" + (", the first 25 follow" if len(hits) > 25 else "")
    else:
        rows, head = range(max(0, first_line - 1), len(lines)), f"From line {max(1, first_line)} to the end"
    out, room = [], 14000
    for n in rows:
        room -= len(lines[n]) + 6
        if room < 0:
            head = f"CUT after line {out[-1][0] if out else n}: go on with first_line"
            break
        out.append((n + 1, f"{n + 1:>5}  {lines[n]}"))
    return f"{about}{name}, {len(lines)} lines, from {origin}. {head}.\n" + "\n".join(line for _, line in out)


@functools.cache
def catalog_in(path):
    return catalog.Catalog(path)


reference.keep = lambda *what: catalog_in(DATA / "known.db").kept(*what)


def all_known():
    """[Source] of everything that is known here, but for what is only the user's"""
    guides = {topic: HERE / "guides" / f"{topic}.md" for topic in GUIDES if topic not in shelf.guides()} | shelf.guides()
    homes, tables = {tool.do.__name__: library.folder for library in shelf.SHELF.values() for tool in library.tools}, []
    with contextlib.suppress(ValueError, OSError):  # that submodule is optional
        tables = [lookup.of_tables(*reference.listed("tables"))]
    who = lookup.Find("who does what", 'guide("who")', "Which library or tool is there for a wish, what the engine makes first and what libraries add, in which order tools are called")
    return [*lookup.of_files(guides, study.files()),
            *lookup.of_tools(((homes.get(one.name, HERE), one.name, MORE.get(one.name) or one.description) for one in mcp._tool_manager.list_tools()),
                             ((library.folder, name, trap) for library in shelf.SHELF.values() for name, trap in library.traps.items())),
            lookup.of_docs(HERE.parent / "docs" / "PITFALLS.md"), lookup.of_rows("the rest", [who, *lookup.from_causes()]), *tables, *lookup.of_libraries(module_haks(), DATA)]


def looked_through():
    """Everything that is known here, ready to be searched. What stays the same is read once, see catalog.py"""
    own = [*(lookup.Find("what went wrong here before", f'guide("{row["tool"]}")', line.lstrip("- ")) for row, line in mishaps().told_of() if row["helped"]),
           *lookup.from_faults(logbook()), *lookup.from_notes((session.memory if session else skills.Memory(DATA)).notes()), *web_kept().finds()]
    return catalog_in(DATA / "known.db").search([*all_known(), lookup.of_rows("the user's own", own, private=True)], lookup.ALIKE)


def read_ahead():
    """After an update its guides are read anew, and that takes a second: so it is done before anybody asks for them. At any other start all lies in the file, and nothing is read"""
    with contextlib.suppress(Exception):  # whoever asks later hears what is wrong
        catalog_in(DATA / "known.db").prepare(all_known(), lookup.ALIKE)


def found_here(question, search):
    """[(how well it fits, a passage)] of those that answer the question: also lines of the game's scripts with a name that it holds, and pieces of the user's store"""
    out = []
    if fault := pitfalls.read(question):
        why = pitfalls.known(fault)
        out.append((1, lookup.Find("faults of the toolset", f'guide("fault {fault.address or fault.words[:60]}")', (f"{pitfalls.because(why)} " if why else "") + f"{pitfalls.TYPES[fault.type].means} {pitfalls.TYPES[fault.type].helps}")))
    rows = search.answers(question)
    for name in [one for one in dict.fromkeys(lookup.NAME.findall(question)) if not one.endswith(".2da")][:2]:
        with contextlib.suppress(ValueError, OSError):
            if lines := reference.search(name, "game")[:2]:
                rows.append((0.9, lookup.Find("the game's scripts", f'look_up("{name}", where="game")', " | ".join(lines))))
    with contextlib.suppress(ValueError, OSError):
        words = " ".join(dict.fromkeys(short if word.startswith(short := lookup.stem(word)) else word for word in lookup.telling(question)))  # it finds words by their beginning
        said = storage.look(words).splitlines()
        if len(said) > 1 and " hit" in said[0] and "none with all" not in said[0]:
            rows.append((0.8, lookup.Find("the user's store", f'store("look", "{words}")', said[1])))
    met = [(shelf.of(meets), found) for meets in lookup.MEETS if (found := meets(question, module_haks(), DATA))]
    out += lookup.joined(rows, [one for _, found in met for one in found], {page for library, _ in met if library for page in library.pages()})
    theirs, named = search.guests_say(question)
    return lookup.joined(out, theirs) if named else out + theirs  # what others wrote stands behind all that is known here, unless they are asked and have more to say


def words_out(question, search):
    """What of a question may go to the web"""
    names = [os.environ.get("USERNAME", ""), os.environ.get("COMPUTERNAME", ""), Path.home().name, *([session.module.stem.removesuffix("_agent")] if session and session.module else [])]
    files = functools.cache(lambda: [name.encode("cp1252", "replace").lower() for name in own_files()] + [data.lower() for data in own_files().values()])
    return lookup.goes_out(question, search.known, names, lambda word: any(re.search(rb"(?<![a-z0-9])" + re.escape(word.lower().encode("cp1252", "replace")) + rb"(?![a-z0-9])", data) for data in files()))


@functools.cache
def kept_in(path):
    return lookup.Kept(path)


def web_kept():
    """What was read on the web before"""
    return kept_in(DATA / "looked_up.json")


found_before = {}  # {question: (the Search, when, what it found)}


def found_once(question, search):
    """found_here, for all of one call: whether the user has to be asked for the web, the same once more when they said it, and the answer itself"""
    before, when, rows = found_before.get(question, (None, 0, []))
    if before is not search or time.time() - when > 600:
        found_before.clear()
        rows = found_here(question, search)
        found_before[question] = search, time.time(), rows
    return rows


no_web = 0.0  # so long the user's no to the web counts for questions that find nothing here. Who asks with web=true may ask them again


def wants_web(given):
    """Whether look_up has to ask the user for the web: it was told to look there, or nothing here answers the question"""
    if given.get("where") == "wiki":  # the pages are here, too: only who wants the newest list goes out for it
        return bool(given.get("web")) and settings.of("web") != "offline"
    if (given.get("where") or "all") != "all" or settings.of("web") == "offline" or not lookup.asked(given["question"]):
        return False
    search = looked_through()
    if not given.get("web") and (time.time() <= no_web or found_once(given["question"], search)):
        return False
    words = words_out(given["question"], search)
    return bool(words) and not web_kept().of(words)


def web_words(given):
    return "" if given.get("where") == "wiki" else " ".join(words_out(given["question"], looked_through()))


ONLINE["look_up"] = lambda given: "wiki" if given.get("where") == "wiki" else "lookup", wants_web, web_words


def from_the_web(question, search):
    words = words_out(question, search)
    if not words:
        return "Nothing went to the web: without the names of the user's own things no word is left to look for. Ask in general words, such as \"door between two areas\"."
    pages, silent = [(row["title"], row["text"], row["link"]) for row in web_kept().of(words)], []
    if not pages:
        allowed.online("lookup")
        tools = [one.name for one in mcp._tool_manager.list_tools()]
        try:
            pages, silent = lookup.Web(functools.partial(online.fetch, what="lookup")).about(words, lambda word: search.rare(lookup.stem(word.lower())), tools)
        finally:
            allowed.stay_offline("lookup")
        pages = [(title, text, link) for title, text, link in lookup.best_pages(pages, " ".join(words))]
        if pages:
            web_kept().add(words, pages)
    web_kept().last = [link for *_, link in pages]
    asked = f"(Asked for: {' '.join(words)}.)"
    return f"{lookup.from_web(pages, silent)}\n{asked}" if pages else f"The web has nothing that fits, either{f', and {chr(44).join(silent)} gave no answer' if silent else ''}. {asked} Other words may find more."


@tool
def look_up(question: str, where: Literal[("all", "module", "wiki", *reference.PLACES)] = "all", web: bool = False) -> str:
    """Unsure? The few lines that matter of all guides, notes, faults, functions, tables and the store.
    Nothing fits? The user is asked for the web; web=true: at once.
    where: only there, each line with that text; functions by plain words, wiki: pages and calls.

    module: every text and script of it, such as "nw_it_torch001". wiki: the pages about it, each with its address and the calls it needs, "page Shops": its text, web=true: the newest list from the net, too. {places}. read_script then shows a script."""
    global no_web
    if where not in ("all", "wiki"):
        return searched(question, where)
    if not lookup.asked(question):
        raise ToolError("Ask with a word that says what it is about, such as \"door between two areas\".")
    if where == "wiki":
        return on_the_wiki(question, web)
    said_no, search = ("no lookup", False) in allowed.once, looked_through()
    no_web = time.time() + 1800 if said_no else no_web
    rows, trouble, heard = found_once(question, search), "", search.heard(question)
    found_before.clear()
    if settings.of("web") == "offline":
        trouble = "\nThe user wants nothing looked up on the web." * web
    elif web or said_no or not rows and time.time() > no_web:
        try:
            said = from_the_web(question, search)
            return "\n".join([*told_with_pages(rows, heard, 500, 1), said])
        except allowed.NotAllowed as err:
            trouble = f"\nNot looked up on the web: {err}"
    if lines := told_with_pages(rows, heard):
        web_kept().last = [find.call for _, find in rows if find.call.startswith("https:")]
        return "\n".join(lines) + (trouble or "\nNot enough? web=true asks the user for the web.")
    near = told_with_pages([one for one in search.best(question)[:3] if one[0] > 0.3], heard, 500, 2)
    return "Nothing here answers that." + trouble + ("\nThe nearest:\n" + "\n".join(near) if near else "")


def on_the_wiki(question, web):
    """Its pages about that, from the list in this copy, and with web=true from the one on the net, too. "page Shops": the text of that page"""
    if question.lower().startswith("page ") and (got := wikisearch.page(question[5:])):
        return got[1][:14000] + ("\nCUT: ask about one part of it" if len(got[1]) > 14000 else "")
    if not web:
        return wikisearch.told(question)
    if settings.of("web") == "offline":
        return wikisearch.told(question, trouble="\nThe user wants nothing looked up on the web: this is what the copy here knows.")
    try:
        allowed.online("wiki")
        return wikisearch.told(question, wikisearch.live(functools.partial(online.fetch, what="wiki")))
    except allowed.NotAllowed as err:
        return wikisearch.told(question, trouble=f"\nThe newest list wasn't read: {err}")
    except (OSError, ValueError, KeyError, TypeError) as err:
        return wikisearch.told(question, trouble=f"\nThe newest list gave no answer ({type(err).__name__}): this is what the copy here knows.")
    finally:
        allowed.stay_offline("wiki")


def told_with_pages(rows, question, room=lookup.ROOM, most=4):
    """The lines of look_up, and below them the pages of the wiki that tell more, with the library behind each"""
    chosen = lookup.chosen(rows, question, room, most)
    return [*(line for _, line in chosen), *wikipages.lines(find for find, _ in chosen)]


def since_twice(find, line):
    return "\n".join([f"({lookup.STUCK}, since it came twice: {line}", *wikipages.lines([find])]) + ")"


AGAIN = "When it fails again"  # the part of the guide nwscript that says more than its table of errors


def about_compiler(message):
    """For a script that didn't compile the same way twice: their own note about this message, else a passage of the pitfalls, else what the guide says for the second time -> (Find, line) or None.
    The table of errors is left out: its row stood in the first answer already"""
    notes = lookup.from_notes((session.memory if session else skills.Memory(DATA)).notes())
    guides = {topic: HERE / "guides" / f"{topic}.md" for topic in ("pitfalls", "nwscript")}
    found = [*notes, *lookup.guide_finds("pitfalls", guides["pitfalls"]), *(one for one in lookup.guide_finds("nwscript", guides["nwscript"]) if AGAIN in one.where)]
    find = next((one for one in found if message.lower() in one.text.lower()), None)
    return (find, f"{find.where} [{find.call}]: {find.text}") if find else None


def known_about(tool, text):
    """One passage for who got the same refusal twice, or did the same again. The program looks, for a small model doesn't think of it"""
    with contextlib.suppress(ValueError, OSError):
        if said := slips.compiler_said(text):
            return since_twice(*found) if (found := about_compiler(said)) else ""
        search = looked_through()
        said = lookup.sentences(re.sub(r"(?<!\w)'[^'\n]*'(?!\w)|\"[^\"\n]*\"", " ", text.split("\n")[0]))[:2]
        words = [" ".join(word for word in lookup.telling(one[:200]) if lookup.stem(word) in search.known) for one in (said[0], " ".join(said))] if said else []  # what nobody here knows is only a name
        if not (question := next((one for one in words if " " in one), "")):  # the second sentence only if the first says too little: one word stands in too many places
            return ""
        rows = [(part, find) for part, find in search.best(question, tool) if part >= (lookup.ENOUGH if lookup.is_about(find, tool) else 0.7 if question.count(" ") > 1 else 2)]
        rows.sort(key=lambda row: row[1].where != f"about {tool}")  # what the tool says of itself comes before what others say of it
        if chosen := lookup.chosen(rows, question, 420, 1):
            return since_twice(chosen[0][0], chosen[0][1][2:])
    return ""


def searched(text, where):
    """Every line of the scripts or tables of one place with that text"""
    if where == "module":
        try:
            return everywhere.told(now().check.files(), text) or f"Nothing in the module contains {text!r}"
        except ValueError as err:
            raise ToolError(str(err)) from err
    haks = module_haks()
    try:
        if answer := reference.PLACES[where].answer:  # a library's own search
            said = answer(text, haks, (session.memory if session else skills.Memory(DATA)).notes(), DATA)
        else:
            said = "\n".join(reference.search(text, where))
            for also in reference.ALSO:
                said = also(text, where, haks, said, DATA)
    except (ValueError, OSError) as err:
        raise ToolError(str(err)) from err
    return (said[:14000] + "\nCUT: search for something longer" if len(said) > 14000 else said) or f"Nothing in {where} contains {text!r}"


@tool
def change_script(name: str, changes: list[dict[str, str]], save_as: str | None = None):
    """Change parts of a script and leave the rest exactly as it is. Each change is {"old": text that is in the script exactly once, "new": its replacement}, copied
    without line numbers. Also for one of the game's own scripts: save_as gives the changed copy another name. Then compile_script."""
    text, origin = script_text(name)
    text = colortext.read(text)  # as read_script has told it
    for number, change in enumerate(changes, 1):
        old, new = (str(change.get(part, "")).replace("\r\n", "\n") for part in ("old", "new"))
        count = text.count(old) if old.strip() else 0
        if not count and old.strip():  # copied with other spaces at the ends of lines
            lines = r"[ \t]*\n[ \t]*".join(re.escape(line.strip()) for line in old.strip().split("\n"))
            alike = list(re.finditer((r"[ \t]*" if old[0] in " \t" else "") + lines + (r"[ \t]*\n" if old.endswith("\n") else ""), text))
            old, count = alike[0].group() if len(alike) == 1 else old, len(alike)
            count = max(count, text.count(old))
        if count != 1:
            raise ToolError(f"Change {number}: its old text is " + (f"{count} times in the script. Give more of the lines around it."
                            if count else "not in the script. Copy it exactly from read_script.") + " Nothing was changed.")
        text = text.replace(old, new)
    target = (save_as or name).lower().removesuffix(".nss")
    now().seen[target] = saved_script(target)
    untouched.setdefault(target, script_text(name)[0])
    if not now().desktop.takes_mouse:
        open_script(target)
    done = act("write_script", script=target, code=footprint.on_script(text))
    note = f"{len(changes)} changes in {name}, taken from {origin}. Now compile_script({target!r})."
    return [note, *done] if isinstance(done, list) else done


def scripts_open(desk):
    """The scripts that are open in the script editor, and which one is in front: ([names], number). A * behind a name says that it isn't saved"""
    names, front = next(((names, front) for _, names, front in desk.tabs() if not {"Compiler", "Functions"} & set(names)), ([], 0))
    return [name.strip(" *").lower() for name in names], front


def open_script(script):
    """Brings the script to the front in the script editor: its own tab, or a new one. Others that are open there stay as they are"""
    if windowless():
        return now().edits(script)
    desk, work = background(), jobs()
    there = f"{script}.nss" in now().check.files()
    if desk.form()["class"] != "TdlgScriptEditor":
        work.do("choose", path=["Scripts", script], count=2) if there else work.do("menu", command="script editor")
        return desk.code_box()  # waits until it is open
    names, front = scripts_open(desk)
    if script in names:
        if names[front] != script:
            work.do("tab", tab=script)
        return None
    if not there:
        work.do("button", text="Create a new file")
    else:
        work.do("button", text="Open an existing file")
        work.expect("TdlgResOpen")
        work.do("field", id="Resource Name", value=script)
        work.do("button", text="Open")
    if not desk.until(lambda: (now_open := scripts_open(desk))[0] and now_open[0][now_open[1]] not in names, 5):
        raise ToolError(f"{script} didn't open beside {', '.join(names)}. Look.")


@tool
def make_script(name: str, code: str):
    """QUICKEST way to write a script: opens the editor, puts in ALL of the code, compiles, saves the module and compares. For a new script,
    or to replace one completely; for a few lines use change_script. If it doesn't compile, the answer says why and the editor stays
    open: call make_script again with the corrected code."""
    drv, script = now(), name.lower().removesuffix(".nss")
    if not re.fullmatch(r"\w{1,16}", script):
        raise ToolError("The name has 1 to 16 letters, digits and _")
    if code.lstrip().startswith("{"):  # chosen from the list of the script wizard, see guide("scripts")
        code = scriptwizard.chosen(script, code, module_haks())
    open_script(script)
    write_script(script, code)
    told = compile_script(script)
    if not str(told[0]).startswith("COMPILED"):
        if themselves and windowless():  # who writes with their own hand goes on later with what isn't finished yet. For an agent the editor stays open, to mend it
            drv.act("button", {"text": "Exit"})
            jobs().saved()
        return told
    drv.act("button", {"text": "Exit"})
    jobs().waiting()
    jobs().saved()
    return shown(f"{told[0]}\nSaved. {proven(script)}")


def scripts_made(scripts, at_once=8):
    """The same for several scripts {name: code}, without closing the editor each time -> [what went wrong]"""
    if isinstance(session, rehearsal.OnStage):  # only the toolset compiles, so an error in one is told after the yes
        session.check.kept |= {f"{name}.nss": colortext.script_file(code.replace("\r\n", "\n").replace("\n", "\r\n")) for name, code in scripts.items()}
        for name in scripts:  # what was compiled before says something else, and with it the script would count as ready
            session.check.kept.pop(f"{name}.ncs", None)
        return []
    failed, names, desk = [], list(scripts), background()
    for k in range(0, len(names), at_once):
        for script in names[k:k + at_once]:
            open_script(script)
            write_script(script, scripts[script])
            answer = compile_script(script)
            if not str(answer[0]).startswith("COMPILED"):
                failed.append(f"The script {script} doesn't compile yet, change_script can mend it: {answer[0]}")
        now().act("button", {"text": "Exit"})
        jobs().waiting()
        desk.until(lambda: desk.form()["class"] != "TdlgScriptEditor", 10)
    jobs().saved()
    files = now().check.files()
    return failed + [f"The script {name} is not in the saved module" for name in names if f"{name}.ncs" not in files and not any(name in words for words in failed)]


def went_in(script):
    """Whether the script lies in the toolset's folder letter by letter as it was entered. Compiling puts it there"""
    drv = now()
    file = handover.there(folder).get(f"{script}.nss") if (folder := handover.folder_of(drv.module, drv.check.files())) else None
    return not file or normal_code(file.read_bytes().decode(colortext.WHOLE)) == normal_code(drv.codes.get(script, ""))


def all_compiled(drv):
    """Every script of the module through the compiler, in one step"""
    if not windowless():
        raise ToolError("Only an open module without Aurora's windows can do that in one step. In Aurora its menu does it: choose_menu, Build > Build Module.")
    try:
        told = drv.every_script()
    except ValueError as err:
        raise ToolError(str(err)) from None
    jobs().saved()
    return shown(told, 0)


@tool
def compile_script(name: str):
    """Save and compile the script tab in front under this name. Errors come with their line, the code around it and the likely cause. Use after write_script. "*": all scripts of the module."""
    drv, desk = now(), background()
    if name.strip() == "*":
        return all_compiled(drv)
    script, began, named, messages = name.lower().removesuffix(".nss"), time.time(), False, []
    if windowless():
        if desk.script != script:
            drv.edits(script)
    elif desk.form()["class"] != "TdlgScriptEditor":
        raise ToolError("The script editor isn't in front.")
    names, front = scripts_open(desk)
    if names and names[front] != script and not names[front].startswith("untitled"):
        raise ToolError(f"The tab in front is {names[front]}, not {script}. Nothing was compiled. choose_tab brings another one to the front.")
    drv.act("key", {"keys": "f7"})
    while time.time() - began < 25:
        desk.panic.sleep(0.1 if desk.fast else 0.6)
        if waiting := drv.question():
            if "void main" in waiting[1] and re.search(r"\bint\s+StartingConditional\s*\(", drv.codes.get(script, "")):
                drv.act("button", {"text": "Yes"})  # a condition for a conversation has no main()
                continue
            if waiting[2] != ["OK"]:
                return shown("Not compiled yet.", 0)
            messages.append(f"It said: {waiting[1]}\n  {popups.advice(waiting[1])}")
            drv.act("button", {"text": "OK"})
            continue
        if desk.form()["title"] == "Save Resource":
            if named:
                return shown("The name wasn't accepted.", 0)
            jobs().do("field", id="Resource Name", value=script)
            drv.act("button", {"text": "Save"})
            named = True
        elif found := drv.verdict(script, round(time.time() - began) + 1):
            summary, details, desk.compiled = found
            if getattr(desk, "pasted", False) and not went_in(script):  # a part got lost, so it is typed instead
                desk.board = False
                write_script(script, drv.codes[script])
                return compile_script(script)
            good = "0 errors" in summary.lower() or "successfully" in summary.lower()
            details = [] if good else details
            if good:
                drv.check.stale.pop(script, None)  # it did compile now, also if only comments changed and the result is the same
                drv.check.fresh.add(script)
            told = [compiler.explain(line, script, drv.codes.get(script, "")) for line in details]
            tips = [tip for after in compiler.AFTER for tip in after(script, good, drv.codes[script], untouched[script], details, DATA)] if script in drv.codes and script in untouched else []
            tips += [line for reads in compiler.READS for line in reads(drv.codes[script], untouched[script])] if good and script in drv.codes and script in untouched else []
            if good:
                untouched.pop(script, None)
            return shown("\n".join([("COMPILED: " if good else "NOT COMPILED: ") + summary, *messages, *told, *tips]
                                   + ([] if good or told or messages else ["Read the error in the picture."]) + ([] if good else [f'More: guide("nwscript"), {wikipages.link("nwscript")}'])), 0)
    return shown("The compiler's answer couldn't be read. Read it in the picture.", 0)


# ---- by name (background mode) -----------------------------------------
def background():
    if now().desktop.takes_mouse:
        raise ToolError("This needs background mode. Use clicks and keys instead.")
    return now().desktop


@tool
def choose_menu(command: str):
    """Choose a main menu command by name, such as 'file save', 'area wizard', 'script editor' or 'undo'. An unknown name
    lists them all."""
    background()
    return act("menu", command=command)


@tool
def choose_popup(command: str):
    """Pick a command by name from the right-click menu that is open now, such as 'Edit Copy' or 'Properties'."""
    background()
    return act("popup", command=command)


@tool
def save_preview(name: str) -> str:
    """Save a small, low-quality picture of the toolset for the user, when they ask for one. Returns its path: give it to
    them. It is deleted after a day."""
    path = pictures_of.picture(now().desktop.screenshot(), PREVIEWS, name)
    return f"{path} ({path.stat().st_size // 1024} KB)"


@tool
def clear_previews() -> str:
    """Delete all pictures and videos that save_preview and stop_recording made, when the user asks. Else they are
    deleted after a day, and never more than 20 (50 MB) are kept. To keep one, the user copies it elsewhere."""
    return f"Deleted {pictures_of.tidy(PREVIEWS, 0)}."


@tool
def start_recording(width: int = 1024, frames_per_second: int = 4) -> str:
    """Film the toolset, small, while you go on working, when the user asks for it. Up to 5 minutes, until stop_recording."""
    global recording
    desk = background()
    if recording:
        raise ToolError("Already recording")
    recording = pictures_of.Recorder(desk.frame, max(320, min(width, 1280)), max(1, min(frames_per_second, 8)))
    return "Recording."


@tool
def stop_recording(name: str) -> str:
    """End the video and save it as an animated AVIF, which any browser plays. Returns its path: give it to the user. It
    is deleted after a day."""
    global recording
    if not recording:
        raise ToolError("Nothing is being recorded")
    done, recording = recording, None
    path, length = done.finish(PREVIEWS, name)
    return f"{path} ({length:.0f} seconds, {path.stat().st_size // 1024} KB)"


@tool
def read_lists(under: list[str] | None = None, contains: str | None = None) -> str:
    """Rows of the trees and lists on screen, such as palettes and the module contents, from the top level. under: one branch, such as ["Weapons", "Bladed"], step
    by step. contains searches everything, which takes minutes in the item and creature palettes, so use under there."""
    desk, out = background(), []
    for hwnd, kind, box in desk.lists():
        if kind == "TTreeView" and not contains:
            rows = [" > ".join(names) for names in desk.branch(hwnd, under or [])]
        else:
            rows = [" > ".join(names) for names, _ in desk.list_rows(hwnd)]
        if contains:
            rows = [r for r in rows if contains.lower() in r.lower()]
        if rows:
            out.append(f"{kind} at {desk._box(box)}:\n  " + "\n  ".join(rows[:200])
                       + (f"\n  ...and {len(rows) - 200} more; use contains" if len(rows) > 200 else ""))
    return ("\n".join(out) or "Nothing found.") + f"\nStatus bar: {desk.status() or '(empty)'}"


@tool
def choose_item(path: list[str], count: Literal[1, 2] = 1, right_click_command: str | None = None,
                drag_onto: list[int] | None = None, number: int | None = None):
    """Click a row in a tree or list by its full path from the top, such as ["Terrain", "Water"]. count=2 opens it. right_click_command picks from its
    right-click menu, such as 'Edit Copy' or 'Properties'. drag_onto=[x, y] drags the row to that spot of the picture, such as an item onto a slot. A name may
    end in *. number picks one of several rows with the same name, from the top."""
    background()
    return act("choose", path=path, count=count, then=right_click_command, onto=drag_onto, number=number)


@tool
def read_form() -> str:
    """The front window's tabs, text boxes, choices, ticks and buttons, with values and ids for set_field. Most fields
    have their label, followed by the toolset's own name for it in brackets, which is unique: set_field and press_button take
    either, such as press_button('bBrowseOnClosed') for one of many '...' buttons."""
    desk = background()
    form = desk.form()
    lines = [f"{form['title']!r} ({form['class']})"]
    if (desk.question() or re.search("izard|ImportExport", form["class"])) and (words := desk.message(form["hwnd"])):
        lines.append(f"It says: {words}")
    if about := desk.about_file_window():
        lines.append(about)
    for _, names, front in desk.tabs():
        lines.append("Tabs: " + ", ".join(f"[{n}]" if i == front else n for i, n in enumerate(names)))
    for hwnd, _, name in desk.tables():
        rows, columns = desk.table_size(hwnd)
        lines.append(f"Table {name}: {rows} rows, columns {', '.join(columns)} (see read_table)")
    fields = desk.fields()
    if icons := [f for f in fields if f.get("drawn")]:
        lines.append("Icons for press_button: " + "; ".join(f"{f['name']} ({f['part']})" for f in icons))
    for f in fields:
        if f.get("drawn"):
            continue
        lines.append(f"{f['id']} {f['kind']} {f.get('name') or f.get('label', '')!r} ({f.get('part', '')}) = {str(f.get('value', ''))[:120]!r} at {f['box']}"
                     + (f" ({f['choices']} choices)" if "choices" in f else "") + (" greyed out" if "disabled" in f else ""))
    return "\n".join(lines[:250])


@tool
def set_parameters(values: dict[str, str]):
    """In the conversation editor: give the script of the selected line its parameters (the Name and Value table under it), on the
    tab 'Text Appears When ...' or 'Actions Taken'. Replaces what is there; {} empties it. Choose the script first. The
    script reads them with GetScriptParam("name"), always as text."""
    background()
    number = now().act("parameters", {"values": values})
    return shown(f"{now().said} (action {number}).")


@tool
def pick_color(part: str, number: int):
    """In the open color chart of a creature or item: part is Skin, Hair, Leather 1 ... as in its list, number the square,
    0 to 175, 16 in a row from the top left. The saved field (such as Color_Hair) holds the same number."""
    background()
    return act("color", part=part, number=number)


@tool
def choose_file(name: str, folder: str | None = None, replace: bool = False):
    """Finish an open Save or Open window, such as for exporting or importing: name of the file, folder: the whole path of the place the person asked for, else the
    one the window shows. Answers with the full path: tell it to the person. replace=true replaces an existing file, when the person wants that."""
    background()
    number = now().act("file", {"name": name, "folder": folder, "replace": replace})
    return shown(f"{now().said} (action {number}).")


@tool
def read_table(contains: str | None = None, table: str | None = None) -> str:
    """Rows of a table in the front window, such as skills, feats, spells, variables, portraits or load screens. contains
    keeps rows with that text. table is its name from read_form, needed if there are several."""
    desk = background()
    columns, rows = desk.table_rows(desk.table(table)[0])
    lines = [" | ".join(cells) for cells in rows.values() if any(cells)]
    lines = [line for line in lines if not contains or contains.lower() in line.lower()]
    return " | ".join(columns) + f"\n{len(lines)} rows\n" + "\n".join(lines[:300]) + ("\n...more: use contains" if len(lines) > 300 else "")


@tool
def choose_cell(row: str, column: str | None = None, value: str | None = None, table: str | None = None,
                button: Literal["left", "right"] = "left", count: Literal[1, 2] = 1):
    """Click a table cell: row is the text of a cell in that row, such as 'Hide', or of several cells if names repeat, such as
    'Animate Dead | Spells'. With value, make the
    cell hold it: a number, or true and false for ticks. For example choose_cell('Hide', 'Rank', '8') or
    choose_cell('Power Attack', 'Assigned', 'true')."""
    background()
    return act("cell", row=row, column=column, value=value, table=table, button=button, count=count)


@tool
def read_choices(id: int | str, contains: str | None = None) -> str:
    """What a choice box from read_form offers. In very long ones, such as script names, contains is needed and matches the
    beginning of the name."""
    names = background().choices(background().field_id(id), contains)
    return "\n".join(n for n in names if not contains or contains.lower() in n.lower()) or "Nothing matches."


@tool
def set_field(id: int | str, value: str):
    """Fill in a text box, pick a choice by its exact text, set a tick with 'true' or 'false', a slider with a number, or a color with '#RRGGBB'. id is the number from
    read_form, or the field's label if only one has it, such as 'OnEnter' or 'Tag', or its name in brackets, such as 'eTag'."""
    background()
    return act("field", id=id, value=value)


@tool
def choose_tab(name: str):
    """Open a tab of the front window by name, such as 'Statistics' or 'Classes'."""
    background()
    return act("tab", tab=name)


@tool
def press_button(text: str, number: int = 1):
    """Press a button of the front window by its text, such as 'OK' or 'Inventory', or an icon by its name from read_form, such
    as 'Paint Doors'. number picks among equal texts."""
    background()
    if now().opening:
        now().act("button", {"text": text, "number": number})
        return finish_opening()
    return act("button", text=text, number=number)


@tool
def move_camera(move: Literal["left", "right", "up", "down", "rotate_left", "rotate_right", "tilt_down", "tilt_up",
                              "zoom_in", "zoom_out", "reset"], amount: int = 1):
    """Move the camera in the open area to see it better. amount is the number of small steps. 'reset' looks straight down.
    Calibrate again before click_world."""
    background()
    if not 1 <= amount <= 40:
        raise ToolError("amount is 1 to 40")
    return act("camera", near=True, move=move, amount=amount)


@tool
def fit_view(area: str):
    """Open the area or bring it to the front, look straight down, zoom until the whole saved area is visible, and
    calibrate, so click_world is ready."""
    return shown(fit(area), near=True)


CAMERA_STEP, ZOOM_STEP = 1.25, 0.95  # what one press on the number pad moves the camera in meters, and what is left of its distance
CAMERA_FAR = 49  # meters from the ground after a reset


def over_middle(desk, drv, size):
    """Get the camera above the middle of the area. -> where exactly it is, if a reset doesn't put it there: None otherwise."""
    middle, before = (size[0] * 5, size[1] * 5), None
    for again in range(4):  # an area that is only just opening ignores the reset
        at = desk.camera_above()
        if at and math.dist(at, middle) < 3:
            return None
        if at and at == before:  # it does listen, and this is where it goes
            break
        before = at
        desk.panic.sleep(0.05 + 0.1 * again)
        drv.act("camera", {"move": "reset"})
        desk.panic.sleep(0.1)
    # For a few areas the toolset takes the corner for the middle. Right on the corner it often names no ground, as if the area were still loading. But then there is some up and right of it
    if not at and not desk.ground_beside():
        return None
    where = list(at or (0, 0))
    for _ in range(3):  # from the corner it isn't exact, so what it says on the way counts
        for axis, (more, less) in enumerate((("right", "left"), ("up", "down"))):
            presses = round((middle[axis] - where[axis]) / CAMERA_STEP)
            if presses:
                drv.act("camera", {"move": more if presses > 0 else less, "amount": abs(presses), "fine": True})
                where[axis] += presses * CAMERA_STEP
        desk.panic.sleep(0.1)
        if not (now_at := desk.camera_above()):
            return None
        if math.dist(now_at, where) < 3:
            return tuple(where)
        where = list(now_at)
    return None


def far_enough(desk, drv, size, land, above):
    """Take the camera so far away in one go that the whole area is in view, with a little space around it"""
    left, top, right, bottom = desk.view_box()
    wide, high = (right - left) / 2 - 12, (bottom - top) / 2 - 12
    x, y = above or (size[0] * 5, size[1] * 5)
    scale = min(wide / max(x, size[0] * 10 - x), high / max(y, size[1] * 10 - y))  # pixels for a meter
    away = (bottom - top) / 2 / math.tan(math.radians(22.5)) / scale + max(h for _, h in land.corner.values()) * land.set.step
    if presses := math.ceil(math.log(CAMERA_FAR / away) / math.log(ZOOM_STEP)):
        drv.act("camera", {"move": "zoom_out" if presses > 0 else "zoom_in", "amount": abs(presses), "fine": True})
        desk.panic.sleep(0.1)


def fit(area):
    from background import GridCut
    desk, drv, area = background(), now(), area.lower().removesuffix(".are")
    size = [drv.check.fields(f"{area}.are", side) for side in ("Width", "Height")]
    drv.show_area(area)
    land = Land(drv.check.files()[f"{area}.are"], tileset_named(drv.check.fields(f"{area}.are", "Tileset")))
    corners = None
    for last in (False, False, True):  # an area that was still opening may have ignored the reset: then once more
        drv.act("camera", {"move": "reset"})
        desk.panic.sleep(0.15 if desk.fast else 0.5)
        above = over_middle(desk, drv, size)
        far_enough(desk, drv, size, land, above)
        for _ in range(25):
            try:
                corners = desk.find_ground(size, land, above)
                break
            except GridCut:
                at = desk.camera_above()
                if not last and at and math.dist(at, above or (size[0] * 5, size[1] * 5)) > 6:
                    break  # the camera isn't where it should be
                drv.act("camera", {"move": "zoom_out"})
                desk.panic.sleep(0.1 if desk.fast else 0.25)
        if corners:
            break
    if not corners:
        raise ToolError("The area's outline wasn't found. Is this area's tab in front, and the grid on "
                        "(choose_menu 'display grid')? Hiding sounds or encounters can help. Otherwise zoom by hand and use "
                        "calibrate_view.")
    drv.set_view(corners, size, on_screen=True, lens=desk.lens)
    return f"Ready: all {size[0]} x {size[1]} tiles are in view and click_world is calibrated."


# ---- the area view ----------------------------------------------------
@tool
def calibrate_view(area: str, southwest: Point, southeast: Point, northeast: Point, northwest: Point) -> str:
    """Tell the server where the area's four grid corners are in the picture, so click_world can hit exact positions.
    Needs the whole grid in view (num5 looks straight down). The area must have been saved once."""
    drv = now()
    size = [drv.check.fields(f"{area}.are", side) for side in ("Width", "Height")]
    drv.set_view([southwest, southeast, northeast, northwest], size)
    return (f"Calibrated: {size[0]} x {size[1]} tiles, {size[0] * 10} x {size[1] * 10} m. Test one off-center spot and "
            "check it in the saved file. Calibrate again after moving the camera or opening another area.")


@tool
def click_world(spots: list[dict[str, float]], mode: Literal["corner", "tile", "meters"], keep_active: bool = False,
                outline: bool = False, turns: Literal[0, 1, 2, 3] = 0, button: Literal["left", "right"] = "left"):
    """Click spots in the area with what is chosen in the palette. Each is {"x":..,"y":..} from the southwest, on raised ground also "z" in
    meters. mode: 'corner' = grid corners for terrain, 'tile' = center of a tile for buildings, 'meters' = exact place of objects. keep_active: place it again and
    again. outline=true: the corners of a trigger or encounter. turns: quarter turns of a building. button "right" lowers the ground with the
    Raise/Lower brush."""
    return act("click_world", spots=spots, mode=mode, keep_active=keep_active, outline=outline or None,
               turns=turns or None, button=button if button != "left" else None)


@tool
def list_tilesets(contains: str = "") -> str:
    """Every tileset of the game and of the open module's haks, a line each: its code such as ttr01, name, indoors or outdoors, kinds of
    ground, number of buildings. contains: only those with this word in it, such as "Water", "indoors" or "castle"."""
    lines = [tilebook.summary(tileset_named(name)) for name in tilebook.every(module_haks())]
    return "\n".join(line for line in lines if contains.lower() in line.lower()) or f"No tileset with {contains!r}. Without contains, all are listed."


@tool
def describe_tileset(tileset: str, what: str = "", pictures: bool = False):
    """What a tileset can do: which kinds of ground can lie side by side, hills, where roads, streams, walls and corridors can run, every building with its size, doors and the ground it needs. tileset: its code such as 'ttr01', or its name.
    what: only buildings with this word or in this folder, such as "Barn". pictures shows them from above, to choose by look."""
    found = tileset_by(tileset)
    text = tilebook.describe(found, what)
    if not what:
        text += "".join(f"\n{said}" for about in tilebook.ABOUT for said in [about(found, module_haks())] if said)
    if not pictures:
        return text
    entries = [e for e in found.entries if not what or what.lower() in tilebook.shown(e).lower()] or found.entries
    more = f"\nThe picture has the first 36 of {len(entries)}: ask with what for others." if len(entries) > 36 else ""
    return [text + more, picture(tilesense.building_sheet(found, entries))] if entries else text


@tool
def describe_tiles(tileset: str, what: str = "", pictures: bool = False, note: dict[int, str] | None = None):
    """What the single tiles of a tileset SHOW: trees and how tall, rocks, a pond with reeds, a fallen log, graves, crates, mine timber ... Without what:
    everything there is, and on how many tiles. what: the tiles that show it, such as "logs" or "mushrooms"; pictures draws up to 36 of them. The same words
    work in shape_terrain's "look".

    note: remember for good what you saw on a tile, in a few words about what it is and what it is good for, {131: "hollow log across a path, a hideout"}: later
    you find it by these words."""
    found = tileset_by(tileset)
    if note:
        tilesense.note(found, note)
    if not what:
        kinds = ", ".join(f"{kind} on {n}" for kind, n in tilesense.kinds_of(found).most_common())
        return f"{found.file}, {found.title}: {len({n for looks in found.shapes.values() for n, _ in looks})} single tiles, buildings not counted.\nThey show {kinds or 'nothing but ground'}."
    hits = tilesense.find_tiles(found, what)
    if not hits:
        return f"No single tile of {found.file} shows {what!r}. Without what, everything there is is listed. Buildings and features: describe_tileset."
    proper = {name.lower(): name for name in (*found.terrains, *found.crossers)}
    say = lambda n: found.called.get(n) or proper.get(n, n)
    text = "\n".join(f"{n}: {tilesense.in_words(found, n)}; on {', '.join(sorted({say(t) for t, _ in found.tiles[n]}))}"
                     + (" on a slope" if len({h for _, h in found.tiles[n]}) > 1 else "")
                     + (f" with {', '.join(sorted({say(e) for e in found.edges[n] if e}))}" if any(found.edges[n]) else "") for n in hits)
    return [text, picture(tilesense.tile_sheet(found, hits))] if pictures else text


@tool
def original_areas(tileset: str, show: str = "", contains: str = ""):
    """How the game's own makers used a tileset: the areas of the original campaigns made with it, by name and size. show = one of these names: that one from above,
    with ground, roads, buildings and furniture. contains: only names with this word, such as "inn". Look at one or two before you design an area in a tileset you
    don't know. Nothing is copied."""
    found = tileset_by(tileset)
    if not show:
        return tilebook.examples(found, contains)
    text, are, git = tilebook.example(found, show)
    remarks, share = tilesense.review(are, found)
    return [f"{text}\n{share}", picture(tilesense.draw_area(are, git, found))]


def module_haks():
    if isinstance(session, rehearsal.OnStage) and session.over:  # what is only shown so far
        return [session.over, *session.haks]
    return content.in_module(session.check)[0] if its_module() else []


def module_tlk():
    return next((file[:-4] for file in reversed(owntext.over) if file.endswith(".tlk")), "") or (content.in_module(session.check)[1] if its_module() else "")


palette.own = lambda number: owntext.text(module_tlk(), number)


def tileset_named(name):
    return tilebook.load(name, module_haks())


def tileset_by(name, haks=None):
    """By its code or by the name people see. haks: others than those of the module, such as one that it gets later"""
    haks = module_haks() if haks is None else haks
    try:
        return tilebook.by_name(name, haks)
    except ValueError as err:
        raise ToolError(str(err)) from None


def corners_of(area):
    drv = now()
    name = f"{area.lower().removesuffix('.are')}.are"
    data = drv.check.files().get(name)
    if data is None:
        raise ToolError(f"{name} is not in the saved module")
    return read_corners(data, tileset_named(drv.check.fields(name, "Tileset")))


@tool
def area_map(area: str, picture_too: bool = False, seen_from: Literal["south", "west", "north", "east", "above"] = "south", people: bool = True):
    """The ground of a SAVED area as text maps, north at the top: terrain and height at every corner, roads, streams and walls by tile, rooms, and
    buildings with their quarter turns. picture_too draws it at an angle, seen_from="above" as a real map, a file for the user.

    Turns are counterclockwise. At an angle dots stand for doors (yellow), creatures (red) and placeables (white). The file lies in workspace/maps. people=False leaves people and monsters out of it: for a map that players may see."""
    clashes = corners_of(area)[3]
    drv, name = now(), f"{area.lower().removesuffix('.are')}.are"
    built = buildings(drv.check.files()[name], tileset_named(drv.check.fields(name, "Tileset")))
    built = "\nFeatures and buildings, by the tile that was clicked: " + ", ".join(
        f"{b['name']} at {tuple(b['tile'])}" + (f" turned {b['turns']}x" if b["turns"] else "") for b in built) if built else ""
    note = f"\nTiles disagree at {len(clashes)} corners, first {clashes[:10]}." if clashes else ""
    tileset, files = tileset_named(drv.check.fields(name, "Tileset")), drv.check.files()
    text = Land(files[name], tileset).picture() + note + built
    if tileset.interior:
        work = jobs()
        text += f"\n{work.rooms_told(work.rooms_in(name[:-4]))}"
    if seen_from == "above":
        try:
            seen, title = photographed(area, "above", people=people), jobs().shown(name[:-4])
            path = pictures_of.kept(seen, allowed.WORKSPACE / "maps", title)
            seen.thumbnail((1200, 1200))
            return [f"{text}\nThe map of {title} from above, north at the top: {path}. Give this path to the user.", picture(seen)]
        except ValueError as err:
            text, picture_too, seen_from = f"{text}\n{err}", True, "south"
    turn = ("south", "west", "north", "east").index(seen_from)
    return [text, picture(tilesense.draw_area(files[name], files.get(f"{name[:-4]}.git"), tileset, turn))] if picture_too else text


@tool
def review_area(area: str, wish: str = ""):
    """Look at a SAVED area as a person would, before you call it finished: places and doors nobody can walk to, roads that end in the open, repeated tiles,
    empty stretches, more or less than in the game's own areas. Fix what isn't meant so, and judge the
    picture: is there an entrance, a focal point, a reason for each thing? Is it what the user said? wish: their words; what they name and the area lacks is told, too."""
    drv, name = now(), f"{area.lower().removesuffix('.are')}.are"
    files = drv.check.files()
    if name not in files:
        raise ToolError(f"{name} is not in the saved module")
    tileset, git = tileset_named(drv.check.fields(name, "Tileset")), files.get(f"{name[:-4]}.git")
    things = [(f"the {o['kind']} {o['tag'] or o['resref']}", o["x"], o["y"]) for o in (objects_in(git) if git else ()) if o["kind"] in ("creature", "door")]
    remarks, share = tilesense.review(files[name], tileset, things)
    more = tilesense.remarks(files, module_haks(), name[:-4], wish)
    remarks = sorted([*remarks, *(one for one in more if one[0])], key=lambda one: -one[0])
    answers = [text for weight, text in more if not weight]
    said = "\n".join([*answers, *(f"{'IMPORTANT' if weight == 3 else 'Question' if weight == 2 else 'Maybe'}: {text}" for weight, text in remarks[:14])])
    if wish and not (answers and demands.only_asks(wish)):  # "why doesn't the guard walk?" has its answer, and no list of what is still to be made
        global told_once
        told_once = " ".join(wish.split()), one.number if (one := open_wish()) else 0  # from now on the page has the list for each step of this preview
        asked, beside = demands.next_door(demands.checked(demands.heard(wish), files, (name[:-4],)), files, gameplay.transitions(files)[0], name[:-4])
        apart, rest = demands.apart(wish)
        for one in asked:  # nobody has to come here who is behind the next door, and no ship of which somebody only tells
            if one.start >= 0 and (one.kind in ("talk", "quest") or one.state == demands.THERE and one.area not in ("", name[:-4])):
                rest = rest[:one.start] + " " * len(one.words) + rest[one.end:]
        calls = [f"IMPORTANT: {one.words!r}: {one.why}. {demands.way(one).replace('AREA', name[:-4])}" for one in asked if one.how and one.state in (demands.MISSING, demands.WRONG) and any(one.start == other.start for other in apart)]
        said = "\n".join((*filter(None, [demands.told(asked, 6, {jobs().shown(other): words for other, words in beside.items()})]), *calls, *lacking(rest, name[:-4], jobs()), *filter(None, [said])))
    heard = earshot.told(earshot.of_area(scenes.Stage(DATA / "stage", module_haks(), None, files), load_gff(git)[0] if git else {}, load_gff(files[name])[0]))
    return [f"{said or 'Nothing stands out.'}\n{share}\n{heard}", picture(tilesense.draw_area(files[name], git, tileset))]


@tool
def list_door_slots(area: str) -> str:
    """Where doors can stand in a SAVED area: the spots its buildings and walls have for them, in meters for
    click_world, the tag of the door there already, and generic=false where the tile dictates its look."""
    drv, name = now(), f"{area.lower().removesuffix('.are')}"
    files = drv.check.files()
    if f"{name}.are" not in files:
        raise ToolError(whereto.no_area(area, area_names()))
    slots = door_slots(files[f"{name}.are"], tileset_named(drv.check.fields(f"{name}.are", "Tileset")))
    return brief.table(doors_near(slots, drv.check.fields(f"{name}.git", "Door List"))) if slots else "No door slots."


@tool
def verify_terrain(area: str, corners: list[dict[str, Any]]) -> str:
    """Check saved terrain. Each entry is {"x": corner, "y": corner, "terrain": name}, and "height": level if wanted."""
    _, _, seen, _ = corners_of(area)
    wrong = []
    for want in corners:
        got, high = seen.get((int(want["x"]), int(want["y"])), ("nothing", 0))
        if "height" in want and high != int(want["height"]):
            wrong.append(f"({want['x']}, {want['y']}) is at height {high}, not {want['height']}")
        if "terrain" in want and got != str(want["terrain"]).lower():
            wrong.append(f"({want['x']}, {want['y']}) is {got}, not {want['terrain']}")
    return checked((bool(corners) and not wrong, "; ".join(wrong[:30]) or f"{len(corners)} corners match."))


# ---- saving and checking ----------------------------------------------
@tool
def save_module(name: str = ""):
    """Save, and wait until the file really changes. Lists what the save changed. name: as a new module, too."""
    passed, why = now().save()
    if passed and name:
        try:
            twin = filelist.under(name, now().module)
        except (ValueError, OSError) as err:
            raise ToolError(f"{str(err).rstrip('.')}. {now().module.name} itself is saved.") from None
        why += f"\nAll of it is in {twin.name}, too. You still work in {now().module.name}: open_module(\"{twin.stem}\") goes on in the new one."
    left_out = f"\nPreview {one.number} is only shown so far, nothing of it is in the module. Ask the user whether you shall make it." if (one := open_wish()) else ""
    return shown(("SAVED: " if passed else "NOT SAVED: ") + why + left_out)


@tool
def update_original(module: str, user_said: str | None = None) -> str:
    """Replace the user's own module with the saved work from its copy NAME_agent.mod; a backup is made first. Call it when a piece of work is finished and saved,
    first without user_said: that changes nothing and gives the question for the user, who must have tested the copy. After their yes call it again with user_said =
    their own words, never yours. With a file dont_ask.txt of the user the first call replaces it at once. Never make that file."""
    return Original(module_path(module), DATA, OPT_OUT).replace(user_said, by_hand=bool(themselves))


@tool
def inspect_module(name: str | None = None) -> str:
    """Saved module. No name: areas, scripts, last save. An area: what stands
    there. Somebody: what they wear. 'guard.utc': its fields. Scripts: read_script. "unused": never named. "uses of guard.utc". "round trip": is a save safe? "spelling": slips. "play: talk to Ada, 1, open chest": plays it.

    play: somebody walks through the module without the game, from where players begin, and does one step after the other. Steps, with commas between them: "in AREA" (first), "with 500 gold" (first), "talk to NAME",
    "1" or "say WORDS" (an answer), "open NAME", "use NAME", "take all", "take NAME", "buy NAME", "leave", "step on TRIGGER", "go to AREA". The answer says what each step brought, which answers are hidden and by which
    condition, whether a way leads there, and what they have in the end. "play on: ..." goes on in the same game, also after a change of the module. "play" alone says who and what is there."""
    check = now().check
    if name == "round trip":
        return roundtrip.told(roundtrip.around(now().module, today=True))
    if name == "unused":
        return unused.told(check.files())
    if name and compiler.PLAYS and re.match(r"play( on)?\s*([:>,]|$)", name, re.I):
        return played_in_words(name)
    if name == "spelling":
        return spelling.told(check.files())
    if name and (said := talkbook.out_of(name, check.files(), allowed.WORKSPACE / "talks")):
        return said
    if name and (asked := re.fullmatch(r"uses of (.+)", name.strip(), re.I)):
        try:
            return uses.told(check.files(), asked[1])
        except ValueError as err:
            raise ToolError(str(err)) from err
    if name and "." not in name and (git := f"{area_file(name).lower()}.git") in check.files():
        return f"{viewpoint.told(viewpoint.standing(load_gff(check.files()[git])[0]))}\n{check.inspect(git)}"
    return name and "." not in name and gameplay.gear(name, check.files(), tuple(module_haks())) or check.inspect(name)


@tool
def read_fields(resource: str, path: str | None = None) -> str:
    """Read a saved resource's fields: 'module.ifo' (settings), 'guard.utc' (creature), 'area001.git' (placed objects). path digs deeper: 'Creature List/0/Tag'."""
    text = json.dumps(now().check.fields(resource, path))
    return text if len(text) <= 15000 else text[:15000] + " ...(cut: use path to read a smaller part)"


@tool
def verify_field(resource: str, path: str, expected: str) -> str:
    """Check a saved value: ('module.ifo', 'Mod_OnModLoad', 'my_load')."""
    return checked(now().check.verify_field(resource, path, expected))


@tool
def verify_script(name: str) -> str:
    """Check that the module holds this script as last entered, and that it compiled."""
    return "\n".join([proven(name), *(line for reads in compiler.READS for line in reads(saved_script(name) or "", ""))])


def proven(name):
    drv, script = now(), name.lower().removesuffix(".nss")
    return checked(drv.check.verify_script(name, drv.codes.get(script))) + played_here(script)


def played_here(script):
    """What a script does when it runs, in a few words, or "": nobody has to start the game to see that it takes the gold from the wrong one"""
    files = now().check.files()
    if not compiler.TRIES or f"{script}.ncs" not in files:
        return ""
    said = compiler.TRIES[-1](script, files, lambda name: files.get(name) or asking.found_or_none(name, module_haks()), {})["short"]
    return f"\n{said}" if said else ""


DOORWAY = 5.0  # meters: whoever comes in through a door has ground before them at the latest there


def played_in_words(steps, *game):
    """Somebody walks through the module and does this, and nothing of it is written. That a way leads there counts, too. game: a name for one that goes on beside that of the agent. "" if nobody can play"""
    if not compiler.PLAYS:
        return ""
    files, grounds = now().check.files(), {}

    def way(area, start, goal, shut=()):
        """The spots at which one turns, past none of the doors that stay shut. None if nobody can tell, such as in an area whose tiles are missing"""
        try:
            if area not in grounds:
                grounds[area] = jobs().ground(area), {}
            return ways.between(grounds[area][0], start, goal, grounds[area][1], leaves=DOORWAY, shut=shut)
        except (KeyError, ValueError, OSError):
            return None
    return compiler.PLAYS[-1][1](files, lambda name: files.get(name) or asking.found_or_none(name, module_haks()), steps, way, *game)


def played_through(before):
    """The same for each talk that is new or other than before, line by line. Nothing if no script stands behind any of its lines"""
    if not compiler.TALKS:
        return []
    files = now().check.files()
    said = [compiler.TALKS[-1][1](name[:-4], files, lambda one: files.get(one) or asking.found_or_none(one, module_haks())) for name, data in files.items() if name.endswith(".dlg") and before.get(name) != data]
    return [one for one in said if one]


@tool
def verify_object(area: str, match: str, x: float | None = None, y: float | None = None, tolerance: float = 1.0) -> str:
    """Check that an object with this tag or resref is in the saved area, optionally near x, y in meters."""
    return checked(now().check.verify_object(area, match, x, y, tolerance))


# ---- gameplay ----------------------------------------------------------
@tool
def verify_transitions() -> str:
    """List every door and trigger link between saved areas, and check that each leads to one target, and back."""
    links, problems = gameplay.transitions(now().check.files())
    return checked((bool(links) and not problems, "; ".join(problems[:30]) or f"{len(links)} links.")) + "\n" + brief.table(links)


@tool
def verify_loot(area: str) -> str:
    """List the containers in a saved area with items, treasure scripts, locks and traps, and check they can work."""
    found, problems = gameplay.containers(now().check.files(), area)
    return checked((bool(found) and not problems, "; ".join(problems[:30]) or f"{len(found)} containers.")) + "\n" + brief.table(found)


@tool
def inspect_monsters(area: str) -> str:
    """Creatures in a saved area with level, challenge rating and equipped items by slot, plus its encounters."""
    found = gameplay.monsters(now().check.files(), area)
    return f"Creatures:\n{brief.table(found['creatures'])}\nEncounters:\n{brief.table(found['encounters'])}"


@tool
def verify_creature(area: str, match: str, level: int | None = None, min_cr: float | None = None,
                    max_cr: float | None = None, equipped: dict[str, str] | None = None) -> str:
    """Check placed creatures with this tag or resref. equipped maps a slot to an item resref, such as
    {"right hand": "nw_wswls001", "chest": "nw_aarcl004"}."""
    return checked(gameplay.verify_creature(now().check.files(), area, match, level, min_cr, max_cr, equipped, module_haks()))


# ---- custom content ---------------------------------------------------
@tool
def list_custom_content() -> str:
    """Installed haks, tlks and erfs, and which ones the saved module uses, in priority order."""
    out = content.installed()
    if its_module():
        out["module_haks_in_order"], out["module_tlk"] = content.in_module(session.check)
    return "\n".join(f"{name}: {brief.word(value)}" for name, value in out.items())


@tool
def install_custom_content(source: str, into_module: bool = False):
    """Copy .hak, .tlk, .erf and .bmu from a folder, .zip or file the user named into the game's folders. Then add_haks.
    into_module: what an .erf holds comes into the module, too.

    A file that is there is never overwritten. Nothing that is in the module is replaced: what has the same name but is something else comes under a free one. With into_module the name of one in the erf folder is enough.
    A .tlk is chosen in Module Properties."""
    path = content.destination("x.erf") / Path(source).name if into_module else None
    said = "" if path and path.is_file() and Path(source).name == source else json.dumps(content.install(source))
    if not into_module:
        return said
    if path.suffix.lower() != ".erf" or not path.is_file():
        raise ToolError(f"Only an .erf goes into a module by itself; for haks: add_haks. {said}")
    plan, about = storage.unpacked(path, own_files(), module_haks())
    return taken_over(plan, "\n".join(filter(None, [said, about])))


@tool
def look_in_hak(hak: str, contains: str = "") -> str:
    """What a hak holds: its tilesets, which rows its .2da tables change, which files of the game it replaces,
    and what it fights over with the module's other haks. contains: list the files with this in their name;
    hak="all": those of module, haks and game."""
    if hak.strip().lower() == "all":
        return allfiles.told(contains, own_files(), module_haks())
    return hakbox.look(hak, module_haks(), contains)


@tool
def read_2da(table: str, contains: str = "", rows: list[int] | None = None, columns: list[str] | None = None) -> str:
    """Read a .2da table as the game uses it: from the module's haks, else its own. Says from where, and
    which haks lose. Also "talk table", the module's own texts. contains: rows with this text. rows: [first, last]. columns: only these.
    Example: read_2da("placeables", contains="barrel", columns=["Label", "ModelName"]).

    A tileset's .set, too: "ttr01 tiles", "ttr01 groups", "ttr01 grounds", "ttr01 rules", "ttr01 general"."""
    if talktable.meant(table):
        return talktable.shown(module_tlk(), contains, rows)
    if its := setbook.meant(table):
        return setbook.shown(*its, module_haks(), contains, rows, columns)
    return hakbox.show_table(table, module_haks(), contains, rows, columns)


@tool
def store(do: Literal["look", "add", "clear", "take", "give"], what: str = "", keep: bool = False):
    """How OTHER modules, haks, .erf, .2da, .tlk do it. add: "Chapter1", a file or folder. look: words, then a NUMBER it gave.
    take: "Chapter1 > Old Mill" with all it needs, shown first. give: an area into the store. clear: one or "everything", if asked.

    look "Chapter1 > lever door": only in that one; without words: what is in the store. "NUMBER:60" goes on at line 60. keep: a copy, too, for a file that will go away.
    take: areas, people, things or scripts, also several, "Chapter1 > Old Mill, Bob", or a NUMBER. A wish goes on with them. What is there already is only named; keep: once more, as a second one.
    Only an index is kept, in workspace/store: clear never touches the files themselves. What others made stays theirs: name the source to the user.
    SETS, to place several things again as they stand: give "camp = Old Mill > TENT, FIRE, GUARD at 30, 41", then take "camp at Harbor 30, 20, facing 90" as often as you like, in any module. facing turns
    all of it, 0 is how it stood. look "sets" lists them, clear "set camp" takes one away."""
    if (said := of_sets(do, what)) is not None:
        return said
    if do == "give":
        return storage.give(what, own_files(), module_haks())
    if do == "take":
        now()
        plan, said = storage.take(what, own_files(), module_haks(), keep)
        if plan.files and not isinstance(session, rehearsal.OnStage) and (rights := storage.rights_of(what)).asks:  # that is no question of looks: also who wants no previews is asked, once for each source
            raise ToolError(f"NOTHING WAS TAKEN YET. Ask the user: {rights.asks}")  # make_it notes their yes
        return taken_over(plan, said)
    return storage.add(what, keep) if do == "add" else storage.clear(what) if do == "clear" else storage.look(what)


SET_AT = re.compile(r"(.+?)\s+at\s+(.+?)[\s,]+(-?[\d.]+)\s*,\s*(-?[\d.]+)(?:\s*,?\s*facing\s+(-?[\d.]+))?\s*", re.I)


def a_set(what):
    """The parts of "camp at Harbor 30, 20, facing 90" if a set of the user's own is called so, or None"""
    asked = SET_AT.fullmatch(" ".join(str(what).split()))
    return asked if asked and ownsets.file_of(asked[1]) in [row[0] for row in ownsets.listed()] else None


def of_sets(do, what):
    """What the store does with sets of the user's own, see ownsets.py, or None if this is about something else"""
    word = " ".join(what.split())
    if do == "look" and word.lower() in ("sets", "my sets", "set"):
        return "\n".join(f"{title}: {holds}" for _, title, holds, _ in ownsets.listed()) or "No set was kept yet. store(\"give\", \"camp = Old Mill > TENT, FIRE\") keeps one."
    if do == "clear" and word.lower().startswith("set "):
        return ownsets.drop(word[4:])
    if do == "give" and (asked := re.fullmatch(r"([^=>]+?)\s*=\s*([^>]+?)\s*>\s*(.+)", word)):
        name, area, those = asked.groups()
        work = jobs()
        area = work.area(area)
        files = own_files()
        root, picked = load_gff(files[f"{area}.git"])[0], []
        for one in re.split(r"\s*;\s*|\s*,\s*(?![\d-])", those):  # a comma between two numbers belongs to a place
            _, row, entry = work.one_of(area, one)
            counted = re.fullmatch(r"\w+/(\d+)", one)
            picked.append((row, int(counted[1]) if counted else next(n for n, other in enumerate(root[row]) if other == entry and (row, n) not in picked)))
        return f"{ownsets.keep(name, area, picked, files, module_haks())}. store(\"take\", \"{name} at {area} 30, 20\") places it, here and in every other module."
    if do == "take" and (asked := a_set(word)):
        area = jobs().area(asked[2])
        return taken_over(*ownsets.put(asked[1], area, float(asked[3]), float(asked[4]), float(asked[5] or 0), own_files(), module_haks()))
    return None


def taken_over(plan, about):
    """Brings what comes from another module into the open one, and compiles those of its scripts that need it. about: what the user has to know -> the answer"""
    if not plan.files:
        return about
    work = jobs()
    put_in = work.plan()
    put_in.drv.check.kept |= plan.files
    told = work.brought(put_in, plan.areas[0] if plan.areas else "", signed=True)
    if plan.loose and not isinstance(session, rehearsal.OnStage):  # on the stage they come without a compiled form, so make_it does this step here
        told += scripts_made({name: filenames.code_of(plan.files[f"{name}.nss"]) for name in plan.loose})
    return shown("\n".join([about, *told]))


@tool
def study_2da(table: str, row: int | str | None = None) -> str:
    """Understand a .2da table before you change it: what it is for, what each column means and points to, usual values, which tables use its rows, where there is
    room for your own. row (a number or a name such as "Fireball"): every cell in words, what is broken, what a hak changed, what uses it."""
    shelf = rulebook.Shelf(module_haks())
    return rulebook.about_table(shelf, table) if row is None else rulebook.about_row(shelf, table, row)


@tool
def check_haks(hak: str | None = None) -> str:
    """Find what is wrong in haks: missing pictures, models and movements, table rows that point to nothing, blueprints without a row, doors without a walk
    map, unused files, and what several haks fight over. Without hak: all of the open module, in their order. First of all when something looks white, invisible or wrong, and before you give a hak to anybody."""
    haks = [h.lower() for h in module_haks()]
    if hak:
        name = hakbox.hak_path(hak).stem
        return rulebook.check(rulebook.Shelf(haks if name in haks else [name, *haks], own_files() if its_module() else ()), name)
    if not its_module():
        return "No module is open. Give the name of a hak."
    shelf = rulebook.Shelf(haks, own_files())
    there = [h for h in haks if h in shelf.archives]
    gone = release.lacking(own_files(), shelf, content.in_module(session.check)[1])[0]
    return "\n\n".join(["In this order: " + (", ".join(haks) or "no haks"), *rulebook.order(shelf), *guests.outdone(haks, own_files()), *(rulebook.check(shelf, h, 50 / len(there)) for h in there),
                        "The module itself: " + ("\n".join(["", *(f"MISSING: {one}" for one in gone)]) if gone else "nothing it points to is missing.")])


@tool
def merge_2da(tables: list[str], hak: str, haks: list[str] | None = None) -> str:
    """Make one table out of the versions of several haks, so that the rows of all of them count, and put it into a hak of your own. Without haks: those of
    the open module, the highest first, which also wins where two change the same cell. Then add_haks([hak], on_top=True).

    It says which rows clash. Example: merge_2da(["appearance", "placeables"], "my_merged")."""
    order = [hakbox.hak_path(h).stem for h in haks or module_haks()]
    mine = hakbox.hak_path(hak).stem
    shelf = rulebook.Shelf([h for h in order if h != mine])  # the merged one of last time is made new, not merged again
    files, said = {}, []
    for table in tables:
        whole, words, _ = rulebook.merged(shelf, table, shelf.haks)
        files[hakbox.table_name(table)] = whole.data()
        said += words
    return into_hak(hak, files, said)


class Row(TypedDict):
    row: int | Literal["new"]  # new takes the first row the game keeps free for users, else the end; rows are never taken out, because everything counts them
    set: NotRequired[dict[str, str | int | float | None]]  # {column: value}; null empties a cell
    copy_of: NotRequired[int]  # new: start as a copy of this row


@tool
def change_2da(table: str, changes: list[Row], hak: str) -> str:
    """Change or add rows of a .2da table, and put all of it into a hak of your own; guide('haks') first. It starts from what
    the module uses. Haks of others stay: give a new name, then add_haks.
    Example: change_2da("appearance", [{"row": "new", "copy_of": 6, "set": {"LABEL": "Frost_Giant_King", "WALKDIST": 1.8}}], "my_rules"). Also "talk table".

    "talk table" is the .tlk of the module: texts that tables and things name by a number. change_2da("talk table", [{"row": "new", "set": {"Text": "Frost dwarf"}}], "my_rules") says the number of the new one.
    The first text makes my_rules.tlk, and the module uses it. If it used one of somebody else, that stays, and yours begins as a copy of it. A text that something shows can't be emptied.
    A tileset's .set is five tables: "ttr01 tiles", "ttr01 groups", "ttr01 grounds", "ttr01 rules", "ttr01 general"; guide('tilesets') says how."""
    if talktable.meant(table):
        return texts_changed(changes, hak)
    if its := setbook.meant(table):
        files, done = setbook.changed(*its, changes, hak, module_haks())
        path, fresh = hakbox.write(hak, files, backups=DATA / "backups")
        return f"{'Made' if fresh else 'Changed'} {path}, {its[0]}.set, {its[1]}:\n" + "\n".join(done) + covered(path, files) + after_hak(path)
    found, origin = hakbox.read_table(table, module_haks())
    name = hakbox.table_name(table)
    mine = hakbox.files_of(hakbox.hak_path(hak), missing=())
    if name in mine and hakbox.ours(hakbox.hak_path(hak)) and hakbox.hak_path(hak).stem not in [h.lower() for h in module_haks()]:
        found, origin = hakbox.Table(hakbox.contents(hakbox.hak_path(hak))[name]), f"{hak}.hak, which the module doesn't use yet"
    done = hakbox.change_table(found, changes)
    path, fresh = hakbox.write(hak, {name: found.data()}, backups=DATA / "backups")
    return f"{'Made' if fresh else 'Changed'} {path}, {name} starting from {origin}:\n" + "\n".join(done) + covered(path, [name]) + after_hak(path)


def texts_changed(changes, hak):
    """The same for the texts of the module's own talk table, which the module uses from then on"""
    now()
    book, done = talktable.changed(module_tlk(), changes, hak, own_files(), module_haks())
    if not book.changed:
        return "Nothing is other than before.\n" + "\n".join(done)
    path = book.save(DATA / "backups")
    if book.new_to_module:
        set_properties("module", {"Custom Tlk File": book.name})
        done.append(f"The module uses {book.name}.tlk now{f', which holds all of {book.copy_of}.tlk, too' if book.copy_of else ''}. Players need it besides the haks: make_release packs it.")
    if session.editor.windows:
        done.append("The toolset shows new texts once the module is opened anew.")
    return f"{path.name}:\n" + "\n".join(done)


@tool
def make_hak(hak: str, files: list[str] | None = None, remove: list[str] | None = None) -> str:
    """Make a hak of your own, or change one you made. files: full paths of files or folders, or "other_hak > plc_x01.mdl"
    (ask the user whether its maker allows that). Then add_haks. hak="mill.erf" with names of areas or people: parts for another module.

    A hak made by someone else is never changed.
    files=["compiled"], alone or with others: the models in it are made ready for the game, which otherwise works that out each time it loads them. Worth it in a hak with many.
    hak="mill.erf": instead an .erf for other modules, files: names of areas, people, things or scripts of this one; all that belongs to them comes along."""
    if hak.lower().endswith(".erf"):
        return parcel.write(hak, files or [], own_files(), module_haks())
    add, folder, compiled = {}, None, [one for one in files or [] if one.strip().lower() in READY]
    for source in [one for one in files or [] if one not in compiled]:
        if ">" in source:
            other, wanted = (part.strip() for part in source.split(">", 1))
            held = hakbox.contents(hakbox.hak_path(other))
            if wanted.lower() not in held:
                raise ToolError(f"{other} has no {wanted}. look_in_hak lists its files.")
            add[wanted.lower()] = held[wanted.lower()]
            continue
        folder = allowed.opened(source)
        if not folder.exists():
            raise ToolError(f"There is no {folder}")
        for path in sorted(p for p in folder.iterdir() if p.is_file()) if folder.is_dir() else [folder]:
            add[path.name.lower()] = path.read_bytes()
    told = ""
    if compiled:
        made, told = models_ready(hak, add, remove or ())
        add |= made
        if not made and not add and not remove:
            return told
    elif (many := sum(name.endswith(".mdl") and not modelpack.is_ready(data) for name, data in add.items())) >= MANY_MODELS:
        told = f"\n{many} of these models are text, and the game works out the rest each time it loads one. make_hak({hak!r}, [\"compiled\"]) makes them ready for it."
    if not add and not remove:
        raise ToolError("Nothing to add or remove")
    if remove:
        haklist.may_go(hakbox.own_name(hak), {*map(str.lower, remove)} - {*add}, own_files(), module_haks())
    path, fresh = hakbox.write(hak, add, remove or (), DATA / "backups")
    return (f"{'Made' if fresh else 'Changed'} {path}: " + "; ".join(([f"{len(add)} files added or replaced ({', '.join(list(add)[:12])}{' ...' if len(add) > 12 else ''})"] if add else [])
            + ([f"removed {', '.join(remove)}"] if remove else [])) + told + covered(path, add) + after_hak(path))


READY = {"compiled", "compile", "compile models", "ready", "ready for the game"}
MANY_MODELS = 30  # from so many on it is worth a word that they are text


def models_ready(hak, add, remove=()):
    """({model: its compiled file}, what is to be said of it) for those in this hak of ours, with what comes in now, that are text"""
    path = hakbox.hak_path(hak)
    if path.exists() and not hakbox.ours(path):
        raise ToolError(f"{path.name} was made by someone else, so it stays as it is. Copy the models into a hak of your own first: make_hak(\"my_hak\", [\"{path.stem} > NAME.mdl\", ..., \"compiled\"]).")
    gone = {name.lower() for name in remove}
    box = hakfile.Hak(path)
    those = {name: box[name] for name, data in box.beginnings(".mdl").items() if not modelpack.is_ready(data) and name not in gone and name not in add} | {name: data for name, data in add.items() if name.endswith(".mdl")}
    haks = [path.stem, *(one for one in module_haks() if one.lower() != path.stem)]

    def near(name):
        try:
            return terrain.found_file(name, haks)[0]
        except (ValueError, OSError):
            return None
    made, stay = modelpack.all_ready(those, near)
    size = lambda files: f"{sum(map(len, files)) / 1e6:.1f} MB"
    why = {}
    for name, words in stay.items():
        why.setdefault(words, []).append(name)
    said = [f"{len(made)} model{'s' * (len(made) != 1)} made ready for the game: {size(made.values())} instead of {size(those[name] for name in made)}." if made else "No model in it is text that could be made ready for the game." if stay else
            "All models in it are ready for the game already."]
    if stay:
        said.append(f"{len(stay)} stay{'s' * (len(stay) == 1)} as text, which the game reads as well: " + "; ".join(f"{', '.join(names[:4])}{f' and {len(names) - 4} more' if len(names) > 4 else ''} ({words})" for words, names in [*why.items()][:6]) + ".")
    return made, "\n" + " ".join(said) if made or add or remove else " ".join(said)


followed: list[str] = []


def follow_up(path):
    """What is loose for a running game, or used in every module, gets the changes of a hak, too"""
    try:
        said = ingame.follow(path, module_haks())
    except (OSError, ValueError) as problem:
        said = f"The game still has the files from before: {problem}"
    followed[:] = [said] if said else []


hakbox.after.append(follow_up)
hakbox.after.append(lambda path: walk.forget())  # or a new thing, whose size and place in the table nobody has read yet
hakbox.after.append(lambda path: ledger.look_again())


def covered(path, files):
    """What was put into a hak below another one that has it as well changes nothing in the module, and that is hard to find out"""
    if not (higher := haklist.above(path.stem, files, module_haks())):
        return ""
    (file, first), more = next(iter(higher.items())), len(higher) - 1
    return (f"\nTell the user: {file}{f' and {more} more' if more else ''} {'are' if more else 'is'} in {first}.hak, too. That one lies above {path.name}, so it counts, and the module sees nothing of this. "
            f"Do it in {first}.hak, or put {path.name} above it.")


def after_hak(path):
    more, new = "".join(f"\n{one}" for one in followed), guests.waiting(path.stem)
    if path.stem in [h.lower() for h in module_haks()]:
        if (editor := windowless()) and editor.in_one_go:  # our own toolset reads it anew by itself. A game on paper does as the one of Aurora
            return more + (f"\nadd_haks([{path.stem!r}]) brings its new blueprints into the module." if new else "")
        return more + "\nThe toolset still shows the old version: close_toolset, then open_module, to see the change." + (f" Then add_haks([{path.stem!r}]) for the new blueprints." if new else "")
    return more + f"\nThe module doesn't use it yet: add_haks([{path.stem!r}]). With on_top=True it wins over the haks the module has." + (" Its new blueprints go into the module itself then." if new else "")


asked_to_play = {}  # {module: when the user was asked whether the game may start with it}


STARTS = (*realgame.WAYS, "check")  # what starts the user's own game


def may_play(name, how):
    if how == "check":
        return (f"Shall Neverwinter Nights start on your screen and go through a copy of {name} by itself? It takes a minute or two, makes no sound, takes pictures of what was made, and closes again. "
                "Your characters, your settings and the module stay as they are.")
    return f"Shall Neverwinter Nights start on your screen with {name}? {'It takes the first one of your characters.' if how == 'play' else 'There you choose a character.'}"


def plays(how):
    """An agent asks before each start, and a yes counts for one: a window comes up in front of all that they do"""
    name = saved_one("").stem
    if why := realgame.why_not(name, module_haks()):
        raise ToolError(why)
    asked = asked_to_play.pop(name, -1e9)
    starts = lambda: gone_through() if how == "check" else realgame.starts(name, how)
    if themselves or their_word == "Yes":
        return starts()
    if their_word is not None:
        raise ToolError(f"NOTHING WAS STARTED. {said_no()}")
    if held.SOON["yes"] <= time.monotonic() - asked < 1800:
        return starts()
    asked_to_play[name] = time.monotonic()
    beside = f" {turns.game()} runs just now, so say that, too." if turns.game() else ""
    return f'NOTHING WAS STARTED YET. Ask the user this and end your turn: "{may_play(name, how)}"{beside} After their yes call it once more.'


def gone_through():
    """The game goes through a copy of the open module by itself, see gametour.py -> what is there and what isn't, and all its pictures on one sheet"""
    file, haks = saved_one(""), module_haks()
    files = read_module(file)
    stops = gametour.planned(files, haks, gametour.newest(files, before_us(file)))
    done = gametour.walks(files, haks, stops, DATA / "walk", stopped=lambda: hold.on)
    said, well = gametour.told(done, stops, files)
    head = f"{'ALL OF IT IS THERE' if well else 'LOOK AT THIS'}: Neverwinter Nights went through a copy of {file.stem} in {done.seconds:.0f} seconds, to {len(stops)} places, and was closed again."
    more = "Look at each picture yourself: only an eye sees what stands wrongly, floats or is too dark." if done.pictures else "There are no pictures of it."
    return ["\n".join([head, *said, more]), *([picture(gametour.sheet(done, stops, files))] if done.pictures else [])]


def before_us(file):
    """The files of the user's own module, if this is the agent's copy of one"""
    own = Original(file, DATA, OPT_OUT)
    return read_module(own.original) if own.original != file and own.original.is_file() else {}


@tool
def show_in_game(how: Literal["", "now", "every module", "off", "play", "choose", "check"] = "", haks: list[str] | None = None) -> list | str:
    """The user's game. "play" starts it with the open module, "choose": they pick the character, "check": it goes through a copy by itself, with pictures, and tells what is missing.
    "now": haks loose in development, so a running game shows changes. "every module": also on servers, only looks and sounds. "off": away. "": what is there.

    Without haks: those of the open module made here. play, choose, check: it asks the user before each start, and says what it asks. Save first: the game reads the module as it is in its file. What it
    started with play or choose it never closes. check has a folder and a character of its own, goes first to the areas that are new or changed, and at the end to a merchant and to somebody who talks.
    What is on the screen already changes when the area loads anew: go out and come back. Tables (.2da) count when the module is loaded anew. What lies in development wins over every module,
    every server and the toolset, so use "off" when the user is done. prefer("development", "on") does it with every hak from then on."""
    if how in STARTS:
        return plays(how)
    if how == "off":
        taken, stay = ingame.away()
        lines = ingame.nowhere()
        return "\n".join([f"Taken away: {len(taken)} files from development" + (f" and {', '.join(lines)} from every module" if lines else "") + "."]
                         + ([f"Somebody changed these since, so they stay: {', '.join(stay)}."] if stay else []) + [ingame.told()])
    if not how:
        return ingame.told()
    order = module_haks()
    chosen = haks or [h for h in order if hakbox.hak_path(h).is_file() and hakbox.ours(hakbox.hak_path(h))]
    if not chosen:
        raise ToolError("Which haks? The open module has none that was made here.")
    if how == "every module":
        return "\n".join(ingame.everywhere(hak) for hak in chosen)
    written, theirs, used = ingame.loose(chosen, order)
    return (f"{len(written)} new or changed files of {', '.join(used)} lie loose in {ingame.place('DEVELOPMENT')}. A running game takes them at once; what is on the screen already changes when the "
            f"area loads anew.{ingame.kept(theirs)} They count in every module and on every server: when the user is done, show_in_game(\"off\").")


def saved_one(module):
    """The newest file of the module with this name, or of the open one"""
    if module:
        mine = Original(module_path(module), DATA, OPT_OUT)
        there = [p for p in (mine.copy, mine.original) if p.is_file()]
        if not there:
            raise ToolError(f"There is no {mine.original}")
        return max(there, key=lambda p: p.stat().st_mtime)
    if not now().module.is_file():
        raise ToolError("The module isn't saved yet.")
    return now().module


@tool
def make_release(version: str = "", about: str = "", leave_out: list[str] | None = None, module: str = "") -> str:
    """Make a module ready for others: a folder and a .zip with the module, haks, .tlk, music and so on where players put them, a text for players, and what is missing, broken or private.
    Save first. about: lines for players, else the module's description. leave_out: haks they get elsewhere, such as the CEP. version: else 1.0, then 1.1. module: else the open one."""
    path = saved_one(module)
    text = release.make(path, allowed.WORKSPACE / "releases", DATA / "releases.json", version, about, leave_out or ())
    return text + f"\nIt holds {path.name} as saved on {time.strftime('%Y-%m-%d %H:%M', time.localtime(path.stat().st_mtime))}. Tell the user what is missing, and that somebody should try the .zip in a clean game."


def into_hak(hak, files, said, parts=None, icon=None, blueprints=None):
    """Writes what a model became, and answers with how it looks: a list, or only a text if parts is None. blueprints: {file: bytes} that go into the open module itself, where they can be opened and changed. The
    hak comes into it, too"""
    kinds, names, own = {n[-4:]: n[:-4] for n in (*files, *(blueprints or ())) if n[-4:] in (".utp", ".uti", ".utc")}, hakbox.all_names(hak), own_files()
    away = guests.elsewhere(hak, own)
    for ending, code in kinds.items():  # the pictures of both would have the same names
        there = names if f"{code}{ending}" in own or not any(n in names and not n.endswith(".2da") for n in files) else {*names, *own, *away}  # a module has the blueprint, and the hak its pictures
        if other := [n for n in there if n[:-4] == code and n[-4:] in (".utp", ".uti", ".utc") and n[-4:] != ending]:
            raise ToolError(f"{hak} already uses the code {code} for something else ({other[0]}). Choose another one.")
        if own and (theirs := away.get(f"{code}{ending}")):
            said = [*said, f"LOOK: {next(iter(guests.called({f'{code}{ending}': theirs})))}, made for {theirs[1] or 'another module'}, has the same code in {hak}.hak, so it looks like this from now on, too. If this is another thing: once more with a code of its own."]
    if dry is not None:
        dry.update(files | (blueprints or {}))
        return ["\n".join(said)]
    if blueprints:
        text = "\n".join([*said, brought_in(hak, files, blueprints)])
    else:
        path, fresh = guests.put(hak, files, DATA / "backups", own)
        text = f"{'Made' if fresh else 'Changed'} {path}.\n" + "\n".join(said) + after_hak(path)
    return text if parts is None else [text, *([picture(modelbox.sheet(parts, icon=icon))] if parts and not nobody_looks() else [])]


def table_for(hak, table):
    """The table as the module will have it: the hak's own version if the module doesn't use that hak yet"""
    path = hakbox.hak_path(hak)
    haks = module_haks()
    if path.is_file() and hakbox.ours(path) and path.stem not in [h.lower() for h in haks]:
        haks = [path.stem, *haks]
    return hakbox.read_table(table, haks)[0]


dry = None  # {file: bytes} of what would be written, while something is only tried


@contextlib.contextmanager
def only_tried():
    """Meanwhile the tools that make something write nothing. What they would write is in the dict this gives"""
    global dry
    before, dry = dry, {}
    try:
        yield dry
    finally:
        dry = before


WRITTEN = []  # the haks that were written since make_it began


def said_first(haks):
    """In the first line of an answer: into which hak it goes, for whoever names none writes into my_things, which may be the user's"""
    return [f"Written into {' and '.join(dict.fromkeys(f'{hak}.hak' for hak in haks))}."] if haks else []


def goes_into(steps):
    """The haks that the steps of a preview would write into if they need one"""
    names = [values.get("hak") or getattr(inspect.signature(do).parameters.get("hak"), "default", "") for name, values in steps
             if (do := globals().get(name) or getattr(shelf.called(name), "do", None))]
    return list(dict.fromkeys(str(name).lower().removesuffix(".hak") for name in names if name and name is not inspect.Parameter.empty))


def brought_in(hak, files, blueprints=None, meanwhile=None, later=None, belong=None):
    """Writes the files into a hak and brings it into the open module, if there is one -> what to say. The toolset reads a hak only when it opens a module.
    blueprints: {file: bytes} that go into the module itself. later: those that the caller brings into it afterwards. meanwhile: is called with the module while no program has it open.
    belong: {blueprint: [those of the files that were made with it]}, else all belong to each of the blueprints"""
    if dry is not None:
        said = []
        if dry is terrain.over:
            said = session.added(files, blueprints)
            session.alone |= bool(meanwhile)
        else:
            dry.update(files | (blueprints or {}))
        return "\n".join(said)
    def write(into):
        done = into(hak, files, DATA / "backups")
        WRITTEN.append(done[0].stem)
        return done
    if not (its_module() and (session.editor.running() or session.editor.shows(session))):
        files = files | (blueprints or {})
        path, fresh = write(guests.put)
        return f"{'Made' if fresh else 'Changed'} {path}. No module is open: open_module, then add_haks([{path.stem!r}], on_top=True), and it is in the palette."
    # One that this hak has from before is changed there, too: the toolset takes that of the module, and the game that of the hak (nwn.wiki, "Content Load Order"; not tried in the game yet)
    mine, waits, name = {**(later or {}), **(blueprints or {})}, guests.waiting(hak), session.module.stem.removesuffix("_agent")
    was = {file: own_files()[file] for file in blueprints or () if file in own_files()}
    belong = {file: [*files] for file in blueprints or ()} if belong is None else belong
    files = files | {file: mine[file] for file in (hakbox.files_of(hakbox.hak_path(hak), missing=()) if mine else ()) if file in mine and file not in waits}
    if not files:
        jobs().imported(blueprints, DATA / "import")
        guests.arrived(hak, mine, name)
        return "\n".join(["The blueprint is in the module and in the palette under Custom. It needed no hak.", *jobs().go_along(was)])
    blueprints = {file: data for file, data in guests.due(hak, own_files()).items() if file not in mine} | (blueprints or {})  # those that wait in the hak come along
    module, new = session.module, hakbox.hak_path(hak).stem not in [h.lower() for h in module_haks()]
    bare = blueprints and not session.areas()  # the toolset would import them, and then not save the module
    had = session
    close_toolset(True)
    try:
        path, _ = write(guests.leave)
        guests.arrived(hak, mine, name)  # nobody needs what was made under these names before
        guests.at_home(hak, {file: mine[file] for file in belong if file in mine}, belong, name)
        with byfiles.from_outside(module, had):
            if new:
                back_up(module, DATA / "backups")
                content.put_on_top(module, path.stem)
            if bare:
                handover.into_module(module, footprint.marked(blueprints))
            if meanwhile:
                meanwhile(module)
    finally:
        open_again(module, had)
        for _ in range(4):
            if not now().opening or now().question():
                break
            finish_opening()
    if now().opening:
        raise ToolError(f"{path} is written, but the module isn't open again yet: look, answer what the toolset asks, then add_haks([{path.stem!r}]) for the palette.")
    how = f"{'is now one of the haks of the module' if new else 'was read anew'}, for which the module was saved, closed and opened again"
    if blueprints and not bare:
        jobs().imported(blueprints, DATA / "import")
    jobs().show_blueprints(DATA / "import")
    return "\n".join([f"{path} {how}. New things are in the palette under Custom.", *jobs().go_along(was)])


def brought_whole(new):
    """Brings what an exchange.Written holds into the open module: files of any kind, also areas that are there, the settings, haks, texts, and what goes. The toolset is closed for it -> what to say.
    It can only be done by itself, not in the middle of a wish"""
    texts = {f"{new.talk.name}.tlk": new.talk.data()} if new.talk and new.talk.changed else {}
    into = {file: data for its in new.haks.values() for file, data in its.items()} | texts
    codes = {f"{name}.nss": colortext.script_file(code.replace("\r\n", "\n").replace("\n", "\r\n")) for name, code in new.loose.items()}
    if isinstance(session, rehearsal.OnStage):
        for name in new.gone:
            session.check.kept.pop(name, None)
        session.added(into, new.files | codes)
        session.alone = True
        return []
    work, backups, module, had = jobs(), DATA / "backups", session.module, [hak.lower() for hak in module_haks()]
    work.saved()
    back_up(module, backups)

    def between():
        for hak, files in new.haks.items():  # first what can fail, as when the game has one of them open
            WRITTEN.append(hakbox.write(hak, files, backups=backups)[0].stem)
        if new.talk and new.talk.changed:
            new.talk.save(backups)
        handover.into_module(module, new.files | codes, gone=new.gone)
        for hak in reversed([hak for hak in new.haks if hak not in [one.lower() for one in content.in_module(session.check)[0]]]):
            content.put_on_top(module, hak)
        if new.talk and new.talk.changed and new.talk.new_to_module:
            content.use_tlk(module, new.talk.name)
    work.renewed(between)
    if blueprints := {name: data for name, data in new.files.items() if name[-4:-2] == ".u"}:
        jobs().imported(blueprints, DATA / "import", ours=False)  # only what is imported is in the palette
    told = scripts_made(new.loose) if new.loose else []
    return [*told, *([f"{' and '.join(f'{hak}.hak' for hak in fresh)} is now one of the haks of the module"] if (fresh := [hak for hak in new.haks if hak not in had]) else []), f"As it was before: open_module({module.stem.removesuffix('_agent')!r}, back_to=\"last\"), if they want that"]


LAST = []  # (area, x, y) of what make_person and make_thing placed last, for "next to him"


def places_of(lines, area="", x=None, y=None, next_to="", own=None, name="", on_top=False):
    """-> ([the sentences without their places], [their places], [why some of them have none]), each of them on its own, but in the area of the one before. A line about
    several things becomes several, and they stand together. own: see whereto.apart. name: for the first of them, if there was only one line"""
    out, wheres, lost, before, told = [], [], [], [], []
    if len(lines) == 1 and isinstance(next_to, str) and (front := whereto.in_front(next_to)).lower().startswith("in front of "):  # next_to="before the altar": it was looked for a thing of this name
        lines, next_to = [f"{str(lines[0]).rstrip(' .')} {front}"], ""
    for line in lines:
        group = whereto.apart([roomsense.spelled_out(whereto.in_front(line))], own)
        for piece in group:
            text, where = placed_so(piece, area, x, y, next_to, lost, tuple(before), next((w[0] for w in reversed(wheres) if w), ""), on_top, told)
            before.append(piece)
            out.append(text)
            wheres.append(where)
        there = next((w for w in wheres[-len(group):] if w and (w.x is not None or w.rooms or w.next_to and isinstance(w.next_to, str))), None)
        wheres[-len(group):] = [there if there and (w is None or w and w.x is None and not w.next_to and not w.rooms) else w for w in wheres[-len(group):]]
    if name and len(lines) == 1 < len(out) and ":" not in out[0]:
        out[0] = f"{name}: {out[0]}"
    return out, wheres, [*(f"Not placed: {why}" for why in lost), *told]


def rooms_named(line, area="", front="", lost=None, told=None, anywhere=False, named=False):
    """"Two ogres in the last chamber" -> "Two ogres in room 7", as the rooms of its area are numbered, so that all who read the sentence after that know which one is meant. told: a list for which room
    that is, lost: one for why there is none, anywhere, named: see roomsense.numbered -> (the sentence, whether all of its rooms are there)"""
    line = place_named(line, area, front, told) if session else line
    if not session or not re.search(rf"{roomsense.ANY}|{roomsense.NAMED}|{roomsense.EVERYWHERE.pattern}", line, re.I):
        return line, True
    work, line = jobs(), roomsense.spelled_out(line)
    areas = {code: work.shown(code) for code in work.drv.areas()}
    its = whereto.area_in(line, areas)
    if not (code := work.area(area) if area else its[0] if its else front) or named and not work.indoors(code):  # outside a tavern is a building
        return line, True
    if its and line[its[1]:].lower().startswith("of ", 1):  # "in the last chamber of the Old Mine"
        line = f"{line[:its[1]]} in {areas[code]}{line[its[2]:]}"
    line, said = roomsense.numbered(line, work.room_meant(code), anywhere, named)
    every = work.rooms_in(code) if said else {}
    for words, those in said.items():
        if those and told is not None:
            at = [f"{n} at {x:.0f}, {y:.0f}" for n, (x, y) in ((n, roomsense.middle(every[n][0])) for n in those)]
            told.append(f"{words!r} is room {at[0]} m" if len(at) == 1 else f"{words!r}: rooms {'; '.join(at)} m")
        elif not those and lost is not None:
            lost.append(f"{work.shown(code)} has no {roomsense.missing(words)}. {work.rooms_told(every)}")
    for words in said if lost is not None and not all(said.values()) else ():  # nobody is placed then, and the place is no part of how somebody looks
        line = re.sub(rf"[\s,]*(?:\b(?:and|also|in|inside|into|within|at|to|from|through|of)\s+)+{re.escape(words)}(?!\w)", "", line, count=1, flags=re.I)
    return line, all(said.values())


AT_PLACE = re.compile(r"\b(?:at|in|inside|into|by|beside|near|close to|next to|in front of|outside|behind)\s+the\s+(?P<name>[a-z][a-z'-]+)(?![\w'’-])(?!\s+of\b)", re.I)


def place_named(line, area="", front="", told=None):
    """"Next to the smithy" -> "in room 3", if that is the place in the village which has the forge and the anvil, and no building is called so. told: see rooms_named"""
    if not (hits := list(AT_PLACE.finditer(roomsense.unspoken(line)))):
        return line
    work = jobs()
    if not (code := work.area(area) if area else front):
        return line
    for hit in reversed(hits):
        if (n := work.place_called(code, hit["name"])) and not work.stands_there(code, hit["name"], n):
            x, y = roomsense.middle(work.rooms_in(code)[n][0])
            line = f"{line[:hit.start()]}in room {n}{line[hit.end():]}"
            if told is not None:
                told.append(f"{f'the {hit['name']}'!r} is room {n} at {x:.0f}, {y:.0f} m")
    return line


def placed_so(sentence, area="", x=None, y=None, next_to="", lost=None, lines=(), front="", on_top=False, told=None):
    """-> (the sentence without its place, its whereto.Where, None without any, or () if it shall stand beside something or in a room that isn't there, which is told in the list
    lost). What is said in the settings of their own counts first. lines: those before it. front: the area if none is said, else it is the open one. told: a list for which room was meant"""
    if (x is None) != (y is None):
        raise ToolError("Give both x and y, in meters, or next_to")
    beside, *spot, up = whereto.handle(next_to)
    if spot[0] is not None:  # "CHAIR at 30, 41", or exactly at "30.5, 41.2, 0.8 m up"
        (x, y), next_to = spot, beside
    if not session and not area:
        if next_to or x is not None:
            raise ToolError("In which area? Give area, too. Nothing was made.")
        return sentence, None
    work = jobs()
    front = work.area(area) if area else front or session and session.front_area() or ""
    if on_top and front and (hit := re.search(rf"\b(?:on|in|at)\s+(?:the (?:middle|cent(?:er|re)) of\s+)?(?:the\s+)?{whereto.GREEN}", roomsense.unspoken(sentence), re.I)) and (green := work.green(front)):  # a well on the green
        free = not any(walk.away(thing, *green) < 2 for thing in work.ground(front).things)  # the second thing there stands beside the first
        sentence = f"{sentence[:hit.start()]}{f'at {green[0]:.0f}, {green[1]:.0f}' if free else 'next to the green'}{sentence[hit.end():]}"
        if told is not None:
            told.append(f"'the green' is the open middle between the houses, at {green[0]:.0f}, {green[1]:.0f} m")
    sentence, there = rooms_named(sentence, area, front, lost, told)
    if not there:
        return sentence, ()
    if front and next_to == "" and x is None and (new := work.in_the_passage(front, sentence, 0.6)) != sentence:
        if told is not None:
            told.append("the passage is what lies between the rooms")
        sentence = new
    if front and on_top and next_to == "" and x is None:  # on_top: things. Where people bathe is said by what they do
        sentence, deep = work.on_the_ground(front, sentence)
        if deep and told is not None:
            told.append(deep)
    names, known = lambda where: [name for used in (False, True) for name, _ in work.all_in(where, used)], len(lost or ())
    sentence, said = whereto.taken_out(sentence, {code: work.shown(code) for code in work.drv.areas()}, names, front, LAST[0] if LAST else None, lost, lines, on_top, work.rooms_in if re.search(rf"\b{roomsense.NUMBERS.pattern}", sentence, re.I) else work.indoors)  # outdoors only a number means a room: no wall of a village is one to stand at
    if next_to or x is not None:  # the settings say it as well
        area = area or said.get("area", "")
        del (lost if lost is not None else [])[known:]
        if not next_to and isinstance(said.get("next_to"), tuple):  # beside what the line before makes, which has that spot
            x, y, next_to = None, None, said["next_to"]
        elif not next_to and said.get("next_to") and (area or front) and any(walk.away(thing, x, y) < walk.ROOM for thing in work.ground(work.area(area or front)).things):
            next_to = whereto.THERE  # "next to him" and the spot where he stands: beside him
    else:
        if len(lost or ()) > known and (here := said.get("area", front)) and work.finds(here, lost[-1]):
            said["next_to"] = lost.pop()  # "next to the mill" where a windmill stands, "next to the water": next_to= finds it, and so does a sentence
        if len(lost or ()) > known:
            here = said.get("area", front)
            lost[-1] = f"nothing {f'in {here} ' if here else ''}is called {lost[-1]!r}." + (f" There are: {', '.join(sorted(set({thing: name for name, thing in work.all_in(here)}.values()))[:16])}." if here else " Give area, too.")
            return sentence, ()
        if not {"x", "next_to", "rooms"} & said.keys():  # "in the kitchen", and there is none: it stood in the middle of the area, and nobody knew why
            sentence, there = rooms_named(sentence, area, said.get("area", front), lost, told, named=True)
            if not there:
                return sentence, ()
        area, x, y, next_to, up = said.get("area", front if said else area), said.get("x"), said.get("y"), said.get("next_to", ""), said.get("up", 0)
    if isinstance(next_to, tuple) and not (area or front):
        return sentence, None
    if (next_to or x is not None) and not (area := area or front):
        raise ToolError("In which area? No area is open. Give area, too. Nothing was made.")
    return sentence, whereto.Where(work.area(area), x, y, next_to, said.get("around", False), said.get("facing", ""), up, said.get("rooms", ()), said.get("lies", ""), said.get("among", False)) if area else None


SAYS_WHERE = re.compile(rf"{whereto.BESIDE}|\b(?:in|inside|into|within|on|of|behind|before|under|over|between|outside|each|every)\s", re.I)


def where_said(work, area, things):
    """The things of place() with what only their words say, which it passed over: the place of "a chieftain in the last chamber", "a chest beside the well" or "a torch in each room", and the number of
    "two barrels". What the call says beside the words counts first, and what the palette or the tileset calls just so is a name -> (those, {id of one whom the palette doesn't have: its whereto.Where},
    [what to say])"""
    out, wheres, said, spread, sorting, name, area = [], {}, [], [], None, area, ""
    for thing in things:
        what, placed = str(thing.get("what") or "").strip(), bool(thing.get("next_to")) or thing.get("x") is not None or thing.get("y") is not None
        many, lost, told = naming.how_many(what)[0], [], []
        if thing.get("made") or ">" in what or many == 1 and not SAYS_WHERE.search(what):
            out.append(thing)
            continue
        area = area or work.area(name)
        text, where = placed_so(what, area, lost=lost, told=told)
        if many == 1 and not lost and not (where and (where.next_to or where.x is not None or where.rooms)):  # "a knight in chainmail"
            out.append(thing)
            continue
        sorting = sorting or meant.Sorting(work, area)
        if sorting.is_building(what, False) or any(sorting.exact(kind, what) for kind in ("placeable", "creature", "door", "item", "merchant", "waypoint", "sound")):
            out.append(thing)
            continue
        if placed:  # the numbers count, and the words for a place are no part of its name either
            text, where, told = text if where else what, whereto.of_thing(area, thing), []
        kind, code = sorting.kind_of(naming.how_many(text)[1], thing.get("kind")) if text.strip() else ("building", "")
        if not (kind == "creature" and many == 1) and sorting.kind_of(what, thing.get("kind"))[0] == "somebody":  # three skeletons are nothing that the palette has
            kind = "somebody"
        if kind == "building" or (not (where.next_to or where.x is not None or where.rooms) if where else not lost):  # a building finds its place by itself
            out.append(thing)
        elif not where:
            said.append(f"NOT PLACED: {what!r}: {' '.join(lost)}")
        else:
            thing = {**thing, "what": text if kind == "somebody" else naming.how_many(text)[1]} | ({"facing": where.facing} if where.facing and "facing" not in thing else {})
            said += [line for line in told if line not in said]
            if kind == "somebody":
                wheres[id(thing)] = where
            elif where.rooms or many > 1:  # one becomes several, each with a spot of its own
                spread.append((len(out), (where, many, work.room_of(kind, code), kind == "creature", *([code] if kind == "placeable" else []))))
            else:
                thing |= {"next_to": where.next_to} if where.next_to else {"x": where.x, "y": where.y}
            out.append(thing)
    for (n, _), spots in zip(spread[::-1], work.spots_for([wish for _, wish in spread])[::-1] if spread else ()):  # from behind, so the numbers before stay right
        bare = {key: value for key, value in out[n].items() if key != "next_to"}
        out[n:n + 1] = [{**bare, "x": x, "y": y} | ({"facing": facing} if facing not in (None, "") and "facing" not in bare else {}) for x, y, facing in spots]
    return out, wheres, said


Put = namedtuple("Put", "kind code title many room again tag", defaults=("",))  # again: another one of it may be wanted


def put(work, wheres, wanted):
    """Places what was made. wheres: a place for each, see placed_so. wanted: a Put for each, or None -> lines for the answer. What says no place goes to the others of
    this call, if one of them has a place"""
    first = [n for n, (where, want) in enumerate(zip(wheres, wanted)) if where and want]
    if not first:
        return []
    wishes, plan, text, tops = [], {}, [], {}
    for n, (where, want) in enumerate(zip(wheres, wanted)):
        if want and where is None:
            before = max((k for k in range(n) if wishes[k][0]), default=None)
            where = whereto.Where(wheres[first[0]].area) if before is None else whereto.Where(wishes[before][0].area, next_to=(before, ""))
        if want and where and (there := [(o["x"], o["y"]) for o in objects_in(own_files()[f"{where[0]}.git"]) if o["resref"].lower() == want.code]):
            told = where.x is not None and not where.next_to
            if told and min(math.dist(spot, (where.x, where.y)) for spot in there) < 0.5 or not want.again and where.around != whereto.ALL_AROUND and (want.kind == "creature" or not told):  # it was changed, or the same call came again. A hedge around another place is another hedge
                text.append(f"{want.title}: {len(there)} in {where.area} already, at {', '.join(f'({a:g}, {b:g})' for a, b in there[:8])} m. For another one "
                            + ("say only the name and a new place." if want.kind == "creature" else "give x and y."))
                LAST[:], want = [(where.area, *there[-1])], None
        if want and where and want.kind == "placeable" and isinstance(where.next_to, str) and where.next_to and not where.around and (on := work.set_on(where.area, where.next_to, want.code, where.x, where.y, want.many)):
            tops[n], where = on, where._replace(x=on[0][0], y=on[0][1], next_to="")  # a small thing on a table, see ontop.py
        wishes.append((where, want.many, want.room, want.kind == "creature", *([want.code] if want.kind == "placeable" else [])) if want and where else (None, 0, 0, False))
    for n, ((where, *_), want, spots) in enumerate(zip(wishes, wanted, work.spots_for(wishes))):
        for a, b, facing, up in ((a, b, looks if where.facing in (None, "") else where.facing, up) for a, b, up, looks in tops[n]) if n in tops else ((*spot, where.up) for spot in spots):
            plan.setdefault(where.area, []).append({"kind": want.kind, "what": want.code, "made": True, "x": a, "y": b} | ({"facing": facing} if facing not in (None, "") else {}) | ({"tag": want.tag} if want.tag else {}) | (
                {"z": up} if up and want.kind != "creature" else {}))
    for area, things in plan.items():
        placed, spots, others = work.place(area, things), {}, []
        for line in placed:
            if found := re.fullmatch(r"OK: (.+) at (\(.+?\)) m(?:, \{.*\})?", line):
                spots.setdefault(found[1], []).append(found[2])
            else:
                others.append(line)
        LAST[:] = [(area, *work.last_at)] if work.last_at else LAST
        if spots:
            text.append(f"Placed in {area} and saved, nothing more to do: " + "; ".join(f"OK: {f'{len(at)} x ' if len(at) > 1 else ''}{line} at {', '.join(at)} m" for line, at in spots.items()) + ".")
        text += others
        work.notes = []
    return text + work.notes


def beside_each_other(pictures, high=430, most=6):
    """Several pictures as one, which costs less to look at"""
    from PIL import Image as Page
    small = [p.convert("RGB").resize((round(p.width * high / p.height), high), Page.Resampling.LANCZOS) for p in pictures[:most]]
    page, left = Page.new("RGB", (sum(p.width for p in small), high)), 0
    for one in small:
        page.paste(one, (left, 0))
        left += one.width
    return page


def own_files():
    """The files of the module that is open, or {}. On a stage also what is only shown so far, whether a module is open or not"""
    return session.check.files() if its_module() or isinstance(session, rehearsal.OnStage) else {}


def item_rows():
    """The items of the palette, also without a module"""
    return palette.rows("item", own_files(), module_haks())


def made_by(maker, rows, tools):
    """What a library makes of sentences, with the line that says so in each file -> (files, blueprints, things)"""
    with footprint.by(shelf.of(maker.made)):
        files, blueprints, things = maker.made(rows, tools)
        return footprint.marked(files), footprint.marked(blueprints), things


def forge(maker, title, sentence, hak="my_things"):
    """A new look for an item, from the library that has one -> (its code, [what to say], [pictures])"""
    own = own_files()
    files, blueprints, made = made_by(maker, [(title, sentence)], made_for(hak, without=maker))
    return made[0].code, [*(one.told for one in made), brought_in(hak, files, blueprints), *carried_on(made, own)], [picture(one.picture) for one in made if one.picture]


def makers(without=None):
    """Who makes something from a sentence, in the order in which they are asked. without: the one that asks what others make"""
    return sorted((one for one in shelf.MAKERS if one is not without), key=lambda one: one.last)


def behind(name, given):
    """What this call goes by besides its words: the user's files that it names, as they are now, what the user said of their world, and what the makers and a library's tool go by, see shelf.Maker.behind and
    shelf.Tool.goes_by"""
    said, module, own = str(given.get("what") or "") if name == "make_thing" else "", worlds.named[-1](), library_tool(name)
    return [allowed.stamps(given), worlds.read(module).lines if module else [], own.goes_by(given) if own and own.goes_by else "", *(found for one in makers() if said and one.behind and (found := one.behind(given.get("name") or "", said)) is not None)]


def new_look(values, what=""):
    """(the library, the settings of an item that only it can give, the sentence for them) of {"Glow": "green"}, or None"""
    return next(((one, *found) for one in makers() if one.asked and (found := one.asked(values or {}, what))), None)


def carried_on(made, before):
    """Those who carry, sell or keep a weapon that was changed get the new one -> [what to say]. before: the files of the module as they were"""
    old = {one.code: load_gff(before[f"{one.code}.uti"])[0] for one in made if not one.fresh and f"{one.code}.uti" in before}
    return jobs().renew(old, "item") if old else []


def made_for(hak, own=None, tables=None, without=None, trying=False, parts=None, look=None, also=None):
    """What a library needs to make something for this hak: the hak, the module's haks and files, table(name), find(file), opened(blueprint), packed(fields, kind), a free code(title, taken),
    others([(name, sentence)]) for what the rest of the program makes in the same step, a folder to work in, trying: whether it is only for a preview, pictures: whether anybody sees those of the
    things, for a wish is shown as a whole and not once more after the yes,
    and what make_thing was given besides the sentence: parts, and look with size, material, pattern, trim, use, solid. without: the library that gets this.
    also: {file: bytes} that the same step has already made for the hak: their names and numbers are taken, and tables go on from there"""
    also, held = {**terrain.over} if also is None else also, {}
    own, haks, tables = guests.at_hand(hak, own_files()) if own is None else own, tuple(module_haks()), tables or functools.cache(functools.partial(table_for, hak))

    def table(name):
        if (data := also.get(f"{name}.2da")) is None:
            return tables(name)
        if held.get(name, (None,))[0] is not data:
            held[name] = data, hakbox.Table(data)
        return held[name][1]

    def find(name):
        with contextlib.suppress(ValueError):
            return also.get(name) or terrain.found_file(name, haks)[0]

    def code(title, taken=()):
        return naming.named(title, title, False, {name[:-4]: ("", "") for name in {*own, *taken} if name.endswith((".uti", ".utc", ".utp"))}, modelbox.taken(hak, haks) | {*taken, *also})[0]

    def others(rows):
        made = crafted([f"{name}: {sentence}" for name, sentence in rows], "", hak, tables=tables, without=without, also=also)
        return made.files, made.blueprints, [one for one in made.things if one.kind == "item"]
    return SimpleNamespace(hak=hak, haks=haks, own=own, also=also, table=table, find=find, opened=lambda data: load_gff(data)[0], packed=packed, code=code, others=others, folder=DATA / "stage", trying=trying or dry is not None, pictures=not (trying or calm or nobody_looks()),
                           parts=parts, look=look or {})


def prepared(crowd, given, before, hak):
    """What libraries do for people before they are made, see shelf.Giver.before -> (the people, {file: bytes} for the hak, {blueprint: bytes}). before: {code: their fields until now}"""
    files, blueprints, out, tools = {**terrain.over}, {}, [], None
    for one, some in zip(crowd, given):
        old = before.get(one.code) if not one.base else None
        for giver, gift in zip(shelf.GIVERS, some):
            if giver.before and (gift is not None or not one.ready) and not (one.ready and not one.named):
                if tools is None:
                    tools = made_for(hak, {**own_files()}, also=files)
                    tools.pictures = False  # they are shown when they wear it, not each thing before that
                with footprint.by(shelf.of(giver.before), counts=False):
                    one, more, new, said = giver.before(one, gift, old, tools)
                    more, new = footprint.marked(more), footprint.marked(new)
                files.update(more)  # the next one sees them, and the blueprints
                tools.own.update(new)
                blueprints, one = blueprints | new, one._replace(told=[*one.told, *said])
        out.append(one)
    return out, files, blueprints


def armed(wears, hak="my_things", later=None, more=None, who=None):
    """What somebody shall wear, after weapons and shields that the editor alone can't make were forged -> (the phrases, [what to say], [pictures]).
    later: a dict that gets the blueprints instead of the module, for whoever brings them in with others. more: files that go into the hak in the same step. who: (file name, what reads the fields) of
    somebody who is there: what libraries do for whoever gets something by a sentence they do here, too, for others see boots only on the clothes"""
    phrases, more, told, pictures = [wears] if isinstance(wears, str) else list(wears or ()), dict(more or {}), [], []
    prints, items, haks, done = {}, item_rows() if wears else [], tuple(module_haks()), set()
    if who and phrases:
        code, fields = who[0].lower(), who[1]()
        called = " ".join(filter(None, (palette.spoken(fields.get(name)) for name in ("FirstName", "LastName"))))
        (one,), files, prints = prepared([shelf.Person(code, called, "", {}, phrases, 1, [], [])], [(None,) * len(shelf.GIVERS)], {code: fields}, hak)
        phrases, told, more = [*one.wears], [*one.told], more | {name: data for name, data in files.items() if terrain.over.get(name) is not data}
    for maker in makers() if phrases else ():
        own, mine = own_files() | prints, []
        for n, phrase in enumerate(phrases):
            if n in done or maker.last:
                continue
            if maker.worn:  # for the toolset can color much by itself
                slot, code, sentence = maker.worn(phrase, items, own, haks) or ("", "", "")
            else:  # "armor: spiked black plate"
                slot, sentence = re.match(r"((?:[A-Za-z][\w ]{1,24}?\s*:\s*)?)(.*)$", str(phrase), re.S).groups()
                code, sentence = "", sentence if maker.claims("", sentence, own) else ""
            if code:
                phrases[n] = slot + code
            elif sentence:
                mine.append((n, slot, sentence))
            done |= {n} if code or sentence else set()
        if mine:
            files, blueprints, things = made_by(maker, [("", sentence) for *_, sentence in mine], made_for(hak, own, without=maker, also={**terrain.over, **more}))
            more, prints = more | files, prints | blueprints
            for (n, slot, _), thing in ((mine[thing.line], thing) for thing in things if thing.line >= 0):
                phrases[n] = slot + thing.code
            told += [thing.told for thing in things]
            pictures += [picture(thing.picture) for thing in things if thing.picture][:2] if dry is None and not nobody_looks() else []
    if later is not None:
        later |= {name[:-4]: data for name, data in prints.items()}
        prints = {}
    return phrases, told + ([brought_in(hak, more, prints)] if more or prints else []), pictures


def are_people(own, haks):
    """-> what says whether words are about somebody, and not about a thing"""
    items, beings = item_rows(), palette.rows("creature", own, haks)
    known = lambda words: bool(shelf.FOLK) and shelf.folk().is_somebody(words, items, beings, own, haks)
    return lambda words: known(words) or (rest := gifts_in([words], haks)[0][0]) != words and not re.fullmatch(rf"\W*(?:on\s+)?(?:{whereto.THEY})\W*", rest, re.I) and known(rest)  # "a dwarf in plate with a skull on the chest", as far as a library understands it, but not "a crown on him"


def called_in(lines, name, own):
    """"give the guard a scar", which a library understands -> (whose name it is, [what they get])"""
    if name or len(lines) != 1:
        return name, lines
    names = [str(text) for fields in creatures.of_module(own).values() for text in plans.names_of(fields)]
    return next(((hit[0], [hit[1]]) for giver in shelf.GIVERS if giver.named and (hit := giver.named(lines[0], names))), (name, lines))


def those_there(lines, wheres, wishes, home, own):
    """"The guards in red cloaks", where guards stand already, are these and no others -> (the lines, with their blueprint before what they get: "guard: in red cloaks", their places and wishes,
    [what to say]). wheres: see places_of, wishes and home: see who_lives"""
    out, more, known, told = [], [], {}, []
    for number, (line, where) in enumerate(zip(lines, wheres)):
        if (area := where.area if where else home) not in known:
            known[area] = load_gff(own[f"{area}.git"])[0].get("Creature List", ()) if f"{area}.git" in own else ()
        codes = [str(entry.get("TemplateResRef", "")).lower() for entry in known[area]]
        if hit := next(filter(None, (whereto.those_said(line, [called(entry) for entry in known[area]]) for called in (plans.names_of, lambda entry: plans.made_as(own, entry)))), None):  # "the baker" is Berta, a baker
            those, rest = hit
            first, *others = dict.fromkeys(codes[n] for n in those)
            if rest is None:
                told.append(f"{line!r}: {len(those)} of them are in {area}, and which one is meant wasn't said, so this is one more. All of them would be 'the ...s'.")
            elif not rest and not (where and (where.x is not None or where.next_to or where.rooms)):
                told.append(f"{line!r}: {len(those)} in {area} already, so nobody was made. One more would be 'a ...'.")
                continue
            elif rest and all(f"{code}.utc" in own for code in (first, *others)):
                line, *more[len(more):] = (f"{code}{':' * bool(re.sub(rf'{dialogs.MARK}|\W', '', rest))} {rest}" for code in (first, *others))  # only what they say is no look
        elif (hit := whereto.does_what(line, [plans.names_of(entry) for entry in known[area]])) and not are_people(own, tuple(module_haks()))(f"a {hit[1].split()[0]}"):  # they became others of the name "Old Flombulate"
            told.append(f"NOT UNDERSTOOD: {hit[1]!r}. {len(hit[0])} who are called so are in {area}, and nobody was made or changed. Say it with another verb and with the name of a thing that stands there, or with 'in' or 'with' for what they wear and hold.")
            continue
        out.append((number, line, where))
    return [line for _, line, _ in out] + more, [*(where for *_, where in out), *[None] * len(more)], {n: wishes[number] for n, (number, *_) in enumerate(out) if number in wishes}, told


def lines_about(who, name=""):
    """-> (a sentence for each person, with a mark in place of what somebody says in it, what these marks stand for). name: all of it is about this one"""
    heard, who = [], colors.in_plain_words(who)
    who = life.first(who) if (life := shelf.life()) else who
    return shelf.folk().lines_of("\n".join(nearest.said_plainly(dialogs.spoken(line, heard)) for line in who.split("\n")), name), heard


class Unmade(ValueError):
    """One of several sentences about people can't become anybody. lines: which of them, as persons() got them. The others can, so make_person makes those"""
    def __init__(self, why, lines):
        super().__init__(re.sub(r"\s*Nothing was (?:made|changed)\.?$", "", str(why)))
        self.lines = lines


def left_without(gone, lines, wheres, wishes):
    """The lines about people with their places and what they do, without some of them. Who should stand beside one of those stands free in the same area"""
    left = [n for n in range(len(lines)) if n not in gone]
    beside = lambda where: isinstance(getattr(where, "next_to", None), tuple)
    return ([lines[n] for n in left], [(where._replace(next_to="") if where.next_to[0] in gone else where._replace(next_to=(left.index(where.next_to[0]), *where.next_to[1:]))) if beside(where) else where
                                       for where in (wheres[n] for n in left)], {left.index(n): wish for n, wish in wishes.items() if n in left})


def crowd_of(lines, name, own, haks, heard=(), talks=None, whole=None):
    """Who is meant by each line -> ([shelf.Person], {code: fields of the creatures of the module and of those to come}). heard: see lines_about. talks: a dict that gets the
    files of the conversations for what they say. whole: the lines as they were said, before libraries took their words out, for the same line means the same one again"""
    items, beings, there, crowd, talks, new = item_rows(), palette.rows("creature", own, haks), creatures.of_module(own), [], {} if talks is None else talks, set()
    speaks = lambda code: str(there[code].get("Conversation", "")).lower()
    has = [speaks(code) for code in there]
    for n, line in enumerate(lines):
        line, says = dialogs.taken(line, heard)
        try:
            one = shelf.folk().understood(line, items, beings, own, haks, name if len(lines) == 1 else "", there, dialogs.taken(whole[n], heard)[0] if whole else None,
                                          lambda alike: dialogs.whose(says, {code: speaks(code) for code in alike if code not in new}, own | talks))
        except ValueError as err:
            if len(lines) == 1:
                raise
            raise Unmade(err, [n]) from err
        if not one.base and not one.ready and f"{one.code}.utc" not in own:
            raise Unmade(f"Two lines are about {one.title!r}, and this is the second one. Put all that is about one person into one line.", [n])
        if says:
            one = one._replace(named=False)  # that is more than the name, so "Berta greets everybody with 'Hello!'" puts no second Berta there
            now = "" if one.base else speaks(one.code)
            goes_on = f"{now}.dlg" in own | talks and dialogs.at_work(dialogs.lines_in((own | talks)[f"{now}.dlg"]))
            talk, files = dialogs.file_for(one.title, says, own | talks, now, has.count(now) > 1)
            talks |= files
            if files or talk != now:
                one = one._replace(values={**one.values, "Conversation": talk}, ready=False)
            one = one._replace(told=[*one.told, f"spoken to, in the conversation {talk}, it says {' Then: '.join(map(repr, says))}{', and goes on with what was there: its quest or its shop is still in it' if goes_on else ''}"])
        crowd.append(one)
        if one.base:  # somebody else in this call shall not get the same file name
            new.add(one.code)
            there[one.code] = {"FirstName": creatures.text(one.title), "Comment": one.values["Comment"]}
    return crowd, there


def of_them(lines, area, own):
    """"Bridesmaid 1: a woman in white" .. "Bridesmaid 4: ...", where four of the name Bridesmaid stand: these are meant, and no four others beside them -> (the other lines, [what to say of these],
    [(area, shelf.Wish) of what each of them shall do])"""
    home = (jobs().area(area) if area else session.front_area()) if session and own else ""
    if f"{home}.git" not in own:
        return lines, [], []
    there, left, gone, does, places = {}, [], {}, [], {}
    for k, entry in enumerate(load_gff(own[f"{home}.git"])[0].get("Creature List", ())):
        for name in plans.names_of(entry):
            there.setdefault(name, []).append(entry)
            places.setdefault(name, []).append(k)
    for line in lines:
        hit = re.match(r"\s*(\S[^:,]*?) #?(\d{1,2})\s*:", line)
        name = hit[1].lower() if hit else ""
        if hit and 1 < len(there.get(name, ())) >= int(hit[2]) > 0 and f"{name} {hit[2]}" not in there:
            gone.setdefault(hit[1], there[name])
            its = shelf.life().heard([line], "", own, home, [])[1].get(0) if shelf.life() else None
            if its and not its.title:  # what it does was said, and not only what its trade does anyway
                does.append((home, its._replace(many=1, title=hit[1], entries=(places[name][int(hit[2]) - 1],))))
        else:
            left.append(line)
    return left, [f"{len(those)} {name} stand there already, so no others were made. All of them in other clothes: make_person(\"...\", name={name!r}). One of them elsewhere: "
                  f"set_properties(\"{home} > {those[0].get('Tag', '')} at {float(those[0]['XPosition']):.1f}, {float(those[0]['YPosition']):.1f}\", {{\"X\": ..., \"Y\": ...}})." for name, those in gone.items()], does


def names_there(area, own):
    """[the names of each] of those who are in the area already, or in the one in front: "talks with the captain" makes nobody if one stands there"""
    its = (jobs().area(area) if area else session.front_area()) if session and own else ""
    return [plans.names_of(entry) for entry in load_gff(own[f"{its}.git"])[0].get("Creature List", ())] if f"{its}.git" in own else []


def who_lives(lines, name, area, own, together=None):
    """What people shall do: -> (the sentences without it, for make_person, {number of a sentence: shelf.Wish}, [(area, shelf.Wish) of those who are there already], the area
    where the others live if none is said). The sentence about somebody who is there, and only about what they do, is no longer among the first"""
    home = (jobs().area(area) if area else session.front_area()) if session and own else ""
    if f"{home}.git" not in own or not (life := shelf.life()):
        return [life.plain(line) for line in lines] if (life := shelf.life()) else lines, {}, [], ""
    return *life.heard(lines, name, own, home, [] if area else [one for one in jobs().drv.areas() if one != home], together), home


def settled(work, crowd, wheres, lives, known, home):
    """Those of the crowd who do something get their places -> (the numbers of those, [what to say]). wheres: the places that were said. "next to him" becomes a spot there"""
    homes, done, own, grounds = {}, {}, own_files(), {}
    for its, wish in known:
        homes.setdefault(its, []).append(wish)
    for n, wish in lives.items():
        one, where = crowd[n], wheres[n]
        exact, new = where and (where.x is not None or where.next_to and isinstance(where.next_to, str)), bool(one.base) or one.named
        those = {its: [k for k, entry in enumerate(load_gff(own[f"{its}.git"])[0].get("Creature List", ())) if str(entry.get("TemplateResRef", "")).lower() == one.code] for its in work.drv.areas()}
        if where == () or wish.title and (not where or not new and those[where.area] or where.x is not None or where.next_to):  # it isn't there, or it is only about a place or the looks: put does that
            continue
        halls = roomsense.shares(one.many, where.rooms, where.among) if where and not exact else {}
        its = where.area if where else home if new or those[home] else next((its for its in those if those[its]), home)
        if those[its] and not new:
            wish = wish._replace(entries=tuple(those[its]), many=len(those[its]))
        else:
            wish = wish._replace(code=one.code, many=one.many, spots=tuple(spot[:2] for spot in work.spots_for([(where, one.many, work.room_of("creature", one.code), True)], grounds)[0]) if exact else ())
        homes.setdefault(its, []).extend([wish._replace(title=one.title, rooms=(room,), many=many) for room, many in halls.items()] if halls and not wish.entries else [wish._replace(title=one.title, rooms=tuple(halls))])
        done[n] = its
    text = [line for its, wishes in homes.items() for line in (f"In {its} and saved, nothing more to do:", *shelf.life().lived(work, its, wishes))]
    at = {}
    for n, its in done.items():
        if found := [(o["x"], o["y"]) for o in objects_in(own_files()[f"{its}.git"]) if o["resref"].lower() == crowd[n].code]:
            at[n] = its, *found[-1]
            LAST[:] = [at[n]]
    for n, where in enumerate(wheres):
        if where and isinstance(where.next_to, tuple) and where.next_to[0] in at:
            its, x, y = at[where.next_to[0]]
            wheres[n] = where._replace(area=its, x=x, y=y, next_to=whereto.THERE)
    return done, text


@tool
def make_person(who: str, name: str = "", area: str = "", x: float | None = None, y: float | None = None, next_to: str = "", hak: str = "my_things"):
    """QUICKEST way to a person or monster, from a plain sentence: "a red skinned tiefling blackguard in black armor with a purplish red
    glowing axe", "Old Marta: a fat innkeeper in a brown dress who says 'A bed?'", "two dwarf guards, level 5, in chainmail and red cloaks". Pass on
    the user's own words: race, class, levels, head, colors, voice, clothes and weapons come by themselves, the rest gets something that fits. area
    with x and y in meters, or next_to, also places it; so does "next to the well" in the sentence. Several people: one in each line. The name of somebody who
    is there changes that one, also the placed copies: who="long red hair and a blue dress", name="Marta". Only the name with a place puts another one there.
    What they do and how they react, too: "the king sits on the throne", "the guard greets dwarves with 'Hail!'", see guide life. "everybody has something to say" gives a line to all who are silent. Unused words are named."""
    (lines, heard), own, haks, life = lines_about(who, name), own_files(), tuple(module_haks()), shelf.life()
    lines, speak = life.asked(lines) if life else (lines, "")
    home = (jobs().area(area) if area else session.front_area()) if session and own else ""
    stood = own.get(f"{home}.git")
    if speak and not lines and stood:
        return shown("\n".join(life.voiced(jobs(), home, speak, None)))
    if not lines:
        raise ToolError("Who shall it be? Say it in a sentence, such as 'an old dwarf smith with a white beard'.")
    if not name and (missing := [one for bring in nearest.BRINGS for one in bring("\n".join(lines), {row["path"][-1] for row in palette.rows("creature", own, haks)})]):  # sheep: the game has none
        for code, title in missing:
            shelf.called("make_monster").do(hak=hak, code=code, name=title)
        own, haks = own_files(), tuple(module_haks())
    name, lines = called_in(lines, name, own)
    lines, those, does = (lines, [], []) if name else of_them(lines, area, own)
    if not lines and not does:
        return shown("\n".join(those))
    lines = [rooms_named(line, area, home, told=those)[0] for line in lines]  # before what they do is taken out: "the ogre sleeps in the last chamber"
    somebody = are_people(own, haks)
    if odd := [line for line in lines if not name and not somebody(line) and meant.role_of(re.split(r"\s(?:that|which|with|in|on|of|at|by|for|from|next|near|beside|(?:carri|hold|lug|drag|pull|push|lift|bring|load|haul|roll|drop)(?:e?s|g?ing))\b|[,.;:]", line)[0])]:  # "a crate that fell open" became an old man
        lines, odd = [line for line in lines if line not in odd], [life.plain(line) if life else line for line in odd]
        those = [*those, *(f"NOT MADE, for it is a thing and nobody: {line!r}. make_thing(what={line!r}{f', area={area!r}' if area else ''}), or place" for line in odd)]
        if not lines and not does:
            raise ToolError("\n".join(those))
    together = None if name else whereto.People(somebody, shelf.folk(), names_there(area, own))
    lines, wishes, known, home = who_lives(lines, name, area, own, together)
    if x is not None and y is not None:  # "Ada sweeps" with a place: it was left out in silence for whoever is there already
        known = [(its, wish._replace(spots=((float(x), float(y)),)) if its == home and len(wish.entries) == 1 and not wish.spots else wish) for its, wish in known]
    lives = wishes, [*known, *does], home
    if not lines:  # all of them are there already, and only what they do was said
        return shown("\n".join([*those, *settled(jobs(), (), [], *lives)[1]]))
    lines, wheres, lost = places_of(lines, area, x, y, next_to, None if lives[0] else together, name)
    if not name:
        lines, wheres, wishes, told = those_there(lines, wheres, lives[0], home, own)
        those, lives = [*those, *told], (wishes, *lives[1:])
        if not lines:
            return shown("\n".join([*those, *settled(jobs(), (), [], *lives)[1]]))
    while True:
        try:
            text, pictures = persons(lines, wheres, lost, name, hak, heard, lives=lives)
            break
        except Unmade as err:  # two goats among five people: nobody was made
            if len(err.lines) == len(lines):
                raise ToolError(f"{err} Nothing was made.") from err
            those += [f"NOT MADE: {dialogs.taken(line, heard)[0].strip()!r}. {err}" for line in dict.fromkeys(lines[n] for n in err.lines)]
            lines, wheres, done = left_without(err.lines, lines, wheres, lives[0])
            lives = done, *lives[1:]
    text += life.voiced(jobs(), home, speak, stood) if life and stood else []
    return shown("\n".join(dict.fromkeys([*text, *those]))) + pictures


def gifts_in(lines, haks):
    """What libraries hear in these sentences about somebody that the toolset has no field for, see shelf.GIVERS -> (the lines without it, [what each of them gives to that one, a tuple])"""
    left, given = [], []
    for line in lines:
        some, (line, marks) = [], dialogs.apart(line)
        for giver in shelf.GIVERS:
            line = giver.means(line, haks) if giver.means else line
        for giver in shelf.GIVERS:
            line, gift = giver.heard(line, haks)
            some.append(gift)
        left.append(f"{line} {marks}" if marks else line)
        given.append(tuple(some))
    return left, given


def persons(lines, wheres, lost=(), name="", hak="my_things", heard=None, things=(), lives=({}, (), "")):
    """Makes or changes the people of these sentences, one in each, and puts them into their places -> ([what to say], [pictures]). heard: see lines_about.
    things: what place() was told about each, lives: see who_lives"""
    own, haks, made, talks = own_files(), tuple(module_haks()), {}, {}
    if heard is None:
        heard = []
        lines = [dialogs.spoken(line, heard) for line in lines]
    whole, (lines, given) = lines, gifts_in(lines, haks)
    each, first = [(text, *says, repr(some)) for (text, says), some in zip((dialogs.taken(line, heard) for line in lines), given)], {}
    for n, one in enumerate(each):
        first.setdefault(one, n)  # four guards of the same sentence have one blueprint
    try:
        crowd, there = crowd_of([lines[n] for n in first.values()], name, own, haks, heard, talks, [whole[n] for n in first.values()])
    except Unmade as err:
        same = each[[*first.values()][err.lines[0]]]
        raise Unmade(err, [n for n, one in enumerate(each) if one == same]) from err
    crowd, more, prints = prepared(crowd, [given[n] for n in first.values()], there, hak)
    made |= {name[:-4]: data for name, data in prints.items()}
    todo = [one for one in crowd if not one.ready]
    if todo or talks:
        jobs().needs_area()
    phrases, forged, pictures = armed([phrase for one in todo for phrase in one.wears], hak, made, *([more] if more else []))
    work, phrases = jobs(), iter(phrases)  # of the module as it is now: for a hak it was opened anew
    if todo or talks:
        work.made = made
        try:
            with footprint.by(shelf.of(shelf.folk().understood)):
                done = work.people([(one.code, one.values, one.base, [next(phrases) for _ in one.wears]) for one in todo], more=talks)
        except ValueError as err:  # it tells whose setting it is, so the others need not go without because of it
            if not (gone := [n for n, one in enumerate(each) if crowd[[*first].index(one)].code == getattr(err, "about", "")]):
                raise
            raise Unmade(err, gone) from err
        same = {one.code for one, (told, _) in zip(todo, done) if told is None}
        crowd = [one._replace(ready=True) if one.code in same else one for one in crowd]
        todo = [one for one in todo if one.code not in same]
        if not nobody_looks() and (seen := [figure for _, figure in done if figure]):
            pictures = [picture(beside_each_other(seen)), *pictures]
    work.notes += gifted([(one.code, given[n], one.title) for one, n in zip(crowd, first.values())], haks)
    if before := {one.code: there[one.code] for one, n in zip(crowd, first.values()) if not one.base and one.code in there and (not one.ready or any(gift is not None for gift in given[n]))}:
        work.notes += work.renew(before)  # last of all: who stands there gets what a library gave to the blueprint, too
    later = [(one.code, given[n], one.title, None if one.base else there.get(one.code)) for one, n in zip(crowd, first.values()) if not one.ready or any(gift is not None for gift in given[n])]
    files = own_files()
    text = [shelf.folk().told_of(one, load_gff(files[f"{one.code}.utc"])[0], files, haks) for one in crowd]
    kept, work.notes = work.notes, []
    order = list(first)
    crowd = [crowd[order.index(one)] for one in each]
    done, lived = settled(work, crowd, wheres, *lives)
    text += lived
    text += put(work, wheres, [Put("creature", one.code, one.title, one.many, work.room_of("creature", one.code), bool(one.base) or one.named or bool(things), str(thing.get("tag") or ""))
                               if (where is not None or one.base) and n not in done else None for n, (one, where, thing) in enumerate(zip(crowd, wheres, things or [{}] * len(wheres)))])
    text += lost
    if not any(wheres) and not lived:
        text.append(f"To place: make_person({crowd[0].title!r}, area=..., next_to=...).")
    for n, giver in enumerate(shelf.GIVERS):
        text += giver.after([(code, some[n], title, old) for code, some, title, old in later], hak) if giver.after and later else []
    return [*text, *kept, *forged], pictures


def another_thing(own, words, before, joint):
    """Whether "a chest" is a thing of its own in "a table and a chest", and no part of the one before, as in "a table with a candle and a book on it" """
    if any(one.claims("", before, own) for one in makers() if not (one.apart or one.last)):  # it stays together
        return False
    what_is = lambda text: next(("thing" if one.last else "item" for one in makers() if one.claims("", text, own)), "")
    if joint == "with" or re.search(r"\b(?:on|in|inside|over|under|above|behind|onto) (?:it|them|top|his|her|its|their)\b", words, re.I) or not (kind := what_is(words)):
        return False
    held = re.search(r"\b(?:with|on|under|over|holding|carrying|bearing|showing|like|says?|saying|called|named|reading)\b|\b(?:of|for) (?:an?|the|two|three)\b|[\"“”:]", before, re.I)
    return what_is(before) in (("item",) if held and kind == "item" else () if held else ("item", "thing"))


Crafted = namedtuple("Crafted", "files blueprints things of pictures")  # {file: bytes} for the hak and for the module, [shelf.Thing], {line: Put}


def crafted(lines, name, hak, parts=None, tables=None, without=None, trying=False, also=None, **look):
    """What sentences would become. Nothing is written yet. without: a library that isn't asked. trying: it is for a preview"""
    own, tables, asked, lines = guests.at_hand(hak, own_files()), tables or functools.cache(functools.partial(table_for, hak)), makers(without), [colors.in_plain_words(line) for line in lines]
    rows = [(name, lines[0])] if parts else naming.lines_of("\n".join(lines)) or [(name, "")]
    trim = look.get("trim") or ""
    more = [look.get("pattern") or "", f"{trim} trim" if trim and paintbox.is_look(trim) else trim]  # "bronze bands around the grip" says itself what it is
    out, todo = Crafted({}, {}, [], {}, []), {}
    for n, (title, sentence) in enumerate(rows):
        title, whole = name if len(rows) == 1 and name else title, naming.with_more(sentence, look.get("material") or "", more)
        whose = next((n for n, one in enumerate(asked) if one.last or not parts and one.claims(title, whole, own)), None)
        if whose is None:
            raise ToolError(f"No library that is here makes {sentence!r}. guide() lists them.")
        todo.setdefault(whose, []).append((n, (title, sentence if asked[whose].last else whole)))
    for whose, some in sorted(todo.items()):
        files, blueprints, things = made_by(asked[whose], [row for _, row in some], made_for(hak, own | out.blueprints, tables, asked[whose], trying, parts, look, {**(terrain.over if also is None else also), **out.files}))
        out.files.update(files)
        out.blueprints.update(blueprints)
        out.things.extend(things)
        out.pictures.extend([one.picture for one in things if one.picture][:3])
        out.of.update({some[one.line][0]: Put(one.kind, one.code, one.title, one.many, one.room, one.kind == "item" or one.fresh) for one in reversed(things) if one.line >= 0})
    out.pictures.extend([one.film for one in out.things if one.film][:2])
    return out


@tool
def make_thing(what: str, name: str = "", area: str = "", x: float | None = None, y: float | None = None, next_to: str = "", size: list[float] | None = None,
               material: str = "", pattern: str = "", trim: str = "", use: Literal["", "static", "usable", "container"] = "", solid: bool | None = None,
               parts: list[dict[str, Any]] | None = None, hak: str = "my_things"):
    """QUICKEST way to a new placeable, weapon, shield, armor or clothing with a look of its own, from a plain sentence: "a mossy stone altar with glowing blue
    runes, 2 m wide", "a gravestone that says 'Here lies Bob'", "spiked black plate", "the Frostguard set: ice blue plate with runes". It goes into your own hak,
    the open module and its palette. area with x and y in meters, or next_to, also places it. Several things: one sentence in each line; "Old Chest: a mossy oak chest" gives a name. The same name again changes that thing. Words not
    used are named in the answer: say them another way, or use size [wide, deep, high] in meters, material, pattern, trim, use.

    trim is the material of bands and frames. use: static, usable or container. A lid or lever moves and sounds, a flame gives light.
    parts: a larger thing of your own from several ones, read guide('things') first.
    For example also "an oak table with two candles and a book on it", "a black battleaxe with gold trim and a purplish red glow".
    Look at the picture: is it what was wanted?"""
    own = own_files()
    lines = [one for line in ([str(what)] if parts else re.split(r"[\n;]+", str(what))) if line.strip() or parts for one in ([line] if parts else shelf.lines_of(line))] or [""]
    lines, wheres, lost = places_of(lines, area, x, y, next_to, None if parts else functools.partial(another_thing, own), "" if parts else name, on_top=True)
    name = name if len(lines) == 1 or not lines[0].startswith(f"{name}: ") else ""
    try:
        files, blueprints, things, puts, pictures = crafted(lines, name, hak, parts, size=size, material=material, pattern=pattern, trim=trim, use=use, solid=solid, areas={where[0] for where in wheres if where})
    except ValueError as err:
        tool_in = functools.partial(nearest.gap_of, gaps=nearest.THINGS)  # for "a straw hat" the game has straw ready
        if "No shape is known" not in str(err) or not (has := [one for line in lines if (one := furniture.ready_made(line, palette.rows("placeable", own, tuple(module_haks())))) and tool_in(line) in (None, tool_in(one))]):
            raise
        raise ToolError(f"Nothing was made, make_thing has no shape for this. The game has such a thing ready: furnish(area=\"{area or 'ITS NAME'}\", what=\"{', '.join(has)}\", "
                        "where=\"a room, a thing that is there or 'x, y'\"). Only for a look of its own: put it together with parts, see guide('things').") from err
    text, items, made = [one.told for one in things], [one for one in things if one.kind == "item"], [one for one in things if one.kind != "item"]
    if files or blueprints:
        text += [brought_in(hak, files, blueprints), *carried_on(items, own)]
    if any(wheres):
        text = put(jobs(), wheres, [puts.get(n) for n in range(len(wheres))]) + text
    elif made:
        text.append(f"To place {'it' if made[0].many < 2 else f'all {made[0].many}, once for each'}: place(area, [{{'kind': {made[0].kind!r}, 'what': {made[0].code!r}, 'x': ..., 'y': ...}}]), in meters.")
    text += lost
    if items and not made and (odd := [key for key, value in (("size", size), ("use", use), ("solid", solid)) if value not in (None, "", [])]):
        text.append(f"NOT USED: {', '.join(odd)}, which are for things that stand somewhere. What is worn or carried has the size of its kind: say it in the words, such as \"a huge axe\".")
    for one in items[:1]:
        text.append(" ".join(filter(None, [f"To give it to somebody: edit_blueprint or set_properties with wears=[{one.code!r}].", one.hint])))
    text += [one.hint for one in made[:1] if one.hint]
    return ["\n".join(text), *(picture(one) for one in pictures)]


@tool
def make_placeable(hak: str, code: str, name: str, model: str, height: float | None = None, use: Literal["static", "usable", "container"] = "static",
                   solid: bool = True, cells: dict[str, str | int | float | None] | None = None, movements: dict[str, dict[str, Any]] | None = None,
                   sounds: str | dict[str, str] | None = None, repair: bool = True):
    """A new placeable from a 3D model of your own (.glb, .fbx, .obj), in a hak of your own, with walk map, table row and blueprint; read
    guide('models') and guide('make_placeable') first. Simple things: make_thing makes them from a sentence. code: its short file name, such as "my_well". use:
    static is scenery, usable reacts to clicks, container holds items. height in meters. Then
    add_haks([hak], on_top=True), and place(kind placeable, what = name).

    solid false: people walk through. cells: other columns of placeables.2da.
    movements: objects of the file turn, slide, glow or fade: idle (all the time), open (from closed to open), switch (from off to on), on (a loop while on):
    {"open": {"seconds": 0.7, "parts": {"lid": [-105, 0, 0]}}}: degrees around Blender's x, y, z and the object's origin, or rows of [time, x, y, z]. Or
    keyframed in Blender, with those names.
    sounds: "chest_large", or {"open": "a.wav", "use": "growl", "like": "lever"}.
    Faults of the model are repaired, and the answer says which; repair=false leaves them.
    Look at the pictures in the answer."""
    files, said, parts, film = modelbox.placeable(code, name, model, height, solid, use, module_haks(), table_for(hak, "placeables"), cells, movements, sounds,
                                                  functools.partial(table_for, hak), repair, was=modelbox.made_before(hak, code, own_files(), "utp"))
    return into_hak(hak, files, said, parts) + ([picture(film)] if film else [])


@tool
def make_item(hak: str, code: str, name: str, model: str, base: str, height: float | None = None, colors: dict[str, int | str] | None = None,
              description: str | None = None, icon_view: list[float] | None = None, repair: bool = True):
    """Make a new shape for an item from a 3D model (.glb, .fbx, .obj), in a hak of your own: in the hand, on the body, on the ground, its icon and a blueprint; read
    guide('models') and guide('make_item') first (only another color or a shape of the game: edit_blueprint; a weapon from a sentence: make_thing). base: a
    base item such as longsword, smallshield, helmet, miscmedium, amulet: it decides damage, slot and size of the icon. Then add_haks([hak], on_top=True);
    edit_blueprint gives it magic.

    height in meters, else as modeled. Shields, weapons: the grip is the origin. Materials named metal1, metal2, cloth1, cloth2, leather1 or leather2 take the
    item's colors on a helmet: colors {"metal1": "black"}.
    icon_view: [turn, tilt] in degrees, if the icon should show it from another side.
    A helmet covers the whole head and is closed on all sides, since the game takes the head away under it: open ones are refused. Faults of the model are
    repaired, and the answer says which; repair=false leaves them."""
    files, said, parts, shown_icon = modelbox.item(code, name, model, base, hak, module_haks(), height, icon_view and tuple(icon_view), description, colors,
                                                   table_for(hak, "baseitems"), repair, modelbox.made_before(hak, code, own_files()))
    return into_hak(hak, files, said, parts, shown_icon)


@tool
def make_armor(hak: str, code: str, name: str, model: str, armor_class: int = 5, colors: dict[str, int | str] | None = None, model_woman: str | None = None,
               over: str | None = None, description: str | None = None, repair: bool = True):
    """Make armor or clothes of a new shape from a 3D model (.glb), in a hak of your own, fitted to both sexes of all six races, slim and heavy, with icons and
    a blueprint; read guide('models') and guide('make_armor') first (only other colors: edit_blueprint; other pieces of the game: change_armor). Model it around
    the figure from model_for_blender("man"). armor_class 0 to 8. Then add_haks([hak], on_top=True).

    The name of every object begins with its part: chest, neck, belt, pelvis, and with l or r at the end sho, bicep, fore, hand, leg, shin, foot (shol, bicepr,
    ...). Parts that you leave out stay as on over, the file name of an armor of the game.
    Materials named metal1, metal2, cloth1, cloth2, leather1, leather2 take the item's colors: colors {"metal1": "black"}. model_woman: one of its own for
    women. Faults of the model are repaired, and the answer says which; repair=false leaves them."""
    files, said, parts, shown_icon = modelbox.armor(code, name, model, hak, module_haks(), armor_class, model_woman, colors, over, description,
                                                    functools.partial(table_for, hak), repair, modelbox.made_before(hak, code, own_files()))
    return into_hak(hak, files, said, parts, shown_icon)


@tool
def armor_pieces(piece: Literal["neck", "torso", "belt", "pelvis", "shoulder", "bicep", "forearm", "hand", "thighs", "shins", "feet", "robe"], woman: bool = False):
    """See every look of one piece of armor with its number, also those of the module's haks. Armor in this game is put together from these pieces,
    and each can be changed alone. For a torso also its armor class. Then change_armor."""
    page, numbers, protects = modelbox.pieces(piece, woman, module_haks())
    by_class = {}
    for number, armor_class in protects:
        by_class.setdefault(int(armor_class), []).append(number)
    text = f"{len(numbers)} looks. The colors are only an example: the item's own are used." + "".join(f"\nArmor class {c}: {', '.join(map(str, n))}" for c, n in sorted(by_class.items()))
    return [text, picture(page)]


@tool
def change_armor(name: str, pieces: dict[str, int], copy_of: str | None = None, values: dict[str, str | int | float | bool] | None = None):
    """QUICKEST way to change single pieces of an armor: shoulder pads, torso, biceps, forearms, hands, belt, pelvis, thighs, shins, feet, neck, robe. pieces
    {"shoulders": 14, "left hand": 5, "torso": 30}: numbers from armor_pieces; without left or right it is both. name: file name of the blueprint; copy_of starts a
    new one from any armor. values as in edit_blueprint. The torso decides the armor class. New pieces of your own: make_armor."""
    return shown(f"Saved {name}: " + ", ".join(jobs().blueprint("item", name, {**(values or {}), **modelbox.piece_fields(pieces)}, copy_of)))


# ---- looking before anything is made -----------------------------------
SEEN = 1.5  # seconds in which nobody has seen yet that the picture is another one
on_the_page = []  # what the user said there. Only this talk shows the page, so another agent's inbox is not the place for it
PAGE_SAID = Path(os.environ["AURORA_PAGE_SAID"]) if os.environ.get("AURORA_PAGE_SAID") else None  # or a folder, for an agent that also listens while it does nothing


def on_page(words, yes, scene):
    """What the user says on the preview page, for the next answer to the agent, with what they tagged there"""
    if hold.on:  # what they say now is how it goes on
        hold.answered("on" if yes else "", words)
        hold.aside.clear()  # it reaches the agent below, whatever it is
    shown = page.about(scene)  # what the user took from the list themselves
    one = recipes.get(scene=scene) or (recipes.get(shown["number"]) if shown.get("picked") and shown.get("number") and shown.get("state") == "preview" else None) or {}
    about = f", about {one['title']!r} (preview {one['number']})" if one else ""
    about += f", looking at {shown['picked']}" if shown.get("picked") else ""
    if yes and one and page.scene not in ("", scene) and page.scene in one.get("scenes", ()) and time.monotonic() - page.since < SEEN:  # it became more in the very moment in which they pressed
        page.says("It has just become more. Look once more, and then press Make it.")
        yes = False
    if yes and one:
        recipes.agree(one["number"], words, own=True)
    if ledger.cross(words) and one:
        recipes.note(one["number"], asked=demands.ticks(ledger.some))
    try:
        tags = flags.told(json.loads(flags.file_of(DATA / "stage", scene).read_text("utf-8")))
    except (OSError, ValueError):
        tags = []
    if tags == tags_told:  # once is enough
        tags = []
    elif tags:
        tags_told[:] = tags
    if os.environ.get("AURORA_HAND") == "1":  # nobody but the user made this wish, in the window of our own toolset: that goes on with it
        page.window.asked("said", yes=bool(yes and one), number=one.get("number", 0), words=" ".join(filter(None, [words, *tags])))
        return
    left_there(f"On the preview page{about}: {words or ''}" + (f"{' ' if words else ''}Yes, make it: make_it({one['number']})" if yes and one else "") + "".join(f"\n{line}" for line in tags))


def said_there():
    """Takes what was just answered by itself, so that it is not told twice"""
    on_the_page.clear()
    if PAGE_SAID:
        inbox.take(PAGE_SAID)


tags_told = []  # what was last said about the user's tags
page = browser.Browser(DATA / "stage", on_page, window=nextdoor.Window(lambda: DATA))
page.clicked, page.switches = pressed_there, offers.switches
recipes = browser.Recipes(DATA / "stage" / "shown.json")
follower = following.Follower(page)
phone = phones.Phone(page, follower)
hand = switcher.Switcher(page, phone, recipes, lock.locked)
recipes.told = lambda one: phone.ticked(page.asked(one))
follower.at_work = lambda: lock.locked() and not phone.on  # the phone gets the picture of a step along with its answer


def at_hand():
    """The list of all there is on the page gets the newest state: after each step, and when the page is about to show something"""
    if not page.runs or isinstance(session, rehearsal.OnStage):
        return
    try:
        hand.after(session, module_haks, open_wish())
        page.switch()
    except Exception:  # it is being saved just now, or can't be read: the next step has it, and no answer of a tool is lost for a list
        pass


page.showing = at_hand
FOR_HAK = ("make_placeable", "make_item", "make_armor")  # they write into a hak, and the module needs it afterwards
TRIED = (*FOR_HAK, "change_armor", "edit_blueprint", "new_area", "furnish")
LINES = r"[\n;]+"
PREVIEWS_AGAIN = 3  # scenes that one call shows once more


def played(title, rows, wait=0):
    """Lets the user listen to a list of sounds on the page and take one, see scenes.Stage.listen. wait: up to so many seconds for that -> [what to say]"""
    how = settings.of("preview")
    if how == "off" or getattr(getattr(session, "desktop", None), "fast", False) or dry is not None:
        return []
    _, told = page.show(stage_for().listen(title, rows), how=how, picture=False)
    said = [phones.SILENT if phone.on else told or "The page plays them, and the user can take one there."]
    if wait and not phone.on:
        answer = page.answer(min(wait, 240))
        said.append(f"THE USER SAYS: {answer[0]}" if answer else "The user has not taken one yet.")
        said_there()
    return said


def stage_for(files=None, own=None, hak=""):
    """hak: the one that something is made for. It counts, too, if this module doesn't have it yet, for what another one brought into it isn't made again"""
    shown = isinstance(session, rehearsal.OnStage)
    haks = [*(session.haks if shown else module_haks())]
    if hak and hak.lower() not in [one.lower() for one in haks] and (path := hakbox.hak_path(hak)).is_file() and hakbox.ours(path):
        haks.insert(0, path.stem)
    return scenes.Stage(DATA / "stage", haks, {**session.files, **(files or {})} if shown else files, own_files() if own is None else own)


def photographed(area, size, of="", light="day", people=True):
    """What somebody sees who stands in an area of the open module, from where one sees most of it, in its own light and fog and with nothing written on it. The preview page draws it unseen.
    size: (wide, high) of the picture, or "above" for a map of all of it, of: what shall be in its middle, a room or something that stands there, light: day, dusk or night, people: False leaves them out,
    or people(the fields of one) says who is in it -> a PIL.Image"""
    work = jobs()
    code = work.area(area)
    files, found = work.drv.check.files(), work.tileset(code)
    are, git = (load_gff(files[f"{code}.{kind}"])[0] for kind in ("are", "git"))
    if not found.interior and not int(are.get("DayNightCycle", 0)):  # out there it is always the same time
        if int(are.get("IsNight", 0)):
            light = "night"
        elif light != "day":
            are["DayNightCycle"] = gff.Byte(1)  # it was asked for all the same
    strip = {"light": light}
    if of:
        room, _, spot = work.room_called(code, of)
        strip |= {"room": room} if room else {}
        strip |= {"at": [*spot, walk.Walk(files[f"{code}.are"], found, work.haks()).up(*spot) or 0]} if spot else {}
    if people is not True:
        git["Creature List"] = [one for one in git.get("Creature List", ()) if people and people(one)]
    if size == "above":
        strip["above"] = size = [int(are["Width"]), int(are["Height"])]
    rooms = following.rooms_of(work, code) if found.interior else None
    scene = stage_for(own=files).area(code, work.shown(code), are, git, found, coming=False, shot=[*size], strip=strip, rooms=rooms)  # whoever sees it plays, and an ambush is no surprise then
    try:
        return phone.strip(scene)
    except (RuntimeError, OSError) as err:
        raise ValueError(f"No picture of {work.shown(code)} could be drawn: {err}. Nothing was changed.") from None


def likeness(what):
    """How something looks that is there already, with nothing written on it, for whoever needs a picture to go by. what: a picture file of the user's, an area of the open module, a blueprint by its name, or a
    model or creature of the game -> (a PIL.Image, what it is called), or None if there is no such thing"""
    if path := allowed.file(what):
        with PIL.Image.open(path) as file:
            return PIL.ImageOps.exif_transpose(file).convert("RGB"), Path(path).stem
    if session and (area := area_file(what)) in now().areas():
        return photographed(area, (1216, 832)), jobs().shown(area)
    on = stage_for()
    if known := there_already(what, on):
        kind, code, title = known
        return (seen, title or code) if (seen := tryout.alone(on, kind, code)) else None
    return None


def called_so(name, values):
    """The arguments of a tool, checked as if it had been called with them"""
    model = mcp._tool_manager.get_tool(name).fn_metadata.arg_model
    if unknown := set(values) - set(model.model_fields):
        raise ToolError(f"{name} has no {', '.join(sorted(unknown))}. It takes: {', '.join(n for n in model.model_fields if n != 'permission')}")
    values = all_heard(name, values, True)[0]
    return {key: value for key, value in model.model_validate(values).model_dump_one_level().items() if key in values}


def gifted(gifts, haks):
    """Gives people what gifts_in found for them, now that they are in the module. gifts: [(file name, what each library gives to them, their name)] -> [what to say]"""
    files, changed, said = own_files(), {}, []
    if isinstance(session, rehearsal.OnStage):
        session.gifts += gifts  # the levels that the toolset gives them after the yes push out what stands in their classes, see at_once
    for code, some, title in gifts:
        if f"{code}.utc" not in files:
            continue
        fields, kind = load_gff(changed.get(f"{code}.utc") or files[f"{code}.utc"])
        before = packed(fields, kind)
        for giver, gift in zip(shelf.GIVERS, some):
            said += giver.give(fields, gift, files, haks, title)
        if (after := packed(fields, kind)) != before:
            changed[f"{code}.utc"] = after
        for giver in shelf.GIVERS:
            changed |= {file: data for file, data in (giver.needs(fields) if giver.needs else {}).items() if file not in files}  # one that the user changed stays theirs
    if changed:
        jobs().imported(changed, DATA / "import")
    return said


@contextlib.contextmanager
def tables_seen(files):
    """Meanwhile the tables among files count, though no hak has them yet: a new row of one is a number that somebody can get"""
    before = terrain.over
    terrain.over = before | {file: data for file, data in files.items() if file.endswith(".2da")}
    try:
        yield
    finally:
        terrain.over = before


def seen_people(who, name, hak, moves=None):
    """-> ([scenes.Piece], [what to say]) of people from sentences. moves: what they do in the scene, if it isn't what everybody can"""
    (lines, heard), own, haks = lines_about(who, name), own_files(), tuple(module_haks())
    if life := shelf.life():  # "when it rains they go inside" is about those who are there, and nobody to be shown
        lines = [line for line in lines if name or life.without(line) is not None]
    whole, (lines, given) = lines, gifts_in(lines, haks)
    crowd, there = crowd_of([life.without(line) or "" for line in lines] if life else lines, name, own, haks, heard, None, [life.plain(line) for line in whole] if life else whole)
    plan = plans.Plan(own, haks)
    with only_tried() as files:
        crowd, more, prints = prepared(crowd, given, there, hak)
        todo, made = [one for one in crowd if not one.ready], {name[:-4]: data for name, data in prints.items()}
        phrases, forged, _ = armed([phrase for one in todo for phrase in one.wears], hak, made, *([more] if more else []))
    plan.made, phrases = made, iter(phrases)
    with tables_seen(more):
        plan.people([(one.code, one.values, one.base, [next(phrases) for _ in one.wears]) for one in todo])
    there = plan.drv.check.files()
    on, fields = stage_for(files, there, hak), [load_gff(there[f"{one.code}.utc"])[0] for one in crowd]
    for entry, some in zip(fields, given):
        for giver, gift in zip(shelf.GIVERS, some):
            if giver.seen:
                giver.seen(entry, gift, on)
    for entry, line in zip(fields, whole if life else ()):
        life.seen(entry, line)
    return [on.creature(entry, one.title, moves) for one, entry in zip(crowd, fields)], [shelf.folk().told_of(one, entry, there, haks, "Shown:") for one, entry in zip(crowd, fields)] + [f"{one.title} {told}." for one, some in zip(crowd, given) for giver, gift in zip(shelf.GIVERS, some) if (told := giver.told(gift))] + plan.notes


def seen_things(lines, name, hak, **more):
    """The same for what is made from a sentence"""
    files, blueprints, things, *_ = crafted(lines, name, hak, trying=True, **more)
    on, own = stage_for(files, own_files() | blueprints, hak), blueprints | files
    shown_now = []
    for one in things:
        file = next((f"{one.code}.{ending}" for ending in ("uti", "utp") if f"{one.code}.{ending}" in own), f"{one.code}.uti")
        shown_now += tryout.pieces(on, file[-3:], on.fields(file), one.title, both=len(things) < 3)
    return shown_now, [as_shown(one.told) for one in things]


def as_shown(text):
    return re.sub(r"^(Made|Changed) ", "Shown: ", re.sub(r", blueprint \w+", "", text, count=1))


def there_already(line, on):
    """(what kind it is, its code, its row) of something that exists and has exactly this name, or None"""
    said = line.strip().lower()
    for kind, ending in (("creature", "utc"), ("placeable", "utp"), ("item", "uti"), ("door", "utd")):
        rows = palette.rows(kind, own_files(), module_haks())
        if hit := palette.called(rows, said):
            return ending, hit["resref"].lower(), hit["path"][-1]
        if f"{said}.{ending}" in own_files():
            return ending, said, ""
    return ("mdl", said, "") if re.fullmatch(r"\w{1,16}", said) and on.pictures.find(f"{said}.mdl") else None


def seen_area(area, tileset, size, steps, things, number=0, begun=None, fitted=None):
    """-> (the scene, its title, [what to say], [what makes it]). number: of a plan that goes on. begun: what new_area is called with, fitted: what furnish is"""
    plan, does, text, stands, down = plans.Plan(own_files(), module_haks(), tileset_named), [], [], None, 38
    state, was = lambda: following.areas_in(plan.drv.check.files()).get(area), None  # what is new in it is marked
    area, _, seen = (part.strip() for part in area.partition(">"))  # what a player there sees
    if number:
        does = [step for step in (recipes.get(number) or {}).get("steps", ()) if step[0] in ("new_area", "shape_terrain", "place", "furnish")]
        if not does:
            raise ToolError(f"Preview {number} is no plan of an area")
        plan.follow(does)
        plan.notes, title = [], does[0][1].get("area") or does[0][1]["name"]
        area = plan.area(title)
        title, was = plan.shown(area), state()
    elif begun:
        if begun.get("tileset"):
            begun["tileset"] = tileset_by(begun["tileset"]).file
        area, text = plan.begin(**begun)
        title, text = begun["name"], [re.sub("^(OK, made and saved|Made and saved): ", "Shown: ", line) for line in text]
        does.append(["new_area", begun])
    elif tileset or size:
        if not tileset or not size or len(size) != 2:
            raise ToolError("A new area needs tileset and size [wide, high] in tiles. For one that is there give only area.")
        found, title = tileset_by(tileset), area or "New Area"
        area = plan.new_area(title, found, *map(int, size))
        does.append(["new_area", {"name": title, "tileset": found.file, "width": int(size[0]), "height": int(size[1])}])
    else:
        area = plan.area(area)
        title, was = plan.shown(area), state()
    called = title if does and does[0][0] == "new_area" else area  # the toolset gives a new one its file name
    if steps:
        text += plan.shape(area, steps)
        does.append(["shape_terrain", {"area": called, "steps": steps}])
    if things:
        said, things = plan.place(area, things)
        text += said
        does += [["place", {"area": called, "things": things}]] if things else []
    if fitted:
        text += [line.replace("OK, saved: ", "Shown: ", 1) for line in plan.fitted_out(area, fitted["what"], fitted.get("where", ""), fitted.get("anew", False))]
        does.append(["furnish", {**fitted, "area": called}])
    files, found = plan.drv.check.files(), plan.tileset(area)
    are, git = load_gff(files[f"{area}.are"])[0], load_gff(files[f"{area}.git"])[0]
    reached = [(f"the {o['kind']} {o['tag'] or o['resref']}", o["x"], o["y"]) for o in objects_in(files[f"{area}.git"]) if o["kind"] in ("creature", "door")]
    remarks = [f"{'IMPORTANT' if weight == 3 else 'Question'}: {what}" for weight, what in tilesense.review(files[f"{area}.are"], found, reached, grave=fitted or not does)[0] if weight > (2 if fitted else 1) or does and not fitted][:5]
    remarks += [f"{'IMPORTANT' if weight == 3 else 'Question'}: {what}" for weight, what in tilesense.remarks(files, module_haks(), area) if weight > 1][:3]
    if any(note.startswith("NOT POSSIBLE") for note in plan.notes):
        remarks.append(f"All else is in the plan. Give only those again, elsewhere: preview(number={recipes.next()}, things=[...]).")
    on, more = stage_for(own=files), {}
    if of_all := re.fullmatch(r"(heart|way in)\b\W*(.*)", seen, re.I | re.S):  # the finished scene, without anybody having to know from where it is seen best
        there, ground = viewpoint.standing(git), walk.Walk(files[f"{area}.are"], found, module_haks())
        more["heart"] = viewpoint.heart(there, of_all[2])
        stands = viewpoint.way_in(load_gff(files["module.ifo"])[0], area, git, ground, more["heart"]["at"][:2]) if of_all[1].lower() == "way in" else ground.look_out(*more["heart"]["at"][:2])
        if not stands:
            raise ToolError(f"{area} has no way in yet. preview(area=\"{area} > heart\") shows the middle of what goes on there.")
        if of_all[1].lower() == "way in":
            del more["heart"]
            down = 14  # flat enough to see the room, and not only the floor before one's feet
            more["behind"] = max(4, viewpoint.room_behind(git, ground, stands))  # further back the camera is within the wall, and all is black
        text.append(viewpoint.told(there))
    elif sky := re.fullmatch(r"(?:the )?sky\b\W*(?:(?:to|in|towards?|facing|looking)\s+)*(?:the\s+)?(.*)", seen, re.I):
        if not (skies := on.skies(are)):
            raise ToolError(f"{area} has no sky. shape_terrain(area=\"{area}\", steps=[{{\"do\": \"mood\", \"what\": \"clear sky\"}}]) gives it one.")
        ground = walk.Walk(files[f"{area}.are"], found, module_haks())
        way = plan.bearing(area, "creature", sky[1], (ground.width * 5, ground.height * 5)) if sky[1] else None
        stands = viewpoint.skyward(ground, on.data_of(f"{[*skies.values()][0]}.mdl"), way)
        down, more["behind"] = viewpoint.SKYWARD, viewpoint.BACK
        text.append(f"The sky as a player sees it who stands at {stands[0]:g}, {stands[1]:g} and looks {list(COMPASS)[round(stands[3] / 45) % 8]}")
    elif seen and (drawn := next((got for one in scenes.LINES if (got := one(seen, files, module_haks(), area)) is not None), None)):  # "patrols": seen from above, with the ways that a library draws
        text += drawn[1]
        more |= scenes.lined(drawn[0], are)
    elif seen:
        if spot := re.fullmatch(r"([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*(.+))?", seen):
            x, y = float(spot[1]), float(spot[2])
            stands = walk.Walk(files[f"{area}.are"], found, module_haks()).look_out(x, y, plan.bearing(area, "creature", spot[3], (x, y)) if spot[3] else None)
        else:
            stands, down = plan.look_at(area, seen), 24  # flatter, to see its roof
        text.append(f"As a player sees it who stands at {stands[0]:g}, {stands[1]:g} and looks {list(COMPASS)[round(stands[3] / 45) % 8]}")
    if fitted and not seen and plan.layouts:  # the room as one sees it who comes in
        frame = list(plan.layouts.values())[-1].frame
        stands = walk.Walk(files[f"{area}.are"], found, module_haks()).look_out(*frame.at(max(1.5, frame.long * 0.22), 0), frame.way("ahead"))
    drafted = does or isinstance(session, rehearsal.OnStage) and any(files.get(name) != session.check.own.get(name) for name in (f"{area}.are", f"{area}.git"))
    more |= {"number": recipes.next(), "person": on.person()} if drafted else {"where": f"{now().module.name}"} if session else {}
    if found.interior:  # so that a tag there knows its room
        more["rooms"] = following.rooms_of(plan, area)
    if phone.on and not seen:
        more["way"] = phones.way_through(walk.Walk(files[f"{area}.are"], found, module_haks(), files[f"{area}.git"]), *viewpoint.tour(git, more.get("rooms")))
    news = changes.between(was, state()) if was and does else None
    return on.area(area, title, are, git, found, stands, down, news, state="preview" if drafted else "saved", **more), title, [*text, *plan.notes, *remarks], does


def seen_in_hak(make, **values):
    """For preview: what a tool that writes one new thing into a hak would make. make: that tool, with code and name among its values -> (scenes.Stage, title, [what to say])"""
    with only_tried() as files:
        answer = make(**values)
    text, on = (answer if isinstance(answer, str) else answer[0]).splitlines(), stage_for(files)
    pieces = [piece for kind, _, fields in tryout.blueprints(files) for piece in tryout.pieces(on, kind, fields, values.get("name", ""), both=True)]
    return on.together(values["code"], values["name"], pieces, number=recipes.next()), values["name"], text


def seen_tool(name, values):
    """What another tool would make -> (scenes.Stage, [Piece], its scene if it is a tileset, title, [what to say])"""
    if name not in (known := (*TRIED, *(one.do.__name__ for one in shelf.shown()))):
        raise ToolError(f"tool is one of {', '.join(known)}. For people and things say it in what, for an area give area with steps and things.")
    values = called_so(name, values)
    if name not in TRIED:
        return shelf.called(name).sees(**values)
    if name in FOR_HAK:
        return seen_in_hak(globals()[name], **values)
    plan = plans.Plan(own_files(), module_haks())
    code, file, files, fields, title = changed_look(name, values, plan)
    on = stage_for(files, plan.drv.check.files())
    return on.together(code, title, tryout.pieces(on, file[-3:], fields, title, both=True), number=recipes.next()), title, plan.notes


class NothingToSee(ToolError):
    """What this call changes has no look: a lock, a script, what a merchant sells. Who asked for a picture of it is told so"""


def changed_look(name, values, plan):
    """What edit_blueprint or change_armor would make, in the files of a plan -> (its code, the file it is seen in, {file: bytes} for the hak, its fields, its title). What no picture shows of an item stands
    in plan.unseen then: its price, its magic. Only its window in the toolset sets that"""
    plan.needs_area()
    kind, code = plan.called(values.get("kind", "item" if name == "change_armor" else ""), values.get("copy_of") or values["name"], copy=True)
    new, wishes = titled_copy(kind, values["name"], values.get("values")) if values.get("copy_of") else (code, dict(values.get("values") or {}))
    (wishes, heard), files = sounds_of(wishes, kind), {}
    if kind == "creature":
        made = {}
        with only_tried() as files:
            wears, *_ = armed(values.get("wears"), later=made, who=(new, lambda: plan.source(kind, code)))
        plan.made = made
        plan.people([(new, wishes, code if values.get("copy_of") else "", wears)], exactly=True)
        file = f"{new}.utc"
    elif kind == "item":
        row, look = plan.choice("item", code), new_look(wishes)
        dyes = {key: value for key, value in wishes.items() if key not in (look[1] if look else ()) and (colors.layers_of(key) or key.strip().capitalize() in wardrobe.HAFT or key.startswith("cbWeapon"))}
        plan.unseen = [*(key for key in wishes if key not in dyes and key != "Item Name" and key not in (look[1] if look else ())), *(one["effect"] for one in values.get("effects") or ()),
                       *(f"without {one}" for one in values.get("remove_effects") or ())]
        title = str(wishes.get("Item Name") or wardrobe.titled(new.replace("_", " ")))
        if look:
            same = [r for r in item_rows() if r["path"][-1].lower() == row["path"][-1].lower()]
            # the user's own one is asked for by its file name, with nothing but what changes: "the old frost with a red glow" is no weapon that anybody knows
            _, _, sentence = new_look(wishes, "" if not values.get("copy_of") else row["path"][-1] if len(same) == 1 else code)
            made = crafted([sentence], title if values.get("copy_of") or wishes.get("Item Name") else code, "my_things", trying=True)
            files, row = made.files, {"resref": made.things[0].code}
            new = row["resref"].lower()  # as the tool itself names it, see forge
            plan.drv.check.kept.update(made.blueprints)
            plan.notes += [as_shown(one.told) for one in made.things]
        file = f"{row['resref'].lower()}.uti"
        if dyes and (look or not values.get("copy_of") and file in plan.drv.check.files()):  # it gets its colors itself, and there is no second one
            changed, file_kind = load_gff(plan.drv.check.files()[file])
            numbers, told, _ = plan.colored(changed, dyes)
            for field, n in numbers.items():
                changed[field] = type(changed[field])(n)
            plan.kept(file, changed, file_kind)
            plan.notes.append(told)
        elif dyes:
            row = plan.dyed(row, plan.source("item", row["resref"]), dyes, title)
            plan.bring_in()
            file = f"{row['resref'].lower()}.uti"
        if values.get("pieces"):
            changed, file_kind = load_gff(plan.drv.check.files().get(file) or found_file(file, plan.haks())[0])
            plan.kept(file, modelbox.with_pieces(changed, values["pieces"]), file_kind)
    elif kind == "placeable" and heard:
        file, plan.unseen = f"{code}.utp", [key for key in wishes if key != "Name"]
    else:
        plans.has_them(kind, wishes)  # or it would stop, after the yes, all that comes behind it
        raise NothingToSee(f"A {kind} changes nothing about its look with edit_blueprint. Give what={code!r} to see it.")
    fields = stage_for(files, plan.drv.check.files()).fields(file)
    if heard:
        more, changed, told = gamesounds.given_to(kind, new, fields, heard, functools.cache(functools.partial(table_for, "my_things")), tuple(module_haks()))
        files, fields = files | more, {**fields, **changed}
        plan.notes.append(told)
    for of, asks, field in (("item", "Item Name", "LocalizedName"), ("placeable", "Name", "LocName")):  # whoever asks for it later in the same wish says that name
        fields = {**fields, field: creatures.text(wishes[asks])} if kind == of and wishes.get(asks) else fields
    return new, file, files, fields, str(wishes.get("Item Name") or wishes.get("Name") or scenes.palette_name(fields) or new)


@tool
def preview(what: str = "", name: str = "", area: str = "", tileset: str = "", size: list[int] | None = None, steps: list[dict[str, Any]] | None = None,
            things: list[dict[str, Any]] | None = None, number: int = 0, tool: str = "", values: dict[str, Any] | None = None, wait: int = 0, drop: str = ""):
    """Show in the user's browser how it looks in the game, and you one small picture. Nothing is made. The tools show what is new by themselves: go on as if it was there, a
    wish is one preview, and make_it makes it after the user's yes. For the rest:
    drop: takes steps of preview number out: "3", "2-4" or "all".
    area "NAME > DOOR" or "NAME > x, y, north" (meters): what a player sees there, "NAME > sky": looking up, "NAME > way in", "NAME > heart": the finished scene.
    what: the sentence for make_person or make_thing, with name as there; each line is one of them, side by side. Or the name of anything: creature,
    placeable, item, door, model, area, tileset, building of tileset, or what the list on the page has: "conversation Ann (mill.dlg)".
    area with steps as in shape_terrain and things as in place: a plan; a new area: also tileset and size [wide, high] in tiles. number: go on with that plan; alone: shows it again.
    tool with values: what that tool would make. wait: at most so many seconds for the user's answer.

    tool is one of new_area, furnish, make_placeable, make_item, make_armor, make_monster, change_armor, edit_blueprint,
    change_tileset or build_into. The others show it by themselves, except in fast mode. What only looks (area_map, review_area, find_blueprints, the verify tools) sees the module as it will be."""
    lines, one = [line.strip() for line in re.split(LINES, what) if line.strip()], open_wish()
    if len(lines) == 1 and (again := re.fullmatch(r"(?:show me )?preview (\d+)", lines[0], re.I)):
        lines, number = [], int(again[1])
    if name and not (lines or area or tool or number) and (steps or things or size):  # new_area takes it as name
        name, area = "", name
    more = area or tool or steps or things or tileset or size or values or name
    if number and not (drop or lines or more) and not (one and number == one.number) and (hit := shown_again(number)):
        return hit
    if lines and not more and (hit := shown_of_list(lines)):
        return hit
    if drop or one and number == one.number and not (lines or area or tool or steps or things):
        return changed_wish(number, drop)
    if one and number == one.number:
        number, area = 0, area or one.front
    with on_stage(one) if one else contextlib.nullcontext():
        scene, title, text, does = seen_so(lines, name, area, tileset, size, steps, things, number, tool, values)
    if name and area and not lines and not tool:
        text = [*text, f"The area is called {title.partition(' > ')[0]!r}, so name={name!r} was not used."]
    if one and does:  # it belongs to the wish that is open
        for step in does:
            joined(one, *step, sure=True)
        one.scenes[title], one.when = scene, time.time()
    number = one.number if one and does else recipes.next() if does else 0
    if does:
        recipes.add(number, scene, title, one.steps if one else does, scenes=one.scenes.values() if one else (), wish=calling[0], module=its_module() or "")
    hurry = bool(session and getattr(session.desktop, "fast", False))
    finished = bool(re.search(r">\s*(?:heart|way in)\b", area, re.I))  # only the agent looks once more at what it made: no page opens for that
    shot, said = page.show(scene, how="" if hurry or phone.on else "off" if finished else settings.of("preview"))
    text = [*text, *([said] if said else []), *(phone.preview(scene) if phone.on and not hurry else [])]
    if does:
        if into := goes_into(does):
            text.insert(0, f"New files, if it needs any, go into {' and '.join(f'{hak}.hak' for hak in into)}; for another give values={{\"hak\": \"NAME\"}}.")
        text.append(f"Only shown, nothing is made. " + (f"make_it({number}) makes it." if free_to_make() else f"Ask the user whether you shall make it like that. After their yes: make_it({number}, user_said=\"their words\")."))
        text += filter(None, [demands.gap(count_again(), one.front) if one and not drafts.who.get() else ""])
    if wait and not said and not phone.on:
        answer = page.answer(min(wait, 240), lambda: hold.on)
        text.append("The user has not answered on the page." if answer is None else heard().strip() or f"THE USER SAYS: {answer[0]}")
    if does:
        shown_now(number)  # from here on somebody can think about it, not since it began to be drawn
    return ["\n".join(text), *([Image(data=shot.read_bytes(), format="jpeg")] if shot else [])]


def shown_all(shown, text):
    """Scenes that are there already, for the user and for the agent. shown: their ids, the most important one last -> the answer of preview"""
    shots = [page.show(scene, how="" if phone.on else settings.of("preview")) for scene in shown[-PREVIEWS_AGAIN:]]
    said = [line for scene in shown[-PREVIEWS_AGAIN:] for line in phone.preview(scene)] if phone.on else []
    return ["\n".join([*text, *dict.fromkeys(told for _, told in shots if told), *said]), *([Image(data=shots[-1][0].read_bytes(), format="jpeg")] if shots[-1][0] else [])]


def shown_again(number):
    """An earlier preview as it was then, or None: then it has a plan at most"""
    if not (one := recipes.get(number)):
        raise ToolError(f"There is no preview {number}. " + (f"The last one is {last['number']}." if (last := recipes.get()) else "Nothing was shown yet."))
    shown = [scene for scene in dict.fromkeys([*one.get("scenes", ()), one["scene"]]) if flags.file_of(page.folder, scene).is_file()]
    if not shown:
        return None
    return shown_all(shown, [f"Preview {number}: {one['title']}, once more as it was shown then. " + ("It is made since then." if one.get("made") else f"Nothing of it is made; after the user's yes make_it({number}) makes it.")])


def shown_of_list(lines):
    """What the list on the page calls so: a conversation, a script, a sound of the module ... -> the answer of preview, or None if one of them is no name there"""
    if not any(map(hand.meant, lines)):
        return None
    hand.now(session, module_haks, open_wish())
    keys = []
    for line in lines:
        if not (hits := hand.named(line)):
            if re.fullmatch(r"[\w-]+\.\w{3}", line):
                raise ToolError(f"The module has no {line}. Nothing was made. Something of the game has its name without an ending here, and inspect_module tells what the module has.")
            return None
        if len(hits) > 1:
            raise ToolError(f"{line!r} can be: {', '.join(hits[:6])}. Say which one. Nothing was made.")
        keys += hits
    try:
        shown = [hand.scene_of(key) for key in keys]
    except (ValueError, KeyError, IndexError, OSError) as err:
        raise ToolError(f"That can't be shown: {err}. Nothing was made.") from None
    return shown_all(shown, [f"{', '.join(hand.rows[key][1].title for key in keys)}: is there already, nothing was made."])


def changed_wish(number, drop):
    """What is only shown so far without some of its steps, or once more as it is -> the answer of preview"""
    global wish
    if not (one := open_wish()) or number not in (0, one.number):
        raise ToolError(f"Preview {number or ''} has no steps to take out: it isn't open any more. Nothing of it is made without make_it.".replace("  ", " "))
    if not (steps := one.without(drop) if drop else one.steps):
        wish = None
        return f"Preview {one.number} is gone. Nothing of it was made."
    wish = rehearsal.Rehearsal(one.number, one.module)
    done, wish.when = replayed(wish, steps), time.time()
    if not wish.steps:  # the village was taken out, and all the rest stood in it
        number, wish = wish.number, None
        return "\n".join([f"Preview {number} is gone, for nothing of the rest can stand without what was taken out. Nothing of it was made.", *done[1]])
    return shown_so_far(wish, *done, whole=True, by=steps[0][0] if len(steps) == 1 else "")


def seen_so(lines, name, area, tileset, size, steps, things, number, tool, values):
    """What preview was asked to show -> (its scene, its title, [what to say], [what makes it: [tool, what it is called with]])"""
    if tool == "new_area":
        return seen_area("", "", None, None, None, begun=called_so(tool, values or {}))
    if tool == "furnish":
        fitted = called_so(tool, values or {})
        return seen_area(fitted["area"], "", None, None, None, number, fitted=fitted)
    if steps or things or size or number or area and not lines and not tool:
        return seen_area(area, tileset, size, steps, things, number)
    if tool:
        return *seen_tool(tool, values or {}), [[tool, values or {}]]
    if not lines and not tileset:
        raise ToolError("Say what: a sentence, or the name of something there is")
    return seen_words(lines, name, tileset, values or {})


def seen_words(lines, name, tileset, more):
    """What there is of these names, or what would be made from these sentences -> (the scene, its title, [what to say], [what makes it])"""
    haks, on, own = module_haks(), stage_for(), own_files()
    if not tileset:
        name, lines = called_in(lines, name, own)
    if tileset or not lines or len(lines) == 1 and not name:
        one = lines[0] if lines else tileset
        plan = plans.Plan(own, haks)
        titles = {code: plan.shown(code) for code in plan.drv.areas()} if lines and not tileset else {}
        if whereto.area_called(one.partition(" > ")[0], titles) if whereto.is_title(one.partition(" > ")[0]) else one.lower() in (*titles, *map(str.lower, titles.values())):
            return seen_area(one, "", None, None, None)
        found = tileset_by(tileset) if tileset else tileset_named(one) if re.fullmatch(r"[a-z]\w{2,15}", one.lower()) and one.lower() in tilebook.every(haks) else next(
            (tileset_named(file) for file in tilebook.every(haks) if tilebook.title(file, haks).lower() == one.lower()), None) if len(one) > 3 else None
        if found:
            hits = [(line, tilebook.find(found, line)) for line in lines] if tileset else []
            if missed := [line for line, hit in hits if not hit]:
                raise ToolError(f"{found.title} has nothing called {', '.join(map(repr, missed))}. describe_tileset lists what it has.")
            entries = list({entry["group"]: entry for _, hit in hits for entry in hit}.values()) or tryout.some(found)
            return on.buildings(found.file, found.title, found, entries[:tryout.SHOWN], state="game"), found.title, [
                f"{len(entries)} of the {len(found.entries)} buildings and features of {found.title} ({found.file})." if len(entries) > 1 else tilebook.shown(entries[0])], []
    pieces, folk, text, does, sentences, hak = [], [], [], [], [], more.pop("hak", "my_things")
    for line in lines:
        if name or not (known := there_already(line, on)):
            sentences.append(line)
            continue
        ending, code, title = known
        new = [on.any(code)] if ending == "mdl" else tryout.pieces(on, ending, on.fields(f"{code}.{ending}"), title)
        (folk if ending == "utc" else pieces).extend(new)
        text.append(f"{title or code} ({code}) is there already: " + ", ".join(f"{fact[0].lower()} {fact[1]}" for fact in new[0].facts[:4]) + ".")
    somebody = are_people(own, tuple(haks)) if sentences else None
    if sentences and not pieces and not folk and not more and (one := next((one for one in shelf.shown() if one.means and all(one.means(line, haks) for line in sentences)), None)):
        return *one.sees(**(values := {"what": "\n".join(sentences), "name": name, "hak": hak})), [[one.do.__name__, values]]
    changed = bool(name and name.lower() in {str(v) for e in creatures.of_module(own).values() for v in plans.names_of(e)})  # what is said is about somebody who is there
    who, things = [line for line in sentences if changed or somebody(line)], [line for line in sentences if not changed and not somebody(line)]
    if len(lines) == 1 and not changed and not name and whereto.is_title(one := lines[0].partition(" > ")[0]) and (things or who and one.startswith("The ")):  # "The Salt Lantern" was a lantern, and the yes made it
        raise ToolError(whereto.no_area(one, titles) + f". Nothing and nobody else is called so. If a new thing or somebody new is meant, say what it is: what=\"a ...\", name={one!r}. Nothing was shown")
    if who:
        others, said = seen_people("\n".join(who), name, hak)
        folk, text = folk + others, text + said
        does.append(["make_person", {"who": "\n".join(who), "name": name, "hak": hak}])
    if things:
        others, said = seen_things(things, name, hak, **more)
        pieces, text = pieces + others, text + said
        does.append(["make_thing", {"what": "\n".join(things), "name": name, "hak": hak, **more}])
    pieces = folk + pieces
    title, names = tryout.titled([p.thing["name"] for p in pieces], len(folk))
    text += dict.fromkeys(note for piece in pieces for note in piece.notes)
    more = {"state": "preview", "said": names if len(folk) > 1 else "; ".join(sentences), "number": recipes.next()} if does else {"state": "game"}
    return on.together(title or "preview", title, pieces, **more), f"{title}: {names}" if len(folk) > 1 else title, text, does


def somebody_waits():
    """Whether the user said something that nobody has heard yet"""
    return bool(on_the_page) or any(map(inbox.waiting, boxes()))


def of_others(steps):
    """Whether these take over the work of somebody else, and the user hasn't said yes to that source yet: that is a question of rights, so also who wants no previews is asked"""
    return any(name == "store" and given.get("do") == "take" and not a_set(given.get("what", "")) and storage.rights_of(str(given.get("what", ""))).asks for name, given in steps)


shown_at = {}  # {number of a preview: held.Hurry since the user can see it}


def shown_now(number):
    """From now on somebody can look at it, and think about it"""
    shown_at.setdefault(number, held.Hurry("yes")).heard()


def needs_yes(steps):
    """Whether these may only be made after the user said yes"""
    return not free_to_make() or of_others(steps)


def free_to_make():
    """Whether a preview needs no yes: in fast mode, and if the user wants no page. If only their own click counts, never"""
    return bool(themselves) or (bool(fast_until) or settings.of("preview") == "off") and not held.only_click()


# ---- nothing new without a look, see rehearsal.py ---------------------------
NEW = {"new_area", "furnish", "shape_terrain", "place", "make_person", "make_thing", "make_placeable", "make_item", "make_armor", "change_armor", "edit_blueprint"}  # and what libraries can show
ALONG = {"set_properties", "write_conversation", "link_areas"}  # nobody has to see these first: they only join a wish that they are about
THERE = {"area_map", "where_fits", "review_area", "inspect_module", "read_fields", "find_blueprints", "list_door_slots", "inspect_monsters", "verify_object", "verify_creature", "verify_transitions",
         "verify_terrain", "verify_field", "verify_loot"}  # they see what is only shown so far, too
LOOKS = THERE | {"guide", "color_chart", "list_tilesets", "describe_tileset", "describe_tiles", "original_areas", "look_up", "look_in_hak", "read_2da", "study_2da", "armor_pieces",
                 "study_movements", "look_at_tags"}  # they change nothing and need no window. Libraries say it of theirs: looks=True
wish = None         # the rehearsal.Rehearsal of what the user has not said yes to yet
agreed_until = 0.0  # so long their yes counts for what else belongs to it
stopped = 0         # the number of a wish that stopped halfway: the user said yes to the rest of it, so that may be done in any way
being_made = None   # (its steps, the files of the module before its first one) of the wish that is made just now
at_first = {}       # {the number of a preview that isn't made whole yet: those files}. After a stop it goes on in the middle, and what the first steps made was not there before


def hurried():
    """Fast mode: the user wants it done, and nobody looks at anything in between. Then nothing is drawn, played or looked at twice that only shows how far it is"""
    return bool(fast_until)


def nobody_looks():
    """Whether the picture of a new thing would be drawn for nobody: in fast mode, and for whoever makes it with their own hand in our window, where it stands in the area right away. It takes a third of a second"""
    return bool(themselves) or hurried()


def in_one_go():
    """Whether all that a call brings comes into the module together: in fast mode, and always where no window would show how one thing comes after the other"""
    return hurried() or bool((editor := windowless()) and editor.in_one_go)


def looks_first():
    """Whether something new is shown before it is made, and made only after a yes. Not in fast mode, and not for who wants no previews"""
    return not free_to_make()


def seen_first():
    """Whether the user sees what is done now before it is made, or has seen it already. False if they want no previews: then nothing of their own work is changed without their word"""
    return calm


def its_module():
    """The module that is open, or None"""
    module = session.module if session else None
    return module if isinstance(module, Path) and module.exists() else None  # what goes into a hak is tried on a stage without any


def open_wish():
    """What is only shown so far, or None"""
    return wish if wish and wish.module == its_module() else None


def this_wish():
    """The wish that is shown or made just now -> (its steps [[tool, what it is called with]], {file: bytes} of the module as it was before it): so a library knows who came with it, and who stood there before.
    Without one: no steps, and the files as they are"""
    return being_made or ((session.steps, session.check.own) if isinstance(session, rehearsal.OnStage) else ([], own_files()))


ledger = demands.Ledger()
told_once = "", 0  # the user's words as an agent gave them to review_area, and the number of the preview that was open then


def count_again():
    """What the user asked for is compared with what is made and shown by now, if their client tells their words, or an agent told them while this preview was open -> [Demand]"""
    one = open_wish()
    words = calling[0] or (told_once[0] if one and one.number == told_once[1] else "")
    if not words or isinstance(session, rehearsal.OnStage):
        return []
    with contextlib.suppress(OSError, ValueError):  # a file that somebody else holds just now makes no step wrong that worked
        files, shown = own_files(), {**one.changes, **{name: data for name, data in one.files.items() if name.endswith(".2da")}} if one else {}
        return ledger.now(words, its_module(), {**files, **shown}, files)
    return []


@contextlib.contextmanager
def on_stage(one):
    """Meanwhile all tools find the module as this wish leaves it, and what they make stays in there -> the rehearsal.OnStage"""
    global session, dry, calm
    before, last, free = (session, dry, calm), [*LAST], windowless()
    session, calm = rehearsal.OnStage(one, own_files(), module_haks(), tileset_named, DATA, session.memory if session else skills.Memory(DATA), dict(session.rooms) if session else {}), True  # what goes into a hak needs no open module
    dry, recipes.now, LAST[:], session.unmoved = session.files, one.number, one.last or last, () if free else session.unmoved
    terrain.over = owntext.over = dry
    try:
        yield session
    finally:
        (session, dry, calm), terrain.over, owntext.over, recipes.now, LAST[:] = before, {}, {}, 0, last


def acted(name, values):
    """Does on the stage what a tool is called with -> [what it says]"""
    if name == "run_skill":
        return script_on_stage(**values)
    values = called_so(name, {key: area_file(value) if key in ("area", "to_area") else copying.deepcopy(value) for key, value in values.items()})
    own = library_tool(name)
    with footprint.by(shelf.of(own.do) if own else None):
        if name in ("edit_blueprint", "change_armor"):
            old = {**session.check.kept}
            try:
                code, file, files, fields, title = changed_look(name, values, session.plan)
            except NothingToSee as err:  # only its window in the toolset can do that: at once, or after the yes if it belongs to what is only shown so far
                raise rehearsal.Later(str(err)) from err
            session.added(files)
            if file != f"{code}{file[-4:]}" and file not in old:  # it only lent its colors
                session.check.kept.pop(file, None)
            session.plan.kept(f"{code}{file[-4:]}", gff.Struct(plans.NOBODY, **{**fields, "TemplateResRef": gff.ResRef(code)}), FileMagic(f"{file[-3:].upper()} ".encode()))
            had, notes = old.get(f"{code}{file[-4:]}"), [*session.plan.notes]
            kind = next((kind for kind, ending in ENDINGS.items() if ending == file[-3:]), "")
            said = [f"{title} ({code}).", *notes, *(jobs().renew({code: load_gff(had)[0]}, kind) if had and not values.get("copy_of") else ())]  # those who stand there change with it
            if unseen := getattr(session.plan, "unseen", ()):  # the stage doesn't have it, so this step is done by itself, with all that was said
                session.alone = True
                said.append(f"No picture shows this, it is set after the yes: {', '.join(unseen)}.")
            return [*said, *outdone(f"{code}{file[-4:]}")]
        if name in FOR_HAK or own and own.in_hak:
            with only_tried() as files:
                said = (own.do if own else globals()[name])(**values)
            prints = {file: data for file, data in files.items() if file[-4:] in (".utp", ".uti", ".utc")}
            said = [*([said] if isinstance(said, str) else said), *session.added({file: data for file, data in files.items() if file not in prints}, prints)]
        else:
            said = (own.do if own else globals()[name])(**values)
    return [one for one in ([said] if isinstance(said, str) else said) if isinstance(one, str)]


def library_tool(name):
    """The shelf.Tool of this name, or None"""
    return next((one for library in shelf.SHELF.values() for one in library.tools if one.do.__name__ == name), None)


def joined(one, name, given, sure=False, changes=False):
    """Plays one more step of a wish -> (rehearsal.News, [what is said about it], the files before it), or None: nobody has to see it, and it isn't about what is only shown so far. sure: it is one
    of its steps in any case. changes: only if it changes anything, else the first of the three is None"""
    with on_stage(one) as stage:
        before, had, unseen, said = {**stage.check.kept}, {**stage.files}, False, []
        like = str(given.get("copy_of") or "").lower()
        try:
            said = acted(name, given)
        except Exception as err:
            fault = not isinstance(err, (ToolError, ValueError, RuntimeError)) and not rehearsal.later_in(err)
            unseen = fault or bool(rehearsal.later_in(err))  # this can't be shown, but the toolset may well do it
            if not unseen or fault and rehearsal.strict:
                raise
            said = [f"It can't be shown because of a fault in this tool itself, {type(err).__name__}: {brief_of(err)}. Tell the user, it is worth an issue. After the yes it is tried in the toolset."] if fault else []
        after = stage.check.kept
        with footprint.by_the_last():  # which library made it: after the yes all of it comes in at once
            after |= footprint.marked({file: data for file, data in after.items() if before.get(file) != data}, again=True)
        new = rehearsal.news(before, after, area_file(given.get("name") if name == "new_area" else given.get("area")) or "", next((f for f in before if like and f[:-4] == like and f[-4:] in rehearsal.SEEN), ""))
        for_hak = {file for file, data in stage.files.items() if had.get(file) != data}
        new = rehearsal.with_models(new, for_hak, stage.belong, {file: after[file] for file in one.changes if file in after})
        about = bool(one.steps) and (one.about(given, before, after) or (unseen or stage.alone) and one.makes(given.get("name")))  # magic has no look, but it is for the sword of this wish
        alone = not (sure or about) and (name in ALONG or not new and not for_hak)
        if (sure or alone) and name == "write_conversation" and (who := given.get("speaker")) and not any(jobs().speaks(who)):  # somebody of this wish is meant, under a name that nobody has or whose step is gone
            raise ValueError(f"Nobody is called {who!r}, neither in the module nor in what is only shown so far. {jobs().who_is_there()}. Nothing was made.")
        if alone:
            return None
        lines = [line for part in said for line in part.split("\n") if line.strip()]
        shown = [line for part in said for line in rehearsal.as_shown(part).split("\n") if line.strip()]
        theirs = [line for line in others_there(name, before, after) if line.removeprefix(rehearsal.HEED) not in one.heed]
        lines, shown = [*lines, *theirs], [*shown, *theirs]
        if changes and not unseen and not for_hak and not stage.pages and not any(before.get(file) != after.get(file) for file in before.keys() | after.keys() if not file.endswith(".itp")):  # the lists of the palettes follow by themselves
            return None, shown, before
        one.keeps([name, given], before, stage, [*LAST], unseen, lines)
        one.behind[len(one.steps)] = behind(name, given)
        one.calls += [as_call(name, given, before, after, "\n".join(map(str, said)))] if may_be_step(name) and not only_asked(name, given, before, after) else []
        return new, shown, before


def others_there(name, before, after):
    """What libraries know of the areas that a step changed, such as who else works there -> lines for the user, see rehearsal.HEED. before, after: the files of the module"""
    if not shelf.TAKEN or not (areas := {file[:-4] for file, data in after.items() if file[-4:] in (".are", ".git") and before.get(file) != data}):
        return []
    areas, out = {area: parcel.title(after[f"{area}.are"]) for area in areas if f"{area}.are" in after}, []
    for taken in shelf.TAKEN:
        with contextlib.suppress(Exception):  # the step itself is all right, whatever becomes of that
            out += taken(areas, name)
    return [f"{rehearsal.HEED}{line}" for line in dict.fromkeys(out)]


def replayed(one, steps, tell=0):
    """The steps of another wish once more, into this one -> as joined, for all of them. What can't be done any more is left out and told. tell: the number of the one that is another now"""
    looks, areas, said, first, some = [], [], [], None, (0, False)
    for n, (name, given) in enumerate(steps, 1):
        try:
            new, words, before = joined(one, name, given, sure=True)
        except (ToolError, ValueError, RuntimeError) as err:
            if n == tell:
                raise
            said.append(f"LEFT OUT, it doesn't work any more: {rehearsal.in_short(name, given)}. {brief_of(err)}")
            continue
        said += words if n == tell else []
        first, looks, areas, some = first or before, [*looks, *new.looks], [*areas, *new.areas], (some[0] + new.placed, some[1] or new.ground)
    return rehearsal.News(tuple(dict.fromkeys(areas)), tuple(dict.fromkeys(looks)), *some), said, first or {}


def only_looks(name, given, own):
    """Whether this call only tells something about the module. own: the shelf.Tool, if it is one of a library"""
    return name in THERE or bool(given.get("plan_only") or own and callable(own.looks) and own.looks(given))


def first_in_any_case(name, given, own):
    """Whether this is shown first however little there is to see: it takes from the work of others, or goes through what the user has made"""
    return name == "store" and given.get("do") == "take" or name == "install_custom_content" and bool(given.get("into_module")) or bool(own and callable(own.looks) and (looks := own.looks(given)) is not None and not looks)


def only_for_hak(name, given, own):
    """Whether what this makes goes into a hak and nowhere else, so that it can be shown and made while no module is open"""
    return name in FOR_HAK or bool(own and own.in_hak) or name == "make_thing" and all(given.get(key) in (None, "") for key in ("area", "x", "y", "next_to"))


def comes_along(one, name, given):
    """Whether this only adds haks that come into the module with this wish anyway"""
    return name == "add_haks" and bool(one.steps) and {str(hak).lower().removesuffix(".hak") for hak in given.get("haks") or ()} <= one.its_haks()


def shown_first(name, given, do):
    """Something new is played through and shown, but not made yet -> the answer. None: it is made at once, for nobody has to see it first, the user has said yes, or they want no previews.
    One yes counts for a whole wish: what comes after its first step joins it, and tools that only look see it as if it was there. do: does it in earnest"""
    global wish, agreed_until
    if isinstance(session, rehearsal.OnStage) or not looks_first() and not (name == "store" and its_module() and of_others([[name, given]])):
        return None
    one, own, in_words = open_wish(), library_tool(name), os.environ.get("AURORA_HAND") == "1"
    if in_words and not given.get("name"):  # what somebody says in the window of our own toolset is a wish of its own each time, except a change to the one they see. Nobody is there who would know what belongs together
        one = None
    if one and only_looks(name, given, own):
        with on_stage(one):
            answer = do()
        note = f"(As preview {one.number} shows it. Nothing of that is made yet.)\n"
        return [note + answer[0], *answer[1:]] if isinstance(answer, list) else note + answer
    if one and comes_along(one, name, given):
        return f"Nothing to do: make_it({one.number}) brings that hak into the module by itself, after the user's yes."
    always = first_in_any_case(name, given, own) or bool(place_first(name, given)) or held.only_click() and may_be_step(name)
    if only_looks(name, given, own) or not (always or name in NEW or own and own.sees or one and (name in ALONG or own and own.tags)):
        return None
    if not (its_module() or only_for_hak(name, given, own)):
        return None  # the tool itself says which module to open
    given = as_step(given)
    if time.time() < agreed_until and not one and not in_words:
        agreed_until = time.time() + rehearsal.PAUSE
        if any(rehearsal.same(step, name, given) for step in left_over()):
            return None
        if not always and (not (tried := joined(rehearsal.Rehearsal(0, its_module(), session.front_area() or "" if session else ""), name, given)) or not tried[0].unknown):
            return None  # it repairs what they said yes to. What nobody has seen yet is another wish
    late = len(one.steps) if one and time.time() - one.when > 90 else 0
    begun = one or begun_with(given) or rehearsal.Rehearsal(recipes.next(), its_module(), session.front_area() or "" if session else "")
    if not (more := handed_on(begun, name, given, always) if hands_on(name, given) else joins(begun, name, given, always, always)):
        return None
    one, done, anew = more
    if done[0] is None:
        return "\n".join(done[1])
    wish, one.when = one, time.time()
    return shown_so_far(one, *done, late, anew, name)


def as_step(given):
    """What a tool was called with, as a step of a wish keeps it"""
    return json.loads(json.dumps({key: value for key, value in given.items() if value not in (None, "", [], {})}, default=str))


def newly_said(words, before):
    """What a step says that was played once more, in short: only what it didn't say the time before. Its first words are the same then, and who reads it wants to know what became of what is new"""
    said = " ".join(line for line in words if line not in before)
    return f"{said[:1200]} ..." if len(said) > 1200 else said or "as before"


def joins(one, name, given, sure=False, changes=False):
    """One more step of a wish -> (the Rehearsal with it, what joined says to it, whether all of it was played anew), or None: nobody has to see it. sure, changes: see joined"""
    again, own = one.has_area(given["name"]) if name == "new_area" else 0, library_tool(name)
    if own and own.instead:
        code = own.instead if callable(own.instead) else lambda had: rehearsal.code_of(area_file(had.get("area") or ""))
        again = next((n for n, (tool, had) in enumerate(one.steps, 1) if tool == name and code(had) == code(given)), 0)
    if name not in ("shape_terrain", "store") and [name, given] in one.steps:  # small models call it once more to be sure, and then eight sailors sit there instead of four. A hill may well be raised twice, and the store knows by itself what is there
        again = one.steps.index([name, given]) + 1
        if one.behind.get(again) in (None, behind(name, given)):
            raise ToolError(f"That is step {again} of preview {one.number} already, so nothing was added. Go on with the next part. If one more of the same is wanted, say so in other words: how many, or where.")
    if again and own and own.instead:  # it comes last, so it goes by all that is there now
        given = as_step(own.onward({**one.steps[again - 1][1]}, given)) if own.onward else given
        if again == len(one.steps) and one.earlier:
            anew = one.earlier.twin()
        else:
            replayed(anew := rehearsal.Rehearsal(one.number, one.module), [step for n, step in enumerate(one.steps, 1) if n != again])
        return anew, joined(anew, name, given, sure=True), True
    if again:  # it is wanted otherwise: what came after it is done once more
        steps, anew = [step if n != again else [name, given] for n, step in enumerate(one.steps, 1)], rehearsal.Rehearsal(one.number, one.module)
        return anew, replayed(anew, steps, again), True
    if place := place_first(name, given, one):
        begun = one.twin()  # if it can't be done there, this wish stays as it was
        try:
            ground, told, before = joined(begun, "new_area", place, sure=True)
        except (ToolError, ValueError, RuntimeError):  # the words don't say what kind of place it is: then the tool asks, as ever
            pass
        else:
            new, said, _ = joined(begun, name, given, sure=True)
            return begun, (new._replace(areas=(*dict.fromkeys((*ground.areas, *new.areas)),), placed=ground.placed + new.placed, ground=True, unknown=True),
                           [f"{place['name']} was not there, so the engine made it first.", *told, *said], before), True
    if library_tool(name) is None and (later := goes_by(one, name, given)):
        with contextlib.suppress(ToolError, ValueError, RuntimeError):  # it needs what the library made: then it stays behind it
            steps, anew = [step for n, step in enumerate(one.steps) if n not in later], rehearsal.Rehearsal(one.number, one.module)
            new, said, before = replayed(anew, [*steps, [name, given], *(one.steps[n] for n in later)], len(steps) + 1)
            if len(anew.steps) == len(one.steps) + 1:
                again = "; ".join(f"{rehearsal.in_short(*anew.steps[n])}: {newly_said(anew.words[n], one.words[had])}" for n, had in enumerate(later, len(steps) + 1))
                return anew, (new, [*said, f"Then done once more, for it goes by what stands there. {again}"], before), True
    done = joined(one, name, given, sure, changes)
    return (one, done, False) if done else None


def area_names():
    """{file name: the name people see} of all areas"""
    return {area: colortext.plain(str(session.check.fields(f"{area}.are", "Name"))) for area in session.areas()}


def place_first(tool_, given, one=None):
    """What new_area needs for the area that a tool is called with, if it isn't there. None: it is there, or perhaps another one is meant whose name is nearly the same. one: the wish that is open"""
    own = library_tool(tool_)
    name = str(given.get("area") or "").strip() if (own or tool_ in ("place", "furnish", "make_person", "make_thing")) and not only_looks(tool_, given, own) else ""
    if not name or not its_module() or not re.fullmatch(r"[^\W_][\w' -]{2,40}", name):
        return None
    with on_stage(one) if one else contextlib.nullcontext():
        there = area_names()
    words = lambda text: {word for word in re.findall(r"[^\W_]{3,}", text.lower()) if word != "the"}
    near = lambda text: words(text) and (words(name) <= words(text) or words(text) <= words(name)) or difflib.SequenceMatcher(None, name.lower(), text.lower()).ratio() > 0.7
    if whereto.area_called(name, there) or any(near(text) for pair in there.items() for text in pair):
        return None
    return {"name": name if name != name.lower() else name.title()}


def first(name, /, **values):
    """For libraries: the engine does this within the same call, before they go on -> what it says. Only shown as long as their own step is, and made with it after the yes. So does a tool of another library that they name in needs"""
    own = library_tool(name)
    with footprint.by(shelf.of(own.do) if own else None):
        answer = (own.do if own else globals()[name])(**called_so(name, values))
    return "\n".join(one for one in answer if isinstance(one, str)) if isinstance(answer, (list, tuple)) else str(answer)


def then(name, /, **values):
    """For libraries: the next call in the same trip, as if the agent had made it itself, so it is shown first and asks for permission as ever -> what it says. ValueError: why it could not be done"""
    try:
        return "\n".join(one for part in tools_done([[name, values]])[1] for one in part if isinstance(one, str))
    except ToolError as err:  # what the library has done until then is told all the same
        raise ValueError(f"{err}") from err


HANDS_ON = {"new_area", "place", "furnish", "shape_terrain", "make_person"}  # tools of the engine that get whole sentences, so other things may be in them, too


def hands_on(name, given):
    """Whether a part of these words may be the work of a library. Of all settings only the mood of an area is a sentence"""
    return name in HANDS_ON or name == "set_properties" and bool(mood_in(given))


def mood_in(given):
    """How set_properties was given the mood of an area: "Mood", or None"""
    return next((key for key, value in (given.get("values") or {}).items() if value and str(key).strip().lower() == "mood"), None)


QUOTED = r"(?:'[^']*'|\"[^\"]*\")"
LOST = re.compile(rf"Not understood: (?P<rooms>.*?)(?:\. (?P<hint>find_blueprints looks.*))?$|(?P<gap> ?)Not used: (?P<person>{QUOTED}(?:, {QUOTED})*)\.", re.M)


def lost_in(text):
    """The words that a tool says it made nothing of -> ([those about a place], [those about somebody])"""
    hits = [*LOST.finditer(text)]
    return [piece for hit in hits if hit["rooms"] for piece in hit["rooms"].split("; ")], [one[1:-1] for hit in hits if hit["person"] for one in re.findall(QUOTED, hit["person"])]


def told_without(text, words):
    """The same without these words, for something was made of them after all, or it is said in another line"""
    def rest(hit):
        if hit["person"]:
            left = [one for one in re.findall(QUOTED, hit["person"]) if one[1:-1] not in words]
            return f"{hit['gap']}Not used: {', '.join(left)}." if left else ""
        left = [one for one in hit["rooms"].split("; ") if one not in words]
        return ". ".join([*(["Not understood: " + "; ".join(left)] if left else []), *([hit["hint"]] if hit["hint"] else [])])
    return LOST.sub(rest, text)


def belongs(name, given, spot=None):
    """Where the words belong that this call of a tool of the engine could not use. spot: more than the area is known"""
    area = given.get("name") if name == "new_area" else re.sub(r"^area ", "", str(given["what"]).strip()) if name == "set_properties" else given.get("area") or ""
    where = shelf.Where({"area": area, **(spot or {})})
    where.tool, where.room = name, roomsense.as_place(given.get("where")) if name == "furnish" else ""
    return where


def without_theirs(given, said):
    """Things that place found nowhere because they are the work of a library: "loot for level 5" -> (what is left to be placed or None, [(words, where)])"""
    things = given.get("things")
    if not isinstance(things, list) or not all(isinstance(one, dict) and isinstance(one.get("what"), str) for one in things):
        return given, []
    lost = [one for one in things if repr(one["what"]) in said]
    theirs = [(one, spot) for one in lost if shelf.shared_out([(one["what"], spot := belongs("place", given, {key: one[key] for key in ("x", "y", "next_to") if one.get(key) not in (None, "")}))])[0]]
    left = [one for one in things if not any(one is other for other, _ in theirs)]
    return ({**given, "things": left} if left else None), [(one["what"], spot) for one, spot in theirs]


def without_their_mood(name, given):
    """Takes out of the words for the mood of a place what is the work of a library, such as "organ music of its own": the engine would pass over it without a word, or say that no mood is known if there is
    nothing else -> (what its tool is called with, or None if nothing is left for it, [(words, where)])"""
    where, lost = belongs(name, given), []
    theirs = lambda words: bool(shelf.shared_out([(words, where)])[0])

    def ours(words):
        kept, before = [], len(lost)
        for piece in filter(None, map(str.strip, re.split(r"[,;\n]", str(words)))):
            if theirs(piece):  # "candle light and sad harp music" is for both, "played by a fiddle and a drum" is not
                cut = next((hit for hit in re.finditer(r"\s+(?:and|with)\s+", piece) if theirs(piece[hit.end():]) and not theirs(front := piece[:hit.start()]) and moods.known(front)), None)
                lost.append((piece[cut.end():] if cut else piece, where))
                piece = piece[:cut.start()] if cut else ""
            kept += [piece] * bool(piece)
        if len(lost) > before:
            where.beside = words = ", ".join(kept)
        return words
    if name == "new_area" and given.get("mood"):
        rest = ours(given["mood"])
        return {key: value for key, value in given.items() if key != "mood"} | ({"mood": rest} if rest else {}), lost
    if name == "set_properties" and (key := mood_in(given)):
        rest = ours(given["values"][key])
        values = {one: value for one, value in given["values"].items() if one != key} | ({key: rest} if rest else {})
        return {**given, "values": values} if values else None, lost
    if name == "shape_terrain" and isinstance(given.get("steps"), list):
        steps = [{**step, "what": ours(step["what"])} if isinstance(step, dict) and step.get("do") == "mood" and step.get("what") else step for step in given["steps"]]
        if lost:
            steps = [step for step in steps if step.get("what") != "" or step.get("do") != "mood"]
            return {**given, "steps": steps} if steps else None, lost
    return given, lost


SENTENCES = {"new_area": "rooms", "furnish": "what", "make_person": "who"}  # where these tools get a whole sentence. place has one for each thing, shape_terrain in its steps for rooms


def without_whole(name, given):
    """Takes out what is the work of one library from beginning to end, as the count of a wish hears it: of "a mine with three chambers, four goblins ambush the party in the last one" the engine would make goblins
    who stand there -> (what its tool is called with, or None if nothing is left for it, [(words, where)])"""
    lost = []

    def ours(text, **spot):
        theirs, whole = [], []
        for one in sorted(demands.apart(text)[0], key=lambda one: one.start):
            if whole and one.how.startswith("make_thing(") and whole[-1].how == one.how and one.start - whole[-1].end < 5:  # "a pearl on a pedestal" is one thing, and was two
                whole[-1] = whole[-1]._replace(words=text[whole[-1].start:max(one.end, whole[-1].end)])
            else:
                whole.append(one)
        for one in whole:
            where = belongs(name, given, {key: value for key, value in spot.items() if value not in (None, "")})
            where.update(area=where["area"] or session and session.front_area() or "")
            where.alone, where.before, where.spoken = True, text[:one.start], roomsense.spoken_last(text[:one.start]) if name == "new_area" else ""
            mine, open_ = shelf.shared_out([(one.words, where)])
            if one.many and not one.about and not one.how.startswith("furnish(") and (any(library in map(shelf.of, demands.WHOLE) for library, *_ in mine) or any(len(calls) > 1 for _, calls in open_)):  # "no ambush" and what somebody does stay with the rest. What two libraries claim is told, for the engine can't do it either
                theirs.append(one)
                lost.append((one.words, where))
        return demands.without(text, theirs) if theirs else text
    key = {"place": "things", "shape_terrain": "steps"}.get(name) or SENTENCES.get(name)
    if isinstance(rows := given.get(key), list):
        rows = [{**one, "what": ours(one["what"], **{key: one.get(key) for key in ("x", "y", "next_to")})} if isinstance(one, dict) and isinstance(one.get("what"), str) and (name == "place" or one.get("do") == "rooms") else one for one in rows]
        rows = [one for one in rows if not isinstance(one, dict) or one.get("what") != ""]
        return ({**given, key: rows} if rows else None) if lost else given, lost
    if isinstance(rows, str):
        rest = ours(rows, **{key: given.get(key) for key in ("x", "y", "next_to")})
        if lost:
            return {one: value for one, value in given.items() if one != key} | ({key: rest} if rest else {}) if rest or name == "new_area" else None, lost
    return given, lost


def for_the_engine(name, given):
    """What a tool of the engine is called with once the libraries have what is theirs alone -> (that, or None if nothing is left for it, [(words, where)])"""
    left, lost = without_their_mood(name, given)
    left, more = without_whole(name, left) if left else (None, [])
    return left, lost + more


def not_made(err, lost):
    """The same error with what was to come after it: whoever mends the rest and calls again knows then that this is still to be done"""
    return type(err)(f"{err}\nSo this was not made either: {', '.join(repr(words) for words, _ in lost)}.") if lost else err


def handed(text, lost, where, play):
    """Gives words that were left over to the libraries whose work they are. text: what the tool of the engine said. lost: [(words, where)] that it doesn't name. where: its area. play(tool, what it is called
    with) -> its lines -> ([what to say], whether a library made something of them)"""
    rooms, people = lost_in(text)
    if not (lost := [*lost, *((words, where) for words in (*rooms, *people))]):
        return None
    mine, others = shelf.shared_out(lost)
    said, nobody, took = [], [], []
    for library, tool, given, words in mine:
        name, quoted = tool.do.__name__, ", ".join(map(repr, words))
        try:
            said += [f"Library {library.name} took {quoted}, with {name}:", *play(name, given)]
            took += words
        except (ToolError, ValueError, RuntimeError) as err:
            said.append(f"LEFT OVER: {quoted}. {ownscripts.in_words(name, given)} would do it, but: {brief_of(err)}")
    for words, calls in others:
        if len(calls) > 1:
            said.append(f"LEFT OVER: {words!r}. Several tools could take it, so none did. Ask the user which is meant: {' or '.join(calls)}")
        elif calls:
            said.append(f"LEFT OVER: {words!r}. This call may do it: {calls[0]}")
        elif words not in people:  # those stand where the person is told
            nobody.append(words)
    somebody = are_people(own_files(), tuple(module_haks())) if nobody and session and where.get("area") else lambda words: False
    said += [f"LEFT OVER: {words!r}. {ownscripts.in_words('make_person', {'who': words, 'area': where['area']})} makes them" for words in nobody if somebody(words)]
    nobody = [words for words in nobody if not somebody(words)]
    said += [f"LEFT OVER: {', '.join(map(repr, nobody))}. No tool knows these words: say them another way, or tell the user. guide('who') names who does what"] if nobody else []
    kept = [words for words, calls in others if not calls and words in people]
    return [*filter(None, told_without(text, {words for words, _ in lost} - {*kept}).split("\n")), *said], bool(took)


def handed_on(one, name, given, sure):
    """joins for a tool of the engine, and what it could not use then becomes a step of the library that claims it"""
    begun, first_, fault = one.twin(), None, None
    left, lost = for_the_engine(name, given)
    nothing = begun, (rehearsal.News((), (), 0, False), [], {}), False
    try:
        first_ = joins(one, name, left, sure, sure) if left else nothing
        said = "\n".join(first_[1][1]) if first_ else ""
    except (ToolError, ValueError) as err:
        said, fault = str(err), err
    if name == "place" and ("NOT PLACED" in said or "Nothing was placed" in said):
        left, more = without_theirs(left, said)
        if more:
            lost += more
            first_ = joins(begun, name, left, sure, sure) if left else nothing
            fault = None
    if fault:
        raise not_made(fault, lost)
    if not first_ or first_[1][0] is None:
        return first_
    one, (new, said, before), _ = first_

    def play(tool_, values):
        nonlocal one, new, before
        if [tool_, values] in one.steps:  # it was played anew with all the others
            return []
        begun = one.twin()
        also, lines, was = joined(begun, tool_, values, sure=True)
        one, before = begun, before or was
        new = new._replace(areas=(*dict.fromkeys((*new.areas, *also.areas)),), looks=(*dict.fromkeys((*new.looks, *also.looks)),), placed=new.placed + also.placed, ground=new.ground or also.ground,
                           unknown=new.unknown or also.unknown)
        return lines
    done = handed("\n".join(said), lost, belongs(name, given), play)
    if not done:
        return first_
    if not left and not done[1]:
        raise ToolError(f"Nothing was {'placed' if name == 'place' else 'changed'}. " + "\n".join(done[0]))
    return one, (new, done[0], before), True


def in_one_trip(name, given):
    """Fast mode, or no windows: a call is played on paper first, with what the libraries make of the rest of its words, and all of that comes into the module at once: one hak is written, the module is
    closed and opened once and saved once, however many libraries have a part in it. None: it can only be done in the toolset's windows, or not at all, and then the usual way says why"""
    if not in_one_go() or isinstance(session, rehearsal.OnStage) or not its_module() or open_wish() or left_over():
        return None
    if name in ("edit_blueprint", "change_armor") and not hurried():  # its own job does all of it at once without a window, too, and says what is set now
        return None
    many, said, _ = made_together([[name, as_step(given)]])
    return "\n".join(said[0]) if many else None


def made_together(steps):
    """Plays these steps [[tool, what it is called with]] on paper, up to the first that can't be played, and brings all they make into the module at once -> (how many, [what to say] for each, as_call of each)"""
    one, said, many = rehearsal.Rehearsal(0, its_module(), session.front_area() or ""), [], 0
    for name, given in steps:
        own = library_tool(name)
        if len(steps) > 1 and name not in ONLINE and (name in LOOKS or own and own.looks is True or only_looks(name, given, own)):  # it sees what is only on paper so far, and the others go on behind it
            try:
                with on_stage(one):
                    answer = (own.do if own else globals()[name])(**called_so(name, {key: area_file(value) if key in ("area", "to_area") else value for key, value in given.items()}))
            except (ToolError, ValueError, RuntimeError):
                break
            said, many = [*said, answer if isinstance(answer, (list, tuple)) else [answer]], many + 1
            continue
        if comes_along(one, name, given):
            said, many = [*said, ["Nothing to do: that hak comes into the module with these steps."]], many + 1
            continue
        if only_looks(name, given, own) or not (name in NEW | ALONG or own and (own.sees or own.tags or first_in_any_case(name, given, own))):
            break
        try:
            with rehearsal.in_earnest():
                more = handed_on(one.twin(), name, given, True) if hands_on(name, given) else joins(one.twin(), name, given, True)
        except (ToolError, ValueError, RuntimeError):  # done by itself it says why
            break
        if not more or more[0].by_hand:
            break
        one, (_, words, _), _ = more
        said, many = [*said, words], many + 1
    if not one.steps:
        return many, said, []
    done, more = at_once(0, one.steps, one)
    if not done:
        return 0, [], []
    said[-1] = [*said[-1], *(line for line in more if not line.startswith("Made as shown: "))]
    return many, said, one.calls


def done_and_handed_on(name, given, do):
    """The same for what is made at once"""
    if not hands_on(name, given) or isinstance(session, rehearsal.OnStage):
        return do()
    left, lost = for_the_engine(name, given)
    try:
        answer = do(left) if left else ""
    except (ToolError, ValueError) as err:
        left, more = without_theirs(left, str(err)) if name == "place" and "Nothing was placed" in str(err) else (left, [])
        if not more:
            raise not_made(err, lost) from err
        lost += more
        answer = do(left) if left else ""
    text = answer if isinstance(answer, str) else "\n".join(one for one in answer if isinstance(one, str))
    if name == "place" and "NOT PLACED" in text:
        lost += without_theirs(left, "\n".join(re.findall(r"^NOT PLACED.*", text, re.M)))[1]
        lines = [line for line in text.split("\n") if not (line.startswith("NOT PLACED") and any(repr(words) in line for words, _ in lost))]
        still = [one for one in left["things"] if any(line.startswith("NOT PLACED") and repr(one["what"]) in line for line in lines)]
        text = "\n".join(re.sub(r"(?<=once put right: ).*", lambda _: json.dumps(still), line) for line in lines if still or not line.startswith("All else is there.")) if lost else text

    def play(tool_, values):
        own, values = library_tool(tool_), called_so(tool_, values)
        with footprint.by(own and shelf.of(own.do)):
            said = (own.do if own else globals()[tool_])(**{key: area_file(value) if key == "area" else value for key, value in values.items()})
        return [one for one in ([said] if isinstance(said, str) else said) if isinstance(one, str)]
    done = handed(text, lost, belongs(name, given), play)
    if not done:
        return answer
    if not answer and not done[1]:
        raise ToolError(f"Nothing was {'placed' if name == 'place' else 'changed'}. " + "\n".join(done[0]))
    text = "\n".join(done[0])
    return [text, *(one for one in answer if not isinstance(one, str))] if isinstance(answer, (list, tuple)) else text


def goes_by(one, name, given):
    """The steps of a wish, counted from 0, that go by what stands in the area of this new step: what the engine makes comes before them"""
    area = rehearsal.code_of(area_file(given.get("area") or "")) if name in NEW | ALONG else ""
    return [n for n, (tool, had) in enumerate(one.steps) if area and (own := library_tool(tool)) and own.adds and rehearsal.code_of(area_file(had.get("area") or "")) == area]


def for_helpers(name):
    """Whether a helper may call this tool, see drafts.py: what it makes can be shown first, or it only looks"""
    own = library_tool(name)
    return name in NEW | ALONG | LOOKS | {"preview"} or bool(own and not own.beside and (own.sees or own.tags or own.looks))


def drafted(helper, name, given, do):
    """A call of a helper: on the stage in any case, so nothing of it reaches the module or a window. What it makes joins the wish that is open -> the answer"""
    global wish
    if hold.on or stopped_there():
        helper.stop.set()
    if helper.stop.is_set() or its_module() != helper.module:
        raise ToolError("Your task has ended here, by the user or because another module is open now. Do nothing more, and say in one sentence what is there.")
    if not for_helpers(name):
        raise ToolError(f"{name} isn't for helpers: it needs the toolset, or changes more than your task. Leave it out, and say at the end that it is still to be done.")
    one, own, front = open_wish(), library_tool(name), session.front_area() or ""
    steps, blank = [*one.steps] if one else [], rehearsal.Rehearsal(0, helper.module, front)
    if name == "preview":  # a helper only looks, at its own area if it names none
        if (more := {key: value for key, value in given.items() if value}).keys() - {"area", "number"}:  # a client sends wait=0 along
            raise ToolError("You only look with preview, at an area: preview(area=\"The Rusty Anchor > way in\"). What is new is shown by the tool that makes it.")
        whole = more.get("area") or next(iter(helper.areas), front)
        given.clear()
        given["area"] = whole
    always = first_in_any_case(name, given, own)
    if only_looks(name, given, own) or not (always or name in NEW | ALONG or own and (own.sees or own.tags)):
        with contextlib.nullcontext() if name == "preview" else on_stage(one or blank):
            return do()
    with on_stage(one or blank):
        only_its_own(helper, name, given, one)
    try:
        more, done, anew = joins(one or rehearsal.Rehearsal(recipes.next(), helper.module, front), name, as_step(given), True, always)
        if done[0] is None:
            return "\n".join(done[1])
        wish, more.when = more, time.time()
        return shown_so_far(more, *done, whole=anew, by=name)
    finally:
        helper.new_in(open_wish(), steps)


def only_its_own(helper, name, given, one):
    """A helper changes only the areas that it was given, and those that it has made itself. Two never work on the same one"""
    made = [had["name"] for tool, had in (one.steps if one else ()) if tool == "new_area" and any(had is mine for mine in helper.made)]
    ours, code = {rehearsal.code_of(area_file(area)) for area in (*helper.areas, *made)}, rehearsal.code_of
    named = [given.get("name")] if name == "new_area" else [str(given["what"]).partition(">")[0].strip()] if name == "set_properties" else [given.get("area"), given.get("to_area")]
    if name == "set_properties" and named == ["module"]:
        raise ToolError("The settings of the module aren't for helpers. Leave them out, and say at the end that they are still to be done.")
    if helper.areas and (others := [area for area in named if area and code(area_file(area)) not in ours]):
        raise ToolError(f"Your task is only about {' and '.join(helper.areas)}. Leave {' and '.join(others)} as it is." + (f" Call the new area {helper.areas[0]!r}, just so." if name == "new_area" else ""))
    if name == "new_area" and one and one.has_area(given["name"]) and not any(rehearsal.one_name(given["name"], area) for area in made):
        raise ToolError(f"{given['name']} is there already, in this preview. Go on in it: furnish, make_person, make_thing, place.")


def begun_with(given):
    """The wish that the last preview began, if this call is about the new area in it -> a Rehearsal with its steps, or None"""
    last, area = previewed(0), str(given.get("area") or "")
    if not area or not last or last.get("yes") or not its_module() or area_file(area).lower() in session.areas() or not any(tool == "new_area" and rehearsal.one_name(had["name"], area) for tool, had in last["steps"]):
        return None
    one = rehearsal.Rehearsal(last["number"], its_module())
    replayed(one, last["steps"])
    return one


def previewed(number):
    """The preview that make_it means. Without a number the last one of this module: another agent of the user's may have shown one for its own meanwhile, and all of them keep their previews in one file"""
    return recipes.get(number, module=str(its_module() or ""))


def left_over():
    """[[tool, what it is called with]] that is still to be made of a wish that stopped halfway"""
    one = recipes.get(stopped) if stopped else None
    return one["steps"][one.get("done", 0):] if one and not one.get("made") else []


def caught_up(name, given):
    """The step at which a wish stopped was done another way, with its own tool -> what to do now"""
    if not (rest := left_over()) or not rehearsal.same(rest[0], name, given):
        return ""
    n = len(recipes.get(stopped)["steps"]) - len(rest) + 1
    recipes.note(stopped, done=n, **({} if rest[1:] else {"made": True}))
    return f"\nThis was step {n} of preview {stopped}. " + (f"Now make_it({stopped}) makes the rest: {len(rest) - 1} more." if rest[1:] else "All of it is made now.")


def shown_so_far(one, new, said, before, late=0, whole=False, by=""):
    """Shows what a wish has become by its last step, first who and what looks new, then the area with all of it -> the answer. late: so many of its steps are from a while ago, whole: tells all steps,
    by: the tool that was called, for a library may have made more of its words"""
    if hold.on:  # planning it may have taken a while
        raise Halted("The user stopped you.")
    shot, told, number = None, [], one.number
    how, hurry = "" if phone.on else settings.of("preview"), bool(session and getattr(session.desktop, "fast", False))
    own = library_tool(one.steps[-1][0])
    its_own = bool(own and own.sees and not own.in_hak and by == one.steps[-1][0]) or bool(one.pages) and by == one.steps[-1][0] == "write_conversation"  # voices are heard on a page of their own, and in the hall nothing looks different
    with on_stage(one) as stage:
        kept, on, todo = stage.check.kept, stage_for(), []
        try:
            if free_to_make():
                raise ToolError("the user wants none")
            if new.looks and not its_own:
                people, things = tryout.worth_a_look(new.looks, on.fields, [file for file, data in kept.items() if file.endswith(".utc") and stage.check.own.get(file) != data], " ".join(map(str, one.steps[-1][1].values())))
                pieces = [piece for file in (*people, *things) for piece in tryout.pieces(on, file[-3:], on.fields(file), both=len(things) < 3)]
                title, names = tryout.titled([piece.thing["name"] for piece in pieces], len(people))
                first, told_ = (people or things)[0][:-4], names if len(people) > 1 else rehearsal.in_short(*one.steps[-1])
                todo.append((f"{title}: {names}" if len(people) > 1 else title or first, on.together(first, title or first, pieces, number=number, said=" ".join([f"{told_}.", *one.heed]) if one.heed else told_)))
            for area in new.areas[:0 if its_own else 1]:
                scene, notes = area_seen(on, stage.plan, area, following.areas_in(before).get(area), new.ground, " ".join(one.heed))
                said, todo = said + notes, [*todo, (stage.plan.shown(area), scene)]
        except (ToolError, ValueError, KeyError, IndexError, OSError) as err:
            told.append(f"No picture: {brief_of(err)}")
    todo += one.pages
    if not todo and not told and own and own.sees:  # a spell or a building of a tileset is no blueprint and stands nowhere yet: its library knows how it looks
        try:
            with on_stage(one.earlier):  # it makes it once more for that, and on this stage it would be there already
                scene, title, _ = own.sees(**called_so(*one.steps[-1]))
            todo.append((title, scene))
        except Exception as err:
            if rehearsal.strict and not isinstance(err, (ToolError, ValueError, KeyError, IndexError, OSError)):
                raise
            told.append(f"No picture: {brief_of(err)}")  # a library that can't draw something is no reason not to make it
    for n, (title, scene) in enumerate(todo):
        one.scenes[title] = scene
        picture_, line = page.show(scene, how=how, picture=not n)
        shot, told = shot or picture_, [*told, *([line] if line and line not in told and (len(one.steps) == 1 or page.url not in line) else []), *(phone.preview(scene) if phone.on and not hurry else [])]
    title = ", ".join(reversed(one.scenes)) or rehearsal.in_short(*one.steps[-1])
    asked = count_again()
    recipes.add(number, todo[-1][1] if todo else "", title if len(title) < 120 else title[:117] + "...", one.steps, scenes=one.scenes.values(), wish=calling[0], asked=demands.ticks(asked), module=one.module or "")
    shown_now(number)
    text = [f"SHOWN ONLY. {UNASKED} Preview {number}{': ' + one.told() if whole or len(one.steps) == 1 else f', step {len(one.steps)}: ' + one.told(last=True)}.", *said, *told]
    if late:
        text.append(f"Did the user say no to step 1{f' to {late}' if late > 1 else ''} meanwhile ({rehearsal.in_short(*one.steps[0])}{', ...' if late > 1 else ''})? preview(number={number}, drop=\"1-{late}\") takes that out.")
    text.append(f"Is there more to this wish? Go on with the same tools, as if it was there: all of it joins preview {number}. " + (f"Then make_it({number}) makes it." if not needs_yes(one.steps) else
                f"Then ask the user once whether you shall make it like that. After their yes: make_it({number}, user_said=\"their own words\")."))
    text += filter(None, ["" if drafts.who.get() else demands.gap(asked, one.front)])
    return ["\n".join(text), *([Image(data=shot.read_bytes(), format="jpeg")] if shot else [])]


def area_seen(on, plan, area, was, ground, said=""):
    """An area of a plan for the page, with a mark at what is new in it -> (its scene, [what is to be said about its ground]). said: what the user has to read on the page before they say yes"""
    files, found = plan.drv.check.files(), plan.tileset(area)
    state = files[f"{area}.are"], files[f"{area}.git"]
    are, git = (load_gff(data)[0] for data in state)
    more = {"rooms": following.rooms_of(plan, area)} if found.interior else {}
    more |= {"said": said} if said else {}
    if phone.on:
        more["way"] = phones.way_through(walk.Walk(state[0], found, plan.haks(), state[1]), *viewpoint.tour(git, more.get("rooms")))
    reached = [(f"the {o['kind']} {o['tag'] or o['resref']}", o["x"], o["y"]) for o in objects_in(state[1]) if o["kind"] in ("creature", "door")]
    notes = [f"{'IMPORTANT' if weight == 3 else 'Question'}: {what}" for weight, what in tilesense.review(state[0], found, reached, grave=True)[0] if weight > 1][:4] if ground else []
    return on.area(area, plan.shown(area), are, git, found, None, 38, changes.between(was, state) if was else None, state="preview", number=recipes.next(), person=on.person(), **more), notes


def at_once(number, steps, seen=None):
    """The next steps of a wish with the toolset's own import, as many of them as can come in like that: the module gets what the stage has, and nothing is clicked together again. Only levels,
    templates and hit points are left to the toolset's windows. What goes into its hak is written there before, once for all steps, for the module has to be closed for that. seen: the Rehearsal of all of these steps, if there is one -> (how many were made, [what to say])"""
    work = jobs()
    plan = work.plan()
    before = own_files()
    if again := not seen or bool(seen.by_hand) or seen.steps != steps or seen.base != digest(before) or bool(seen.files) and seen.stamp != rehearsal.stamp_of(seen.into):
        seen = rehearsal.Rehearsal(number, its_module(), session.front_area() or "")
        for name, given in steps:
            more = seen.twin()
            try:
                joined(more, name, given, sure=True)
            except (ToolError, ValueError, RuntimeError):
                break  # one by one it says why
            if more.by_hand:
                break
            seen = more
    if not seen.changes and (number or not seen.files):  # after a yes each says what it wrote into the hak
        return 0, []
    if seen.files:
        try:
            in_hak = brought_in(*seen.into, {**seen.files}, later=seen.changes, belong=seen.belong)
        except (ToolError, ValueError, RuntimeError):
            return 0, []  # one by one it says why
        work = jobs()  # the toolset opened the module anew for that
        plan, before = work.plan(), own_files()
        if not seen.changes:  # all of it lies in the hak, such as a tileset
            return len(seen.steps), [f"Made as shown: {seen.told()}.", in_hak]
    kept, shown, plan.starts = plan.drv.check.kept, {}, {**seen.starts}
    for area, its in seen.rooms.items():  # one by one, for each is written down then
        plan.drv.rooms[area] = its
    kept |= {file: data for file, data in seen.changes.items() if not file.endswith(".itp")}  # the toolset keeps the lists of its palettes itself
    todo = [(code, one.left | one.said if one.climb else one.left, one.climb, one.puts, one.dyes) for code, one in seen.undone.items() if one.left or one.climb]
    for code, _, climb, *_ in todo:
        line = footprint.found(kept[f"{code}.utc"])
        fields, kind = load_gff(kept[f"{code}.utc"])
        shown[code] = gff.Struct(fields.struct_id, **fields)
        if climb:  # it climbs from where it was, or it would miss what each level gives
            fields["ClassList"] = seen.undone[code].classes
            fields |= seen.undone[code].was
            plan.kept(f"{code}.utc", fields, kind)
            kept[f"{code}.utc"] = footprint.with_line(f"{code}.utc", kept[f"{code}.utc"], line, True) if line else kept[f"{code}.utc"]
    said = [line for words in seen.words for line in words] if again else [f"Made as shown: {seen.told()}."]  # what each step says was told then
    said += [in_hak] if seen.files else []
    try:
        try:
            said += work.brought(plan, show=seen.front if seen.front in plan.drv.areas() else "", signed=True)
        except NotAsPlanned as err:
            said.append(f"LOOK: {err}")
        if todo:
            work.any_area()
            work.trained(todo, {f"{code}.utc": kept[f"{code}.utc"] for code in shown}, before, look=False, go_on=True)
            if gifts := [one for one in seen.gifts if one[0] in shown]:
                told = " ".join(line for words in seen.words for line in words)
                said += [line for line in gifted(gifts, tuple(work.haks())) if line.rstrip(".") not in told]
            work.anew(shown, signed=True)
    except Exception as err:
        if own_files() == before:
            return 0, []  # nothing came of it. One by one it says why
        there = own_files()
        lacks = [file for file, data in seen.changes.items() if not file.endswith(".itp") and (file not in there or file in before and there[file] == before[file] != data)]
        lower = [code for code in shown if f"{code}.utc" in there and levels_of(load_gff(there[f"{code}.utc"])[0]) != levels_of(shown[code])]
        rest = [*([f"these files are missing or as before: {', '.join(lacks)}"] if lacks else []), *([f"these people miss levels: {', '.join(lower)}"] if lower else [])]
        raise HalfWay(f"The toolset stopped while {f'all of preview {number}' if number else 'all of it'} came into the module: {brief_of(err)}\n" +
                      (f"A part of it is there already, in {where_it_is()}, but {'; '.join(rest)}. Do only that, with its own tools{': the user\'s yes counts for it' if number else ''}."
                       if rest else f"All its files are there, in {where_it_is()}. Look at it with review_area, and don't make it again.")) from err
    LAST[:] = seen.last or LAST
    if number:  # else it is a call of its own, and who called it keeps it
        in_it_now(seen.calls, number)
        follow_along({"area": seen.front})
    return len(seen.steps), [*said, *work.notes]


def levels_of(fields):
    return [(int(one["Class"]), int(one["ClassLevel"])) for one in fields.get("ClassList", [])]


class HalfWay(ToolError):
    """Some of a wish is in the module, and nobody knows how much"""


at_work_then = {}  # {number of a preview: (its step that was at work when the user stopped everything, the files of the module before that step)}


def came_since(before):
    """What is in the module now and wasn't in these files -> each in some words"""
    out, there = [], own_files()
    for file in sorted(there):
        if before.get(file) == there[file]:
            continue
        if file.endswith(".git"):
            its = lambda data: {(one["kind"], one["tag"] or one["resref"], round(one["x"], 1), round(one["y"], 1)) for one in objects_in(data)}
            had = its(before[file]) if file in before else set()
            out += [f"{kind} {tag} at ({x:g}, {y:g}) in {file[:-4]}" for kind, tag, x, y in sorted(its(there[file]) - had)]
        elif file[-4:] in (".are", ".utc", ".utp", ".uti", ".utm", ".uts", ".utw", ".ute", ".utd", ".utt", ".dlg", ".nss", ".jrl", ".ifo"):
            out.append(f"{file}{'' if file in before else ', which is new'}")
    return out


def part_there(name, given, before):
    """What a step has left in the module that the user stopped in the middle -> words for the agent, or "" if it can simply be done: nothing of it is there, or its tool goes on by itself where it was.
    before: the files of the module before that step, None if that was another program"""
    if unsaved():
        jobs().saved()
    if before is not None:
        there = came_since(before)
        if not there or name == "place" and getattr(session, "half", None) or name == "run_skill" and given.get("name") in halfway:  # these know what of them is there, and make only the rest
            return ""
    return (f"was at work when the user stopped it, and a part of it {'may be there already' if before is None else f'is there already: {", ".join(there[:12])}{", ..." * (len(there) > 12)}'}. "
            f"Nothing was made now. Look at it with area_map or review_area, and do only what is missing of {rehearsal.in_short(name, given)}: the user's yes counts for it.")


def where_it_is():
    """The file that holds what is made, in words for the user"""
    if session is None:
        raise ToolError(none_open())
    name = session.module.stem  # without now(): that ends whatever is at work once the user has stopped it, and what is told here is made
    original = session.module.with_name(f"{name.removesuffix('_agent')}.mod")
    if name.endswith("_agent"):
        return f"the working copy {name}.mod" + (f". Your {original.name} is unchanged" if original.exists() else "")
    return f"{name}.mod, your new module"


PLACED = {"make_person", "make_thing"}  # they put it somewhere themselves


def takes_place(name):
    """Whether what this tool makes can be made once more at another place"""
    own = library_tool(name)
    return name in FOR_HAK or name in PLACED or bool(own and own.in_hak)


def not_again(one, area):
    """Why this preview is not made once more, in area, or "" """
    if not one.get("made"):
        return ""
    if one.get("half"):
        return one["half"]
    if not area:
        return f"Preview {one['number']} is made already, all of it. Do they want the same once more? Then give area and a place."
    if any(name == "new_area" for name, _ in one["steps"]):
        return f"Preview {one['number']} is made already, with an area of its own. It can't be put into another one, and nothing of it has to be made again."
    if not any(takes_place(name) for name, _ in one["steps"]):  # it would do the same again, at the same place
        return (f"Preview {one['number']} is made already, and its steps say themselves where they belong: {', '.join(dict.fromkeys(name for name, _ in one['steps']))}. Do they want the same elsewhere? "
                "Call that tool again with the new place.")
    return ""


def made_so(name, values, where=()):
    """Does what this tool is called with; what goes into a hak comes into the module, too. where: also places it there -> [what to say]"""
    values, where = called_so(name, values), dict(where)
    own = next((one for library in shelf.SHELF.values() for one in library.tools if one.do.__name__ == name), None)
    with footprint.by(shelf.of(own.do) if own else None):
        if name in FOR_HAK or own and own.in_hak:
            with only_tried() as files:
                (own.do if own else globals()[name])(**values)
            mine = {file: data for file, data in files.items() if file[-4:] in (".utp", ".uti", ".utc")}
            text = [brought_in(values["hak"], {file: data for file, data in files.items() if file not in mine}, mine)]
            if where:
                kind = {"utp": "placeable", "uti": "item", "utc": "creature"}[next(iter(mine))[-3:]]
                text += put(jobs(), [placed_so("", **where)[1]], [Put(kind, values["code"], values["name"], 1, jobs().room_of(kind, values["code"]), True)])
            return text
        if where and name in PLACED:  # there, and not where it was shown
            values = {key: value for key, value in values.items() if key not in ("area", "x", "y", "next_to")} | where
        answer = (own.do if own else globals()[name])(**values)
        return [answer if isinstance(answer, str) else answer[0]]


@tool
def make_it(number: int = 0, area: str = "", x: float | None = None, y: float | None = None, next_to: str = "", user_said: str = ""):
    """Make exactly what preview showed, without sending it again, in the open module. area with x and y in meters, or next_to, also places it.
    number: of an earlier preview, else the last. Only after the user's yes, by the page's button or in the chat.
    user_said: their own words then, never yours."""
    global calm, wish, agreed_until, stopped, being_made
    one = previewed(number)
    if not one:
        other = "" if number or not (last := recipes.get()) else f" (Another program showed preview {last['number']}, {last['title']!r}: make_it({last['number']}) makes that one, if the user means it.)"
        raise ToolError(f"There is no preview{f' {number}' if number else ''} of something new. Call preview first.{other}")
    if its_module() and (shown_for := one.get("module", "")) and shown_for != str(its_module()):  # without one, it was shown while none was open
        raise ToolError(f"Preview {one['number']} was shown for {Path(one['module']).stem.removesuffix('_agent')}, and {its_module().stem.removesuffix('_agent')} is open now, so nothing was made. Do they want it here, too? "
                        "Then call its tools once more, so that they see it in this module.")
    if done := not_again(one, area):
        raise ToolError(done)
    if not (one.get("yes") or user_said.strip() or not needs_yes(one["steps"][one.get("done", 0):])):
        raise ToolError(f"{UNASKED} Preview {one['number']} shows {one['title']!r}, and the user has not said yes to it. Ask them whether you shall make it like that, and wait for their answer. "
                        f"After a yes: make_it({one['number']}, user_said=\"their own words\"). Do they want it different? preview again.")
    if held.only_click() and not one.get("own"):
        raise ToolError(f"{UNASKED} Only the user's own click on Make it counts here, for so they want it.")
    if user_said.strip() and not one.get("yes") and not vouched and (soon := shown_at.get(one["number"])) and needs_yes(one["steps"][one.get("done", 0):]) and (why := soon.says()):
        if soon.lost:  # from now on there has to be a button
            waits_for_yes(one)
        if not (one := previewed(one["number"])).get("own"):
            raise ToolError(f"{UNASKED} {why} End your turn now: ask them whether you shall make it like that, and wait for their " +
                            (f"click on Make it on the page{its_address()}." if soon.lost else "message, or for their click on Make it on the page."))
    if at_it := next((helper for helper in drafts.busy if wish and wish.number == one["number"] and helper.module == wish.module), None):
        raise ToolError(f"{at_it.name} is still at work on preview {one['number']}. {at_it.ways}")
    if one.get("failed") and one["failed"][1:] == [digest(own_files()), str(one.get("yes") or user_said).strip()]:  # nothing is different, and nobody said anything new
        raise ToolError(f"Not tried again, for nothing has changed since then. {one['failed'][0]}")
    where, text = {key: value for key, value in (("area", area), ("x", x), ("y", y), ("next_to", next_to)) if value not in ("", None)}, []
    page.answered.add(one["scene"])
    WRITTEN.clear()
    number, steps, tried, n = one["number"], one["steps"], one.get("tried", 0), one.get("done", 0)
    their_yes = str(one.get("yes") or user_said).strip()
    recipes.agree(number, their_yes)
    if one.get("begun") == n + 1:  # they had stopped everything in the middle of it
        left = part_there(*steps[n], next((files for step, files in (at_work_then.pop(number, (0, None)),) if step == n + 1), None))
        recipes.note(number, begun=0, **({"done": n + 1, **({} if steps[n + 1:] else {"made": True, "half": f"Step {n + 1} {left}"})} if left else {}))
        if left:
            stopped, agreed_until = number, time.time() + rehearsal.PAUSE
            raise ToolError(f"Step {n + 1}, {rehearsal.in_short(*steps[n])}, {left} " + (f"Then make_it({number}) goes on with step {n + 2}, {rehearsal.in_short(*steps[n + 1])}." if steps[n + 1:] else "That was the last step."))
    for step in steps[n:]:
        if of_others([step]):
            storage.agree(storage.rights_of(step[1]["what"]), their_yes)
    seen, wish, calm = (wish, None, True) if wish and wish.number == number else (None, wish, True)  # calm: it was looked at already
    if not n:
        at_first.clear()
        at_first[number] = {**own_files()}
    being_made = steps, at_first.get(number) or own_files()  # nobody knows any more what another program had found
    try:
        while n < len(steps):
            n += 1
            name, values = steps[n - 1]
            files = {**own_files()} if its_module() else {}
            try:
                progress.say(rehearsal.in_short(name, values), n, len(steps))
                if hold.on:
                    raise Halted("The user stopped you.")
                if n > 1 and somebody_waits():
                    raise ToolError("The user has something to say, see below")
                if not where and n != tried and its_module():
                    many, words = at_once(number, steps[n - 1:], seen if n == 1 else None)
                    if many:
                        text, n = [*text, *words], n + many - 1
                        continue
                if name == "run_skill":
                    text.append(scripts_run(**{**values, "start": goes_on_at(values, number)}, preview=number))
                    continue
                text += (said_ := made_so(name, values, where))
                remember(name, {**values, **(where if name in PLACED else {})}, files, "\n".join(map(str, said_)), number)
                follow_along(values)
            except HalfWay as err:
                stopped, agreed_until = 0, time.time() + rehearsal.PAUSE
                recipes.note(number, made=True, half=str(err), own=False)
                raise
            except Exception as err:
                stopped, agreed_until = number, time.time() + rehearsal.PAUSE
                if halts(err):  # no fault of this step: it is the next one, if they want to go on
                    left = bool(its_module()) and (own_files() != files or unsaved())  # it was at work, and something of it is there
                    recipes.note(number, done=n - 1, begun=n if left else 0)
                    if left:
                        at_work_then[number] = n, files
                    made = [f"Step 1{f' to {n - 1}' if n > 2 else ''} of {len(steps)} is made, in {where_it_is()}."] if n > 1 else [] if left else ["Nothing of it is made."]
                    raise Halted("\n".join([*text, *made, *([f"Step {n}, {rehearsal.in_short(name, values)}, was at work, and a part of it is there already. What it says itself: {parts_of(err)}"] if left else []),
                                            f"If the user says to go on: make_it({number}) goes on with step {n}, {rehearsal.in_short(name, values)}{', and makes nothing of it twice' if left else ''}."])) from err
                if len(steps) == 1:
                    raise
                if n == tried and name != "new_area":  # for the second time: the rest shall not wait for it
                    text.append(f"LEFT OUT: step {n}, {rehearsal.in_short(name, values)}. {brief_of(err)}")
                    continue
                there = [f"Step 1{f' to {n - 1}' if n > 2 else ''} is made already, in {where_it_is()}."] if n > 1 else []
                stops = f"STOPPED at step {n} of {len(steps)}, {rehearsal.in_short(name, values)}: {brief_of(err)}"
                if n == tried:  # all the rest needs this area. Going on would only do the same again
                    failed = "\n".join([*text, stops, *there, f"That went wrong twice, and the rest needs this area. Don't call make_it({number}) again: tell the user in one sentence what stands in the way."])
                    recipes.note(number, done=n - 1, failed=[failed, digest(own_files()), their_yes])
                    raise ToolError(failed) from err
                recipes.note(number, done=n - 1, tried=0 if somebody_waits() else n)
                raise ToolError("\n".join([*text, stops, *there, f"make_it({number}) goes on with step {n}" + (
                    ". If it fails again, don't call it a third time." if name == "new_area" else ", and leaves it out if it fails again.") + " Or do that step another way first, with its own tool: the user's yes counts for it."])) from err
    finally:
        calm, being_made = False, None
    at_first.pop(number, None)
    stopped, agreed_until = 0, time.time() + rehearsal.PAUSE
    recipes.note(number, made=True, own=False)  # their click was for this once, and one more of it is another wish
    new = next((values["name"] for name, values in one["steps"] if name == "new_area"), "")
    there = where_it_is() if its_module() else f"{' and '.join(f'{hak}.hak' for hak in dict.fromkeys(WRITTEN))}, and no module has it yet: say which one shall have it"
    page.made(one["scene"], there, area_file(new) if new else "")
    theirs = " ".join(str(values.get("what")) for name, values in steps if getattr(library_tool(name), "takes", None))  # what the engine's step left over, a library made
    text = [told_without(str(one), {words for some in lost_in(str(one)) for words in some if words in theirs}) for one in text]
    return "\n".join([*(said_first(WRITTEN) if not text or not text[0].startswith("Written into") else []), *text, f"It is in {there}."])


@tool
def look_at_tags(number: int = 0, from_phone: str = ""):
    """What the user tagged on the preview page ("look at my 3rd tag"): for each numbered flag what it stands on, where that is in meters, what they wrote on it, and a
    picture. "tag 3" is then also a place for next_to, where, facing and what in the other tools.

    from_phone: the user can also set tags on the page for the phone. That page can't reach this computer, so hand over what its store says (db_list(slug, "tags"), all of it) or the line
    "Phone tags ...", "Phone wishes ..." or "Phone leaves out ..." that the user pasted."""
    from PIL import Image as Page
    said = []
    if from_phone.strip():
        fresh, said = phone.tags(from_phone)
        shown = []
        for name in dict.fromkeys(name for name, _ in fresh):  # they may lie on several previews
            scene = json.loads(flags.file_of(DATA / "stage", name).read_text("utf-8"))
            rows = [flag for flag in flags.of(scene) if (name, flag.number) in fresh]
            shown += flags.shots(DATA / "stage", rows)
            said += [f"From the phone, on {scene.get('title', '')!r}:", *(flags.in_words(scene, flag) for flag in rows)]
        if fresh:
            return ["\n".join([*said, '"tag N" now works in all tools, as a place too, and stays in the next previews.']), *([picture(beside_each_other([Page.open(path) for path in shown[:2]]))] if shown else [])]
        if not number and (phonetags.wishes(from_phone) or phonetags.left_out(from_phone)) or not flags.found(DATA / "stage", number):
            return " ".join(said)
    if not (hit := flags.found(DATA / "stage", number)):
        try:
            flags.spot(DATA / "stage", number or 1)
        except ValueError as err:
            raise ToolError(str(err).replace(" Nothing was made.", "") + phone.unread()) from None
    scene, rows = hit
    pictures = [Page.open(path) for path in flags.shots(DATA / "stage", rows, number)]
    text = [*said, f"In the {'preview' if scene.get('state') == 'preview' else 'picture'} of {scene.get('title', '')!r}:", *flags.told(scene, number)]
    if scene.get("area"):
        text.append(f"\"tag {number or rows[-1].number}\" works as a place: next_to in place, make_person and make_thing, where in furnish, and what in set_properties if it is a thing.")
    if not from_phone and phone.sure is not None:
        text += [phone.unread().strip()] * phone.on
    return ["\n".join(text), *([picture(beside_each_other(pictures))] if pictures else [])]


@tool
def repair_model(model: str, triangles: int | None = None, from_below: bool = False):
    """Look for faults in a 3D model (.glb, .gltf, .fbx, .obj) and repair them in a copy: faces that look inwards or flicker, gaps, holes, stray bits, too many triangles
    (triangles: at most), pictures missing, stretched or with a seam. "left for you" is what only you can decide. The make_ tools and
    build_into do this already; use it to look closer.

    from_below=true: it is also seen from below, so that is looked at, too.
    Your file stays as it is. The copy keeps objects, origins, bones and movements. It also finds missing normals, and painted corners, which the game doesn't
    show. A model without a layout gets a page to paint on."""
    path, said, page = modelbox.repaired(model, DATA / "repaired", triangles, from_below)
    return ["\n".join([*said, *([f"Written: {path}"] if path else [])]), picture(page)]


@tool
def study_movements(what: str, movements: list[str] | None = None):
    """Understand how something moves before you change it: every movement of a creature ("Troll"), a placeable or any model: its length, the moment of the blow
    and the steps, which parts turn how far, and a film strip. movements: ["attack", "cwalk"]: these in full."""
    text, film = skeletons.study(what, module_haks(), movements)
    return [text, picture(film)] if film else text


@tool
def model_for_blender(what: str):
    """Write a .glb for Blender: "a start for new boots", "the helmet of Sir Aldric", what somebody wears with its place and limits on the body; "man" or "woman", the bare body;
    a creature such as "Troll", with its bones; else the name of a model, such as "plc_a02".

    The start of something worn shows the body and what lies beside it as guides, how large it may be, and the materials that take the wearer's colors. The answer says how it comes back.
    Only to compare and measure: the game's models belong to its makers."""
    if start := modelbox.begun(what, stage_for()):
        return [start.said, picture(start.picture)]
    table = hakbox.read_table("appearance", module_haks())[0]
    try:
        row = skeletons.found(table, what)
    except ValueError as error:
        try:
            path, parts = modelbox.for_blender(what, DATA / "for_blender")
        except ValueError as other:
            raise ToolError(f"{other} {error}") from None
    else:
        path, parts, points = skeletons.for_blender(row, table, DATA / "for_blender")
        where = "\n".join(f"{name}: " + " ".join(f"{v:.2f}" for v in spot) for name, spot in points.items())
        return [f"Written: {path}. In Blender: file import. Objects base_... are its body, bone by bone; empties bone_... are where the bones begin (x y z):\n{where}",
                picture(modelbox.sheet(parts))]
    return [f"Written: {path}. In Blender: file import. Its objects: {', '.join(dict.fromkeys(p.name for p in parts))}", picture(modelbox.sheet(parts))]


@tool
def add_haks(haks: list[str], on_top: bool = False) -> str:
    """Add installed haks to the open module by name, the highest first, save, and check. They go below the ones it already
    uses, or above them with on_top: the higher one wins if both have the same file.

    What you made before its hak was in the module goes into the module itself with that, where edit_blueprint finds it. After you renewed a hak that the module
    has, and opened the module again, it does the same, and brings new blueprints into the palette.
    A tileset in one of them can then be used with new_area, a blueprint with place."""
    before = own_files()
    came, stay = guests.sorted_out([hak.lower().removesuffix(".hak") for hak in (*haks, *module_haks())], before)
    new = jobs().add_haks(haks, on_top)
    shown_now = [name for name in jobs().show_blueprints(DATA / "import") if name not in came]
    came = [name for name in came if name in own_files()]  # without an area they still wait
    return ((f"Added and saved: {', '.join(new)}" if new else "The module uses them already")
            + (f". In the module itself now, where they can be changed: {', '.join(name[:-4] for name in came)}" if came else "")
            + (f". The module has its own, which stay (edit_blueprint changes them): {', '.join(name[:-4] for name in stay)}" if stay else "")
            + (f". New in the palette: {', '.join(shown_now)}" if shown_now else "") + "".join(map(without_words, haks))
            + "".join(f"\n{line}" for line in jobs().go_along({name: before[name] for name in came if name in before}))
            + "".join(f"\n{line}" for hak in haks if (line := guests.told_of(hak, own_files(), now().module.stem.removesuffix("_agent")))))


def without_words(hak):
    path, used = hakbox.hak_path(hak), module_tlk()
    lost = owntext.speechless(hakbox.contents(path), used) if path.is_file() and hakbox.ours(path) else {}
    return lost and (f"\nNOT DONE: {path.stem}.hak has names in a .tlk that this module doesn't use: {owntext.where(lost)}. The toolset reports a fault there. " + (
        f"A module has one .tlk, here {used}.tlk: make those things anew while this module is open." if used else f"Choose its .tlk, most likely {path.stem}, in Module Properties, Custom Content.")) or ""


@tool
def verify_custom_content(haks: list[str], tlk: str | None = None) -> str:
    """Check that the saved module uses exactly these haks in this order (first wins), and that every file exists."""
    return checked(content.verify(now().check, [h.removesuffix(".hak") for h in haks], tlk))


# ---- learning ---------------------------------------------------------
# What a script of the user may call: what makes or changes something in the module and its hak, and says itself whether it worked. Never what is about the user's files, settings, other modules or the
# internet. Of the libraries' tools those that do a whole job or that preview knows
STEPS = {"place", "furnish", "shape_terrain", "set_properties", "edit_blueprint", "new_area", "write_conversation", "link_areas", "change_script", "make_script", "make_person", "make_thing",
         "make_placeable", "make_item", "make_armor", "change_armor", "add_haks", "change_2da"}
made_here = []  # [[tool, what it was called with, what it made]] of this talk, for save_skill
agreed = ""  # what the user's yes is for while it is being made, such as "the script guard_post": one yes counts for all of its steps, so whoever asks for one looks here first
class Halfway(NamedTuple):
    """How far a script came that failed or was stopped"""
    print_: str      # of the script as it was then
    words: dict
    made: dict       # {step: what it made}
    at: int = 1      # the step with which it goes on
    preview: int = 0  # the number of the preview that ran it. The same script in another one is a new wish, and begins at its beginning
    agreed: bool = True          # whether the user's yes still counts for the rest
    before: dict | None = None   # the module's files before that step, if a part of it may be there


halfway = {}  # {script: Halfway}


def goes_on_at(values, number):
    """The step at which a script of this preview begins, or goes on after a stop"""
    was = halfway.get(values["name"])
    return was.at if was and was.agreed and was.preview == number and was.print_ == values.get("print_", was.print_) else values.get("start") or 1


def scripts():
    return ownscripts.Scripts(allowed.WORKSPACE / "scripts", DATA / "own_scripts.json")


def may_be_step(name):
    return name in STEPS or any(one.do.__name__ == name and (one.whole or one.in_hak or one.sees) for library in shelf.SHELF.values() for one in library.tools)


def remember(name, given, before, said, preview=0):
    """Keeps a call that worked, so that save_skill can make a script of it. before: the module's files before it. said: its answer"""
    if dry is None and may_be_step(name) and not only_asked(name, given, before):
        in_it_now([as_call(name, given, before, own_files(), said)], preview)


QUESTION = re.compile(r"\s*(?:what|which|whose|whom?|where|when|how|why|does|do|is|are|can|could|has|have|will|did)\b|.*\?\s*$", re.I | re.S)


def only_asked(name, given, before, after=None):
    """"What is sold here?" to a tool that makes shops: nothing was made, so it is no step of a script, and no story tells it. A tool that only looks may still have made something beside the module,
    as when work is packed for others, so the words count as well. before, after: the module's files"""
    own = library_tool(name)
    asked = own and callable(own.looks) and own.looks(given) and any(isinstance(text, str) and key != "area" and QUESTION.match(text) for key, text in given.items())
    return bool(asked) and before == (own_files() if after is None else after)


def in_it_now(calls, preview=0, again=True):
    """These steps are in the module now: for save_skill, and for libraries that keep what was made. calls: as as_call gives them. preview: its number, if the user saw it first. again: they can be
    a part of a script"""
    if again:
        made_here.extend(calls)
        del made_here[:-100]
    one = (recipes.get(preview) if preview else None) or {}
    for name, given, what in calls if shelf.MADE else ():
        step = shelf.Made(name, given, what, tuple(one.get("wishes") or [calling[0]] * bool(calling[0])), str(one.get("yes") or ""), preview, bool(fast_until), calling[1])
        for made in shelf.MADE:
            with contextlib.suppress(Exception):  # it is made. Whoever only keeps that can't turn it into a failure
                made(step)


def as_call(name, given, before, after, said):
    return [name, json.loads(json.dumps({key: value for key, value in given.items() if value not in (None, "", [], {})}, default=str)), ownscripts.made_by(before, after, lambda data: load_gff(data)[0], said)]


@tool
def save_skill(name: str, description: str, first_action: int = 0, last_action: int = 0, params: dict[str, str] | None = None, calls: list[int] | None = None) -> str:
    """Keep what was just made as a script to repeat. Without calls: lists them. params {"where": "the well"}: words to change. first_action to last_action: clicks.

    It is one file in workspace/scripts, for any module, and it can be given to others. calls: the numbers of the list, without wrong turns. They are kept as they were said, "two guards in chainmail", so they fit
    the world they are repeated in. What an earlier call made, such as the area, is asked for by name. For clicks, params holds the exact values that were typed: start from a state that is easy to return to."""
    if first_action:
        return now().memory.save_skill(name, description, first_action, last_action, params or {})
    if not (rows := [*made_here, *(one.calls if (one := open_wish()) else [])]):  # a script changes nothing in the module, so it needs no yes: "save that" may come while "that" is only shown
        raise ToolError("Nothing that a script can repeat was made in this talk yet.")
    if wrong := [number for number in calls or () if not 1 <= number <= len(rows)]:
        raise ToolError(f"There is no call {wrong[0]}: they are 1 to {len(rows)}.")
    if not calls:
        return "NOTHING IS SAVED YET. Made here:\n" + "\n".join(f"{number}. {ownscripts.in_words(tool, given)}{' (only shown so far)' * (number > len(made_here))}" for number, (tool, given, _) in enumerate(rows, 1)) + (
            f"\nSave those that belong together: save_skill({json.dumps(name)}, {json.dumps(description, ensure_ascii=False)}, calls=[1, ...], params={{\"where\": \"the words of a call that shall change\"}})")
    if session and name in session.memory.skills:
        raise ToolError(f"There is a skill {name} of recorded clicks already. Take another name.")
    chosen = [rows[number - 1] for number in dict.fromkeys(calls)]
    script = scripts().save(name, description, chosen, params or {}, made_with({tool for tool, *_ in chosen}))
    note = f"\nWhat it was made of is only shown so far, in preview {one.number}: nothing of that is in the module before the user says yes." if max(calls) > len(made_here) else ""
    return f"Saved as workspace/scripts/{name}.json, {len(script['steps'])} steps. To repeat it: run_skill({json.dumps(name)}, {json.dumps(script['needs'], ensure_ascii=False)}){note}"


def made_with(tools):
    """Which update and which libraries, for whoever gets the script"""
    libraries = {library.name: library.version for library in shelf.SHELF.values() for one in library.tools if one.do.__name__ in tools}
    return ", ".join([f"update {footprint.update()}"] * bool(footprint.update()) + [f"{name} {version}" for name, version in sorted(libraries.items())])


@tool
def run_skill(name: str, args: dict[str, str] | None = None, start: int = 1):
    """Repeat a saved script or skill. args fills in its names.

    guide('start') lists them. A script is checked whole and shown first, then make_it runs it. start: go on at this step after one that failed. A skill is made of recorded clicks: it stops if the windows don't
    match what was learned."""
    global wish
    drv = now()
    if not (script := scripts().read(name)):
        if name not in drv.memory.skills and (there := scripts().all()):
            raise ToolError(f"There is no script {name!r}. There are:\n" + "\n".join([*map(ownscripts.told, there.values()), *([drv.memory.catalog()] if drv.memory.skills else [])]))
        return shown(drv.memory.run_skill(name, args or {}, drv.guarded, drv.desktop))
    began = halfway.get(name)
    going_on = start > 1 and began and began.agreed and began.print_ == ownscripts.print_of(script) and args in (None, {}, began.words)
    words = began.words if going_on else {key: str(value) for key, value in (args or {}).items()}
    ready_steps(script, words, start)
    if going_on or free_to_make() and scripts().is_known(script):
        return shown(scripts_run(name, words, start))
    one, foreign = open_wish() or rehearsal.Rehearsal(recipes.next(), drv.module, drv.front_area() or ""), not scripts().is_known(script)
    new, said, before = joined(one, "run_skill", {"name": name, "args": words, "start": start, "print_": ownscripts.print_of(script)}, sure=True)
    wish, one.when = one, time.time()
    if foreign:  # from now on it is known, exactly as it is
        scripts().know(script)
        said.insert(0, f"It was not saved here, or was changed since. Look at each step.{' Made with ' + script['made_with'] if script.get('made_with') else ''}")
    return shown_so_far(one, new, [f"The script {name}: {script.get('about', '')}", *said], before)


def script_on_stage(name, args=None, start=1, print_=None):
    """Plays a script through where nothing is made -> [each of its steps in words]. ToolError if one can't work: then there is nothing to ask the user"""
    script, words, said = scripts().read(name), args or {}, []
    made = dict(halfway[name].made) if start > 1 and name in halfway else {}
    for number, tool_, given, _ in ready_steps(script, words, start):
        step, files, text, note = script["steps"][number - 1], {**own_files()}, [], ""
        try:
            given = ownscripts.filled(step.get("with") or {}, words, made)
            if tool_ == "run_skill":
                raise rehearsal.Later("recorded clicks")
            text = acted(tool_, given)
        except Exception as err:
            if not rehearsal.later_in(err) and isinstance(err, (ToolError, ValueError, RuntimeError)):
                raise ToolError(f"The script {name} can't run: step {number}, {ownscripts.in_words(tool_, given)}: {brief_of(err)}. Nothing was done, and there is nothing to ask the user about.") from err
            note = " (nothing to see, it is done after the yes)"
        if one := step.get("as"):
            made[one] = ownscripts.made_by(files, own_files(), lambda data: load_gff(data)[0], "\n".join(text))
        said.append(f"{number}. {ownscripts.in_words(tool_, given)}{note}")
    return said


def ready_steps(script, words, start=1):
    """The steps from this one on, checked as far as it goes before anything is done -> [(number, tool, what it is called with, whether it waits for an earlier step)]. ToolError if one can't work"""
    if lost := ownscripts.missing(script, words):
        raise ToolError(lost)
    if not 1 <= start <= len(script["steps"]):
        raise ToolError(f"{script['name']} has the steps 1 to {len(script['steps'])}.")
    made, out, wrong = halfway[script["name"]].made if start > 1 and script["name"] in halfway else {}, [], []
    names = [step.get("as") for step in script["steps"]]
    for number, step in enumerate(script["steps"][start - 1:], start):
        name, given = step["tool"], step.get("with") or {}
        if name == "run_skill" and given.get("name") in now().memory.skills and not scripts().read(str(given.get("name"))):
            pass  # recorded clicks of this computer
        elif not may_be_step(name):
            there = mcp._tool_manager.get_tool(name)
            wrong.append(f"step {number}: " + (f"{name} may not be in a script" if there else f"there is no tool {name} here" + (f". The script was made with {script['made_with']}" if script.get("made_with") else "")))
            continue
        asked = {one for one, what in ownscripts.asked_in(given) if what}
        later = {one for one in asked if one not in made}
        if gone := [one for one in later if names.index(one) + 1 < start]:
            wrong.append(f"step {number} needs what step {names.index(gone[0]) + 1} made, and that is only known in the talk where it ran")
            continue
        if later:
            if unknown := set(given) - set(mcp._tool_manager.get_tool(name).fn_metadata.arg_model.model_fields):
                wrong.append(f"step {number}: {name} has no {', '.join(sorted(unknown))}")
            stand_in = {**made, **{one: {what: f"{{what step {names.index(one) + 1} makes: {what}}}" for what in ownscripts.MADE} for one in later}}
            out.append((number, name, ownscripts.filled(given, words, stand_in), True))
            continue
        try:
            given = ownscripts.filled(given, words, made)
            called_so(name, given)
            if outside := outside_of(name, given):
                raise ToolError(f"it wants to go to {outside[0][0]}, outside of what you may open")
            out.append((number, name, given, False))
        except KeyError as err:
            wrong.append(f"step {number}: an earlier step made no {err}")
        except (ToolError, ValueError) as err:
            why = "; ".join(f"{'.'.join(map(str, one['loc']))}: {one['msg']}" for one in err.errors()) if hasattr(err, "errors") else str(err)
            wrong.append(f"step {number}: {name}: {' '.join(why.split())[:300]}")
    if wrong:
        raise ToolError(f"{script['name']} can't run: {'; '.join(wrong)}. Nothing was done.")
    return out


def scripts_run(name, args=None, start=1, print_=None, preview=0):
    """Runs a script that was agreed to -> what became of it. print_: of the script as it was shown, preview: its number"""
    global agreed, calm
    script, drv = scripts().read(name), now()
    if not script or print_ and ownscripts.print_of(script) != print_:
        raise ToolError(f"The script {name} was changed since it was shown. Nothing was done. Call run_skill again.")
    words, number = args or {}, start
    if (was := halfway.get(name)) and was.at == start and was.before is not None:  # they had stopped everything in the middle of this step
        step = script["steps"][start - 1]
        left = part_there(step["tool"], step.get("with") or {}, was.before)
        halfway[name] = was._replace(at=start + 1 if left else start, before=None)
        if left:
            raise ToolError(f"Step {start} of the script {name} {left} " + (f"Then run_skill({json.dumps(name)}, start={start + 1}) goes on after it." if script["steps"][start:] else "That was its last step."))
    steps = ready_steps(script, words, start)
    if not drv.nothing_to_save(0.4):
        jobs().saved()
    kept = back_up(drv.module, DATA / "backups")
    back = f"open_module({json.dumps(drv.module.stem.removesuffix('_agent'))}, back_to=\"{':'.join(re.findall('..', kept.stem[-6:]))}\")"
    made, text, before_calm, at, files = dict(halfway[name].made) if start > 1 and name in halfway else {}, [], (calm, agreed), start, {}  # at: the step to go on with, files: those before it, while it is at work
    calm, agreed = True, f"the script {name}"
    try:
        for number, tool_, given, _ in steps:
            step = script["steps"][number - 1]
            given = ownscripts.filled(step.get("with") or {}, words, made)
            if hold.on or somebody_waits():
                raise ToolError("the user stopped it" if hold.on else "the user has something to say")
            allowed_now(tool_, given, None)
            files = {**own_files()}
            said = [drv.memory.run_skill(given["name"], given.get("args") or {}, drv.guarded, drv.desktop)] if tool_ == "run_skill" else made_so(tool_, given)
            if one := step.get("as"):
                made[one] = ownscripts.made_by(files, own_files(), lambda data: load_gff(data)[0], "\n".join(map(str, said)))
            at, files = number + 1, {}
            text.append(f"{number}. {tool_}: {' '.join(' '.join(map(str, said)).split())[:300]}")
            follow_along(given)
    except Exception as err:
        if at <= len(script["steps"]):  # else all of it is made, and only what comes after it was cut off
            cut = bool(files) and halts(err) and (own_files() != files or unsaved())  # they stopped everything in the middle of this step
            halfway[name] = Halfway(ownscripts.print_of(script), words, made, at, preview, before=files if cut else None)
            why = f"an earlier step made no {err}" if isinstance(err, KeyError) else brief_of(err)
            done = f"Done and still there: step {start}{f' to {at - 1}' if at - 1 > start else ''}." if at > start else "No step was done." if not cut else ""
            done += f"{' ' * bool(done)}A part of step {at} is there, too, and nothing of it will be made twice." * cut
            raise ToolError("\n".join([*text, f"STOPPED at step {at} of {len(script['steps'])}: {why}", done, f"When the reason is gone: run_skill({json.dumps(name)}, start={at}) goes on there. To undo what was done: {back}."])) from err
    finally:
        calm, agreed = before_calm
    halfway.pop(name, None)
    in_it_now([["run_skill", {"name": name, **words}, {}]], preview, again=False)
    return "\n".join([*text, f"All {len(steps)} steps are done. To undo all of it: {back}."])


@tool
def world(says: str = "", region: str = "") -> str:
    """The palette of the user's world: theme, light, colors, people, level, what never belongs there. Keep what they say of all of it, in their words, a line each: "a cold northern
    kingdom", "guards wear black", "no elves", "forget the elves". Tools take from it what a wish leaves open. Empty tells it. region: only areas called so."""
    name = now().module.stem
    if not says.strip():
        known = worlds.read(name)
        return (f"The palette of {known.name} ({worlds.path_of(name)}, the user may change it there):\n{known.written()}" if known else
                "The user has said nothing about this world yet, so tools choose what is usual. Ask what kind of world it is, how it shall look, who lives there and what never belongs into it, and keep that here.")
    try:
        known, out = worlds.change(name, says, region)
    except ValueError as err:
        raise ToolError(str(err)) from None
    return "\n".join([f"Kept. The palette of {known.name} is now ({worlds.path_of(name)}):", known.written() or "(empty)", *out,
                      "From now on tools take from it what a wish leaves open, and say so. What is there already stays as it is. A preview that was shown before this may look different: show it again."])


@tool
def prefer(what: str, choice: str) -> str:
    """Remember for all later talks what the user likes, when they say so. preview: "browser" (the page opens by itself), "address" (you only tell where it is),
    "off" (only small pictures in the chat). yes: "button" (only clicks count). editor: "files" (builds without any toolset), "aurora" (in the toolset, as usual)."""
    said = f"Remembered in {settings.FILE.name}. {settings.put(what, choice)}"
    if how := dictation.by_hand(what, choice):
        said += f". {how}"
    if place := {"play": "plays", "letters": "letters"}.get(what.strip().lower()):
        page.window.asked(place, how=settings.of(what.strip().lower()))  # whoever plays just now, or looks at the window, has it at once
    if session and what.strip().lower() == "editor" and session.editor.name != settings.of("editor"):
        said += (f". It counts from the next module on: {session.module.name} stays open in {session.editor.title}. "
                 f"To change over right now: close_toolset(keep_changes=true), then open_module({session.module.stem!r})")
    return said


@tool
def save_note(text: str) -> str:
    """Remember one short, lasting fact about the toolset's interface."""
    if (fault := re.match(r"\s*fault\s+([^:]+):\s*(.+)", text, re.S)) and logbook().learned(fault[1], fault[2]):
        return "Kept with that fault: it is told when it comes up again."
    for keep in skills.KEEPERS:  # a library's own kind of note
        if done := keep(text, DATA):
            return done
    return now().memory.add_note(text)


# What the libraries' tools may use of the server, each described in docs/ENGINE.md
LENT = (said_first, seen_first, played_in_words, hurried, now, jobs, saved_one, module_haks, module_tlk, own_files, table_for, brought_in, brought_whole, scripts_made, places_of, rooms_named, put, Put, stage_for, seen_people, played, choose, likeness, picture, tileset_by, into_hak, after_hak, only_tried, made_for, seen_in_hak, open_wish, its_module, for_helpers, first, then, photographed, this_wish)
for lent in LENT:
    setattr(shelf.bench, lent.__name__, (lambda name: lambda *given, **more: globals()[name](*given, **more))(lent.__name__))  # what stands under that name when it is called
shelf.bench.data, shelf.bench.open_now, shelf.bench.server = DATA, lambda: session, lambda: mcp
shelf.bench.next_preview = lambda: recipes.next()  # the number of the preview that is being made
shelf.bench.trying = lambda: dry  # {file: bytes} to fill instead of writing anything, while something is only tried, else None
for library in shelf.SHELF.values():
    for one in library.tools:
        if one.asks:
            ONLINE[one.do.__name__] = one.asks
        if one.places:
            PLACES[one.do.__name__] = one.places
        if one.tags:
            TAGGED.add(one.do.__name__)
        tool(one.do, library)
untold = {}  # {tool of a library whose text is sent short: the whole text}, until a wrong call was answered with it


def make_room():
    """All libraries together get so much room in a talk, see toolroom.py"""
    theirs = {one.do.__name__: one.always for library in shelf.SHELF.values() for one in library.tools}
    known = {name: mcp._tool_manager.get_tool(name) for name in theirs}
    topics = toolroom.named(topic for library in shelf.SHELF.values() for topic in library.guides)
    for name, text in toolroom.fitted([*known.values()], {name for name, always in theirs.items() if always}, taken=topics).items():
        untold[name] = MORE.setdefault(name, f"# {name}\n{text}")
        known[name].meta["aurora"]["text"] = text  # for local agents
    for name, some in toolroom.silent.items():
        known[name].meta["aurora"]["silent"] = some


make_room()
call_as_sent = mcp._tool_manager.call_tool


NOT_THEIRS = {"call", "permission", "word"}  # what the server itself gives along with a call, see tool: no words of an agent


def all_heard(name, given, inner=False):
    """A call, and what of it its tool doesn't have. The check of the arguments leaves that out without a word, so whoever called grade(..., level=5) believed that it was heeded. The room of a thing, which
    many say, goes into its words. inner: called_so refuses what isn't in a list -> (the call, [a line for each])"""
    tool, lines, more = mcp._tool_manager.get_tool(name), {}, []

    def heard(said, known, where):
        if isinstance(said, str) and known.get("type") in ("array", "object"):  # a small model puts a list into quotation marks now and then
            with contextlib.suppress(ValueError):
                said = json.loads(said)
        if isinstance(said, list) and isinstance(known.get("items"), dict):
            return [heard(one, known["items"], where) for one in said]
        if not isinstance(said, dict) or not (its := known.get("properties")):
            return said
        if name == "place" and where and said.get("what") and said.get("room") and not said.get("next_to") and said.get("x") is None:
            said = {**said, "what": f"{said['what']} in {'room ' if str(said['room']).strip().isdigit() else ''}{said['room']}"}
            del said["room"]
        for key in said if where or not inner else ():
            if key not in its and said[key] not in (None, "", {}, []) and key not in NOT_THEIRS and not key.startswith("_") and (where or key not in toolroom.silent.get(name, ())):
                lines.setdefault((where, key, ", ".join(one for one in its if one not in NOT_THEIRS)), []).append(repr(said[key]))
        return {key: heard(value, its.get(key) or {}, key) for key, value in said.items()}
    if tool and isinstance(given, dict):
        given = heard(given, tool.parameters, "")
    if name == "do_steps" and isinstance(given.get("steps"), list):
        more = [line for step in given["steps"] if isinstance(step, dict) and "tool" in step for line in all_heard(*call_in(step), True)[1]]
    return given, [*(f"LEFT OVER: {key}={', '.join(dict.fromkeys(values))[:200]}. {name} has no {key}{f' in {where}' if where else ''}, so it was not heeded. It has: {its}. Say it with one of these."
                     for (where, key, its), values in lines.items()), *dict.fromkeys(more)]


async def call_or_explain(name, arguments, *given, **more):
    """A wrong call of a tool whose text was sent short brings the whole text, once. In the meta of an answer stands which libraries worked, and for a client that tells the
    user's words, what of them is there by now. A tool may be called by a name it had before"""
    name, arguments, renamed = oldnames.today(name, arguments, mcp._tool_manager._tools)
    arguments, left = all_heard(name, arguments)
    try:
        answer = await call_as_sent(name, arguments, *given, **more)
        if (first := [*filter(None, [renamed]), *left]) and isinstance(answer, CallToolResult):
            answer.content = [TextContent(type="text", text="\n".join(first)), *answer.content]
        if (footprint.worked or calling[0] or undecided) and isinstance(answer, CallToolResult):
            answer.meta = {**(answer.meta or {}), "aurora": {"worked": [*footprint.worked]} | ({"demands": demands.plain(ledger.some)} if calling[0] else {}) | ({"choice": choice} if (choice := to_choose()) else {})}
        return answer
    except ToolError as err:
        text = untold.pop(name, "")
        if not (left or text):
            raise
        raise type(err)("\n".join([*left, str(err)]) + (f"\n\nAll about this tool:\n{text}" if text else "")) from err
mcp._tool_manager.call_tool = call_or_explain


# ---- what a window shows in which a person works themselves, see panels.py ------------
@functools.lru_cache(maxsize=2)
def remembered(folder):
    """What such a window needs more than once -> (its scenes, which lie beside those of the preview page, and what the tree says about each file)"""
    return panels.Looks(folder), switcher.About(folder / "panels.json")


def in_json(give):
    """What a resource gives. It waits until nothing else is at work, and what can't be shown it says in words"""
    with lock, read_once():
        try:
            if session is None and give.__code__.co_argcount:
                return json.dumps({"trouble": "No module is open."})
            return json.dumps(give(session) if give.__code__.co_argcount else give(), ensure_ascii=False)
        except (ToolError, ValueError, LookupError, OSError, RuntimeError) as err:
            return json.dumps({"trouble": str(err)}, ensure_ascii=False)


@mcp.resource("aurora://modules", mime_type="application/json")
def its_modules() -> str:
    """The modules in the game's folder, the newest first. "lost": this computer has no game, in words for its user, and "line": what they can write into settings.txt"""
    if not find_game.is_game(os.environ.get("NWN_ROOT", "")):
        return json.dumps({"lost": "Neverwinter Nights: Enhanced Edition isn't where Steam, GOG or Beamdog put it. All looks, blueprints and tables come from the game, so nothing goes without it. Is it somewhere else? "
                                   f"Then write its folder, the one that holds bin and data, as a line of its own into {find_game.SETTINGS}, and start this window again:", "line": "game folder: D:\\Games\\Neverwinter Nights"})
    return in_json(lambda: {"folder": str(folder := environ.resolve_alias(environ.Alias.MODULES)), "modules": panels.modules(folder), "update": footprint.update()})


@mcp.resource("aurora://module", mime_type="application/json")
def its_tree() -> str:
    """All that is in the module that is open"""
    return in_json(lambda module: panels.tree(module, remembered(DATA / "stage")[1]))


@mcp.resource("aurora://now", mime_type="application/json")
def its_state() -> str:
    """What can be undone in it, and whether another program has written it. Quick enough to be asked for often"""
    return in_json(panels.now)


@mcp.resource("aurora://look/{key}", mime_type="application/json")
def its_look(key: str) -> str:
    """How an area or a blueprint of it looks"""
    return in_json(lambda module: remembered(DATA / "stage")[0].of(key, module, tuple(module_haks())))


@mcp.resource("aurora://heard/{key}", mime_type="application/json")
def its_sounds(key: str) -> str:
    """How somebody, a thing, a sound or a row of a table is heard, as files that the page plays"""
    return in_json(lambda module: {"sounds": hearing.of(key, scenes.Stage(DATA / "stage", module_haks(), None, module.check.files()))})


@mcp.resource("aurora://page/{key}", mime_type="application/json")
def its_page(key: str) -> str:
    """A talk, a script, a quest, a shop or an encounter of it, to be read"""
    return in_json(lambda module: panels.page(key, module, tuple(module_haks()), remembered(DATA / "stage")[1], DATA / "stage"))


@mcp.resource("aurora://settings/{key}", mime_type="application/json")
def its_settings(key: str) -> str:
    """All that is set in one thing of it, and the tool that changes it"""
    return in_json(lambda module: asking.settings(key, module, module_haks()))


@mcp.resource("aurora://choices/{name}", mime_type="application/json")
def its_choices(name: str) -> str:
    """A long list for a setting: portraits, appearances, scripts, what somebody can carry"""
    if name.partition(" ")[0] == "gallery":  # what can be made is looked at before any module is open, too
        return in_json(lambda: asking.choices(name, None, ()))
    return in_json(lambda module: asking.choices(name, module, module_haks()))


@mcp.resource("aurora://check/{who}", mime_type="application/json")
def its_faults(who: str) -> str:
    """What is wrong with it and where, said by this program (own) or by another one (moonglow). "area CODE": a close look at that one, as review_area does it"""
    try:
        with lock:
            if session is None:
                raise ToolError("No module is open.")
            file, files = session.module, dict(session.check.files())
        if who == "own":  # what triage says, and a number that is clicked there means what it stood for here
            looked_into[str(file)] = (case := case_of(file, None)).faults
            return json.dumps(remedies.for_people(case), ensure_ascii=False)
        if who == "spelling":
            return json.dumps(spelling.for_people(files), ensure_ascii=False)
        if who.startswith("spelling of "):  # of the settings that are shown
            return json.dumps(spelling.beside(json.loads(in_json(lambda module: asking.settings(who[12:], module, module_haks())))), ensure_ascii=False)
        if who.startswith("area "):
            return in_json(lambda module: closelook.of(who[5:], module.check.files(), module_haks(), tileset_named(module.check.fields(f"{who[5:]}.are", "Tileset"))))
        return json.dumps(whatswrong.of(who, file, files), ensure_ascii=False)  # it only reads, and may take a while. So other things can be done meanwhile
    except (ToolError, ValueError, LookupError, OSError, RuntimeError) as err:
        return json.dumps({"trouble": str(err)}, ensure_ascii=False)


@mcp.resource("aurora://wiki/{question}", mime_type="application/json")
def its_wiki(question: str) -> str:
    """The pages of the wiki about a question, each with its address and the calls it needs. "all": the whole list, "page Shops": the text of that page. The net is only used if the user has allowed it already"""
    try:
        fetch = functools.partial(online.fetch, what="wiki") if settings.of("web") != "offline" and allowed.may_go_online("wiki") else None
        try:
            return json.dumps(wikisearch.data(question, fetch), ensure_ascii=False)
        except (OSError, KeyError, TypeError, ValueError):
            if fetch is None:
                raise
            return json.dumps(wikisearch.data(question), ensure_ascii=False)  # the site is away: this copy knows nearly all of it
    except (OSError, ValueError, LookupError) as err:
        return json.dumps({"trouble": str(err)}, ensure_ascii=False)


@mcp.resource("aurora://projects/{question}", mime_type="application/json")
def its_projects(question: str) -> str:
    """The projects of others that lie in submodules: "all", or one by its name with what it needs and what is missing"""
    try:
        return json.dumps(projects.data(question), ensure_ascii=False)
    except (OSError, ValueError, LookupError) as err:
        return json.dumps({"trouble": str(err)}, ensure_ascii=False)


@mcp.resource("aurora://ready/{key}", mime_type="application/json")
def its_first_steps(key: str) -> str:
    """A small piece of what the next change will need is got ready, see panels.ready. It never waits and lets everybody go first: while anything else is at work, or a game runs, it only says "wait\""""
    with lock.if_free() as free:
        if not free or not turns.quiet() or turns.game():
            return json.dumps({"wait": True})
    return in_json(lambda module: panels.ready(key, module, tuple(module_haks()), DATA / "stage"))


@mcp.resource("aurora://handover", mime_type="application/json")
def its_ways_out() -> str:
    """Where it lies, how the user's own module is beside it, and which toolsets of others are here that could open it"""
    here = {one.name: one.title for one in editors.EDITORS if one.windows and not one.lacking()} | ({"moonglow": "Moonglow"} if whatswrong.second.it.installed() else {})
    return in_json(lambda module: {**Original(module.module, DATA, OPT_OUT).state(), "name": module.module.stem, "others": here, "game": realgame.about()})


def self_check():
    """Used by setup.cmd: finds the game without opening anything. A game without the toolset is fine, for there is an editor that needs none"""
    good = True
    for label, find in (
            ("Toolset", toolset.Aurora.exe),
            ("Modules folder", lambda: Path(environ.resolve_alias(environ.Alias.MODULES)))):
        try:
            path = find()
            found = path.exists()
        except Exception as err:
            path, found = err, False
        else:
            if not found and label == "Toolset":
                print(f"  none    {label}: it isn't at {path}. Modules are built without it, as files")
                continue
        good &= found
        print(f"  {'OK     ' if found else 'MISSING'} {label}: {path}")
    import toolset_window  # noqa: F401  proves the mouse and keyboard packages load
    print("  OK      Mouse, keyboard and screen packages")
    return 0 if good else 1


def begins():
    """What the program does before anybody calls it"""
    pictures_of.tidy(PREVIEWS)
    allowed.started()
    if os.name == "nt":
        panic.watched()  # it stops what is only planned or computed, too, and not just the toolset
    listens()


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(self_check())
    begins()
    meanwhile(lambda: time.sleep(5) or read_ahead())  # once whoever started it has heard which tools there are
    mcp.run()
