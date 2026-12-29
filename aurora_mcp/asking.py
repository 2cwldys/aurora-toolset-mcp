"""The settings of one thing, as a window asks for them: aurora://settings/KEY and aurora://choices/NAME of panels.py. What there is to set in each window says fieldbook.py, by the names that the toolset
gives it. Here come those of a person that creatures.py writes, the dyes, where something stands, the quests and the factions, and what is shown of a thing but can't be set here yet.

    settings("thing:harbor/placeable/12", session, haks)
      -> {"title", "kind", "tool": "set_properties", "given": {"what": "harbor > placeable/12"}, "tabs": [{"name", "fields": [{"label", "kind", "now", ...}]}], "notes": [lines]}

A window calls the tool with what is given and {"values": {label: what somebody chose}}: the same call as an agent's, with the same checks. The kinds of fields are those of fieldbook.Asks, and besides
    dye     the number of one of the game's 176 colors
    said    only to be read. "note" says why
"title" is what a window writes beside the field if that isn't its label. A long list is only named with "from", and choices() gives it once. Here nothing is changed. Engine."""
import functools
import haklist
import json
import math
import re
from collections import Counter

from nwn.gff import Byte, Dword, Int, Word

import allfiles
import barelooks
import books
import bychance
import castables
import colors
import colortext
import compiler
import creatures
import everywhere
import fieldbook
import filelist
import fixed
import gallery
import hakbox
import folders
import gitfolder
import itemeffects
import leadsto
import levels
import lining
import modelbox
import otherset
import ownsets
import palette
import plans
import popwords
import rawfields
import reading
import reckoning
import rowlooks
import roundtrip
import scenes
import tablebook
import talktable
import talkbook
import templates
import terrain
import scriptsets
import scriptwizard
import shelf
import setbook
import settings as prefer  # settings() is something else here
import bybutton
import sliding
import tilebook
import tilelook
import tokens
import tongues
import unused
import uses
import walk
import wardrobe
import ways
import whole
import windowbook
from fieldbook import Asks
from jobs import FLAT, SAVED
from land import Land
from module_check import LISTS, load_gff
from scenes import adjusted

FEW = 12  # so many choices come along with a field
ROWS = {kind: name for name, kind in LISTS.items()}  # "placeable": "Placeable List"
KINDS = {"utc": "creature", "uti": "item", "utp": "placeable", "utd": "door", "utm": "merchant", "utw": "waypoint", "uts": "sound", "utt": "trigger", "ute": "encounter"}
DYED, BODY = ({layer: SAVED[layer] for layer in those} for those in (colors.WORN, colors.BODY))
GENDERS = ("Male", "Female", "Both", "Other", "None")
READ_ONLY = "To be read only for now. An agent changes it, or the toolset's own window."


def number(low, high, step=1, now=fieldbook.whole_number):
    return Asks("number", now, {"low": low, "high": high, "step": step})


def names(list_of, now):
    """A list whose choices are the names themselves"""
    return Asks("list", now, {"rows": lambda on: [(name, [name]) for name in list_of(on)]})


def said(words, note=READ_ONLY):
    """What is only read. words(fields, on) -> lines"""
    return Asks("said", lambda fields, _, on: "\n".join(words(fields, on)), {"note": note})


rules = functools.lru_cache(maxsize=4)(lambda haks: levels.Rules(haks))  # they remember the tables that they have read
reckoner = functools.lru_cache(maxsize=4)(lambda haks: reckoning.Book(haks))


def alignment(fields, _, on):
    at = int(fields.get("LawfulChaotic", 50)), int(fields.get("GoodEvil", 50))
    return min(rules(on.haks).alignments([]).items(), key=lambda pair: math.dist(pair[1], at))[0]


def classes(fields, _, on):
    return ", ".join(f"{rules(on.haks).name(int(one['Class']))} {int(one['ClassLevel'])}" for one in fields.get("ClassList", ()))  # one of a hak may have no text, only its label


def feats(fields, on):
    return sorted(rules(on.haks).feat(int(one["Feat"])) for one in fields.get("FeatList", ()))


def all_feats(on):
    known = rules(on.haks)
    return [(name, [name]) for name in sorted({known.feat(n) for n, row in enumerate(known.rows("feat")) if str(row.get("FEAT")).isdigit() and row.get("LABEL")} - {""})]


def abilities(fields, _, on):
    """[[name, how often and how high, how often]] of what somebody casts like a spell"""
    rows, out = rules(on.haks).rows("spells"), {}
    for one in fields.get("SpecAbilityList", ()):
        name = palette.text_of(int(rows[int(one["Spell"])]["Name"])) or str(rows[int(one["Spell"])]["Label"])
        out.setdefault(name, []).append(int(one["SpellCasterLevel"]))
    return [[name, f"{name}, {len(high)} a day, level {max(high)}", len(high)] for name, high in sorted(out.items())]


def for_slot(slot, files, haks):
    """Of all items those that can be worn or held there, by what baseitems.2da says of their kind"""
    if slot not in wardrobe.SLOTS:
        raise ValueError(f"There is no place {slot!r}, only {', '.join(wardrobe.SLOTS)}")
    bit, kinds, out = wardrobe.SLOTS[slot][1], wardrobe.base_items(haks), []
    fits = {number for number, row in kinds.items() if int(str(row.get("EquipableSlots") or "0"), 16) & bit}
    for row in palette.rows("item", files, haks):
        code = row["resref"].lower()
        try:
            data = files.get(f"{code}.uti") or wardrobe.found_file(f"{code}.uti", haks)[0]
        except (ValueError, OSError):  # a palette can name what is in no file
            continue
        if modelbox.field(data, "BaseItem")[0] in fits:
            out.append([code, row["path"][-1], " > ".join(row["path"][:-1])])
    return out


def all_abilities(on):
    rows = rules(on.haks).rows("spells")
    return [(name, [name]) for name in sorted({palette.text_of(int(row["Name"])) for row in rows if str(row.get("Name")).isdigit()} - {"", None, "<DELETED>"})]


def worn(fields, on):
    slots, find = {number: slot for slot, (_, number) in wardrobe.SLOTS.items()}, whole.finder(on.files, on.haks)
    out = []
    for one in fields.get("Equip_ItemList", ()):
        code = str(one.get("EquippedRes") or one.get("TemplateResRef") or "").lower()
        item = one if "BaseItem" in one else find(f"{code}.uti")
        out.append([slots.get(one.struct_id, "somewhere"), creatures.called(item) or code if item is not None else f"{code}, which is in no file"])
    return out


def castable(fields, on):
    """The list that somebody's classes give, and how many places they have, for they are other ones for each"""
    book = reckoner(on.haks)
    many = castables.places(fields, book)
    return {"from": f"spells of {castables.print_of(fields, book)}", "note": " ".join([*(f"{line}." for line in many), "Add one again, and it is there once more a day. If all places are taken, another one goes for it."])
            if many else "None of their classes casts. What they do like a spell stands under Special Abilities."}


PERSON = {  # what creatures.written sets, which isn't in fieldbook.KINDS
    "Basic": {
        "Race": ("Race", Asks("list", lambda fields, field, on: levels.race_name(int(fields.get(field, 6)), rules(on.haks)),
                              {"table": "races", "rows": lambda on: [(name, [name]) for n, row in enumerate(rules(on.haks).rows("racialtypes")) if row.get("Label") for name in (levels.race_name(n, rules(on.haks)),)]})),
        "Gender": ("Gender", names(lambda on: GENDERS, lambda fields, field, _: GENDERS[min(int(fields.get(field, 0)), 4)])),
        "Faction": ("FactionID", names(lambda on: creatures.factions(on.files)[1:], lambda fields, field, on: dict(enumerate(creatures.factions(on.files))).get(int(fields.get(field, 0)), ""))),
        "Alignment": ("", names(lambda on: rules(on.haks).alignments([]), alignment)),
        "Portrait": ("PortraitId", fieldbook.picture.asks),
        "Sound Set": ("SoundSetFile", fieldbook.row(Word, "soundset", "STRREF", "LABEL").asks),
        "Conversation": ("Conversation", fieldbook.talk.asks),
        "Category": ("PaletteID", fieldbook.folder("creature").asks)},
    "Appearance": {
        "Appearance": ("Appearance_Type", fieldbook.row(Word, "appearance", "STRING_REF", "LABEL").asks), "Phenotype": ("Phenotype", fieldbook.row(Int, "phenotype", "Name", "Label").asks),
        "Wings": ("Wings_New", fieldbook.row(Dword, "wingmodel", "LABEL").asks), "Tail": ("Tail_New", fieldbook.row(Dword, "tailmodel", "LABEL").asks)},
    "Statistics": {name: (field, number(1, 250)) for field, name in levels.SCORES.items()},
    "Classes": {"Classes": ("ClassList", Asks("text", classes, {"note": "Such as \"Fighter 6, Blackguard 4\". Hit points, skills, feats and spells follow."})),
                "Template": ("TemplateList", Asks("list", lambda fields, _, on: ", ".join(templates.has(fields, rules(on.haks))), {
                    "table": "templates", "rows": lambda on: [(name, [name]) for name in templates.offered(rules(on.haks))], "searched": True, "note": "It comes on top of what they are: other ability scores, hit points, feats, and a hide that protects them."}))},
    "Feats and Spells": {"Feats": ("FeatList", Asks("each", lambda fields, _, on: [[name, name] for name in feats(fields, on)], {"table": "feats", "rows": all_feats})),
                         "Special Abilities": ("SpecAbilityList", Asks("each", abilities, {"table": "special abilities", "rows": all_abilities, "counts": True, "note": "What they do like a spell. Add it again, and they can do it once more a day."})),
                         "Spells": ("", Asks("each", lambda fields, _, on: castables.now(fields, reckoner(on.haks)), {"counts": True, "of": castable}))},
    "Inventory": {"Wears": ("Equip_ItemList", Asks("worn", lambda fields, _, on: worn(fields, on), {"slots": [slot for slot in wardrobe.SLOTS if slot not in wardrobe.NATURAL]}))}}
PARTS = tuple("Head,Neck,Torso,Belt,Pelvis,Left Shoulder,Left Bicep,Left Forearm,Left Hand,Left Thigh,Left Shin,Left Foot,Right Shoulder,Right Bicep,Right Forearm,Right Hand,Right Thigh,Right Shin,Right Foot".split(","))
TABS = {"creature": ("Basic", "Appearance", "Statistics", "Classes", "Skills", "Feats and Spells", "Inventory", "Scripts", "Advanced", "Comments")}  # the others stay as fieldbook has them


def dye(layer, field):
    return field, Asks("dye", fieldbook.whole_number, {"table": f"colors of {layer}"})


def person(fields, on):
    """{tab: {label: (field, Asks)}} of somebody, with what depends on their body and on the haks"""
    out = {tab: dict(those) for tab, those in PERSON.items()}
    if wardrobe.body(fields, {}, on.haks)[1]:  # only a body that is made of parts has those
        out["Appearance"] |= {layer: dye(layer, field) for layer, field in BODY.items()}
        out["Appearance"] |= {part: (creatures.PARTS[creatures.plain(part)], number(0, 65535, now=lambda fields, field, _: fieldbook.shaped(fields, field))) for part in PARTS}
    else:
        del out["Appearance"]["Wings"], out["Appearance"]["Tail"]
    rank = lambda n: number(0, 127, now=lambda fields, *_: int(those[n]["Rank"]) if n < len(those := fields.get("SkillList", ())) else 0)
    out["Skills"] = {rules(on.haks).skill(n): ("SkillList", rank(n)) for n, row in enumerate(rules(on.haks).rows("skills")) if str(row.get("Name")).isdigit()}
    return out


def made_of(label, fields, haks):
    """Whether an item has this piece: a sword has a top, a middle and a bottom, a ring one picture, and only armor has a neck"""
    model = wardrobe.kind_of(fields, haks)[1]
    return model == (wardrobe.THREE if label.split()[0] in ("Top", "Middle", "Bottom") else wardrobe.ARMOR) if label != "Appearance" else model not in (wardrobe.THREE, wardrobe.ARMOR)


def powers(base, haks, path=""):
    """What such a kind of item can do -> {"rows": [["Damage Bonus > Cold", its name]]}. With a path: how strong that can be, and in "more" what some have to choose besides"""
    book = itemeffects.Effects({"BaseItem": int(base)}, reckoning.Book(haks))
    if not path:
        ways = [[name, *about] for n, name in book.offered().items() for about in ([[one] for one in book.kinds(n).values()] or [[]])]
        return {"rows": sorted([" > ".join(way)] * 2 for way in ways)}
    first, _, about = path.partition(" > ")
    n = next((n for n, name in book.offered().items() if name == first), None)
    kind = next((one for one, name in book.kinds(n).items() if name == about), None if about else 0) if n is not None else None
    if kind is None:
        raise ValueError(f"This kind of item has no power {path}")
    return {"rows": [[name, name] for name in book.values(n).values()], "more": [[name, name] for name in book.second(n, kind)[1].values()]}


def item(fields, on, alone=True):
    """alone: it is a blueprint. One that lies in an area keeps what it can do"""
    told = lambda fields, on: itemeffects.Effects(fields, reckoning.Book(on.haks)).told()
    can = Asks("powers", lambda fields, _, on: [[name, name] for name in told(fields, on)], {"base": int(fields.get("BaseItem", -1))}) if alone else said(told, "The blueprint in the palette is where this is changed.")
    out = {"Properties": {"Properties": ("PropertiesList", can)}}
    if wardrobe.kind_of(fields, on.haks)[1] in (wardrobe.LAYERED, wardrobe.ARMOR):
        out["Appearance"] = {layer: dye(layer, field) for layer, field in DYED.items()}
    return out


def stands(kind, area, files, haks):
    """Where a thing stands in its area. Height counts from the ground"""
    x, y = ((lambda fields, _, on, side=side: round(float(fields.get(f"{side}Position", fields.get(side, 0)) or 0), 2)) for side in "XY")
    wide, deep = (int(load_gff(files[f"{area}.are"])[0].get(side, 1)) * 10 for side in ("Width", "Height"))
    out = {"X": ("", number(0, wide, 0.1, x)), "Y": ("", number(0, deep, 0.1, y))}
    if kind not in FLAT:
        turn = lambda fields, *_: lining.facing(kind, fields)
        plan = plans.Plan(files, haks)
        high = lambda fields, _, on: round(float(fields.get("ZPosition", fields.get("Z", 0)) or 0) - plan.on_ground(area, x(fields, _, on), y(fields, _, on)), 2)
        out |= {"Z": ("", number(-100, 100, 0.1, high)), "Facing": ("", number(0, 360, 5, turn))}
    if kind in ("creature", "placeable", "door"):
        out["Scale"] = "", number(0.1, 10, 0.1, lambda fields, *_: adjusted(fields).get("scale", [1])[0])
    return out


def leans(kind):
    """How its picture is turned and shifted, while the thing itself stays on its spot: what one bumps into and clicks on doesn't move along"""
    if kind not in ("creature", "placeable", "door"):
        return {}
    way = lambda part, n, low, high, step: number(low, high, step, lambda fields, *_: adjusted(fields).get(part, [0, 0, 0])[n])
    return {**{f"Rotation {axis}": ("", way("tilt", n, -360, 360, 5)) for n, axis in enumerate("XYZ")}, **{f"Translation {axis}": ("", way("off", n, -100, 100, 0.1)) for n, axis in enumerate("XYZ")}}


TITLES = {"Rotation X": "Turned like a top", "Rotation Y": "Leans to its front", "Rotation Z": "Leans to its side", "Translation X": "Shifted to its side", "Translation Y": "Shifted to its front or back",
          "Translation Z": "Shifted up or down", "Z": "Height above the ground", "Facing": "Facing (0 north, 90 west, 180 south)", "X": "X, from the west", "Y": "Y, from the south", "Add Items": "Items", "Portrait": "Portrait",
          "Script Set": "Take all from a kept set", "Keep Script Set": "Keep these as a set, called", "Template": "Made into"}


def field_of(label, asks, now, on, more=None):
    """One field in JSON"""
    out = {"label": label, "kind": asks.kind, "now": now, **({"title": TITLES[label]} if label in TITLES else {}), **(more or {})}
    for name, value in asks.more.items():
        if name not in ("rows", "hints", "table", "of"):
            out[name] = value
    table = asks.more.get("table")
    if asks.kind == "list" and table in rowlooks.TABLES:
        out["pictured"] = table
    if asks.kind in ("list", "several", "each") and "rows" in asks.more:
        rows = listed(asks, on, table)
        if len(rows) <= FEW and "pictured" not in out and not asks.more.get("searched"):  # a name in a small list shows nobody how it looks
            out["rows"] = rows
        else:
            out |= {"from": table or label} | ({"shown": next((row[1] for row in rows if row[0] == now), str(now))} if asks.kind == "list" else {})
    elif table:
        out["from"] = table
    if "hints" in asks.more:
        out["hints"] = list(asks.more["hints"](on))
    return out


@functools.lru_cache(maxsize=200)
def of_game(table, haks, rows):
    """The choices that only the game and the haks have a say in stay the same as long as the module has these haks"""
    return alone(rows(fieldbook.On({}, haks)))


def listed(asks, on, table):
    """[[value, its name]] and a second name where the first is there twice"""
    return of_game(table, on.haks, asks.more["rows"]) if table and not table.startswith("folders of") else alone(asks.more["rows"](on))


def alone(rows):
    first = {}
    for _, those in rows:
        first[those[0]] = first.get(those[0], 0) + 1
    return [[value, those[0].strip(), *([those[-1]] if first[those[0]] > 1 and len(those) > 1 and those[-1] != those[0] else [])] for value, those in rows if those[0]]


# ---- one of them ----------------------------------------------------------------------------------------------
def with_sounds(ground, things):
    """The settings of an area stand in two files, and its window has them all, see sheets.window_of"""
    return {**{name: value for name, value in (things.get("AreaProperties") or {}).items() if name not in ground}, **ground}


def sheet(title, kind, tool, given, tabs, notes=()):
    return {"title": title, "kind": kind, "tool": tool, "given": given, "tabs": [{"name": name, "fields": fields} for name, fields in tabs.items() if fields], "notes": list(notes)}


def filled(kind, fields, on, placed="", area=""):
    """{tab: [its fields]} of a window"""
    tabs = {}

    def add(tab, label, asks, *field, now=None):
        try:
            more = asks.more["of"](fields, on) if "of" in asks.more else None
            tabs.setdefault(tab, []).append(field_of(label, asks, asks.now(fields, *field, on) if field else now, on, more))
        except (ValueError, KeyError, IndexError):  # a made-up game, or a hak, lacks the table for it. All the rest is there
            pass
    for tab, label, asks, now in fieldbook.now(kind, fields, on):
        if kind == "item" and tab == "Appearance" and not made_of(label, fields, on.haks):
            continue
        if now is not None and not (placed and creatures.plain(label) == "category"):  # where the palette shows it is a matter of its blueprint
            add(tab, label, asks, now=now)
    more = person(fields, on) if kind == "creature" else item(fields, on, not area) if kind == "item" else {}
    for tab, those in more.items():
        for label, (field, asks) in those.items():
            if not placed or label != "Category":
                add(tab, label, asks, field)
    if kind == "creature" and (bag := next((one for one in tabs.get("Advanced", ()) if one["label"] == "Add Items"), None)):  # beside what they wear, where people look for it
        tabs["Advanced"].remove(bag)
        tabs.setdefault("Inventory", []).append(bag | {"title": "Carries"})
    if placed and kind in popwords.KINDS and (beside := next((those for those in tabs.values() for one in those if one["label"] == "Conversation"), None)):
        at = next(n for n, one in enumerate(beside) if one["label"] == "Conversation")
        beside.insert(at + 1, {"label": "Popup Text", "kind": "text", "title": "Words that float over it", "now": popwords.said(on.files, fields), "most": popwords.MOST})
    if placed and kind in bychance.EVENTS and (beside := next((those for those in tabs.values() for one in those if one["label"] == "Add Items"), None)):
        beside.append({"label": "By Chance", "kind": "chances", "title": "By chance besides" if kind == "placeable" else "Leaves by chance", "now": bychance.now(fields, on), "from": "item", "most": bychance.MOST, "fills": kind == "placeable"})
    if placed and kind in windowbook.EVENTS and windowbook.there(on.files):
        tabs.setdefault("Advanced" if "Advanced" in tabs else next(iter(tabs)), []).append({"label": "Opens A Window", "kind": "list", "now": windowbook.opened_by(fields), "rows": windowbook.offered(on.files),
                                                                                            "note": "A window of the module's own, when a player " + ("uses it." if kind == "placeable" else "steps in.")})
    if placed:
        try:
            tabs["Location"] = [field_of(label, asks, asks.now(fields, field, on), on) for label, (field, asks) in stands(placed, area, on.files, on.haks).items()]
            tabs["Location"].insert(0, {"label": "Fixed in Place", "kind": "tick", "now": fixed.is_so(fields)})
            if those := leans(placed):
                tabs["Tilt and Shift"] = [field_of(label, asks, asks.now(fields, field, on), on) for label, (field, asks) in those.items()]
        except ValueError:  # its tileset is in no hak that is there
            pass
    order = TABS.get(kind, ())
    return dict(sorted(tabs.items(), key=lambda pair: order.index(pair[0]) if pair[0] in order else len(order)))


SHARED = ("tick", "one", "number", "list", "text", "long", "dye")  # what several things can be given together


def together(code, files, on):
    """What several things of one area have in common, for "hall/placeable/0.1.2+creature/4", see in_common"""
    area, _, those = code.partition("/")
    root, whats, all_tabs, kinds = load_gff(files[f"{area}.git"])[0] if f"{area}.git" in files else {}, [], [], []
    for part in those.split("+"):
        its, _, numbers = part.partition("/")
        rows = root.get(ROWS.get(its), ())
        for n in map(int, numbers.split(".")):
            if n >= len(rows):
                raise ValueError(f"{its} {n} isn't in the module any more")
            kinds.append(its)
            whats.append(f"{area} > {its}/{n}")
            all_tabs.append(filled({"store": "merchant"}.get(its, its), dict(rows[n]), on))
    kinds = Counter(kinds)
    title = " and ".join(f"{many} {kind}{'s' * (many > 1)}" for kind, many in kinds.items()) if len(kinds) < 3 else f"{sum(kinds.values())} things"
    return sheet(title, "several", "do_steps", {"each": whats}, in_common(all_tabs))


def bunch(kind, codes, files, on):
    """The same for whole areas ("areas:hall+yard") or for blueprints ("blueprints:guard.utc+cook.utc")"""
    each, all_tabs = [], []
    for code in codes.split("+"):
        if (f"{code}.are" if kind == "areas" else code) not in files:
            raise ValueError(f"{code} isn't in the module any more")
        if kind == "areas":
            ground, things = (load_gff(files[f"{code}.{ending}"])[0] for ending in ("are", "git"))
            all_tabs.append(with_mood(filled("area", with_sounds(ground, things), on)))
            each.append(code)
        else:
            its = KINDS[code[-3:]]
            all_tabs.append(filled(its, load_gff(files[code])[0], on))
            each.append({"tool": "edit_blueprint", "name": code[:-4], "kind": its})
    return sheet(f"{len(each)} {kind}", "several", "do_steps", {"each": each}, in_common(all_tabs))


def with_mood(tabs):
    mood = {"label": "Mood", "kind": "text", "now": "", "note": "In words, such as \"stormy night\" or \"warm evening, light fog\": light, fog, weather, music and sounds follow."}
    return tabs | {"Visual": [mood, *tabs.get("Visual", ())]}


def in_common(all_tabs):
    """{tab: [its fields]} of what all of these have. What isn't the same in all of them has "mixed", and nothing for "now" """
    out = {}
    others = [{(tab, field["label"]): field for tab, fields in tabs.items() for field in fields} for tabs in all_tabs[1:]]
    for tab, fields in all_tabs[0].items():
        for field in fields:
            same = [one.get((tab, field["label"])) for one in others]
            if field["kind"] not in SHARED or field["label"] in ("Category", "Keep Script Set") or any(one is None or one["kind"] != field["kind"] for one in same):  # where the palette shows it is a matter of the blueprint
                continue
            if any(one["now"] != field["now"] for one in same):
                field = {**field, "now": False if field["kind"] in ("tick", "one") else "", "mixed": True}
            if "in" in field:  # a language of which they don't say the same has None
                field = {**field, "in": {name: said if all(one["in"].get(name) == said for one in (*same, field)) else None for name, said in {name: said for one in (*same, field) for name, said in one["in"].items()}.items()}}
            out.setdefault(tab, []).append(field)
    return out


def settings(key, session, haks):
    """All that a window shows of a KEY of panels.py. What it is isn't there: a ValueError"""
    kind, _, code = key.partition(":")
    files, haks = session.check.files(), tuple(haks)
    on = fieldbook.On(files, haks)
    gone = ValueError(f"{key} isn't in the module any more")
    if key == "module":
        return module(files, on)
    if kind == "area":
        if f"{code}.are" not in files:
            raise gone
        ground, things = (load_gff(files[f"{code}.{ending}"])[0] for ending in ("are", "git"))
        tabs = filled("area", with_sounds(ground, things), on)
        tabs.setdefault("Basic", []).append({"label": "Size", "kind": "text", "now": f"{int(ground['Width'])} x {int(ground['Height'])}", "note": "In tiles of 10 m, or \"4 more in the west\". All that stands there stays where it is."})
        tabs["Basic"] += laid_with(str(ground.get("Tileset", "")).lower(), haks)
        tabs["Basic"].append({"label": "Turn", "kind": "list", "now": "", "title": "Turn all of it", "rows": [["", ""], ["left", "a quarter to the left"], ["right", "a quarter to the right"], ["around", "around"]], "note": "Its ground, with all that stands on it."})
        tabs = with_mood(tabs)
        return sheet(palette.spoken(ground.get("Name")) or code, "area", "set_properties", {"what": code}, tabs) | {"levels": hilly(ground, haks)}
    if kind == "tile":  # "hall/3,4", or "hall/3,4-6,5"
        return ground_of(*code.split("/"), files, haks)
    if kind == "things":
        return together(code, files, on)
    if kind in ("areas", "blueprints"):
        return bunch(kind, code, files, on)
    if kind == "thing":
        area, its, n = code.split("/")
        rows = load_gff(files[f"{area}.git"])[0].get(ROWS.get(its), ()) if f"{area}.git" in files else ()
        if int(n) >= len(rows):
            raise gone
        entry = dict(rows[int(n)])
        noted = load_gff(notes)[0].get(ROWS[its], ()) if (notes := session.notes_of(area)) else ()
        if int(n) < len(noted):
            entry["Comment"] = noted[int(n)].get("Comment", "")
        its_kind = {"store": "merchant"}.get(its, its)
        return sheet(creatures.called(entry) or str(entry.get("Tag") or "") or its_kind, its_kind, "set_properties", {"what": f"{area} > {its}/{n}"}, filled(its_kind, entry, on, its, area)) | {"slides": sliding.beside(its_kind, entry, haks), "buttons": bybutton.beside(its, entry, haks)}
    if kind == "blueprint":
        its_kind = KINDS.get(code[-3:])
        if not its_kind or code not in files:
            raise gone
        fields = load_gff(files[code])[0]
        tabs = filled(its_kind, fields, on)
        return sheet(creatures.called(fields) or code[:-4], its_kind, "edit_blueprint", {"name": code[:-4], "kind": its_kind}, tabs, ["A change goes to all of its copies in the areas, too."] if its_kind != "item" else ()) | {"slides": sliding.beside(its_kind, fields, haks)}
    if kind == "quest":
        return quest(code, files)
    if kind == "faction":
        return faction(int(code), files)
    if kind == "talk" and code in files:
        return sheet(code[:-4], kind, "set_properties", {"what": f"conversation > {code[:-4]}"}, filled("talk", talkbook.fields_of(files[code], ""), on))
    if kind == "line" and (talk := code.partition("/"))[0] in files:
        return line(talk[0], talk[2], files, on)
    if kind == "window" and code in files:
        return sheet(windowbook.titled(windowbook.read(files[code])) or code[:-4], kind, "set_properties", {"what": f"window > {code[:-4]}"}, windowbook.tabs(files, code[:-4]))
    if kind == "part" and (own := code.partition("/"))[0] in files:
        window = windowbook.read(files[own[0]])
        return sheet(windowbook.kind_of(windowbook.at(window, own[2])[1]).capitalize(), kind, "set_properties", {"what": f"window > {own[0][:-4]} > {own[2]}"}, windowbook.tabs(files, own[0][:-4], own[2]))
    if kind == "script" and code in files:
        return sheet(code[:-4], kind, "set_properties", {"what": f"script > {code[:-4]}"}, {"Functions": [{"label": "Functions", "kind": "functions", "now": ""}], "Where it hangs": [{"label": "Where it hangs", "kind": "page", "now": key}]})
    raise gone


def module(files, on):
    info = load_gff(files["module.ifo"])[0]
    tabs = filled("module", info, on)
    if area := str(info.get("Mod_Entry_Area") or "").lower():
        turn = round(math.degrees(math.atan2(-float(info.get("Mod_Entry_Dir_X", 0)), float(info.get("Mod_Entry_Dir_Y", 1)))) % 360)
        title = palette.spoken(load_gff(files[f"{area}.are"])[0].get("Name")) if f"{area}.are" in files else area
        tabs["Basic"].append({"label": "Start", "kind": "text", "now": f"{title} at {float(info['Mod_Entry_X']):g}, {float(info['Mod_Entry_Y']):g}, facing {turn}", "title": "Players begin",
                              "note": "The area and the spot in meters, or a thing in it: \"Millbrook at the Well, facing south\"."})
    return sheet(palette.spoken(info.get("Mod_Name")) or "The module", "module", "set_properties", {"what": "module"}, tabs)


def line(file, way, files, on):
    """One line of a talk. Of one that only leads to another it is just when it does"""
    talk = talkbook.Talk(files[file])
    leads = talk.leads(way)
    tabs = filled("line", talkbook.fields_of(files[file], way), on)
    if talk.at(way).part == talkbook.ANSWERS:  # it is always the player who answers
        tabs["Text"] = [one for one in tabs["Text"] if one["label"] != "Speaker"]
    return sheet(f"Line {way}", "line", "set_properties", {"what": f"conversation > {file[:-4]} > {way}"}, {tab: those for tab, those in tabs.items() if not leads or tab == "Text Appears When"},
                 [f"It only leads to line {leads}. What is said there is changed there, for both."] if leads else ())


def quest(tag, files):
    one = next((one for one in books.quests(files) if str(one.get("Tag", "")).lower() == tag.lower()), None)
    if one is None:
        raise ValueError(f"The quest {tag} isn't in the journal any more")
    plain = [{"label": "Name", "kind": "text", "now": palette.spoken(one.get("Name"), colors=True), "colors": True, **tongues.told(one.get("Name"))}, {"label": "Tag", "kind": "text", "now": str(one.get("Tag", "")), "most": 32},
             {"label": "Priority", "kind": "list", "now": books.PRIORITIES[min(int(one.get("Priority", 2)), 4)], "rows": [[name, name.capitalize()] for name in books.PRIORITIES]},
             {"label": "XP", "kind": "number", "now": int(one.get("XP", 0)), "low": 0, "high": 1000000, "step": 1}, {"label": "Comments", "kind": "long", "now": str(one.get("Comment", ""))}]
    entries = [[int(entry["ID"]), palette.spoken(entry.get("Text"), colors=True), bool(int(entry.get("End", 0))), tongues.told(entry.get("Text"))] for entry in one.get("EntryList", ())]
    return sheet(palette.spoken(one.get("Name")) or tag, "quest", "set_properties", {"what": f"journal > {one['Tag']}"}, {"Basic": plain, "Entries": [{"label": "Entries", "kind": "entries", "now": sorted(entries, key=lambda one: one[0])}]})


def faction(n, files):
    names = creatures.factions(files)
    if n >= len(names):
        raise ValueError("This faction isn't in the module any more")
    root = load_gff(files["repute.fac"])[0] if "repute.fac" in files else {"FactionList": (), "RepList": ()}
    thinks = {(int(one["FactionID2"]), int(one["FactionID1"])): int(one["FactionRep"]) for one in root["RepList"]}
    of = lambda who, whom, title: {"label": f"{names[who]} > {names[whom]}", "title": title, "kind": "number", "now": thinks.get((who, whom), books.MISSING), "low": 0, "high": 100, "step": 1}
    own = n >= books.OWN
    basic = [{"label": "Name", "kind": "text", "now": names[n], "most": 32}] if own else []
    if n < len(root["FactionList"]) and own:
        basic.append({"label": "Global", "kind": "tick", "now": bool(int(root["FactionList"][n].get("FactionGlobal", 0))), "title": "Global effect"})
    tabs = {"Basic": basic, "Thinks of others": [of(n, other, names[other]) for other in range(len(names)) if n], "Others think of it": [of(other, n, names[other]) for other in range(1, len(names)) if other != n]}
    return sheet(names[n], "faction", "set_properties", {"what": f"faction > {names[n]}"}, tabs, ["0 to 10 is hostile, 11 to 89 neutral, 90 to 100 friendly.", *([] if own else ["One of the game's own factions, which keep their names."])])


# ---- long lists, once ---------------------------------------------------------------------------------------------
def tables():
    """{name: its Asks} of all lists that are asked for by a name"""
    those = [getattr(one.how, "asks", None) for tabs in (*fieldbook.KINDS.values(), {"": fieldbook.AIR}) for tab in tabs.values() for one in tab.values()]
    those += [asks for tab in PERSON.values() for _, asks in tab.values()]
    return {asks.more["table"]: asks for asks in those if asks and {"table", "rows"} <= asks.more.keys()}


def ground(tileset):
    """What the ground of an area can become, for a palette: [[do, name for shape_terrain or place, name for people, folder, columns, rows]], see Ground in aurora_mcp.py"""
    say = lambda name: tileset.called.get(name, name[:1].upper() + name[1:])
    lies = [name for name in (terrain.lower() for terrain in tileset.terrains) if tilebook.shape([(name, 0)] * 4, tilebook.NONE) in tileset.shapes]  # some terrains are only there beside buildings
    ways = {edge for _, edges in tileset.shapes for edge in edges}
    between = "Corridors and doorways" if tileset.interior else "Roads, streams and walls"
    crossing = [name for name in (crosser.lower() for crosser in tileset.crossers) if name in ways]
    rows = [["paint", say(name), say(name), "Terrain", 1, 1] for name in lies] + [["path", say(name), say(name), between, 1, 1] for name in crossing]
    rows += [[do, "", words, "Height", 1, 1] for do, words in (("raise", "Raise by one level"), ("lower", "Lower by one level"), ("level", "Make flat"))] * bool(tileset.heights)
    rows += [["erase", "", between, "Take away", 1, 1]] * bool(crossing) + [["remove", "", "Features and buildings", "Take away", 1, 1]] * bool(tileset.entries)
    if any(len({n for n, _ in looks}) > 1 for looks in tileset.shapes.values()):
        rows += [["look", "another", "Another tile that fits", "The look of a tile", 1, 1], ["look", "varied", "Mixed, not twice beside each other", "The look of a tile", 1, 1], ["clear", "", "Plain, without rocks and bushes", "The look of a tile", 1, 1]]
    rows.append(["light", "", "Light and movement", "The look of a tile", 1, 1])  # what comes of it stands at the right, see tilelook.py
    for entry in tileset.entries:
        size = tileset.groups[entry["group"]]
        again = f" #{entry['number']}" if entry["number"] else ""
        rows.append(["building", tilebook.shown(entry), entry["path"][-1] + again, " > ".join(entry["path"][:-1]) or "Buildings", size["columns"], size["rows"]])
    return rows


def heights(data, tileset):
    """The level of each corner of an area, the north first, with the name of its terrain, how many meters a level is, and where a building stands, for there the ground can't change"""
    land = Land(data, tileset)
    say = lambda name: tileset.called.get(name, name[:1].upper() + name[1:])
    lines = [[land.corner[(x, y)] for x in range(land.width + 1)] for y in range(land.height, -1, -1)]
    stands = {(x + a, y + b): name for (x, y), name in land.fixed.items() for a in (0, 1) for b in (0, 1)}
    return {"rows": [[high for _, high in line] for line in lines], "ground": [[say(name) for name, _ in line] for line in lines], "step": round(tileset.step, 2), "stands": [[*spot, name] for spot, name in sorted(stands.items())]}


def talk_of(session):
    """The name of the .tlk that the module uses, or "" """
    return str(session.check.fields("module.ifo").get("Mod_CustomTlk", "")) if session else ""


def laid_with(code, haks):
    """[the field for the tileset of an area], or nothing if it is in no hak that is there"""
    try:
        its = tilebook.title(code, haks)
    except (ValueError, OSError):
        return []
    return [{"label": "Tileset", "kind": "list", "now": code, "shown": its, "from": f"tilesets like {code}", "note": "Another look for the same ground, such as a winter. What has no like there is said."}]


def hilly(ground, haks):
    """Whether the ground of an area can be raised"""
    try:
        return bool(tilebook.load(str(ground.get("Tileset", "")).lower(), list(haks)).heights)
    except (ValueError, OSError):  # its tileset is in no hak that is there
        return False


def found_or_none(name, haks=()):
    """A file of the module's haks or the game, or None"""
    try:
        return terrain.found_file(name.lower(), tuple(haks))[0]
    except (ValueError, OSError):
        return None


def ground_of(area, spots, files, haks):
    """The lights and movements of one tile, or of some beside each other"""
    gone, its = ValueError(f"tile:{area}/{spots} isn't in the module any more"), tilelook.box(f"tiles {spots.replace('-', ' to ')}")
    if f"{area}.are" not in files or not its:
        raise gone
    try:
        rows, about = tilelook.now(load_gff(files[f"{area}.are"])[0], its, haks)
    except tilelook.Outside:  # the area has become smaller
        raise gone from None
    tabs = {"Light": [], "Movement": []}
    for name, value, mixed in rows:
        moves = name in tilelook.MOVES
        field = {"label": name, "title": tilelook.spoken(name).capitalize(), "now": value, **({"mixed": True} if mixed else {}), **({"kind": "tick"} if moves else {"kind": "dye", "from": "lights of lamps" if name in tilelook.SMALL else "lights"})}
        tabs["Movement" if moves else "Light"].append(field)
    notes = [about] + ([] if rows else ["Nothing in it shines or moves by itself."])
    return sheet(tilelook.called(its).capitalize(), "tile", "set_properties", {"what": f"{area} > {tilelook.called(its)}"}, tabs, notes)


def finder(session, files, haks):
    """find(name) -> bytes or None: of the module, its haks or the game"""
    return session.finds if hasattr(session, "finds") else lambda one: files.get(one) or found_or_none(one, haks)


def choices(name, session, haks):
    """{"rows": [[value, name, more words]]} of a long list, or {"colors": ["#rrggbb"]} of a chart"""
    files, haks = session.check.files() if session else {}, tuple(haks)
    if name.startswith("colors of ") and (layer := name.removeprefix("colors of ")) in colors.LAYERS:
        return {"colors": ["#%02x%02x%02x" % shade for shade in colors.seen(layer, haks)]}
    if name in ("lights", "lights of lamps"):  # of tiles: each color from dark to bright below the other
        shades, names = (tilelook.chart if name == "lights" else tilelook.small)(haks)
        return {"colors": shades, "names": names, "deep": 4 if name == "lights" else 2}
    if name == "haks" and session:
        return haklist.listed(files, haks, str(session.check.fields("module.ifo").get("Mod_CustomTlk", "")))
    if asked := re.fullmatch(r"files of ([\w ]*?) ?with (.*)", name):  # of the module, its haks and the game
        return allfiles.found(asked[1], asked[2], files, haks)
    if name.startswith("file "):  # one of them: where it is from, and what is in it
        return allfiles.one(name.removeprefix("file "), files, haks, finder(session, files, haks))
    if session and (asked := re.fullmatch(r"button (\w+) of (\S+)", name)):  # what a library asks about whoever is chosen
        return bybutton.asked(asked[1], asked[2], files, haks)
    if session and (asked := re.fullmatch(r"answers of (\w+) of (\S+) (\{.*\})", name, re.S)):  # the calls that come of it
        return bybutton.answered(asked[1], asked[2], files, haks, json.loads(asked[3]))
    if session and (asked := re.fullmatch(r"sliders (\w+) of (\S+)(?: from (\d+))?", name)):
        return sliding.asked(asked[1], asked[2], scenes.Stage(shelf.bench.data / "stage", haks, None, files), int(asked[3] or 0))
    if session and (asked := re.fullmatch(r"slid (\w+) of (\S+) from (\d+) (\{.*\})", name)):  # what an agent would call for it
        return sliding.call(asked[1], asked[2], scenes.Stage(shelf.bench.data / "stage", haks, None, files), int(asked[3]), json.loads(asked[4]))
    if name == "gallery":  # all that one can make, also before a module is open
        return {"rows": gallery.listed()}
    if asked := re.fullmatch(r"gallery (\w+)", name):
        return gallery.one(asked[1])
    if name == "options":  # what the user likes, for all modules
        return {"rows": prefer.listed()}
    if name == "wizard":  # a script out of pieces that are chosen from a list
        return scriptwizard.asked(files, haks)
    if asked := re.fullmatch(r"wizard code (\w+) (\{.*\})", name, re.S):
        return {"code": scriptwizard.code(asked[1], json.loads(asked[2]), haks)}
    if name == "tables":  # the .2da of the game and the haks
        rows = tablebook.listed(haks)
        rows.insert(sum(bool(row[2]) for row in rows), [talktable.NAME, "The module's own texts, which tables name by a number", ""])  # below those that its haks change
        return {"rows": rows}
    if name == f"table {talktable.NAME}":
        return talktable.one(talk_of(session), haks, session.module.stem if session else "")
    if asked := re.fullmatch(rf"row (\d+) of {talktable.NAME}", name):
        return talktable.row(int(asked[1]), talk_of(session), files, haks)
    if name.startswith("table ") and (its := setbook.meant(name.removeprefix("table "))):
        return setbook.one(*its, haks, session.module.stem if session else "")
    if (asked := re.fullmatch(r"row (\d+) of (.+)", name)) and (its := setbook.meant(asked[2])):
        return setbook.row(*its, int(asked[1]), haks)
    if name.startswith("table "):
        return tablebook.one(name.removeprefix("table "), haks, session.module.stem if session else "")
    if asked := re.fullmatch(r"row (\d+) of (\w+)", name):
        return tablebook.row(asked[2], asked[1], haks)
    if name.startswith("window ") and f"{(own := name.removeprefix('window '))}.jui" in files:  # as it is drawn
        return scenes.Stage(shelf.bench.data / "stage", haks, None, files).windowed(own)
    if name == "own hak":
        return {"into": tablebook.into("", haks, session.module.stem if session else "")[0], "endings": hakbox.ENDINGS}
    if name.startswith("hak "):  # what lies in it
        return tablebook.inside(name.removeprefix("hak "), haks, session.module.stem if session else "")
    if name == "earlier" and session:  # how the module was, and with a moment behind it what has changed since then
        return {"rows": filelist.earlier(session.module, session.data / "backups")}
    if name.startswith("since ") and session:
        return {"lines": filelist.since(name.removeprefix("since "), session.module, session.data / "backups", files)}
    if name == "round trip" and session:  # does all of it come through when it is written anew? The module itself is only read
        result = roundtrip.around(session.module, today=True)
        return {"fine": result.fine, "files": result.before, "older": len(result.allowed) + len(result.unconfirmed), "said": result.verdict, "lines": [one.removeprefix("- ") for one in roundtrip.lines(result.left, roundtrip.MOST)]}
    if name == "unused" and session:  # what nothing else in the module names
        return {"rows": [[reading.key_of(file) if file.endswith((".are", ".dlg", ".nss", ".jui")) else f"blueprint:{file}", title, f"{unused.CALLED.get(file[-3:], 'area').capitalize()}: {why}"] for file, title, why in unused.found(files)]}
    if name == "crew":  # who works where, read anew
        return next(filter(None, (ask(True) for ask in shelf.CREW)), {})
    if name == "folder" and session:  # the one for git, and what is new on both sides
        return gitfolder.look(session.module, files)
    if name.startswith("folder ") and session:  # another one than that of the last time
        return gitfolder.look(session.module, files, name.removeprefix("folder "))
    if name.startswith("uses of ") and session:  # who names it elsewhere in the module
        return uses.used(files, name.removeprefix("uses of "))
    if name.startswith("ways from ") and session:  # where a door could lead
        return leadsto.listed(files, name.removeprefix("ways from "))
    if (asked := re.fullmatch(r"join (\S+) with (\S*)", name)) and session:  # the steps for it, which the page takes as they are
        return leadsto.joined(files, *asked.groups(), whole.finder(files, haks))
    if name.startswith("raw ") and session:  # each value as it stands in the file
        given = json.loads(name.removeprefix("raw "))
        return rawfields.seen(files, given["key"], given.get("open", ()), given.get("most"))
    if name == "packs":  # the .erf files, and what is in one
        return filelist.packs()
    if name.startswith("inside "):
        return {"lines": filelist.inside(name.removeprefix("inside "))}
    if name == "Script Set":  # when there are too many of them for a short list
        return {"rows": [[value, *names] for value, names in scriptsets.listed()]}
    if name == "sets":  # of the user's own, for every module
        return {"rows": ownsets.listed()}
    if name == "parts":  # what of the module could go into one
        return {"rows": filelist.parts(files)}
    if name.startswith("palette of ") and (kind := name.removeprefix("palette of ")) in palette.FILES:  # with folders, to be looked through
        return {"rows": [[row["resref"].lower(), row["path"][-1], " > ".join(row["path"][:-1])] for row in palette.rows(kind, files, haks) + barelooks.rows(kind, files, haks)],
                "own": folders.told(kind, files, haks)}
    if name == "classes":  # what somebody can be, first what players can be, too
        book = rules(haks)
        every = [(n, book.name(n), row.get("PlayerClass") == "1") for n, row in enumerate(book.rows("classes")) if row.get("Label") and row.get("Name")]
        return {"rows": [[title, title, "Also for players" if players else "Only for creatures"] for _, title, players in sorted(every, key=lambda one: (not one[2], one[1]))]}
    if name == "text colors":  # for what players read
        return {"rows": [[one, "#%02x%02x%02x" % shade, "color" if one in colortext.NAMED else "style" if one in colortext.STYLES else "also"] for one, shade in colortext.KNOWN.items()]}
    if name == "text names":  # what the game fills in, such as <FirstName>
        return {"rows": [list(one) for one in tokens.table(tuple(haks)) if one[1]]}
    if name.startswith("tilesets like "):  # for an area that is there, those in which most of it stays first
        old = tilebook.load(name.removeprefix("tilesets like "), list(haks))
        rows = [(otherset.alike(old, one), one) for one in (tilebook.load(code, list(haks)) for code in tilebook.every(haks)) if one.file != old.file]
        return {"rows": [[one.file.lower().removesuffix(".set"), one.title, "Nearly all of it stays" if much > 0.8 else "A part of it stays" if much > 0.4 else "inside" if one.interior else "outside"]
                         for much, one in sorted(rows, key=lambda row: (-round(row[0], 1) if row[0] > 0.4 else 0, row[1].title))]}
    if name == "tilesets":  # for a new area
        return {"rows": sorted(([one.file, one.title, "inside" if one.interior else "outside"] for one in (tilebook.load(code, list(haks)) for code in tilebook.every(haks))), key=lambda row: row[1])}
    if name.startswith("ways of ") and f"{(code := name.removeprefix('ways of '))}.git" in files:  # where one can walk
        root = load_gff(files[f"{code}.are"])[0]
        its = tilebook.load(str(root.get("Tileset", "")).lower(), list(haks))
        return ways.Ways(walk.Walk(files[f"{code}.are"], its, haks), ways.entrances(load_gff(files[f"{code}.git"])[0], code, files)).map()
    if name.startswith("floor of ") and f"{(code := name.removeprefix('floor of '))}.git" in files:  # for somebody who walks about there, see toolset/page/play.js: with what stands in their way
        its, git = tilebook.load(str(load_gff(files[f"{code}.are"])[0].get("Tileset", "")).lower(), list(haks)), load_gff(files[f"{code}.git"])[0]
        return {**ways.Ways(walk.Walk(files[f"{code}.are"], its, haks), ways.entrances(git, code, files)).map(), "things": walk.in_the_way(git, haks), "uses": walk.to_use(git), "leads": leadsto.goals(files, code),
                "walks": ways.strolling(files, code, haks), "shut": [f"door/{n}" for n, one in enumerate(git.get("Door List", ())) if int(one.get("Locked", 0) or 0)]}
    if name.startswith("play {") and compiler.PLAYS:  # {"id": .., "at": .., "deeds": [..], "what if": {..}}
        return compiler.PLAYS[-1][0](files, finder(session, files, haks), json.loads(name[5:]))
    if name.startswith("texts with "):  # in all of the module
        rows, many = everywhere.found(files, name.removeprefix("texts with "))
        return {"rows": rows, "many": many}
    if name.startswith("lines of ") and (talk := name.removeprefix("lines of ")) in files:  # a whole conversation, see talkbook.rows
        return {"rows": talkbook.rows(files[talk])}
    if name.startswith("page of ") and (talk := tongues.asked(name.removeprefix("page of ")))[0] in files:  # the same as a text, to be proofread or translated somewhere else: "page of inn.dlg in German"
        return {"text": talkbook.page(files[talk[0]], talk[0][:-4], talk[1])}
    if name.startswith("ground of ") and f"{(code := name.removeprefix('ground of '))}.are" in files:
        its = tilebook.load(str(load_gff(files[f"{code}.are"])[0].get("Tileset", "")).lower(), list(haks))
        return {"rows": ground(its), "tileset": its.file}
    if name.startswith("heights of ") and f"{(code := name.removeprefix('heights of '))}.are" in files:
        return heights(files[f"{code}.are"], tilebook.load(str(load_gff(files[f"{code}.are"])[0].get("Tileset", "")).lower(), list(haks)))
    if (asked := re.fullmatch(r"room in (\w+) for (.+)", name)) and f"{asked[1]}.are" in files:  # while somebody has a building at the mouse
        data = files[f"{asked[1]}.are"]
        its = tilebook.load(str(load_gff(data)[0].get("Tileset", "")).lower(), list(haks))
        return {"rows": Land(data, its).room_for(tilebook.find(its, asked[2])[0]["group"])}
    if name.startswith("code of ") and (script := name.removeprefix("code of ")) in files:
        return {"code": colortext.read(files[script].decode(colortext.WHOLE).replace("\r\n", "\n")), "faults": getattr(session, "faults_in", lambda _: [])(script[:-4])}
    if name.startswith("code of "):  # it hangs somewhere, and the module doesn't have it
        return allfiles.code(name.removeprefix("code of "), files, haks, finder(session, files, haks))
    if (asked := re.fullmatch(r"run of (\w+)\.nss(?: (\{.*\}))?", name, re.S)) and session and compiler.TRIES:  # what it does, played without the game. In the braces: what somebody answered to its questions
        given = json.loads(asked[2] or "{}")
        return compiler.TRIES[-1](asked[1], files, finder(session, files, haks), given, given.pop("by", None))  # by: "hall/trigger/0", who runs it
    if (asked := re.fullmatch(r"talk of (\w+)\.dlg \{(.*)\}", name, re.S)) and session and compiler.TALKS and f"{asked[1]}.dlg" in files:  # {"what if": {..}, "path": [the answers so far]}
        given = json.loads(f"{{{asked[2]}}}")
        return compiler.TALKS[-1][0](asked[1], files, finder(session, files, haks), given.get("what if") or {}, given.get("path") or [])
    if name == "spells to cast" and compiler.CASTS:
        return {"rows": [[one.row, one.name, f"level {one.level}, {'harmful' if one.hostile else 'helpful'}"] for one in compiler.CASTS[-1][0](finder(session, files, haks))]}
    if (asked := re.fullmatch(r"cast of (\d+) (\{.*\})", name, re.S)) and session and compiler.CASTS:  # {"at": "hall/creature/0", "what if": {..}}
        given = json.loads(asked[2])
        return compiler.CASTS[-1][1](int(asked[1]), files, finder(session, files, haks), given.get("what if") or {}, given.get("at"))
    if name in ("item", "creature"):
        return {"rows": [[row["resref"].lower(), row["path"][-1], " > ".join(row["path"][:-1])] for row in palette.rows(name, files, haks)]}
    if asked := re.fullmatch(r"powers of (\d+)(?: > (.+))?", name):  # and with one of them behind it, how strong that can be
        return powers(asked[1], haks, asked[2] or "")
    if name.startswith("spells of "):  # what the classes of somebody cast
        return {"rows": castables.offered(reckoner(tuple(haks)), name.removeprefix("spells of "))}
    if name.startswith("item for "):  # a place on somebody's body
        return {"rows": for_slot(name.removeprefix("item for "), files, haks)}
    if name in ("script", "conversation"):
        endings = (".nss", ".ncs") if name == "script" else (".dlg",)
        return {"rows": [["", "(none)"], *([code, code] for code in sorted({file[:-4] for file in files if file.endswith(endings)}))]}
    if name == "functions":  # that a script can call, and what the game's constants are called
        return {"rows": [row for names in compiler.NAMES for row in names(haks)]}
    if not (asks := tables().get(name)):
        raise ValueError(f"There is no list {name}")
    return {"rows": listed(asks, fieldbook.On(files, haks), name)}
