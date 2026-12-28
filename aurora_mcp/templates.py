"""What the toolset calls a template: it makes a vampire, a lich or a half-dragon of somebody. Which there are says crtemplates.2da, and what each of them brings stands in a text of its own, tmlt_vampire.ini. Both
lie in the game, or in a hak with more of them. So nobody needs the toolset's window for it.

    names(book)                        {what the toolset calls it: its row}. book: a reckoning.Book
    offered(book)                      what one can choose from: those, and a half-dragon of each color
    has(fields, book)                  what was put on top of somebody already, such as ["Vampire", "Half-Dragon, Red"]
    given(fields, "Lich", book, find)  makes that of somebody -> (its name, the fields of a new hide or None). A ValueError says which there are

The toolset gave each of its templates to somebody for us, and test_sheets.py has what came of it. Engine."""
import re

from nwn import gff
from nwn.gff import Byte, Short, Word

import wardrobe
from jobs import DRAGONS, dragon_of
from levels import SCORES, number_in
from palette import text_of

HIDE = wardrobe.SLOTS["creature hide"][1]
HANDS = [wardrobe.SLOTS[f"creature weapon {side}"][1] for side in ("left", "right")]
WEAPONS = ("CWPIERCE", "CWSLASH", "CWSLASHPIERCE")  # bites and claws as the texts call them. The toolset passes over a CWALL, which only the lich has
SAVES = {"SAVEFORT": "fortbonus", "SAVEREF": "refbonus", "SAVEWILL": "willbonus"}
SILVER = "HalfDragon2"  # what all half-dragons are made of: the other one of the game does nothing in the toolset
FROST, CONES = 230, {"Fire": 232, "Acid": 229, "Lightning": 233, "Poison": 234}  # rows of spells.2da: what a half-dragon breathes


def names(book):
    return {text_of(int(row["STRREF"])) or str(row["NAME"]): n for n, row in enumerate(book.rows("crtemplates")) if row.get("NAME") and str(row.get("STRREF")).isdigit()}


def offered(book):
    return [*(name for name in names(book) if not name.lower().startswith("half-dragon")), *(f"Half-Dragon, {color.title()}" for color in DRAGONS)]


def has(fields, book):
    """All half-dragons are made of one template, and their subrace says of which color they are"""
    called, colors = {n: name for name, n in names(book).items()}, [f"Half-Dragon, {color.title()}" for color in DRAGONS]
    dragons = iter([part for part in str(fields.get("Subrace", "")).split("; ") if part in colors])
    those = [called.get(int(one["TemplateID"]), "") for one in fields.get("TemplateList", ())]
    return [next(dragons, name) if name.lower().startswith("half-dragon") else name for name in those if name]


def listed(about, kind, *more):
    """[(its name in the tables, other values)] of its feats, skills or special abilities, which have numbers"""
    return [(about[f"{kind}LABEL{n}"], *(about.get(f"{kind}{key}{n}", "") for key in more)) for n in range(1, number_in(about, f"{kind}COUNT") + 1) if f"{kind}LABEL{n}" in about]


def tougher(fields, die, book):
    """The hit points that a larger hit die brings: half of what it is larger for each level, and all of it for the first one of a player class, which always gets the most"""
    more = [level * max(0, die - max(book.die(fields), number_in(book.rules.about(n), "HitDie"))) / 2 for n, level in book.classes(fields)]
    if more and book.rules.about(book.classes(fields)[0][0]).get("PlayerClass") == "1":
        more[0] *= 1 + 1 / book.classes(fields)[0][1]
    return int(int(fields.get("HitPoints", 0)) + sum(more))


def mixed(hide, new):
    """Whoever has a hide already gets one with what both can do"""
    has = {(int(one["PropertyName"]), int(one["Subtype"])) for one in hide.get("PropertiesList", ())}
    return gff.Struct(hide.struct_id, **{**hide, "PropertiesList": gff.List([*hide.get("PropertiesList", ()), *(one for one in new.get("PropertiesList", ()) if (int(one["PropertyName"]), int(one["Subtype"])) not in has)])})


def given(fields, wish, book, find):
    """Changes the fields of somebody. What they are already stays, a silver half-dragon can become a vampire, too"""
    color, every = dragon_of(wish), names(book)
    title = next((name for name, n in every.items() if (book.row("crtemplates", n)["NAME"] == SILVER if color else name.lower() == " ".join(str(wish).split()).lower())), None)
    if not title:
        raise ValueError(f"There is no template {wish!r}. There are: {'; '.join(every)}; and Half-Dragon, {', '.join(DRAGONS)}. Nothing was changed.")
    about, number = book.template(every[title]), lambda key: number_in(about, key)
    if die := number("NEWHD"):
        fields["HitPoints"] = fields["CurrentHitPoints"] = Short(tougher(fields, die, book))
    for key in SCORES:
        fields[key] = Byte(min(255, int(fields.get(key, 10)) + number(key.upper())))
    for name, key in (("LawfulChaotic", "ALIGNLAWCHAOS"), ("GoodEvil", "ALIGNGOODEVIL")):
        if key in about:
            fields[name] = Byte(number(key))
    for key, name in SAVES.items():
        fields[name] = Short(int(fields.get(name, 0)) + number(key))
    fields["NaturalAC"] = Byte(min(255, int(fields.get("NaturalAC", 0)) + number("BONUSAC")))
    fields["TemplateList"] = gff.List([*fields.get("TemplateList", ()), gff.Struct(5, TemplateID=Word(every[title]))])
    called = f"Half-Dragon, {color.title()}" if color else text_of(number("SUBRACESTRREF")) or title
    fields["Subrace"] = gff.CExoString("; ".join(filter(None, (str(fields.get("Subrace", "")), called))))
    row = lambda table, column, label: next((n for n, one in enumerate(book.rows(table)) if label and re.sub(r"\W|_", "", str(one.get(column) or "")).lower() == re.sub(r"\W|_", "", label).lower()), None)
    if (race := row("racialtypes", "Label", about.get("NEWRACE", ""))) is not None:
        fields["Race"] = Byte(race)
    feats = [int(one["Feat"]) for one in fields.get("FeatList", ())]
    feats += [feat for label, in listed(about, "FEAT") if (feat := row("feat", "LABEL", label)) is not None and feat not in feats]
    fields["FeatList"] = gff.List([gff.Struct(1, Feat=Word(feat)) for feat in feats])
    ranks = [int(one["Rank"]) for one in fields.get("SkillList", ())]
    ranks += [0] * (len(book.rows("skills")) - len(ranks))
    for label, rank in listed(about, "SKILL", "RANK"):
        if (skill := row("skills", "Label", label)) is not None:
            ranks[skill] = min(255, ranks[skill] + int(rank or 0))
    fields["SkillList"] = gff.List([gff.Struct(0, Rank=Byte(rank)) for rank in ranks])
    does = [(spell, int(level or 1)) for label, level in listed(about, "SPECIALABILITY", "CASTERLEVEL")
            if (spell := row("spells", "Label", label)) is not None and not str(book.row("spells", spell).get("Master") or "").isdigit()]  # what is only one choice of another spell isn't in its list
    if color:
        side, breath = DRAGONS[color]
        fields["LawfulChaotic"], fields["GoodEvil"] = (Byte(value) for value in book.rules.alignments([])[side])
        does = [(CONES[breath], 0) if spell == FROST and breath != "Frost" else (spell, level) for spell, level in does]
    fields["SpecAbilityList"] = gff.List([*fields.get("SpecAbilityList", ()), *(gff.Struct(4, Spell=Word(spell), SpellFlags=Byte(1), SpellCasterLevel=Byte(level)) for spell, level in does)])
    wears, hide = {one.struct_id: one for one in fields.get("Equip_ItemList", ())}, None
    for weapon in filter(None, map(about.get, WEAPONS)):
        if free := [slot for slot in HANDS if slot not in wears]:
            wears[free[0]] = gff.Struct(free[0], EquippedRes=gff.ResRef(weapon.lower()))
    if skin := about.get("CQUALITIES", "").lower():
        old, new = (find(f"{code}.uti") if code else None for code in (str(wears.get(HIDE, {}).get("EquippedRes", "")).lower(), skin))
        hide = mixed(old, new) if old and new and old != new else None
        wears.setdefault(HIDE, gff.Struct(HIDE, EquippedRes=gff.ResRef(skin)))
    fields["Equip_ItemList"] = gff.List([wears[slot] for slot in sorted(wears)])
    return f"Half-Dragon, {color.title()}" if color else title, hide
