"""Gates that protect the flags of a war over territories, engines that break them, and guards for hire: puts them into a module, reads them back, and takes them away again. siegewords.py understands the sentence, wars.py has the war
itself, and scripts/au_siege.nss does it in the game. The gate is a thing in the area, the engines are items that become things where they are used, and the guards come with a blueprint"""
import math
import re

from nwn import gff
from nwn.types import FileMagic

import module_check
import pits
import walk
import ways
import whole
from jobs import spot_of
from module_check import packed, with_variables
from shared import says

SCRIPT, IF, EVENT, KEEPS = "au_siege", "au_siege_if", "Mod_OnActvtItem", "AU_NEXT_WAR_USES"
TAG, SIDE, ENGINE, NOW = "AU_GATE", "AU_GATE_SIDE", "AU_ENGINE", "<CUSTOM47131>"
FIELDS = ("gate", "mend", "ram", "catapult", "guards", "watch", "level")
OWN = re.compile(r"AU_WAR_(?:GATED\d+|GATE|MEND|RAM|CATAPULT|GUARDS|WATCH|LEVEL|GUARD|SIEGE)")
GATES = {"au_gate": 15517, "au_gate_low": 325}  # {the file name of a gate: its row of placeables.2da}
SIDES = {"au_gate_tower": (15372, "Tower", 7.8), "au_gate_fence": (324, "Fence", 2.8)}  # {what stands left and right of it: (its row, its name, how far its middle is from that of the gate)}
FAR, NEAR = [n / 2 for n in range(22, 11, -1)], [n / 2 for n in range(11, 6, -1)]  # from 11 meters to 3.5: nearer, and it would stand among the guards
# (the gate, what stands beside it, how many meters before the flag, how many meters before it are open). The first that has room is taken, toward the way in. Whoever takes the flag stands within ten meters of it, so these stay open if
# they can. A grove right before a gatehouse hides it, and no catapult has a place there
STANDS = (("au_gate", "au_gate_tower", range(15, 21), 16), ("au_gate", "au_gate_tower", range(15, 21), 8), *(("au_gate_low", side, fars, view) for side in ("au_gate_fence", "") for fars, view in ((FAR, 5), (NEAR, 3))))
# {the file name: the floor that it covers, in meters around its middle}, as the walk maps of their models have it
FEET = {"au_gate": (-3.05, -0.3, 3.05, 0.3), "au_gate_low": (-0.83, -0.23, 0.7, 0.2), "au_gate_tower": (-4.54, -4.15, 3.66, 4.15), "au_gate_fence": (-2.13, -0.21, 2.29, 0.3)}
LEVEL, DOORWAY = 0.5, 3.0  # meters: the floor below all of it may be so uneven, and so far it keeps from doors and passages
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


def belongs(one):
    """A gate, or what stands beside one"""
    return str(one.get("Tag", "")) in (TAG, SIDE)


def beside(module, area):
    """What stands left and right of the gate, in words"""
    codes = {str(one.get("TemplateResRef", "")).lower() for one in module.git(area).get("Placeable List") or () if str(one.get("Tag", "")) == SIDE}
    return " between two towers" if "au_gate_tower" in codes else " with a fence on each side" if codes else ""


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
def doorways(module, area):
    """Where its doors and passages are"""
    its = module.git(area)
    return [spot_of(one) for one in its.get("Door List") or ()] + [spot_of(one) for one in its.get("TriggerList") or () if int(one.get("Type", 0)) == 1]


def way_in(module, area, x, y):
    """Where most people come from: the nearest door or passage, else where players begin, else the south"""
    root, ways_in = module.root("module.ifo"), doorways(module, area)
    if str(root.get("Mod_Entry_Area") or "").lower() == area:
        ways_in.append((float(root.get("Mod_Entry_X", 0)), float(root.get("Mod_Entry_Y", 0))))
    return min((spot for spot in ways_in if math.dist(spot, (x, y)) > 1), key=lambda spot: math.dist(spot, (x, y)), default=(x, y - 10))


def turns(begin):
    """All ways around the flag in steps of 15 degrees, as radians: [[those toward the way in and square to the walls, for a gate askew in a hall looks wrong], [the others toward it], [square ones away from it], [the rest]]"""
    off = lambda way: abs((way - math.degrees(begin) + 180) % 360 - 180)
    every = sorted(range(0, 360, 15), key=lambda way: (off(way), way))
    return [[math.radians(way) for way in every if (off(way) > 90) == behind and (way % 90 > 0) == askew] for behind in (False, True) for askew in (False, True)]


def pieces(code, side, x, y, way):
    """[(the file name, x, y, its Bearing)] of a gate at this spot and what stands beside it. way: to where its front looks, in radians. A thing with the Bearing 0 looks to the south"""
    out = [(code, x, y, way + math.pi / 2)]
    for left in (1, -1) if side else ():
        far = left * SIDES[side][2]
        out.append((side, x - far * math.sin(way), y + far * math.cos(way), way + left * math.pi / 2))  # one is turned around: the tower is thicker on one side, and that one meets the gate
    return out


def under(foot, more=0.5):
    """Spots all over the foot of a thing and so many meters around it, half a meter apart"""
    x, y, turn, (left, low, right, high) = foot
    along = lambda a, b: [a - more + (b - a + 2 * more) * n / many for many in [math.ceil((b - a + 2 * more) / 0.5)] for n in range(many + 1)]
    return [(x + a * math.cos(turn) - b * math.sin(turn), y + a * math.sin(turn) + b * math.cos(turn)) for a in along(left, right) for b in along(low, high)]


def place_for(module, area, x, y):
    """-> [(file name, x, y, z, Bearing)] of a gate before the flag at this spot and what stands beside it, or [] if there is no room. Its front looks away from the flag, to those who come for it. The floor below all of it is open and
    level, a ram has its place before it and no grove hides it, and there is a way around it: no gate cuts an area in two"""
    ground, toward = module.plan.ground(area), way_in(module, area, x, y)
    its, root, here, looked = module.git(area), module.root("module.ifo"), ground.up(x, y) or 0.0, {}
    kept = [spot_of(one) for one in its.get("WaypointList") or ()] + [(float(root.get("Mod_Entry_X", 0)), float(root.get("Mod_Entry_Y", 0)))] * (str(root.get("Mod_Entry_Area") or "").lower() == area)

    def up(spot):
        """How high the floor is there, None where nothing can stand. Half a meter is near enough to look only once"""
        spot = round(spot[0] * 2) / 2, round(spot[1] * 2) / 2
        if spot not in looked:
            looked[spot] = ground.up(*spot, free=True) if ground.free(*spot, 0.3) and not ground.wet(*spot) else None
        return looked[spot]

    def level(spots):
        high = [up(spot) for spot in spots]
        return min(high) if None not in high and max(high) - min(high) <= LEVEL and abs(min(high) - here) < 1.5 else None

    def stands(code, side, far, view, way):
        gx, gy = x + far * math.cos(way), y + far * math.sin(way)
        those = [(name, px, py, turn, (px, py, turn, FEET[name])) for name, px, py, turn in pieces(code, side, gx, gy, way)]
        if any(walk.away(foot, *spot) < DOORWAY for *_, foot in those for spot in doorways(module, area)) or any(walk.away(foot, *spot) < 1 for *_, foot in those for spot in kept):
            return []
        before = [(gx + out * math.cos(way) - beside * math.sin(way), gy + out * math.sin(way) + beside * math.cos(way)) for out in (-2, *range(2, view + 1)) for beside in ((-2, 0, 2) if code == "au_gate" else (-0.5, 0, 0.5))]
        if None in map(up, before) or (high := level([spot for *_, foot in those for spot in under(foot)])) is None or ways.parted(ground, [foot for *_, foot in those]):
            return []
        return [(name, px, py, high, turn) for name, px, py, turn, _ in those]
    every, interior = turns(math.atan2(toward[1] - y, toward[0] - x)), module.plan.land(area).set.interior
    tries = ((code, side, far, view, way) for code, side, fars, view in STANDS if code != "au_gate" or not interior for some in every for far in fars for way in some)
    return next(filter(None, (stands(*one) for one in tries)), [])


def raised(module, area, thing, flag):
    """A gate before this flag, if there is room -> whether one stands there now"""
    if gates(module, area):
        return True
    lowered(module, area)
    if not (found := place_for(module, area, *spot_of(flag))):
        return False
    its, new = module.git(area, changes=True), []
    for code, x, y, z, turn in found:
        one = {key: value for key, value in blueprint(thing, code).items() if key not in ("PaletteID", "Comment")}
        one |= {"X": gff.Float(round(x, 2)), "Y": gff.Float(round(y, 2)), "Z": gff.Float(round(z, 2)), "Bearing": gff.Float(round(math.remainder(turn, math.tau), 4))}
        new.append(gff.Struct(9, **one | ({"LocName": whole.words(f"Gate of {module.titles[area]}")} if code in GATES else {})))
    its["Placeable List"] = gff.List([*(its.get("Placeable List") or ()), *new])
    return True


def lowered(module, area):
    """With what stands beside it, also where somebody has deleted the gate itself"""
    if any(map(belongs, module.git(area).get("Placeable List") or ())):
        its = module.git(area, changes=True)
        its["Placeable List"] = gff.List([one for one in its["Placeable List"] if not belongs(one)])


# ---- blueprints ------------------------------------------------------------------------------------------------------------------
def blueprint(thing, code):
    """thing: wars.thing, which makes a placeable"""
    if code in GATES:
        return thing(code, TAG, "Gate", "As long as this gate stands, nobody but those who hold the place can take its flag. Only a battering ram or a catapult breaks it. The herald of the war has them, for gold from the war chest.", GATES[code], "a gate in a war over territories")
    if code in SIDES:
        look, name, _ = SIDES[code]
        return thing(code, SIDE, name, "It stands beside a gate, and no engine harms it.", look, f"a {name.lower()} beside a gate in a war over territories", Static=gff.Byte(1), Useable=gff.Byte(0))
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
    out = {f"{code}.utp": packed(blueprint(thing, code), FileMagic(b"UTP ")) for code in (*GATES, *SIDES, DOWN[0])} if rule.gate else {}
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
        where = [f"{module.titles[area]} at {spot[0]:.0f}, {spot[1]:.0f} m{beside(module, area)}" for area in those for spot in [spot_of(one) for one in gates(module, area)[:1]]]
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
