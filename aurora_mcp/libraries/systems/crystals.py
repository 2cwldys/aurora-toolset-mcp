"""Crystals that remember a spot and lead back to it: puts them into a module, reads them back, and takes them away again. crystalwords.py understands the sentence, scripts/au_mark.nss does it in the game. All of it are a few variables of
the module and of areas, the script at one event of the module, and the crystal in the palette"""
import re
from pathlib import Path

from nwn import gff
from nwn.types import FileMagic

import module_check
import whole
from crystalwords import Rule
from module_check import packed, variables_of, with_variables
from restless import in_time, sold

SCRIPT, FILE, CRYSTAL = "au_mark", "module.ifo", "au_crystal"
SCRIPTS = Path(__file__).with_name("scripts")
EVENTS = {"Mod_OnActvtItem": "AU_NEXT_MARK"}  # {event: the variable with the script that stood there before}
STANDS = "Nothing was changed."
BASE, ICON, PRICE = 24, 79, 100  # a row of baseitems.2da, one of its pictures, and what it costs


def rule_of(module):
    """The rule that is there, or None"""
    had = variables_of(module.root(FILE))
    return Rule(**{field: int(had.get(f"AU_MARK_{field.upper()}", 0)) for field in Rule._fields}) if "AU_MARK_WAIT" in had else None


def silent(module):
    """{areas in which it does nothing}"""
    return {area for area in module.titles if int(variables_of(module.git(area)).get("AU_MARK", 0)) < 0}


def script_files():
    return {f"{SCRIPT}.nss": (SCRIPTS / f"{SCRIPT}.nss").read_bytes().replace(b"\r\n", b"\n"), f"{SCRIPT}.ncs": (SCRIPTS / f"{SCRIPT}.ncs").read_bytes()}


def blueprints():
    said = "It is blue, and warm in the hand. Use it on the ground, and it remembers where you stand. Use it on yourself, and it leads you back there."
    use = gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(329), CostTable=gff.Byte(3), CostValue=gff.Word(13), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))  # on somebody or on the ground, as often as they like
    item = gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(CRYSTAL), Tag=gff.CExoString(CRYSTAL.upper()), BaseItem=gff.Int(BASE), LocalizedName=whole.words("Crystal of Return"), Description=whole.words(said), DescIdentified=whole.words(said),
                      Charges=gff.Byte(0), Cost=gff.Dword(PRICE), AddCost=gff.Dword(PRICE), Cursed=gff.Byte(0), Plot=gff.Byte(0), Stolen=gff.Byte(0), Identified=gff.Byte(1), StackSize=gff.Word(1), ModelPart1=gff.Byte(ICON),
                      PropertiesList=gff.List([use]), PaletteID=gff.Byte(23), Comment=gff.CExoString("The library systems made it: it remembers a spot and leads back to it"))
    return {f"{CRYSTAL}.uti": packed(item, FileMagic(b"UTI "))}


def off(module):
    root = module.root(FILE)
    module.changed.add(FILE)
    for event in EVENTS:
        module_check.taken_out(root, event, SCRIPT)
    with_variables(root, {}, lambda name: re.fullmatch(r"AU_MARK_\w+", name) is not None)
    for area in silent(module):
        with_variables(module.git(area, changes=True), {"AU_MARK": None})


def laid(module, rule, without=()):
    """without: areas in which it does nothing"""
    off(module)
    root = module.root(FILE)
    for event in EVENTS:
        root.setdefault(event, gff.ResRef(""))
        module_check.in_front(root, event, SCRIPT)
    with_variables(root, {f"AU_MARK_{field.upper()}": value for field, value in rule._asdict().items() if value or field == "wait"})
    for area in without:
        with_variables(module.git(area, changes=True), {"AU_MARK": -1})


def told(module):
    rule, dark = rule_of(module), ", ".join(module.titles[area] for area in sorted(silent(module)))
    often = "again and again" if not rule.uses else "once, then it breaks" if rule.uses == 1 else f"{rule.uses} times, then it breaks"
    lines = ["A Crystal of Return remembers a spot and leads back to it:", "- Used on the ground it remembers where its owner stands, and used on themselves it takes them there, from any area. It keeps the spot after a restart, and when somebody else gets it.",
             f"- It leads back {often}{f', for {rule.cost} gold each time' if rule.cost else ''}{f', and each character only once every {in_time(rule.rest * 60)}' if rule.rest else ''}. {f'They stand still for {in_time(rule.wait)} first' if rule.wait else 'It does so at once'}, and never in a fight.",
             f"- {'Those of their party who stand within five meters come along' if rule.friends else 'Only its owner goes. \"Friends come along\" changes that'}."]
    lines.append(f"- It does nothing in {dark}: nobody marks a spot there, and nobody gets out." if dark else "- It works in every area. Tell the user: players also leave a dungeon with it, and come back behind a locked door. \"Not in the Old Crypt\" keeps it out of one.")
    if not sold(module, CRYSTAL):
        lines.append("- STILL OPEN: nobody sells or drops one. make_shop(area=\"AREA\", what=\"the innkeeper also sells crystals of return\"). It is in the palette under Miscellaneous (au_crystal).")
    return lines


def looked_over(module):
    """[(area, what is wrong)]"""
    if rule_of(module) is None:
        return []
    return [("", f"crystals shall lead back to a spot, but the script {SCRIPT} doesn't run at {event}: they do nothing") for event in EVENTS if SCRIPT not in module_check.scripts_of(module.root(FILE), event)]
