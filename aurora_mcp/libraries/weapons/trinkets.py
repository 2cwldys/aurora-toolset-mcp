"""Rings, amulets, belts, boots, gloves and bracers with powers: "a ring that gives +4 to Lore". They look as those of the game do, or, if a sentence says more of their look, as outfits.py makes them, and
get the magic that weapons get from their sentence, see magic.py. Without this file make_thing took such a ring for one of stone that lies in a meadow"""
import copy
import re

from nwn import gff

import armory
import creatures
import footprint
import magic
import naming
import outfits
import palette
import wardrobe
from module_check import load_gff
from shelf import Maker, Thing, bench

LIKE = {"boots": "nw_it_mboots003", "gloves": "nw_it_mglove001", "bracers": "nw_it_mbracer001", "belt": "nw_it_mbelt009", "ring": "nw_it_mring022", "amulet": "nw_it_mneck021"}  # whose shape they get
METALS = {"ring": {"copper": "nw_it_mring021", "bronze": "nw_it_mring021", "gold": "nw_it_mring023", "golden": "nw_it_mring023", "silver": "nw_it_mring022"},
          "amulet": {"copper": "nw_it_mneck020", "bronze": "nw_it_mneck020", "gold": "nw_it_mneck022", "golden": "nw_it_mneck022", "silver": "nw_it_mneck021"}}
NOUN = "|".join(f"(?P<{what}>{outfits.THINGS[what].words})" for what in LIKE)
ONE = re.compile(rf"(?i)^(?:(?:an?|the|some|(?:a )?pair of) )*(?P<look>(?:[a-z'-]+ ){{0,3}}?)(?P<noun>{NOUN})(?P<more> .+|,.+)?$")
OF = re.compile(rf"(?i)\b({'|'.join(outfits.THINGS[what].words for what in LIKE)}) of ")  # "gloves of haste" are such with haste
MARK = "make_thing: "  # as in smithy.py


def meant(sentence, haks=()):
    """-> (which of LIKE, what is left of the sentence, [magic.Magic]), or None if it is about no such thing, or gives it no powers"""
    text = " ".join(sentence.split())
    for words in dict.fromkeys((text, OF.sub(r"\1 with ", text, count=1))):
        rest, powers = magic.taken(words, haks)
        if powers and (hit := ONE.match(rest)):
            return next(what for what in LIKE if hit[what]), rest, powers
    return None


def ready(sentence, own, haks):
    """The palette's row if such a thing is there by exactly this name: "a ring of protection +2" """
    words = re.sub(wardrobe.ARTICLES, "", " ".join(sentence.lower().split()).rstrip(" .!"))
    return wardrobe.found(words, palette.rows("item", own, tuple(haks))) if ONE.match(words) and " " in words else None


def claims(name, sentence, own):
    haks, one = tuple(bench.module_haks()), naming.how_many(sentence)[1]
    return bool(meant(one, haks) or not name and ready(one, own, haks))


def title_of(what, noun, look, effects):
    """Ring of Lore, or Gold Ring if it can do several things"""
    kinds = {hit[1].strip() for one in effects if (hit := re.search(r": ([^\[:]+)", one))}
    return wardrobe.titled(f"{look}{noun}".strip()) + (f" of {kinds.pop()}" if len(kinds) == 1 and len(effects) == 1 else "")


def made(rows, tools):
    """shelf.Maker.made"""
    files, blueprints, out = {}, {}, []
    for n, (name, sentence) in enumerate(rows):
        many, one = naming.how_many(" ".join(sentence.split()))
        its, own = meant(one, tools.haks), tools.own | blueprints
        if not its:
            row = ready(one, own, tools.haks)
            out.append(Thing(n, row["resref"].lower(), row["path"][-1], False, f"{row['path'][-1]!r} is in the palette already, blueprint {row['resref'].lower()}.", many=many))
            continue
        what, rest, powers = its
        hit, said = ONE.match(rest), []
        look, more = hit["look"].lower(), (hit["more"] or "").strip(" ,")
        if outfits.claims(rest):  # a ruby, runes, spurs: a look that the game has none of
            some, new, things = armory.made([(name, rest)], tools)
            code = things[0].code
            files, fields, title, fresh, picture = files | some, tools.opened(new[f"{code}.uti"]), things[0].title, things[0].fresh, things[0].picture
            said += magic.put_on(fields, powers, tools.haks)
            told = things[0].told
        else:
            metal = next((word for word in look.split() if word in METALS.get(what, ())), "")
            fields, picture = copy.deepcopy(wardrobe.blueprint(METALS[what][metal] if metal else LIKE[what], own, tools.haks)), None
            like = palette.spoken(fields["LocalizedName"])
            fields |= {"PropertiesList": gff.List([]), "Description": gff.CExoLocString(0xFFFFFFFF, {}), "DescIdentified": gff.CExoLocString(0xFFFFFFFF, {}), "Plot": gff.Byte(0), "Cursed": gff.Byte(0), "Identified": gff.Byte(1)}
            said += magic.put_on(fields, powers, tools.haks)
            there = {file[:-4]: (palette.spoken(had["LocalizedName"]), footprint.wish_in(had.get("Comment", ""), MARK)) for file, data in own.items() if file.endswith(".uti") for had in [load_gff(data)[0]]}
            title = name or title_of(what, hit["noun"], look, re.findall(r"[^;]+", said[0].removeprefix("Its magic: ")) if said and said[0].startswith("Its magic") else [])
            same = next((code for code, (old, wish) in there.items() if wish and (old.lower() == name.lower() if name else wish == one)), None)
            code, fresh = same or tools.code(wardrobe.unmistakable(title), {*blueprints}), not same
            fields |= {"LocalizedName": creatures.text(title), "TemplateResRef": gff.ResRef(code), "Tag": gff.CExoString(code.upper())}
            fields["Comment"] = gff.CExoString(footprint.with_wish("", one, MARK))
            unused = [word for word in f"{look} {more}".split() if word != metal and word not in ("magic", "magical", "enchanted", "with", "and", "that", "which")]
            told = f"{'Made' if fresh else 'Changed'} {title!r}, blueprint {code}: it looks like {like}." + (f" Not used: {' '.join(unused)}." if unused else "")
        blueprints[f"{code}.uti"] = tools.packed(fields, b"UTI ")
        out.append(Thing(n, code, title, fresh, " ".join([told, *(f"{line}." for line in said)]), picture, many, hint=f"To change it: make_thing again with name={title!r}."))
    return files, blueprints, out


MAKER = Maker(claims, made, apart=True, worn=lambda *_: None)  # what somebody wears: dressing.py and wardrobe.py understand it
