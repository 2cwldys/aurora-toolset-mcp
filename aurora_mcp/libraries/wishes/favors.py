"""What somebody asks of the player without the word quest: "begs the player to bring her back", "pays 150 gold to whoever finds the thief", "needs three herbs from the forest", "gives him free when the player brings her
the staff". It is a quest all the same: tasks.py hears it, telling.py writes the talk for it, and here stands what the task is and what one gets for it, in the mouth of who asks"""
import re
from typing import NamedTuple

GERUNDS = {"bringing": "bring", "driving": "drive", "making": "make", "taking": "take", "rescuing": "rescue", "saving": "save", "chasing": "chase", "solving": "solve", "giving": "give", "removing": "remove", "leaving": "leave", "getting": "get", "stopping": "stop", "digging": "dig"}
TELLS = r"[^.;!?\n]"
PLAYER = r"(?:the\s+(?:players?|party|adventurers?|heroes|hero|visitors?)|whoever|anybody|anyone|somebody|someone|everybody|everyone)"
END = rf"(?=\s*(?:[.;!?\n]|$|,?\s+(?:and|but)\s+(?:gives?|pays?|offers?|promises|he|she|they|it|his|her|their|the|will|can|tells?|says?|warns?)\b|,\s+(?:and|but|or|which|who|for|because|so)\b))"
FAVORS = (
    re.compile(rf"\b(?:asks?|begs?|implores?|orders?|wants?|needs?|hires?|sends?)\s+(?:both\s+)?{PLAYER}\s+(?:for help\s+)?to\s+(?P<do>{TELLS}+?){END}", re.I),
    re.compile(rf"\b(?:pays?|gives?|offers?|promises)\s+(?P<gets>{TELLS}{{3,60}}?)\s+(?:to|for)\s+{PLAYER}\s+(?:who\s+|that\s+)?(?P<finds>[a-z]+s)\s+(?P<it>{TELLS}+?){END}", re.I),
    re.compile(rf"\breward\s+for\s+(?P<ing>[a-z]+ing)\s+(?P<it>{TELLS}+?)\s+(?:is|will be|are)\s+(?P<gets>{TELLS}+?){END}", re.I),
    re.compile(rf"\b(?P<gives>(?:gives?|pays?|frees?|lets?|tells?|opens?|shows?)\s+{TELLS}{{3,70}}?)\s+(?:when|if|once|as soon as|after)\s+{PLAYER}\s+(?P<finds>[a-z]+s)\s+(?P<it>{TELLS}+?){END}", re.I),
    re.compile(rf"\b(?:needs|is looking for|looks for|searches for|misses|wants)\s+(?P<thing>(?:an?|the|his|her|some|two|three|four|five|six|seven|eight|ten|\d+)\s+(?!player){TELLS}+?)(?P<and>\s+and\s+(?:gives?|pays?|offers?|promises)\s+(?P<gets>{TELLS}+?)(?:\s+for\s+(?:it|them|that|him|her))?)?{END}", re.I))
WHAT = r"(?:an?|the|his|her|their|some|\d+|one|two|three|five|ten|twenty)\s+[^.;,!?\n]+"


class Favor(NamedTuple):
    start: int
    end: int
    task: str       # "bring back the daughter": what the player shall do, as one says it to them
    gold: int = 0
    gift: str = ""  # "a silver dagger", in the words of the wish


def plain(verb):
    """finds -> find, driving -> drive"""
    verb = verb.lower()
    if verb.endswith("ing"):
        short = verb[:-3]
        return GERUNDS.get(verb) or (short[:-1] if len(short) > 3 and short[-1] == short[-2] and short[-1] not in "ls" else short)
    return re.sub(r"ies$", "y", verb) if verb.endswith("ies") else re.sub(r"(?<=ch|sh|ss)es$|s$", "", verb)


def favor(wish, start=0, stop=None):
    """[Favor] of this part of the wish, each once"""
    out = []
    for n, said in enumerate(FAVORS):
        for hit in said.finditer(wish, start, len(wish) if stop is None else stop):
            has = hit.groupdict()
            task = has.get("do") or (f"{plain(has['finds'])} {has['it']}" if has.get("finds") else f"{plain(has['ing'])} {has['it']}" if has.get("ing") else f"bring me {has['thing']}")
            if n == 4 and not re.search(r"\s(?:from|out of|back|that|which)\b|\bstolen|lost\b", has["thing"], re.I) and not has.get("gets"):
                continue  # "he needs a rest" is no errand
            if not has.get("gets"):  # it may stand in one of the next sentences
                more = re.search(rf"\b(?:reward\s+(?:is|of)|(?:pays?|gives?|give|offers?|promises)(?:\s+(?:him|her|them|the player))?)\s+(?P<gets>\d+\s+gold|{WHAT})", wish[hit.end():hit.end() + 200], re.I)
                has["gets"] = more["gets"] if more else ""
            gold = re.search(r"\b(\d{1,6})\s+(?:gold|gp|coins?)\b", has["gets"] or has.get("gives") or "", re.I)
            gift = re.match(WHAT, (has["gets"] or "").strip(), re.I) if has["gets"] and not gold else None
            if any(hit.start() < one.end and one.start < hit.end() for one in out):
                continue
            out.append(Favor(hit.start(), hit.end(), " ".join(task.split()), int(gold[1]) if gold else 0, re.split(r"\s+(?:that|which|for|when|if)\b", gift[0])[0].strip() if gift else ""))
    return sorted(out)


def spoken(task, woman):
    """The task in the mouth of who asks: "bring her the staff" -> "bring me the staff", if it is a woman"""
    own, whose = (("her", "her") if woman else ("him", "his"))
    task = re.sub(rf"\b{own}\b(?=\s+(?:the|an?|some|his|her|their|two|three|out|to safety|home|free|[^\w]|$)|\s*$)", "me", task, flags=re.I)
    task = re.sub(rf"\b(?:their|{whose})\s+(?=[a-z])", "my ", task, flags=re.I)
    return re.sub(r"\bthem\b(?=\s+(?:the|an?|some|two|three)\b)", "us", task, flags=re.I)


def title_of(task):
    """A short name for the journal: "bring me three herbs from the forest" -> "Three Herbs" """
    noun = re.sub(r"^\w+\s+(?:(?:me|us|him|her|them|back|out)\s+)*", "", task)
    noun = re.split(r"\s+(?:from|for|to|in|that|which|who|away|back|out|at|of|and|with)\b|,", noun)[0]
    words = [word for word in noun.split() if word.lower() not in ("the", "a", "an", "my", "his", "her", "their", "some")][:4] or [word for word in task.split()[:3]]
    if " ".join(words).lower() in ("out", "back", "away", "free", "home", "side", "in"):  # "bring him out"
        words = task.split()[:4]
    return " ".join(word[:1].upper() + word[1:] for word in words)
