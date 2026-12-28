"""A bank for players in the middle of a whole wish, and whether a module has it: for demands.WHOLE, demands.CHECKS and shelf.Tool.takes. "A bank with a vault" is only a building, so the words have to say that players leave gold there,
that it earns something, or that they can borrow"""
import re

import banks
import bankwords
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of
from pitheard import SENTENCE, WHERE, Files

ONWARD = re.compile(rf"\s*(?:(?:the\s+)?{bankwords.BANK}|loans?|interest|it\s+(?:pays|keeps|lends|earns)|gold\s+(?:there|in)|players?\s+(?:can\s+)?(?:borrow|leave|owe)|nobody\s+can\s+borrow|what\s+(?:lies|they\s+owe)|[A-Z][\w']+\s+is\s+the\s+{bankwords.BANKER})\b", re.I)


def hears(wish, so_far=()):
    """demands.WHOLE"""
    out, at = [], 0
    while hit := bankwords.ABOUT.search(wish, at):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        at = hit.end()
        while (more := SENTENCE.match(wish, end + len(re.match(r"[.!?;]*", wish[end:])[0]))) and ONWARD.match(wish, more.end()):
            end = next((one.start() for one in SENTENCE.finditer(wish, more.end())), len(wish))
        if not bankwords.SURE.search(wish[hit.start():end]):
            continue
        words = wish[hit.start():end].rstrip(" ,.;!\n")
        said = " ".join(words.replace('"', "'").split())
        out.append(Demand(words, "rule", 1, "", hit.start(), how=f'make_system(what="In AREA: {said}")'))
        at = max(at, end)
    return out


def takes(pieces, where):
    """shelf.Tool.takes: words about a bank among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    return {"what": f"In {where['area']}: {said}" if where.get("area") else said} if those and not WHERE.sub("", said[:those[0].start]).strip() and not bankwords.read(said)[1].lost else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("make_system(") and bankwords.ABOUT.search(demand.how)):
        return None
    there = banks.FILE in files and "AU_BANK_DAYS" in variables_of(load_gff(files[banks.FILE])[0])
    return (THERE, "") if there else (MISSING, "no bank in which players leave their gold")


__all__ = ["Files", "checks", "hears", "takes"]
