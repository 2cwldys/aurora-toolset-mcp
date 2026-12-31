"""A quest as somebody says it: "Marta has lost her ring in the Old Crypt, for 200 gold". Reads who asks, for what, where it is, for whom, what they get, and what is said in the user's own words. Whether all of that is there
finds questing.py out. Library "campaigns"."""
import re
from typing import NamedTuple

import naming
import nearest
import questlines

Q = r"(?:\"([^\"]+)\"|“([^”“]+)[”“]|(?<!\w)['‘]((?:[^'’‘\n]|(?<=\w)['’](?=\w))+)['’](?!\w))"
SAYS = {"asks": "asks", "says": "asks", "begins with": "asks", "waits": "waits", "reminds": "waits", "meanwhile": "waits", "thanks": "thanks", "later": "later", "afterwards": "later",
        "journal": "10", "journal when found": "20", "journal when done": "20", "journal at the end": "30"}
LABEL = re.compile(rf"[\s,;.]*(?:\band\s+)?(?:\b(?:he|she|they|it)\s+)?\b(?P<label>{'|'.join(sorted(SAYS, key=len, reverse=True))})(?:\s+with)?\s*:?\s*{Q}", re.I)
TITLE = re.compile(rf"[\s,]*(?:\b(?:which is |that is )?(?:called|named|titled|with the (?:name|title))\s*|(?<=quest)\s+){Q}", re.I)
LEFT = re.compile(r"(?<=[.!?;,])\s*(?:and\s+)?(?:a|the|this|it(?:'s| is) a)\s+quest(?:\s+is)?\s*:?(?=\s*(?:$|[.,;:]))", re.I)  # '... A quest "The Ring"' without its title
MONEY = re.compile(r"(?P<n>\d[\d,.]*)\s*(?P<kind>gold(?: (?:pieces|coins))?|gp|coins|xp|experience(?: points)?)\b", re.I)
BEFORE_MONEY = re.compile(r"[\s,;]*(?:\b(?:and|for|with|as|plus|a|the|their|reward|is|of|they|he|she|it|who|gets?|pays?|gives?|offers?|promises?|them|players?|you)\b[\s:]*)*$", re.I)
GIVES = re.compile(r"[\s,;.]*(?:\band\s+)?(?:\b(?:he|she|they)\s+)?(?:\b(?:gives?|offers?|promises?)\s+(?:them\s+|you\s+|the players?\s+)?(?P<a>[^,;.]+?)\s+(?:as (?:an? |the )?(?:reward|thanks)|in return)|\bthe reward is\s+(?P<b>[^,;.]+)|"
                   r"\breward:\s*(?P<c>[^,;.]+))", re.I)
NOTHING = re.compile(r"[\s,;]*(?:\b(?:and|but)\s+)?(?:\b(?:he|she|they)\s+)?(?:(?:\b(?:for|with|pays?|gives?|offers?|promises?|gets?|the reward is)\s+)+(?:nothing(?: at all)?|no (?:reward|pay|payment|money)|free)|\bwithout (?:an?y? )?(?:reward|pay|payment|money))"
                     r"(?:\s+in return|\s+as (?:a )?(?:reward|thanks))?(?=\s*(?:[,;.]|$|\bfor\b))", re.I)
AFTER = re.compile(rf"[\s,;.]*(?:\b(?:but|and)\s+)?(?:\bonly\s+)?\b(?:after|once)\s+(?:the quest\s+)?(?:{Q}|(?P<bare>[A-Z][\w' ]+?))(?:\s+is (?:done|over|finished))?(?=\s*(?:[,;.:]|$))")
LEVEL = re.compile(r"[\s,;.]*(?:\b(?:but|and)\s+)?(?:\bonly\s+)?\b(?:for|from)\s+(?:players of\s+)?level\s+(?P<n>\d+)(?:\s+on(?:wards)?|\s+and (?:up|higher|above))?", re.I)
BEGIN = re.compile(r"^\s*(?:(?:please|now|make|create|add|build|write|give me|i want|i need|we need|there is|there shall be|let there be)\s+)*(?:an?|the|one|another|some)?\s*(?:[\w-]+\s+){0,2}?quests?\b\s*"
                   r"(?:(?:from|by|of|with)\s+(?P<giver>[^:]+?)\s*:\s*|[:,-]\s*|(?:in which|where|about|that|for|to)\s+)?", re.I)
ASKER = re.compile(r"^(?P<giver>[^:]+?)\s+(?:who\s+)?(?P<verb>(?:has|have) lost|lost|misses|miss|is missing|(?:is|are) (?:looking|searching) for|looks? for|search(?:es)? for|asks?(?: for)?|wants?|needs?|begs?(?: for)?|sends?|orders?|tells?|"
                   r"hires?|would like|requests?|seeks?|demands?|collects?)\b\s*(?P<rest>.*)$", re.I | re.S)
PLAYERS = r"(?:(?:the |some |any |all |a )?(?:players?|you|them|us|party|adventurers?|heroe?s?|somebody|someone|anybody|anyone|everybody|everyone|group)\s+(?=to\b|for\b)|(?:for )?help(?: with| to)?\s+)?(?:to|for)?\s*"
KILL = re.compile(r"^(?:kill|slay|destroy|defeat|murder|hunt(?: down)?|get rid of|drive (?:out|away)|deal with|rid \w+ of|fight|clear out|end)\s+(?P<what>.+)$", re.I)
CLEAR = re.compile(r"^(?:(?:clear|cleanse|clean|purge)(?: out)?\s+(?P<a>.+?)\s+(?:of|from)|(?:rid|free)\s+(?!(?:us|me|him|her|them|you)\b)(?P<b>.+?)\s+of)\s+(?P<what>.+)$", re.I)  # "clear the crypt of its skeletons"
DEAD = re.compile(r"^(?P<what>.+?)\s+(?:to be )?(?:dead|killed|slain|gone|destroyed|defeated)$", re.I)
FETCH = re.compile(r"^(?:find|get|fetch|recover|retrieve|return|bring back|look for|search for|steal|seek|get back)\s+(?P<what>.+)$", re.I)
CARRY = re.compile(r"^(?:bring|take|deliver|carry|hand|give|get|fetch|smuggle)\s+(?:(?P<me>him|her|them|me|it)\s+(?=\w))?(?P<what>.+)$", re.I)
GATHER = re.compile(r"^(?:collect|gather|pick|harvest|hunt for)\s+(?P<what>.+)$", re.I)
TALK = re.compile(r"^(?:(?:talk|speak)\s+(?:to|with)|visit|see|warn|question|meet|greet|find out from|carry a message to|bring a message to|bring word to|send word to)\s+(?P<to>.+)$", re.I)
REACH = re.compile(r"^(?:(?:go|travel|walk|ride|get|find (?:the|a) way|climb)\s+(?:in)?to|explore|reach|scout(?: out)?|look at|look around in|enter|investigate|search|discover|find)\s+(?P<where>.+)$", re.I)
LEAD = re.compile(r"^(?:escort|lead|guide|accompany|free|rescue|save|protect)\s+(?P<what>.+)$", re.I)
THEIRS = re.compile(rf"\s{nearest.THEIRS}$", re.I)  # her cow bell walked home, where there was a cow
PERSON = re.compile(r"\b(?:daughter|son|child(?:ren)?|wife|husband|brother|sister|father|mother|friend|boy|girl|prisoner|baby|kid|niece|nephew|uncle|aunt|cousin|apprentice|servant|dog|cat|horse|cow|sheep|goat|donkey|pony)s?\b(?!['’]|\s+" + nearest.THEIRS + r"\b)", re.I)  # her mother's ring is a ring
HOME = re.compile(r"^(?P<what>.+?)(?:\s+(?:safely\s+)?(?:(?:back\s+)?home|back|out of there))?(?:\s+(?:safely\s+)?(?:back\s+)?to\s+(?P<to>.+))?$", re.I)
AND_BACK = re.compile(r"[\s,]*\b(?:and|then)\s+(?:to\s+)?(?:bring|take|return|get|give|lead|carry)\s+(?:it|them|her|him|this|that|those)\b(?:\s+(?P<how>home|back))?(?:\s+to\s+(?P<to>[\w' -]+))?", re.I)
PRONOUN = re.compile(r"(?:him|her|them|it|me|himself|herself|themselves)(?:\s+again)?", re.I)
HELP = re.compile(r"^(?:for\s+)?help\s+(?:with|against)\s+(?=\S)", re.I)
DONE = {"dead": "kill", "killed": "kill", "slain": "kill", "gone": "kill", "destroyed": "kill", "defeated": "kill", "delivered": "deliver", "brought": "bring", "carried": "carry", "taken": "take", "found": "find",
        "returned": "find", "recovered": "find", "rescued": "rescue", "freed": "free", "saved": "rescue", "explored": "explore", "scouted": "explore", "searched": "explore", "collected": "collect", "gathered": "collect", "escorted": "escort"}
WANTED = re.compile(rf"^(?P<what>.+?)\s+(?:to be\s+)?(?P<done>{'|'.join(DONE)})\b(?P<rest>.*)$", re.I | re.S)  # "wants a dragon slain in the ruins"
GONE = re.compile(r"^(?:(?P<giver>(?:the\s+)?[\w' -]+?)['’]s\s+)?(?P<what>[^,:]+?)\s+(?:is|are|was|were|got|has been|have been|went)\s+(?P<how>lost|missing|gone|stolen|captured|kidnapped|taken|trapped|imprisoned|held|hidden)\b(?P<rest>.*)$", re.I | re.S)
OWN = re.compile(r"^(?:his|her|their|its|my|our)\s+(?:own\s+)?", re.I)
ARTICLE = re.compile(r"^(?:an?|the|some|this|that|all(?: the| of the)?|every|each)\s+", re.I)
PREPOSITION = r"(?:\b(?:which|that|who|she|he|it|they)\s+)?(?:\b(?:is|are|lies|lie|lives|live|hides?|waits?|was|stands?|sits?)\s+)?(?:\b(?:somewhere|deep|hidden|held|lost|kept|captive|trapped)\s+)*\b(?:in|inside|into|from|at|on|below|under|near|of|to|within|through)\s+(?:the\s+|an?\s+)?"
PLACE = re.compile(rf"\s*,?\s*{PREPOSITION}(?P<where>.+)$", re.I)
NOBODY = re.compile(r"(?:somebody|someone|anybody|anyone|everybody|everyone|nobody|they)", re.I)  # "somebody lost a ring" says nothing about who asks
SMALL = {"of", "the", "a", "an", "and", "in", "to", "for", "with", "from", "at", "on"}


class Quest(NamedTuple):
    title: str = ""
    giver: str = ""
    goal: str = ""   # fetch, kill, gather, bring, talk, reach, home
    what: str = ""   # the thing, or who it is about
    many: int = 1    # 0: all of them
    where: str = ""  # an area by its title, or other words for a place
    to: str = ""     # who gets it, or who is spoken to
    gold: int = 0
    xp: int = 0
    gives: str = ""
    after: str = ""  # the title of the quest before
    level: int = 0
    says: dict = {}  # noqa: RUF012  never changed. {"asks", "waits", "thanks", "later", "10", "20", "30": the user's own words}
    free: bool = False  # the user said that nobody gets anything for it
    spot: str = ""      # a thing or somebody in that area: "at the well", "from the bandits"
    held: bool = False  # "from": the spot is who has it, and may still have to be made


def capital(words):
    """The wolf pelts -> The Wolf Pelts"""
    every = words.split()
    return " ".join(one if n and one.lower() in SMALL else one[:1].upper() + one[1:] for n, one in enumerate(every))


def bare(words):
    return ARTICLE.sub("", OWN.sub("", words.strip(" ,.;:"))).strip()


def number(words):
    """"ten wolf pelts" -> (10, "wolf pelts"), "the wolves" -> (0, "wolves"), "a ring" -> (1, "ring")"""
    if hit := re.match(r"(?:(?:the|all|at least|another)\s+)*(?P<n>\d+|a dozen|a couple of|[a-z]+)\s+(?=\S)", words, re.I):
        said = hit["n"].lower()
        many = int(said) if said.isdigit() else 12 if said == "a dozen" else 2 if said == "a couple of" else naming.MORE.get(said, 0)
        if many > 1:
            return min(many, 99), words[hit.end():]
    rest = bare(words)
    several = naming.singular(rest) != rest and not re.match(r"an?\s", words, re.I)
    return 0 if several else 1, rest


def placed(words, places):
    """-> (the words without a place at their end, that place). places: the titles of all areas, for "the captain in Fort Elm" could be one name"""
    low = words.lower()
    for title in sorted(places, key=len, reverse=True):
        short = re.sub(r"^the\s+", "", title.lower())
        if short and (hit := re.search(rf"\s*,?\s*{PREPOSITION}{re.escape(short)}(?=\W|$)", low)):
            return (words[:hit.start()] + words[hit.end():]).strip(" ,"), title
    ends = {}  # "in the crypt" means the Old Crypt, if no other area ends so
    for title in places:
        named = re.sub(r"^the\s+", "", title.lower()).split()
        for n in range(1, len(named)):
            ends.setdefault(" ".join(named[-n:]), []).append(title)
    for end in sorted(ends, key=len, reverse=True):
        if len(ends[end]) == 1 and end not in SMALL and (hit := re.search(rf"\s*,?\s*\b(?:in|inside|into)\s+(?:the\s+)?{re.escape(end)}(?=\s*(?:[,;.:]|$))", low)):
            return (words[:hit.start()] + words[hit.end():]).strip(" ,"), ends[end][0]
    if hit := re.search(rf"\s*,?\s*{PREPOSITION}(?P<where>(?:[\w'-]+\s*){{1,6}})$", words, re.I):  # "of" belongs to a name: the amulet of her mother
        if not re.search(r"\b(?:of|on|to)\s+(?:the\s+|an?\s+)?$", words[hit.start():hit.start("where")], re.I):
            return words[:hit.start()].strip(" ,"), hit["where"].strip()
    return words, ""


def said(hit, *names):
    return next((one for one in hit.groups()[-3:] if one), "").strip()


def reward(text):
    """-> (the text without it, gold, xp, what else they get, whether there shall be nothing)"""
    gold, xp, gives, free = 0, 0, "", False
    if hit := NOTHING.search(text):
        free, text = True, text[:hit.start()] + text[hit.end():]
    if hit := GIVES.search(text):
        gives, text = hit["a"] or hit["b"] or hit["c"], text[:hit.start()] + text[hit.end():]
    done = []
    for one in (gives, text):
        while hit := MONEY.search(one):
            n = int(re.sub(r"\D", "", hit["n"]))
            free |= not n
            gold, xp = (gold, xp + n) if hit["kind"].lower()[0] in "xe" else (gold + n, xp)
            one = one[:BEFORE_MONEY.search(one[:hit.start()]).start()] + " " * bool(one[hit.end():]) + one[hit.end():].lstrip(" ")
        done.append(one.strip(" ,;."))
    gives = bare(re.sub(r"^(?:and|plus)\s+", "", done[0], flags=re.I))
    return done[1], gold, xp, gives, free and not (gold or xp or gives)


def read(what, places=(), somebody=lambda words: False):
    """-> Quest. places: the titles of the areas. somebody: whether these words name somebody who is there"""
    text, says, title, after, level = " ".join(what.replace("\u2026", "...").split()), {}, "", "", 0
    if hit := TITLE.search(text):
        title, text = said(hit), text[:hit.start()] + text[hit.end():]
    while hit := LABEL.search(text):
        says[SAYS[hit["label"].lower()]] = said(hit)
        text = text[:hit.start()] + text[hit.end():]
    if hit := AFTER.search(text):
        after, text = hit["bare"] or next(one for one in hit.groups()[:3] if one), text[:hit.start()] + text[hit.end():]
    if hit := LEVEL.search(text):
        level, text = int(hit["n"]), text[:hit.start()] + text[hit.end():]
    text, gold, xp, gives, free = reward(text)
    if title:
        text = LEFT.sub("", text)  # else what is lost is "Marta's ring. A quest", and that stands on the thing and in the journal
    giver = ""
    if hit := BEGIN.match(text):
        giver, text = (hit["giver"] or "").strip(), text[hit.end():]
    verb, rest = "", text.strip(" ,;.:")
    if (hit := GONE.match(rest)) and not goal_of(rest, orders=True) and not ASKER.match(hit["what"]):  # "the farmer's cow is lost in the forest"
        giver, verb, rest = giver or (hit["giver"] or "").strip(), "misses", f"{hit['what']}{hit['rest']}"
    elif not giver and (hit := ASKER.match(rest)) and not goal_of(rest, orders=True):
        giver, verb, rest = hit["giver"].strip(), hit["verb"].lower(), hit["rest"].strip()
    elif not giver and (gives or gold or xp or free) and (hit := re.match(r"(?P<giver>[^:,]+?)\s+for\s+(?P<rest>.+)$", rest, re.I)) and not goal_of(rest, orders=True):
        giver, verb, rest = hit["giver"].strip(), "wants", hit["rest"].strip()  # "the priest gives 100 xp for the holy book"
    if verb.startswith(("send", "order")) and (hit := re.match(rf"{PLAYERS}(?P<to>(?:in)?to\s+.+)$", rest, re.I)):
        rest = f"go {hit['to']}"
    elif verb.startswith(("send", "order", "hire", "tell")) and (hit := re.match(r"(?:the |some |all |a )?(?:players?|you|them|us|party|adventurers?|heroe?s?|somebody|someone|group)\s+(?P<to>(?:in)?to\s+(?:the\s+)?[A-Z].*)$", rest)):
        rest = f"go {hit['to']}"
    rest = re.sub(rf"^{PLAYERS}", "", HELP.sub("kill ", rest), count=1, flags=re.I).strip(" ,;.")  # "help with the goblins": whatever it is, it shall go
    if hit := CLEAR.match(rest):
        rest = f"kill {hit['what']} in {hit['a'] or hit['b']}"
    if giver and not goal_of(rest, orders=True) and (hit := WANTED.match(rest)):
        rest = f"{DONE[hit['done'].lower()]} {hit['what']}{hit['rest']}"
    rest = re.sub(r"^(?:have|get)\s+(?=.+\sback$)", "", re.sub(r"^(?:the )?players?\s+(?:shall |should |must |have to |can )?(?=\w)", "", rest, flags=re.I), flags=re.I)
    if (hit := re.match(r"(?P<verb>bring|give|take|fetch|get)\s+(?P<to>(?:the\s+)?[\w'’-]+(?:\s+[\w'’-]+)?)\s+(?P<what>(?:an?|the|his|her|their|\d+|[a-z]+)\s+.+)$", rest, re.I)) and somebody(bare(hit["to"])):
        rest = f"{hit['verb']} {hit['what']} to {hit['to']}"  # "bring Marta a healing potion"
    back = AND_BACK.search(rest)
    if back:
        rest = (rest[:back.start()] + rest[back.end():]).strip(" ,")
    goal, those = goal_of(rest) if goal_of(rest) else ("", {})
    if "los" in verb or "miss" in verb or "look" in verb or "search" in verb or "seek" in verb:
        goal, those = "fetch", {"what": rest}
    those = {name: value or "" for name, value in those.items()}
    thing, where, to, spot = those.get("what", ""), those.get("where", ""), those.get("to", ""), ""
    if goal == "" and rest:
        thing = re.sub(r"\s+back$", "", rest, flags=re.I)
        goal = "gather" if number(thing)[0] != 1 else "fetch"
    if goal == "reach":
        where = placed(f" in {where}", places)[1] or bare(where)
        if somebody(where):  # "find the hermit"
            goal, to, where = "talk", where, ""
    elif goal == "talk":
        to, where = placed(to, places)
    else:
        if goal == "lead" and not back and (hit := HOME.match(thing)) and hit["to"] and any(same(hit["to"], one) for one in places):
            thing, to = hit["what"], next(one for one in places if same(hit["to"], one))
        thing, where = placed(thing, places)
        if goal in ("fetch", "gather", "kill") and not any(same(where, one) for one in places):
            spot, where = where, ""
        elif goal in ("fetch", "gather", "kill"):  # "at the well in Salt Harbor"
            thing, spot = placed(thing, ())
        if goal in ("carry", "lead", "fetch"):
            if hit := HOME.match(thing):
                thing, to = hit["what"], hit["to"] or to
            if back:
                to = back["to"] or to
        person = PERSON.search(re.split(r"\s+(?:of|for|from|with)\s", thing)[0]) or not THEIRS.search(bare(thing)) and somebody(bare(thing))  # the amulet of her mother is none
        if goal == "lead" or goal in ("carry", "fetch") and person:
            goal = "home"
        elif goal == "carry":
            goal = "fetch" if not to or PRONOUN.fullmatch(to) or same(to, giver) or not giver else "bring"
        if goal == "fetch" and number(thing)[0] != 1:
            goal = "gather"
    if hit := re.search(r"\s+for\s+(?P<who>(?:the\s+)?[\w' ]+)$", thing, re.I) if not giver else None:  # "kill the goblin chief for Captain Rolf"
        giver, thing = hit["who"].strip(), thing[:hit.start()]
    if not giver and to and goal in ("fetch", "gather", "home") and not PRONOUN.fullmatch(to):
        giver, to = to, ""
    to = "" if PRONOUN.fullmatch(to) or same(to, giver) else to
    giver = "" if NOBODY.fullmatch(giver) else giver
    if goal in ("fetch", "gather"):
        thing = re.sub(r"\s+back$", "", thing, flags=re.I)  # "wants the amulet back from the bandits"
        if number(thing)[0] == 1:
            goal = "fetch"
    many, name = number(thing) if thing else (1, "")
    if goal == "home" and to and giver and PRONOUN.fullmatch(name):  # "the guard asks you to escort him to Fort Elm": it is the guard who comes along
        name = bare(giver)
    whose = OWN.match(thing)
    if whose and giver and goal in ("fetch", "bring") and not whose[0].lower().startswith(("my", "our")):
        name = f"{bare(giver).split(':')[0].split(',')[0]}'s {name}"
    spot = spot.strip(" ,.")
    held = goal in ("fetch", "gather") and bool(spot) and not questlines.is_place(spot) and bool(re.search(rf"\bfrom\s+(?:the\s+|some\s+|an?\s+)?{re.escape(spot)}", text, re.I))
    return Quest(title, giver, goal, name, many, where.strip(" ,."), to.strip(" ,."), gold, xp, gives, after.strip(), level, says, free, spot, held)


def same(a, b):
    return bool(a and b) and bare(a).lower() == bare(b).lower()


def goal_of(rest, orders=False):
    """-> (goal, {what, where, to: words}), or None. orders: only what begins with what to do, for "Rolf wants the wolf dead" begins with who wants it"""
    rest = re.sub(rf"^{PLAYERS}", "", rest, count=1, flags=re.I)
    for goal, pattern in (("talk", TALK), ("kill", KILL), ("kill", DEAD), ("home", LEAD), ("gather", GATHER), ("carry", CARRY), ("fetch", FETCH), ("reach", REACH)):
        if not (orders and pattern is DEAD) and (hit := pattern.match(rest)):
            return ("lead" if pattern is LEAD else goal), {name: value for name, value in hit.groupdict().items() if name != "me"}
    return None
