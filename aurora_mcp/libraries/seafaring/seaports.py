"""Ports, ships and whoever sails them: puts them into a module, reads them back, and takes them away again. seawords.py understands the sentence, scripts/au_sail.nss does it in the game. All of it are a few variables of the
module, two kinds of waypoints with variables of their own, and one more question that players can ask a captain or a helmsman"""
import math
import re
from pathlib import Path

from nwn import gff
from nwn.types import FileMagic

import living
import module_check
import questing
import shared
import ships
import whole
from jobs import spot_of
from module_check import packed, variables_of, with_variables
from seawords import Rule
from terrain import TILE, found_file
from walk import away

SCRIPT, IF, FILE, TOKEN = "au_sail", "au_sail_if", "module.ifo", 47181
SCRIPTS = Path(__file__).with_name("scripts")
PORT, DECK, RAIL, PLANK = "AU_PORT", "AU_DECK", "AU_RAIL", "au_plank"
SAILOR, TALK, KEEPS = "AU_SAILOR", "AU_SAIL_TALK", "AU_NEXT_SAIL"
ASHORE, ABOARD = "I want to travel by ship.", "Let's talk about our voyage."
ROPE = 360  # a row of placeables.2da: a coil of rope, which lies on the deck while another ship is alongside
STANDS = "Nothing was changed."
CAPTAINS = (("Captain Marsh", "an old sailor with a gray beard in a dark blue coat"), ("Captain Ilsa", "a woman with short red hair in a brown leather coat"), ("Captain Brandt", "a tanned man with a black beard in a dark green coat"),
            ("Captain Odell", "a dwarf with a braided brown beard in a gray coat"), ("Captain Senna", "an elven woman with black hair in a dark red coat"), ("Captain Hob", "a bald man in a white shirt and a brown vest"))
HELM = "Helmsman: a sailor with a short brown beard in a white shirt and a dark blue vest"
AT_THE_HELM = ("helmsman", "helmswoman", "navigator", "captain", "skipper", "first mate", "boatswain")
IN_PORT = ("captain", "ferryman", "boatman", "skipper", "harbor master", "harbour master", "harbormaster")


def rule_of(module):
    """The rules that are there, or None"""
    had = variables_of(module.root(FILE))
    return Rule(*(int(had.get(f"AU_SAIL_{field.upper()}", value)) for field, value in Rule()._asdict().items())) if "AU_SAIL_TIME" in had else None


MOORED, FAR = "AU_MOORED", 45  # what lies on the water of a port, and so many meters from the captain at most
# what that can be: (its row in placeables.2da, how wide and how long it is, how deep it lies in the water, whether its bow points along x), in meters
AFLOAT = ((15186, 13.0, 32.0, 0.8, False), (15185, 6.2, 18.8, 0.1, True), (15007, 2.9, 7.9, 0.4, False), (515, 1.8, 3.7, 0.04, True))


def bare(title, the=""):
    """ "the The Merry Gull" is no way to say it: a ship is "the" and its name, a port only its name"""
    return re.sub(r"^The\s+(?=\S)", the, title)


# ---- waypoints -------------------------------------------------------------------------------------------------------------------
def marks(module, tag):
    """[(area, its fields)]"""
    return [(area, one) for area in sorted(module.titles) for one in module.git(area).get("WaypointList") or () if str(one.get("Tag", "")) == tag]


def mark(module, area, tag, spot, name, variables):
    """One waypoint of this kind in this area. If it is there, it stays where it is, and only what is said of it changes"""
    its = module.git(area, changes=True)
    one = next((one for one in its.get("WaypointList") or () if str(one.get("Tag", "")) == tag), None)
    if one is None:
        x, y = spot()
        one = living.waypoint(tag, x, y, module.plan.ground(area).up(x, y) or 0.0, 0, {}, name)
        its["WaypointList"] = gff.List([*(its.get("WaypointList") or ()), one])
    with_variables(one, variables)


def unmarked(module, area, *tags):
    its = module.git(area, changes=True)
    its["WaypointList"] = gff.List([one for one in its.get("WaypointList") or () if str(one.get("Tag", "")) not in tags])


# ---- where ----------------------------------------------------------------------------------------------------------------------
def is_ship(module, area):
    """Whether this area is the deck of a ship: it is one already, it is built from the tileset with the ships, or it is called one and lies under the open sky"""
    if any(there == area for there, _ in marks(module, DECK)):
        return True
    if any(there == area for there, _ in marks(module, PORT)):
        return False
    root = module.root(f"{area}.are")
    return str(root.get("Tileset", "")).lower() == ships.FILE or bool(re.search(rf"\b{ships.SHIPS}\b", module.titles[area], re.I) and not int(root.get("Flags", 0)) & 1)


def at_the_quay(module, area):
    """A dry spot beside the water, where a ship can lie, or else the most open floor"""
    ground = module.plan.ground(area)
    for x, y in module.plan.shore(area)[:40]:
        spot = ground.beside((x, y, 0, (-0.5, -0.5, 0.5, 0.5)), 1.0, gap=1.5)[0]
        if ground.free(*spot, 1.0) and ground.up(*spot, free=True) is not None and not ground.wet(*spot):
            return spot
    return ground.somewhere(1, 1.0)[0]


def floor(module, area):
    """The free spots of a deck, one for each square meter"""
    ground = module.plan.ground(area)
    return [(x + 0.5, y + 0.5) for x in range(1, int(ground.width * TILE) - 1) for y in range(1, int(ground.height * TILE) - 1) if ground.free(x + 0.5, y + 0.5, 0.6)] or ground.somewhere(1, 0.5)


def middle(spots):
    return tuple(sum(one[axis] for one in spots) / len(spots) for axis in (0, 1))


def at_the_rail(module, area):
    """At the side of the ship, and near its middle: a ship is longer than wide"""
    spots = floor(module, area)
    x, y = middle(spots)
    long = max(abs(one[1] - y) for one in spots) >= max(abs(one[0] - x) for one in spots)
    across, along = (0, 1) if long else (1, 0)
    side = max(abs(one[across] - (x, y)[across]) for one in spots)
    return min(spots, key=lambda one: (abs(one[across] - (x, y)[across]) < side - 0.6, abs(one[along] - (x, y)[along]), one))


def at_the_stern(module, area):
    """Where the helmsman stands: at the end of the ship at which a door leads below, else at the one in the south"""
    spots = floor(module, area)
    x, y = middle(spots)
    doors = [(float(one["X"]), float(one["Y"])) for one in module.git(area).get("Door List") or ()]
    end = doors[0] if doors else (x, min(one[1] for one in spots))
    return min(spots, key=lambda one: (abs(((one[0] - end[0]) ** 2 + (one[1] - end[1]) ** 2) ** 0.5 - 3.0), one))


# ---- who -----------------------------------------------------------------------------------------------------------------------
def sailors(module, area=""):
    """[(area, number)]"""
    return [(there, n) for there in ([area] if area else sorted(module.titles)) for n, one in enumerate(module.those(there)) if int(variables_of(one).get(SAILOR, 0))]


def one_for(module, area, words, names):
    """Whoever is there already and can do it, or None"""
    if words:
        return next(iter(questing.those_called(module, words, area)), None)
    return next(iter(sailors(module, area)), None) or next((those[0] for name in names if (those := questing.those_called(module, name, area))), None)


def sails(module, at, line):
    """Whoever it is, players can ask them this from now on"""
    entry = module.those(at[0])[at[1]]
    if int(variables_of(entry).get(SAILOR, 0)):
        return
    module.git(at[0], changes=True)
    with_variables(entry, {SAILOR: 1, "AU_SAIL_WAS": f"Plot={int(entry.get('Plot', 0))}"})
    entry["Plot"] = gff.Byte(1)  # who kills the captain would leave everybody behind
    shared.speaks(module, at, shared.says(line, do=SCRIPT, do_values={"opens": "1"}), SCRIPT, TALK, "ships")


def sails_no_more(module, at):
    module.git(at[0], changes=True)
    entry = module.those(at[0])[at[1]]
    shared.speaks_no_more(module, entry, SCRIPT, TALK)
    was = dict(part.split("=") for part in str(variables_of(entry).get("AU_SAIL_WAS", "")).split())
    entry["Plot"] = gff.Byte(int(was.get("Plot", 0)))
    with_variables(entry, {SAILOR: None, "AU_SAIL_WAS": None})


# ---- ports and ships ----------------------------------------------------------------------------------------------------------
def port(module, area):
    """Everybody who comes here by ship comes ashore beside the captain"""
    at = next(iter(sailors(module, area)), None)
    beside = lambda: module.plan.ground(area).beside((*spot_of(module.those(area)[at[1]])[:2], 0, (-0.4, -0.4, 0.4, 0.4)), 1.0, gap=1.5)[0] if at else at_the_quay(module, area)
    mark(module, area, PORT, beside, bare(module.titles[area], "the "), {})


def ship(module, area, variables):
    mark(module, area, DECK, lambda: middle_spot(module, area), bare(module.titles[area]), variables)
    mark(module, area, RAIL, lambda: at_the_rail(module, area), "Rail", {})
    if variables.get("AU_SHIP_FERRY"):
        module.changed.add(f"{area}.are")
        root = module.root(f"{area}.are")
        root.setdefault("OnEnter", gff.ResRef(""))
        module_check.in_front(root, "OnEnter", SCRIPT, module.git(area))


def middle_spot(module, area):
    spots = floor(module, area)
    x, y = middle(spots)
    return min(spots, key=lambda one: ((one[0] - x) ** 2 + (one[1] - y) ** 2, one))


def moored(module, area):
    """A port looks like one: the largest ship that has room on the water near the captain. Nothing where one lies already, or where no water is -> what is told"""
    its, at = module.git(area), next(iter(sailors(module, area)), None)
    if not at or any(re.search(rf"\b{ships.SHIPS}\b", name, re.I) for name in [*(questing.name_of(one) for one in its.get("Placeable List") or ()), *(one["name"] for one in module.plan.standing(area))]):
        return []
    ground, (x, y) = module.plan.ground(area), spot_of(module.those(area)[at[1]])[:2]
    wide, deep = ground.width * TILE, ground.height * TILE
    wet = {(a, b): over for a in range(max(0, int(x) - FAR), min(int(wide), int(x) + FAR)) for b in range(max(0, int(y) - FAR), min(int(deep), int(y) + FAR)) if (over := ground.surface(a + 0.5, b + 0.5)[0]) is not None}
    rows = {int(row) for row, *_ in AFLOAT if known(row)}
    for row, across, along, sinks, by_x in AFLOAT:
        if row not in rows:
            continue
        for turned in (0, 1):
            half = [math.ceil(size / 2 + 0.5) for size in ((along, across) if by_x != bool(turned) else (across, along))]
            hull = [(a, b) for a in range(-half[0], half[0] + 1) for b in range(-half[1], half[1] + 1)]
            for a, b in sorted(wet, key=lambda one: (math.dist(one, (x, y)), one)):
                level = wet[a, b]
                if (a - half[0], b) in wet and (a + half[0], b) in wet and (a, b - half[1]) in wet and (a, b + half[1]) in wet and all(abs(wet.get((a + c, b + d), 99) - level) < 0.1 for c, d in hull) and not any(
                        away(thing, a + c, b + d) < 0.5 for thing in ground.things for c, d in hull):
                    root = thing_of(row, MOORED, "Ship", "", "The library seafaring put it on the water: a port looks like one", Static=gff.Byte(1), Useable=gff.Byte(0), X=gff.Float(a + 0.5), Y=gff.Float(b + 0.5), Z=gff.Float(level - sinks),
                                    Bearing=gff.Float(math.pi / 2 * turned))
                    module.git(area, changes=True)["Placeable List"] = gff.List([*(its.get("Placeable List") or ()), root])
                    return [f"A ship {along:.0f} m long lies on the water of {module.titles[area]}." if along > 9 else f"A boat lies on the water of {module.titles[area]}. There is no room for a ship."]
    return []


def known(row):
    """Whether this game has that row with a model: older ones have none of the ships"""
    try:
        cells = next((line.split() for line in found_file("placeables.2da")[0].decode("latin1").splitlines() if line.split()[:1] == [str(row)]), ())
    except ValueError:
        return False
    return bool(cells) and not all(cell == "****" for cell in cells[1:])


def closed(module, area):
    for at in sailors(module, area):
        sails_no_more(module, at)
    unmarked(module, area, PORT, DECK, RAIL)
    its = module.git(area)
    if any(str(one.get("Tag", "")) == MOORED for one in its.get("Placeable List") or ()):
        module.git(area, changes=True)["Placeable List"] = gff.List([one for one in its["Placeable List"] if str(one.get("Tag", "")) != MOORED])
    if "ships" in str(variables_of(module.git(area)).get(shared.WHY, "")).split():
        shared.players_fight(module, area, "ships", False)
    root = module.root(f"{area}.are")
    if module_check.taken_out(root, "OnEnter", SCRIPT, module.git(area)):
        module.changed.add(f"{area}.are")


def ruled(module, rule):
    module.changed.add(FILE)
    with_variables(module.root(FILE), {f"AU_SAIL_{field.upper()}": value if rule else None for field, value in (rule or Rule())._asdict().items()})


def off(module):
    for area in dict.fromkeys(area for tag in (PORT, DECK) for area, _ in marks(module, tag)):
        closed(module, area)
    for at in sailors(module):
        sails_no_more(module, at)
    ruled(module, None)


# ---- files ------------------------------------------------------------------------------------------------------------------------
def script_files():
    return {**{name: (SCRIPTS / name).read_bytes().replace(b"\r\n", b"\n") if name.endswith(".nss") else (SCRIPTS / name).read_bytes() for name in (f"{SCRIPT}.nss", f"{SCRIPT}.ncs", f"{IF}.nss", f"{IF}.ncs", f"{SCRIPT}_inc.nss")},
            f"{SCRIPT}.dlg": shared.pages(SCRIPT, IF, TOKEN)}


def thing_of(row, tag, name, words, note, **more):
    """A placeable without anything special"""
    empty = {event: gff.ResRef("") for event in ("OnClosed", "OnDamaged", "OnDeath", "OnDisarm", "OnHeartbeat", "OnInvDisturbed", "OnLock", "OnMeleeAttacked", "OnOpen", "OnTrapTriggered", "OnUnlock", "OnUserDefined", "OnClick", "OnSpellCastAt")}
    return gff.Struct(9, **{**empty, "TemplateResRef": gff.ResRef(""), "Tag": gff.CExoString(tag), "LocName": whole.words(name), "Description": whole.words(words),
                      "Appearance": gff.Dword(row), "OnUsed": gff.ResRef(""), "Useable": gff.Byte(1), "Static": gff.Byte(0), "Comment": gff.CExoString(note), **more}, Plot=gff.Byte(1), HasInventory=gff.Byte(0), HP=gff.Short(15), CurrentHP=gff.Short(15), Hardness=gff.Byte(5), Fort=gff.Byte(0),
                      Ref=gff.Byte(0), Will=gff.Byte(0), Faction=gff.Dword(1), AnimationState=gff.Byte(0), AutoRemoveKey=gff.Byte(0), BodyBag=gff.Byte(0), CloseLockDC=gff.Byte(0), DisarmDC=gff.Byte(0), Interruptable=gff.Byte(1), Conversation=gff.ResRef(""),
                      KeyName=gff.CExoString(""), KeyRequired=gff.Byte(0), Lockable=gff.Byte(0), Locked=gff.Byte(0), OpenLockDC=gff.Byte(0), PortraitId=gff.Word(0), TrapDetectable=gff.Byte(0), TrapDetectDC=gff.Byte(0), TrapDisarmable=gff.Byte(0),
                      TrapFlag=gff.Byte(0), TrapOneShot=gff.Byte(0), TrapType=gff.Byte(0))


def blueprints():
    """What one uses to cross to a ship alongside. The script lays it down, and takes it away when the ropes are cut"""
    root = thing_of(ROPE, PLANK.upper(), "Rope to the Other Ship", "Whoever holds on to it swings across to the other deck.", "The library seafaring made it: the script lays it down while two ships lie alongside", TemplateResRef=gff.ResRef(PLANK),
                    OnUsed=gff.ResRef(SCRIPT), PaletteID=gff.Byte(9))
    root = gff.Struct(0xFFFFFFFF, **root)
    return {f"{PLANK}.utp": packed(root, FileMagic(b"UTP "))}


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def in_words(seconds):
    return f"{seconds} seconds" if seconds % 60 else "a minute" if seconds == 60 else f"{seconds // 60} minutes"


def named(module, at):
    return questing.name_of(module.those(at[0])[at[1]])


def told(module):
    rule, title = rule_of(module), module.titles
    ports, decks = [area for area, _ in marks(module, PORT)], {area: variables_of(one) for area, one in marks(module, DECK)}
    those = {kind: [f"the {bare(title[area])}" for area, had in decks.items() if int(had.get(f"AU_SHIP_{kind}", 0))] for kind in ("FERRY", "PRICE", "MEETS")}
    lines = [f"Ports: {', '.join(f'{title[area]} ({named(module, at[0])})' if (at := sailors(module, area)) else title[area] for area in ports) or 'none yet'}. Players tell the captain there \"{ASHORE}\" and choose where to go."]
    lines.append(f"- A passage costs {f'{rule.cost} gold for each of them' if rule.cost else 'nothing'}, alone or with all of the party who stand near. The voyage takes {in_words(rule.time)}.")
    if those["FERRY"]:
        lines.append(f"- They travel on the deck of {' or '.join(those['FERRY'])}, and come ashore beside the captain of the other port. If it is at sea already, the next ones get a ship that looks the same.")
    else:
        lines.append("- They close their eyes and are there. With a ship to travel on, the voyage happens on its deck: new_area(name=\"The Merry Gull\", rooms=\"a merchant ship at anchor\"), then \"passengers travel on the Merry Gull\".")
    for area, had in decks.items():
        if price := int(had.get("AU_SHIP_PRICE", 0)):
            lines.append(f"- Players can buy the {bare(title[area])} for {price} gold, in every port. Each owner gets a ship of their own, with its crew. It is still theirs after a restart, and lies in the port where it was last. {named(module, at[0]) if (at := sailors(module, area)) else 'Nobody'} on deck asks for the course.")
    if rule.meets:
        lines.append(f"- {rule.meets} of 100 voyages meet another ship at sea" + (f": {' or '.join(those['MEETS'])}. It comes alongside with everybody who stands on its deck. If they are enemies, a part of them comes over, and players can board their ship." if those["MEETS"]
                     else ". STILL OPEN: which one? Build it with its crew, new_area(name=\"The Black Wake\", rooms=\"a pirate ship at anchor\") and make_person(\"six pirates, hostile\"), then say \"the pirates of the Black Wake attack now and then\"."))
    if rule.storm:
        lines.append(f"- {rule.storm} of 100 voyages go through a storm. It shakes the ship and hurts nobody.")
    if those["PRICE"]:
        lines.append("- At sea the captain of a ship can lay it alongside the one of other players and board it. Player against player is on there." if rule.board else "- Nobody can board the ships of other players. \"players can board each other's ships at sea\" changes that.")
    if len(ports) < 2:
        lines.append("STILL OPEN: one port alone leads nowhere. Say \"a ship sails to AREA, too\".")
    return lines


def looked_over(module):
    """[(area, what is wrong)]"""
    rule, ports, decks = rule_of(module), marks(module, PORT), marks(module, DECK)
    if rule is None:
        return [(area, "this is a port, and the module has no rules for ships that sail") for area in dict.fromkeys(area for area, _ in ports)]
    out = [] if len({area for area, _ in ports}) > 1 else [("", f"there {'is only one port' if ports else 'are rules for ships, and no port'}, so nobody can sail anywhere")]
    for area, one in (*ports, *decks):
        had = variables_of(one)
        if str(one.get("Tag")) == DECK and not int(had.get("AU_SHIP_PRICE", 0)):
            continue
        those = sailors(module, area)
        line = "asks nobody for the course" if str(one.get("Tag")) == DECK else "takes nobody on board"
        if not those:
            out.append((area, f"{module.titles[area]} has nobody whom players can ask: a captain or a helmsman is missing, so one {line}"))
        for at in those:
            name, data = shared.talk_of(module, module.those(at[0])[at[1]])
            if not data or not shared.root_line(data, SCRIPT):
                out.append((area, f"{named(module, at)} sails, and nobody can ask them about it: the line is missing in their talk {name or '(none)'}"))
    return out

