"""Clothes from a sentence: armor, robes, helmets and cloaks of the game in colors of their own, as an item of the module. "black full plate with gold trim" """
import contextlib
import copy
import re
from collections import namedtuple

from nwn import gff
from nwn.types import FileMagic

import creatures
import naming
import plans
import wardrobe
from module_check import load_gff, packed
from shelf import Maker, Thing, bench

Sewn = namedtuple("Sewn", "code title said fresh")  # fresh: it is new
FINERY = r"robes?|gowns?|dress(?:es)?|clothes|clothing|garments|attire|outfits?|garb|vestments"
FINE = ((re.compile(r"\b(?:royal|regal|kingly|queenly|majestic) (?:clothes|clothing|garments|attire|outfits?|garb)\b", re.I), "regalia"),  # plainwear.py has them, of any color
        (re.compile(rf"\b(?:royal|regal|kingly|queenly|majestic) ({FINERY})\b(?! with)", re.I), r"purple \1 with gold trim"),
        (re.compile(rf"\b(?:rich|fine|elegant|fancy|expensive|exquisite) ({FINERY})\b(?! with)", re.I), r"burgundy \1 with gold trim"))  # for wardrobe.FINE
SOMEBODY = {"Appearance_Type": 6}  # a human: anything can be tried on
GIVEN = "PropertiesList Cost AddCost Charges Plot Cursed Stolen Identified PaletteID Tag Comment VarTable".split()  # what somebody may have given a thing since it was made
ASKED = re.compile(r"\b(?:make (?:it|them)|please|now|instead|also)\b", re.I)  # "make it blue, please" says no more than "blue"
DISH = re.compile(r"(?<!full )(?<!half )(?<!full-)(?<!half-)\bplates?\b(?![ -]?(?:armou?r|mail))", re.I)  # "a gold plate" is for the table


def made(sentence, name="", own=None, haks=()):
    """-> (Sewn, {file name: bytes} or {} if the game or the module has exactly this), or None if it is not about clothes. The name of clothes in the module means those: then a color is enough,
    "dark red with silver trim", and they keep their cut"""
    if DISH.search(sentence):
        return None
    taken = {file[:-4]: load_gff(data)[0] for file, data in (own or {}).items() if file.endswith(".uti")} if name else {}
    mine = {slot: code for code, entry in taken.items() if name.strip().lower() in plans.names_of(entry) for slot in wardrobe.kind_of(entry, haks)[2][:1] if slot in wardrobe.CLOTHES}
    somebody = SOMEBODY | {"Equip_ItemList": [gff.Struct(wardrobe.SLOTS[slot][1], EquippedRes=gff.ResRef(code)) for slot, code in mine.items()]}  # in what is meant, as if it was said to whoever wears it
    for words in (sentence, *(f"{slot}: {ASKED.sub(' ', sentence)}" for slot in wardrobe.CLOTHES if slot in mine)):
        plan = plans.Plan(own, haks)
        with contextlib.suppress(ValueError):
            puts, _ = plan.outfit([words], somebody, later=True)
            break
    else:
        return None
    slot, row = next(((slot, row) for slot, row in puts.items() if row), (None, None))
    if slot not in wardrobe.CLOTHES or len(puts) > 1:
        return None
    code, title, said = row["resref"].lower(), row["path"][-1], "; ".join(plan.notes)
    own_name = name.strip() and slot not in mine and name.strip().lower() != title.lower()  # "a leather armor" that shall be called Old Leather is a copy with that name
    if code not in plan.made and mine.get(slot, code) == code and not own_name:
        return Sewn(code, title, "", False), {}
    fields = load_gff(plan.made[code])[0] if code in plan.made else copy.deepcopy(wardrobe.blueprint(code, own, haks))  # another thing looks like that already, and this one is to look so, too
    looks = title
    title, fresh = name.strip() or wardrobe.titled(title), slot not in mine
    if name:
        code = wardrobe.code_of(wardrobe.unmistakable(title), set(taken)) if fresh else mine[slot]
    old = {"Tag": gff.CExoString(code.upper())} if fresh else taken[code]
    fields |= {"LocalizedName": creatures.text(title), "TemplateResRef": gff.ResRef(code)} | {field: old[field] for field in GIVEN if field in old}  # another color takes no magic away, and no tag that a script looks for
    fields |= {field: old[field] for field in ("Description", "DescIdentified") if getattr(old.get(field), "entries", None)}
    said = f"a cloak{'' if fields.get('PropertiesList') else ' without magic'}. The game shows it on people, the toolset doesn't" if slot == "cloak" else said.split("): ", 1)[-1] or (f"it looks like {looks}" if own_name else "it looks like that now")
    return Sewn(code, title, said, fresh), {f"{code}.uti": packed(fields, FileMagic(b"UTI "))}


def told_of(one):
    if not one.said and not one.fresh:
        return f"{one.title!r} is in the palette already, blueprint {one.code}."
    return f"{'Made' if one.fresh else 'Changed'} {one.title!r}, blueprint {one.code}: {one.said}."


def claims(name, sentence, own):
    return bool(made(naming.how_many(sentence)[1], name, own, tuple(bench.module_haks())))


def all_made(rows, tools):
    """shelf.Maker.made: blueprints alone, for they need no file in a hak"""
    blueprints, out = {}, []
    for n, (name, sentence) in enumerate(rows):
        many, one = naming.how_many(sentence)
        if not (sewn := made(one, name, tools.own | blueprints, tools.haks)):
            raise ValueError(f"No clothes or armor of the game are understood in {sentence!r}")
        blueprints |= sewn[1]
        out.append(Thing(n, sewn[0].code, sewn[0].title, sewn[0].fresh or not sewn[0].said, told_of(sewn[0]), many=many))  # one that is there already isn't changed
    return {}, blueprints, out


MAKER = Maker(claims, all_made, apart=True, worn=lambda *_: None)  # what somebody wears is colored in the toolset, by itself
