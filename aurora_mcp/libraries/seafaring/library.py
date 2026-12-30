"""Seafaring: ships that sail. A captain takes players from port to port, and players own ships of their own, travel on their decks, meet others at sea and board them. seawords.py understands the words, seaports.py puts it into
the module, seaheard.py finds it in a whole wish, and scripts/au_sail.nss does it in the game. The ship itself, its deck on the water and the cabins below it, is the work of the library "rooms".

The ideas of a ship as an area of its own, of a course that somebody on board is told, and of ships that are roped together at sea and boarded, were learned from the ship system by ActionReplay in City of Winds by Mithreas.
Nothing of its code is in here. Thanks to both."""
import re

import demands
import module_check
import questing
import seaheard
import seaports
import seawords
import shared
import shelf
import stones
import tilesense
from pitheard import Files
from shelf import Library, bench
from warwords import titles_in

EXAMPLES = '"a captain takes players from Millbrook to Port Elm for 50 gold", "players can buy the Merry Gull for 5000 gold", "pirates attack now and then", "players can board each other\'s ships at sea"'

here = Library(__file__, "1.0", "ships that sail: a captain takes players from port to port, they own ships of their own, and board others at sea",
               words=r"\b(?:ferry|ferries|ferrym[ae]n|seafaring|sail(?:s|ing)?|voyages?|port\s+to\s+port|(?:buy|own|sell)s?\s+(?:a\s+|their\s+own\s+)?(?:ships?|boats?)|board\s+(?:a\s+|the\s+|other\s+|each\s+other's\s+)?ships?|pirates?|shipwright)\b",
               parts=[["ships that sail", seawords.ABOUT.pattern, "make_system(the user's words about it)"]],
               needs=("systems", "rooms", "life", "campaigns"),
               tries=[("two small ports, Millbrook and Port Elm. A captain takes players from one to the other for 20 gold", {
                   "the script is there": lambda old, new: "au_sail.ncs" in new.files,
                   "two ports": lambda old, new: sum(b"AU_PORT" in data for name, data in new.files.items() if name.endswith(".git")) > 1})])


def about(module, what):
    """Whether these words mean ships that sail. Where they do already, "the voyage takes two minutes" is enough"""
    if seawords.ABOUT.search(what) or seawords.AWAY.search(what):
        return True
    if re.search(rf"\b{seawords.BUYS}\b", what, re.I) and any(title in decks_of(module) for *_, title in titles_in(what, module.titles.values())):
        return True
    if questing.ASKS.search(what) and re.search(rf"\b{seawords.SHIP}\b", what, re.I):
        return True
    more = seawords.MORE.search(what) and not (seawords.TRIP.search(what) and stones.rule_of(module)) or any(title in decks_of(module) for *_, title in titles_in(what, module.titles.values()))
    return seaports.rule_of(module) is not None and bool(more) and not re.search(r"\b(?:travel\s+stones?|respawn|dies?|death|hungry|thirsty|bank|bets?|stakes?)\b", what, re.I)


def decks_of(module):
    return [module.titles[area] for area in module.titles if seaports.is_ship(module, area)]


def somebody(module, area, words, names, new, spot):
    """Whoever sails here: the one who is there, or a new one -> (area, number), what is told about it, the module as it is then"""
    title, at = module.titles[area], seaports.one_for(module, area, words, names)
    if at:
        return at, [], module
    before, wheel = len(module.those(area)), new == seaports.HELM and any(str(one.get("Tag", "")) == "ship_wheel" for one in module.git(area).get("WaypointList") or ())
    named = words and questing.is_name(words)
    who = f"{words}: {seaports.CAPTAINS[0][1]}" if named else words or new
    told = bench.first("make_person", who=f"{who}, at the wheel", area=title) if wheel else bench.first("make_person", who=who, area=title, **dict(zip("xy", spot())))
    module = questing.opened(bench.jobs(), tuple(bench.module_haks()))
    return (area, min(before, len(module.those(area)) - 1)), [told], module


def make(work, haks, module, what):
    """make_system, for ships that sail"""
    old = seaports.rule_of(module)
    if questing.ASKS.search(what):
        return "\n".join(seaports.told(module)) if old else f"No ship sails yet. make_system({EXAMPLES.split(', ')[0]}) begins it."
    if seawords.AWAY.search(what):
        if not old:
            raise ValueError(f"No ship sails here. {seaports.STANDS}")
        seaports.off(module)
        return "\n".join(["No ship sails any more. The captains, the helmsmen and the ships stay where they are. Who owned which ship isn't lost: if ships sail again, they still have them.", *brought(work, module, {})])
    decks = decks_of(module)
    rule, order = seawords.read(what, old, module.titles.values(), decks)
    known = f"There are: {', '.join(module.titles.values()) or 'none yet'}."
    if rule == (old or seawords.Rule()) and order == seawords.Order(lost=order.lost) and (order.lost or not old and not seawords.ABOUT.search(what)):
        raise ValueError(f"This says nothing about ships that can be made{f': {chr(59).join(order.lost)}' if order.lost else ''}. What can be said: {EXAMPLES}. {known} {seaports.STANDS}")
    code_of = {title: code for code, title in module.titles.items()}
    is_port = {area for area, _ in seaports.marks(module, seaports.PORT)}
    if missing := [title for title in order.closed if code_of[title] not in is_port]:
        raise ValueError(f"No ship sails to {' and '.join(missing)} anyway. {seaports.STANDS}")
    if not old and len(order.ports) < 2 and not order.sold and not order.ferries:
        raise ValueError(f"Between which ports shall they sail? {known} Say \"a captain takes players from AREA to AREA for 50 gold\". {seaports.STANDS}")
    for_sale = [(one, price) for title, price in order.sold for one in ([title] if title else [deck for deck in decks if deck not in order.ferries and deck not in order.met])]
    lines, where = [], [code_of[title] for title in order.ports if title not in order.closed]
    says = {code_of.get(port, ""): who for who, port in order.captains}
    for n, area in enumerate(where):
        words = says.get(area) or (says.get("", "") if n == 0 else "")
        fresh = seaports.CAPTAINS[(len(is_port) + n) % len(seaports.CAPTAINS)]
        at, told, module = somebody(module, area, words, seaports.IN_PORT, ": ".join(fresh), lambda area=area: seaports.at_the_quay(module, area))
        lines += told
        says[area] = questing.name_of(module.those(at[0])[at[1]])
    helm = dict.fromkeys([*(code_of[title] for title in order.ferries), *(code_of[title] for title, price in for_sale if price)])
    for area in helm:
        at, told, module = somebody(module, area, "", seaports.AT_THE_HELM, seaports.HELM, lambda area=area: seaports.at_the_stern(module, area))
        lines += told
        helm[area] = questing.name_of(module.those(at[0])[at[1]])
    # nothing of the module was changed before this line: whoever is made comes in through a tool of its own, and then the module is opened anew
    for title in order.closed:
        seaports.closed(module, code_of[title])
    for areas, line in ((where, seaports.ASHORE), (helm, seaports.ABOARD)):
        for area in areas:
            if not seaports.sailors(module, area):
                seaports.sails(module, seaports.one_for(module, area, says.get(area) if areas is where else helm[area], ()), line)
    for area in where:
        seaports.port(module, area)
        lines += seaports.moored(module, area)
    for title in order.ferries:
        seaports.ship(module, code_of[title], {"AU_SHIP_FERRY": 1})
    for title, price in for_sale:
        seaports.ship(module, code_of[title], {"AU_SHIP_PRICE": price or None})
    for title in order.met:
        seaports.ship(module, code_of[title], {"AU_SHIP_MEETS": 1})
    for area, one in seaports.marks(module, seaports.DECK):
        fight = bool(rule.board and int(module_check.variables_of(one).get("AU_SHIP_PRICE", 0)))
        if fight or old and old.board:
            shared.players_fight(module, area, "ships", fight)
    seaports.ruled(module, rule)
    if order.sold and not for_sale:
        lines.append("STILL OPEN: there is no ship yet that players could buy. Build one with its deck: new_area(name=\"The Merry Gull\", rooms=\"a merchant ship at anchor\"), then \"players can buy the Merry Gull for 5000 gold\".")
    return "\n".join([*lines, *seaports.told(module), *(f"NOT DONE, not understood: {one}." for one in order.lost), *brought(work, module, seaports.script_files() | seaports.blueprints())])


def brought(work, module, more):
    """Into the module"""
    return shared.brought(work, module, more)


def faults(files):
    return seaports.looked_over(Files(files)) if b"AU_SAIL_TIME" in files.get(seaports.FILE, b"") or any(b"AU_PORT" in data for name, data in files.items() if name.endswith(".git") and seaports.FILE in files) else []


def remarks(files, haks, area, wish):
    return [(3, what) for where, what in faults(files) if where == area]


def loose(files):
    return [what for _, what in faults(files)]


shared.SYSTEMS.append(shared.System(about, make, seaheard.takes))
demands.WHOLE.append(seaheard.hears)
demands.CHECKS.append(seaheard.checks)
tilesense.REMARKS.append(remarks)
shelf.LOOSE.append(loose)
module_check.CHAINS.append({seaports.SCRIPT: {"OnEnter": seaports.KEEPS}})
