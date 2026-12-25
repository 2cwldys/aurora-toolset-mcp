"""Clothes from a sentence: armor, robes, helmets and cloaks of the game in colors of their own, as an item of the module. "black full plate with gold trim" """
import io
import re
from collections import namedtuple

from nwn import gff

import creatures
import naming
import plans
import wardrobe
from module_check import load_gff
from shelf import Maker, Thing, bench

Sewn = namedtuple("Sewn", "code title said fresh")  # fresh: it is new
FINERY = r"robes?|gowns?|dress(?:es)?|clothes|clothing|garments|attire|outfits?|garb|vestments"
FINE = ((re.compile(rf"\b(?:royal|regal|kingly|queenly|majestic) ({FINERY})\b(?! with)", re.I), r"purple \1 with gold trim"),
        (re.compile(rf"\b(?:rich|fine|elegant|fancy|expensive|exquisite) ({FINERY})\b(?! with)", re.I), r"burgundy \1 with gold trim"))  # for wardrobe.FINE
SOMEBODY = {"Appearance_Type": 6}  # a human: anything can be tried on
GIVEN = "PropertiesList Cost AddCost Charges Plot Cursed Stolen Identified PaletteID Tag Comment VarTable".split()  # what somebody may have given a thing since it was made
DISH = re.compile(r"(?<!full )(?<!half )(?<!full-)(?<!half-)\bplates?\b(?![ -]?(?:armou?r|mail))", re.I)  # "a gold plate" is for the table


def made(sentence, name="", own=None, haks=()):
    """-> (Sewn, {file name: bytes} or {} if the game or the module has exactly this), or None if it is not about clothes. The name of an item of the module means that one"""
    if DISH.search(sentence):
        return None
    plan = plans.Plan(own, haks)
    try:
        puts, _ = plan.outfit([sentence], SOMEBODY, later=True)
    except ValueError:
        return None
    slot, row = next(((slot, row) for slot, row in puts.items() if row), (None, None))
    if slot not in wardrobe.CLOTHES or len(puts) > 1:
        return None
    code, title, said = row["resref"].lower(), row["path"][-1], "; ".join(plan.notes)
    if code not in plan.made:
        return Sewn(code, title, "", False), {}
    fields, kind = load_gff(plan.made[code])
    said = "a cloak without magic. The game shows it on people, the toolset doesn't" if slot == "cloak" else said.split("): ", 1)[-1]
    title, fresh = name.strip() or wardrobe.titled(title), True
    taken = {file[:-4]: load_gff(data)[0] for file, data in (own or {}).items() if file.endswith(".uti")}
    same = [n for n, entry in taken.items() if name and int(entry["BaseItem"]) == int(fields["BaseItem"]) and title.lower() in plans.names_of(entry)]
    if name:
        code, fresh = (same[0], False) if same else (wardrobe.code_of(wardrobe.unmistakable(title), set(taken)), True)
    old = taken[code] if same else {"Tag": gff.CExoString(code.upper())}
    fields |= {"LocalizedName": creatures.text(title), "TemplateResRef": gff.ResRef(code)} | {field: old[field] for field in GIVEN if field in old}  # another color takes no magic away, and no tag that a script looks for
    fields |= {field: old[field] for field in ("Description", "DescIdentified") if getattr(old.get(field), "entries", None)}
    out = io.BytesIO()
    gff.write(out, fields, kind)
    return Sewn(code, title, said, fresh), {f"{code}.uti": out.getvalue()}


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
