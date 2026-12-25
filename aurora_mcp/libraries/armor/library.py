"""Armor and clothes of an own shape: what this library brings along. It has no tool of its own: make_thing, make_person and preview ask it. armorforms.py and capes.py hold the forms, one more is one more entry
there; relief.py paints them; shells.py lays them around a body; armory.py and mantles.py understand the words and make the items"""
import re

import armory
import mantles
import palette
import wardrobe
from module_check import load_gff
from shelf import GIVERS, MAKERS, Giver, Library, Maker, bench

here = Library(__file__, "1.1", "armor, clothes and cloaks of an own shape and whole sets, from a sentence, in every color of the toolset",
               tries=[("a castle room with an old knight in spiked black plate armor and a horned helmet", {
                       "the knight": lambda old, new: bool(new.who(".*knight")),
                       "in armor": lambda old, new: any(2 in one["worn"] for one in new.who(".*knight")),
                       "with a helmet": lambda old, new: any(1 in one["worn"] for one in new.who(".*knight"))})])


def opened(data):
    return load_gff(data)[0]


def heard(line, haks=()):
    """"in the full Frostguard set", "in spiked black plate with a red skull on the chest" -> (the line without it, ("set", its name, that line) or ("own", the words, that line))"""
    own = bench.own_files() if hasattr(bench, "own_files") else {}
    if hit := armory.group_in(line, armory.those_of(own, opened)):
        rest = " ".join(line.replace(hit[0], " ", 1).split())
        return rest, ("set", hit[1], rest)
    if hit := armory.worn_in(line):
        rest = " ".join(line.replace(hit[0], " ", 1).split())
        return rest, ("own", hit[1], rest)
    return line, None


def cloaked(line, haks=()):
    """"with a ragged black cloak with a silver skull on the back" -> (the line without it, ("cloak", those words, that line))"""
    if hit := mantles.worn_in(line):
        rest = " ".join(line.replace(hit[0], " ", 1).split())
        return rest, ("cloak", hit[1], rest)
    return line, None


def before(person, gift, old, tools):
    """Makes what they shall wear, and puts it on instead of the usual clothes"""
    if not gift:
        return person, {}, {}, []
    kind, what, rest = gift
    files, prints, things = ({}, {}, []) if kind == "set" else (mantles if kind == "cloak" else armory).made([("", what)], tools)
    own = tools.own | prints
    codes = armory.codes_of(what, own, tools.opened) if kind == "set" else [things[0].code]
    rows = palette.rows("item", own, tools.haks)
    said = [phrase for phrase in person.wears if f"{phrase}.uti" in own or kind == "set" and was_said(phrase, rest)]  # "in the full Frostguard set, with a flaming axe": the axe counts, and so does a cloak just made
    wanted = {place for phrase in said for place in places(phrase, rows, own, tools.haks)}
    codes = [code for code in codes if not wanted & {*places(code, rows, own, tools.haks)}]
    taken = wanted | {place for code in codes for place in places(code, rows, own, tools.haks)}
    usual = [phrase for phrase in person.wears if phrase not in said and not taken & {*places(phrase, rows, own, tools.haks)}]
    return person._replace(wears=[*codes, *said, *usual], ready=False, named=False), files, prints, [thing.told.rstrip(".") for thing in things]


def was_said(phrase, rest):
    """Whether the user named that thing, or it only belongs to the trade"""
    noun = re.split(r" with |: ", phrase.lower().removeprefix("left hand: "))[0].split()
    return bool(noun) and re.search(rf"\b{re.escape(noun[-1])}s?\b", rest.lower()) is not None


def places(phrase, rows, own, haks):
    """The places on the body that a thing takes, given as its code or in words"""
    def of(code):
        item = wardrobe.blueprint(code, own, haks)
        return ["right hand", "left hand"] if wardrobe.both_hands(item, 3, haks) else wardrobe.kind_of(item, haks)[2][:1]
    if f"{phrase}.uti" in own:
        return of(phrase)
    try:
        wear = wardrobe.understood(phrase, rows)
    except ValueError:  # a weapon or shield with a look of its own, which isn't made yet
        if re.search(r"\bshield\b|^left hand:", phrase.lower()):
            return ["left hand"]
        words = phrase.lower().split(" with ")[0].split()
        row = next((row for n in (2, 1) if (row := wardrobe.found(" ".join(words[-n:]), rows))), None)
        return of(row["resref"]) if row else ["right hand"]
    if wear.slot or not wear.row:
        return [wear.slot]
    return of(wear.row["resref"])


MAKERS.append(Maker(mantles.claims, mantles.made))
MAKERS.append(Maker(armory.claims, armory.made))
GIVERS.append(Giver(cloaked, lambda fields, gift, files, haks, title: [], lambda gift: "", None, before))
GIVERS.append(Giver(heard, lambda fields, gift, files, haks, title: [], lambda gift: "", None, before))
