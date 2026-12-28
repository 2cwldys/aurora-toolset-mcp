"""Hunger and thirst: puts them into a module, reads them back, and takes them away again. needwords.py understands the sentence, scripts/au_needs.nss does it in the game. All of it are three variables of the module, three things to eat
and drink, the script at four events of the module, and at each well"""
import re
from pathlib import Path

from nwn import gff
from nwn.types import FileMagic

import module_check
import questing
import whole
from dying import people_and_things
from module_check import packed, variables_of, with_variables
from needwords import Rule

SCRIPT, FILE, WAS = "au_needs", "module.ifo", "AU_WELL_WAS"
SCRIPTS = Path(__file__).with_name("scripts")
EVENTS = {"Mod_OnHeartbeat": "AU_NEXT_NEEDS_BEAT", "Mod_OnClientEntr": "AU_NEXT_NEEDS_IN", "Mod_OnActvtItem": "AU_NEXT_NEEDS_ITEM", "Mod_OnPlrChat": "AU_NEXT_NEEDS_CHAT"}  # {event: the variable with the script that stood there before}
NEXT = EVENTS | {"OnUsed": "AU_NEXT_NEEDS"}
WELL = re.compile(r"\b(?:well|fountain|water\s*trough|water\s+(?:barrel|butt|pump)|spring|cistern)\b", re.I)
LOOKS = {64, 104, 106}  # rows of placeables.2da: Fountain, WaterTrough, Well
THINGS = {"au_bread": ("Bread", 70, 25, 0, 2, "A dark loaf with a crust. It fills a quarter of the stomach."), "au_meal": ("Hot Meal", 8, 60, 10, 6, "Meat and roots, still warm. Whoever eats this is full for a while."),
          "au_water": ("Jug of Water", 88, 0, 40, 1, "Clear water from a well.")}  # code: name, icon, percent of food and of water, gold, what one reads


def rule_of(module):
    """The rules that are there, or None"""
    had = variables_of(module.root(FILE))
    return Rule(int(had["AU_NEEDS_FOOD"]), int(had.get("AU_NEEDS_WATER", 0)), bool(had.get("AU_NEEDS_DIES", 0))) if "AU_NEEDS_FOOD" in had else None


def wells(module):
    """[(area, its fields)] of all from which somebody can drink"""
    return [(area, one) for area, kind, one in people_and_things(module) if kind == "thing" and int(variables_of(one).get("AU_DRINK", 0))]


def may_be_wells(module):
    return [(area, one) for area, kind, one in people_and_things(module) if kind == "thing" and not int(one.get("HasInventory", 0)) and not str(one.get("Conversation") or "")
            and (int(one.get("Appearance", 0)) in LOOKS or any(WELL.search(name) for name in questing.full_names(one)))]


def script_files():
    return {f"{SCRIPT}.nss": (SCRIPTS / f"{SCRIPT}.nss").read_bytes().replace(b"\r\n", b"\n"), f"{SCRIPT}.ncs": (SCRIPTS / f"{SCRIPT}.ncs").read_bytes()}


def blueprints():
    out = {}
    for code, (name, icon, food, drink, gold, about) in THINGS.items():
        once = gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(335), CostTable=gff.Byte(3), CostValue=gff.Word(1), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))  # used on oneself, and then it is gone
        item = gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), BaseItem=gff.Int(24), LocalizedName=whole.words(name), Description=whole.words(about), DescIdentified=whole.words(about), Charges=gff.Byte(0),
                          Cost=gff.Dword(gold), AddCost=gff.Dword(gold), Cursed=gff.Byte(0), Plot=gff.Byte(0), Stolen=gff.Byte(0), Identified=gff.Byte(1), StackSize=gff.Word(1), ModelPart1=gff.Byte(icon), PropertiesList=gff.List([once]),
                          PaletteID=gff.Byte(23), Comment=gff.CExoString("The library systems made it: players eat and drink it"))
        with_variables(item, {name: value for name, value in (("AU_FOOD", food), ("AU_DRINK", drink)) if value})
        out[f"{code}.uti"] = packed(item, FileMagic(b"UTI "))
    return out


def dry(module):
    """Nobody drinks from a well any more, and each is as it was"""
    for area, one in wells(module):
        module.git(area, changes=True)
        module_check.taken_out(one, "OnUsed", SCRIPT)
        for name, value in (part.split("=") for part in str(variables_of(one).get(WAS, "")).split()):
            one[name] = gff.Byte(int(value))
        with_variables(one, {"AU_DRINK": None, WAS: None})


def off(module):
    root = module.root(FILE)
    module.changed.add(FILE)
    for event in EVENTS:
        module_check.taken_out(root, event, SCRIPT)
    with_variables(root, {}, lambda name: re.fullmatch(r"AU_NEEDS_(?:FOOD|WATER|DIES)", name) is not None)
    dry(module)


def laid(module, rule):
    off(module)
    root = module.root(FILE)
    for event in EVENTS:
        root.setdefault(event, gff.ResRef(""))
        module_check.in_front(root, event, SCRIPT)
    with_variables(root, {"AU_NEEDS_FOOD": rule.food, "AU_NEEDS_WATER": rule.water, "AU_NEEDS_DIES": int(rule.dies)})
    for area, one in may_be_wells(module) if rule.water else ():
        module.git(area, changes=True)
        with_variables(one, {"AU_DRINK": 100, WAS: " ".join(f"{name}={int(one.get(name, 0))}" for name in ("Static", "Useable"))})
        one |= {"Static": gff.Byte(0), "Useable": gff.Byte(1)}
        one.setdefault("OnUsed", gff.ResRef(""))
        module_check.in_front(one, "OnUsed", SCRIPT)


def in_time(minutes):
    many, unit = (minutes // 60, "hour") if minutes % 60 == 0 else (minutes, "minute")
    return f"{many} {unit}{'s' * (many != 1)}"


def told(module):
    rule, those = rule_of(module), wells(module)
    lasts = " and ".join(filter(None, (f"food lasts {in_time(rule.food)}" if rule.food else "", f"water {'' if rule.food else 'lasts '}{in_time(rule.water)}" if rule.water else "")))
    things = [f"{name} ({', '.join(filter(None, (f'{food} % food' if food else '', f'{drink} % water' if drink else '')))})" for name, _, food, drink, *_ in THINGS.values()]
    lines = [f"Players get {' and '.join(filter(None, ('hungry' if rule.food else '', 'thirsty' if rule.water else '')))}: for somebody who is full, {lasts} of real time in the game. Nobody gets hungry while they are away.",
             "- Below half all their abilities are 1 less, below a quarter 2. They read it when it changes, and with -needs in the chat at any time.",
             f"- Whoever has {'neither food nor water' if rule.food and rule.water else 'nothing'} left {'dies' if rule.dies else 'stays as weak as that, and never dies of it'}.",
             f"- To eat and drink: {', '.join(things)}. Any other item does the same with the variables AU_FOOD or AU_DRINK and the property Unique Power Self Only."]
    if rule.water:
        where = sorted({module.titles[area] for area, _ in those})
        lines.append(f"- Players drink from {len(those)} well{'s' * (len(those) != 1)}: {', '.join(where)}." if those else "- There is no well yet from which they can drink. After make_thing(what=\"a stone well\") say this once more.")
    return lines


def looked_over(module):
    rule = rule_of(module)
    if rule is None:
        return []
    root, files = module.root(FILE), module.files
    out = [("", f"players get hungry, but the script {SCRIPT} doesn't run at {event}: {what}") for event, what in (("Mod_OnHeartbeat", "nothing ever gets less"), ("Mod_OnActvtItem", "nobody can eat")) if SCRIPT not in module_check.scripts_of(root, event)]
    if not any(name.endswith(".uti") and (b"AU_FOOD" in data or b"AU_DRINK" in data) for name, data in files.items()):
        out.append(("", "players get hungry, and nothing in the module can be eaten or drunk"))
    return out


def sold(module):
    """Whether a shop has something to eat or drink"""
    codes = {*THINGS}
    return any(str(one.get("InventoryRes") or one.get("TemplateResRef") or "").lower() in codes for area in module.titles for store in module.git(area).get("StoreList") or () for page in store.get("StoreList") or () for one in page.get("ItemList") or ())
