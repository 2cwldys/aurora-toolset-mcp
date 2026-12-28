"""Systems for a whole module, each from a sentence, each on or off by itself. What happens when a player has died: deathwords.py understands the words, dying.py puts it into the module, and scripts/au_death.nss does it in the game.
Pits in which players fight each other: pitwords.py, pits.py and scripts/au_pit.nss"""
import re

import deathwords
import demands
import dying
import dyingheard
import module_check
import pitheard
import pits
import pitwords
import questing
import shelf
import tilesense
from shelf import Library, bench

EXAMPLES = '"when players die, they wake up in the temple, for 10 % of their gold", "players who die leave a body that others can carry to the priest, who raises them for 200 gold"'


here = Library(__file__, "1.1", "systems for a whole module: what happens when a player dies, and pits where players fight",
               words=r"\b(?:respawn(?:s|ing)?|death\s+(?:system|rules?|penalty)|raises?\s+the\s+dead|dead\s+players?|when\s+(?:an?\s+|the\s+)?players?\s+dies?|perma-?death)\b",
               parts=[["what happens when players die", r"\b(?:respawn(?:s|ing)?|players?\s+(?:who\s+)?dies?|dead\s+players?)\b", "make_system(the user's words about it)"]],
               needs=("life", "campaigns"),
               tries=[("a small village with a priest. When players die, they wake up at the priest and lose 10 % of their gold", {
                   "the script is there": lambda old, new: "au_death.ncs" in new.files,
                   "a place to wake up": lambda old, new: any(b"AU_WAKE" in data for name, data in new.files.items() if name.endswith(".git"))})])


@here.tool(whole=True, takes=lambda pieces, where: dyingheard.takes(pieces, where) or pitheard.takes(pieces, where), doing="Makes a system for the whole module", looks=lambda given: bool(questing.ASKS.search(given.get("what") or "")))
def make_system(what: str) -> str:
    """Players' death, duel pits.

    Death: where they wake up, after how long, what it costs in gold and experience, whether a body stays that others can carry, who raises them. "when players die, they wake up in the temple, for 10 % of their gold". Then "and it
    costs 50 gold more", "how is it now?", "take the death system off". Pits: "a fighting pit in the arena, one against one for 100 gold, and the audience can bet 50 gold", then "the stake is 200 gold", "take the pit away"."""
    work, haks = bench.jobs(), tuple(bench.module_haks())
    module = questing.opened(work, haks)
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


def pit_faults(files):
    """[(where, what)]. A plan or a story may hand on some files of a module, without the one that has its variables: then nothing is known of them"""
    return pits.looked_over(pitheard.Files(files)) if files.get(pits.FILE) and any(b"AU_PIT_ROOM" in data for name, data in files.items() if name.endswith(".git")) else []


def pit_remarks(files, haks, area, wish):
    return [(3, what) for where, what in pit_faults(files) if where == area]


def pit_loose(files):
    return [what for _, what in pit_faults(files)]


def brought(work, module, more):
    done = module.done()
    ifo = done.pop(dying.FILE)
    module.plan.drv.check.kept |= done | more
    told = work.brought(module.plan, "")
    if ifo != work.drv.check.files().get(dying.FILE):
        work.while_closed({dying.FILE: ifo})
    return told


demands.WHOLE.append(dyingheard.hears)
demands.CHECKS.append(dyingheard.checks)
demands.WHOLE.append(pitheard.hears)
demands.CHECKS.append(pitheard.checks)
tilesense.REMARKS.append(pit_remarks)
shelf.LOOSE.append(pit_loose)
module_check.CHAINS.append({dying.SCRIPT: dying.NEXT})
module_check.CHAINS.append({pits.SCRIPT: pits.KEEPS})
