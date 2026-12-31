"""Undead that rise again, in a sentence for make_system and in the middle of a whole wish, and whether a module has them: for shared.SYSTEMS, demands.WHOLE, demands.CHECKS and shelf.LOOSE. "A zombie rises when they enter" is an ambush, and
no matter of this"""
import re

import questing
import restless
import risewords
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of
from pitheard import SENTENCE, WHERE, Files
from shared import brought

ONWARD = re.compile(rf"\s*(?:(?:the\s+)?(?:{risewords.WHO})\b|only\s+(?:a\s+)?(?:{risewords.HOLY}|{risewords.FIRE}|{risewords.STAKE})|(?:an?\s+)?{risewords.STAKE}|{risewords.HOLY}\s+(?:and|or|ends?|kills?|stops?)|{risewords.FIRE}\s+(?:and|or|ends?|kills?|stops?|does)"
                    r"|(?:who(?:ever)?|those)\s+(?:is|are|was|were)\s+(?:burn|stake|hurt|kill)|each\s+(?:of\s+them\s+)?rises?|they\s+(?:rise|lie|stay|come\s+back|get\s+up|can\s+only\s+be))", re.I)
EXAMPLE = "undead rise again after ten seconds, unless holy damage or a stake ends them"


def about(module, what):
    """Whether these words mean undead that rise. Where they do already, "fire ends them, too" is enough"""
    if re.search(r"\bplayers?\b", what, re.I) and not risewords.ABOUT.search(what):
        return False
    if risewords.ABOUT.search(what) or risewords.AWAY.search(what):
        return True
    return restless.rule_of(module) is not None and bool(risewords.MORE.search(what))


def make(work, haks, module, what):
    """make_system, for undead that rise again"""
    old, areas = restless.rule_of(module), {title: code for code, title in module.titles.items()}
    if questing.ASKS.search(what):
        return "\n".join(restless.told(module)) if old else f'Whoever of the undead falls stays dead, as everybody. make_system("{EXAMPLE}") changes that.'
    rule, order = risewords.read(what, old, areas)
    if risewords.AWAY.search(what) and not order.without and not order.stands and rule.but == (old.but if old else ""):
        if not old:
            raise ValueError(f"No undead rise again here. {restless.STANDS}")
        restless.off(module)
        return "\n".join(["Whoever of the undead falls stays dead again. The Wooden Stake stays in the palette and in the shops: it does nothing now.", *brought(work, module, {})])
    if old is None and risewords.AWAY.search(what) and not risewords.ABOUT.search(what):
        raise ValueError(f"No undead rise again here. {restless.STANDS}")
    only, never = restless.places(module)
    if order.every:
        only, never = set(), set()
    named, without = {areas[title] for title in order.stands}, {areas[title] for title in order.without}
    if named:
        only = (only | named if re.search(r"\b(?:also|too|as\s+well)\b", what, re.I) else named) if not (named <= never and not only) else only
        never = never - named
    only, never = only - without, never | without if not only else never
    if old == rule and (only, never) == restless.places(module) and order.lost:
        raise ValueError(f"This says nothing about undead that can be made: {'; '.join(order.lost)}. What can be said: \"{EXAMPLE}\", \"vampires rise in their coffins\", \"three times at most\", \"skeletons stay dead\". {restless.STANDS}")
    restless.laid(module, rule, only, never)
    lines = restless.told(module)
    return "\n".join([*lines, *(f"NOT DONE, not understood: {one}." for one in order.lost), *brought(work, module, restless.script_files() | restless.blueprints())])


# ---- in a whole wish -------------------------------------------------------------------------------------------------------------
def hears(wish, so_far=()):
    """demands.WHOLE"""
    out, at = [], 0
    while hit := risewords.ABOUT.search(wish, at):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        while (more := SENTENCE.match(wish, end + len(re.match(r"[.!?;]*", wish[end:])[0]))) and ONWARD.match(wish, more.end()):
            end = next((one.start() for one in SENTENCE.finditer(wish, more.end())), len(wish))
        words = wish[hit.start():end].rstrip(" ,.;!\n")
        said = " ".join(words.replace('"', "'").split())
        out.append(Demand(words, "rule", 1, "", hit.start(), how=f'make_system(what="{said}")'))
        at = max(hit.end(), end)
    return out


def takes(pieces, where):
    """shelf.Tool.takes: words about it among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    return {"what": said} if those and not WHERE.sub("", said[:those[0].start]).strip() and not risewords.read(said)[1].lost else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("make_system(") and risewords.ABOUT.search(demand.how)):
        return None
    there = restless.FILE in files and "AU_RISE_AFTER" in variables_of(load_gff(files[restless.FILE])[0])
    return (THERE, "") if there else (MISSING, "undead that fall stay dead")


def loose(files):
    """shelf.LOOSE"""
    return [what for _, what in restless.looked_over(Files(files))] if b"AU_RISE_AFTER" in files.get(restless.FILE, b"") else []
