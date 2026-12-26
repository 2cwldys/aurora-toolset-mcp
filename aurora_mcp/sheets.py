"""The toolset's windows for settings, without the toolset. set_properties and edit_blueprint ask the same of their jobs whoever has the module open: open the window of a thing, set these values by the names in it,
close it with OK. Here such a window is a Page, the fields of one thing, and what OK does is that they go into the files of the module. So all rules and all answers of jobs.py count here, too.

    class Work(sheets.Sheets)    jobs that have the module as files, see byfiles.py

What a name in a window stands for says fieldbook.py, what the toolset reckons out while a window is open reckoning.py, what an item can do itemeffects.py, and what a vampire is templates.py. Engine."""
from typing import NamedTuple

from nwn import gff
from nwn.types import FileMagic

import colors
import creatures
import dialogs
import fieldbook
import itemeffects
import palette
import plans
import reckoning
import templates
import wardrobe
import whole
from jobs import CALLED, CHOSEN, ENDINGS, LISTS, LOOKS, NOT_STILL, SAVED, plain
from levels import number_in
from module_check import load_gff, packed
from terrain import found_file

ITS_NAME = ("Blueprint ResRef", "eResRef")  # how a copy will be called, as two of the windows ask for it
IN_PALETTE = ("category", "palettecategory")
UTC, UTI = FileMagic(b"UTC "), FileMagic(b"UTI ")


class Page(NamedTuple):
    """A window that would be open now"""
    kind: str       # as in fieldbook.KINDS
    fields: object  # of the thing. They may be changed: nothing of it is in the module before back() is called
    back: object    # back(the new fields, the file name of a copy or ""): puts them where they belong
    code: str = ""  # the file name of its blueprint
    placed: bool = False  # it stands in an area


class Sheets(plans.Plan):
    page, dyes, seen, tables = None, {}, None, None

    def book(self):
        """The game's tables, as they are with the haks that the module has now"""
        if not self.tables or self.tables.rules.haks != tuple(self.haks()):
            self.tables = reckoning.Book(self.haks())
        return self.tables

    def do(self, name, **data):
        if self.page and (name, data.get("text")) == ("button", "Cancel"):  # something was wrong with a value. What it was is told
            self.page = None
        else:
            self.drv.act(name, data)

    def put(self, file, fields, magic):
        """Into the module, and into the palette if it is a blueprint"""
        self.drv.check.kept[file] = packed(fields, magic)
        self.drv.palettes({file})

    # ---- opens ---------------------------------------------------------------------------
    def opened(self, new_name=False):
        """It is there at once, and nothing is asked"""

    def window_of(self, what):
        """The settings of the module, or of the area that is in front"""
        kept = self.drv.check.kept
        if what == "module":
            info, magic = load_gff(kept["module.ifo"])
            self.page = Page("module", info, lambda new, _: self.put("module.ifo", new, magic))
            return
        area = self.drv.front_area()
        (ground, magic), (things, its) = (load_gff(kept[f"{area}.{ending}"]) for ending in ("are", "git"))
        sounds = things.get("AreaProperties") or gff.Struct(100)
        there = {name for name in (*whole.SOUND, *sounds) if name not in ground}  # its window has them all, but they stand in two files

        def back(new, _):
            things["AreaProperties"] = gff.Struct(sounds.struct_id, **{name: value for name, value in new.items() if name in there})
            self.put(f"{area}.are", gff.Struct(ground.struct_id, **{name: value for name, value in new.items() if name not in there}), magic)
            self.put(f"{area}.git", things, its)
        self.page = Page("area", gff.Struct(ground.struct_id, **{**ground, **{name: value for name, value in sounds.items() if name in there}}), back, area)

    def choose_blueprint(self, kind, what, then=None):
        """Edit and Edit Copy open one"""
        ending, kept, code = ENDINGS[kind], self.drv.check.kept, what.strip().lower()
        if then not in ("Edit", "Edit Copy"):
            raise self.desk.none(then or "the brush")
        code = code if f"{code}.{ending}" in kept else self.choice(kind, what)["resref"].lower()
        fields, magic = load_gff(kept.get(f"{code}.{ending}") or found_file(f"{code}.{ending}", self.haks())[0])

        def back(new, name):
            new["ResRef" if kind == "merchant" else "TemplateResRef"] = gff.ResRef(name or code)
            self.put(f"{name or code}.{ending}", new, magic)
        self.page = Page(kind, fields, back, code)

    def renew(self, before, kind="creature"):
        """No list has to be ticked in here: each copy follows its blueprint field by field, and keeps what somebody gave it by hand"""
        if said := self.anew(before, kind=kind):
            self.saved()
        return said

    # ---- what stands in an area ---------------------------------------------------------------
    def find_object(self, area, tag):
        """-> ([area, name of its list, its place in there], None). In the toolset it is the way to it in the list of the module"""
        _, rows, entry = self.one_of(area, tag)
        return [area, rows, load_gff(self.drv.check.kept[f"{area}.git"])[0][rows].index(entry)], None

    def page_of(self, area, rows, n):
        """The window of a thing that stands there. What the maker wrote about it stands in a file of its own"""
        kept = self.drv.check.kept
        root, magic = load_gff(kept[f"{area}.git"])
        notes, form = load_gff(said) if (said := self.drv.notes_of(area)) else (gff.Struct(fieldbook.NOBODY), FileMagic(b"GIC "))
        entry, kind = root[rows][n], {"store": "merchant"}.get(LISTS[rows], LISTS[rows])
        said = notes.get(rows, [])[n].get("Comment", gff.CExoString("")) if n < len(notes.get(rows, ())) else gff.CExoString("")

        def back(new, _):
            if (now := new.pop("Comment", said)) != said:
                notes[rows] = gff.List([*notes.get(rows, ()), *(gff.Struct(whole.LISTS[rows], Comment=gff.CExoString("")) for _ in range(len(notes.get(rows, ())), len(root[rows])))])
                notes[rows][n]["Comment"] = now
                kept[f"{area}.gic"] = packed(notes, form)
            root[rows][n] = whole.placed(rows, new, whole.finder(self.files(), tuple(self.haks())))
            kept[f"{area}.git"] = packed(root, magic)
            self.drv.in_step(area)
        code = str(entry.get("TemplateResRef") or entry.get("ResRef") or "").lower()
        return Page(kind, gff.Struct(entry.struct_id, **{**entry, "Comment": said}), back, code, True)

    def locate(self, area, kind, path, number, values, at, near=0.005):
        """Exactly where it stands, where its front looks to, and how large it is, see Jobs.locate"""
        x, y = (float(values.get(side, now)) for side, now in zip("xy", at))
        turn = self.bearing(area, kind, values["facing"], (x, y)) if "facing" in values else None
        high = float(values["z"]) + self.on_ground(area, x, y) if "z" in values else None
        page = self.page_of(*path)
        if kind in ("trigger", "encounter") and (turn is not None or values.keys() & LOOKS.keys()):
            raise ValueError(f"A {kind} is a piece of ground, which has no front and no size of its own: only X and Y move it. Nothing was changed.")
        if values.keys() & LOOKS.keys() and int(page.fields.get("Static", 0)):
            page.fields["Static"] = gff.Byte(0)
            self.notes.append(NOT_STILL.format(creatures.called(page.fields) or page.fields.get("Tag", "")))
        for point in page.fields.get("SpawnPointList", ()) if kind == "encounter" else ():  # these are counted from the corner of the area, and its outline from itself
            point |= {side: gff.Float(float(point[side]) + new - old) for side, new, old in zip("XY", (x, y), at)}
        page.back(plans.moved(page.fields, x, y, high, turn, values), "")

    def edit(self, path, values, save=False, number=None, **more):
        self.page = self.page_of(*path)
        return self.fill(values, save, **more)

    def in_the_editor(self, name, lines):
        """In the toolset its window would list the gestures now"""
        every = [word for word in dialogs.ANIMATIONS if word]
        raise ValueError(f"Nobody can do {', '.join(map(repr, dialogs.strange(lines)))} in a conversation. As \"animation\" there are: {', '.join(every)}. Nothing was changed.")

    # ---- sets --------------------------------------------------------------------------------
    def effects(self, add, remove):
        return itemeffects.Effects(self.page.fields, self.book()).changed(add, remove)

    def fill(self, values, save=False, puts=None, worn=None, climb=None, look=False):
        """All of it or nothing: these settings by their names, and what the toolset would reckon out from them"""
        if not self.page:
            raise self.desk.none("Properties")
        page, self.page, self.dyes, self.seen = self.page, None, {}, None
        name = next((str(values[label]) for label in ITS_NAME if label in values), "")
        values = {label: value for label, value in values.items() if label not in ITS_NAME}
        if page.placed and (label := next((label for label in values if plain(label) in IN_PALETTE), "")):
            raise ValueError(f"{label} is the folder of the palette for a blueprint, and this one stands in an area. Nothing was changed. edit_blueprint(\"{page.code}\", values={{\"{label}\": ...}}) sets it.")
        on, new, made = fieldbook.On(self.files(), self.haks()), gff.Struct(page.fields.struct_id, **page.fields), {}
        if page.kind == "creature":
            done, made = self.set_creature(page.code, new, values, on, puts or {}, climb)
        elif page.kind == "item":
            done = self.set_item(new, values, on)
        else:
            done = fieldbook.set_in(page.kind, new, values, on)
        fieldbook.closed(page.kind, new, on)
        for code, fields in made.items():
            self.put(f"{code}.uti", fieldbook.closed("item", fields, on), UTI)
        page.back(new, name)
        self.notes += on.notes
        if save:
            self.saved()
        return done

    def set_creature(self, code, new, values, on, puts, climb):
        """The settings of a creature -> (what was set, {file name: the fields of an item} for what it wears now and nobody had before)"""
        files, haks = self.files(), tuple(self.haks())
        find, of_item = whole.finder(files, haks), lambda name: wardrobe.blueprint(name, files, haks)
        values, done, made = {CALLED["TdlgCreatureEdit"].get(plain(label), label): value for label, value in values.items()}, [], {}
        if label := next((label for label in values if CHOSEN.get(plain(label)) == "template"), ""):  # before all others, for it changes what they set
            its, hide = templates.given(new, str(values.pop(label)), self.book(), find)
            done.append(f"{label} = {its}")
            if hide:
                skin = wardrobe.code_of(f"{its.split(',')[0]} skin", {name[:-4] for name in files if name.endswith(".uti")})
                made[skin] = gff.Struct(fieldbook.NOBODY, **{**hide, "TemplateResRef": gff.ResRef(skin)})
                reckoning.priced(made[skin], self.book())
                next(one for one in new["Equip_ItemList"] if one.struct_id == templates.HIDE)["EquippedRes"] = gff.ResRef(skin)
                done.append(f"creature hide: {skin}, which has what its old skin could do and what this one can")
        texts = {label: values.pop(label) for label in list(values) if creatures.plain(label) in (*creatures.TEXTS, *creatures.WORDS)}  # the others are for new people, whose names in other languages would be wrong
        self.dyes, others = colors.numbers(values, haks, colors.BODY)
        had, those = {one.struct_id: one for one in new.get("Equip_ItemList", ())}, {wardrobe.SLOTS[slot][1] for slot in puts}
        if climb:  # as in its window: some classes ask for a race, then come the levels with what is there, and what somebody said is what stands there in the end
            creatures.written(new, UTC, code, {label: value for label, value in values.items() if creatures.plain(label) == "race"}, climb, {}, of_item, files, haks)
            self.book().climb(new, climb)
        _, left = creatures.written(new, UTC, code, values, None, {slot: row and row["resref"] for slot, row in puts.items()}, of_item, files, haks)
        fieldbook.set_in("creature", new, {**texts, **left}, on)
        wears = {number: one for number, one in had.items() if number not in those} | {one.struct_id: one for one in new["Equip_ItemList"] if one.struct_id in those}  # what it wears already stays as it is, to the last scratch
        new["Equip_ItemList"] = gff.List([wears[number] for number in sorted(wears)])
        self.book().finish(new, find)
        self.as_listed(new)
        return [*done, *(["classes: " + ", ".join(f"{name} {level}" for name, _, level in climb.levels)] if climb else []), *(f"{label} = {value}" for label, value in {**texts, **{one: values[one] for one in others}}.items()),
                *colors.told(self.dyes, haks), *(f"{slot}: {row['path'][-1] if row else 'nothing'}" for slot, row in puts.items())], made

    def as_listed(self, fields):
        """The toolset lists feats, spells and what somebody can do like a spell by the names that it shows for them"""
        shown = lambda table, column, n: palette.in_order(palette.text_of(number_in(self.book().row(table, n), column, fieldbook.NOBODY)) or "")
        lists = [(fields, "FeatList", "Feat", "feat", "FEAT"), (fields, "SpecAbilityList", "Spell", "spells", "Name")]
        lists += [(one, f"{name}{high}", "Spell", "spells", "Name") for one in fields.get("ClassList", ()) for name in ("KnownList", "MemorizedList") for high in range(10)]
        for holder, name, field, table, column in lists:
            if name in holder:
                holder[name] = gff.List(sorted(holder[name], key=lambda one: shown(table, column, int(one[field]))))

    def set_item(self, new, values, on):
        """The settings of an item, and its price -> what was set"""
        done, self.dyes = item_set(new, values, on, self.book())
        return [*done, *colors.told(self.dyes, on.haks)]


def item_set(item, values, on, book):
    """Changes the fields of an item by the names in its window, its dyes too, and reckons out what it costs -> (what was set, {layer: number of its dye})"""
    dyes, others = colors.numbers(values, on.haks, colors.WORN)
    item |= {SAVED[layer]: gff.Byte(number) for layer, number in dyes.items()}
    done = fieldbook.set_in("item", item, {label: values[label] for label in others}, on)
    reckoning.priced(item, book)
    return done, dyes


def item_as_wanted(item, values, add, remove, files, haks):
    """The fields of an item as its window would leave them, for whoever only shows it so far: what no picture shows, such as its name, its price and its magic, is in it as well then -> (what was set, what it
    can do now, what the user should hear about it)"""
    on, book = fieldbook.On(files, haks), reckoning.Book(haks)
    can = itemeffects.Effects(item, book).changed(add, remove)
    done, dyes = item_set(item, values, on, book)
    fieldbook.closed("item", item, on)
    return [*done, *colors.told(dyes, on.haks)], can, on.notes
