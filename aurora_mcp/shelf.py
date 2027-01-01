"""The shelf where the libraries stand. The engine knows none of them by name: each folder in aurora_mcp/libraries has a library.py that says what it brings along, and the server puts that in
its place. A library uses the engine, never the other way round.

    aurora_mcp/libraries/lanterns/
        library.py          the sheet, and the tools
        lanterns.py ...     its code, each file imported by its name
        guides/lanterns.md  one guide or several; the first line is for the wiki: <!-- wiki: icon | title | one line about it | part of the wiki -->
        test_lanterns.py    its tests

    from shelf import Library, bench
    import lanterns
    here = Library(__file__, "1.0", "lanterns that go on at dusk", words=r"\\blanterns?\\b", parts=[["a lantern", r"\\blanterns?\\b", "make_lantern, one sentence for each"]])

    @here.tool()
    def make_lantern(what: str) -> str:
        '''Hang up a lantern. ...'''
        return lanterns.make(what, bench.jobs())

Everybody who uses the server then has the tool and the guide, local agents, too: words says who needs it, parts what a wish may ask for, and alive what it
adds to a place that the user only named (see local_agent/toolbox.py). A part may name further tools that also do it, behind its three texts: "new_area edit_blueprint".

    runtime\\python.exe aurora_mcp\\shelf.py new lanterns     makes such a folder, which works at once
    runtime\\python.exe aurora_mcp\\shelf.py check lanterns   says what it still lacks"""
import ast
import functools
import importlib.util
import inspect
import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Callable, NamedTuple

import patterns

patterns.keep(Path(__file__).resolve().parent / "agent_data" / "patterns.bin")  # before anything asks for one
import footprint  # noqa: E402
import ownscripts  # noqa: E402
import settings  # noqa: E402

# Python keeps the last 512 search patterns and reads each older one anew. All libraries together ask for more than that with every sentence, and so half of the time for a person went into it
re._MAXCACHE, re._MAXCACHE2 = max(20000, getattr(re, "_MAXCACHE", 0)), max(10000, getattr(re, "_MAXCACHE2", 0))

FOLDER = Path(__file__).resolve().parent / "libraries"
# What the server lends to the tools of libraries. aurora_mcp.py fills it, and says there what each of them does. All of it in docs/ENGINE.md
bench = SimpleNamespace(data=FOLDER.parent / "agent_data", hurried=lambda: False)
SHELF = {}   # name -> Library
HOOKS = {}   # name -> Hook


def for_whom(agent, person):
    """What an answer says to whoever asked for it: an agent, who tells its user, or the person themselves at the window of our own toolset"""
    return person if os.environ.get("AURORA_HAND") == "1" else agent


class Hook(list):
    """A list in the engine to which libraries append a function or a tuple of them. What it is called with stands beside each, and all of them in docs/ENGINE.md"""
    def __init__(self, name, signs=(), tools=True, within=""):
        """signs: which functions of such a tuple make something, True: the function itself does. They leave the line of their library, see footprint.py; the others only answer.
        tools: whether the answer of a tool shows it each time. What only the page calls, or what goes on beside the talk, no kept result of a wish can show, and a test of the library has to.
        within: for a hook in a library, the tool of that library that asks whoever hangs there. Their words and guides bring it to the front, so they need no tool of their own"""
        super().__init__()
        HOOKS[name], self.signs, self.tools, self.within = self, signs, tools, within

    def append(self, one):
        super().append(one if not self.signs else signed(one) if self.signs is True else one._replace(**{name: signed(do) for name in self.signs if (do := getattr(one, name))}))

    def extend(self, some):  # a list would take them past append, and nobody would see whose they are
        for one in [*some]:
            self.append(one)

    def __iadd__(self, some):
        self.extend(some)
        return self


def signed(do):
    """The same function, and while it runs its library is the one that works. It did something if it gave something back; of a tuple the first part is what it was given"""
    @functools.wraps(do)
    def run(*given, **more):
        with footprint.by(of(do), counts=False):
            out = do(*given, **more)
            if any(out[1:]) if type(out) is tuple else out:
                footprint.did()
            return out
    return run


MAKERS = Hook("shelf.MAKERS")  # of libraries that make something from a sentence: see Maker
GIVERS = Hook("shelf.GIVERS", ("give", "before", "after"))  # of libraries that know words about somebody for which the toolset has no field: see Giver
SHAPES = Hook("shelf.SHAPES", ("made",))  # of libraries that give a race a body of its own: see Shape. The first that understands the words makes it
PLANNERS = Hook("shelf.PLANNERS", ("rooms", "begun", "behind", "furnished", "fitted_out"))  # of a library that plans rooms from words and furnishes them: see Planner. The last one counts
FOLK = Hook("shelf.FOLK", ("understood",))  # of a library that makes people from a sentence: see Folk. The last one counts
LIVES = Hook("shelf.LIVES", ("lived", "unbarred", "voiced"))  # of a library that lets people do something where they stand: see Life. The last one counts
NEWS = Hook("shelf.NEWS", tools=False)  # news() -> "", or one line for the agent about what goes on beside the talk: asked after each of its calls, so it is quick
MADE = Hook("shelf.MADE", tools=False)  # made(Made): this step is in the open module now. It tells nothing, and a fault in it stops nobody
OPENED = Hook("shelf.OPENED", tools=False)  # opened() -> "" or what a talk should know about the module that is open now, in few characters: each talk pays for them
TAKEN = Hook("shelf.TAKEN", tools=False)  # taken({code: name} of the areas that a step changes, the tool) -> [what the user should know of them, a line each]: that somebody else works there. Asked at each step, so it is quick
CREW = Hook("shelf.CREW", tools=False)  # crew(fresh: whether to look again now) -> {"folder", "me", "there": whether it answers, None if nobody has allowed it yet, "works": [[what, who, since when in words, whether it is the user]]}: who works where, for our own toolset, which shows it in its tree
LOOSE = Hook("shelf.LOOSE", tools=False)  # loose({name: bytes} of the module) -> [what is still open in it, a line each]: people who say nothing, doors that lead nowhere yet. Whoever tells the user asks all of them
ALOUD = Hook("shelf.ALOUD", tools=False)  # aloud(code of somebody, their fields, [lines]) -> {line: (name of its sound, its .wav)}: what they say in passing, with their own voice. See aloud
OFFERS = Hook("shelf.OFFERS", tools=False)  # of a library that can do something besides, if the user likes it: see Offer and offers.py
SLIDERS = Hook("shelf.SLIDERS", tools=False)  # of a library that lets people set something with sliders in our own toolset, such as a face: see Sliders and sliding.py
BUTTONS = Hook("shelf.BUTTONS", tools=False)  # of a library that asks a few questions about whoever is chosen in our own toolset, such as what they do all day: see Button and bybutton.py
HELPED = Hook("shelf.HELPED", tools=False)  # (setting, fits, then) of a library whose own things get better with the Offer of another one, as faces do with a painter. fits and then as in Offer
BROKEN = {}  # name -> why it couldn't be loaded: the others and the engine go on without it


class Tool(NamedTuple):
    do: Callable
    asks: tuple   # ("server", when(given)): what the user is asked before it does that, one of the library's online; or ()
    always: bool  # a local model always has it in front
    tags: bool    # the user's numbered tags are places for it
    whole: bool   # it does a whole job and says what became of it
    doing: str    # what a local agent shows while it runs, "Hangs up {what}", or ""
    less: tuple   # arguments that a local model doesn't need
    sees: Callable | None = None   # sees(**what the tool gets) -> (its scene, title, [what to say]): what it would make, for preview; make_it then calls the tool
    means: Callable | None = None  # means(sentence, haks) -> whether preview shall take that one for this tool. Without it preview shows it only by its name and values
    in_hak: bool = False  # it only writes into a hak: make_it then brings that into the module
    looks: Callable | bool = False  # True: it only looks, such as at a tileset, so a helper may use it, too, see drafts.py. looks(given) -> whether this call only tells something about the module:
    # then it finds what is only shown so far, too. If not, it is shown first in any case, however little there is to see: for a tool that goes through what the user has made. None: as without looks
    beside: bool = False  # it only thinks or waits, for a local model or for somebody at work: other tools go on meanwhile, and it touches neither the module nor a window
    without: str = ""  # why a local agent does without it
    takes: Callable | None = None  # takes([pieces of what the user said], {"area": .., and "x", "y", "next_to" if they were said}) -> what it is called with for them, or None: words that a tool of the engine
    # could make nothing of, such as "loot for level 5" in the words for a new hall. None if they are not clearly its own. It is a Where, which knows more than that
    adds: bool = False  # it goes by what stands in an area, such as chests that get loot. What the engine puts there later in the same wish is done before it, and it once more after that
    instead: Callable | bool = False  # an area has only one of it, such as a light or a picture: called once more for that area while the wish is only shown, it takes the place of the step before.
    # instead(given) -> what there is only one of, if that is no area
    onward: Callable | None = None  # onward(what the step before was called with, given) -> what both together are, for one that goes on from it: "with three moons" says nothing without the sky before
    goes_by: Callable | None = None  # goes_by(given) -> what it goes by besides its words, such as the voice that speaks here. The same words are a new wish once that is another one, else they are the step that is shown already

    places: Callable | None = None  # places(given) -> [(path, whether it writes there)] that its words name in the middle of a sentence: the user is asked for them if they lie outside. A path alone as an argument is found without
    ahead: Callable | None = None  # ahead(given): what takes long in a tool that works beside the others. With it that tool may be a step of do_steps in fast mode, and this is called in a thread of its own while
    # the steps before it are done. What it makes lies ready when the turn of its tool comes. What goes wrong here the tool finds out itself


class Sliders(NamedTuple):
    """Something of somebody that people set with sliders in our own toolset while they see it. What is set goes to a tool, in words that an agent could say, too"""
    name: str       # "face"
    kind: str       # of whom: "creature"
    title: str      # on its button: "Shape the face"
    fits: Callable  # fits(fields, haks) -> whether this one can have it
    rows: Callable  # rows(the scenes.Stage, fields, start) -> (which one it begins with, [(key, title, what it is at one end, at the other, least, most, now, the part of it)]). start: 0, or another one to begin with
    look: Callable  # look(the scenes.Stage, fields, start, {key: number}) -> the fields as they would be. Files that are in no hak yet go into stage.files and stage.pictures.files
    given: Callable  # given(fields, start, {key: number}) -> (the tool, what it gets besides the name)
    near: float = 0.0  # so many meters from the top are looked at: a head. 0: all of it


class Chosen(NamedTuple):
    """Something in an area that is chosen in our own toolset"""
    area: str
    kind: str      # "creature"
    number: int    # in its list of the area
    fields: object


class Box(NamedTuple):
    """One question of a Button"""
    name: str            # under which its answer comes
    words: str           # what is asked: "By day"
    now: str = ""        # the answer that stands there in the beginning
    rows: tuple = ()     # ((answer, what one reads, the heading it stands under or ""), ...) to choose from. Without any it is written, or ticked
    tick: bool = False   # a tick: now is "yes" or ""
    only: tuple = ()     # (the name of another box, the answers of that one with which this is asked)


class Button(NamedTuple):
    """A button below the name of something that is chosen in our own toolset. It asks, and what comes of the answers are calls that an agent could make, too"""
    name: str        # "doing"
    kind: str        # of what: "creature"
    title: str       # on it: "What they do"
    about: str       # what is read while the mouse rests on it
    fits: Callable   # fits(fields, haks) -> whether this one can have it
    asks: Callable   # asks(Chosen, the files of the module, haks) -> [Box]
    calls: Callable  # calls(Chosen, the files of the module, haks, {name of a box: its answer}) -> ([{"tool": ..., ...}], what is done, for the button Undo). An answer that is left empty isn't in it


class Offer(NamedTuple):
    """Something that a library does only for a user who has turned it on. Its switch stands on the preview page, and once in each talk a small card beside a preview asks about it, see offers.py"""
    setting: str    # one of the library's own settings, with the choices ask, on and off: "image help"
    title: str      # of its switch and its card: "Image help"
    about: str      # what the switch does, in one sentence
    fits: Callable  # fits(the name of a tool, what it got) -> what the card says about it, or "": it can't help there
    yes: str        # the first button of the card: "Yes, paint some"
    then: Callable  # then(the same) -> what the user's agent hears after a yes. ("", {}) if they used the switch and nothing was asked


class Made(NamedTuple):
    """A step that is in the open module now, for MADE"""
    tool: str
    given: dict         # what it was called with
    what: dict          # what came of it, as far as there is such a thing: name, code, tag, area, x, y
    wishes: tuple = ()  # what the user said that led to it, in their words, if their client told it: a local agent does
    yes: str = ""       # what they said when they had seen it, "" if it was made at once
    preview: int = 0    # the number of that preview: all steps of one wish have the same
    quick: bool = False  # in fast mode
    who: str = ""       # the client that made it, as it calls itself: "claude-code"


class Person(NamedTuple):
    """Somebody who shall be made or changed, as a Folk understands a sentence about them"""
    code: str  # its file name
    title: str
    base: str  # the blueprint it starts from, "" to change the one that is there
    values: dict  # as edit_blueprint takes them
    wears: list[str]
    many: int
    told: list[str]  # what was chosen for it
    unused: list[str]  # words that say nothing the toolset could do
    ready: bool = False  # it is there already, just like that
    named: bool = False  # for only its name was said


class Folk(NamedTuple):
    """What a library knows about people and creatures in words. items, creatures: the rows of the palettes, files: those of the module"""
    understood: Callable   # understood(sentence, items, creatures, files, haks, their name or "", {file name: fields} of the creatures of the module, the whole sentence, meant) -> Person. meant(file names of those who were made from the same words) -> which of them it is, or "" for somebody new
    is_somebody: Callable  # is_somebody(words, items, creatures, files, haks) -> whether they are about somebody: "an old guard with a spear", but not "a wolf cloak"
    lines_of: Callable     # lines_of(text, name) -> [a sentence for each person in it]. name: all of it is about this one, or ""
    told_of: Callable      # told_of(Person, the fields of the saved creature, files, haks, first) -> what it is now. first: what that begins with, if not that it was made
    beings: Callable       # beings(haks) -> a pattern of all that people and creatures are called
    another: Callable | None = None  # another(the fields of a blueprint, nth, haks, the files of the module) -> {field: value} that the nth copy of it in an area has of its own, such as another
    # head, sex or color of the clothes. nth: 1 for the second one. What they wear may name an item as a blueprint does, with those of its fields beside it that differ
    beside: Callable | None = None  # beside("her daughter", "with") -> "her daughter beside her": who belongs to the one before stays there, if nobody says where they are or what they do
    whom: Callable | None = None    # whom(["the king sits there", "a jester dances before him"]) -> the same lines, with "before the king": each of them is read alone later


FACE = ("Appearance_", "Color_", "Gender")  # the fields that tell one of a crowd from the next. A portrait or a hat may have come later


def broad(words):
    """How many meters the largest side on the ground has of what these words ask for, 0 if no library knows it"""
    return max((max(its[:2]) for maker in MAKERS if maker.size and (its := maker.size(words))), default=0)


def another(fields, nth, haks=(), files=None):
    """What the nth copy of somebody has of its own, see Folk.another, or {}. The game keeps the number of a head twice, in Appearance_Head and in xAppearance_Head, which holds more than 255 and
    counts where it is there: what a library says of the one is said of the other here. With the head of a man in the second a woman stands there without any"""
    own = FOLK[-1].another(fields, nth, haks, files or {}) if nth and FOLK and FOLK[-1].another else {}
    return own | {twin: type(fields[twin])(int(value)) for field, value in own.items() if (twin := f"x{field}") in fields and twin not in own}


def own_face(there, fields, haks=(), files=None):
    """What one more copy of somebody has of its own, among those who are there already: a crowd from one sentence has more than one face. fields: of the blueprint, files: those of the module
    -> {field: value}"""
    return another(fields, sum(str(one.get("TemplateResRef", "")).lower() == str(fields.get("TemplateResRef", "")).lower() for one in there), haks, files)


def face_given(copy, fields, haks=(), many=40):
    """Which number own_face had when it gave this copy its face, or 0: such a face follows its blueprint, and one that somebody chose by hand doesn't. Of several that fit it is the one that says most:
    the second of a crowd may be a woman and nothing else, and so is the eighth, with another head"""
    faces = ((nth, {field: value for field, value in another(fields, nth, haks).items() if field.startswith(FACE)}) for nth in range(1, many + 1))
    fit = [(len(face), -nth) for nth, face in faces if any(fields.get(field) != value for field, value in face.items()) and all(copy.get(field) == value for field, value in face.items())]
    return -max(fit)[1] if fit else 0


def folk():
    if not FOLK:
        raise ValueError("No library that is here makes people from a sentence. guide() lists what there is; edit_blueprint copies and changes any creature")
    return FOLK[-1]


class Giver(NamedTuple):
    """What a sentence about somebody may hold for a library: a spell they know, a people they belong to"""
    heard: Callable  # heard(line, haks) -> (the line without it, what it gives or None: something that can be compared)
    give: Callable   # give(the fields of their blueprint, to be changed, that gift, the files of the module, haks, their name) -> [what to say]. Asked for everybody, also without a gift
    told: Callable   # told(gift) -> "will know Bless" or "", for the preview
    named: Callable | None = None  # named(line, the names of all who are there) -> (whose name, what they get) of "give the guard a scar", or None
    before: Callable | None = None  # before(Person, that gift, their fields until now or None, bench.made_for(...)) -> (the Person, {file: bytes} for the hak, {blueprint: bytes} for the module,
    # [what to say]): what has to be there before they are made. Asked for everybody who is made or changed, also without a gift
    after: Callable | None = None  # after([(file name, that gift, their name, their fields before or None if they are new)], hak) -> [what to say]: what can only be done once they are there,
    # dressed and in their places, such as a picture of them. Asked once for all who were made or changed in a step
    seen: Callable | None = None  # seen(their fields as they would be, that gift, the scenes.Stage): lets the preview of a sentence show what only comes after: changes the fields, adds files to
    # stage.pictures.files. Asked for everybody, also without a gift
    needs: Callable | None = None  # needs(their fields) -> {file: bytes} that the module has to have for what stands in them, such as the script of an event. Asked after give, for everybody
    means: Callable | None = None  # means(line, haks) -> the line with what one of its words stands for, such as the horns of a people. Asked before any library hears it, for the horns may belong to another one


class Shape(NamedTuple):
    """What a library knows about bodies of their own for whole peoples"""
    heard: Callable  # heard(the name of the race, what is said about it) -> (that text without what tells of a body, what is meant: with .title, such as "the body of a lizard", and .shown, how
    # a sentence says it about somebody) or (the text, None)
    made: Callable   # made(what is meant or None for the bodies of the game, the name of the race, its row in racialtypes.2da, a bench as the library rules has: tables(name), change(name), find(file), files, haks)
    # -> [what to say]: its files and rows are on the bench then


class Thing(NamedTuple):
    """What a Maker made"""
    line: int      # which of the sentences it is for
    code: str
    title: str
    fresh: bool    # or it was there and got changed
    told: str      # what to say
    picture: object = None  # several in one: the first has it
    many: int = 1
    kind: str = "item"  # or "placeable", or "waypoint"
    room: float = 0.5   # m from its middle that it needs where it is placed
    film: object = None  # a picture of how it moves
    hint: str = ""      # how to change it, for the end of the answer


class Planner(NamedTuple):
    """What a library knows about places: which rooms belong into them, how they lie, and what stands there. land: a land.Land, plan: a plans.Plan, both are changed"""
    rooms: Callable      # rooms(land, words, box or None) -> what a plan has drawn, with rooms {number: tiles}, doors {tile: blueprint}, way_in, passages, kinds {number: with .said}, said [text], extras
    side: Callable       # side(words, tileset) -> how many tiles a side these rooms need. A ValueError if the words don't tell
    begun: Callable      # begun(work, name, tileset, width, height, rooms, mood) -> the same five after the name, with what was left open filled in, the mood it mostly has, [what was chosen]
    behind: Callable     # behind(work, name, area, called, tileset, rooms, mood) -> ([(tileset, width, height, rooms, mood)] of what may lie behind such a door, the tileset, [what is told])
    door: Callable       # door(called, tileset) -> the blueprint of the door that hangs there
    way_out: Callable    # way_out(tileset, group) -> the middle of the doorway that leads out of a building of one piece, in meters
    furnished: Callable  # furnished(plan, area, land) -> [what is told]: all rooms that were just planned
    fitted_out: Callable  # fitted_out(plan, area, words, where, anew) -> [what is told]: a room that is there
    kind: Callable       # kind(roles) -> "kitchen": what a room is in which these things stand, or ""
    like: Callable       # like(words) -> the same thing for all words that mean one kind of room, or None
    stands: Callable | None = None  # stands(plan, area, its .git, room, blueprint, how many, "wall", "corner", ... or "") -> ([(x, y, degrees from north)] where they stand well, the .git with them in it)
    whole: Callable = lambda name, tileset, rooms: rooms  # whole(name, tileset, rooms) -> these rooms with the one that makes such a building what it is: "a monastery, a library" has a chapel


def planner():
    if not PLANNERS:
        raise ValueError("No library that is here plans rooms. guide() lists what there is")
    return PLANNERS[-1]


class Wish(NamedTuple):
    """Somebody who shall do something in an area"""
    who: str  # the sentence, with what it does
    code: str = ""  # its blueprint, to put it there. Without one it is somebody who is there already
    many: int = 1
    title: str = ""
    spots: tuple = ()  # ((x, y), ...) if the user said where. A third number: turned so, for whoever stays where they stand
    entries: tuple = ()  # numbers in the Creature List, if they stand there already
    rooms: tuple = ()  # numbers of the rooms it is about, if the user said in which
    keeps: str = ""  # what somebody who stands there goes on doing by day, if only their night was spoken of
    leaves: str = ""  # why they have to be able to walk away: "somebody is followed". Then they aren't put on a stage


class Life(NamedTuple):
    """What a library knows about what people do in an area"""
    heard: Callable     # heard(lines, a name or "", the files of the module, the area that is meant, others that count, whether a line is about several) -> (the lines without what they do, and without
    # those that are only about somebody who is there, {number of such a line: Wish}, [(area, Wish) of those who are there])
    without: Callable   # without(line) -> the sentence without what somebody does
    lived: Callable     # lived(a jobs.Jobs of the open module, area, [Wish]) -> [what is told]: they get their places
    unbarred: Callable  # unbarred(a jobs.Jobs, *areas) -> [what is told]: these areas were just linked, so their doors lead somewhere
    asked: Callable = lambda lines: (lines, "")  # asked(lines) -> (the lines without the words that people shall have something to say, for whom: "all" of the area, "new" ones only, or "")
    voiced: Callable = lambda work, area, who, before: []  # voiced(a jobs.Jobs, area, that word, its .git before the call) -> [what is told]: who has no conversation gets one. All stand there already
    first: Callable = lambda who: who  # first(all the words for some people) -> the same, in which it may hide in signs from U+F0000 on what no other reader shall look at. It comes back in the lines for heard
    plain: Callable = lambda line: line  # plain(line) -> such a line in words again, for where nobody lives in an area
    seen: Callable = lambda entry, line: None  # seen(the fields of somebody who is only shown, such a line): writes what of it can be seen on them


def life():
    """None if no library that is here knows what people do"""
    return LIVES[-1] if LIVES else None


def aloud(code, fields, lines):
    """What somebody says in passing, spoken with their own voice -> {line: (name of its sound, its .wav)}. The first library that knows their voice gives it. Without one, or for somebody who has no voice,
    it is empty, and the words stand over their head without a sound. Whoever writes such lines asks this, and brings the sounds into the hak"""
    return next(filter(None, (one(code, fields, lines) for one in ALOUD)), {})


class Maker(NamedTuple):
    """What a library makes from a sentence, for make_thing, the preview, and what somebody wears. Those that are opened first are asked first"""
    claims: Callable  # claims(name or "", sentence, the files of the module) -> whether it makes this one
    made: Callable    # made([(name or "", sentence)], bench.made_for(...)) -> ({file: bytes} for the hak, {blueprint: bytes} for the module, [Thing])
    apart: bool = False  # "a sword and a shield" are two things of it. Else a sentence that it claims stays whole
    last: bool = False   # it gets what nobody else claims, and what is put together from parts: things that stand somewhere
    worn: Callable | None = None   # worn(phrase, the items of the palette, the files of the module, haks) -> ("left hand: " or "", the code of what is there already or "", the sentence for made), or None if
    # the toolset itself can do it. Without this one, claims is asked
    asked: Callable | None = None  # asked({setting: value} for an item, what is changed or "") -> (those of them that only a new look can give, the sentence for made) or None
    behind: Callable | None = None  # behind(name or "", sentence) -> what it goes by besides these words, such as the steps of a sculpture, or None. When that is another, the same words change what is shown
    lines: Callable | None = None  # lines(words) -> each thing of it in these words as a line for make_thing, or []: "a note on the map in the hall that says 'Hall', and one in the cellar that says 'Wine'" are two.
    # A library that has it and no tool also gets its words out of the calls of others, as with Tool.takes
    within: tuple = ()  # ("new_area",): only what these tools of the engine leave over. What nobody can wear is no thing that stands beside them
    size: Callable | None = None  # size(words) -> (wide, deep, high) in meters of what it would make of them, or None: what is large needs more than a spot on which somebody can stand


class Net(NamedTuple):
    """Something that only the user allows, with a line in permissions.txt"""
    line: str      # "start game server"
    about: str     # for that file, after "It may "
    question: str  # for the user. {words}: what the tool was given as words
    hosts: tuple = ()  # the only places online.fetch goes to for it
    who: str = "toolset-search/1.0"  # what it calls itself there: nothing about anybody
    instead: str = "what is known here"  # what the agent can go on with after a no


class Place(NamedTuple):
    """Scripts or tables that look_up looks through, or anything else that it can ask"""
    repository: str  # a folder in submodules
    inside: str
    kind: str        # .nss
    about: str
    answer: Callable | None = None  # instead of files: answer(text, haks, notes, data) -> what look_up says


class Library:
    def __init__(self, file, version, what, words="(?!)", parts=(), alive=(), online=None, places=None, settings=None, start="", rule="", needs=(), tries=(), traps=None, ahead_of=(), lends=None):
        self.folder = Path(file).resolve().parent
        self.name, self.version, self.what, self.words, self.parts, self.alive = self.folder.name, version, what, words, [list(part) for part in parts], [*alive]
        self.online, self.places, self.settings, self.tools = online or {}, places or {}, settings or {}, []  # settings: as settings.KNOWN
        self.tries = [*tries]  # [("a wish in plain words", {"what must be right then": check(old, new)})]: with them a local model proves that it can use this library, see local_agent/trials.py
        self.traps = traps or {}  # {"make_lantern": "where one goes wrong with this tool, and the way around"}: told with that tool only
        self.needs = tuple(needs)  # other libraries that it uses, by name. They are opened before it
        self.ahead_of = tuple(ahead_of)  # others that are opened only after it, if they are there: of words that both could hear in a sentence it gets the first look. Without it the alphabet decides
        self.lends = lends or {}  # {"make_system": a pattern}: which of its words need that tool of another library, in which it hangs something. Without it all of its words do
        self.hung = {}  # {"wardrobe.FINE": [what it put there]}, filled in by load: a plain word or pattern can't say itself whose it is, as a function can
        self.start, self.rule = start, rule  # its strongest tools: in a line of guide start, or a function that gives it or "", and in one that a local model hears in each talk
        self.guides = {path.stem: path for path in sorted((self.folder / "guides").glob("*.md"))}
        if not re.fullmatch(r"[a-z]\w{0,29}", self.name) or not re.fullmatch(r"\d+(\.\d+){1,2}", version):
            raise ValueError(f"A library has a simple name and a version such as 1.0, not {self.name!r} {version!r}")
        for pattern in (words, *self.lends.values(), *(said for _, said, *_ in self.parts)):
            re.compile(pattern)

    def tool(self, asks=(), always=False, tags=False, whole=False, doing="", less=(), sees=None, means=None, in_hak=False, looks=False, beside=False, without="", takes=None, adds=False, instead=False, onward=None, goes_by=None, places=None, ahead=None):
        def add(fn):
            self.tools.append(Tool(fn, asks, always, tags, whole, doing, tuple(less), sees, means, in_hak, looks, beside, without, takes, adds, instead, onward, goes_by, places, ahead))
            return fn
        return add

    def pages(self):
        """The names of its guides and study pages"""
        return {*self.guides, *(path.stem for path in (self.folder / "study").glob("*.md"))}

    def sheet(self, tool):
        """What a client learns about the library with each of its tools"""
        also = [one for one in SHELF.values() if any(HOOKS[hook].within == tool.do.__name__ for hook in one.hung)]
        words = "|".join(said for said in (self.words, *(one.lends.get(tool.do.__name__, one.words) for one in also)) if said != "(?!)") or self.words
        return {"aurora": {"library": self.name, "version": self.version, "what": self.what, "words": words, "guides": [guide for one in (self, *also) for guide in one.guides], "always": tool.always, "parts": self.parts, "alive": self.alive,
                           **{key: value for key, value in (("whole", tool.whole), ("doing", tool.doing), ("less", [*tool.less]), ("rule", self.rule), ("without", tool.without)) if value}}}


def of(fn):
    """The library that a function comes from, None: the engine"""
    home = Path(getattr(getattr(inspect.unwrap(fn), "__code__", None), "co_filename", "") or ".").resolve().parent
    return next((library for library in SHELF.values() if home.is_relative_to(library.folder)), None)


def from_there(entry, library):
    """Whether an entry that came into a hook while a library was opened is its own. An engine file that is imported just then hangs up its own functions, too"""
    does = [one for one in (entry if isinstance(entry, tuple) else (entry,)) if callable(one)]
    home = [Path(getattr(getattr(inspect.unwrap(one), "__code__", None), "co_filename", "") or ".").resolve() for one in does]
    return not does or any(path.is_relative_to(library.folder) for path in home)


def names_of(library):
    """Everything that may be there only once"""
    return {*(("tool", tool.do.__name__) for tool in library.tools), *(("guide", topic) for topic in library.guides), *(("permission", what) for what in library.online),
            *(("place", where) for where in library.places), *(("setting", name) for name in library.settings), *(("file", path.stem) for path in library.folder.glob("*.py") if path.stem != "library")}


def needs_of(path, word="needs"):
    """The libraries that a library.py names in needs=("sounds",), or with another word, read without running it"""
    calls = [node for node in ast.walk(ast.parse(path.read_text("utf-8"))) if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Library"]
    return [*next((ast.literal_eval(more.value) for call in calls for more in call.keywords if more.arg == word), ())]


def in_order(paths):
    """Each library behind those that it needs, and behind those that go ahead of it. In a circle the first one by name comes first, and then says what it lacks"""
    needs, out = {path: [] for path in paths}, []
    for path in paths:
        try:
            needs[path] += needs_of(path)
            for later in needs_of(path, "ahead_of"):
                needs.get(path.parents[1] / later / path.name, []).append(path.parent.name)
        except (SyntaxError, ValueError, TypeError):  # it says so when it is opened
            continue
    while needs:
        names = {path.parent.name for path in needs}
        out.append(next((path for path, some in needs.items() if not names & {*some}), next(iter(needs))))
        del needs[out[-1]]
    return out


def load(folder=FOLDER):
    """Opens what stands in that folder. A library with a fault is left out and named in BROKEN, and so is one that needs it"""
    home = Path(__file__).resolve().parent
    taken = {*(("file", path.stem) for path in home.glob("*.py")), *(("guide", path.stem) for path in home.glob("guides/*.md")), *(name for one in SHELF.values() for name in names_of(one))}
    for path in in_order(sorted(folder.glob("*/library.py"))):
        name = path.parent.name
        if name in SHELF:
            continue
        sys.path.append(str(path.parent))  # its files import each other by name
        hooked = {one: [*hook] for one, hook in HOOKS.items()}
        try:
            if lost := [one for one in needs_of(path) if one not in SHELF]:
                raise ValueError(f"it needs the library {' and '.join(lost)}, which isn't there" + "".join(f". {one}: {BROKEN[one]}" for one in lost if one in BROKEN))
            spec = importlib.util.spec_from_file_location(f"library_{name}", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            library = next((one for one in vars(module).values() if isinstance(one, Library)), None)
            if library is None:
                raise ValueError("its library.py makes no Library")
            if twice := names_of(library) & taken:
                raise ValueError(f"these are there already: {', '.join(' '.join(one) for one in sorted(twice))}")
        except Exception as err:
            sys.path.remove(str(path.parent))
            for one in [one for one, module in sys.modules.items() if path.parent in Path(getattr(module, "__file__", None) or "?").parents]:
                del sys.modules[one]  # half of a library is none
            for one, hook in HOOKS.items():  # and what it hung up is taken down again
                hook[:] = hooked.get(one, [])
            BROKEN[name] = f"{type(err).__name__}: {err}"
            print(f"The library {name} was left out: {BROKEN[name]}", file=sys.stderr)
            continue
        SHELF[name] = library
        settings.KNOWN.update(library.settings)  # whoever opens the shelf may ask for one of them, also a program that isn't the server
        library.hung = {one: more for one, hook in HOOKS.items() if (more := [entry for entry in hook[len(hooked.get(one, [])):] if from_there(entry, library)])}
        taken |= names_of(library)
    return SHELF


class Where(dict):
    """Where words belong that a tool of the engine could not use: {"area": .., and "x", "y", "next_to" if they were said}, as they go on to a library's tool. What else is known stands beside that"""
    tool = ""  # the tool of the engine that got them: "for level 5" is about the place in the words for new_area, and about nobody in those for make_person
    room = ""  # "the last chamber", "room 3", if it was called for one room
    before = ""  # what stood before these words in the same sentence: which room "there" and "the second one" are
    spoken = ""  # "the chamber", if those words spoke of it last, in what new_area got
    alone = False  # they are one thing by themselves: two ambushes in one sentence are two calls
    beside = ""  # what else they say about the mood of the place, which the engine does: "dim light" beside a sky of its own


def lines_of(words):
    """A sentence for make_thing as the library whose work it is would say it, one line for each thing, or these words"""
    return next((own for maker in MAKERS if maker.lines and (own := maker.lines(words))), [words])


def make_thing(**given):
    """The engine's tool, for a library that has none of its own"""
    return bench.then("make_thing", **given)


def makes(library):
    """[Tool]: make_thing as if it was the tool of a library that has none and knows its things in the words for others, see Maker.lines"""
    def tool(maker):
        def takes(pieces, where):
            if maker.within and getattr(where, "tool", "") not in maker.within:
                return None
            room = (where.room or where.spoken) if maker.within else ""  # "a chamber with nets": they hang there, and not where there is most room
            lines = [line for piece in pieces for line in maker.lines(f"{piece} in {room}" if room and not re.search(r"\bin (?:room \d|the )", piece, re.I) else piece)]
            return {"what": "\n".join(lines), **{key: where[key] for key in ("area", "x", "y", "next_to") if where.get(key) not in (None, "")}} if lines else None
        return Tool(make_thing, (), False, False, True, "", (), takes=takes)
    return [tool(maker) for maker in MAKERS if maker.lines and not library.tools and of(maker.made) is library]


def shared_out(pieces):
    """Words that the engine could not use go to the library that claims them. pieces: [(words, where)] -> ([(library, its tool, what it is called with, [the words])], [(words, the calls that would do it)]).
    If two claim the same words, none of them guesses. Words that nobody claims come with the call of a library that knows such words, or with none"""
    mine, open_ = {}, []
    for piece, where in ((piece, where if isinstance(where, Where) else Where(where)) for piece, where in pieces):
        some = [(library, tool, given) for library in SHELF.values() for tool in (*library.tools, *makes(library)) if (given := claimed(tool, piece, where))]
        if len(some) == 1:
            library, tool, given = some[0]
            mine.setdefault((library.name, tool.do.__name__, str({key: where.get(key) for key in ("area", "x", "y", "next_to") if key in given}), len(mine) if where.alone else -1), (library, tool, where, []))[3].append(piece)
        elif some:
            open_.append((piece, [ownscripts.in_words(tool.do.__name__, given) for _, tool, given in some]))
        else:
            open_.append((piece, [near for near in map(lambda library: near_call(library, piece), SHELF.values()) if near][:1]))
    return [(library, tool, tool.takes(words, where), words) for library, tool, where, words in mine.values()], open_


def claimed(tool, piece, where):
    """What it would be called with for these words, or None"""
    try:
        return tool.takes and tool.takes([piece], where)
    except (ValueError, KeyError, OSError):  # a game without its tables, or a level of 900: what the engine made stays all the same
        return None


def near_call(library, words):
    """The call of a library that knows such words, "" if it knows none of them"""
    if part := next((part for part in library.parts if re.search(part[1], words, re.I)), None):
        return part[2]
    tool = next((tool for tool in library.tools if tool.whole or tool.sees), None)
    name = tool.do.__name__ if tool else next((HOOKS[hook].within for hook in getattr(library, "hung", ()) if HOOKS[hook].within), "")
    return f"{name}(the user's words)" if name and re.search(library.words, words, re.I) else ""


def shown():
    """The tools that preview can show"""
    return [tool for library in SHELF.values() for tool in library.tools if tool.sees]


def called(name):
    return next(tool for library in SHELF.values() for tool in library.tools if tool.do.__name__ == name)


def guides():
    """{topic: its file}"""
    return {topic: path for library in SHELF.values() for topic, path in library.guides.items()}


def listed():
    """A line for each guide of a library, for the list of all guides"""
    lines = [f"   - {', '.join(library.guides)}: {library.what}" for library in SHELF.values() if library.guides]
    return "\n".join([*lines, *(f"   - (The library {name} has a fault and was left out: {why})" for name, why in BROKEN.items())])


def strongest():
    """The lines of the libraries for the tools that one should know from the beginning"""
    lines = [library.start() if callable(library.start) else library.start for library in SHELF.values()]
    return "\n".join(f"   - {line}" for line in lines if line)


# In which tools a library works that hangs something there, for who()
WITHIN = {"shelf.MAKERS": "make_thing, make_person", "shelf.GIVERS": "make_person", "shelf.SHAPES": "make_rule", "shelf.PLANNERS": "new_area, shape_terrain, furnish", "shelf.FOLK": "make_person, place", "shelf.LIVES": "make_person, link_areas",
          "tilebook.ABOUT": "describe_tileset", "compiler.HINTS": "make_script, compile_script", "compiler.AFTER": "make_script, compile_script", "compiler.READS": "make_script, compile_script, verify_script", "wardrobe.FINE": "make_person", "wardrobe.CUTS": "make_person",
          "jobs.FINISHES": "new_area, furnish", "jobs.ALIKE": "new_area", "jobs.MORE": "new_area", "jobs.TALKS": "write_conversation", "jobs.LACKS": "review_area", "lookup.FINDS": "look_up", "lookup.ALIKE": "look_up", "lookup.MEETS": "look_up", "reference.ALSO": "look_up", "reference.MEANT": "read_script", "skills.KEEPERS": "save_note",
          "store.ABOUT": "store", "paintbox.MORE": "make_thing"}


def who(engine):
    """Who does what, made from what the libraries say about themselves. engine: the tools of the engine that make something, in their order"""
    lines = ["# Who does what", "First the engine makes the area, the ground, people and things, then libraries add to it. Call the tools in that order. If one comes too early, or a sentence holds the work of another one, they hand it on by "
             "themselves, within the same call. An answer names what nobody could use after LEFT OVER.", "", "## The engine", ", ".join(engine), "", "## The libraries"]
    for library in SHELF.values():
        tools = [tool.do.__name__ + (" (what stands in the area comes first)" if tool.adds else "") + (" (also gets its words out of other calls)" if tool.takes else "") for tool in library.tools]
        inside = [*dict.fromkeys(name for hook in library.hung for name in (WITHIN.get(hook) or HOOKS[hook].within).split(", ") if name)]
        lines.append(f"- {library.name}: {library.what}. " + ". ".join([*([f"Tools: {', '.join(tools)}"] if tools else []), *([f"Works by itself within {', '.join(inside)}"] if inside else [])]) + ".")
    return "\n".join([*lines, *(f"- {name} has a fault and was left out: {why}" for name, why in BROKEN.items())])


def without_notes(text):
    """A guide without the line that is for the wiki"""
    return re.sub(r"\A(?:<!--.*?-->\s*)+", "", text, flags=re.S)


if __name__ == "__main__":  # new NAME, check [NAME]: see shelving.py, which takes the shelf by its own name
    import shelving
    sys.exit(shelving.main(sys.argv[1:]))
