"""What the toolset's windows for settings have in them, as fields of a file: how each setting is called there, which field it goes into, and how that is written. So whoever changes a module without
windows (byfiles.py) takes the same names and the same words, "Medium" or "Spike Trap, Minor", and refuses the same nonsense.

    KINDS["door"]                                                {tab: {setting: Setting}}
    now("door", fields, On(files, haks))                         [(tab, setting, Asks, what it is now)]: what a window shows of it
    set_in("door", fields, {"Locked": "yes"}, On(files, haks))   changes the fields -> what was set, as the jobs tell it. All of it or nothing
    closed("door", fields, On(files, haks))                      what the toolset does to them besides, when somebody closes the window with OK

The names were read out of the toolset's windows, and what goes where out of the game's own files and of modules that the toolset saved. Engine."""
import difflib
import re
from typing import NamedTuple

import find_game  # noqa: F401  (must come before nwn.environ is used)
from nwn import gff
from nwn.gff import Byte, Dword, Float, Int, Short, Word

import colortext
import creatures
import hakbox
import hanging
import module_check
import moods
import palette
import scriptsets
import tongues
import whole
from terrain import found_file

NOBODY = 0xFFFFFFFF
YES, NO = ("true", "yes", "on", "1", "x"), ("false", "no", "off", "0", "")
NOTHING = ("", "none", "nothing", "no", "null", "-")
WIDE = 10            # squares of a bag or of a page of a shop, from the left to the right
PAGE = {"0": 0, "1": 4, "2": 2, "3": 3, "4": 1}  # StorePanel of baseitems.2da: the number of the page of a shop where the toolset puts it
MOST = 24            # names that an answer lists when none fits


class Setting(NamedTuple):
    field: str
    how: object      # how(what was said, On, all fields, this field) -> its value, or a Fields
    also: tuple = ()  # what people and the toolset's own controls call it besides


class Fields(dict):
    """What a setting does to several fields. None takes one out"""


class Asks(NamedTuple):
    """What a window shows for a setting (panels.py), beside how it is written"""
    kind: str         # tick; one: only one of its group is in; number; text: a line; long: many of them; list: one of those there are; several: some of them; color; variables;
    #                   things: what lies in there, with the name of the setting that puts something in, and the one that takes it out
    now: object       # now(fields, field, on) -> what it is, as how() takes it back
    more: dict = {}   # low, high, step: of a number. rows(on): [(value, [its names])] of a list, table: under which name it is asked for once. hints(on): what fits. gone: the setting that takes out. group: of a "one"


def asked(how, kind, now, **more):
    """Says of a way to write a setting how a window asks for it"""
    how.asks = Asks(kind, now, more)
    return how


class On:
    """Where something is set: a module with its haks. notes: what the user should hear about it, though it is done"""
    def __init__(self, files, haks=()):
        self.files, self.haks, self.notes = files, tuple(haks), []

    def has(self, *names):
        """Whether the module, one of its haks or the game has one of these files"""
        for name in names:
            if name in self.files:
                return True
            try:
                return bool(found_file(name, self.haks))
            except ValueError:
                continue
        return False

    def many(self, table):
        """How many rows a table has. In a made-up game it may be missing"""
        try:
            return len(hakbox.read_table(table, self.haks)[0].rows)
        except ValueError:
            return 0

    def rows(self, table, *columns):
        """[(number of the row, its names)] of a table, the text of a number too"""
        rows = hakbox.read_table(table, self.haks)[0]
        at = [rows.column(name) for name in columns if name.lower() in [one.lower() for one in rows.columns]]
        say = lambda cell: (palette.text_of(int(cell)) or "") if str(cell).isdigit() else str(cell or "").replace("_", " ")
        return [(n, names) for n, row in enumerate(rows.rows) if (names := [text for spot in at if (text := say(row[spot]))])]


def plain(name):
    """As names are compared: small letters and digits"""
    return re.sub(r"[\W_]", "", str(name)).lower()


def pick(said, rows, what="one", numbers=True):
    """The number of the row that is meant: by its name, by its number, or by words that only one has. rows: [(number, [its names])]. numbers=False: "3" is "+3" and never the row 3"""
    text, wish = str(said).strip(), plain(said)
    if numbers and (number := re.fullmatch(r"(?:row\s*)?(\d+)", text, re.I)):
        if int(number[1]) in dict(rows):
            return int(number[1])
        raise ValueError(f"there is no row {number[1]}")
    if (same := next((n for n, names in rows if wish and wish in map(plain, names)), None)) is not None:
        return same
    words = re.findall(r"[^\W_]+", text.lower())
    begins = [rf"\b{re.escape(word)}" + (r"(?!\d)" if word[-1].isdigit() else "") for word in words]  # "5/-" is not the 50 / -
    near = {names[0]: n for n, names in reversed(rows) if words and any(all(re.search(one, name.lower()) for one in begins) for name in names)}
    if len(near) == 1:
        return next(iter(near.values()))
    all_of_them = list(dict.fromkeys(names[0] for _, names in rows))
    alike = list(near) or (all_of_them if len(all_of_them) <= MOST else difflib.get_close_matches(text, all_of_them, 12, 0.4))
    raise ValueError(f"{'several fit' if near else f'there is no {what}'.replace(' one', '')} {text!r}. " + (f"There are: {'; '.join(alike[:MOST])}" if alike else f"There are {len(all_of_them)}, such as {'; '.join(all_of_them[:12])}"))


# ---- how something is written ------------------------------------------------------------------
def whole_number(fields, field, _):
    return int(fields.get(field, 0) or 0)


def its_words(fields, field, _):
    return str(fields.get(field, "")).replace("\r\n", "\n")


def in_lines(value):
    """A text that people read, with its lines, also one that is only a number of the game's own list"""
    if not isinstance(value, gff.CExoLocString):
        return ""
    key = tongues.main(value)
    return colortext.read(key and tongues.read(value.entries[key], key) or palette.text_of(int(value.strref) & NOBODY)).replace("\r\n", "\n")


def yes(said, *_):
    if (text := str(said).strip().lower()) in YES:
        return Byte(1)
    if text in NO:
        return Byte(0)
    raise ValueError(f"it is either yes or no, not {said!r}")


def no(said, *_):
    """The file has the opposite of what the window asks"""
    return Byte(1 - yes(said))


def number(kind, low, high, times=1):
    """times: the file has a finer measure, such as thousandths of a second"""
    def how(said, *_):
        try:
            value = float(str(said).strip().replace(",", "."))
        except ValueError:
            raise ValueError(f"it is a number, not {said!r}") from None
        if not low <= value <= high:
            raise ValueError(f"it goes from {low:g} to {high:g}, not {value:g}")
        if kind is not Float and value * times != int(value * times):
            raise ValueError(f"it is a whole number, not {value:g}")
        return kind(value * times if kind is Float else int(value * times))

    def now(fields, field, _):
        value = round(float(fields.get(field, 0) or 0) / times, 3)
        return int(value) if value == int(value) else value
    return asked(how, "number", now, low=low, high=high, step=0.1 if kind is Float or times > 1 else 1)


def text(said, *_):
    """What only builders read. The toolset ends a line of it as Windows does, and one of what players read with a mere line feed"""
    return gff.CExoString("\r\n".join(str(said).splitlines()))


def tag(said, *_):
    """The toolset's window leaves out signs and blanks, too"""
    if len(plain_tag := re.sub(r"\W", "", str(said), flags=re.ASCII)) > 32:
        raise ValueError(f"a tag has at most 32 letters, digits and _, and {plain_tag} has {len(plain_tag)}")
    return gff.CExoString(plain_tag)


def words(said, on, fields, field):
    """What people read. In a module of several languages the others stay as they are, and so does the number of a text of the game, as in the toolset: the game shows it only where there are no words"""
    return tongues.say(fields.get(field), said)


def in_tongue(how, number):
    """The same for one of its other languages, such as "Name in German". how: what sets the main words. its hears(said, on) is what there is to say of any words"""
    def other(said, on, fields, field):
        getattr(how, "hears", lambda *_: None)(said, on)
        return tongues.say(fields.get(field), said, number)
    other.turn = LAST
    return other


def paragraphs(said, on, fields, field):
    """The same for what is longer than a line"""
    return words(said, on, fields, field)


def named(ending, *endings, what="script", maker="write_script"):
    """The name of a file. It may be made afterwards, so it is only said if there is none"""
    def how(said, on, *_):
        name = str(said).strip().lower()
        name = name.rpartition(".")[0] if name.endswith((ending, *endings)) else name
        if name in NOTHING:
            return gff.ResRef("")
        if not re.fullmatch(r"\w{1,16}", name, re.ASCII):
            raise ValueError(f"the name of a {what} has 1 to 16 letters, digits and _, and {said!r} hasn't")
        if not on.has(*(f"{name}{one}" for one in (ending, *endings))):
            on.notes.append(f"There is no {what} {name} yet: {maker} makes it")
        return gff.ResRef(name)
    return asked(how, "text", its_words, table=what, most=16)


script, talk = named(".ncs", ".nss"), named(".dlg", what="conversation", maker="write_conversation")


def hangs(said, on, fields, field):
    """A script at an event. If one of ours is there that runs what stood there before it, it stays, see module_check.hung"""
    if stays := module_check.hung(fields, field, str(script(said, on, fields, field))):
        on.notes.append(stays)
    return fields[field]


hangs.asks = script.asks


def row(kind, table, *columns):
    """The number of a row, by the name that the toolset shows for it"""
    return asked(lambda said, on, *_: kind(pick(said, on.rows(table, *columns))), "list", whole_number, table=table, rows=lambda on: on.rows(table, *columns))


def one_of(kind, *names):
    """names: in the order of their numbers, "party|party protected" has two"""
    rows = [(n, name.split("|")) for n, name in enumerate(names)]
    return asked(lambda said, *_: kind(pick(said, rows)), "list", whole_number, rows=lambda on: rows)


def only(**fields):
    """One of several buttons of which only one is in. fields: what it stands for"""
    def how(said, *_):
        if not yes(said):
            raise ValueError("say which of its kind shall be chosen instead, not only that this one isn't")
        return Fields(fields)
    return asked(how, "one", lambda now, *_: all(str(now.get(name, "" if isinstance(value, str) else 0)) == str(value) for name, value in fields.items()), group=next(iter(fields)))


def bit(number, on=True):
    """A part of a number in which each bit says something. on: whether yes sets it"""
    def how(said, _, fields, field):
        now = int(fields.get(field, 0))
        return Dword(now | number if bool(yes(said)) is on else now & ~number)
    return asked(how, "one", lambda fields, field, _: bool(whole_number(fields, field, _) & number) is on, group=f"bit {number}")


def several(how, *others):
    """The same number for other fields, too: hit points are there twice"""
    def both(said, on, fields, field):
        value = how(said, on, fields, field)
        return Fields({field: value, **{name: value for name in others}})
    both.asks = how.asks
    return both


def folder(kind):
    """Where the palette shows it: "Containers & Switches", or "NPCs > Dwarves" """
    def how(said, on, *_):
        path = [part.strip().lower() for part in str(said).split(">") if part.strip()]
        there = palette.folders(kind, on.files, on.haks)
        hits = [number for where, number in there.items() if path and [part.lower() for part in where][-len(path):] == path]
        if len(hits) != 1:
            raise ValueError(f"{'several folders of the palette are' if hits else 'no folder of the palette is'} called {said!r}. There are: {'; '.join(' > '.join(where) for where in there)}"
                             + ("" if hits else f'. edit_blueprint("folder: {said}", "{kind}", {{"New": true}}) makes a new one'))
        return Byte(hits[0])
    paths = lambda on: {number: " > ".join(where) for where, number in palette.folders(kind, on.files, on.haks).items()}
    return asked(how, "list", lambda fields, field, on: paths(on).get(int(fields.get(field, -1)), ""), rows=lambda on: [(path, [path]) for path in paths(on).values()], table=f"folders of {kind}")


def side(kind):
    names = lambda on: creatures.factions(on.files)
    return asked(lambda said, on, *_: kind(creatures.side_of(said, on.files)), "list", lambda fields, field, on: dict(enumerate(names(on))).get(int(fields.get(field, 0)), ""),
                 rows=lambda on: [(name, [name]) for name in names(on)])


def picture(said, on, *_):
    return Fields(PortraitId=Word(creatures.picture_row(said, on.haks)[0]), Portrait=None)


def picture_called(name, on):
    """The number of a portrait with this name in portraits.2da, or None"""
    return whole.picture_called(name, on.haks)


def shape_of_thing(said, on, _, field):
    """How a placeable looks. It gets the picture of its new look with it, as in the toolset: a barrel that becomes a chest is no barrel in a conversation any more"""
    n, rows = pick(said, on.rows("placeables", "StrRef", "Label")), hakbox.read_table("placeables", on.haks)[0]
    its = picture_called(f"{rows.rows[n][rows.column('ModelName')]}_", on)
    return Fields({field: Dword(n)}, **({} if its is None else {"PortraitId": Word(its), "Portrait": None}))


def linked(said, on, fields, field):
    """The tag of the door or the waypoint on the other side. Which of them it is, the areas say"""
    goal, there = str(tag(said)), {}
    for name, data in on.files.items():
        if name.endswith(".git"):
            its = module_check.load_gff(data)[0]
            there |= {str(one.get("Tag", "")).lower(): number for number, key in ((2, "WaypointList"), (1, "Door List")) for one in its.get(key, ())}
    if goal and goal.lower() not in there:
        on.notes.append(f"No door and no waypoint has the tag {goal} yet")
    return Fields({field: gff.CExoString(goal), "LinkedToFlags": Byte(there.get(goal.lower(), int(fields.get("LinkedToFlags", 0)) or 1) if goal else 0)})


def variables(said, on, fields, field):
    """"nForm = 1, sTreasure = 'Chief', nOld = none": these are set or taken away, and the others stay. What each of them is: hanging.meant, as for a thing that stands in an area"""
    values = {}
    for part in re.findall(r"(?:'[^']*'|\"[^\"]*\"|[^,;\n'\"]|(?<=\w)'(?=\w))+", str(said)):
        name, sign, value = (one.strip() for one in part.partition("="))
        if not sign or not re.fullmatch(r"[^\s=]{1,32}", name):
            raise ValueError(f"{part.strip()!r} is no variable. Write nDoor = 1, sName = 'Bob', fPrice = 1.5, nOld = none")
        values[name] = hanging.meant(value, name)
    on.notes += hanging.slips(values)
    new = gff.Struct(0, **fields)
    module_check.with_variables(new, values)
    return Fields(VarTable=new.get("VarTable"))


def its_picture(fields, _, on):
    """The number of its portrait. Older files only have the name"""
    if "PortraitId" in fields:
        return int(fields["PortraitId"])
    return picture_called(str(fields.get("Portrait", "")).lower().removeprefix("po_"), on) or 0


def tags_to_go(on):
    """The tags of all doors and waypoints of the module"""
    return sorted({str(one.get("Tag", "")) for name, data in on.files.items() if name.endswith(".git") for key in ("WaypointList", "Door List") for one in module_check.load_gff(data)[0].get(key, ())} - {""})


asked(yes, "tick", lambda fields, field, _: bool(whole_number(fields, field, _)))
asked(no, "tick", lambda fields, field, _: not whole_number(fields, field, _))
asked(text, "long", its_words)
line = asked(lambda said, *_: text(said), "text", its_words)  # the same for what is only a few words
asked(tag, "text", its_words, most=32)
asked(words, "text", lambda fields, field, _: in_lines(fields.get(field)), colors=True)  # players read it, so it may have colors
asked(paragraphs, "long", words.asks.now, colors=True)
asked(picture, "list", its_picture, table="portraits", rows=lambda on: [(0, ["None"]), *(row for row in on.rows("portraits", "BaseResRef") if row[0])])
asked(shape_of_thing, "list", whole_number, table="placeables", rows=lambda on: on.rows("placeables", "StrRef", "Label"))
asked(linked, "text", its_words, hints=tags_to_go, most=32)
asked(variables, "variables", lambda fields, *_: [[str(one["Name"]), one["Value"] if isinstance(one["Value"], (int, float)) else str(one["Value"])] for one in fields.get("VarTable", ())])


# ---- what somebody carries, a chest holds and a shop sells -----------------------------------------
LEFT = r"\s*\(([^()]*)\)\s*$"


def of_many(name, rows, many):
    """pick for things, of which people say "3 torches" and "5 rubies" """
    ways, first = [name, *(name[:-len(end)] + new for end, new in (("s", ""), ("es", ""), ("ies", "y"), ("ves", "f")) if many and name.lower().endswith(end))], None
    for way in ways:
        try:
            return pick(way, rows, "item")
        except ValueError as err:
            first = first or err
    raise first


def things_in(said, on):
    """"Torch x2, nw_it_mpotion001 (infinite)" -> [(file name, its fields, how many, {words in brackets})]"""
    out, rows = [], None
    for part in filter(None, (one.strip() for one in re.split(r"[;,\n](?![^()]*\))", str(said)))):
        marks = {one.strip().lower() for one in re.split(r"[;,]", found[1])} if (found := re.search(LEFT, part)) else set()
        name = re.sub(LEFT, "", part).strip()
        many = re.search(r"\s+[x*]\s*(\d{1,3})$", name) or re.match(r"(\d{1,3})\s*(?:x\s+|\s)(?=\D)", name)
        name = (name[:many.start()] + name[many.end():]).strip() if many else name
        rows = palette.rows("item", on.files, on.haks) if rows is None else rows
        code = name.lower().removesuffix(".uti")
        if not (re.fullmatch(r"\w{1,16}", code) and on.has(f"{code}.uti")):
            code = rows[of_many(name, [(n, [one["path"][-1], " ".join(reversed(one["path"]))]) for n, one in enumerate(rows)], bool(many))]["resref"].lower()
        out.append((code, module_check.load_gff(on.files.get(f"{code}.uti") or found_file(f"{code}.uti", on.haks)[0])[0], int(many[1]) if many else 1, marks))
    return out


def laid(entries, on):
    """Gives each entry its place in the bag, from the left to the right and then further down, so that nothing lies on anything. entries: [(its entry, the fields of the item)]"""
    base = hakbox.read_table("baseitems", on.haks)[0]
    size = lambda item: [max(1, int(cell)) if str(cell := base.rows[int(item["BaseItem"])][base.column(name)] if int(item["BaseItem"]) < len(base.rows) else "").isdigit() else 1 for name in ("InvSlotWidth", "InvSlotHeight")]
    taken, out = set(), []
    for n, (entry, item) in enumerate(entries):
        wide, high = size(item)
        spot = next(((x, y) for y in range(10000) for x in range(WIDE - wide + 1) if not any((x + a, y + b) in taken for a in range(wide) for b in range(high))), (0, 0))
        taken |= {(spot[0] + a, spot[1] + b) for a in range(wide) for b in range(high)}
        out.append(gff.Struct(n, **{**entry, "Repos_PosX": Word(spot[0]), "Repos_Posy": Word(spot[1])}))
    return gff.List(out)


def its_things(entries, on):
    """[(entry, the fields of the item)] of what is there already. In an area an entry is the item itself"""
    find = whole.finder(on.files, on.haks)
    return [(entry, item) for entry in entries if (item := entry if "BaseItem" in entry else find(f"{str(entry.get('InventoryRes') or entry.get('TemplateResRef') or '').lower()}.uti")) is not None]


def code_in(entry):
    return str(entry.get("InventoryRes") or entry.get("TemplateResRef") or "").lower()


def by_name(codes, kind, on):
    """{file name: how things_in finds it again}: by the name that people see, if that leads to it, else by the name of its file"""
    first, names = {}, {}
    for row in palette.rows(kind, on.files, on.haks):
        code, name = row["resref"].lower(), row["path"][-1]
        first.setdefault(plain(name), code)
        names.setdefault(code, name)
    return {code: name if first.get(plain(name := names.get(code, ""))) == code and not re.search(r"[,;()\n]", name) else code for code in codes}


def lying(entries, on):
    """What lies in a bag, a chest or on a page of a shop: [[file name, its name, how many, small words]]"""
    out, codes = {}, by_name({code_in(one) for one in entries}, "item", on)
    for one in entries:
        name, code = creatures.called(one), code_in(one)
        marks = [word for word, field in (("infinite", "Infinite"), ("drops", "Dropable")) if int(one.get(field, 0))]
        key = code, name or codes.get(code) or code, *marks
        out[key] = out.get(key, 0) + max(1, int(one.get("StackSize", 1)))
    return [[code, name, many, marks] for (code, name, *marks), many in out.items()]


def bag(add=False, gone=False, box=False):
    """All that somebody carries or a chest holds, what comes into it, or what goes. A blueprint only names it. box: it may be a word about whether there is one at all"""
    def how(said, on, fields, field):
        if box and str(said).strip().lower() in (*YES, *NO):
            return Fields(HasInventory=yes(said), **({} if yes(said) else {"ItemList": None}))
        has = its_things(fields.get("ItemList", ()), on) if add or gone else []
        said = "" if str(said).strip().lower() in NOTHING else said
        for code, item, many, marks in things_in(said, on):
            if gone:
                for _ in range(many if re.search(r"\d", str(said)) else len(has)):
                    has = has[:at] + has[at + 1:] if (at := next((n for n, (entry, _) in enumerate(has) if code_in(entry) == code), None)) is not None else has
                continue
            own = {"Dropable": Byte(1)} if marks & {"drops", "drop", "dropable", "droppable"} else {}
            has += [(gff.Struct(0, InventoryRes=gff.ResRef(code), **own), item)] * many
        return Fields(ItemList=laid(has, on) if has else None, **({"HasInventory": Byte(1)} if box else {}))
    if box and not add:
        return asked(how, "tick", lambda fields, *_: bool(int(fields.get("HasInventory", 0))))
    return asked(how, "things", lambda fields, _, on: lying(fields.get("ItemList", ()), on), table="item", gone="Remove Items") if add else how


def shop(add=False, gone=False):
    """The wares of a shop, each on the page where the toolset puts its kind. "Torch (infinite)" never runs out"""
    def how(said, on, fields, field):
        base = hakbox.read_table("baseitems", on.haks)[0]
        page_of = lambda item: PAGE.get(str(base.rows[int(item["BaseItem"])][base.column("StorePanel")]), 1)
        pages = {number: its_things(next((page.get("ItemList", ()) for page in fields.get("StoreList", ()) if page.struct_id == number), ()), on) if add or gone else [] for number in range(5)}
        for code, item, many, marks in things_in("" if str(said).strip().lower() in NOTHING else said, on):
            has = pages[page_of(item)]
            if gone:
                has[:] = [one for one in has if code_in(one[0]) != code]
                continue
            own = {"Infinite": Byte(1)} if marks & {"infinite", "endless", "unlimited", "always"} else {}
            has += [(gff.Struct(0, InventoryRes=gff.ResRef(code), **own), item)] * (1 if own else many)
        return Fields(StoreList=gff.List([gff.Struct(number, **({"ItemList": laid(has, on)} if has else {})) for number, has in pages.items()]))
    return asked(how, "things", lambda fields, _, on: lying([one for page in fields.get("StoreList", ()) for one in page.get("ItemList", ())], on), table="item", gone="Remove Items",
                 marks=["infinite"]) if add else how


def kinds_of_items(other):
    """What a shop doesn't buy, or the only things it buys: "Longsword, Ring". The other list goes, for the toolset has only one of them, and two buttons that say which it is"""
    def how(said, on, fields, field):
        if str(said).strip().lower() in YES:
            return Fields({field: gff.List(fields.get(field) or fields.get(other) or ()), other: gff.List([])})
        rows = on.rows("baseitems", "Name", "label")
        those = [] if str(said).strip().lower() in NOTHING else [pick(part.strip(), rows, "kind of item") for part in str(said).split(",") if part.strip()]
        return Fields({field: gff.List([gff.Struct(97869, BaseItem=Int(n)) for n in those]), other: gff.List([])})
    rows = lambda on: on.rows("baseitems", "Name", "label")
    return asked(how, "several", lambda fields, field, on: [dict(rows(on)).get(int(one["BaseItem"]), [""])[0] for one in fields.get(field, ())], table="baseitems",
                 rows=lambda on: [(names[0], names) for _, names in rows(on)])


def beasts(said, on, fields, field):
    """Who comes in an encounter: "Goblin, nw_goblinchief (single)" """
    rows, out = palette.rows("creature", on.files, on.haks), []
    for part in filter(None, (one.strip() for one in str(said).split(","))):
        alone, name = re.search(r"\(\s*(?:single|once|unique|one)\b[^()]*\)\s*$", part), re.sub(LEFT, "", part).strip()
        code = name.lower() if re.fullmatch(r"\w{1,16}", name) and on.has(f"{name.lower()}.utc") else rows[pick(name, [(n, [one["path"][-1]]) for n, one in enumerate(rows)], "creature")]["resref"].lower()
        its = module_check.load_gff(on.files.get(f"{code}.utc") or found_file(f"{code}.utc", on.haks)[0])[0]
        out.append(gff.Struct(0, Appearance=Int(int(its.get("Appearance_Type", 0))), CR=Float(float(its.get("ChallengeRating", 0))), ResRef=gff.ResRef(code), SingleSpawn=Byte(bool(alone))))
    return gff.List(out)


def heard(said, on, *_):
    """The sounds that such a thing plays: "as_cv_bell1, as_cv_bell2" """
    names = [] if str(said).strip().lower() in NOTHING else [name.strip().lower().removesuffix(".wav") for name in str(said).split(",") if name.strip()]
    if wrong := [name for name in names if not re.fullmatch(r"\w{1,16}", name)]:
        raise ValueError(f"{', '.join(wrong)} is no name of a sound. find_sounds lists them")
    on.notes += [f"There is no sound {name} in the module's haks or the game: find_sounds lists them" for name in names if not on.has(f"{name}.wav")]
    return gff.List([gff.Struct(0, Sound=gff.ResRef(name)) for name in names])


def hours(said, *_):
    """When it plays: always, day, night, or "20 to 5" """
    if (word := str(said).strip().lower()) in (often := {"always": 3, "all": 3, "day": 1, "night": 2}):
        return Fields(Times=Byte(often[word]), Hours=Dword(0))
    those = set()
    for part in str(said).split(","):
        if not (found := re.fullmatch(r"\s*(\d{1,2})(?::00)?(?:\s*(?:-|to|until)\s*(\d{1,2})(?::00)?)?\s*", part)) or max(int(one or 0) for one in found.groups()) > 24:
            raise ValueError(f"say always, day, night, or hours such as '20 to 5' or '8, 12', not {said!r}")
        begin, end = int(found[1]) % 24, int(found[2] or int(found[1]) + 1) % 24
        those |= {hour % 24 for hour in range(begin, end if end > begin else end + 24)}
    return Fields(Times=Byte(0), Hours=Dword(sum(1 << hour for hour in those)))


def at_hour(hour):
    """One of the 24 ticks for the hours at which it plays"""
    def how(said, on, fields, _):
        now = int(fields.get("Hours", 0))
        return Fields(Times=Byte(0), Hours=Dword(now | 1 << hour if yes(said) else now & ~(1 << hour)))
    return how  # a window with the setting Hours needs no 24 ticks


def its_hours(fields, *_):
    """The same words that hours() reads"""
    if word := {3: "always", 1: "day", 2: "night"}.get(int(fields.get("Times", 0))):
        return word
    those = {hour for hour in range(24) if int(fields.get("Hours", 0)) >> hour & 1}
    begins = [hour for hour in sorted(those) if (hour - 1) % 24 not in those]
    until = lambda hour: next(n for n in range(hour + 1, hour + 25) if n % 24 not in those) % 24
    return "0 to 24" if len(those) == 24 else ", ".join(f"{hour} to {until(hour)}" for hour in begins)


def difficulty(said, on, *_):
    rows = hakbox.read_table("encdifficulty", on.haks)[0]
    n = pick(said, on.rows("encdifficulty", "STRREF", "LABEL"))
    return Fields(DifficultyIndex=Int(n), Difficulty=Int(int(rows.rows[n][rows.column("VALUE")])))


def trigger(said, *_):
    number = pick(said, [(0, ["Generic"]), (1, ["Area Transition"]), (2, ["Trap"])])
    return Fields(Type=Int(number), TrapFlag=Byte(number == 2), **({"Cursor": Byte(1), "HighlightHeight": Float(2)} if number == 1 else {}))


def without(field, usual):
    """A tick that says whether there is such a thing at all. The file has -1 where there is none"""
    return asked(lambda said, on, fields, _: Fields({field: Int(-1) if not yes(said) else Int(usual) if int(fields.get(field, -1)) < 0 else fields[field]}),
                 "tick", lambda fields, *_: int(fields.get(field, -1)) >= 0)


def twice(field, value):
    """The shape of a part of an item. Since there are more than 255 of them it stands in the file a second time, and this one counts"""
    return {field: Byte(value & 255), f"x{field}"[:16]: Word(value)}


def shaped(fields, field):
    """The number of a shape, from where it stands since there are more than 255 of them, or from its old place"""
    return int(fields.get(f"x{field}"[:16], fields.get(field, 0)))


def haft(color=False):
    """The shape or the color of a part of a weapon: both stand in one number"""
    def how(said, on, fields, field):
        shape, its = divmod(int(fields.get(f"x{field}", fields.get(field, 11))), 10)
        value = int(number(Int, 1, 9 if color else 6552)(said))
        return Fields(twice(field, shape * 10 + value if color else value * 10 + its))
    return asked(how, "number", lambda fields, field, _: divmod(shaped(fields, field), 10)[color], low=1, high=9 if color else 6552, step=1)


def piece(*fields, least=0):
    """The shape of a whole item, or of a part of an armor. The toolset's own list says "Part 003" to such a one, and so does modelbox.piece_fields"""
    return asked(lambda said, *_: Fields({name: value for field in fields for name, value in twice(field, int(number(Int, least, 65535)(str(said).removeprefix("Part ")))).items()}),
                 "number", lambda now, *_: shaped(now, fields[0]), low=least, high=65535, step=1)


def sky(said, on, fields, _):
    """A light scheme: what it says about light, fog and weather, and lights that it deals to the tiles by chance, as in the toolset"""
    n = pick(said, on.rows("environment", "STRREF", "LABEL"))
    lights = moods.scatter(n, range(len(fields.get("Tile_List", ()))), str(fields.get("ResRef", "")), on.haks)
    tiles = gff.List([gff.Struct(tile.struct_id, **{**tile, **{f"Tile_{part}": Byte(row) for part, row in zip(("MainLight1", "MainLight2", "SrcLight1", "SrcLight2"), lights[at])}})
                      for at, tile in enumerate(fields.get("Tile_List", ()))])
    return Fields({name: type(whole.ARE[name])(value) for name, value in moods.scheme(n, on.haks).items()}, LightingScheme=Byte(n), Tile_List=tiles)


def generic_door(said, on, *_):
    return Fields(GenericType=None, GenericType_New=Dword(pick(said, on.rows("genericdoors", "Name", "Label"))), Appearance=Dword(0))


def map_note(said, on, fields, field):
    return Fields(MapNote=words(said, on, fields, "MapNote"), HasMapNote=Byte(bool(str(said))), MapNoteEnabled=Byte(bool(str(said))))


def always_again(said, *_):
    return Fields(Respawns=Int(-1 if yes(said) else 0))


def movie(said, *_):
    return gff.ResRef(str(said).strip()[:16])


def talk_table(said, *_):
    return gff.CExoString("" if str(said).strip().lower() in NOTHING else re.sub(r"\.tlk$", "", str(said).strip(), flags=re.I))


asked(generic_door, "list", lambda fields, *_: int(fields.get("GenericType_New", fields.get("GenericType", 0))), table="genericdoors", rows=lambda on: on.rows("genericdoors", "Name", "Label"))
asked(map_note, "text", words.asks.now, colors=True)
asked(always_again, "tick", lambda fields, *_: int(fields.get("Respawns", 0)) == -1)
asked(movie, "text", its_words, most=16)
asked(talk_table, "text", its_words)
asked(beasts, "things", lambda fields, field, on: [[code, names.get(code) or code, 1, ["single"] if int(one.get("SingleSpawn", 0)) else []]
                                                  for names in ({row["resref"].lower(): row["path"][-1] for row in palette.rows("creature", on.files, on.haks)},)  # not by_name: five of them are called Goblin, and the file is sent back
                                                  for one in fields.get(field, ()) for code in (code_in(one) or str(one["ResRef"]).lower(),)], table="creature", marks=["single"], whole=True)
asked(heard, "long", lambda fields, field, _: ", ".join(str(one["Sound"]) for one in fields.get(field, ())))
asked(hours, "text", its_hours)
asked(difficulty, "list", whole_number, rows=lambda on: on.rows("encdifficulty", "STRREF", "LABEL"))
asked(trigger, "list", whole_number, rows=lambda on: [(0, ["Generic"]), (1, ["Area Transition"]), (2, ["Trap"])])
asked(sky, "list", whole_number, rows=lambda on: on.rows("environment", "STRREF", "LABEL"), table="environment")


def in_the_air(name):
    """The setting of an area's light, fog or weather that is called so in the window behind Customize Environment, or None"""
    field_of = {control: field for field, control in moods.WINDOW.items()}

    def how(said, on, fields, _):
        control, value = moods.control(name, said)
        if control.startswith("rb"):
            return only(DayNightCycle=Byte(control == "rbDayNightCycle"), IsNight=Byte(control == "rbAlwaysNight"))(said)
        field = field_of[control]
        if control.startswith("p"):
            if not (color := re.fullmatch(r"#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})", value.strip(), re.I)):
                raise ValueError(f"{said!r} is no color. Say it as #RRGGBB")
            return Fields({field: Dword(moods.packed([int(part, 16) for part in color.groups()]))})
        if control.startswith("xb"):
            return Fields({field: yes(value)})
        if control == "cbSkyBox":
            return Fields({field: Byte(pick(value, on.rows("skyboxes", "LABEL")))})
        return Fields({field: number(type(whole.ARE[field]), *BOUNDS.get(field, (0, 100)))(value)})
    try:
        known = moods.control(name, "0")
    except ValueError:  # a color that is none: so it is one of its colors
        known = True
    return Setting("", how) if known else None


BOUNDS = {"FogClipDist": (0, 1000), "WindPower": (0, 2)}


def seen_in_the_air(label):
    """Such a setting with how a window asks for it"""
    one, control = in_the_air(label), moods.LABELS[label.lower()]
    field = next((field for field, its in moods.WINDOW.items() if its == control), "")
    how = lambda *given: one.how(*given)  # one of its own, for what is said of it below
    if control.startswith("rb"):
        cycle, night = control == "rbDayNightCycle", control == "rbAlwaysNight"
        asked(how, "one", lambda fields, *_: bool(int(fields.get("DayNightCycle", 0))) == cycle and (cycle or bool(int(fields.get("IsNight", 0))) == night), group="DayNightCycle")
    elif control.startswith("p"):
        asked(how, "color", lambda fields, *_: moods.shown(int(fields.get(field, 0))))
    elif control.startswith("xb"):
        asked(how, "tick", lambda fields, *_: bool(int(fields.get(field, 0))))
    elif control == "cbSkyBox":
        asked(how, "list", lambda fields, *_: int(fields.get(field, 0)), rows=lambda on: on.rows("skyboxes", "LABEL"))
    else:
        low, high = BOUNDS.get(field, (0, 100))
        asked(how, "number", lambda fields, *_: int(float(fields.get(field, 0))), low=low, high=high, step=1)
    return Setting(field, how)


# ---- the windows -------------------------------------------------------------------------------
def events(names):
    """"OnOpen", or "OnClose=OnClosed" where the file calls it otherwise, or "OnUnLock=OnUnlock|OnUnlocked" with what people say besides"""
    those = [(label, *field.split("|")) for label, _, field in (one.partition("=") for one in names.split())]
    return {label: Setting(field or label, hangs, tuple(also)) for label, field, *also in those}


def scripts(names):
    """The events of a tab of their own, with a set of scripts for all of them, see scriptsets.py"""
    those = events(names)
    given = asked(scriptsets.give(those, hangs, Fields), "list", lambda *_: "" if scriptsets.files() else None, rows=lambda _: [("", ["Choose one"]), *scriptsets.listed()])
    return {"Script Set": Setting("", given), **those, "Keep Script Set": Setting("", asked(scriptsets.keep(those, Fields), "text", lambda *_: "", most=40))}


NAME, TAG = ("name", "displayname"), Setting("Tag", tag)
VARIABLES = {"Variables": Setting("VarTable", variables, ("local variables", "variable"))}
COMMENTS = {"Comments": {"Comments": Setting("Comment", text, ("comment", "notes"))}}
LOCK = {"Locked": Setting("Locked", yes), "Can be relocked": Setting("Lockable", yes), "Automatically remove key after use": Setting("AutoRemoveKey", yes),
        "Key required to unlock or lock": Setting("KeyRequired", yes, ("key required to unlock or relock", "key required", "needs key")), "Key Tag": Setting("KeyName", tag, ("key",)),
        "Open Lock DC": Setting("OpenLockDC", number(Byte, 0, 250), ("lock dc", "unlock dc")), "Close Lock DC": Setting("CloseLockDC", number(Byte, 0, 250))}
TRAP = {"Trap Type": Setting("TrapType", row(Byte, "traps", "TrapName", "Label"), ("trap",)), "Detectable": Setting("TrapDetectable", yes), "Detection DC": Setting("TrapDetectDC", number(Byte, 0, 250), ("detect dc",)),
        "Disarmable": Setting("TrapDisarmable", yes), "Disarm DC": Setting("DisarmDC", number(Byte, 0, 250)), "One Shot": Setting("TrapOneShot", yes), **events("OnDisarm OnTrapTriggered")}
WAY = {"None": Setting("", only(LinkedToFlags=Byte(0), LinkedTo=gff.CExoString("")), ("linkedtonothing",)), "Door": Setting("", only(LinkedToFlags=Byte(1)), ("linkedtodoor",)),
       "Waypoint": Setting("", only(LinkedToFlags=Byte(2)), ("linkedtowaypoint",))}
WAITS = row(Word, "loadscreens", "StrRef", "Label", "BMPResRef")
CLOCK = {f"{hour % 12 or 12} {'PM' if hour > 11 else 'AM'}": hour for hour in range(24)}
SAVES = {"Fortitude Save": Setting("Fort", number(Byte, 0, 250), ("fortitude",)), "Reflex Save": Setting("Ref", number(Byte, 0, 250), ("reflex",)), "Will Save": Setting("Will", number(Byte, 0, 250))}


def situated(kind, basic, advanced, more="", tabs=None):
    """Doors and placeables have most things in common"""
    return {"Basic": {"Name": Setting("LocName", words, NAME), "Tag": TAG, **basic, "Hit Points": Setting("HP", several(number(Short, 0, 32767), "CurrentHP"), ("hp",)),
                      "Hardness": Setting("Hardness", number(Byte, 0, 250)), **SAVES, "Plot": Setting("Plot", yes), "Category": Setting("PaletteID", folder(kind), ("palettecategory",))},
            "Lock": LOCK, "Trap": {"Is Trapped": Setting("TrapFlag", yes, ("trapped",)), **TRAP}, **(tabs or {}),
            "Scripts": scripts("OnClose=OnClosed OnDamaged OnDeath OnHeartbeat OnLock OnPhysicalAttacked=OnMeleeAttacked OnOpen OnSpellCastAt OnUnLock=OnUnlock|OnUnlocked OnUserDefined " + more),
            "Advanced": {"Belongs To Faction": Setting("Faction", side(Dword), ("faction",)), "Conversation": Setting("Conversation", talk, ("dialog", "dialogue", "talk")), "Portrait": Setting("PortraitId", picture, ("picture",)),
                         "No Interrupt": Setting("Interruptable", no, ("interrupt",)), **advanced, **VARIABLES},
            "Description": {"Description": Setting("Description", paragraphs)}, **COMMENTS}


KINDS = {
    "placeable": situated("placeable", {
        "Appearance Type": Setting("Appearance", shape_of_thing, ("appearance", "look")), "Useable": Setting("Useable", yes, ("usable",)),
        "Has Inventory": Setting("HasInventory", bag(box=True), ("inventory", "contents", "holds")), "Add Items": Setting("ItemList", bag(add=True, box=True)), "Remove Items": Setting("ItemList", bag(gone=True)),
        "Static": Setting("Static", yes)}, {
        "Initial State": Setting("AnimationState", one_of(Byte, "Default", "Open|Opened", "Closed", "Destroyed", "Activated|On", "Deactivated|Off"), ("open state", "state", "animation state")),
        "Treasure Model": Setting("BodyBag", row(Byte, "bodybag", "Name", "LABEL"))}, "OnClick OnDisturbed=OnInvDisturbed OnUsed"),
    "door": situated("door", {
        "Appearance Type": Setting("Appearance", row(Dword, "doortypes", "StringRefGame", "Label"), ("appearance", "look")),
        "Generic Appearance": Setting("GenericType", generic_door,
                                      ("generic", "generic type"))}, {
        "Initial State": Setting("AnimationState", one_of(Byte, "Closed", "Open|Opened|Open 1", "Open the other way|Open 2"), ("open state", "state"))}, "OnAreaTransitionClick=OnClick OnFailToOpen", {
        "Area Transition": {"Destination Tag": Setting("LinkedTo", linked, ("linked to", "destination", "leads to")), **WAY, "Loading Screen": Setting("LoadScreenID", WAITS, ("load screen",))}}),
    "merchant": {
        "Basic": {"Name": Setting("LocName", words, NAME), "Tag": TAG, "Inventory": Setting("StoreList", shop(), ("wares", "sells", "stock")), "Add Items": Setting("StoreList", shop(add=True), ("add wares",)),
                  "Remove Items": Setting("StoreList", shop(gone=True), ("remove wares",)), "Sell Mark Up": Setting("MarkUp", number(Int, 0, 10000)), "Buy Mark Down": Setting("MarkDown", number(Int, 0, 10000)),
                  "Buy Stolen Goods": Setting("BlackMarket", yes), "Black Market Mark Down": Setting("BM_MarkDown", number(Int, 0, 10000), ("stolen goods mark down",)),
                  "Will Identify Items": Setting("", without("IdentifyPrice", 100), ("will identify",)), "Identify Price": Setting("IdentifyPrice", number(Int, -1, 1000000)),
                  "Has Maximum Buy Price": Setting("", without("MaxBuyPrice", 1000), ("has max buy price",)), "Max Buy Price": Setting("MaxBuyPrice", number(Int, -1, 100000000), ("maximum buy price",)),
                  "Has Limited Gold": Setting("", without("StoreGold", 1000)), "Gold Amount": Setting("StoreGold", number(Int, -1, 100000000), ("gold",)), "Category": Setting("ID", folder("merchant"), ("palettecategory",))},
        "Advanced": {**events("OnOpenStore OnStoreClosed"), **VARIABLES},
        "Restrictions": {"Store will NOT buy the following items": Setting("WillNotBuy", kinds_of_items("WillOnlyBuy"), ("will not buy", "does not buy")),
                         "Store will ONLY buy the following items": Setting("WillOnlyBuy", kinds_of_items("WillNotBuy"), ("will only buy", "buys only"))}, **COMMENTS},
    "waypoint": {
        "Basic": {"Tag": TAG, "Name": Setting("LocalizedName", words, NAME), "Appearance Type": Setting("Appearance", row(Byte, "waypoint", "LABEL", "STRREF")), "Category": Setting("PaletteID", folder("waypoint"), ("palettecategory",))},
        "Advanced": {"Map Note Text": Setting("MapNote", map_note, ("map note",)),
                     "Waypoint Contains a Map Note": Setting("HasMapNote", yes), "Map Note Enabled": Setting("MapNoteEnabled", yes), **VARIABLES},
        "Description": {"Description": Setting("Description", paragraphs)}, **COMMENTS},
    "trigger": {
        "Basic": {"Name": Setting("LocalizedName", words, NAME), "Tag": TAG, "Trigger Type": Setting("Type", trigger), "Category": Setting("PaletteID", folder("trigger"), ("palettecategory",))},
        "Area Transition": {"Destination Tag": Setting("LinkedTo", linked, ("linked to", "destination", "leads to")), **WAY, "Loading Screen": Setting("LoadScreenID", WAITS, ("load screen",))},
        "Trap": {"Is Trapped": Setting("TrapFlag", yes, ("trapped",)), **TRAP},
        "Scripts": scripts("OnClick OnEnter=ScriptOnEnter OnExit=ScriptOnExit OnHeartbeat=ScriptHeartbeat OnUserDefined=ScriptUserDefine"),
        "Advanced": {"Faction": Setting("Faction", side(Dword)), "Key Tag": Setting("KeyName", tag, ("key", "key name")), "Auto-Remove Key": Setting("AutoRemoveKey", yes, ("automatically remove key after use",)),
                     "Cursor": Setting("Cursor", row(Byte, "cursors", "Label")), "Highlight Height": Setting("HighlightHeight", number(Float, 0, 10)), "Portrait": Setting("PortraitId", picture), **VARIABLES}, **COMMENTS},
    "encounter": {
        "Basic": {"Name": Setting("LocalizedName", words, NAME), "Tag": TAG, "Difficulty": Setting("DifficultyIndex", difficulty), "Minimum Creatures": Setting("RecCreatures", number(Int, 1, 64)),
                  "Maximum Creatures": Setting("MaxCreatures", number(Int, 1, 64)), "Spawn Option": Setting("SpawnOption", one_of(Int, "Continuous", "Single Shot|Single|Once")),
                  "Category": Setting("PaletteID", folder("encounter"), ("palettecategory",))},
        "Creature List": {"Creatures": Setting("CreatureList", beasts, ("creature list", "monsters"))},
        "Scripts": scripts("OnEnter=OnEntered OnExhausted OnExit OnHeartbeat OnUserDefined"),
        "Advanced": {"Active": Setting("Active", yes), "Encounter Respawns": Setting("Reset", yes), "Respawn Time (seconds)": Setting("ResetTime", number(Int, 0, 32000), ("respawn time",)),
                     "Number of Times To Respawn": Setting("Respawns", number(Int, -1, 32000)), "Infinite Respawn": Setting("", always_again, ("infinite respawns", "respawninfinite")), "Player Triggered Only": Setting("PlayerOnly", yes, ("player only",)),
                     "Faction": Setting("Faction", side(Dword)), **VARIABLES}, **COMMENTS},
    "sound": {
        "Basic": {"Name": Setting("LocName", words, NAME), "Tag": TAG, "List of Sounds to Play": Setting("Sounds", heard, ("sounds", "sound")), "Volume": Setting("Volume", number(Byte, 0, 127)),
                  "Category": Setting("PaletteID", folder("sound"), ("palettecategory",))},
        "Positioning": {"Plays everywhere in area": Setting("", only(Positional=Byte(0), RandomPosition=Byte(0)), ("omnipresent", "everywhere")),
                        "Plays from a specific position": Setting("", only(Positional=Byte(1), RandomPosition=Byte(0)), ("plays from specific position", "positional")),
                        "Plays from a random position each time it is played": Setting("", only(Positional=Byte(1), RandomPosition=Byte(1)), ("random position",)),
                        "Outer Radius / Cutoff Distance (m)": Setting("MaxDistance", number(Float, 0, 1000), ("outer radius", "cutoff distance", "radius", "distancemax")),
                        "Inner Radius / Max Volume Distance (m)": Setting("MinDistance", number(Float, 0, 1000), ("inner radius", "max volume distance", "distancemin")),
                        "West-East Random Range (m)": Setting("RandomRangeX", number(Float, 0, 1000)), "North-South Random Range (m)": Setting("RandomRangeY", number(Float, 0, 1000)),
                        "Height (m)": Setting("Elevation", number(Float, -100, 100))},
        "Advanced": {"Active": Setting("Active", yes), "Play at all times": Setting("", only(Times=Byte(3), Hours=Dword(0)), ("always", "time always")),
                     "Play during the day": Setting("", only(Times=Byte(1), Hours=Dword(0)), ("day", "time day")), "Play at night": Setting("", only(Times=Byte(2), Hours=Dword(0)), ("night", "time night")),
                     "Hours": Setting("Hours", hours, ("specific hours", "times", "when")), **{said: Setting("", at_hour(hour), (f"xb{said}",)) for said, hour in CLOCK.items()},
                     "Seamlessly looping": Setting("", only(Looping=Byte(1), Continuous=Byte(0), Random=Byte(0)), ("loops", "looping")),
                     "Repeating": Setting("", only(Looping=Byte(0), Continuous=Byte(1)), ("repeat", "continuous")), "Once": Setting("", only(Looping=Byte(0), Continuous=Byte(0)), ("play once",)),
                     "Random": Setting("Random", yes), "Sequential": Setting("Random", no), "Interval between playing sounds (seconds)": Setting("Interval", number(Dword, 0, 86400, 1000), ("interval",)),
                     "Interval Variation (seconds)": Setting("IntervalVrtn", number(Dword, 0, 86400, 1000), ("interval variation",)),
                     "Pitch Variation (octaves)": Setting("PitchVariation", number(Float, 0, 1), ("pitch variation",)), "Volume Variation": Setting("VolumeVrtn", number(Byte, 0, 127)), **VARIABLES}, **COMMENTS},
    "item": {
        "General": {"Item Name": Setting("LocalizedName", words, ("name",)), "Tag": TAG, "Additional Cost": Setting("AddCost", number(Dword, 0, 100000000), ("cost",)), "Charges": Setting("Charges", number(Byte, 0, 250)),
                    "Stack Size": Setting("StackSize", number(Word, 1, 32000)), "Stolen": Setting("Stolen", yes), "Plot Item": Setting("Plot", yes), "Category": Setting("PaletteID", folder("item"), ("palettecategory",))},
        "Appearance": {"Appearance": Setting("", piece("ModelPart1", least=1)), "Top": Setting("ModelPart3", haft(), ("weapontop",)), "Middle": Setting("ModelPart2", haft(), ("weaponmiddle",)),
                       "Bottom": Setting("ModelPart1", haft(), ("weaponbottom",)), "Top Color": Setting("ModelPart3", haft(True), ("weapontopcolor",)),
                       "Middle Color": Setting("ModelPart2", haft(True), ("weaponmiddlecolor",)), "Bottom Color": Setting("ModelPart1", haft(True), ("weaponbottomcolor",)),
                       **{name: Setting("", piece(*(f"ArmorPart_{field}" for field in fields))) for name, *fields in (
                           ("Neck", "Neck"), ("Torso", "Torso"), ("Belt", "Belt"), ("Pelvis", "Pelvis"), ("Robe", "Robe"), ("Thighs", "LThigh", "RThigh"), ("Shins", "LShin", "RShin"), ("Feet", "LFoot", "RFoot"),
                           *((f"{side} {part}", f"{side[0]}{short}") for side in ("Left", "Right") for part, short in (("Shoulder", "Shoul"), ("Bicep", "Bicep"), ("Forearm", "FArm"), ("Hand", "Hand"))))}},
        "Properties": {"Identified": Setting("Identified", yes), "Undroppable": Setting("Cursed", yes, ("cursed",))},
        "Description": {"Unidentified Description": Setting("Description", paragraphs), "Identified Description": Setting("DescIdentified", paragraphs, ("description",)), **VARIABLES}, **COMMENTS},
    "creature": {  # and what creatures.written knows, see SOMEBODY
        "Basic": {"First Name": Setting("FirstName", words, ("name",)), "Last Name": Setting("LastName", words), "Tag": TAG, "Description": Setting("Description", paragraphs)},
        "Statistics": {"Natural AC": Setting("NaturalAC", number(Byte, 0, 250), ("armor class", "ac")), "Base Hit Points": Setting("HitPoints", several(number(Short, 1, 32767), "CurrentHitPoints"), ("hit points", "hp")),
                       **{f"{name} Bonus": Setting(field, number(Short, -100, 250), (f"save{name}bonus", f"{name} save")) for name, field in (("Fortitude", "fortbonus"), ("Reflex", "refbonus"), ("Will", "willbonus"))},
                       "Movement Rate": Setting("WalkRate", row(Int, "creaturespeed", "Name", "Label"), ("speed",))},
        "Classes": {"Package": Setting("StartingPackage", row(Byte, "packages", "Name", "Label"), ("starting package",))},
        "Scripts": scripts("OnBlocked=ScriptOnBlocked OnCombatRoundEnd=ScriptEndRound OnConversation=ScriptDialogue OnDamaged=ScriptDamaged OnDeath=ScriptDeath OnDisturbed=ScriptDisturbed "
                          "OnHeartbeat=ScriptHeartbeat OnPerception=ScriptOnNotice OnPhysicalAttacked=ScriptAttacked|OnMeleeAttacked OnRested=ScriptRested OnSpawn=ScriptSpawn|OnSpawnIn "
                          "OnSpellCastAt=ScriptSpellAt|OnSpellCast OnUserDefined=ScriptUserDefine"),
        "Advanced": {"No Interrupt": Setting("Interruptable", no, ("interrupt",)), "Treasure Model": Setting("BodyBag", row(Byte, "bodybag", "Name", "LABEL")),
                     "Corpse Decay Time (s)": Setting("DecayTime", number(Dword, 0, 1000000, 1000), ("corpse decay time", "decay time")), "Leaves Lootable Corpse": Setting("Lootable", yes), "Disarmable": Setting("Disarmable", yes),
                     "Subrace": Setting("Subrace", line), "Deity": Setting("Deity", line), "Plot": Setting("Plot", yes), "No Permanent Death": Setting("NoPermDeath", yes), "Immortal": Setting("IsImmortal", yes), "Adjustment": Setting("CRAdjust", number(Int, -100, 100), ("cr adjustment",)),
                     "Perception Range": Setting("PerceptionRange", row(Byte, "ranges", "Name", "Label"), ("perception",)), "Inventory": Setting("ItemList", bag(), ("carries", "backpack")),
                     "Add Items": Setting("ItemList", bag(add=True)), "Remove Items": Setting("ItemList", bag(gone=True)), **VARIABLES}, **COMMENTS},
    "module": {
        "Basic": {"Name": Setting("Mod_Name", words, NAME), "Tag": Setting("Mod_Tag", tag)},
        "Events": scripts("OnAcquireItem=Mod_OnAcquirItem OnActivateItem=Mod_OnActvtItem OnClientEnter=Mod_OnClientEntr OnClientLeave=Mod_OnClientLeav OnCutsceneAbort=Mod_OnCutsnAbort OnHeartbeat=Mod_OnHeartbeat "
                         "OnModuleLoad=Mod_OnModLoad OnModuleStart=Mod_OnModStart OnPlayerChat=Mod_OnPlrChat OnPlayerDeath=Mod_OnPlrDeath OnPlayerDying=Mod_OnPlrDying OnPlayerEquipItem=Mod_OnPlrEqItm "
                         "OnPlayerLevelUp=Mod_OnPlrLvlUp OnPlayerRespawn=Mod_OnSpawnBtnDn OnPlayerRest=Mod_OnPlrRest OnPlayerUnEquipItem=Mod_OnPlrUnEqItm OnUnAcquireItem=Mod_OnUnAqreItem "
                         "OnUserDefined=Mod_OnUsrDefined OnPlayerTarget=Mod_OnPlrTarget OnPlayerGuiEvent=Mod_OnPlrGuiEvt OnPlayerTileAction=Mod_OnPlrTileAct OnNuiEvent=Mod_OnNuiEvent"),
        "Advanced": {"Starting Month": Setting("Mod_StartMonth", number(Byte, 1, 12), ("start month", "month")), "Starting Day": Setting("Mod_StartDay", number(Byte, 1, 28), ("start day", "day")),
                     "Starting Hour": Setting("Mod_StartHour", number(Byte, 0, 23), ("start hour", "hour")), "Starting Year": Setting("Mod_StartYear", number(Dword, 0, 32000), ("start year", "year")),
                     "XP Scale": Setting("Mod_XPScale", number(Byte, 0, 200)), "Minutes/Hour": Setting("Mod_MinPerHour", number(Byte, 1, 60), ("minutes per hour",)),
                     "Dawn Start Hour": Setting("Mod_DawnHour", number(Byte, 0, 23), ("dawn hour", "dawn")), "Dusk Start Hour": Setting("Mod_DuskHour", number(Byte, 0, 23), ("dusk hour", "dusk")),
                     "Starting Movie": Setting("Mod_StartMovie", movie, ("start movie", "movie")), **VARIABLES},
        "Description": {"Description": Setting("Mod_Description", paragraphs)},
        "Custom Content": {"Custom Tlk File": Setting("Mod_CustomTlk", talk_table, ("custom tlk", "tlk", "custom talk table"))}},
    "area": {
        "Basic": {"Name": Setting("Name", words, NAME)},
        "Visual": {"Light Scheme": Setting("LightingScheme", sky, ("scheme",))},
        "Audio": {**{f"Ambient Sound, {when}": Setting(f"AmbientSnd{when}", row(Int, "ambientsound", "Description", "DisplayName", "Resource")) for when in ("Day", "Night")},
                  "Ambient Sound, Day Volume": Setting("AmbientSndDayVol", number(Int, 0, 127)), "Ambient Sound, Night Volume": Setting("AmbientSndNitVol", number(Int, 0, 127)),
                  "Environmental Audio Effects": Setting("EnvAudio", row(Int, "soundeax", "Description", "Label"), ("environmental audio",)),
                  **{f"Music, {when}": Setting(f"Music{when}", row(Int, "ambientmusic", "Description", "DisplayName", "Resource")) for when in ("Battle", "Day", "Night")},
                  "Music, Playing Delay": Setting("MusicDelay", number(Int, 0, 3600000))},
        "Events": scripts("OnEnter OnExit OnHeartbeat OnUserDefined"),
        "Advanced": {"Tag": TAG, "No Rest": Setting("NoRest", yes), "Player vs. Player": Setting("PlayerVsPlayer", one_of(Byte, "No PvP|None", "Party Protected|Party", "Full PvP|Full", "Default (use server setting)|Default|Server"), ("pvp",)),
                     "Check Modifier - Listen": Setting("ModListenCheck", number(Int, -100, 100), ("modifier listen check", "listen")),
                     "Check Modifier - Spot": Setting("ModSpotCheck", number(Int, -100, 100), ("modifier spot check", "spot")),
                     "Interior (no weather effects)": Setting("Flags", bit(1), ("interior",)), "Exterior": Setting("Flags", bit(1, False)), "Underground": Setting("Flags", bit(2)), "Above ground": Setting("Flags", bit(2, False)),
                     "Natural": Setting("Flags", bit(4)), "Artificial": Setting("Flags", bit(4, False)), "Loading Screen": Setting("LoadScreenID", WAITS, ("load screen",)), **VARIABLES},
        "Comments": {"Comments": Setting("Comments", text, ("comment", "notes"))}}}


AIR = {label: seen_in_the_air(label) for label in (  # what the window behind Customize Environment has
    "Cycle Day and Night", "Always Bright", "Always Dark", "Sky Box", "Fog Clip Distance", "Shadow Opacity", "Wind Power", "Rain", "Snow", "Lightning",
    *(f"{sky} {name}" for sky in ("Sun", "Moon") for name in ("Ambient Color", "Diffuse Color", "Fog Color", "Fog Amount", "Shadows")))}
SOMEBODY = ("Race, Gender, Appearance, Phenotype, Portrait, Sound Set, Alignment, Faction, Conversation, Category, Template, Wings, Tail, Head, Neck, Torso ..., "
            "Skin, Hair, Tattoo 1, Tattoo 2, Strength, Dexterity ..., Classes, Spells, Special Abilities, each skill (\"Hide\": 8) and each feat (\"Cleave\": true)")  # what creatures.written sets


ADDED = {  # what a thing has once somebody has closed its window with OK, for a file from before the game had it lacks it
    "creature": {"IsImmortal": Byte(0), "Lootable": Byte(0), "StartingPackage": Byte(0), "DecayTime": Dword(5000)}, "placeable": {"Static": Byte(0), "BodyBag": Byte(0)},
    "merchant": {"WillNotBuy": gff.List([]), "WillOnlyBuy": gff.List([])}, "waypoint": {"Appearance": Byte(1)}}
LOUDER = {(1, 0): 2, (1, 1): 3, (0, 0): 19, (0, 1): 20}  # (it never ends, it has a place): its row in prioritygroups.2da. The game's own sounds still have those of an older one
LAST = 9  # after all others, for "Name" may be new in the same breath as "Name in German"
FIRST = (sky, shape_of_thing)  # these set what others set, too, and what somebody says of that counts


# ---- settings by their names -------------------------------------------------------------------
def setting(kind, name):
    """The Setting that is meant, or None: by its label, by the field of the file, by the toolset's control such as "xbLocked", or by the beginning of only one"""
    every = [(label, one) for tab in KINDS[kind].values() for label, one in tab.items()]
    wish = plain(name)
    bare = re.sub(r"^(?:e|cb|xb|rb|tb|me|m|l|p)(?=[A-Z])", "", str(name).strip())
    for said in dict.fromkeys((wish, plain(bare))):
        for fits in (lambda label, one: plain(label) == said, lambda label, one: said in map(plain, one.also), lambda label, one: said and plain(one.field) == said):
            if hit := next((one for label, one in every if fits(label, one)), None):
                return hit
    if kind == "area" and (hit := in_the_air(str(name))):
        return hit
    begin = [one for label, one in every if len(wish) > 3 and plain(label).startswith(wish)]
    if not begin and (its := tongues.asked(name))[1] is not None and (one := setting(kind, its[0])) and is_text(one):
        return one._replace(how=in_tongue(one.how, its[1]))
    return begin[0] if len(begin) == 1 else None


def is_text(one):
    """Whether players read it, so that it may have colors and languages"""
    return bool(getattr(one.how, "asks", None) and one.how.asks.more.get("colors"))


def listed(kind):
    """What there is, by tabs, for an answer"""
    more = f"; light and weather: {', '.join(moods.LABELS)}" if kind == "area" else f"; and {SOMEBODY}" if kind == "creature" else ""
    return "; ".join(f"{tab}: {', '.join(names)}" for tab, names in KINDS[kind].items()) + more


def now(kind, fields, on):
    """What a window of this kind shows: [(tab, setting, its Asks, what it is now)]. What is only another way to say one of them isn't asked for. None: a made-up game lacks the table for it"""
    out = []
    for tab, those in {**KINDS[kind], **({"Visual": {**KINDS[kind]["Visual"], **AIR}} if kind == "area" else {})}.items():
        for label, one in those.items():
            if asks := getattr(one.how, "asks", None):
                asks = asks._replace(more=asks.more | tongues.told(fields.get(one.field))) if is_text(one) else asks
                try:
                    out.append((tab, label, asks, asks.now(fields, one.field, on)))
                except ValueError:
                    out.append((tab, label, asks, None))
    return out


def refuse(kind, names):
    """A ValueError if one of these is no setting of such a thing"""
    if lost := [name for name in names if not setting(kind, name)]:
        raise ValueError(f"No setting called {', '.join(map(repr, lost))}. Nothing was changed. There are: {listed(kind)}")


def set_in(kind, fields, values, on):
    """Sets all of this in the fields of a thing -> [what was set]. If one of them is wrong nothing is, and a ValueError says why and what there is"""
    refuse(kind, values)
    those = {name: setting(kind, name) for name in values}
    new, told = gff.Struct(getattr(fields, "struct_id", NOBODY), **fields), []
    for name, value in sorted(values.items(), key=lambda pair: getattr(those[pair[0]].how, "turn", int(those[pair[0]].how not in FIRST))):
        one = those[name]
        try:
            what = one.how(value, on, new, one.field)
        except ValueError as err:
            raise ValueError(f"{name} = {value!r}: {str(err).removesuffix('.').removesuffix('. Nothing was changed')}. Nothing was changed.") from None
        for field, its in what.items() if isinstance(what, Fields) else ((one.field, what),):
            if its is None:
                new.pop(field, None)
            else:
                new[field] = its
        told.append(f"{name} = {value}")
    fields.clear()
    fields.update(new)
    return told


def closed(kind, fields, on):
    """What the toolset does to all that a thing has when its window is closed with OK, whatever was set in there"""
    for name, usual in ADDED.get(kind, {}).items():
        fields.setdefault(name, gff.List(usual) if isinstance(usual, list) else usual)
    if kind in ("creature", "door"):
        whole.newer(fields)
    if kind == "creature":
        ranks = fields.get("SkillList", ())
        fields["SkillList"] = gff.List([*ranks, *(gff.Struct(0, Rank=Byte(0)) for _ in range(len(ranks), on.many("skills")))])
    if kind == "placeable" and str(fields.get("Portrait", "")) and "PortraitId" not in fields and (its := picture_called(str(fields["Portrait"]).lower().removeprefix("po_"), on)) is not None:
        fields["PortraitId"] = Word(its)
        del fields["Portrait"]
    if kind == "item":
        whole.newest(fields)
    if kind == "sound":
        fields["Priority"] = Byte(LOUDER[bool(fields.get("Looping")), bool(fields.get("Positional"))])
        fields["Sounds"] = gff.List([gff.Struct(0, **one) for one in fields.get("Sounds", ())])
    return fields
