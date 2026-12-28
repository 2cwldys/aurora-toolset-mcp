"""A pit in which players fight each other in the middle of a whole wish, and whether a module has it: for demands.WHOLE, demands.CHECKS and shelf.Tool.takes. "An orc camp with a fighting pit" is only a place, so the words have to
say that players fight there, or that there is a stake or a bet"""
import re

import pits
import pitwords
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of

SENTENCE = re.compile(r"(?<=[.!?;\n])\s+")
WHERE = re.compile(r"(?:\b(?:with|and|has|where|in\s+it|beside\s+it|there\s+is)\s+)?(?:\b(?:an?|the|one)\s+)?$", re.I)
ONWARD = re.compile(rf"\s*(?:the\s+(?:stake|audience|crowd|winner|pit|fight|others)|who\s+(?:dies|wins)|each\s+(?:pays|puts|fighter)|{pitwords.KIND}|bets?|others\s+can|a\s+(?:fight|bet)|it\s+(?:begins|starts|costs)|[A-Z][\w']+\s+(?:runs|is\s+the\s+{pitwords.MASTER}))\b", re.I)


class Files:
    """The files of a module, only to be read, with what pits.py asks of questing.Module"""
    def __init__(self, files):
        self.files, self.open = files, {}
        self.titles = {name[:-4]: name[:-4] for name in files if name.endswith(".git") and f"{name[:-4]}.are" in files}

    def root(self, name):
        if name not in self.open:
            self.open[name] = load_gff(self.files[name])[0]
        return self.open[name]

    def git(self, area, changes=False):
        return self.root(f"{area}.git")

    def those(self, area):
        return self.git(area).get("Creature List") or ()


def upto(text):
    """How far the words about it reach: up to the last part that says something about it"""
    ends = [hit.start() for hit in pitwords.PART.finditer(text)] + [len(text)]
    begins = [0] + [hit.end() for hit in pitwords.PART.finditer(text)]
    return max((end for begin, end in zip(begins, ends, strict=True) if (part := text[begin:end]).strip(" ,.;") and pitwords.SURE.search(part) and not pitwords.read(part)[1].lost or pitwords.RUNS.search(part)), default=0)


def hears(wish, so_far=()):
    """demands.WHOLE"""
    out, at = [], 0
    while hit := pitwords.ABOUT.search(wish, at):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        at = hit.end()
        if not pitwords.SURE.search(wish[hit.start():end]):
            continue
        end = max(hit.end(), hit.start() + upto(wish[hit.start():end]))
        while (more := SENTENCE.match(wish, end + len(re.match(r"[.!?;]*", wish[end:])[0]))) and ONWARD.match(wish, more.end()):
            its = next((one.start() for one in SENTENCE.finditer(wish, more.end())), len(wish))
            if not (long := upto(wish[more.end():its])):
                break
            end = more.end() + long
        words = wish[hit.start():end].rstrip(" ,.;!\n")
        said = " ".join(words.replace('"', "'").split())
        out.append(Demand(words, "rule", 1, "", hit.start(), how=f'make_system(what="In AREA: {said}")'))
        at = max(at, end)
    return out


def takes(pieces, where):
    """shelf.Tool.takes: words about a pit among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    return {"what": f"In {where['area']}: {said}" if where.get("area") else said} if those and not WHERE.sub("", said[:those[0].start]).strip() and not pitwords.read(said)[1].lost else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("make_system(") and pitwords.ABOUT.search(demand.how)):
        return None
    there = any(int(variables_of(one).get("AU_PIT", 0)) for name, data in files.items() if name.endswith(".git") and b"AU_PIT" in data for one in load_gff(data)[0].get("Creature List") or ())
    return (THERE, "") if there else (MISSING, "no pit in which players fight each other")


__all__ = ["Files", "checks", "hears", "pits", "takes"]
