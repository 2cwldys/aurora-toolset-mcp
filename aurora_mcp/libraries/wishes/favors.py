"""What somebody asks of the player without the word quest: "begs the player to bring her back", "pays 150 gold to whoever finds the thief", "needs three herbs from the forest", "gives him free when the player brings her
the staff". It is a quest all the same: tasks.py hears it, telling.py writes the talk for it, and here stands what the task is and what one gets for it, in the mouth of who asks"""
import re
from typing import NamedTuple

import demands

KILL_IT = re.compile(r"((?:kill|slay|stop|catch|hunt|defeat|drive|destroy|fight)(?:\s+(?:away|out|down))?)\s+(?:it|him|her|them)\b", re.I)
GERUNDS = {"bringing": "bring", "driving": "drive", "making": "make", "taking": "take", "rescuing": "rescue", "saving": "save", "chasing": "chase", "solving": "solve", "giving": "give", "removing": "remove", "leaving": "leave", "getting": "get", "stopping": "stop", "digging": "dig"}
TELLS = r"[^.;!?\n]"
PLAYER = r"(?:(?:the|all|any|some|brave|passing)\s+(?:players?|party|adventurers?|heroes|hero|visitors?)|players|adventurers|heroes|whoever|anybody|anyone|somebody|someone|everybody|everyone|you)"
GOODS = r"(?:an?|the|his|her|their|some|one|two|three|five|ten|twenty|free|\d+)\b"
GIVES = (rf"(?:(?:will|would)\s+)?(?:(?:gives?|pays?|offers?|promises|promise|grants?|hands?)(?:\s+(?:{PLAYER}|him|her|them)(?=\s+{GOODS}))?|rewards?\s+(?:{PLAYER}|him|her|them)\s+with|(?:forges?|makes?|brews?|bakes?|sews?|teach|teaches)\s+{PLAYER}(?=\s+{GOODS}))")
FOES = re.compile(r"\b(?:goblins?|orcs?|ogres?|trolls?|wol(?:f|ves)|bandits?|robbers?|pirates?|undead|skeletons?|zombies?|spiders?|dragons?|giants?|kobolds?|gnolls?|bugbears?|demons?|devils?|vampires?|rats?|bears?|raiders?|cultists?)\b", re.I)
AWAY = r"(?:is|are|was|were|has been|have been|has gone|have gone|went)\s+(?:missing|gone|lost|stolen|taken|kidnapped|abducted)|(?:has|have)\s+(?:run away|disappeared|vanished)|(?:ran away|disappeared|vanished)|(?:never|has not|have not|hasn't|did not|didn't)\s+(?:came|come)\s+(?:back|home)"
END = rf"(?=\s*(?:[.;!?\n]|$|,?\s+(?:and|but)\s+(?:gives?|pays?|offers?|promises|rewards?|hands?|he|she|they|it|his|her|their|the|will|can|tells?|says?|warns?)\b|,\s+(?:and|but|or|which|who|for|because|so)\b))"
ERRAND = r"(?:find|kill|slay|bring|rescue|save|free|solve|stop|defeat|destroy|retrieve|recover|fetch|collect|gather|steal|catch|hunt|drive|deliver|return|clear)"
FAVORS = (
    re.compile(rf"(?<!\bi )(?<!\bwe )(?<!\bi'd )\b(?:asks?|begs?|implores?|orders?|wants?|needs?|hires?|sends?)\s+(?:both\s+)?{PLAYER}\s+(?:for help\s+)?to\s+(?P<do>{TELLS}+?){END}", re.I),
    re.compile(rf"\b(?:pays?|gives?|offers?|promises)\s+(?P<gets>{TELLS}{{3,60}}?)\s+(?:to|for)\s+{PLAYER}\s+(?:who\s+|that\s+)?(?P<finds>[a-z]+s)\s+(?P<it>{TELLS}+?){END}", re.I),
    re.compile(rf"\breward\s+for\s+(?P<ing>[a-z]+ing)\s+(?P<it>{TELLS}+?)\s+(?:is|will be|are)\s+(?P<gets>{TELLS}+?){END}", re.I),
    re.compile(rf"\b(?P<gives>(?:gives?|pays?|frees?|lets?|tells?|opens?|shows?)\s+{TELLS}{{3,70}}?)\s+(?:when|if|once|as soon as|after)\s+{PLAYER}\s+(?P<finds>[a-z]+s)\s+(?P<it>{TELLS}+?){END}", re.I),
    re.compile(rf"\b(?:needs|is looking for|looks for|searches for|misses|wants)\s+(?P<thing>(?:an?|the|his|her|some|two|three|four|five|six|seven|eight|ten|\d+)\s+(?!player){TELLS}+?)(?P<and>\s+and\s+{GIVES}\s+(?P<gets>{TELLS}+?)(?:\s+for\s+(?:it|them|that|him|her))?)?{END}", re.I),
    # "gives you 20 gold if you find it", "Whoever brings the priest the candle gets a potion", "pays whoever finds the bell 100 gold", "The players must find out who poisoned the baron"
    re.compile(rf"\b{GIVES}\s+(?P<gets>{TELLS}{{3,60}}?)\s+(?:for it\s+)?(?:if|when|once|as soon as)\s+you\s+(?:can\s+)?(?!(?:can|want|wish|like|agree|are|have|ask|pay|buy|say|talk|speak|sit|come|do|know|let|need|go|enter|visit)\b)(?P<finds>[a-z]+)\s+(?P<it>{TELLS}+?){END}", re.I),
    re.compile(rf"\b(?:whoever|(?:anybody|anyone|somebody|someone|everybody|everyone|the\s+(?:player|hero|adventurer))\s+who)\s+(?P<finds>[a-z]+s)\s+(?P<it>{TELLS}+?)\s+(?:gets?|receives?|earns?|wins?|(?:will|shall)\s+(?:get|have|receive|earn|win))\s+(?P<gets>{TELLS}+?){END}", re.I),
    re.compile(rf"\b(?:gives?|pays?|offers?|promises)\s+{PLAYER}\s+(?:who\s+)?(?P<finds>[a-z]+s)\s+(?P<it>{TELLS}+?)\s+(?P<gets>\d+\s+(?:gold|gp|coins?)(?:\s+(?:pieces|coins))?){END}", re.I),
    re.compile(rf"\b(?:the\s+(?:players?|party|adventurers?|heroes|hero)|you)\s+(?:must|ha(?:s|ve) to|needs? to|shall)\s+(?P<do>{ERRAND}\b{TELLS}+?){END}", re.I),
    re.compile(rf"\b(?:whoever|(?:anybody|anyone|everybody|everyone|the\s+(?:players?|heroes|hero|adventurers?)|those|all)\s+who)\s+(?:wants?|wish(?:es)?|would\s+like|hopes?)\s+(?:to\s+)?(?:(?!(?:must|has|have|needs?|shall)\b){TELLS})+?\s*,?\s+(?:must|ha(?:s|ve)\s+to|needs?\s+to|shall)\s+(?:first\s+)?(?P<do>{ERRAND}\b{TELLS}+?){END}", re.I))  # "Whoever wants to learn here has to bring her the blade"
MORE = (  # further ways to say it, each with the words for the task
    (re.compile(rf"\bwants?\s+(?P<what>(?:the|an?|his|her|their|all|these|those)\s+(?:[\w'’-]+\s+){{1,3}}?)(?:gone|dead|killed|driven (?:out|away)|out of (?:the|his|her)\s+[\w-]+)\b(?:\s+and\s+{GIVES}\s+(?:with\s+)?(?P<gets>{TELLS}+?))?{END}", re.I), "kill {what}"),
    (re.compile(rf"\b(?:(?:has|have|had)\s+)?(?:lost|misplaced|dropped)\s+(?P<what>(?:the|his|her|their|an?)\s+(?:(?!and\b){TELLS})+?)\s*,?\s+and\s+{GIVES}\s+(?P<gets>{TELLS}+?)\s+(?:for|to\s+(?:get|have))\s+(?:it|them|him|her)(?:\s+back)?{END}", re.I), "find {what}"),
    (re.compile(rf"\b(?:asks?|begs?|needs?|looks?|is\s+looking)\s+(?:{PLAYER}\s+)?(?:for\s+)?help\s*(?:[:;,.-]|because)\s*(?P<what>(?:the|his|her|their)\s+(?:[\w'’-]+\s+){{1,3}}?)(?:{AWAY})(?:\s+(?:for|since)\s+{TELLS}+?)?{END}", re.I), "bring back {what}"),
    (re.compile(rf"\b(?:asks?|begs?|sends?)\s+{PLAYER}\s+for\s+(?!help\b|advice\b|(?:the|an?|their|his|her)\s+{demands.LET_IN}\b)(?P<what>(?:an?|the|his|her|their|some|two|three|four|five)\s+{TELLS}+?){END}", re.I), "bring me {what}"),
    (re.compile(rf"\b(?:pays?|offers?|promises|gives?)\s+(?P<gets>\d+\s+(?:gold|gp|coins?)(?:\s+(?:pieces|coins))?)\s+for\s+(?P<what>(?:an?|the|his|her|their|each|every|{demands.NUMBER.pattern}(?!\s+(?:nights?|days?|weeks?|hours?|months?|beds?|rooms?|beers?|ales?|mugs?|cups?|bottles?|drinks?|meals?|dances?|songs?|stor(?:y|ies))\b))\s+{TELLS}+?){END}", re.I), "bring me {what}"),
    (re.compile(rf"\b(?:pays?|offers?|promises|gives?)\s+(?P<gets>{TELLS}{{3,60}}?)\s+(?:if|when|once|as soon as)\s+(?P<what>(?:the|his|her|their|nobody|everybody|all)\s+{TELLS}+?\s+(?:is|are)\s+{TELLS}+?){END}", re.I), "see to it that {what}"))
HELP = re.compile(rf"\b(?:asks?|begs?|implores?|needs?)\s+(?:{PLAYER}\s+for\s+help|help\s+(?:from|of)\s+{PLAYER})(?P<with>\s+(?:with|against)\s+{TELLS}+?)?(?:\s*,?\s+and\s+(?:gives?|pays?|offers?|promises)\s+(?P<gets>{TELLS}+?))?{END}", re.I)  # what for, that was told before
FOE = re.compile(rf"\b(?:an?|the|some|two|three|four|five|six)\s+(?:(?!(?:and|of|in|on|at|who|that|with)\b)[\w'’-]+\s+){{0,2}}?{FOES.pattern}(?:\s+(?:chief|king|queen|leader|captain|lord))?", re.I)
LOST = re.compile(r"\b(?:lost|loses|hidden|hides|hid|stole|stolen|steals|took|taken|dropped|buried|misplaced|missing|miss(?:es)?)\s+(?P<what>(?:the|his|her|their|an?)\s+[\w'’-]+(?:\s+(?!(?:and|but|in|at|on|from|for|to|of|who|that|which|is|are|was)\b)[\w'’-]+)?(?:\s+of\s+(?:the|his|her|their|an?)\s+[\w'’-]+)?)", re.I)
IS_GONE = re.compile(rf"\b(?P<what>(?:the|his|her|their)\s+(?:(?!(?:and|but|who|that|which|is|are|was|were)\b)[\w'’-]+\s+){{0,2}}?[\w'’-]+)(?=(?:,\s+(?:an?|the|his|her|their)\s+[^,.;:!?\n]+,)?\s+(?:(?:was|were|is|are|has been|have been)\s+hidden\b|{AWAY}\b))", re.I)  # "the prize, a silver cup, was stolen"
WHAT = r"(?:an?|the|his|her|their|some|\d+|one|two|three|five|ten|twenty)\s+[^.;,!?\n]+"


OTHER_WORDS = re.compile(r",\s+(?:an?|the|his|her|their)\s+(?:[\w'’-]+\s+){0,3}[\w'’-]+(?=\s*(?:[,.;:!?\n]|$))", re.I)
NO_GOODS = re.compile(r"\b(?:kiss(?:es)?|hand|thanks|blessings?|smile|love|life|heart|friendship|help|advice|word|promise|freedom|song|dance|beer for life)\b", re.I)  # nobody can put these into a pack
NO_PAY = re.compile(rf"\s*(?:,?\s+(?:and|but)|[.;])\s+(?:(?:he|she|they)\s+)?(?:(?:can|will|could)\s+)?(?:gives?|pays?|offers?|promises|promise|has|have)\s+(?:{PLAYER}\s+)?(?:nothing|no\s+(?:reward|gold|money|coins?))(?:\s+(?:for\s+(?:it|that)|in\s+return))?(?:\s+(?:but|except|besides|other\s+than|only)\s+{TELLS}+?)?{END}", re.I)  # "and gives you nothing but his thanks"
TOLL = re.compile(r"^(?:\d+|an?|some)\s+(?:gold|gp|coins?)\b[^.;]*\bfrom\s+(?:every|any)(?:body|one)\b", re.I)


class Favor(NamedTuple):
    start: int
    end: int
    task: str       # "bring back the daughter": what the player shall do, as one says it to them
    gold: int = 0
    gift: str = ""  # "a silver dagger", in the words of the wish


def plain(verb):
    """finds -> find, driving -> drive"""
    verb = verb.lower()
    if verb.endswith("ing") and verb not in ("bring", "sing", "ring", "string"):  # "if you bring it back"
        short = verb[:-3]
        return GERUNDS.get(verb) or (short[:-1] if len(short) > 3 and short[-1] == short[-2] and short[-1] not in "ls" else short)
    return re.sub(r"ies$", "y", verb) if verb.endswith("ies") else re.sub(r"(?<=ch|sh|ss)es$|s$", "", verb)


def favor(wish, start=0, stop=None):
    """[Favor] of this part of the wish, each once"""
    out = []
    for n, said in [*((-1, one) for one in (*MORE, (HELP, "{what}"))), *enumerate(FAVORS)]:
        said, words = said if n < 0 else (said, "")
        for hit in said.finditer(wish, start, len(wish) if stop is None else stop):
            has = hit.groupdict()
            if said is HELP:
                gone = sorted([*LOST.finditer(wish, 0, hit.start()), *IS_GONE.finditer(wish, 0, hit.start())], key=lambda one: one.start())
                if not has["with"] and not gone:
                    continue  # nobody said what the matter is
                has["what"] = f"help{has['with']}" if has["with"] else f"bring back {re.sub(r'^(?:an?|the)[ ]', 'the ', gone[-1]['what'], flags=re.I)}"
                if not has["with"] and (more := OTHER_WORDS.match(wish, gone[-1].end("what"))):  # "the prize, a silver cup": nobody finds a prize without knowing what it is
                    has["what"] += more[0]
            task = words.format(what=has["what"].strip()) if words else has.get("do") or (f"{plain(has['finds'])} {has['it']}" if has.get("finds") else f"{plain(has['ing'])} {has['it']}" if has.get("ing") else f"bring me {has['thing']}")
            if n == 4 and not re.search(r"\s(?:from|out of|back|that|which)\b|\bstolen|lost\b", has["thing"], re.I) and not has.get("gets"):
                continue  # "he needs a rest" is no errand
            if n == 4 and TOLL.match(has["thing"]):
                continue  # "wants 5 gold from everybody who wants to cross" is his toll
            if not has.get("gets"):  # it may stand in one of the next sentences
                more = re.search(rf"\b(?:reward\s+(?:is|of)|(?:pays?|gives?|give|offers?|promises)(?:\s+(?:him|her|them|the player))?)\s+(?P<gets>\d+\s+gold|{WHAT})", wish[hit.end():hit.end() + 200], re.I)
                has["gets"] = more["gets"] if more else ""
            end = hit.end()
            if more := has.get("gets") and re.compile(rf"\s*(?:,?\s+(?:and|but)|[.;])\s+(?:(?:he|she|they)\s+)?(?:{GIVES}|(?:the\s+)?reward\s+is)\s+{re.escape(has['gets'])}(?:\s+for\s+(?:it|that|them))?(?![\w'’-])", re.I).match(wish, end):  # "asks you to kill it and pays 50 gold"
                end = more.end()
            if not has["gets"]:  # "asks the player to find it before the bells ring, for 200 gold"
                pays = r",?\s*(?:and\s+)?for\s+(?P<gets>\d{1,6}\s+(?:gold|gp|coins?)\b(?:\s+(?:pieces|coins))?)"
                if pay := re.search(rf"{pays}$", task, re.I):
                    task = task[:pay.start()]
                elif pay := re.compile(rf"\s*{pays}", re.I).match(wish, end):
                    end = pay.end()
                has["gets"] = pay["gets"] if pay else ""
            if none := not has["gets"] and NO_PAY.match(wish, end):
                end = none.end()
            gold = re.search(r"\b(\d{1,6})\s+(?:gold|gp|coins?)\b", has["gets"] or has.get("gives") or "", re.I)
            goods = re.sub(r"^(?:and|or)\s+|\s+(?:and|or)$", "", re.sub(r"(?:\band\s+|\bor\s+)?\b\d{1,6}\s+(?:gold|gp|coins?)\b(?:\s+(?:pieces|coins))?", "", has["gets"] or "", flags=re.I).strip(), flags=re.I)  # "a healing potion and 80 gold" are both
            gift = re.match(WHAT, goods, re.I) if goods and not NO_GOODS.search(goods) else None
            if any(hit.start() < one.end and one.start < hit.end() for one in out):
                continue
            begin = hit.start()
            if (it := KILL_IT.match(task)) and (foe := [*FOE.finditer(wish, 0, begin)]):  # "is worried about a wolf: he asks you to kill it"
                task = f"{it[1]} {re.sub(r'^(?:an?|some)[ ]', 'the ', foe[-1][0], flags=re.I)}{task[it.end():]}"
            elif (it := re.match(r"([a-z]+(?:\s+(?:back|up|out))?)\s+(?:it|them|him|her)\b(?!\s+(?:an?|the|his|her|some)\b)", task, re.I)) and (lost := sorted([*LOST.finditer(wish, 0, begin), *IS_GONE.finditer(wish, 0, begin)], key=lambda one: one.start())):  # "Osgar lost the lens of his lamp and begs the player to fetch it"
                task = f"{it[1]} {re.sub(r'^(?:an?|the)[ ]', 'the ', lost[-1]['what'], flags=re.I)}{task[it.end():]}"
                if lost[-1].re is LOST and re.fullmatch(r"\s*,?\s+(?:and|but)\s+", wish[lost[-1].end():begin]):  # "has lost her slate and gives you 20 gold if you find it" is one thing
                    begin = lost[-1].start() - len(re.search(r"(?:\b(?:has|have|had)\s+)?$", wish[:lost[-1].start()], re.I)[0])
            out.append(Favor(begin, end, " ".join(task.split()), int(gold[1]) if gold else 0, re.split(r"\s+(?:that|which|for|when|if)\b", gift[0])[0].strip() if gift else ""))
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
