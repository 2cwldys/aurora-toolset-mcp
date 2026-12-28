"""A pit in which players fight each other for a stake while others bet on them: puts it into an area, reads it back, and takes it away again. pitwords.py understands the sentence, scripts/au_pit.nss does it in the game. All of it stands
on whoever runs the pit: variables, a part of their talk and a script at their heartbeat. Beside that there are waypoints around the pit, and a script where a player dies"""
import math
import re
from pathlib import Path

from nwn import gff

import living
import module_check
import questing
import shared
from jobs import spot_of
from module_check import variables_of, with_variables
from pitwords import ALL, Rule, size_name
from shared import says
from terrain import TILE

SCRIPT, IF, FILE = "au_pit", "au_pit_if", "module.ifo"
SCRIPTS = Path(__file__).with_name("scripts")
KEEPS, TALK = "AU_NEXT_PIT", "AU_PIT_TALK"  # the variables with the script and the conversation that were there before
MIDDLE, OUT, AROUND = "AU_PIT_MIDDLE", "AU_PIT_OUT", tuple(f"AU_PIT_{n}" for n in range(1, 9))
ROOMS = (10, 8, 6, 5, 4)  # meters from the middle to the edge, the best first
STAKE, BET, NOW = "<CUSTOM47121>", "<CUSTOM47122>", "<CUSTOM47120>"
ASKS = "What about the fights in the pit?"
NEW = "a scarred man in a leather apron"
STANDS = "Nothing was changed."


# ---- what is there ---------------------------------------------------------------------------------------------------------------
def pits(module):
    """[(area, number)] of all who run a pit"""
    return [(area, n) for area in sorted(module.titles) for n, one in enumerate(module.those(area)) if int(variables_of(one).get("AU_PIT", 0))]


def entry_of(module, at):
    return module.those(at[0])[at[1]]


def rule_of(entry):
    had = variables_of(entry)
    return Rule(**{field: int(had.get(f"AU_PIT_{field.upper()}", value)) for field, value in Rule()._asdict().items()})


def script_files():
    return {name: (SCRIPTS / name).read_bytes().replace(b"\r\n", b"\n") if name.endswith(".nss") else (SCRIPTS / name).read_bytes() for name in (f"{SCRIPT}.nss", f"{SCRIPT}.ncs", f"{IF}.nss", f"{IF}.ncs", f"{SCRIPT}_inc.nss")}


# ---- where it is -----------------------------------------------------------------------------------------------------------------
def area_for(module, order, who=None):
    if order.where:
        said = order.where.lower()
        those = [code for code, title in module.titles.items() if said in (code.lower(), title.lower())] or [code for code, title in module.titles.items() if re.search(rf"\b{re.escape(said)}\b", title.lower())]
        if len(those) == 1:
            return those[0]
        raise ValueError(f"{'No area is' if not those else f'{len(those)} areas could be'} called {order.where!r}. There are: {', '.join(module.titles.values()) or 'none yet'}. {STANDS}")
    if who:
        return who[0]
    those = [code for code, title in module.titles.items() if re.search(r"\b(?:pit|arena|ring|colosseum|coliseum|duel\w*|gladiator\w*)\b", title, re.I)] or [*module.titles]
    if len(those) == 1:
        return those[0]
    raise ValueError(f"In which area shall the pit be? There are: {', '.join(module.titles.values()) or 'none yet'}. Say \"a fighting pit in AREA\". {STANDS}")


def around(x, y, far, many=8):
    """So many points in a circle, the first in the north and on clockwise"""
    return [(round(x + far * math.sin(math.radians(360 / many * n)), 2), round(y + far * math.cos(math.radians(360 / many * n)), 2)) for n in range(many)]


def ring(module, area, rooms=ROOMS):
    """-> (x, y, how far the edge is) of the largest open floor, nearest to the middle of the area"""
    ground = module.plan.ground(area)
    wide, high = ground.width * TILE, ground.height * TILE
    level = {}

    def up(x, y):
        spot = round(x * 2) / 2, round(y * 2) / 2
        if spot not in level:
            level[spot] = ground.up(*spot, free=True) if ground.free(*spot, 0.7) and not ground.wet(*spot) else None
        return level[spot]

    spots = sorted(((x, y) for x in range(4, int(wide) - 3) for y in range(4, int(high) - 3)), key=lambda one: (math.dist(one, (wide / 2, high / 2)), one))
    for room in rooms:
        for x, y in spots:
            if (here := up(x, y)) is None:
                continue
            if all((there := up(*spot)) is not None and abs(there - here) < 0.8 for far in range(room, 0, -2) for spot in around(x, y, far, 16 if far > 4 else 8)):
                return x, y, room
    raise ValueError(f"{module.titles[area]} has no open floor for a pit, {2 * ROOMS[-1]} m across. A larger area, or one with less in its middle, has: new_area(name=\"The Pit\", tileset=\"tdc01\", rooms=\"a large hall\"). {STANDS}")


def outside(module, area, x, y, room):
    """A free spot beside the pit, for whoever runs it and for those who come out"""
    ground = module.plan.ground(area)
    for far in (room + 2, room + 3.5, room + 5, room + 7, room + 1):
        for spot in around(x, y, far, 16)[8:] + around(x, y, far, 16)[:8]:  # the south first, where most people come from
            if ground.free(*spot, 0.9) and ground.up(*spot, free=True) is not None and not ground.wet(*spot):
                return spot
    raise ValueError(f"There is no free floor beside the pit in {module.titles[area]} for those who look on. {STANDS}")


def middle_of(module, area):
    """-> (x, y) of the pit that is there, or None"""
    return next((spot_of(one)[:2] for one in module.git(area).get("WaypointList") or () if str(one.get("Tag", "")) == MIDDLE), None)


# ---- the talk --------------------------------------------------------------------------------------------------------------------
def when(what, n=None):
    return {"if": IF, "if_values": {"is": what} | ({} if n is None else {"n": str(n)})}


def does(what, n=None):
    return {"do": SCRIPT, "do_values": {"does": what} | ({} if n is None else {"n": str(n)})}


def talk(rule):
    """What players can ask whoever runs the pit, and all that follows"""
    good = lambda what, n: says("Good. Stay near the pit, and keep the gold with you: I take it when the fight begins.", says("I will be there."), **does(what, n))
    sizes = [n for n in dict.fromkeys((1, 2, rule.size or 5, 5, ALL)) if rule.size in (0, n)]
    opens = [says({1: "One against one.", 2: "Two against two.", ALL: "All against all."}.get(n, f"Up to {n} on each side."), good("opens", n), **when("size", n)) for n in sizes]
    joins = [says(text, good("joins", n), **when("join", n)) for n, text in ((1, "I fight for Red."), (2, "I fight for Blue."), (0, "I fight."))]
    bets = [says(f"I bet {BET} gold on {name}.", says("So be it. I take it when the fight begins, and you get your share if they win.", says("I hope they do."), **does("bets", n)), **when("bet", n)) for n, name in ((1, "Red"), (2, "Blue"))]
    leaves = says("I don't want to fight after all.", says("As you wish. It costs you nothing.", says("Another time.")) | does("leaves"), **when("in"))
    return says(ASKS,
                says("They are fighting right now. Stay out of the pit until it is over.", says("I look on."), **when("fight")),
                says(f"{NOW} Who else?", *joins, *bets, leaves, says("I look on."), **when("open")),
                says(f"Nobody has signed up. Each fighter puts in {STAKE} gold, and the winners share all of it. Who dies in there is only beaten. How do you want to fight?", *opens, says(f"I don't have {STAKE} gold.", says("Then come back when you do."), **when("poor")),
                     says("Not now."), **when("idle")))


# ---- what is written -------------------------------------------------------------------------------------------------------------
def in_front(module):
    """Where a player dies the pit has to be asked first: who dies in a fight is raised at once, and nothing else happens"""
    root = module.root(FILE)
    module.changed.add(FILE)
    root.setdefault("Mod_OnPlrDeath", gff.ResRef(""))
    module_check.taken_out(root, "Mod_OnPlrDeath", SCRIPT)
    if pits(module):
        module_check.in_front(root, "Mod_OnPlrDeath", SCRIPT)


def marks(module, area, x, y, room):
    """The waypoints of a pit, in place of those that are there"""
    ground, its = module.plan.ground(area), module.git(area, changes=True)
    z = lambda spot: ground.up(*spot) or 0.0
    out = [living.waypoint(MIDDLE, x, y, z((x, y)), 0, {}, "The middle of the pit")]
    for n, spot in enumerate(around(x, y, round(room * 0.7, 1))):
        out.append(living.waypoint(AROUND[n], *spot, z(spot), (180 - 45 * n) % 360, {}, f"A fighter stands here at first, place {n + 1}"))
    spot = outside(module, area, x, y, room)
    out.append(living.waypoint(OUT, *spot, z(spot), 180, {}, "Who comes out of the pit finds themselves here"))
    its["WaypointList"] = gff.List([*unmarked(its), *out])


def unmarked(git):
    return [one for one in git.get("WaypointList") or () if str(one.get("Tag", "")) not in (MIDDLE, OUT, *AROUND)]


def laid(module, at, rule, moved=False):
    """Whoever it is runs a pit from now on, by these rules. moved: the pit gets a new place"""
    area, entry = at[0], entry_of(module, at)
    had = variables_of(entry)
    if moved or not middle_of(module, area):
        x, y, room = ring(module, area)
        marks(module, area, x, y, room)
    else:
        room = int(had.get("AU_PIT_ROOM", ROOMS[0]))
    module.git(area, changes=True)
    if "AU_PIT_WAS" not in had:
        with_variables(entry, {"AU_PIT_WAS": f"Plot={int(entry.get('Plot', 0))}"})
    entry["Plot"] = gff.Byte(1)  # a stray arrow would end all of it
    shared.players_fight(module, area, "pit")
    with_variables(entry, {"AU_PIT": 1, "AU_PIT_ROOM": room} | {f"AU_PIT_{field.upper()}": value for field, value in rule._asdict().items()})
    entry.setdefault("ScriptHeartbeat", gff.ResRef(""))
    module_check.in_front(entry, "ScriptHeartbeat", SCRIPT)
    shared.speaks(module, at, talk(rule), IF, TALK, "pit")
    in_front(module)


def off(module, at):
    """Everything is as it was before, and whoever ran it stays"""
    module.git(at[0], changes=True)
    entry = entry_of(module, at)
    had = variables_of(entry)
    was = dict(part.split("=") for part in str(had.get("AU_PIT_WAS", "")).split())
    shared.speaks_no_more(module, entry, IF, TALK)
    module_check.taken_out(entry, "ScriptHeartbeat", SCRIPT)
    entry["Plot"] = gff.Byte(int(was.get("Plot", 0)))
    with_variables(entry, {}, lambda name: re.fullmatch(r"AU_PIT(?:_\w+)?", name) is not None)
    if not any(area == at[0] for area, _ in pits(module)):
        shared.players_fight(module, at[0], "pit", False)
        its = module.git(at[0])
        its["WaypointList"] = gff.List(unmarked(its))
    in_front(module)


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def told(module, at):
    entry, title = entry_of(module, at), module.titles[at[0]]
    rule, name, middle = rule_of(entry), questing.name_of(entry), middle_of(module, at[0]) or (0, 0)
    return [f"A pit in {title} at {middle[0]:.0f}, {middle[1]:.0f} m, {2 * int(variables_of(entry).get('AU_PIT_ROOM', 0))} m across. {name} runs it: players say \"{ASKS}\"",
            f"- How they fight: {size_name(rule.size)}. Others have {rule.wait} seconds to sign up, and both sides are made equal.",
            f"- {f'Each puts in {rule.stake} gold when it begins, and the winners share all of it' if rule.stake else 'They fight for nothing but honor'}. "
            + (f"Who looks on can bet {rule.bet} gold on Red or Blue. Those who bet on the winners share all bets." if rule.bet else "Nobody can bet."),
            f"- Who dies there is only beaten: raised at once, healed, and nothing is lost. Who leaves the game or runs from the pit is beaten, too. After {rule.last} minutes nobody has won, and each gets back what they put in.",
            f"- Players can hurt each other everywhere in {title} from now on, for the game knows that only for a whole area."]


def looked_over(module):
    """[(area, what is wrong)]"""
    out = []
    for at in pits(module):
        area, tags = at[0], {str(one.get("Tag", "")) for one in module.git(at[0]).get("WaypointList") or ()}
        out += [(area, f"the pit has no waypoint {tag}") for tag in (MIDDLE, OUT, *AROUND) if tag not in tags]
        if int(module.root(f"{area}.are").get("PlayerVsPlayer", 3)) in (0, 1):
            out.append((area, "players can't hurt each other here, so nobody wins a fight in the pit: Player vs. Player has to be Full"))
        if SCRIPT not in module_check.scripts_of(entry_of(module, at), "ScriptHeartbeat"):
            out.append((area, f"{questing.name_of(entry_of(module, at))} runs a pit without the script {SCRIPT} at OnHeartbeat, so a fighter who leaves the game is never beaten"))
    if out or pits(module):
        row = module_check.scripts_of(module.root(FILE), "Mod_OnPlrDeath")
        if pits(module) and (not row or row[0] != SCRIPT):
            out.append(("", f"the script {SCRIPT} doesn't run first when a player dies, so who is beaten in the pit dies like anywhere else"))
    return out
