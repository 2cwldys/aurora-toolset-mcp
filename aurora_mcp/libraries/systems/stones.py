"""Stones between which players travel: puts them into a module, reads them back, and takes them away again. stonewords.py understands the sentence, scripts/au_stone.nss does it in the game. All of it are a few variables of the module, a
stone in each area, and a talk whose pages a script makes"""
from pathlib import Path

from nwn import gff
from nwn.types import FileMagic

import module_check
import shared
import whole
from jobs import spot_of
from module_check import packed, variables_of, with_variables
from stonewords import Rule
from wars import place_for

SCRIPT, IF, FILE, TAG, TOKEN, LOOK = "au_stone", "au_stone_if", "module.ifo", "AU_STONE", 47161, 292  # a row of placeables.2da: a pillar with runes, as tall as a man
SCRIPTS = Path(__file__).with_name("scripts")
KEEPS = "AU_NEXT_STONE"  # the variable with the script that stood at OnUsed before
STANDS = "Nothing was changed."


def rule_of(module):
    """The rules that are there, or None"""
    had = variables_of(module.root(FILE))
    return Rule(*(int(had.get(f"AU_STONE_{field.upper()}", 0)) for field in Rule._fields)) if "AU_STONE_COST" in had else None


def is_stone(one):
    return str(one.get("Tag", "")) == TAG


def stones(module):
    """[(area, its fields)]"""
    return [(area, one) for area in sorted(module.titles) for one in module.git(area).get("Placeable List") or () if is_stone(one)]


def script_files():
    return {**{name: (SCRIPTS / name).read_bytes().replace(b"\r\n", b"\n") if name.endswith(".nss") else (SCRIPTS / name).read_bytes() for name in (f"{SCRIPT}.nss", f"{SCRIPT}.ncs", f"{IF}.nss", f"{IF}.ncs", f"{SCRIPT}_inc.nss")},
            f"{SCRIPT}.dlg": shared.pages(SCRIPT, IF, TOKEN)}


def blueprint():
    empty = {event: gff.ResRef("") for event in ("OnClosed", "OnDamaged", "OnDeath", "OnDisarm", "OnHeartbeat", "OnInvDisturbed", "OnLock", "OnMeleeAttacked", "OnOpen", "OnTrapTriggered", "OnUnlock", "OnUserDefined", "OnClick", "OnSpellCastAt", "Conversation")}
    return gff.Struct(0xFFFFFFFF, **empty, TemplateResRef=gff.ResRef(SCRIPT), Tag=gff.CExoString(TAG), LocName=whole.words("Travel Stone"), Description=whole.words("Old signs run down this stone. They feel warm. Whoever has touched it finds the way back here from each other stone."), Appearance=gff.Dword(LOOK),
                      OnUsed=gff.ResRef(SCRIPT), Useable=gff.Byte(1), Static=gff.Byte(0), Plot=gff.Byte(1), HasInventory=gff.Byte(0), HP=gff.Short(15), CurrentHP=gff.Short(15), Hardness=gff.Byte(5), Fort=gff.Byte(0), Ref=gff.Byte(0), Will=gff.Byte(0),
                      Faction=gff.Dword(1), AnimationState=gff.Byte(0), AutoRemoveKey=gff.Byte(0), BodyBag=gff.Byte(0), CloseLockDC=gff.Byte(0), DisarmDC=gff.Byte(0), Interruptable=gff.Byte(1), KeyName=gff.CExoString(""), KeyRequired=gff.Byte(0),
                      Lockable=gff.Byte(0), Locked=gff.Byte(0), OpenLockDC=gff.Byte(0), PortraitId=gff.Word(0), TrapDetectable=gff.Byte(0), TrapDetectDC=gff.Byte(0), TrapDisarmable=gff.Byte(0), TrapFlag=gff.Byte(0), TrapOneShot=gff.Byte(0),
                      TrapType=gff.Byte(0), PaletteID=gff.Byte(9), Comment=gff.CExoString("The library systems made it: players travel between these stones"))


def blueprints():
    return {f"{SCRIPT}.utp": packed(blueprint(), FileMagic(b"UTP "))}


def raised(module, area):
    """A stone on open floor of this area, if there is none"""
    if any(is_stone(one) for one in module.git(area).get("Placeable List") or ()):
        return
    x, y = place_for(module, area)
    its = module.git(area, changes=True)
    one = {key: value for key, value in blueprint().items() if key not in ("PaletteID", "Comment")}
    one |= {"X": gff.Float(x), "Y": gff.Float(y), "Z": gff.Float(module.plan.ground(area).up(x, y) or 0.0), "Bearing": gff.Float(0), "LocName": whole.words(module.titles[area])}
    its["Placeable List"] = gff.List([*(its.get("Placeable List") or ()), gff.Struct(9, **one)])


def gone(module, area):
    its = module.git(area, changes=True)
    its["Placeable List"] = gff.List([one for one in its.get("Placeable List") or () if not is_stone(one)])


def ruled(module, rule):
    module.changed.add(FILE)
    with_variables(module.root(FILE), {f"AU_STONE_{field.upper()}": value if rule else None for field, value in (rule or Rule())._asdict().items()})


def off(module):
    for area in dict.fromkeys(area for area, _ in stones(module)):
        gone(module, area)
    ruled(module, None)


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def told(module):
    rule, those = rule_of(module), stones(module)
    where = ", ".join(f"{module.titles[area]} at {spot_of(one)[0]:.0f}, {spot_of(one)[1]:.0f} m" for area, one in those)
    lines = [f"Travel stones: {where or 'none'}. Whoever uses one chooses from a list where to go.",
             "- Everybody knows all of them from the beginning." if rule.all else "- Each character has to touch a stone once. Then it is in their list at each other stone, also after a restart.",
             f"- A journey costs {f'{rule.cost} gold' if rule.cost else 'nothing'}{f', and the same character can travel again after {rule.wait} minutes' if rule.wait else ''}. Nobody gets away with it while they fight."]
    if len(those) < 2:
        lines.append("STILL OPEN: one stone alone leads nowhere. Say \"a travel stone in AREA, too\".")
    return lines


def looked_over(module):
    """[(area, what is wrong)]"""
    rule, those, out = rule_of(module), stones(module), []
    if rule is None:
        return [(area, "a travel stone stands here, and the module has no rules for them") for area in dict.fromkeys(area for area, _ in those)]
    if len({area for area, _ in those}) < 2:
        out.append(("", f"there {'is only one travel stone' if those else 'are rules for travel stones, and no stone'}, so nobody can travel"))
    for area, one in those:
        if SCRIPT not in module_check.scripts_of(one, "OnUsed") or not int(one.get("Useable", 0)):
            out.append((area, f"the travel stone can't be used: it needs Useable, and the script {SCRIPT} at OnUsed"))
    out += [(area, "more than one travel stone stands here, and the list names each of them") for area in sorted(module.titles) if sum(there == area for there, _ in those) > 1]
    return out
