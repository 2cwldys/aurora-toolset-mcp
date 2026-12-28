"""Hunger and thirst in the middle of a whole wish, and whether a module has them: for demands.WHOLE, demands.CHECKS and shelf.Tool.takes. "A hungry wolf" is only a wolf"""
import re

import needs
import needwords
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of
from pitheard import SENTENCE

ONWARD = re.compile(r"\s*(?:food|water|hunger|thirst|bread|who(?:ever)?\s+starves|nobody\s+(?:dies|starves)|they\s+(?:die|starve|(?:have|need)\s+to\s+(?:eat|drink)))\b", re.I)


def hears(wish, so_far=()):
    """demands.WHOLE"""
    out, at = [], 0
    while hit := needwords.ABOUT.search(wish, at):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        while (more := SENTENCE.match(wish, end + len(re.match(r"[.!?;]*", wish[end:])[0]))) and ONWARD.match(wish, more.end()):
            end = next((one.start() for one in SENTENCE.finditer(wish, more.end())), len(wish))
        words = wish[hit.start():end].rstrip(" ,.;!\n")
        said = " ".join(words.replace('"', "'").split())
        out.append(Demand(words, "rule", 1, "", hit.start(), how=f'make_system(what="{said}")'))
        at = max(hit.end(), end)
    return out


def takes(pieces, where):
    """shelf.Tool.takes: words about hunger among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    alone = those and not re.sub(r"(?:\b(?:with|and|has|where|there\s+is|an?|the)\b\s*)+$", "", said[:those[0].start], flags=re.I).strip()
    return {"what": said} if alone and not needwords.read(said)[1] else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("make_system(") and needwords.ABOUT.search(demand.how)):
        return None
    there = needs.FILE in files and "AU_NEEDS_FOOD" in variables_of(load_gff(files[needs.FILE])[0])
    return (THERE, "") if there else (MISSING, "players don't get hungry or thirsty")
