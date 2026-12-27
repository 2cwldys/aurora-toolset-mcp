"""Systems for a whole module, each from a sentence, each on or off by itself. What happens when a player has died is the first: deathwords.py understands the words, dying.py puts it into the module, and scripts/au_death.nss does it
in the game"""
import deathwords
import demands
import dying
import dyingheard
import module_check
import questing
from shelf import Library, bench

EXAMPLES = '"when players die, they wake up in the temple, for 10 % of their gold", "players who die leave a body that others can carry to the priest, who raises them for 200 gold"'


here = Library(__file__, "1.0", "systems for a whole module: what happens when a player dies",
               words=r"\b(?:respawn(?:s|ing)?|death\s+(?:system|rules?|penalty)|raises?\s+the\s+dead|dead\s+players?|when\s+(?:an?\s+|the\s+)?players?\s+dies?|perma-?death)\b",
               parts=[["what happens when players die", r"\b(?:respawn(?:s|ing)?|players?\s+(?:who\s+)?dies?|dead\s+players?)\b", "make_system(the user's words about it)"]],
               needs=("life", "campaigns"),
               tries=[("a small village with a priest. When players die, they wake up at the priest and lose 10 % of their gold", {
                   "the script is there": lambda old, new: "au_death.ncs" in new.files,
                   "a place to wake up": lambda old, new: any(b"AU_WAKE" in data for name, data in new.files.items() if name.endswith(".git"))})])


@here.tool(whole=True, takes=dyingheard.takes, doing="Makes a system for the whole module", looks=lambda given: bool(questing.ASKS.search(given.get("what") or "")))
def make_system(what: str) -> str:
    """What happens in the whole module when a player dies, in the user's words: where they wake up, after how long, what it costs in gold and experience, whether a body stays that others can carry, who raises them. "when players die,
    they wake up in the temple, for 10 % of their gold". Then "and it costs 50 gold more", "how is it now?", "take the death system off"."""
    work, haks = bench.jobs(), tuple(bench.module_haks())
    module = questing.opened(work, haks)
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
    return "\n".join([*told, *(f"NOT DONE, not understood: {one}." for one in lost), *brought(work, module, dying.script_files() | (dying.blueprints() if rule.body else {}))])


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
module_check.CHAINS.append({dying.SCRIPT: dying.NEXT})
