"""Ships that sail in the middle of a whole wish, and whether a module has them: for demands.WHOLE, demands.CHECKS and what make_system takes of a wish. "A captain who once sailed to the north" is only a story, and "a ship in the
harbor" a thing, so the words have to say that players or passengers travel, or that they can have a ship"""
import re

import seaports
import seawords
from demands import MISSING, THERE, WRONG, Demand
from module_check import load_gff, variables_of
from pitheard import SENTENCE, WHERE, Files

SURE = re.compile(r"\b(?:players?|passengers?|travell?ers|adventurers|you|people|everybody|ferry(?!\s+(?:landing|house|station|docks?|piers?|bells?|signs?|stage)\b)|ferries|ferrym[ae]n\b[^.,;:!?\n]*\b(?:takes?|brings?|carr(?:y|ies)|rows?|ferr(?:y|ies)|sails?|across)|for\s+\d[\d,. ]*\s*gold|(?:port|city|town|harbou?r)\s+to\s+(?:port|city|town|harbou?r)|ships?\s+(?:is|are)\s+for\s+sale)\b", re.I)
WAITS_FOR = re.compile(r"\b(?:waits?|waiting|looks?|calls?)\s+for\s+(?:the\s+|his\s+|some\s+|more\s+)?(?:passengers|travell?ers|players?|people|customers)\b", re.I)  # "the ferryman waits for travelers": he stands there, and nobody has said where he would take them
STORY = re.compile(r"\b(?:once|used\s+to|long\s+ago|years\s+ago|tells?|stor(?:y|ies)|legends?|dreams?|remembers?|sank|sunk|drowned|wrecks?|wrecked)\b", re.I)
ONWARD = re.compile(rf"\s*(?:(?:sometimes|now\s+and\s+then)\s+)?(?:(?:the|a|an|each|every|one)\s+)?(?:{seawords.VOYAGE}|passengers?|pirates?|storms?|players?\s+(?:(?:can|may)\s+)?(?:{seawords.BUYS}|board|sail|travel)|(?:the|their)\s+ships?|it\s+(?:costs|takes|sails)|there\s+are\s+(?:pirates|storms))\b", re.I)
APART = re.compile(r"(?:[,;:]\s*(?:(?:and|but|where|with)\s+)?|\s(?:and|with|where|but)\s+)", re.I)
IN_FRONT = re.compile(r"\s*(?:in|at|from|between)\s+[^,]{1,60},\s*", re.I)


def hears(wish, so_far=()):
    """demands.WHOLE"""
    out, at = [], 0
    while hit := seawords.ABOUT.search(wish, at):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        first = max((one.end() for one in SENTENCE.finditer(wish, at, hit.start() + 1)), default=at)
        at = hit.end()
        if not SURE.search(WAITS_FOR.sub(" ", wish[first:end])) or STORY.search(wish[first:end]):
            continue
        ahead = [*APART.finditer(wish, first, hit.start() + 1)]
        begin = ahead[-1].end() if ahead and not IN_FRONT.fullmatch(wish[first:ahead[-1].end()]) else first
        while (more := SENTENCE.match(wish, end + len(re.match(r"[.!?;]*", wish[end:])[0]))) and ONWARD.match(wish, more.end()):
            end = next((one.start() for one in SENTENCE.finditer(wish, more.end())), len(wish))
        begin += len(re.match(r"\s*", wish[begin:])[0])
        for tail in re.finditer(r",\s+(?:and|but)\s+(?=(?:an?|the|two|three|some)\s)", wish[begin:end], re.I):  # "a ferry to the Isle, and a cook"
            if not re.search(rf"{seawords.MORE.pattern}|{seawords.MET}|{seawords.STORM}|{SURE.pattern}", wish[begin + tail.end():end], re.I):
                end = begin + tail.start()
                break
        words = wish[begin:end].rstrip(" ,.;!\n")
        said = " ".join(words.replace('"', "'").split())
        out.append(Demand(words, "rule", 1, "", begin, how=f'make_system(what="{said}")'))
        at = max(at, end)
    return out


def takes(pieces, where):
    """Words about ships among those for a new place, which is a port of theirs then"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    return {"what": f"In {where['area']}: {said}" if where.get("area") else said} if those and not WHERE.sub("", said[:those[0].start]).strip() and not seawords.read(said)[1].lost else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("make_system(") and seawords.ABOUT.search(demand.how)):
        return None
    if seaports.FILE not in files or "AU_SAIL_TIME" not in variables_of(load_gff(files[seaports.FILE])[0]):
        return MISSING, "no ships that sail from port to port"
    return (THERE, "") if len({area for area, _ in seaports.marks(Files(files), seaports.PORT)}) > 1 else (WRONG, "ships sail, but only one port is there, or none")
