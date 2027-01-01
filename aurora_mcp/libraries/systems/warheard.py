"""A war of two sides over territories in the middle of a whole wish, and whether a module has it: for demands.WHOLE, demands.CHECKS and shelf.Tool.takes. "A village after the war between two kingdoms" is only a story, so the words have to
say that players or two sides fight over places that belong to them then"""
import re

import siegewords
import wars
import warwords
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of
from pitheard import SENTENCE, Files

STORY = re.compile(r"\b(?:after|before|since|during|lost|died|fell|old|ancient|past|last|long|veterans?|ruined|destroyed|story|history|legend|tells?|remembers?)\b", re.I)
SAYS = re.compile(rf"\b(?:(?:territor(?:y|ial)|faction|clan|guild|realm|turf)\s+wars?|(?:war|fight|battle)\b[^.;]*\bover\b|players?\b[^.;]*\b(?:sides?|{warwords.LAND})|(?:two|both)\s+(?:sides|teams|factions|armies))\b", re.I)
ONWARD = re.compile(rf"\s*(?:(?:either|both|each)\s+sides?|(?:an?|the)\s+(?:{warwords.TRUCE}|{warwords.CHEST})|the\s+(?:sides?|herald|winners?|flags?|war|side\s+that)|{warwords.LAND}|who(?:ever)?\s+(?:takes|holds|wins)|taking|each\s+(?:side|territory)|an?\s+(?:territory|flag|herald)|[A-Z][\w']+(?:\s+[\w']+){{0,2}}\s+is\s+the\s+{warwords.HERALD}|{siegewords.ONWARD})\b", re.I)


def hears(wish, so_far=()):
    """demands.WHOLE"""
    out, at = [], 0
    while hit := warwords.ABOUT.search(wish, at):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        begin = max((one.end() for one in SENTENCE.finditer(wish, 0, hit.start() + 1)), default=0)
        at = hit.end()
        if not SAYS.search(wish[hit.start():end]) or not (warwords.SURE.search(wish[hit.start():end]) or siegewords.SURE.search(wish[hit.start():end])) or STORY.search(wish[begin:end]):
            continue
        while (more := SENTENCE.match(wish, end + len(re.match(r"[.!?;]*", wish[end:])[0]))) and ONWARD.match(wish, more.end()):
            end = next((one.start() for one in SENTENCE.finditer(wish, more.end())), len(wish))
        begin = next((one.start() for one in warwords.BEFORE.finditer(wish, begin, end) if one.start() <= hit.start() < one.end()), hit.start())  # with the names of the two before it, or a lion and a wolf came into the fort
        words = wish[begin:end].rstrip(" ,.;!\n")
        said = " ".join(words.replace('"', "'").split())
        out.append(Demand(words, "rule", 1, "", begin, how=f'make_system(what="{said}")'))
        at = max(at, end)
    return out


def takes(pieces, where):
    """shelf.Tool.takes: words about a war among those for a new place, which is a territory of it then"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    alone = those and not re.sub(r"(?:\b(?:with|and|has|where|there\s+is|a|an|the|two\s+sides)\b\s*)+$", "", said[:those[0].start], flags=re.I).strip()
    return {"what": f"In {where['area']}: {said}" if where.get("area") else said} if alone and not warwords.read(said)[1].lost else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("make_system(") and warwords.ABOUT.search(demand.how)):
        return None
    there = wars.FILE in files and "AU_WAR_LANDS" in variables_of(load_gff(files[wars.FILE])[0])
    return (THERE, "") if there else (MISSING, "no war of two sides over territories")


__all__ = ["Files", "checks", "hears", "takes"]
