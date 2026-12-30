"""Nothing new without a look: a wish is played through here first, by the same rules as in the toolset, but on files that exist nowhere else. So the user sees all of it, a hall with its king, his
servants, what they wear and say, before anything is made, and says yes once. What can't work is told within seconds.

OnStage stands where the driver of the toolset would, and Staged where its jobs would (jobs.Jobs). The tools and the libraries don't notice, they only find a module as it would be then. What only the
toolset's windows can do raises Later. A Rehearsal keeps the calls of one wish, for make_it to do them in earnest. Which tools are shown first, and when a yes is needed, stands in aurora_mcp.py."""
import contextlib
import copy
import io
import itertools
import json
import re
from typing import NamedTuple

import colortext
import creatures
import gfftree
import growing
import hakbox
import hanging
import palette
import plans
import ratings
import wardrobe
from jobs import ENDINGS, Jobs, copies_in, followed, full_names, names_of
from module_check import LISTS, digest, load_gff, packed
from nwn import gff
from nwn.types import FileMagic

FEW = 3  # so many known things may be put down without showing them first: "a barrel next to the well"
NAMES = itertools.count(1)
strict = False  # whether a fault in a tool's own code ends its call, instead of being told: in paper.py
PAUSE = 240  # seconds without a call, after which a yes no longer counts: whatever comes then is another wish
# What of a blueprint is seen: the beginnings of its fields
SEEN = {".utc": ("Appearance_Type", "Phenotype", "Gender", "Portrait", "BodyPart_", "xBodyPart", "ArmorPart_", "Color_", "Wings", "Tail", "Equip_ItemList", "VisTransform"),
        ".uti": ("BaseItem", "ModelPart", "xModelPart", "ArmorPart_", "xArmorPart", "Cloth", "Leather", "Metal"), ".utp": ("Appearance", "VisTransform"), ".utd": ("Appearance", "GenericType", "VisTransform")}
HEED = "Tell the user: "  # so begins a line of an answer that the user has to know before they say yes, such as whose work it is. The page shows it, too
# How the answers of tools are said while nothing is made
INSTEAD = ((r"\b(?:OK, made|Made|OK), (?:and )?saved: |\b(?:OK, made|Made) and saved: |\bOK, saved: ", "Shown: "), (r" and saved, nothing more to do\b", ""), (r"\b(?:Set and saved|Linked and saved)\b", "Set"),
           (r"\bSaved (?=[\w'\"]+:)", "Shown: "), (r"\bis saved, with\b", "is ready, with"), (r"(?m)^(?:Made|Changed) (?=[^\n]*?, blueprint \w+|the \w+ [A-Z])", "Shown: "), (r"\bPlaced in (?=\w)", "In "),
           (r"(?m)^Taken: (\d+ files) are in the saved module\.", r"\1 would come."))


class Later(AttributeError):
    """Only the toolset's own windows can do this. It is done with the rest, after the yes. An AttributeError, so that "is there such a thing?" is answered with no"""


def later_in(err):
    """The Later behind an error, or None"""
    while err and not isinstance(err, Later):
        err = err.__cause__ or err.__context__
    return err


class News(NamedTuple):
    areas: tuple  # file names of the areas whose ground, light or things are others now, the one that was named or is new first
    looks: tuple  # files of the blueprints that look new or other than before
    placed: int   # how many things were put down or changed
    ground: bool  # an area is new, or its ground or light changed
    unknown: bool = False  # something is in it that nobody can have seen before: a blueprint, an area, or files for a hak

    def __bool__(self):
        """Whether it is worth a look before it is made"""
        return bool(self.looks) or self.ground or self.placed > FEW


def news(before, after, first="", like=""):
    """What is to be seen between two states of a module, {file: bytes} each -> News. first: the area that was named. like: the file that a new blueprint is a copy of"""
    changed, looks, areas, placed, ground, unknown = [name for name, data in after.items() if before.get(name) != data], [], {}, 0, False, False
    for name in changed:
        area, ending, old = name[:-4], name[-4:], before.get(name)
        if ending in (*SEEN, ".are"):
            unknown = unknown or not old
        if ending in SEEN:
            old = old or before.get(like if like[-4:] == ending else "")
            looks += [name] if not old or look_of(ending, old) != look_of(ending, after[name]) else []
        elif ending == ".are" and (not old or drawn(old, UNSEEN) != drawn(after[name], UNSEEN)):
            areas[area] = bool(old)
            ground = ground or not old or drawn(old) != drawn(after[name])
        elif ending == ".git":
            areas.setdefault(area, f"{area}.are" in before)
            placed += put_down(old, after[name])
    return News(tuple(sorted(areas, key=lambda one: (one != first, areas[one]))), tuple(looks), placed, ground, unknown)


def with_models(new, for_hak, belong, changed):
    """The News with what goes into a hak: nobody has seen that, even if the module itself only gets one thing more. A thing that is made once more keeps its row in the table, so nothing in its blueprint tells that it
    looks other. for_hak: the files that are other than before, belong: {blueprint: [the files that were made with it]}, changed: {file: bytes} of the wish so far, whose areas are drawn already"""
    again = [file for file, its in belong.items() if file not in new.looks and for_hak.intersection(its)]
    where = [file[:-4] for file, data in changed.items() if file.endswith(".git") and file[:-4] not in new.areas and any(bytes([len(file_[:-4])]) + file_[:-4].encode("latin1") in data for file_ in again)]
    return new._replace(looks=(*new.looks, *again), areas=(*new.areas, *where), unknown=new.unknown or bool(for_hak))


def look_of(ending, data):
    return sorted((key, repr(value)) for key, value in load_gff(data)[0].items() if key.startswith(SEEN[ending]))


UNSEEN = "Comments", "LoadScreenID"  # of the file of an area: a picture of it is the same with others. What players see while it loads is shown by whoever makes it


def drawn(data, but=("Name", "Tag", *UNSEEN, "Expansion_List", "Version", "ID", "Creator_ID")):
    """The ground, the light and the weather of an area"""
    return sorted((key, repr(value)) for key, value in load_gff(data)[0].items() if key not in but)


def put_down(before, after):
    """How many things stand in an area anew or otherwise"""
    things = lambda data: [repr(entry) for key, rows in load_gff(data)[0].items() if key.endswith("List") for entry in rows] if data else []
    old, new = things(before), things(after)
    for one in old:
        if one in new:
            new.remove(one)
    return len(new)


class Rehearsal:
    """One wish. number: of its preview, front: the area that is open"""
    def __init__(self, number, module, front=""):
        self.number, self.module, self.front = number, module, front
        self.steps, self.unseen = [], set()  # [[tool, what it is called with]] as make_it does them, and the numbers of those that nobody could show
        self.calls = []  # those of the steps that a script can repeat, as save_skill wants them
        self.changes, self.files, self.over = {}, {}, ""  # {file: bytes} of the module, as far as they are other than its saved ones, and for haks. over: see OnStage.added
        self.last, self.when = [], 0.0  # what was placed last, and when the last step came
        self.undone = {}  # {file name: plans.Undone} of its people
        self.gifts = []  # [(file name, what each library gives to them, their name)], see aurora_mcp.gifted
        self.starts = {}  # {new area: where players would begin}, see plans.Plan.entry: only while it is planned one knows its way in
        self.rooms = {}  # {new area: {number of a room: its tiles}} as they were told to the user, see Jobs.as_told
        self.by_hand = set()  # the numbers of the steps that can only be done one by one: they need a window of the toolset, or change the module while nobody has it open
        self.into, self.stamp = set(), {}  # the names of the haks that its steps write into, and what these were like then, see stamp_of
        self.belong = {}  # {blueprint: [the files for the hak that were made with it]}, see guests.at_home
        self.words = []  # what each step said
        self.behind = {}  # {number of a step: what the makers went by besides its words}, see shelf.Maker.behind
        self.base = ""  # the digest of the module's files that all of it stands on
        self.heed = []  # what the user has to know before they say yes, see HEED
        self.pages = []  # [(title, scene)] that its last step has made itself, see OnStage.pages
        self.scenes = {}  # {what it shows: the id of its newest scene on the page}
        self.earlier = None  # the same without its last step: whoever draws that one makes it once more, and there it isn't made yet

    def twin(self):
        """The same once more, to go on with it while this one stays as it is"""
        other = copy.copy(self)
        vars(other).update({name: copy.copy(value) for name, value in vars(self).items() if isinstance(value, (list, dict, set))})
        return other

    def keeps(self, step, before, stage, last, unseen=False, words=()):
        """step: [tool, what it was called with], before: the files of the module when it began, unseen: whether nobody could show it, words: what it said"""
        self.earlier = None  # not a chain of all that was
        self.earlier = self.twin()
        self.steps.append(step)
        self.unseen |= {len(self.steps)} if unseen else set()
        new = {name: data for name, data in stage.check.kept.items() if before.get(name) != data}
        hak, for_hak = str(step[1].get("hak") or "my_things").lower(), {name for name, data in stage.files.items() if self.files.get(name) != data}
        if unseen or stage.alone or for_hak - stage.for_hak or not all(self.comes_in(name, stage.check.kept) for name in new) or for_hak and {hak} | self.into != {hak}:
            self.by_hand.add(len(self.steps))
        if for_hak and hak not in self.into:
            self.into.add(hak)
            self.stamp |= stamp_of([hak])
        self.changes |= new
        self.base = stage.check.baseline
        self.words.append([*words])
        self.heed += [one for line in words if line.startswith(HEED) and (one := line.removeprefix(HEED)) not in self.heed]
        for code, undone in stage.plan.undone.items():  # who is changed once more still has to climb the levels of the first time
            had = self.undone.get(code)
            self.undone[code] = undone if not had else plans.Undone(had.classes, had.left | undone.left, undone.climb or had.climb, had.puts | undone.puts, had.dyes | undone.dyes,
                                                                    undone.said if undone.climb else had.said | undone.said, had.was or undone.was)  # new levels add to what was said before them
        self.gifts += stage.gifts
        self.pages = [*stage.pages]
        planned = getattr(stage.plan.shaped, "way_in", None)  # an area that was all wall gets its rooms in a later step, and only that one knows the way in
        for area in [name[:-4] for name in new if name.endswith(".are") and (planned or name not in before)]:
            stage.plan.starts.pop(area, None)  # as the step before saw it
            self.starts[area] = stage.plan.entry(area)
        self.rooms |= {area: its for area, its in stage.rooms.items() if f"{area}.are" in new}
        self.files, self.over, self.last, self.front, self.belong = {**stage.files}, stage.over, last, stage.front, self.belong | stage.belong

    @staticmethod
    def comes_in(name, files):
        """Whether the toolset takes such a file into an open module, see Jobs.brought. A script needs its compiled one, unless it is only a part of others"""
        if name.endswith(".nss"):
            return f"{name[:-4]}.ncs" in files or not re.search(rb"\b(?:void\s+main|int\s+StartingConditional)\s*\(", files[name])
        return name[-4:] in (".are", ".git", ".gic", ".utc", ".uti", ".utp", ".utd", ".ute", ".utm", ".uts", ".utt", ".utw", ".dlg", ".ncs", ".jui", ".itp", ".jrl")

    def about(self, given, before, after):
        """Whether a call has to do with what is only shown so far: it changed files of that, or names an area of it"""
        areas = {name[:-4]: str(load_gff(data)[0].get("Name", "")) for name, data in self.changes.items() if name.endswith(".are")}
        said = json.dumps(given, ensure_ascii=False).lower()
        return any(before.get(name) != after.get(name) for name in self.changes) or any(re.search(rf"\b{re.escape(word.lower())}\b", said) for pair in areas.items() for word in pair if word)

    def makes(self, name):
        """Whether a blueprint of this name is only shown so far, by its file name or the one people see"""
        said = str(name or "").strip().lower()
        return any(said in (file[:-4], *names_of(load_gff(data)[0])) for file, data in {**self.files, **self.changes}.items() if file[-3:] in ENDINGS.values())

    def has_area(self, name):
        """The number of the step that makes the new area of this name, or 0"""
        return next((n for n, (tool, given) in enumerate(self.steps, 1) if tool == "new_area" and one_name(given["name"], name)), 0)

    def its_haks(self):
        """The names of the haks that its steps write into"""
        return {str(given.get("hak") or "my_things").lower() for _, given in self.steps} if self.files else set()

    def told(self, last=False):
        """Its steps in few words, each with its number. last: only the newest"""
        said = [f"{in_short(tool, given)}{' (nothing to see, it is done after the yes)' if n in self.unseen else ''}" for n, (tool, given) in enumerate(self.steps, 1)]
        return said[-1] if last else "; ".join(f"{n}. {one}" for n, one in enumerate(said, 1))

    def without(self, which):
        """The steps that stay if the user doesn't want these: "2", "2 and 3", "4-6", "all", or words such as "the guards". ValueError if none is meant"""
        which = str(which).lower()
        numbers = {n for a, b in re.findall(r"(\d+)(?:\s*(?:-|to)\s*(\d+))?", which) for n in range(int(a), int(b or a) + 1)}
        words = [word.rstrip("s") for word in re.findall(r"[a-z]{3,}", which) if word not in ("the", "and", "step", "steps", "with", "without")]
        gone = {n for n, (tool, given) in enumerate(self.steps, 1) if n in numbers or not numbers and (words == ["all"] or words and all(re.search(rf"\b{re.escape(one)}", f"{tool} {given}".lower()) for one in words))}
        if not gone:
            raise ValueError(f"No step of preview {self.number} is meant by {which!r}. It has: {self.told()}")
        return [step for n, step in enumerate(self.steps, 1) if n not in gone]


def stamp_of(names):
    """The state of these haks: once another one wrote into them, the numbers of new heads and looks may be taken"""
    return {name: (path.stat().st_mtime_ns, path.stat().st_size) if (path := hakbox.hak_path(name)).is_file() else None for name in names}


def same(step, tool, given):
    """Whether a call does the same step as this one, perhaps another way: the same tool, for the same name or, if it has none, the same place"""
    had = step[1]
    key = next((key for key in ("name", "who", "speaker", "area") if had.get(key) and given.get(key)), "")
    alike = one_name if key == "name" else lambda one, other: code_of(one) == code_of(other)  # what is said of somebody may go on in other words
    return step[0] == tool and (not key or alike(had[key], given[key])) and (tool != "store" or had == given)  # another part of another module is no other way to the same


def code_of(name):
    """The file name that a new area of this name gets, if nothing else has it"""
    return whole_code(name)[:16]


def whole_code(name):
    return re.sub(r"\W", "", palette.plain(str(name)).lower())


def one_name(one, other):
    """Whether both are the same name, or one is the file name of the other. The third floor of a tower took the place of the second, for "Wizard's Tower, Level 2" and "Level 3" begin with
    the same sixteen letters"""
    return whole_code(one) in (whole_code(other), code_of(other)) or code_of(one) == whole_code(other)


def in_short(tool, given):
    """A call as one says it: "new area Castle Dining Hall" """
    what = next((str(given[key]) for key in ("who", "what", "of", "name", "area", "title", "base") if isinstance(given.get(key), str) and given[key].strip()), "")
    if tool == "place":
        what = ", ".join(str(thing.get("what")) for thing in given.get("things") or ())
    if tool == "install_custom_content":  # only an .erf that goes into the module is a step
        tool, what = "take", str(given.get("source"))
    if tool in ("make_person", "make_thing") and given.get("name"):
        what = f"{given['name']}, {what}"
    tool = given.get("do") or tool if tool == "store" else tool
    what, area = " ".join(re.sub(r"[\n;]+", ", ", what).split()), given.get("area") or given.get("speaker") or ""
    return f"{tool.replace('make_', '').replace('_', ' ')} {what if len(what) < 90 else what[:87] + '...'}" + (f" ({area})" if area and area != what else "")


earnest = False


@contextlib.contextmanager
def in_earnest():
    """Meanwhile what is played is made at once, so the tools say what they always say"""
    global earnest
    before, earnest = earnest, True
    try:
        yield
    finally:
        earnest = before


def as_shown(text):
    """What a tool answers, honest about that nothing is made yet"""
    if earnest:
        return text
    for said, instead in INSTEAD:
        text = re.sub(said, instead, text)
    return text


class Shown(plans.Kept):
    """The files of a module as it would be. own: as it is, so that what is new since the last save is what is only shown. hak: what is only shown of its hak, {name: bytes}"""
    def __init__(self, files, own, hak=None):
        super().__init__(files)
        self.own, self.hak, self.listed = own, {} if hak is None else hak, {}

    baseline = property(lambda self: digest(self.own))

    def files(self):
        """The toolset lists a new blueprint in its palette, whether it lies in the module or in its hak. So here it is listed, too: whoever looks for a thing by its name finds it there"""
        kinds = {ending: kind for kind, ending in ENDINGS.items()}
        new = {name: data for name, data in {**self.hak, **self.kept}.items() if name[-3:] in kinds and name not in self.own}
        if self.listed != (now := {name: id(data) for name, data in new.items()}):
            self.listed = now
            for ending in {name[-3:] for name in new}:
                there = {row["resref"].lower() for row in palette.rows(kinds[ending], self.own)}  # a thing of the hak that is changed is listed already
                self.list_in(f"{palette.FILES[kinds[ending]]}palcus.itp", [load_gff(data)[0] for name, data in new.items() if name.endswith(ending) and name[:-4] not in there])
        return super().files()

    def list_in(self, file, things):
        """Puts these into a folder of their own in one palette"""
        root, kind = load_gff(self.own[file]) if file in self.own else (gff.Struct(plans.NOBODY), FileMagic(b"ITP "))
        rows = [gff.Struct(0, NAME=gff.CExoString(next(iter(full_names(one)), str(one["TemplateResRef"]))), RESREF=gff.ResRef(str(one["TemplateResRef"])),
                           **({"CR": gff.Float(one["ChallengeRating"])} if "ChallengeRating" in one else {})) for one in things if one.get("TemplateResRef")]
        root["MAIN"] = gff.List([*root.get("MAIN", []), gff.Struct(0, NAME=gff.CExoString("New"), LIST=gff.List(rows))])
        out = io.BytesIO()
        gfftree.write(out, root, kind)
        self.kept[file] = out.getvalue()


class NoWindow:
    """Stands where the toolset's windows would be"""
    def __getattr__(self, name):
        raise Later(name)


class Reads:
    """What is known on this computer, from its skills.Memory: notes, and clicks that were recorded. Nothing that happens on the stage is a proof, and nothing of it is kept"""
    def __init__(self, memory):
        self.skills, self.notes, self.catalog = memory.skills, memory.notes, memory.catalog

    def mark_verified(self):
        pass


class OnStage(plans.Still):
    """Stands where the driver of the toolset would. own: {file: bytes} of the module, haks: its haks, one: the Rehearsal that begins there, folder: for files on the way, memory: what is known,
    rooms: the numbers that the rooms of its areas were given"""
    halted, opening, started, half = False, "", None, None
    unmoved = Jobs.unmoved  # what the editor of this module can't move, see there

    def __init__(self, one, own, haks, tileset, folder, memory, rooms=()):
        super().__init__(own)
        hak = {**one.files}
        self.check = Shown({**own, **one.changes}, own, hak)
        self.files, self.haks, self.over, self.module, self.front, self.log_file = hak, [*haks], one.over, one.module, one.front, folder / "log"
        self.desktop, self.news, self.replaced, self.memory, self.gifts = NoWindow(), [], set(), Reads(memory), []
        self.alone = False  # whether the step does more than the stage can hold, so that it has to be done by itself
        self.steps = one.steps  # those of the wish before this one
        self.pages = []  # [(title, its scene)] of what a tool wants to be read before the yes, besides the areas and looks that are drawn by themselves
        self.for_hak, self.belong = set(), {}  # the names of the files that a tool wants in the hak and nowhere else: after the yes all of them are written at once. And see Rehearsal.belong
        self.plan = plans.Plan(haks=[self.over, *haks] if self.over else haks, tileset=tileset, driver=self)
        self.plan.starts = {**one.starts}  # the rooms are only known in the step that planned them, and later ones ask where players come in
        self.rooms = {**rooms, **one.rooms}

    def added(self, files, blueprints=None):
        """What a tool made. files: for a hak. One with a new name that isn't there stands above the others then: who read them and kept that reads them anew -> [what to say of what stands there]"""
        before = {name: self.check.kept[name] for name in blueprints or () if name in self.check.kept}
        for name, data in before.items():
            if b"<c" in data:
                root, kind = load_gff(blueprints[name])
                if colortext.kept(root, load_gff(data)[0]):
                    blueprints = {**blueprints, name: packed(root, kind)}
        self.check.kept |= blueprints or {}
        copies, said = followed(self.check.kept, before)
        self.check.kept |= copies
        if files:
            self.files.update(files)
            self.for_hak |= {*files}
            self.belong |= {name: [*files] for name in blueprints or ()}
            self.over = f"seen_{next(NAMES)}"
            self.plan.its_haks = (self.over, *self.haks)
        return said

    def front_area(self):
        return self.front

    def show_area(self, area):
        self.front = area

    def nothing_to_save(self, *_):
        return True


class Staged(Jobs):
    """The jobs of the toolset on the files of a plan. What its windows would do is written by the plan"""
    planned = property(lambda self: self.its.planned)
    dyes = {}  # what is written here has its colors already, so nobody looks after them in a window
    compiled_later = True

    def __init__(self, plan):
        super().__init__(plan.drv, plan.tileset, None)
        self.its, self.unmoved = plan, plan.drv.unmoved

    def do(self, name, **data):
        raise Later(name)

    def by_plan(self, name, *given, **more):
        self.its.made, self.its.notes = self.made, []
        out = getattr(self.its, name)(*given, **more)
        self.made, self.notes, self.shaped = self.its.made, self.notes + self.its.notes, self.its.shaped
        return out

    def plan(self):
        return self.its

    def entry(self, area):
        return self.its.entry(area)

    def brought(self, plan, show="", signed=False):
        self.drv.front = show or self.drv.front
        return []

    def haks(self):
        return self.its.haks()

    def nothing(self, *_, **__):
        """There is no window that could wait, and nothing to save"""
    any_area = saved = waiting = stumbled = view = put_right = as_wanted = nothing

    def bring_in(self, more=None):
        self.by_plan("bring_in", more)

    def keep_journal(self, data):
        self.bring_in({"module.jrl": data})

    def imported(self, files, *_, **__):
        self.drv.check.kept |= files

    def while_closed(self, files, gone=()):
        self.imported(files)
        for name in gone:
            self.drv.check.kept.pop(name, None)
        self.drv.alone = self.drv.alone or bool(gone)  # only what came is handed on from here, and what went would stay

    def people(self, wanted, look=True, more=None):
        out = self.by_plan("people", wanted)
        self.bring_in(more)
        return out

    def shape(self, area, steps, plan_only=False):
        area, what = self.area(area), steps[0].get("do")  # by its title, too. Another tileset may have its ground at another height
        comes = what in ("size", "tileset") and self.start_in(area) and (what == "tileset" or growing.carries(str(steps[0].get("what") or ""), self.land(area).size))
        said = self.by_plan("shape", area, steps, plan_only)
        if comes:
            self.drv.alone = True  # the start location comes along, and that stands in the file of the module
        return said

    def shape_as(self, area, goal, notes, plan_only=False):
        return self.by_plan("shape_as", area, goal, notes, plan_only)

    def build(self, *given):
        return self.by_plan("build", *given)

    def put_down(self, *given):
        return self.by_plan("put_down", *given)

    def outlined(self, *given):
        return self.by_plan("outlined", *given)

    def link(self, area, tag, to_area, to_tag, door=None):
        self.by_plan("link", area, tag, to_area, to_tag)

    def start_at(self, area, x, y, facing=0.0):
        raise Later("where players begin")  # which stands in the file of the module, and is painted in the toolset

    def renew(self, before, kind="creature"):
        if kind != "creature" and any(its == kind and str(one.get("TemplateResRef") or one.get("ResRef") or "").lower() in before for name, data in self.drv.check.files().items() if name.endswith(".git") for its, one in copies_in(load_gff(data)[0])):
            self.drv.alone = True  # the toolset's own Update Instances does that
        return self.anew(before) if kind == "creature" else []  # what they carry is only a name in here

    # ---- settings of something that stands there: "find_object" is where it stands, and the two windows for it write it there ----
    def find_object(self, area, tag):
        """By its number in the list, for two may stand on one spot, such as a candle on a table"""
        _, rows, entry = self.one_of(area, tag)
        return [area, rows, load_gff(self.drv.check.kept[f"{area}.git"])[0][rows].index(entry)], None

    def rewritten(self, path, how):
        """Lets how(entry) change the fields of what stands there"""
        area, rows, n = path
        root, kind = load_gff(self.drv.check.kept[f"{area}.git"])
        how(root[rows][n])
        self.its.kept(f"{area}.git", root, kind)

    def locate(self, area, kind, path, number, values, at, near=0.005):
        x, y = (float(values.get(side, now)) for side, now in zip("xy", at))
        turn = self.bearing(area, kind, values["facing"], (x, y)) if "facing" in values else None
        high = float(values["z"]) + self.on_ground(area, x, y) if "z" in values else None
        self.rewritten(path, lambda entry: plans.moved(entry, x, y, high, turn, values, self.notes))

    def by_file(self, *_):
        """All of it is, in edit"""
        return False

    def edit(self, path, values, save=False, number=None, puts=None, worn=None, climb=None, **_):
        """Writes what one sees of it, its tag and its conversation, and what hangs on it. All else is for the toolset"""
        simple, files, haks = {"Tag": gff.CExoString, "Conversation": gff.ResRef}, self.files(), self.haks()
        fields, variables, left = hanging.taken(LISTS.get(path[1], ""), {name: value for name, value in values.items() if name not in simple})
        unseen = []

        def changed(entry):
            nonlocal left
            entry |= {name: kind(str(values[name])) for name, kind in simple.items() if name in values}
            self.notes += [line for line in hanging.hang(entry, fields, variables) if " stays at " in line]
            if "Appearance_Type" in entry and (left or puts):
                wishes, seen = left, (*SEEN[".utc"], "FirstName", "LastName")
                write = lambda wishes, climb=None, puts={}: creatures.written(gff.Struct(entry.struct_id, **entry), FileMagic(b"UTC "), str(entry["TemplateResRef"]), wishes, climb, puts,
                                                                              lambda name: wardrobe.blueprint(name, files, haks), files, haks)
                data, left = write(wishes, climb, {slot: row and row["resref"] for slot, row in (puts or {}).items()})
                if wishes:
                    was, now = (load_gff(write(some)[0])[0] for some in ({}, wishes))
                    if any(value != was.get(name) for name, value in now.items() if not name.startswith(seen)):
                        unseen.extend(name for name in wishes if name not in left)  # a feat, their strength, their side: written() has them, and here they would be lost
                entry |= {name: value for name, value in load_gff(data)[0].items() if name.startswith(seen) or puts and name == "FeatList"}  # whoever gets a sword can hold it
            plans.has_them(LISTS.get(path[1], ""), left)
            if climb:
                ratings.risen(entry, [(number, level) for _, number, level in climb.levels], ratings.of(haks, files))
        self.rewritten(path, changed)
        self.bring_in()
        if left or climb or unseen:  # the toolset's own window gives the levels. The step once counted as done here, and nobody got them
            raise Later(", ".join([*left, *unseen, *(["levels"] if climb else [])]))
        return [f"{name} {value}" for name, value in values.items()] + [f"{slot}: {row['path'][-1] if row else 'nothing'}" for slot, row in (puts or {}).items()]
