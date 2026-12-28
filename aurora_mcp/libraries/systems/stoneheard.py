"""Travel stones in the middle of a whole wish, and whether a module has them: for demands.WHOLE, demands.CHECKS and shelf.Tool.takes"""
import re

import stones
import stonewords
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of
from pitheard import SENTENCE, WHERE, Files

ONWARD = re.compile(rf"\s*(?:(?:the\s+)?{stonewords.STONE}|(?:a|each|every)\s+(?:journey|trip|stone)|the\s+stones|players?\s+(?:have\s+to\s+|must\s+)?(?:find|travel|know|can\s+travel)|they\s+(?:cost|have\s+to\s+(?:find|touch))|(?:it|one)\s+(?:costs|has\s+to\s+(?:find|touch))|everybody\s+knows)\b", re.I)


def hears(wish, so_far=()):
    """demands.WHOLE"""
    out, at = [], 0
    while hit := stonewords.ABOUT.search(wish, at):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        while (more := SENTENCE.match(wish, end + len(re.match(r"[.!?;]*", wish[end:])[0]))) and ONWARD.match(wish, more.end()):
            end = next((one.start() for one in SENTENCE.finditer(wish, more.end())), len(wish))
        words = wish[hit.start():end].rstrip(" ,.;!\n")
        said = " ".join(words.replace('"', "'").split())
        out.append(Demand(words, "rule", 1, "", hit.start(), how=f'make_system(what="In AREA: {said}")'))
        at = max(hit.end(), end)
    return out


def takes(pieces, where):
    """shelf.Tool.takes: words about a stone among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    return {"what": f"In {where['area']}: {said}" if where.get("area") else said} if those and not WHERE.sub("", said[:those[0].start]).strip() and not stonewords.read(said)[1].lost else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("make_system(") and stonewords.ABOUT.search(demand.how)):
        return None
    there = stones.FILE in files and "AU_STONE_COST" in variables_of(load_gff(files[stones.FILE])[0])
    return (THERE, "") if there else (MISSING, "no stones between which players travel")


__all__ = ["Files", "checks", "hears", "takes"]
