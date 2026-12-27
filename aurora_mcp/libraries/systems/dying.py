"""What happens when a player has died: puts the rules of a sentence into a module, reads them back, and takes them off again. deathwords.py understands the sentence, scripts/au_death.nss does it in the game. All of it are variables
of the module, two blueprints for the body, a waypoint, and the script at the events of the module: nothing else changes"""
import re
from pathlib import Path

from nwn import gff
from nwn.types import FileMagic

import deathwords
import living
import module_check
import questing
import whole
from deathwords import NEVER, Rule
from jobs import middle_of, spot_of
from module_check import load_gff, packed, variables_of, with_variables

SCRIPT, FILE, WAKE, BODY, WAS = "au_death", "module.ifo", "AU_WAKE", "au_body", "AU_RAISES_WAS"
SCRIPTS = Path(__file__).with_name("scripts")
ALWAYS = {"Mod_OnPlrDeath": "AU_NEXT_DEATH_DIES", "Mod_OnClientEntr": "AU_NEXT_DEATH_IN"}  # {event: the variable with the script that stood there and runs first}
CARRIED = {"Mod_OnClientLeav": "AU_NEXT_DEATH_OUT", "Mod_OnUnAqreItem": "AU_NEXT_DEATH_LOST", "Mod_OnActvtItem": "AU_NEXT_DEATH_ITEM"}  # only if there are bodies that one carries
BUTTON = "Mod_OnSpawnBtnDn"  # what stood there takes its own price and has its own place, so it doesn't run, and is kept in AU_DEATH_OLD
NEXT = ALWAYS | CARRIED | {"OnUsed": "AU_NEXT_DEATH", "ScriptDialogue": "AU_NEXT_DEATH"}
NAMES = {"gold": "GOLD", "coins": "COINS", "xp": "XP", "share": "SHARE", "levels": "LEVELS", "wait": "WAIT", "body": "BODY", "price": "PRICE"}
RAISING = {"priest", "priestess", "cleric", "healer", "druid", "shaman", "monk", "witch", "acolyte", "abbot", "bishop", "paladin", "hermit"}  # these are no names
OF_THE_GAME = re.compile(r"(?:nw_o0|x0_o0|x2|x1_chp1)_respawn", re.I)  # those take a price and have a place of their own, as the rules here do
OWN = re.compile(r"AU_DEATH_(?:GOLD|COINS|XP|SHARE|LEVELS|WAIT|BODY|PRICE|SAYS|WAITS|BRING|WHERE|RAISER|OLD)")
FOLDERS = {"item": 23, "placeable": 9}  # Miscellaneous, in both. A number that is no folder there, and the toolset shows the blueprint nowhere
LOOK, WEIGHT = 111, 4  # somebody lies there, dressed and whole, placeables.2da: 327 is called a corpse, too, and has nothing to see. 50 pounds, iprp_weightinc.2da


# ---- what is there ---------------------------------------------------------------------------------------------------------------
def root_of(module):
    return module.root(FILE)


def rule_of(module):
    """The rules that are there, or None"""
    root = root_of(module)
    had = variables_of(root)
    if str(root.get(BUTTON) or "").lower() != SCRIPT:
        return None
    return Rule(str(had.get("AU_DEATH_WHERE", "")), raiser=str(had.get("AU_DEATH_RAISER", "")), **{field: type(getattr(Rule(), field))(had.get(f"AU_DEATH_{name}", 0)) for field, name in NAMES.items()})


def people_and_things(module):
    """(area, "creature" or "thing", its fields) of all that stand in the module"""
    for area in sorted(module.titles):
        root = module.git(area)
        for name, kind in (("Creature List", "creature"), ("Placeable List", "thing")):
            for one in root.get(name) or ():
                yield area, kind, one


def raisers(module):
    return [(area, kind, one) for area, kind, one in people_and_things(module) if int(variables_of(one).get("AU_RAISES", 0))]


def waypoint(module):
    return next(((area, one) for area in sorted(module.titles) for one in module.git(area).get("WaypointList") or () if str(one.get("Tag", "")) == WAKE), None)


# ---- the places ------------------------------------------------------------------------------------------------------------------
def apart(module, words):
    """ "at the altar in the chapel" -> ("the altar", "chapel", the area). "in the temple" -> ("", "temple", ...) if an area is called so, or has that in its name, else ("the temple", "", "")"""
    said = re.sub(r"^(?:in\s+front\s+of|next\s+to|close\s+to|in|at|by|beside|near|on|before|inside|to)\s+", "", words.strip(), flags=re.I)
    for where in dict.fromkeys((said, *(said[hit.end():] for hit in re.finditer(r"\s(?:in|of|at|inside)\s+", said)))):
        name = re.sub(r"^(?:the|an?|their|his|her)\s+", "", where.strip().lower())
        areas = [code for code, title in module.titles.items() if name in (code.lower(), re.sub(r"^the\s+", "", title.lower()))] \
            or [code for code, title in module.titles.items() if re.search(rf"\b{re.escape(name)}\b", title.lower())]
        if len(areas) > 1:
            raise ValueError(f"{len(areas)} areas could be {where!r}: {', '.join(module.titles[code] for code in areas)}. Name one of them in full. Nothing was changed.")
        if areas:
            thing = re.sub(r"\s+(?:in|of|at|inside)\s*$", "", said[:len(said) - len(where)]).strip()
            return thing, areas[0]
    return said, ""


def wakes_at(module, words):
    """The free spot where they wake up -> (area, (x, y), what it is beside, or "")"""
    thing, area = apart(module, words)
    if not thing:
        return area, module.plan.ground(area).somewhere(1, 1.0)[0], ""
    for code in [area] if area else sorted(module.titles):
        if module.plan.finds(code, thing):
            return code, module.plan.ground(code).beside(module.plan.meant(code, thing, spread=True), 1.0)[0], thing
        if not area and (those := questing.those_called(module, thing, code)) or (those := questing.those_called(module, thing, area) if area else []):
            x, y = spot_of(module.git(those[0][0])["Creature List"][those[0][1]])[:2]
            return those[0][0], module.plan.ground(those[0][0]).beside((x, y, 0, (-0.4, -0.4, 0.4, 0.4)), 1.0)[0], thing
    raise ValueError(f"No area and nothing in one is called {thing!r}{f' in {module.titles[area]}' if area else ''}. The areas are: {', '.join(module.titles.values()) or 'none yet'}. Say \"they wake up at the altar in AREA\", or make the place first. "
                     "Nothing was changed.")


def who_raises(module, words):
    """[(area, "creature" or "thing", its fields)] of all that these words can mean: "the priest" is every priest there is, unless an area is named"""
    thing, area = apart(module, re.sub(r"^(?:any|every|each)\s+", "the ", words, flags=re.I))
    thing = thing or words
    said = re.sub(r"^(?:the|an?|their)\s+", "", thing.lower())
    out = []
    for code in [area] if area else sorted(module.titles):
        root = module.git(code)
        out += [(code, "creature", root["Creature List"][n]) for _, n in questing.those_called(module, said, code)]
        out += [(code, "thing", one) for one in root.get("Placeable List") or ()
                if any(re.search(rf"\b{re.escape(said)}\b", name.lower().replace("_", " ")) for name in (*questing.full_names(one), str(one.get("Tag", ""))))]
    if not out:
        at = f"\"{module.titles[area]}\"" if area else "\"...\""
        raise ValueError(f"Nobody and nothing is called {said!r}{f' in {module.titles[area]}' if area else ''}, who could raise the dead. Make it first, and then say this again: make_person(who=\"a priest\", area={at}) or "
                         f"make_thing(what=\"an altar\", area={at}). Nothing was changed.")
    return out


# ---- what is written -------------------------------------------------------------------------------------------------------------
def cost_of(rule):
    """ "10 % of your gold and 50 experience for each level", or "" """
    parts = [f"{rule.gold} % of your gold" if rule.gold and rule.gold < 100 else "all your gold" if rule.gold else "", f"{rule.coins} gold" if rule.coins else "",
             f"{rule.xp} experience for each level" if rule.xp else "", f"{rule.share} % of your experience" if rule.share else ""]
    parts = [one for one in parts if one]
    return " and ".join(filter(None, (", ".join(parts[:-1]), parts[-1]))) if parts else ""


def in_time(seconds):
    many, unit = (seconds // 60, "minute") if seconds % 60 == 0 and seconds >= 60 else (seconds, "second")
    return f"{many} {unit}{'s' * (many != 1)}"


def says(rule, title, helper):
    """What the dead read: (while they may respawn, before that), and what somebody reads who doesn't know where to go with a body"""
    help_ = f"Somebody can carry you to {helper}." if helper else "Somebody can carry you away, and raise you with a spell." if rule.body else "Somebody has to raise you with a spell."
    where = f"You wake up in {title}." if title else "You wake up in a safe place."
    price = f" It costs {cost_of(rule)}." if cost_of(rule) else ""
    waits = f"You can respawn in {in_time(rule.wait)}. {help_ if rule.body else ''}".strip() if rule.wait > 0 else f"You can't come back by yourself. {help_}"
    return {"SAYS": f"You have died. If you respawn: {where[0].lower()}{where[1:]}{price}{f' {help_}' * rule.body}", "WAITS": f"You have died. {waits}", "BRING": f"Bring the body to {helper}." if helper else "Only a spell can raise the dead here."}


def script_files():
    return {f"{SCRIPT}.nss": (SCRIPTS / f"{SCRIPT}.nss").read_bytes().replace(b"\r\n", b"\n"), f"{SCRIPT}.ncs": (SCRIPTS / f"{SCRIPT}.ncs").read_bytes()}


def blueprints():
    """The body: it lies there, and the same in somebody's bag, heavy, and good for one thing"""
    said = "Whoever carries this can bring them to somebody who raises the dead."
    spell = gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(329), CostTable=gff.Byte(3), CostValue=gff.Word(13), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))  # used on somebody, as often as one likes
    heavy = gff.Struct(0, PropertyName=gff.Word(81), Subtype=gff.Word(0), CostTable=gff.Byte(0), CostValue=gff.Word(0), Param1=gff.Byte(11), Param1Value=gff.Byte(WEIGHT), ChanceAppear=gff.Byte(100))
    item = gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(BODY), Tag=gff.CExoString(BODY.upper()), BaseItem=gff.Int(29), LocalizedName=whole.words("Body"), Description=whole.words(said), DescIdentified=whole.words(said), Charges=gff.Byte(0),
                      Cost=gff.Dword(0), AddCost=gff.Dword(0), Cursed=gff.Byte(0), Plot=gff.Byte(1), Stolen=gff.Byte(0), Identified=gff.Byte(1), StackSize=gff.Word(1), ModelPart1=gff.Byte(1), PropertiesList=gff.List([spell, heavy]),
                      PaletteID=gff.Byte(FOLDERS["item"]), Comment=gff.CExoString("The library systems made it: the body of a player who died"))
    empty = {name: gff.ResRef("") for name in ("OnClosed", "OnDamaged", "OnDeath", "OnDisarm", "OnHeartbeat", "OnInvDisturbed", "OnLock", "OnMeleeAttacked", "OnOpen", "OnTrapTriggered", "OnUnlock", "OnUserDefined", "OnClick", "Conversation")}
    thing = gff.Struct(0xFFFFFFFF, **empty, TemplateResRef=gff.ResRef(BODY), Tag=gff.CExoString(BODY.upper()), LocName=whole.words("Body"), Description=whole.words("Use it to carry the body away."), Appearance=gff.Dword(LOOK),
                       OnUsed=gff.ResRef(SCRIPT), OnSpellCastAt=gff.ResRef(SCRIPT), Useable=gff.Byte(1), Static=gff.Byte(0), Plot=gff.Byte(1), HasInventory=gff.Byte(0), HP=gff.Short(15), CurrentHP=gff.Short(15), Hardness=gff.Byte(5),
                       Fort=gff.Byte(0), Ref=gff.Byte(0), Will=gff.Byte(0), Faction=gff.Dword(1), AnimationState=gff.Byte(0), AutoRemoveKey=gff.Byte(0), BodyBag=gff.Byte(0), CloseLockDC=gff.Byte(0), DisarmDC=gff.Byte(0), Interruptable=gff.Byte(1),
                       KeyName=gff.CExoString(""), KeyRequired=gff.Byte(0), Lockable=gff.Byte(0), Locked=gff.Byte(0), OpenLockDC=gff.Byte(0), PortraitId=gff.Word(0), TrapDetectable=gff.Byte(0), TrapDetectDC=gff.Byte(0), TrapDisarmable=gff.Byte(0),
                       TrapFlag=gff.Byte(0), TrapOneShot=gff.Byte(0), TrapType=gff.Byte(0), PaletteID=gff.Byte(FOLDERS["placeable"]), Comment=gff.CExoString("The library systems made it: the body of a player who died"))
    return {f"{BODY}.uti": packed(item, FileMagic(b"UTI ")), f"{BODY}.utp": packed(thing, FileMagic(b"UTP "))}


def unmarked(module):
    """Nobody raises the dead any more, and their own scripts are as they were"""
    for area, _, one in raisers(module):
        module.git(area, changes=True)
        for event in ("OnUsed", "ScriptDialogue"):
            module_check.taken_out(one, event, SCRIPT)
        for name, value in (part.split("=") for part in str(variables_of(one).get(WAS, "")).split()):
            one[name] = gff.Byte(int(value))
        with_variables(one, {"AU_RAISES": None, WAS: None})


def off(module):
    """Everything is as it was before"""
    root = root_of(module)
    module.changed.add(FILE)
    old = variables_of(root).get("AU_DEATH_OLD")
    for event in ALWAYS | CARRIED:
        module_check.taken_out(root, event, SCRIPT)
    root[BUTTON] = gff.ResRef(str(old or ""))
    with_variables(root, {}, lambda name: OWN.fullmatch(name))
    unmarked(module)
    if at := waypoint(module):
        its = module.git(at[0], changes=True)
        its["WaypointList"] = gff.List([one for one in its["WaypointList"] if one is not at[1]])


def laid(module, rule):
    """Puts the rules into the module, in place of those that are there -> [what is told]"""
    spot, those = wakes_at(module, rule.where) if rule.where else None, who_raises(module, rule.raiser) if rule.raiser else []  # what can't be found is said before anything changes
    root = root_of(module)
    old = variables_of(root).get("AU_DEATH_OLD") if str(root.get(BUTTON) or "").lower() == SCRIPT else str(root.get(BUTTON) or "").lower()
    kept = waypoint(module) if rule.where and rule_of(module) and rule_of(module).where == rule.where else None  # who moved it in the toolset wants it there
    kept = kept and (kept[0], gff.Struct(kept[1].struct_id, **kept[1]))
    off(module)
    for event in ALWAYS | (CARRIED if rule.body else {}):
        module_check.in_front(root, event, SCRIPT)
    root[BUTTON] = gff.ResRef(SCRIPT)
    title = ""
    if kept:
        module.git(kept[0], changes=True)["WaypointList"].append(kept[1])
        title = module.titles[kept[0]]
    elif spot:
        area, (x, y), beside = spot
        its = module.git(area, changes=True)
        its["WaypointList"] = gff.List([*(its.get("WaypointList") or ()), living.waypoint(WAKE, x, y, module.plan.ground(area).up(x, y) or 0.0, 180, {}, "Players who died wake up here")])
        title = module.titles[area]
    for area, kind, one in those:
        module.git(area, changes=True)
        module_check.in_front(one, "OnUsed" if kind == "thing" else "ScriptDialogue", SCRIPT)
        with_variables(one, {"AU_RAISES": 1} | ({WAS: " ".join(f"{name}={int(one.get(name, 0))}" for name in ("Static", "Useable"))} if kind == "thing" else {}))
        if kind == "thing":
            one |= {"Static": gff.Byte(0), "Useable": gff.Byte(1)}
    first = those[0] if those else None
    helper = f"{named(first[1], first[2])} in {module.titles[first[0]]}" if first else ""
    values = {name: int(getattr(rule, field)) or None for field, name in NAMES.items()} | says(rule, title, helper) | {"WHERE": rule.where or None, "RAISER": rule.raiser or None, "OLD": old or None}
    with_variables(root, {f"AU_DEATH_{name}": value for name, value in values.items()})
    return told(module)


def named(kind, one):
    """An altar is "the stone altar", and somebody who is only called Priest "the priest". Brother Anselm has his name"""
    name = questing.name_of(one)
    return f"the {name.lower()}" if (kind == "thing" or " " not in name and name.lower() in RAISING) and not re.match(r"the\s", name, re.I) else name


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def told(module):
    """The rules that are there, a line for each"""
    rule = rule_of(module)
    if rule is None:
        button = str(root_of(module).get(BUTTON) or "")
        return [f"Dying is as the game has it: {'the script ' + button + ' runs when a dead player presses Respawn' if button else 'nothing happens when a dead player presses Respawn'}. "
                "make_system(\"when players die, they wake up in the temple, for 10 % of their gold\") changes it."]
    at, those = waypoint(module), raisers(module)
    lines = ["When a player has died:"]
    if rule.wait == NEVER:
        lines.append("- They can't come back by themselves.")
    else:
        where = f"in {module.titles[at[0]]} at {spot_of(at[1])[0]:.0f}, {spot_of(at[1])[1]:.0f} m, at the waypoint {WAKE}" if at else "at the waypoint NW_DEATH_TEMPLE if there is one, else where players begin"
        lines.append(f"- They wake up {where}{f', {in_time(rule.wait)} later at the earliest' if rule.wait else ''}. " + (f"It costs {cost_of(rule).replace('your', 'their')}{', and they can lose a level by it' if rule.levels else ', but never a level' if rule.xp or rule.share else ''}." if cost_of(rule)
                                                                                                                         else "It costs nothing."))
    if rule.body:
        lines.append("- Their body stays where they died. Whoever uses it carries it, 50 pounds, and whoever drops it or leaves the game leaves it there. Raise Dead and Resurrection work on it, too.")
    else:
        lines.append("- No body stays there. A friend can raise them with a spell.")
    if those:
        kinds = {kind for _, kind, _ in those}
        how = "talks to them, or uses the thing" if len(kinds) > 1 else "uses it" if kinds == {"thing"} else "talks to them"
        names = [f"{named(kind, one)} in {module.titles[area]}" for area, kind, one in those]
        lines.append(f"- {'; '.join(names[:6])}{f' and {len(names) - 6} more' * (len(names) > 6)} raise{'s' * (len(names) == 1)} whom one brings there, {f'for {rule.price} gold' if rule.price else 'for nothing'}: with the body in one's bag one {how}. "
                     "That costs the dead nothing.")
    if (own := str(variables_of(root_of(module)).get("AU_DEATH_OLD", ""))) and not OF_THE_GAME.fullmatch(own):
        lines.append(f"- The module's own script for Respawn, {own}, doesn't run as long as this is on. \"take the death system off\" brings it back.")
    if not those and (rule.body or rule.wait == NEVER):
        lines.append("- Nobody is there who raises them: only a spell does. \"the priest raises them for 200 gold\" changes that.")
    return lines
