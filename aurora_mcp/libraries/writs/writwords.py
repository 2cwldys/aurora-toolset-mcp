"""Writs as somebody says them: "Captain Rolf hands out writs: 10 goblins, 5 wolf pelts, for levels 1 to 10, three a day". A writ is a job for recurring gain: who took it, did it and was paid can take it again. Reads who hands
them out, each writ with its parts, levels, pay and rank, how many a player may take, and what the ranks are called. What is there of it in the module finds writing.py out. Library "writs"."""
import re
from typing import NamedTuple

import naming
import questlines
import questwords
from questwords import Q, bare, capital, number

NOUN = r"(?:(?P<kind>(?!(?:for|the|a|an|some|her|his|their)\b)[\w'-]+)\s+)?(?:writs?|bount(?:y|ies)|contracts?|jobs?|(?<=repeatable )(?:tasks?|quests?)|(?<=recurring )(?:tasks?|quests?)|(?<=daily )(?:tasks?|quests?))"
ANY_KIND = re.compile(r"(?:repeatable|recurring|daily|odd|small|new|more|other|good|honest|paid|guild|guard|hunting|mercenary)", re.I)  # "goblin jobs" are about goblins, and daily jobs about nothing
HANDS = re.compile(rf"^\s*(?:(?:please|now|and|also|then|let|make|have)\s+)*(?P<who>[^:;,]+?)\s+(?P<how>(?:also\s+)?(?:hands?|gives?)\s+out|(?:also\s+)?(?:offers?|has|posts?|gives?|deals?\s+in|pays?\s+for|keeps?))\s+"
                   rf"(?P<more>(?:(?:an?other|one more|some|new|more|the|a|these|many|\d+|two|three|four|five|six)\s+)*)(?P<noun>{NOUN})\b\s*(?:for\s+(?:the\s+)?(?:players?|adventurers?|party)\s*)?", re.I)
NAMED = re.compile(r"^(?P<is>(?i:an?|the)\s+[^:;,]+?)\s+(?:named|called|by the name of)\s+(?P<name>[A-Z][\w'’-]*(?:\s+(?:of\s+|the\s+)?[A-Z][\w'’-]*)*)$")  # a guard captain named Rolf
APART = re.compile(r"^(?P<lead>\s*(?:(?:please|now|and|also|then)\s+)*)(?P<name>(?:[Tt]he\s+)?[A-Z][\w'’-]*(?:\s+(?:of\s+|the\s+)?[A-Z][\w'’-]*)*),\s+(?P<is>(?i:an?|the)\s+[^:;,]+),\s+(?=(?:also\s+)?(?:hands?|gives?|offers?|has|posts?|deals?|pays?|keeps?)\b)")  # Old Hilda, a witch, hands out
SENTENCE, CLAUSE = re.compile(r"\s*(?:\n|\.(?=\s|$)|!(?=\s|$))\s*"), re.compile(r"\s*;\s*(?:and\s+)?")
LEVELS = re.compile(r"[\s,]*(?:\b(?:only\s+)?(?:for|from|at)\s+)?(?:\b(?:players?|characters?|heroes)\s+(?:of|from|at)\s+)?\blevels?\s+(?P<low>\d+)(?:\s*(?:to|-|–|until|up to|and)\s*(?P<high>\d+))?(?P<up>\s+(?:and (?:up|higher|above)|on(?:wards)?|or (?:higher|more))|\s*\+)?", re.I)
MANY = r"(?P<n>\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty)"
LIMIT = re.compile(rf"^(?:(?:at most|only|no more than|up to|each player may take|a player may take|players may take|everybody may take|they may take)\s+)*{MANY}\s*(?:of them|writs?|jobs?|contracts?|bount(?:y|ies))?\s*(?:at most\s*)?"
                   r"(?:(?:an?|per|each|every)\s+(?P<unit>day|hour|week|night)|(?:every|in|per|within)\s+(?P<k>\d+|two|three|four|six|eight|twelve)\s+(?P<units>hours?|days?))(?:\s+(?:each|for each player|at most))?$", re.I)
NO_LIMIT = re.compile(r"^(?:(?:with\s+)?no limit|without (?:a |any )?limit|as (?:many|often) as they (?:like|want)|(?:there is )?no limit(?: at all)?)$", re.I)
RANKS = re.compile(r"^(?:the\s+|with\s+the\s+)?ranks?(?:\s+(?:of|with|for)\s+[^:,]+?(?=\s+are\b|\s*:))?(?:\s+are(?:\s+(?:now\s+)?called)?)?\s*:?\s+(?P<names>.+)$", re.I)
RANK = re.compile(r"[\s,]*\b(?:[Oo]nly\s+)?[Ff]or\s+(?:an?\s+|the\s+|those of\s+)?(?:rank\s+(?P<n>\d+)|(?P<name>[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)?))(?:\s+(?:and (?:up|higher|above)|or (?:higher|better)|only|on(?:wards)?))?(?=\s*(?:,|$|\band\b|\bfor\b|\bonly\b))")
AND_JOB = re.compile(r"\s*,?\s*\band\s+(?=(?:then\s+)?(?:kill|slay|hunt|defeat|see|visit|explore|scout|look at|reach|find|bring|fetch|collect|gather|deliver)\b)", re.I)
SEE = re.compile(r"^(?:see|visit|explore|scout(?: out)?|look at|look around in|reach|go to|check|patrol|walk through|discover)\s+(?P<what>.+)$", re.I)
KILL = re.compile(r"^(?:kill|slay|hunt(?: down)?|defeat|destroy|get rid of|cull|fight|clear out)\s+(?P<what>.+)$", re.I)
DEAD = re.compile(r"^(?P<what>.+?)\s+(?:dead|killed|slain|defeated)$", re.I)
BRING = re.compile(r"^(?:bring(?: back)?|fetch|collect|gather|deliver|find|get|hand in|pick)\s+(?P<what>.+)$", re.I)
PART_OF = re.compile(r"\b(?:pelts?|hides?|furs?|skins?|ears?|heads?|tails?|teeth|tooth|fangs?|claws?|horns?|bones?|skulls?|hearts?|eyes?|feathers?|scales?|tongues?|tusks?|venom|glands?|webs?|wings?|meat|blood|badges?|banners?|insignia|seals?|scalps?)$", re.I)
TITLE = re.compile(rf"[\s,]*\b(?:called|named|titled)\s*{Q}|^\s*{Q}\s*:\s*", re.I)
ALL_OF_THEM = re.compile(r"[\s,]*\b(?:each|apiece|for each(?: of them)?|per writ|a piece)\s*$", re.I)
SAYS = re.compile(rf"\b(?:he|she|they)?\s*(?:greets?(?: with| them with)?|says?)\s*:?\s*{Q}", re.I)
LUCK = re.compile(rf"\s*\b(?:(?:in\s+)?one\s+(?:time\s+)?(?:in|out of|of)\s+{MANY}(?:\s+(?:times|cases))?|(?P<per>\d+)\s*(?:%|percent)(?:\s+of the time)?|(?P<now>now and then|sometimes|with luck|if they are lucky))\s*", re.I)
WITH = re.compile(r"[\s,]*(?:\b(?:and|with|plus)\s+)?(?:\b(?:they|he|she|it)\s+(?:gives?|gets?|pays?)\s+)?(?:\b(?:for|gives?|pays?|with|and)\s+)(?P<luck1>.*?)(?P<thing>(?:an?|the|some|their choice of|one of)\s+[^,;]+?)\s*$", re.I)
ONLY_THAT = re.compile(r"^\s*(?:(?:and|plus|with|gives?|pays?|for)\s+)+(?P<thing>(?:an?|the|some|their choice of|one of)\s+[^,;]+?)\s*$", re.I)  # a place of its own between commas: ", with a rare ring"
SMALL = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "twenty": 20}
USUAL_RANKS = ("Newcomer", "Proven", "Trusted", "Champion")
STEPS = (3, 10, 25, 50, 100, 200, 400)  # so many writs done make the next rank


class Part(NamedTuple):
    """One thing that has to be done"""
    goal: str        # kill, bring, see
    what: str = ""   # goblins, wolf pelts
    many: int = 1
    places: tuple = ()  # of "see": where to go. Of the others: only there


class Writ(NamedTuple):
    parts: tuple = ()
    title: str = ""
    low: int = 0     # 0: nobody said it
    high: int = 0
    gold: int = 0
    xp: int = 0
    gives: str = ""  # "a rare ring", "a healing potion"
    luck: int = 100
    rank: str = ""   # a number, or what the rank is called
    after: str = ""
    free: bool = False  # it pays nothing
    besides: bool = False  # "with a rare ring": that comes on top of gold and XP


class Order(NamedTuple):
    """All that one sentence says"""
    who: str = ""
    noun: str = "writs"
    writs: tuple = ()
    limit: tuple = ()  # (many, hours), (0, 0): as many as they like
    ranks: tuple = ()
    greets: str = ""
    lost: tuple = ()   # what nobody understood


def several(word):
    """goblin -> goblins, wolf -> wolves"""
    return next((f"{word[:-len(end)]}{ends}" for end, ends in (("wolf", "wolves"), ("thief", "thieves"), ("dwarf", "dwarves"), ("elf", "elves"), ("man", "men"), ("fly", "flies")) if word.endswith(end)), f"{word}{'es' * bool(re.search(r'(?:s|x|ch|sh)$', word)) or 's'}")


def small(words):
    return int(words) if words.isdigit() else SMALL.get(words.lower(), 0)


def listed(words):
    """"Recruit, Scout and Captain" -> its three names"""
    return tuple(one for one in (re.sub(r"^(?:and|then)\s+", "", it.strip(" \"'“”‘’."), flags=re.I) for it in re.split(r"\s*(?:,|>|\band then\b|\band\b|\bthen\b)\s*", words)) if one)


def limit_in(piece):
    """(many, hours of the game) or None"""
    if NO_LIMIT.match(piece):
        return 0, 0
    if not (hit := LIMIT.match(piece)):
        return None
    if hit["unit"]:
        return small(hit["n"]), {"day": 24, "night": 24, "hour": 1, "week": 168}[hit["unit"].lower()]
    return small(hit["n"]), small(hit["k"]) * (24 if hit["units"].lower().startswith("day") else 1)


def places_in(words, places):
    """"the Old Crypt, Fort Elm and the mine" -> their titles as far as there are such areas, and else the words"""
    found, left = [], words
    for title in sorted(places, key=len, reverse=True):
        short = re.sub(r"^the\s+", "", title, flags=re.I)
        if short and (hit := re.search(rf"(?<!\w)(?:the\s+)?{re.escape(short)}(?!\w)", left, re.I)):
            found.append((hit.start(), title))
            left = left[:hit.start()] + " " * len(hit[0]) + left[hit.end():]
    rest = [one for one in listed(left) if one.lower() not in ("the", "both", "all", "of", "them")]
    return tuple(title for _, title in sorted(found)), tuple(rest)


def part_in(words, places):
    """One thing to do -> Part, or None"""
    words = words.strip(" ,.;:")
    if hit := SEE.match(words):
        there, rest = places_in(hit["what"], places)
        return Part("see", "", len(there) or 1, (*there, *rest)) if there or rest else None
    words, where = questwords.placed(words, places)
    goal, what = next(((goal, hit["what"]) for goal, pattern in (("kill", KILL), ("kill", DEAD), ("bring", BRING)) if (hit := pattern.match(words))), ("", words))
    many, name = number(re.sub(r"^\s*(?:1|one)\s+(?=[A-Za-z])", "a ", what, flags=re.I))
    if not name or not re.search(r"[A-Za-z]{2}", name):
        return None
    if not goal:
        there, rest = places_in(words, places) if not where else ((), ())
        if there and not rest:  # "the three camps" by their names
            return Part("see", "", len(there), there)
        goal = "bring" if PART_OF.search(name) else ""  # "5 iron ingots" or "10 goblins": whoever knows the module knows which
    return Part(goal, name, many or 0, (where,) if where else ())


def writ_in(words, places, ranks=()):
    """One writ -> Writ, or None if it isn't one"""
    more, text = {}, f" {words.strip(' ,.;')} "
    if hit := TITLE.search(text):
        more["title"], text = next(one for one in hit.groups() if one), text[:hit.start()] + " " + text[hit.end():]
    if hit := questwords.AFTER.search(text):
        more["after"], text = hit["bare"] or next(one for one in hit.groups()[:3] if one), text[:hit.start()] + " " + text[hit.end():]
    if hit := LEVELS.search(text):
        low, high = int(hit["low"]), int(hit["high"] or 0)
        more |= {"low": max(1, min(low, high or low)), "high": min(40, max(low, high) if high else 40 if hit["up"] else low)}
        text = text[:hit.start()] + " " + text[hit.end():]
    if (hit := RANK.search(text)) and (hit["n"] or not ranks or any(naming.singular(hit["name"]).lower() == one.lower() or hit["name"].lower() == one.lower() for one in ranks)):
        more["rank"], text = hit["n"] or naming.singular(hit["name"]), text[:hit.start()] + " " + text[hit.end():]
    text = ALL_OF_THEM.sub("", text)
    text, gold, xp, gives, free = questwords.reward(" ".join(text.split()))
    more |= {"gold": gold, "xp": xp, "gives": gives, "free": free}
    if hit := LUCK.search(text):
        more["luck"] = int(hit["per"]) if hit["per"] else 20 if hit["now"] else max(1, round(100 / (small(hit["n"]) or 1)))
        text = text[:hit.start()] + " " + text[hit.end():]
        if not gives and not re.match(r"\s*(?:\d|kill|bring|see|visit|collect|gather|slay)", text, re.I):  # "one in five times a rare bow" is what the writs before it pay
            return Writ(gives=bare(text), **{name: value for name, value in more.items() if value and name != "gives"}) if re.search(r"\w", text) else Writ(luck=more["luck"])
    if not gives and (hit := ONLY_THAT.match(text)) and not naming.singular(bare(hit["thing"])).lower() in [one.lower() for one in ranks]:
        return Writ(gives=bare(hit["thing"]), besides=not re.match(r"\s*(?:for|gives?|pays?)\b", text, re.I), **{name: value for name, value in more.items() if value and name != "gives"})
    if not gives and (hit := WITH.search(f" {text}")) and (gold or xp or not re.match(r"\s*and\b", hit[0], re.I)) and not re.search(r"\b(?:kill|bring|see|visit)\b", hit["thing"], re.I) and hit.start() > 1:
        more["besides"] = not re.match(r"[\s,]*(?:for|gives?|pays?|(?:they|he|she|it)\s+(?:gives?|gets?|pays?))\b", hit[0], re.I)
        more["gives"], text = bare(hit["thing"]), f" {text}"[:hit.start()]
    parts = tuple(part for one in AND_JOB.split(text) if (part := part_in(one, places)))
    more = {name: value for name, value in more.items() if value}
    return Writ(parts, **more) if parts or more else None


def pieces(text):
    """A list of writs, cut at its commas. "10 goblins, 5 pelts and 3 ogres" are three, "kill 10 goblins and see the Old Crypt" is one"""
    held = re.sub(Q, lambda hit: re.sub(r"[,;.]", "\0", hit[0]), text)
    out = [one for one in re.split(r"\s*,\s*(?:and\s+)?", held) if one.strip()]
    if len(out) and not questwords.MONEY.search(out[-1]) and (hit := re.search(r"\s+and\s+(?=(?:\d+|an?|the|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty)\s)", out[-1])) and not re.search(r"\b(?:for|pays?|gives?|with)\b", out[-1][:hit.start()], re.I) and not SEE.match(out[-1].strip()):
        out[-1:] = [out[-1][:hit.start()], out[-1][hit.end():]]
    elif len(out) > 1 and (hit := AND_JOB.search(out[-1])):  # the last of several that all say what to do
        out[-1:] = [out[-1][:hit.start()], out[-1][hit.end():]]
    joined = []
    for one in out:  # the places of one writ have commas, too: "see the Old Crypt, Fort Elm and the mine"
        if joined and SEE.match(re.split(AND_JOB, joined[-1])[-1].strip()) and not re.match(r"\s*(?:\d|for\b|only\b|kill|bring|see|visit|explore)", one, re.I) and not LIMIT.match(one.strip()) and re.match(r"\s*(?:the\s+|and\s+)?[A-Z]", one):
            joined[-1] += f", {one}"
        else:
            joined.append(one)
    return [one.replace("\0", ",").strip() for one in joined]


def with_all(writs, more):
    """What stands in a place of its own holds for each writ before it that says nothing else: ", for levels 1 to 10" """
    def filled(one):
        said = {name: value for name, value in more._asdict().items() if name not in ("parts", "title") and value != Writ._field_defaults[name]}
        pays = one.gold or one.xp or one.free
        return one._replace(**{name: value for name, value in said.items() if getattr(one, name) == Writ._field_defaults[name] and not (pays and name in ("gold", "xp", "free")) and not (one.gives and name == "luck")})
    return [filled(one) for one in writs]


def read(what, places=(), ranks=()):
    """-> Order. places: the titles of the areas. ranks: what those of whoever hands them out are called already"""
    text, order, writs, lost, greets = " ".join(what.replace("…", "...").split()), Order(), [], [], ""
    if hit := SAYS.search(text):
        greets, text = next(one for one in hit.groups() if one), text[:hit.start()].rstrip(" ,") + text[hit.end():]
    about = ""
    if hit := APART.match(text):
        about, text = hit["is"], f"{hit['lead']}{hit['name']} {text[hit.end():]}"
    if hit := HANDS.match(text):
        noun = hit["noun"].lower().split()[-1]
        who = hit["who"].strip()
        if named := NAMED.match(who):
            about, who = named["is"], named["name"]
        order, text = order._replace(who=f"{who}: {about}" if about else who, noun={"bounty": "bounties"}.get(noun, noun if noun.endswith("s") else f"{noun}s")), text[hit.end():]
        if hit["kind"] and not ANY_KIND.fullmatch(hit["kind"]):
            writs.append(Writ((Part("kill", several(hit["kind"].lower()), 0),)))
    ranks = next((listed(found["names"]) for one in SENTENCE.split(text) if (found := RANKS.match(one.strip()))), ranks)
    limit, named, alone = (), (), None
    for sentence in SENTENCE.split(text):
        before = Writ()  # "for levels 6 to 10: kill 3 ogres"
        if hit := re.match(r"^(?P<head>[^:\"“]*?)\s*:\s*(?P<rest>.*)$", sentence):
            head = writ_in(hit["head"], places, ranks) if hit["head"].strip() else None
            if found := RANKS.match(sentence.strip()):
                named = listed(found["names"])
                continue
            if head and not head.parts:
                before, sentence = head, hit["rest"]
            elif not hit["head"].strip():
                sentence = hit["rest"]
        elif found := RANKS.match(sentence.strip()):
            named = listed(found["names"])
            continue
        every = []
        for clause in CLAUSE.split(sentence):
            here = []
            for piece in pieces(clause):
                if (found := limit_in(piece)) is not None:
                    limit = found
                    continue
                one = writ_in(piece, places, ranks)
                if one is None:
                    lost += [piece] if re.search(r"\w", piece) else []
                elif one.parts:
                    here.append(one)
                elif here:
                    here = with_all(here, one)
                elif every or writs:
                    every, writs = with_all(every, one), writs if every else with_all(writs, one)
                else:
                    before = with_all([before], one)[0]
            every += here
        writs += with_all(every, before)
        if not writs and before != Writ():  # "it pays 300 gold": of a writ that is there already
            alone = with_all([alone], before)[0] if alone else before
    writs = writs or ([alone] if alone else [])
    return order._replace(writs=tuple(writs), limit=limit, ranks=named, greets=greets, lost=tuple(lost))


def title_of(writ):
    """What a writ is called if nobody said it"""
    if writ.title:
        return writ.title
    first = writ.parts[0]
    where = f" of {questlines.goal_place(first.places[0])}" if first.goal != "see" and first.places else ""
    if first.goal == "see":
        return f"The Way to {questlines.goal_place(first.places[0])}" if len(first.places) == 1 else "A Round of the Land"
    return capital(f"{bare(first.what)}{where}")
