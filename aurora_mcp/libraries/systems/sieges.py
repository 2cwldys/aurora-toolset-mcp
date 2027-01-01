"""Gates that protect the flags of a war over territories, engines that break them, and guards for hire: puts them into a module, reads them back, and takes them away again. siegewords.py understands the sentence, wars.py has the war
itself, and scripts/au_siege.nss does it in the game. The gate is a thing in the area, the engines are items that become things where they are used, and the guards come with a blueprint"""
import math
import re

from nwn import gff
from nwn.types import FileMagic

import module_check
import pits
import whole
from jobs import spot_of
from module_check import packed, with_variables
from shared import says

SCRIPT, IF, EVENT, KEEPS = "au_siege", "au_siege_if", "Mod_OnActvtItem", "AU_NEXT_WAR_USES"
TAG, ENGINE, NOW = "AU_GATE", "AU_ENGINE", "<CUSTOM47131>"
FIELDS = ("gate", "mend", "ram", "catapult", "guards", "watch", "level")
OWN = re.compile(r"AU_WAR_(?:GATED\d+|GATE|MEND|RAM|CATAPULT|GUARDS|WATCH|LEVEL|GUARD|SIEGE)")
# the file name of a gate: (row of placeables.2da, how far it stands from the flag, half its width, how much open floor around the flag it takes). The first that fits is taken
GATES = {"au_gate": (15517, 4.0, 3.05, 6.0), "au_gate_low": (325, 2.5, 0.8, 4.0)}
DOWN = ("au_gate_down", 84)
ENGINES = {1: ("au_ram", "au_ram_parts", "Battering Ram", 35, 120, "ram"), 2: ("au_catapult", "au_cata_parts", "Catapult", 33, 80, "catapult")}  # {kind: (the thing, the item, its name, its row, its hit points, the field of the rule)}
GUARD = "a human soldier, fighter of level {level}, in chain mail and a helmet, with a longsword and a large shield"


# ---- what is there ---------------------------------------------------------------------------------------------------------------
def used(rule):
    return bool(rule and (rule.gate or rule.guards))


def is_gate(one):
    return str(one.get("Tag", "")) == TAG


def gates(module, area):
    return [one for one in module.git(area).get("Placeable List") or () if is_gate(one)]


def gated(module, lands):
    """Those of these areas that have a gate"""
    return [area for area in lands if gates(module, area)]


def variables(rule, lands, those, guard):
    """What au_siege_inc.nss reads. Nothing at all in a war without sieges"""
    if not used(rule):
        return {}
    return {f"AU_WAR_{field.upper()}": getattr(rule, field) for field in FIELDS} | {f"AU_WAR_GATED{n}": 1 for n, area in enumerate(lands, 1) if area in those} | {"AU_WAR_SIEGE": 1} | ({"AU_WAR_GUARD": guard} if rule.guards else {})


def guard_code(rule):
    return f"war_guard_{rule.level}"


def guard_words(rule):
    return f"War Guard {rule.level}: {GUARD.format(level=rule.level)}"


# ---- the gate --------------------------------------------------------------------------------------------------------------------
def way_in(module, area, x, y):
    """Where most people come from: the nearest door or passage, else where players begin, else the south"""
    its, root = module.git(area), module.root("module.ifo")
    ways = [spot_of(one) for one in its.get("Door List") or ()] + [spot_of(one) for one in its.get("TriggerList") or () if int(one.get("Type", 0)) == 1]
    if str(root.get("Mod_Entry_Area") or "").lower() == area:
        ways.append((float(root.get("Mod_Entry_X", 0)), float(root.get("Mod_Entry_Y", 0))))
    return min((spot for spot in ways if math.dist(spot, (x, y)) > 1), key=lambda spot: math.dist(spot, (x, y)), default=(x, y - 10))


def place_for(module, area, x, y):
    """-> (the file name of a gate that fits before the flag, x, y, how it is turned in degrees), or None. Around it stays a way, so that no gate cuts an area in two"""
    ground, toward = module.plan.ground(area), way_in(module, area, x, y)
    here = ground.up(x, y) or 0.0

    def open_(spot):
        return ground.free(*spot, 0.3) and not ground.wet(*spot) and (up := ground.up(*spot)) is not None and abs(up - here) < 1.0
    for code, (_, far, half, room) in GATES.items():
        if not all(open_(spot) for out in (room, room * 0.75) for spot in pits.around(x, y, out, 16)):
            continue
        begin = math.atan2(toward[1] - y, toward[0] - x)
        for n in range(16):
            turn = begin + (n + 1) // 2 * (1 if n % 2 else -1) * math.pi / 8
            at = x + far * math.cos(turn), y + far * math.sin(turn)
            if all(open_((at[0] - side * math.sin(turn), at[1] + side * math.cos(turn))) for side in (-half, -half / 2, 0, half / 2, half)):
                return code, *at, math.degrees(turn) - 90
    return None


def raised(module, area, thing, flag):
    """A gate before this flag, if there is room -> whether one stands there now"""
    if gates(module, area):
        return True
    x, y = spot_of(flag)
    if not (found := place_for(module, area, x, y)):
        return False
    code, gx, gy, turn = found
    its = module.git(area, changes=True)
    one = {key: value for key, value in blueprint(thing, code).items() if key not in ("PaletteID", "Comment")}
    one |= {"X": gff.Float(round(gx, 2)), "Y": gff.Float(round(gy, 2)), "Z": gff.Float(module.plan.ground(area).up(gx, gy) or 0.0), "Bearing": gff.Float(round(math.radians((turn + 180) % 360 - 180), 4)), "LocName": whole.words(f"Gate of {module.titles[area]}")}
    its["Placeable List"] = gff.List([*(its.get("Placeable List") or ()), gff.Struct(9, **one)])
    return True


def lowered(module, area):
    if gates(module, area):
        its = module.git(area, changes=True)
        its["Placeable List"] = gff.List([one for one in its["Placeable List"] if not is_gate(one)])


# ---- blueprints ------------------------------------------------------------------------------------------------------------------
def blueprint(thing, code):
    """thing: wars.thing, which makes a placeable"""
    if code in GATES:
        return thing(code, TAG, "Gate", "As long as this gate stands, nobody but those who hold the place can take its flag. Only a battering ram or a catapult breaks it. The herald of the war has them, for gold from the war chest.", GATES[code][0], "a gate in a war over territories")
    if code == DOWN[0]:
        one = thing(code, TAG, "Broken Gate", "The gate is broken. Those who hold the place can have it rebuilt at the herald of the war, for gold from their war chest.", DOWN[1], "a broken gate in a war over territories")
        with_variables(one, {"AU_DOWN": 1})
        return one
    kind, (_, _, name, look, hits, _) = next((kind, row) for kind, row in ENGINES.items() if row[0] == code)
    one = thing(code, f"AU_{name.split()[-1].upper()}", name, "It works as long as somebody of its side stands beside it. Its own side takes it apart by using it, and the others can break it.", look, f"an engine in a war over territories: {name}",
                OnUsed=gff.ResRef(SCRIPT), OnDeath=gff.ResRef(SCRIPT), Plot=gff.Byte(0), HP=gff.Short(hits), CurrentHP=gff.Short(hits))
    with_variables(one, {ENGINE: kind})
    return one


def item(kind):
    _, code, name, *_ = ENGINES[kind]
    said = f"All parts of a {name.lower()}. Use it on the ground near the gate of a territory, and it stands there."
    use = gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(329), CostTable=gff.Byte(3), CostValue=gff.Word(13), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))  # on the ground, as often as they like
    one = gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(ENGINE), BaseItem=gff.Int(112), LocalizedName=whole.words(f"{name} (in parts)"), Description=whole.words(said), DescIdentified=whole.words(said), Charges=gff.Byte(0),
                     Cost=gff.Dword(0), AddCost=gff.Dword(0), Cursed=gff.Byte(0), Plot=gff.Byte(1), Stolen=gff.Byte(0), Identified=gff.Byte(1), StackSize=gff.Word(1), ModelPart1=gff.Byte(117), PropertiesList=gff.List([use]), PaletteID=gff.Byte(23),
                     Comment=gff.CExoString(f"The library systems made it: a {name.lower()} that a side in a war carries to a gate"))
    with_variables(one, {ENGINE: kind})
    return one


def blueprints(thing, rule):
    out = {f"{code}.utp": packed(blueprint(thing, code), FileMagic(b"UTP ")) for code in (*GATES, DOWN[0])} if rule.gate else {}
    for kind, (code, parts, *_, field) in ENGINES.items():
        if rule.gate and getattr(rule, field):
            out |= {f"{code}.utp": packed(blueprint(thing, code), FileMagic(b"UTP ")), f"{parts}.uti": packed(item(kind), FileMagic(b"UTI "))}
    return out


# ---- the herald ------------------------------------------------------------------------------------------------------------------
def when(what, n=0):
    return {"if": IF, "if_values": {"is": what} | ({"n": str(n)} if n else {})}


def does(what, n):
    return {"do": SCRIPT, "do_values": {"does": what, "n": str(n)}}


def talk(rule, names, those):
    """What somebody of a side asks the herald about it. names: what the territories are called, in their order. those: the numbers of those with a gate"""
    if not used(rule):
        return []
    buys = [says(f"We need a {name.lower()}, for {getattr(rule, field)} gold.", says("It is yours, in parts. Use it on the ground near a gate, and somebody has to stay beside it.", says("It will serve us well."), **does("buy", kind)), **when("buy", kind))
            for kind, (_, _, name, _, _, field) in ENGINES.items() if rule.gate and getattr(rule, field)]
    mends = [says(f"Make the gate of {names[n - 1]} whole again.", says("My people are at it already.", says("Good."), **does("mend", n)), **when("mend", n)) for n in those] if rule.mend >= 0 else []
    hires = [says(f"Guards for {name}, for {rule.guards} gold.", says("They are on their way.", says("Good."), **does("hire", n)), **when("hire", n)) for n, name in enumerate(names, 1)] if rule.guards else []
    about = " and ".join(filter(None, ("gates" if rule.gate else "", "engines" if buys else "", "guards" if rule.guards else "")))
    about = about.replace(" and ", ", ", 1) if about.count(" and ") == 2 else about
    return [says(f"I want to speak about {about}.", says(NOW, *buys, *mends, *hires, says("That is all.")), **when("siege"))]


# ---- what is written -------------------------------------------------------------------------------------------------------------
def wired(module, rule):
    """The module hears when an engine is set up, as long as there are some"""
    root = module.root("module.ifo")
    if rule and rule.gate and (rule.ram or rule.catapult):
        root.setdefault(EVENT, gff.ResRef(""))
        module_check.in_front(root, EVENT, SCRIPT)
    elif SCRIPT in module_check.scripts_of(root, EVENT):
        module_check.taken_out(root, EVENT, SCRIPT)


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def told(module, rule, lands):
    if not used(rule):
        return []
    those, out = gated(module, lands), []
    if rule.gate:
        where = [f"{module.titles[area]} at {spot[0]:.0f}, {spot[1]:.0f} m" for area in those for spot in [spot_of(one) for one in gates(module, area)[:1]]]
        out.append(f"- A gate stands before the flag in {', '.join(where) or 'no territory'}. As long as it stands nobody takes that flag, also if nobody holds the place yet. It withstands {rule.gate} damage. "
                   f"{'Nobody can rebuild a broken one' if rule.mend < 0 else f'Those who hold the place have it rebuilt at the herald for {rule.mend} gold from their war chest, or for a part of that if it is only damaged, and only while no enemy is there' if rule.mend else 'Those who hold the place have it rebuilt at the herald for nothing, while no enemy is there'}.")
        sold = " and ".join(f"{'a battering ram for' if field == 'ram' else 'a catapult for'} {getattr(rule, field)} gold" for field in ("ram", "catapult") if getattr(rule, field))
        reach = ", ".join(filter(None, ("a ram has to stand within 6 meters of the gate and does 25 damage" if rule.ram else "", "a catapult reaches 40 meters and does 15" if rule.catapult else "")))
        out.append(f"- At the herald a side buys {sold} from its war chest. It goes into the bag, and used on the ground near a gate it stands there. Every six seconds it strikes, as long as one of its side stands within 5 meters of it: {reach}. Its own side uses it to take it apart and move it, "
                   "and the others can break it. Each side has three at most in the field." if sold else "- MISSING: no engine can be bought, so no gate ever breaks. Say \"rams for 300 gold\".")
        if rule.catapult:
            out.append("- The game has no model of a catapult, so it looks like a ballista.")
    if rule.guards:
        out.append(f"- Guards: for {rule.guards} gold from the war chest {'one of them stands' if rule.watch == 1 else f'{rule.watch} of them stand'} at the flag of a territory, fighter{'s' * (rule.watch > 1)} of level {rule.level}. They attack the other side, and as long as one of them is at the flag nobody else takes it. They are gone when the place is lost.")
    out.append(f"- While the weapons rest {', and '.join(filter(None, ('no engine strikes or can be harmed' if rule.gate else '', 'the guards let everybody be' if rule.guards else '')))}. All of it is kept over a restart: {', '.join(filter(None, ('how each gate is, and where which engine stands' if rule.gate else '', 'how many guards are left' if rule.guards else '')))}.")
    return out


def nobody_said(rule, old, words):
    """The numbers that came by themselves"""
    was, out = old or type(rule)(), []
    for field, before, told_ in (("gate", was.gate, f"a gate withstands {rule.gate} damage"), ("mend", was.gate, f"a broken one costs {rule.mend} gold"), ("ram", was.ram, f"a battering ram costs {rule.ram} gold"),
                                 ("catapult", was.catapult, f"a catapult costs {rule.catapult} gold"), ("guards", was.guards, f"guards cost {rule.guards} gold")):
        if not before and getattr(rule, field) and (rule.gate or field == "guards") and not re.search(rf"(?<!\d){getattr(rule, field)}(?!\d)", words.replace(",", "")):
            out.append(told_)
    return out


def looked_over(module, had, lands):
    """[(area, what is wrong)]. lands: {number: area}"""
    out = []
    if not had.get("AU_WAR_SIEGE"):
        return out
    for n, area in lands.items():
        if had.get(f"AU_WAR_GATED{n}") and len(there := gates(module, area)) != 1:
            out.append((area, f"this territory of the war has {len(there) or 'no'} gate{'s' * (len(there) != 1)}, and needs one: " + ("nobody can take its flag, and nothing is there to break" if not there else "only the nearest one breaks")))
    if had.get("AU_WAR_GATE") and not (had.get("AU_WAR_RAM") or had.get("AU_WAR_CATAPULT")):
        out.append(("", "the gates of the war can't be broken, for no engine is sold: make_system(\"rams for 300 gold\")"))
    elif had.get("AU_WAR_GATE") and SCRIPT not in module_check.scripts_of(module.root("module.ifo"), EVENT):
        out.append(("", f"the script {SCRIPT} doesn't run when somebody uses an item, so no engine of the war can be set up"))
    if had.get("AU_WAR_GUARDS") and f"{had.get('AU_WAR_GUARD')}.utc" not in module.files:
        out.append(("", f"the guards of the war have no blueprint {had.get('AU_WAR_GUARD')}.utc, so nobody comes who is hired. Say what they cost again"))
    return out
