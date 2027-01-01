"""A settlement that players run in the middle of a whole wish, and whether a module has it: for demands.WHOLE, demands.CHECKS and shelf.Tool.takes. "A goblin settlement in the hills" is only a place, so the words have to say that players
run it, or that it is where they start, or that it has citizens, votes, taxes or store fronts"""
import re

import buildwords
import foundwords
import townwords
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of

SENTENCE = re.compile(r"(?<=[.!?;\n])\s+")
OURS = r"(?:citizens?|citizenship|taxes|tax|treasury|elections?|votes?|voting|store\s*fronts?|clerk|council|mayor|run|govern\w*|banish\w*)"
START = re.compile(rf"\b(?:(?:an?|the|one|our|with)\s+)?(?:(?:starting|starter|first|own|new)\s+)?(?:persistent\s+)?{townwords.TOWN}\b|\b{townwords.RUN}\b", re.I)
WHERE = re.compile(r"^\s*In\s+(?P<area>[^:\n]{1,60}):\s*")
ABOUT = re.compile(rf"\b(?:{townwords.TOWN}|{townwords.RUN}|settlements?|citizens?(?:hip)?|tax(?:es)?|treasury|elections?|votes?|voting|mayor|council(?:l?ors?)?|banish\w*|clerk|store\s*fronts?|market\s+for\s+goods|goods\s+market"
                   r"|(?:after|over)\s+an?\s+(?:server\s+)?restart)\b", re.I)
NAMED = re.compile(r"(?:\b(?i:the\s+(?:village|town|city)(?:\s+of)?)\s+)?\b(?P<name>[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)*)\s+(?:is|becomes|shall\s+be(?:come)?|should\s+be(?:come)?|will\s+be(?:come)?)\s+$")
SURE = re.compile(rf"\b(?:starting|starter|by\s+(?:the\s+|its\s+)?players|player[- ](?:run|governed)|self[- ]governing|that\s+(?:the\s+)?players?\s+(?:can\s+)?(?:run|rule|govern|lead))\b|\b(?:persistent\s+world|{OURS})\b", re.I)
SCENERY = re.compile(r"\b(?:goblin|orc|orcish|kobold|gnoll|troll|abandoned|ruined|burned|burnt|deserted|elven|dwarven|old|small|tiny)\s+settlement\b", re.I)
TAIL = re.compile(r"(?:[\s,;:]|\b(?:and|but|with|also)\b)+$", re.I)
ONWARD = re.compile(rf"\s*(?:it|its|the\s+(?:town|settlement|citizens?|leaders?|mayor|tax(?:es)?|treasury|vote|council)|citizens?|taxes|a\s+vote|they\s+vote|nobody\s+can\s+be\s+banished|store\s*fronts?)\b", re.I)


def read(words):
    """What it says about the settlement. The same call makes plots on which players build, so those words aren't lost"""
    return townwords.read(buildwords.parted(words)[0])


def hears(wish, so_far=()):
    """demands.WHOLE"""
    out, at = [], 0
    while hit := START.search(wish, at):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        at = hit.end()
        scenery = SCENERY.search(wish[max(0, hit.start() - 12):hit.end()])
        if not SURE.search(hit[0] if scenery else f"{hit[0]} {wish[hit.end():end]} {'persistent world' if re.search('persistent world', wish, re.I) else ''}") or scenery and not re.search(rf"\b{OURS}\b", wish[hit.end():end], re.I):
            continue
        words = wish[hit.start():hit.end()]
        more = wish[hit.end():end]
        its = re.match(r"\s*(?:,?\s*(?:with|where|led\s+by|called|named|:)\s*).+", more, re.I | re.S)
        if its:
            order = read(f"a settlement {more}")
            parts = [one for one in townwords.PART.split(more) if one]
            while parts and order.lost:  # up to the last part that is about it: "a settlement with taxes, and a dragon in a cave"
                more = TAIL.sub("", more[:more.rfind(parts.pop())])
                order = read(f"a settlement {more}")
            words = wish[hit.start():hit.end() + len(more)]
        first, name = hit.start(), ""
        if its := NAMED.search(wish[:first]):
            first, name = its.start(), its["name"]
        stop = hit.start() + len(words.rstrip(" ,.;"))
        while (nxt := SENTENCE.match(wish, stop + len(re.match(r"[.!?;]*", wish[stop:])[0]))) and ONWARD.match(wish, nxt.end()):
            its = next((one.start() for one in SENTENCE.finditer(wish, nxt.end())), len(wish))
            if read(wish[nxt.end():its]).lost:
                break
            stop = its
        words = wish[first:stop].rstrip(" ,.;!\n")
        said = " ".join(re.sub(r"^(?:with\s+)", "", words, flags=re.I).replace('"', "'").split())
        keeps = ". It is persistent" if re.search(r"\bpersistent\b", wish, re.I) and not re.search(r"\bpersistent\b", said, re.I) else ""
        out.append(Demand(words, "rule", 1, "", first, how=f'use_ready_part(what="{"" if name else "In AREA: "}{said}{keeps}")'))
        at = max(at, stop)
    return out


def takes(pieces, where):
    """shelf.Tool.takes: words about a settlement among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    return {"what": f"In {where['area']}: {said}" if where.get("area") else said} if those and not those[0].start and not read(said).lost else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("use_ready_part(") and demand.kind == "rule") or foundwords.FOUNDS.search(demand.words) and not townwords.founded(demand.words)[0]:
        return None
    there = "module.ifo" in files and variables_of(load_gff(files["module.ifo"])[0]).get("AU_TOWNS")
    return (THERE, "") if there else (MISSING, "no settlement that players run")
