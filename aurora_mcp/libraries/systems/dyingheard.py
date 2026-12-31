"""What happens when a player dies, in the middle of a whole wish, and whether a module has it: for demands.WHOLE, demands.CHECKS and shelf.Tool.takes. Of "a temple with a priest. When players die, they wake up at the altar and lose
10 % of their gold" the first sentence is a place, and in the second nobody is to be made who wakes up there. What the words mean deathwords.py reads, here as in make_system"""
import re

import deathwords
import dying
from demands import MISSING, THERE, Demand
from module_check import load_gff

SENTENCE = re.compile(r"(?<=[.!?;\n])\s+")
JOINT = re.compile(r"[,.;:!?\n]\s*|\b(?:and|but|with|where|while|so that)\s+", re.I)
GOES_ON = re.compile(r"\s*(?:and\s+|but\s+|then\s+)?(?:they|their|it|that|this|nobody|no\s*one|others|friends?|an?\s+(?:friend|body|companion)|somebody|someone|raising|dying|death|players?|dead|(?:the|any|every|only)\s+[\w' -]{2,40}?\s+(?:can\s+)?rais)", re.I)
THERE_IT_IS = re.compile(rf"\b{deathwords.WAKES}\s+(?:t?here)\b", re.I)
OF_SOMEBODY = re.compile(r"\b(?:who|that|which)\s+(?:can\s+|could\s+|also\s+)*$", re.I)  # "a priest who raises the dead": it belongs to him, and the priest has to be made first


def understood(words):
    return bool(words.strip(" ,.;")) and not deathwords.read(words, deathwords.Rule(raiser="the priest"))[1]  # "who raises them for 200 gold" alone doesn't say who


def upto(text):
    """How far the words about dying reach in a sentence: up to the last part of it that says something about that"""
    ends = [hit.start() for hit in re.finditer(deathwords.PART, text, re.I)] + [len(text)]
    begins = [0] + [hit.end() for hit in re.finditer(deathwords.PART, text, re.I)]
    return max((end for begin, end in zip(begins, ends) if understood(text[begin:end])), default=0)


def hears(wish, so_far=()):
    """demands.WHOLE"""
    out, at = [], 0
    while hit := deathwords.IS_ABOUT.search(wish, at):
        start = hit.start()
        clause = max((one.end() for one in JOINT.finditer(wish, at, start)), default=at)
        if OF_SOMEBODY.search(wish[clause:start]):
            at = hit.end()
            continue
        if understood(wish[clause:start]):  # "their body stays there when players die"
            start = clause
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        end = max(hit.end(), start + upto(wish[start:end]))
        while (more := SENTENCE.match(wish, end + len(re.match(r"[.!?;]*", wish[end:])[0]))) and GOES_ON.match(wish, more.end()):  # "A friend can carry it to the priest."
            its = next((one.start() for one in SENTENCE.finditer(wish, more.end())), len(wish))
            if not (long := upto(wish[more.end():its])):
                break
            end = more.end() + long
        words = wish[start:end].rstrip(" ,.;!\n")
        said = " ".join(words.replace('"', "'").split())
        out.append(Demand(words, "rule", 1, "", start, how=f'make_system(what="{said}")'))
        at = end
    return out


def takes(pieces, where):
    """shelf.Tool.takes: words about dying among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    if not those or those[0].start or re.match(deathwords.RAISES, said, re.I):  # what a priest can do, said about him: whose words these are is lost by now, and a rule needs to know who it is
        return None
    where_else = where.get("area") and not deathwords.read(said)[0].where and re.search(deathwords.WAKES, said, re.I)
    if where_else and (THERE_IT_IS.search(said) or re.search(r"\bwhere\s+$", getattr(where, "before", ""), re.I)):  # "a chapel where players wake up when they die": in the chapel, which is made just now
        said += f". They wake up in {where['area']}"
    return {"what": said}


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("make_system(") and deathwords.IS_ABOUT.search(demand.how)):
        return None  # a bank, a pit or a war: each has a check of its own, and what one of them finds would count for all
    there = dying.FILE in files and str(load_gff(files[dying.FILE])[0].get(dying.BUTTON) or "").lower() == dying.SCRIPT
    return (THERE, "") if there else (MISSING, "when a player dies, all is still as the game has it")
