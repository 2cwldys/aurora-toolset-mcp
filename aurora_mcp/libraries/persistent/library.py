"""Tools for persistent worlds that a module brings along itself: homes for rent, shops of players, chests that keep what is in them. ownparts.py reads from the scripts of the module what each of its blueprints is good for,
readyparts.py knows what such things are, partwords.py reads the sentence, partsetup.py sets them up, and partcheck.py finds what is set up wrong. A library that knows one such world better adds to readyparts.KITS"""
import re

import partcheck
import partsetup
import partwords
import questing
import shelf
import tilesense
from shelf import Library, bench

here = Library(__file__, "1.0", "ready parts of a persistent world: homes for rent, shops of players, storage, ore: found in the module's own scripts, set up from a sentence, and looked over",
               words=r"\b(?:persistent\s+worlds?|PWs?|(?:home|house|room|quarter|apartment|shop|stall)s?\s+(?:for\s+rent|that\s+players?\s+(?:can\s+)?rent)|(?:storage|persistent)\s+chests?|ready\s+parts?)\b",
               parts=[["homes, shops and storage for players", r"\b(?:for\s+rent|players?\s+(?:can\s+)?rent|(?:storage|persistent)\s+chests?|ready\s+parts?)\b", "use_ready_part(the user's words about it), if the module has such parts"]],
               needs=("campaigns", "doors", "gamescripts", "shops"))
READY = re.compile(r"^\s*(?:please\s+)?(?:make|get|set\s+up|prepare)\s+(?:the\s+)?(?:area\s+)?(?P<area>.+?)\s+(?:ready|up)\b|^\s*(?:please\s+)?prepare\s+(?:the\s+)?(?:area\s+)?(?P<other>.+?)\s*$", re.I)
LOOK = re.compile(r"\b(?:look\s+(?:it\s+|them\s+|everything\s+)?over|look\s+over|check|what(?:'s|\s+is)\s+(?:wrong|missing|open)|is\s+(?:everything|anything|all)\b.*\b(?:right|wrong|set))\b", re.I)


def asks(given):
    what = given.get("what") or ""
    return bool(LOOK.search(what) or questing.ASKS.search(what))


@here.tool(whole=True, doing="Sets up a ready part", looks=asks)
def use_ready_part(what: str, area: str = "") -> str:
    """Parts of a persistent world that the open module brings along with its own scripts, such as Gigaschatten's: homes for rent, players' shops, storage chests, ore. "what does this module have?", "the door of the mill becomes a
    home for rent, 500 gold, 7 days", "an ore vein beside the pond that gives iron ore, 40 %", "make the area Old Crypt ready", "look over what is set up"."""
    work, haks = bench.jobs(), tuple(bench.module_haks())
    module = partsetup.opened(questing.opened(work, haks))
    if LOOK.search(what):
        found = [one for one in partcheck.looked_over(module) if not area or one[1] in ("", partsetup.area_called(module, area))]
        return "\n".join(f"{('Maybe', 'Maybe', 'Question', 'WRONG')[weight]}: {said}." for weight, _, said in found) or "Everything that is set up leads somewhere, gives something and has a number of its own. Whether it works in the game only a visit there shows."
    if questing.ASKS.search(what):
        return "\n".join(partsetup.told(module, what))
    if (hit := READY.search(what)) and (code := partsetup.area_called(module, hit["area"] or hit["other"])):
        lines = partsetup.area_ready(module, code)
    else:
        names = {one.name for part in partsetup.ready(module.files).parts.values() for one in part.settings}
        lines = partsetup.laid(module, partwords.read(what, partsetup.area_names(module), tuple(names)), area)
    module.plan.drv.check.kept |= module.done()
    return "\n".join([*lines, *work.brought(module.plan, "")])


def remarks(files, haks, area, wish):
    """tilesense.REMARKS: what is set up wrong in this area"""
    return [(weight, what) for weight, where, what in partcheck.looked_over(partcheck.of_files(files, haks)) if where == area]


def loose(files):
    """shelf.LOOSE: what is set up wrong in the module"""
    return [what for weight, _, what in partcheck.looked_over(partcheck.of_files(files)) if weight == partcheck.MUST]


tilesense.REMARKS.append(remarks)
shelf.LOOSE.append(loose)
