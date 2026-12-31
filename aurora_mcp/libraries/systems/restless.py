"""Undead that rise again: puts it into a module, reads it back, and takes it away again. risewords.py understands the sentence, scripts/au_rise.nss does it in the game. All of it are a few variables of the module and of areas, the script at
two events of the module, a stake in the palette, and a mark on each coffin"""
import re
from pathlib import Path

from nwn import gff
from nwn.types import FileMagic

import module_check
import questing
import whole
from dying import people_and_things
from module_check import packed, variables_of, with_variables
from risewords import KINDS, Rule, listed

SCRIPT, FILE, STAKE = "au_rise", "module.ifo", "au_stake"
SCRIPTS = Path(__file__).with_name("scripts")
EVENTS = {"Mod_OnHeartbeat": "AU_NEXT_RISE_BEAT", "Mod_OnActvtItem": "AU_NEXT_RISE_ITEM"}  # {event: the variable with the script that stood there before}
COFFIN = re.compile(r"\b(?:coffins?|sarcophag(?:us|i)|caskets?|open\s+graves?|tombs?)\b", re.I)
LOOKS = {19, 20, 21, 302, 761}  # rows of placeables.2da: three sarcophagi, a tomb and one more sarcophagus
SHOWN = {"skelet": "skeletons", "mummy": "mummies", "lich": "liches"}
STANDS = "Nothing was changed."
UNDEAD = 24  # a row of racialtypes.2da
ICON = 52  # of BaseItem 79: a piece of wood with a sharp end


def rule_of(module):
    """The rules that are there, or None"""
    had = variables_of(module.root(FILE))
    if "AU_RISE_AFTER" not in had:
        return None
    return Rule(*(type(usual)(had.get(f"AU_RISE_{field.upper() if field != 'but' else 'NOT'}", type(usual)())) for field, usual in Rule()._asdict().items()))


def places(module):
    """({areas where alone they rise}, {areas where they don't})"""
    own = {area: int(variables_of(module.git(area)).get("AU_RISE", 0)) for area in module.titles}
    return {area for area, n in own.items() if n > 0}, {area for area, n in own.items() if n < 0}


def coffins(module):
    return [(area, one) for area, kind, one in people_and_things(module) if kind == "thing" and int(variables_of(one).get("AU_COFFIN", 0))]


def may_be_coffins(module):
    return [(area, one) for area, kind, one in people_and_things(module) if kind == "thing" and (int(one.get("Appearance", 0)) in LOOKS or any(COFFIN.search(name) for name in questing.full_names(one)))]


def undead(module):
    """[(area, its fields)] of all undead that stand in the module"""
    return [(area, one) for area, kind, one in people_and_things(module) if kind == "creature" and int(one.get("Race", -1)) == UNDEAD]


def script_files():
    return {f"{SCRIPT}.nss": (SCRIPTS / f"{SCRIPT}.nss").read_bytes().replace(b"\r\n", b"\n"), f"{SCRIPT}.ncs": (SCRIPTS / f"{SCRIPT}.ncs").read_bytes()}


def blueprints():
    said = "Hard wood with a sharp end. Use it on one of the undead that lies on the ground, and it won't rise again."
    use = gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(329), CostTable=gff.Byte(3), CostValue=gff.Word(13), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))  # used on somebody. The script takes it away, for only it knows whether it did anything
    item = gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(STAKE), Tag=gff.CExoString(STAKE.upper()), BaseItem=gff.Int(79), LocalizedName=whole.words("Wooden Stake"), Description=whole.words(said), DescIdentified=whole.words(said), Charges=gff.Byte(0),
                      Cost=gff.Dword(5), AddCost=gff.Dword(5), Cursed=gff.Byte(0), Plot=gff.Byte(0), Stolen=gff.Byte(0), Identified=gff.Byte(1), StackSize=gff.Word(1), ModelPart1=gff.Byte(ICON), PropertiesList=gff.List([use]),
                      PaletteID=gff.Byte(23), Comment=gff.CExoString("The library systems made it: it ends undead that would rise again"))
    return {f"{STAKE}.uti": packed(item, FileMagic(b"UTI "))}


def marks(module, area, value):
    if int(variables_of(module.git(area)).get("AU_RISE", 0)) != (value or 0):
        with_variables(module.git(area, changes=True), {"AU_RISE": value or None})


def off(module):
    root = module.root(FILE)
    module.changed.add(FILE)
    for event in EVENTS:
        module_check.taken_out(root, event, SCRIPT)
    with_variables(root, {}, lambda name: re.fullmatch(r"AU_RISE_\w+", name) is not None)
    for area in module.titles:
        marks(module, area, None)
    unmarked(module)


def unmarked(module):
    for area, one in coffins(module):
        module.git(area, changes=True)
        with_variables(one, {"AU_COFFIN": None})


def laid(module, rule, only=(), never=()):
    """only, never: areas"""
    off(module)
    root = module.root(FILE)
    for event in EVENTS:
        root.setdefault(event, gff.ResRef(""))
        module_check.in_front(root, event, SCRIPT)
    values = {f"AU_RISE_{field.upper() if field != 'but' else 'NOT'}": value for field, value in rule._asdict().items()}
    with_variables(root, {name: value for name, value in values.items() if value or name == "AU_RISE_AFTER"} | ({"AU_RISE_WHERE": 1} if only else {}))
    for area in module.titles:
        if area in only or area in never:
            marks(module, area, 1 if area in only else -1)
    for area, one in may_be_coffins(module) if rule.coffin else ():
        module.git(area, changes=True)
        with_variables(one, {"AU_COFFIN": 1})


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def named(words):
    """ "|vampire|ghoul|" -> "vampires and ghouls" """
    those = [SHOWN.get(one, f"{one}s") for one in listed(words)]
    return "all of them" if those == ["*s"] else " and ".join(filter(None, (", ".join(those[:-1]), those[-1]))) if those else ""


def in_time(seconds):
    many, unit = (seconds // 60, "minute") if seconds % 60 == 0 and seconds else (seconds, "second")
    return f"{many} {unit}{'s' * (many != 1)}"


def banes(rule):
    return [what for has, what in ((rule.holy, "divine or positive damage, or a cleric who turns them"), (rule.fire, "fire damage"), (rule.stake, "a stake, used on them while they lie there")) if has]


def told(module):
    rule, (only, never) = rule_of(module), places(module)
    titles = lambda areas: ", ".join(module.titles[area] for area in sorted(areas))
    lines = [f"{fine(named(rule.who) or 'all undead')} rise again {in_time(rule.after)} after they fell{f' in {titles(only)}, and nowhere else' if only else ''}{f', but not in {titles(never)}' if never else ''}{f'. {fine(named(rule.but))} stay dead' if rule.but else ''}.",
             f"- What ends them for good: {'; '.join(banes(rule)) or 'nothing. Say what does, or nobody ever wins'}. One wound of that kind is enough, it needn't be the last." if banes(rule) else "- NOTHING ends them for good. Say \"only holy damage or a stake ends them\".",
             f"- Each of them rises {'again and again' if not rule.most else 'once' if rule.most == 1 else f'{rule.most} times at most'}. Players get experience each time they fall{', so tell the user that a limit such as \"three times at most\" keeps players from doing it on purpose' if not rule.most else ''}.",
             "- It also works for undead that an encounter or an ambush brings, and not for those that a player has called."]
    if rule.stake:
        lines.append("- The Wooden Stake is in the palette under Miscellaneous (au_stake), and is used up when it did its work." + ("" if sold(module) else " STILL OPEN: nobody sells or drops one. make_shop(area=\"AREA\", what=\"the innkeeper also sells wooden stakes\") does it."))
    if rule.coffin:
        those = coffins(module)
        where = ", ".join(f"{module.titles[area]} ({sum(there == area for there, _ in those)})" for area in sorted({area for area, _ in those}))
        lines.append(f"- {fine(named(rule.coffin))} turn to smoke when they fall and lie in the nearest coffin of the area until they rise: {where}." if those else f"- STILL OPEN: there is no coffin in any area, so {named(rule.coffin)} rise where they fell. After make_thing(what=\"an open coffin\") say this once more.")
    if not undead(module):
        lines.append("- No undead stand in an area yet.")
    return lines


def fine(text):
    return text[:1].upper() + text[1:]


def sold(module, code=STAKE):
    """Whether a shop has this blueprint, or somebody carries one"""
    for area in module.titles:
        root = module.git(area)
        for store in root.get("StoreList") or ():
            if any(str(one.get("InventoryRes") or one.get("TemplateResRef") or "").lower() == code for page in store.get("StoreList") or () for one in page.get("ItemList") or ()):
                return True
        if any(str(one.get("InventoryRes") or one.get("TemplateResRef") or "").lower() == code for kind in ("Creature List", "Placeable List", "List") for who in root.get(kind) or () for one in who.get("ItemList") or (who,)):
            return True
    return False


def looked_over(module):
    """[(area, what is wrong)]"""
    rule = rule_of(module)
    if rule is None:
        return []
    root = module.root(FILE)
    out = [("", f"undead shall rise again, but the script {SCRIPT} doesn't run at {event}: {what}") for event, what in (("Mod_OnHeartbeat", "none of them does"), ("Mod_OnActvtItem", "a stake does nothing")) if SCRIPT not in module_check.scripts_of(root, event)]
    if not banes(rule):
        out.append(("", "undead rise again and again, and nothing ends them"))
    if rule.coffin and not coffins(module):
        out.append(("", "vampires shall rise in their coffins, and there is no coffin"))
    return out


__all__ = ["KINDS"]
