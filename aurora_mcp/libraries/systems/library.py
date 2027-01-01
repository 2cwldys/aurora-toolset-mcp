"""Systems for a whole module, each from a sentence, each on or off by itself. What happens when a player has died: deathwords.py understands the words, dying.py puts it into the module, and scripts/au_death.nss does it in the game.
Pits in which players fight each other: pitwords.py, pits.py and scripts/au_pit.nss. A war of two sides over territories: warwords.py, wars.py and scripts/au_war.nss. Hunger and thirst: needwords.py, needs.py and scripts/au_needs.nss. A bank: bankwords.py, banks.py and scripts/au_bank.nss.
Stones between which players travel: stonewords.py, stones.py and scripts/au_stone.nss. Undead that rise again: risewords.py, restless.py, riseheard.py and scripts/au_rise.nss.
Chests that keep what players put in: chestwords.py, chests.py, chestheard.py and scripts/au_chest.nss. Crystals that remember a spot and lead back to it: crystalwords.py, crystals.py,
crystalheard.py and scripts/au_mark.nss"""
import re

import bankheard
import banks
import bankwords
import chestheard
import crystalheard
import crystals
import crystalwords
import deathwords
import demands
import dying
import dyingheard
import goods
import homemade
import module_check
import needheard
import needs
import needwords
import pitheard
import pits
import pitwords
import questing
import restless
import riseheard
import shared
import shelf
import sieges
import siegewords
import stoneheard
import stones
import stonewords
import tilesense
import warheard
import wars
import warwords
from shared import brought
from shelf import Library, bench

EXAMPLES = '"when players die, they wake up in the temple, for 10 % of their gold", "players who die leave a body that others can carry to the priest, who raises them for 200 gold"'


here = Library(__file__, "1.7", "systems for a whole module: what happens when a player dies, pits where players fight, a war over territories, hunger and thirst, a bank, travel stones, undead that rise again, chests that keep what players put in, crystals that lead back to a spot",
               words=r"\b(?:respawn(?:s|ing)?|death\s+(?:system|rules?|penalty)|raises?\s+the\s+dead|dead\s+players?|when\s+(?:an?\s+|the\s+)?players?\s+dies?|perma-?death)\b",
               parts=[["what happens when players die", r"\b(?:respawn(?:s|ing)?|players?\s+(?:who\s+)?dies?|dead\s+players?)\b", "make_system(the user's words about it)"]],
               needs=("life", "campaigns", "shops"),
               tries=[("a small village with a priest. When players die, they wake up at the priest and lose 10 % of their gold", {
                   "the script is there": lambda old, new: "au_death.ncs" in new.files,
                   "a place to wake up": lambda old, new: any(b"AU_WAKE" in data for name, data in new.files.items() if name.endswith(".git"))})])


@here.tool(whole=True, takes=lambda pieces, where: dyingheard.takes(pieces, where) or pitheard.takes(pieces, where) or warheard.takes(pieces, where) or needheard.takes(pieces, where) or bankheard.takes(pieces, where) or stoneheard.takes(pieces, where) or next((got for one in shared.SYSTEMS if (got := one.takes(pieces, where))), None), doing="Makes a system for the whole module", looks=lambda given: bool(questing.ASKS.search(given.get("what") or "")))
def make_system(what: str) -> str:
    """Death, duels.

    Death of players: where they wake up, after how long, what it costs in gold and experience, whether a body stays that others can carry, who raises them. "when players die, they wake up in the temple, for 10 % of their gold". Then "and it
    costs 50 gold more", "how is it now?", "take the death system off". Pits: "a fighting pit in the arena, one against one for 100 gold, and the audience can bet 50 gold", then "the stake is 200 gold", "take the pit away". War: "a war
    between the Legion and the Horde over the Old Mill, the Bridge and Millbrook. The herald stands in the castle", then "whoever takes one gets 200 gold", "a gate that rams and catapults break, and hired guards", "the Bridge is no territory any more", "take the war away". Hunger: "players get hungry and
    thirsty: food lasts four hours and water three", then "whoever starves dies", "take the hunger away". Banks: "a bank in Millbrook that keeps gold and things, with 2 % interest a week", then "players can borrow up to 1000 gold", "another
    banker in the castle", "take the bank away". Travel: "travel stones in Millbrook, the Old Mill and the Bridge", then "each journey costs 50 gold", "no stone in the Bridge any more". Undead: "undead
    rise again after ten seconds, unless holy damage or a stake ends them", then "vampires rise in their coffins", "skeletons stay dead", "undead rise only in the Old Crypt", "undead stay dead again". Chests: "a chest beside the innkeeper in which each player finds their own things again", then "it holds 60 things",
    "everybody shares it", "another personal chest in Millbrook", "take the personal chest away". Crystals: "a crystal of return that remembers a spot and leads players back to it", then "it breaks after three journeys", "friends come along",
    "not in the Old Crypt", "take the crystals away". You as Dungeon Master: "an agent can be the Dungeon Master of this module", then lead_server, "take the dungeon master away"."""
    work, haks = bench.jobs(), tuple(bench.module_haks())
    module = questing.opened(work, haks)
    if other := next((one for one in shared.SYSTEMS if one.about(module, what)), None):
        return other.make(work, haks, module, what)
    if about_hunger(module, what):
        return hunger(work, haks, module, what)
    if about_stones(module, what):
        return stone(work, haks, module, what)
    if about_a_bank(module, what):
        return bank(work, haks, module, what)
    if about_a_war(module, what):
        return war(work, haks, module, what)
    if about_a_pit(module, what):
        return pit(work, haks, module, what)
    old = dying.rule_of(module)
    if deathwords.AWAY.search(what):
        if old is None:
            return "\n".join(dying.told(module))
        dying.off(module)
        return "\n".join(["Dying is as it was before. What stood at the events of the module is there again.", *brought(work, module, {})])
    if questing.ASKS.search(what):
        return "\n".join(dying.told(module))
    rule, lost = deathwords.read(what, old)
    if rule == (old or deathwords.Rule()) and (lost or old is None and deathwords.says_nothing(what)):
        raise ValueError(f"This says nothing about dying that can be made: {'; '.join(lost) or what}. What can be said: {EXAMPLES}. Nothing was changed.")
    told = dying.laid(module, rule)
    if pits.pits(module):
        pits.in_front(module)
    return "\n".join([*told, *(f"NOT DONE, not understood: {one}." for one in lost), *brought(work, module, dying.script_files() | (dying.blueprints() if rule.body else {}))])


def about_a_pit(module, what):
    """Whether these words mean a pit. Where one is there already, "the stake is 200 gold" is enough"""
    if deathwords.IS_ABOUT.search(what) or deathwords.AWAY.search(what):
        return False
    return bool(pitwords.ABOUT.search(what) or pits.pits(module) and re.search(rf"\bpits?\b|{pitwords.BETS}|\bstakes?\b|{pitwords.EVERYBODY}|{pitwords.SIZES.pattern}", what, re.I))


def pit(work, haks, module, what):
    """make_system, for a pit"""
    there = pits.pits(module)
    rule, order = pitwords.read(what, None, module.titles.values())
    at = next((one for one in there if module.titles[one[0]].lower() == order.where.lower()), None) if order.where else there[0] if len(there) == 1 else None
    if len(there) > 1 and not at and not order.where:
        raise ValueError(f"Which pit? They are in: {', '.join(module.titles[area] for area, _ in there)}. {pits.STANDS}")
    if questing.ASKS.search(what):
        return "\n".join(pits.told(module, at)) if at else "No pit is there yet. make_system(\"a fighting pit in the arena, one against one for 100 gold, and the audience can bet 50 gold\") makes one."
    if pitwords.AWAY.search(what):
        if not at:
            raise ValueError(f"There is no pit{f' in {order.where}' if order.where else ''}. {pits.STANDS}")
        said = f"The pit in {module.titles[at[0]]} is gone, and players can hurt each other there only as before. {questing.name_of(pits.entry_of(module, at))} stays."
        pits.off(module, at)
        return "\n".join([said, *brought(work, module, {})])
    if at:
        rule, order = pitwords.read(what, pits.rule_of(pits.entry_of(module, at)), module.titles.values())
    lines, who, area = [], at, at[0] if at else pits.area_for(module, order)
    if order.master or not at:
        found = questing.those_called(module, order.master or "pit master", area) or (questing.those_called(module, order.master) if order.master and questing.is_name(order.master) else [])
        if found and found[0][0] != area:
            raise ValueError(f"{order.master} is in {module.titles[found[0][0]]}, and the pit in {module.titles[area]}. Whoever runs it has to be there. {pits.STANDS}")
        if not found:
            x, y, room = pits.ring(module, area)
            spot = pits.outside(module, area, x, y, room)
            named = order.master and questing.is_name(order.master)
            words = f"{order.master}: {pits.NEW}" if named else order.master or f"Pit Master: {pits.NEW}"
            lines.append(bench.first("make_person", who=words, area=module.titles[area], x=spot[0], y=spot[1]))
            module = questing.opened(work, haks)
            found = [(area, len(module.those(area)) - 1)]
        who = found[0]
        if at and who != at:
            pits.off(module, at)
    pits.laid(module, who, rule)
    lines += [*pits.told(module, who), *(f"NOT DONE, not understood: {one}." for one in order.lost)]
    return "\n".join([*lines, *brought(work, module, pits.script_files())])


def about_hunger(module, what):
    """Whether these words mean hunger or thirst. Where it is there already, "food lasts six hours" is enough"""
    if needwords.ABOUT.search(what) or needwords.AWAY.search(what):
        return True
    return needs.rule_of(module) is not None and bool(needwords.MORE.search(what)) and not deathwords.IS_ABOUT.search(what) and not pitwords.ABOUT.search(what)


def hunger(work, haks, module, what):
    """make_system, for hunger and thirst"""
    old = needs.rule_of(module)
    if questing.ASKS.search(what):
        return "\n".join(needs.told(module)) if old else "Nobody gets hungry yet. make_system(\"players get hungry and thirsty: food lasts four hours and water three\") changes that."
    if needwords.AWAY.search(what):
        if not old:
            raise ValueError("Nobody gets hungry here. Nothing was changed.")
        needs.off(module)
        return "\n".join(["Nobody gets hungry or thirsty any more. The bread, the meal and the water stay in the palette and in the shops: they do nothing now.", *brought(work, module, {})])
    rule, lost = needwords.read(what, old)
    if lost and rule == (old or needwords.Rule()) and old:
        raise ValueError(f"This says nothing about hunger or thirst that can be made: {'; '.join(lost)}. Nothing was changed.")
    needs.laid(module, rule)
    lines = needs.told(module)
    if not needs.sold(module):
        lines.append("STILL OPEN: no shop sells any of it. make_shop(area=\"AREA\", what=\"the innkeeper also sells bread, hot meals and jugs of water\") does it.")
    return "\n".join([*lines, *(f"NOT DONE, not understood: {one}." for one in lost), *brought(work, module, needs.script_files() | needs.blueprints())])


def about_a_bank(module, what):
    """Whether these words mean a bank. Where one is there already, "2 % interest a week" is enough"""
    if deathwords.IS_ABOUT.search(what) or needwords.ABOUT.search(what) or pitwords.ABOUT.search(what) or re.search(warwords.LAND, what, re.I):
        return False
    return bool(bankwords.ABOUT.search(what) or banks.rule_of(module) and (bankwords.MORE.search(what) or re.search(bankwords.NO_THINGS, what, re.I)))


def bank(work, haks, module, what):
    """make_system, for a bank"""
    old, there = banks.rule_of(module), banks.bankers(module)
    if questing.ASKS.search(what):
        return "\n".join(banks.told(module)) if old else "No bank is there yet. make_system(\"a bank in Millbrook that keeps gold and things, with 2 % interest a week\") makes one."
    rule, order = bankwords.read(what, old, module.titles.values())
    area = pits.area_for(module, order) if order.where else ""
    if bankwords.AWAY.search(what):
        those = [at for at in there if not area or at[0] == area]
        if not those:
            raise ValueError(f"There is no bank{f' in {order.where}' if area else ''}. {banks.STANDS}")
        names = " and ".join(questing.name_of(banks.entry_of(module, at)) for at in those)
        if len(those) == len(there):
            banks.off(module)
        else:
            for at in those:
                banks.serves_no_more(module, at)
        return "\n".join([f"{names} {'keep' if len(those) > 1 else 'keeps'} no gold any more, and {'stay' if len(those) > 1 else 'stays'} where they are. What players have there isn't lost: with a new bank it is there again.", *brought(work, module, {})])
    if old and rule == old and order == bankwords.Order(lost=order.lost) and order.lost:
        raise ValueError(f"This says nothing about the bank that can be made: {'; '.join(order.lost)}. {banks.STANDS}")
    lines, beside = [], order.more or area and not any(at[0] == area for at in there)
    if beside or order.banker or not there:
        place = area or (there[0][0] if there and not order.more else str(module.root(banks.FILE).get("Mod_Entry_Area") or "").lower())
        place = place if place in module.titles else next(iter(module.titles), "")
        named = order.banker and questing.is_name(order.banker)
        found = [at for at in questing.those_called(module, order.banker or "banker", area or (place if order.more else "")) if at not in there or order.banker]
        if not found:
            x, y = module.plan.ground(place).somewhere(1, 1.0)[0]
            name = next((one for one in banks.NAMES if not questing.those_called(module, one, place)), "")  # whoever has the same name and looks is there already, and isn't made again
            if not order.banker and not name:
                raise ValueError(f"There are {len(banks.NAMES)} bankers in {module.titles[place]} already. Say who else it shall be: \"Mara is another banker in {module.titles[place]}\". {banks.STANDS}")
            lines.append(bench.first("make_person", who=f"{order.banker}: {banks.NEW}" if named else order.banker or f"{name}: {banks.NEW}", area=module.titles[place], x=x, y=y))
            module = questing.opened(work, haks)
            found = [(place, len(module.those(place)) - 1)]
        if there and not beside and found[0] not in there:  # "Mara is the banker": in place of the one who was it
            banks.serves_no_more(module, there[0] if len(there) == 1 else next((at for at in there if at[0] == found[0][0]), there[0]))
        banks.serves(module, found[0])
    banks.ruled(module, rule)
    return "\n".join([*lines, *banks.told(module), *(f"NOT DONE, not understood: {one}." for one in order.lost), *brought(work, module, banks.script_files())])


def about_stones(module, what):
    """Whether these words mean stones between which players travel. Where there are some already, "each journey costs 50 gold" is enough"""
    if stonewords.ABOUT.search(what):
        return True
    return stones.rule_of(module) is not None and bool(stonewords.MORE.search(what)) and not any(one.search(what) for one in (deathwords.IS_ABOUT, needwords.ABOUT, pitwords.ABOUT, bankwords.ABOUT, warwords.ABOUT))


def stone(work, haks, module, what):
    """make_system, for travel stones"""
    old = stones.rule_of(module)
    if questing.ASKS.search(what):
        return "\n".join(stones.told(module)) if old else "No travel stones are there yet. make_system(\"travel stones in AREA, AREA and AREA\") puts some down."
    if stonewords.AWAY.search(what):
        if not old:
            raise ValueError(f"There are no travel stones. {stones.STANDS}")
        stones.off(module)
        return "\n".join(["The travel stones are gone. Which ones a character had found isn't lost: if they stand there again, everybody still knows them.", *brought(work, module, {})])
    rule, order = stonewords.read(what, old, module.titles.values())
    code_of = {title: code for code, title in module.titles.items()}
    there = {area for area, _ in stones.stones(module)}
    away = [code_of[title] for title in order.without]
    if missing := [module.titles[area] for area in away if area not in there] if not order.every else []:
        raise ValueError(f"No travel stone stands in {' and '.join(missing)}. {stones.STANDS}")
    where = [area for area in dict.fromkeys(module.titles if order.every else [code_of[title] for title in order.stands]) if area not in away]
    known = f"There are: {', '.join(module.titles.values()) or 'none yet'}."
    if not old and not where:
        raise ValueError(f"In which areas shall they stand? {known} Say \"travel stones in AREA, AREA and AREA\", or \"in every area\"{f'. Not understood: {chr(59).join(order.lost)}' if order.lost else ''}. {stones.STANDS}")
    if old and rule == old and not where and not away and order.lost:
        raise ValueError(f"This says nothing about the travel stones that can be made: {'; '.join(order.lost)}. {known} {stones.STANDS}")
    for area in away:
        if area in there:
            stones.gone(module, area)
    for area in where:
        stones.raised(module, area)
    stones.ruled(module, rule)
    return "\n".join([*stones.told(module), *(f"NOT DONE, not understood: {one}." for one in order.lost), *brought(work, module, stones.script_files() | stones.blueprints())])


def about_a_war(module, what):
    """Whether these words mean a war over territories. Where one is there already, "whoever takes one gets 200 gold" is enough"""
    if deathwords.IS_ABOUT.search(what) or deathwords.AWAY.search(what) or pitwords.ABOUT.search(what) and not re.search(warwords.LAND, what, re.I):
        return False
    return bool(warwords.ABOUT.search(what) or wars.rule_of(module) and re.search(rf"\b(?:{warwords.HERALD}|{warwords.SIDES}|{warwords.TRUCE}|{warwords.CHEST}|flags?|winners?|whoever\s+takes|{siegewords.GATE})\b|{siegewords.SURE.pattern}", what, re.I) and not re.search(r"\b(?:pits?|stakes?|bets?)\b", what, re.I))


def gates_of(module, old, rule, order, before, areas):
    """-> (the rule, the areas that have a gate after this sentence). Without a name it is meant for all of them"""
    code_of, had = {title: code for code, title in module.titles.items()}, sieges.gated(module, before)
    named, without = [code_of[title] for title in order.gated], [code_of[title] for title in order.ungated]
    if not rule.gate:
        return rule, []
    if old and old.gate:
        those = [*had, *named, *([area for area in areas if area not in before] if len(had) == len(before) and not named else [])]
    else:
        those = named or areas
    those = [area for area in areas if area in those and area not in without]
    return (rule, those) if those else (rule._replace(gate=0, ram=0, catapult=0), [])


def war(work, haks, module, what):
    """make_system, for a war"""
    old, at = wars.rule_of(module), wars.herald(module)
    if questing.ASKS.search(what):
        return "\n".join(wars.told(module)) if old else "No war is there yet. make_system(\"a war between the Legion and the Horde over the Old Mill, the Bridge and Millbrook. The herald stands in the castle\") makes one."
    if warwords.AWAY.search(what):
        if not old:
            raise ValueError(f"There is no war. {wars.STANDS}")
        name = questing.name_of(module.those(at[0])[at[1]]) if at else ""
        wars.off(module)
        return "\n".join([f"The war is gone, and with it all flags.{f' {name} stays.' if name else ''} Players can hurt each other there only as before.", *brought(work, module, {})])
    rule, order = warwords.read(what, old, module.titles.values())
    if old and rule == old and order.lost and order == warwords.Order(lost=order.lost):
        raise ValueError(f"This says nothing about the war that can be made: {'; '.join(order.lost)}. {wars.STANDS}")
    code_of = {title: code for code, title in module.titles.items()}
    stands = code_of.get(order.stands, "")
    found = questing.those_called(module, order.herald, stands) if order.herald else [] if stands and at and at[0] != stands else [at] if at else questing.those_called(module, "herald", stands)
    if not stands:
        stands = found[0][0] if found else str(module.root(wars.FILE).get("Mod_Entry_Area") or "").lower()
    stands = stands if stands in module.titles else next(iter(module.titles), "")
    before = wars.lands(module)
    areas, lines = wars.fought_over(module, order, before, stands), []
    rule, gated = gates_of(module, old, rule, order, before, areas)
    if not found:
        x, y = module.plan.ground(stands).somewhere(1, 1.0)[0]
        named = order.herald and questing.is_name(order.herald)
        lines.append(bench.first("make_person", who=f"{order.herald}: {wars.NEW}" if named else order.herald or f"Herald of the War: {wars.NEW}", area=module.titles[stands], x=x, y=y))
        module = questing.opened(work, haks)
        found = [(stands, len(module.those(stands)) - 1)]
    if rule.guards and f"{sieges.guard_code(rule)}.utc" not in module.files:
        at = [module.titles[found[0][0]], questing.name_of(module.those(found[0][0])[found[0][1]])]
        lines.append(bench.first("make_person", who=sieges.guard_words(rule)))
        module = questing.opened(work, haks)
        found = questing.those_called(module, at[1], found[0][0]) or found
    narrow = wars.laid(module, found[0], rule, areas, gated)
    lines += [f"NOT DONE: before the flag in {module.titles[area]} is no room for a gate. Put the flag where more floor is open, in the toolset, and say then: \"{module.titles[area]} has a gate\"." for area in narrow]
    lines += [f"NOT DONE: {title} is no territory of the war, so it has no gate. Say first: \"{title} is a territory, too\"." for title in order.gated if code_of[title] not in areas]
    new = sieges.nobody_said(rule, old, what) if sieges.used(rule) else []
    return "\n".join([*lines, *wars.told(module), *([f"Tell the user: nobody said that {', '.join(new)}. A sentence changes each of them."] if new else []), *(wars.not_done(module, one) for one in order.lost),
                      *brought(work, module, wars.script_files(rule) | wars.blueprints(rule))])


def pit_faults(files):
    """[(where, what)]. A plan or a story may hand on some files of a module, without the one that has its variables: then nothing is known of them"""
    return pits.looked_over(pitheard.Files(files)) if files.get(pits.FILE) and any(b"AU_PIT_ROOM" in data for name, data in files.items() if name.endswith(".git")) else []


def war_faults(files):
    return wars.looked_over(pitheard.Files(files)) if b"AU_WAR_LANDS" in files.get(wars.FILE, b"") else []


def war_remarks(files, haks, area, wish):
    return [(3, what) for where, what in war_faults(files) if where == area]


def war_loose(files):
    return [what for _, what in war_faults(files)]


def hunger_loose(files):
    return [what for _, what in needs.looked_over(pitheard.Files(files))] if b"AU_NEEDS_FOOD" in files.get(needs.FILE, b"") else []


def bank_faults(files):
    return banks.looked_over(bankheard.Files(files)) if b"AU_BANK_DAYS" in files.get(banks.FILE, b"") else []


def bank_remarks(files, haks, area, wish):
    return [(3, what) for where, what in bank_faults(files) if where == area]


def bank_loose(files):
    return [what for _, what in bank_faults(files)]


def stone_faults(files):
    return stones.looked_over(stoneheard.Files(files)) if b"AU_STONE" in files.get(stones.FILE, b"") else []


def stone_remarks(files, haks, area, wish):
    return [(3, what) for where, what in stone_faults(files) if where == area]


def stone_loose(files):
    return [what for _, what in stone_faults(files)]


def pit_remarks(files, haks, area, wish):
    return [(3, what) for where, what in pit_faults(files) if where == area]


def pit_loose(files):
    return [what for _, what in pit_faults(files)]


demands.WHOLE.append(dyingheard.hears)
demands.CHECKS.append(dyingheard.checks)
demands.WHOLE.append(pitheard.hears)
demands.CHECKS.append(pitheard.checks)
demands.WHOLE.append(warheard.hears)
demands.CHECKS.append(warheard.checks)
demands.WHOLE.append(needheard.hears)
demands.CHECKS.append(needheard.checks)
demands.WHOLE.append(bankheard.hears)
demands.CHECKS.append(bankheard.checks)
demands.WHOLE.append(stoneheard.hears)
demands.CHECKS.append(stoneheard.checks)
demands.WHOLE.append(riseheard.hears)
demands.CHECKS.append(riseheard.checks)
demands.WHOLE.append(chestheard.hears)
demands.CHECKS.append(chestheard.checks)
demands.WHOLE.append(crystalheard.hears)
demands.CHECKS.append(crystalheard.checks)
shared.SYSTEMS.append(shared.System(riseheard.about, riseheard.make, riseheard.takes))
shared.SYSTEMS.append(shared.System(chestheard.about, chestheard.make, chestheard.takes))
shared.SYSTEMS.append(shared.System(crystalheard.about, crystalheard.make, crystalheard.takes))
tilesense.REMARKS.extend((pit_remarks, war_remarks, bank_remarks, stone_remarks))
shelf.LOOSE.extend((pit_loose, war_loose, hunger_loose, bank_loose, stone_loose, riseheard.loose, chestheard.loose, crystalheard.loose))
module_check.CHAINS.append({dying.SCRIPT: dying.NEXT})
module_check.CHAINS.append({pits.SCRIPT: pits.KEEPS})
module_check.CHAINS.append({wars.SCRIPT: {wars.EVENT: wars.KEEPS}})
module_check.CHAINS.append({sieges.SCRIPT: {sieges.EVENT: sieges.KEEPS}})
goods.also(homemade.Plain("stakes", r"(?:sharp(?:ened)? |pointed )?(?:wood(?:en)? )?stakes?(?: against (?:vampires|(?:the )?undead))?", "Wooden Stake", 79, restless.ICON, 5, "", restless.STAKE, restless.blueprints()[f"{restless.STAKE}.uti"]))
goods.also(homemade.Plain("crystals of return", rf"(?:{crystalwords.NAMED})", "Crystal of Return", crystals.BASE, crystals.ICON, crystals.PRICE, "", crystals.CRYSTAL, crystals.blueprints()[f"{crystals.CRYSTAL}.uti"]))
module_check.CHAINS.append({needs.SCRIPT: needs.NEXT})
module_check.CHAINS.append({banks.SCRIPT: banks.EVENTS})
module_check.CHAINS.append({restless.SCRIPT: restless.EVENTS})
module_check.CHAINS.append({crystals.SCRIPT: crystals.EVENTS})
module_check.CHAINS.append({stones.SCRIPT: {"OnUsed": stones.KEEPS}})
