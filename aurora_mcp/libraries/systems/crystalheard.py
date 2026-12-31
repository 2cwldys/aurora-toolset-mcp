"""Crystals that remember a spot and lead back to it, in a sentence for make_system and in the middle of a whole wish, and whether a module has them: for shared.SYSTEMS, demands.WHOLE, demands.CHECKS and shelf.LOOSE"""
import re

import crystals
import crystalwords
import questing
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of
from pitheard import SENTENCE, WHERE, Files
from shared import brought

ONWARD = re.compile(rf"\s*(?:(?:it|they|each|each\s+(?:one|of\s+them)|the\s+{crystalwords.THING}|the\s+way\s+back|each\s+(?:journey|way\s+back|return))\s+(?:breaks?|shatters?|costs?|leads?|takes?|brings?|works?|do(?:es)?|never|can\s+be\s+used|is\s+used\s+up)\b|(?:their\s+)?{crystalwords.WHOM}\s+(?:who|that|come|go|travel|can)\b"
                    r"|nobody\s+(?:can\s+)?(?:gets?|marks?|leaves?|comes?)\b)", re.I)
EXAMPLE = "a crystal of return that remembers a spot and leads players back to it"


def about(module, what):
    """Whether these words mean such a crystal. Where the rule is already, "the crystals break after three journeys" is enough"""
    return bool(crystalwords.ABOUT.search(what) or crystalwords.AWAY.search(what)) or crystals.rule_of(module) is not None and bool(crystalwords.MORE.search(what))


def make(work, haks, module, what):
    """make_system, for crystals that lead back"""
    old, areas = crystals.rule_of(module), {title: code for code, title in module.titles.items()}
    if questing.ASKS.search(what):
        return "\n".join(crystals.told(module)) if old else f'No crystal leads back to a spot yet. make_system("{EXAMPLE}") makes one.'
    if crystalwords.AWAY.search(what):
        if not old:
            raise ValueError(f"No crystal leads back to a spot here. {crystals.STANDS}")
        crystals.off(module)
        return "\n".join(["The crystals lead nowhere any more. They stay in the palette, in the shops and in the bags of players: they do nothing now.", *brought(work, module, {})])
    rule, order = crystalwords.read(what, old, areas)
    dark = crystals.silent(module)
    now = (dark | {areas[title] for title in order.without}) - {areas[title] for title in order.again}
    if old == rule and now == dark and order.lost:
        raise ValueError(f"This says nothing about the crystals that can be made: {'; '.join(order.lost)}. What can be said: \"it breaks after three journeys\", \"each journey costs 50 gold\", \"only once every 10 minutes\", \"friends come along\", \"not in AREA\". {crystals.STANDS}")
    crystals.laid(module, rule, now)
    return "\n".join([*crystals.told(module), *(f"NOT DONE, not understood: {one}." for one in order.lost), *brought(work, module, crystals.script_files() | crystals.blueprints())])


# ---- in a whole wish -------------------------------------------------------------------------------------------------------------
def hears(wish, so_far=()):
    """demands.WHOLE. "Tom sells crystals of return" also needs the rule, but the words stay with the shop"""
    out, at = [], 0
    while hit := crystalwords.ABOUT.search(wish, at):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        at = max(hit.end(), hit.start() + 1)
        if SELLS.search(wish[:hit.start()]) and not re.search(r"\b(?:that|which|breaks?|costs?|leads?|remembers?)\b", wish[hit.start():end], re.I):
            continue
        while (more := SENTENCE.match(wish, end + len(re.match(r"[.!?;]*", wish[end:])[0]))) and ONWARD.match(wish, more.end()):
            end = next((one.start() for one in SENTENCE.finditer(wish, more.end())), len(wish))
        words = wish[hit.start():end].rstrip(" ,.;!\n")
        said = " ".join(words.replace('"', "'").split())
        out.append(Demand(words, "rule", 1, "", hit.start(), how=f'make_system(what="{said}")'))
        at = max(at, end)
    return out


SELLS = re.compile(r"\b(?:sells?|selling|buys?|offers?|has)\b[^.;]*$", re.I)


def takes(pieces, where):
    """shelf.Tool.takes: words about it among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    return {"what": said} if those and not WHERE.sub("", said[:those[0].start]).strip() and not crystalwords.read(said)[1].lost else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("make_system(") and crystalwords.ABOUT.search(demand.how)):
        return None
    there = crystals.FILE in files and "AU_MARK_WAIT" in variables_of(load_gff(files[crystals.FILE])[0])
    return (THERE, "") if there else (MISSING, "no crystal remembers a spot")


def loose(files):
    """shelf.LOOSE"""
    return [what for _, what in crystals.looked_over(Files(files))] if b"AU_MARK_WAIT" in files.get(crystals.FILE, b"") else []
