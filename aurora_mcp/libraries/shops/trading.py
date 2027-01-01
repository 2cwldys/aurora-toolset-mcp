"""What people say about a shop: who sells what, for which level, how dear, what is bought there. follow() reads from a word such as "sells" on and stops where something else begins, so a shop is heard in a
whole wish (forsale.py) by the same rules as in the sentence that make_shop gets (read). Which goods there are goods.py knows. Library "shops"."""
import itertools
import re
from typing import NamedTuple

import demands
import doing
import furniture
import goods
import naming
import reacting
import yardstick


class Offer(NamedTuple):
    who: str = ""         # "a blacksmith", "the smith", "Berta", "" if nobody was named or only "she"
    goods: tuple = ()     # [Good] that are sold from now on
    more: tuple = ()      # [Good] that come in besides
    less: tuple = ()      # [Good] that go out
    level: int = 0
    asks: int = 0         # so many percent of what a thing is worth
    times: float = 0.0    # or so many times as much as until now: "20 percent cheaper"
    pays: int | None = None     # percent of its worth, for what players bring. 0: nothing is bought
    gold: int | None = None     # that is all the gold there. -1: without end
    most: int | None = None     # no more than that for one thing
    stolen: bool | None = None  # stolen goods are bought, too
    only: tuple | None = None   # [Good]: nothing else is bought. (): everything is
    never: tuple = ()     # [Good]: these are not bought
    knows: int | None = None    # what it costs to have a thing identified. -1: nobody does that here
    each: int | None = None     # so many of each, 0: none of it ever runs out
    hours: str = ""       # when it is open: "8-18", or ALWAYS
    closes: bool = False  # nothing is sold any more
    lost: str = ""        # what else was said

    def said(self):
        """Whether anything was said about a shop at all"""
        return self._replace(who="", lost="") != Offer()


# ---- the words ---------------------------------------------------------------------------------------------------
N = r"(?:\d[\d.,]*)"
COINS = r"(?:\s*(?:gold(?:\s+(?:pieces?|coins?))?|gps?|coins?))"
PERCENT = r"\s*(?:%|percent|per\s?cent)"
ADVERBS = r"(?:(?:also|only|now|still|just|mostly|mainly|even|secretly|always|usually|sometimes|then|besides)\s+)*"
SELL = rf"(?:sells?|selling|(?:should|shall|must|will|can|may)\s+{ADVERBS}sell|vends?|peddl(?:es?|ing)|hawks?|deal(?:s|ing)?\s+(?:in|with)|trad(?:es?|ing)\s+(?:in|with)|stocks?)"
RELATIVE = r"(?:(?:who|that|which|where\s+(?:he|she|they|you|one|players?|the\s+[\w'-]+))\s+)"
HE = r"(?:he|she|they|it)"
# Where it begins: "who sells", "and sells", "selling", "the smith sells". The bare "sell" only behind several who do it: "a farmer who wants to sell his land" keeps no shop
BEGINS = re.compile(rf"(?:(?:,\s*)?\b(?:and|but)\s+)?(?:\b{RELATIVE})?\b{ADVERBS}(?P<does>{SELL})\b(?!\s*(?:$|[.;:!?\n]))", re.I)
SELL_ALONE = re.compile(r"(?:sell|vend|stock|hawk|peddle|deal\s+(?:in|with)|trade\s+(?:in|with))$", re.I)
SEVERAL = re.compile(rf"\b(?:{RELATIVE}|they\s+|let\s+[\w' -]{{1,40}}?\s+|(?:the|all|both|his|her|their|our)\s+(?:[\w'-]+\s+)?[\w'-]+(?:s|men|women)\s+){ADVERBS}$", re.I)
FOR_SALE = re.compile(rf"(?:(?:,\s*)?\b(?:and|but)\s+)?(?:\b{RELATIVE})?\b{ADVERBS}(?:with|has|have|having|offers?|offering|puts?|keeps?)\s+(?P<goods>[^.;:!?\n]{{2,120}}?)\s+(?:for|on|up\s+for)\s+sale\b", re.I)
SELLER = re.compile(r"\b(?P<who>(?:an?|the|two|three|four|some)\s+(?:[\w'-]+\s+){0,3}?(?:sellers?|vendors?|dealers?|traders?|merchants?|purveyors?|peddlers?|hawkers?))\s+(?:of|in|with)\s+(?!(?:an?|the)\s)(?=\w)", re.I)
A_SHOP = re.compile(r"\s*,?\s*\b(?:(?:who|that|and|now)\s+)*(?:has|have|with|keeps?|runs?|opens?|gets?|needs?|owns?)\s+(?:(?:an?|his|her|their|its|the|own|small|little|big|new|good)\s+)*(?:shop|store|stall)s?(?:\s+of\s+(?:his|her|their)\s+own)?\b", re.I)
NOT_SO = re.compile(r"\b(?:doesn't|does\s+not|don't|do\s+not|never|no\s+longer|won't|will\s+not|wants?\s+to|tries\s+to|has\s+to|used\s+to|to|not|can't|cannot|refuses\s+to|nobody|no\s+one)\s+(?:[\w'-]+ly\s+)?$", re.I)
TOLD = re.compile(r"\b(?:says?|tells?|telling|knows?|hears?|heard|believes?|thinks?|warns?|complain(?:s|ing)?|dreams?|ask(?:s|ing)?|wonders?|sings?|stor(?:y|ies)|rumou?rs?)\b[^.;!?\n_\ue200-\ue2ff]*\b(?:that|how|why|who|where|what|if|of|about)\b[^,.;:!?\n_\ue200-\ue2ff]*$", re.I)  # behind words in quotes, which are signs by then, somebody does something again
SAID = re.compile(r"\"[^\"]*\"|“[^”]*”|(?<!\w)'(?:[^']|(?<=\w)'(?=\w))*'(?!\w)")  # a guard may well say who sells what
# What is sold in a figure of speech, and what no shop has
NO_GOODS = re.compile(r"(?:(?:his|her|their|its|your|the|my|our|an?|some|old|own|all)\s+)*(?:souls?|bod(?:y|ies)|sel(?:f|ves)|himself|herself|themselves|itself|secrets?|informations?|lies|stor(?:y|ies)|tales?|rumou?rs?|news|gossip|dreams?|advice|tickets?|passages?|love|services?|votes?|titles?|"
                      r"land|houses?|farms?|ships?|children|people|prisoners?|protection|out|off|well|badly|anything|something|nothing|it|them|him|her|us|you|me|everyone|kingdoms?|friends?|famil(?:y|ies)|wi(?:fe|ves)|daughters?|sons?|countr(?:y|ies)|cit(?:y|ies)|towns?|forgiveness|hope|time)\b", re.I)
JOINT = re.compile(r"\s*(?:,\s*(?:(?P<last>and|or|plus|as\s+well\s+as)\s+|but\s+)?|(?:(?P<end>\band|\bor|\bplus|\bas\s+well\s+as|&)|\bbut|(?P<with>\bwith))\s+)", re.I)
BREAK = re.compile(r"\s*(?:[,.;:!?\n]|\b(?:and|or|but|plus|as\s+well\s+as|except)\b|&)|\s+(?:only(?=\s*(?:$|[,.;:!?\n]|\b(?:and|but|in|at|by|from|between|during|after|before|when|while)\b))|\d[\d.,]*\s*(?:%|per\s?cent\b)|(?:half(?=[\s-]price)|(?:twice|double)(?=\s+(?:the|as))|very|much|a\s+(?:bit|little)(?=\s+(?:cheap|dear|more))|in|at|on|near|behind|beside|by|(?<!protection )from|to|for|who|that|which|when|while|where|because|so|until|if|with|as|under|without|besides|too|again|here|there|now|than|out|away|off|back|"
                   r"cheap(?:ly|er)?|dear(?:ly|er)?|expensively|is|are|costs?|should|shall)\b)", re.I)
FOLK = r"(?:adventurers?|players?|travell?ers?|heroes|part(?:y|ies)|characters?|customers?|visitors?|strangers?|guests?|villagers|citizens|people|sailors|soldiers|children|every(?:body|one)|any(?:body|one)|whoever\s+[\w' ]+|you|the\s+rich|the\s+poor)"
FOR_FOLK = re.compile(rf"\s*\b(?:to|for)\s+(?:(?:the|all|any|every|an?|passing|rich|poor)\s+)*{FOLK}\b(?!\s+of\b)", re.I)
LEVEL = re.compile(rf"\s*,?\s*(?:\b(?:for|of|at|on|from|suited|suitable|fit(?:ting)?|good|right|meant|made)\s+)*(?:(?:an?|the|some)\s+)?(?:{FOLK}\s+)?(?:(?:of|at|on|around|about)\s+)*(?:{yardstick.A_LEVEL.pattern})(?:\s+{FOLK})?\b", re.I)
BY_CLAUSE = r"(?=\s*(?:$|[,.;:!?\n)]|\b(?:and|but|or|for|to|in|at|with|now|again)\b))"
PRICES = tuple((re.compile(rf"\s*,?\s*(?:{said}){BY_CLAUSE}", re.I), what) for said, what in (
    (r"(?:\bat|\bfor)\s+half\s+(?:(?:of\s+)?(?:the|its|their|his|her)\s+)?(?:usual\s+|normal\s+)?(?:prices?|costs?|value|worth|money)|\bhalf[- ]price|\bfor\s+half|\bhalf\s+(?:as\s+(?:dear|expensive)|the\s+price)|\bcosts?\s+(?:only\s+)?half(?:\s+(?:as\s+much|of\s+that|that))?", 0.5),
    (r"(?:(?:\bat|\bfor)\s+)?\b(?:twice|double|two\s+times)\s+(?:the\s+)?(?:usual\s+|normal\s+)?(?:prices?|costs?|value|worth)|\btwice\s+as\s+(?:dear|expensive)|\bcosts?\s+(?:twice|double)(?:\s+(?:as\s+much|that))?", 2.0),
    (r"(?:(?:\bat|\bfor)\s+)?\b(?:triple|three\s+times)\s+(?:the\s+)?(?:usual\s+|normal\s+)?(?:prices?|costs?|value|worth)|\bthree\s+times\s+as\s+(?:dear|expensive)", 3.0),
    (rf"(?:(?:\bat|\bfor|\bwith)\s+)?(?:an?\s+)?(?P<down>{N}){PERCENT}\s+(?:cheaper|off|less|discount|below\s+the\s+usual\s+price)", None), (rf"(?:(?:\bat|\bfor|\bwith)\s+)?(?P<up>{N}){PERCENT}\s+(?:dearer|more(?:\s+expensive)?|above\s+the\s+usual\s+price)", None),
    (rf"(?:\bat|\bfor)\s+(?P<asks>{N}){PERCENT}(?:\s+of\s+(?:the|its|their)\s+(?:usual\s+|normal\s+)?(?:prices?|worth|value|cost))?", None),
    (r"\b(?:very|really|dirt|extremely)\s+cheap(?:ly)?|(?:\bat|\bfor)\s+(?:very\s+low|tiny|ridiculous(?:ly\s+low)?)\s+prices?|\bfor\s+(?:next\s+to|almost)\s+nothing", 60),
    (r"\b(?:very|really|extremely|far\s+too|much\s+too)\s+(?:expensive(?:ly)?|dear(?:ly)?)|(?:\bat|\bfor)\s+(?:outrageous|exorbitant|very\s+high|insane|horrendous)\s+prices?", 300),
    (r"\bmuch\s+cheaper", 0.5), (r"\bmuch\s+(?:dearer|more\s+expensive)", 2.0), (r"\b(?:a\s+(?:bit|little)\s+)?cheaper", 0.8), (r"\b(?:a\s+(?:bit|little)\s+)?(?:dearer|more\s+expensive)", 1.25),
    (r"\bcheap(?:ly)?|(?:\bat|\bfor)\s+(?:an?\s+)?(?:low|good|small|fair|honest|friendly|reasonable)\s+prices?|\bfor\s+(?:little|small)\s+money", 100),
    (r"\bexpensive(?:ly)?|\bdear(?:ly)?|\boverpriced|(?:\bat|\bfor)\s+(?:an?\s+)?(?:high|steep|bad|unfair|big)\s+prices?|\bfor\s+(?:a\s+lot\s+of|much|big)\s+money|\btoo\s+(?:expensive|dear)", 200)))
STUFF = r"(?:goods|things?|items?|wares|stuff|loot|property)"
NEVER = r"(?:never|doesn't|does\s+not|don't|do\s+not|won't|will\s+not|can't|cannot)"
TERMS = tuple((re.compile(rf"\s*,?\s*(?:{said}){BY_CLAUSE}", re.I), name, value) for said, name, value in (
    (rf"\bbuys?\s+{ADVERBS}(?:back\s+)?stolen\s+{STUFF}(?:\s+as\s+well|\s+too)?|\b(?:asks?|with)\s+no\s+questions(?:\s+asked)?|\bnever\s+asks?\s+where\s+[\w' ]+?\s+(?:is|are|comes?|came)(?:\s+from)?", "stolen", True),
    (rf"\b(?:buys?\s+no|no|{NEVER}\s+buys?(?:\s+any)?)\s+stolen\s+{STUFF}", "stolen", False),
    (rf"\b(?:buys?\s+nothing(?:\s+back)?|pays?\s+nothing|{NEVER}\s+buys?(?:\s+(?:anything|things|back|from\s+players?))*)", "pays", 0),
    (r"\bbuys?\s+(?:back\s+)?(?:everything|anything|all\s+(?:kinds|sorts)\s+of\s+things)(?:\s+(?:back|you\s+have|players?\s+bring))?(?!\s*,?\s*(?:(?:but|save)\s+(?!(?:pays?|gives?|asks?|has|have|is|are|sells?|only|never|not|no|he|she|they|it|his|her|the|at|for)\b)|except|apart\s+from))", "only", ()),
    (rf"\bpays?\s+{ADVERBS}(?:about\s+)?(?P<n>{N}){PERCENT}(?:\s+of\s+(?:the|its|their|what)\s+[\w' ]+?)?", "pays", None),
    (rf"\bpays?\s+{ADVERBS}(?:about\s+)?half(?:\s+(?:the|of\s+the|of\s+its|its|of\s+their|their)\s+(?:prices?|worth|value))?", "pays", 50), (r"\bpays?\s+(?:the\s+full\s+(?:price|worth|value)|in\s+full)", "pays", 100),
    (r"\bpays?\s+(?:very\s+)?(?:well|(?:good|high|fair|decent|honest)\s+prices?|a\s+(?:lot|good\s+price|fair\s+price)|fairly|handsomely)", "pays", 60), (r"\bpays?\s+(?:very\s+)?(?:badly|poorly|little|(?:bad|low|poor)\s+prices?|a\s+(?:pittance|bad\s+price|low\s+price)|next\s+to\s+nothing)", "pays", 15),
    (rf"\b(?:pays?|gives?)\s+(?:(?:at\s+most|up\s+to|no\s+more\s+than|never\s+more\s+than|not\s+more\s+than|a\s+maximum\s+of|{N}\s+to)\s+)(?P<n>{N}){COINS}?(?:\s+(?:for\s+(?:one|an?|each|any(?:\s+one)?|a\s+single|every)\s+[\w-]+|each|apiece|a\s+piece))?", "most", None),
    (rf"\bbuys?\s+nothing\s+(?:dearer|worth\s+more|over|above|more\s+expensive)\s*(?:than\s+)?(?P<n>{N}){COINS}?", "most", None),
    (rf"(?:\b(?:has|have|with|owns?|keeps?|carries|carry|needs?|gets?)\s+)(?:(?:only|just|about|at\s+most|a\s+purse\s+of|a\s+chest\s+(?:with|of)|no\s+more\s+than)\s+)*(?P<n>{N}){COINS}(?:\s+(?:to\s+spend|to\s+buy(?:\s+with|\s+things)?|in\s+(?:the|his|her|their)\s+(?:till|chest|cash\s?box|shop|purse|pocket)|for\s+(?:buying|what\s+[\w' ]+)))?", "gold", None),
    (r"\b(?:has|have|with)\s+(?:unlimited|endless|infinite|enough|all\s+the)\s+(?:gold|money)", "gold", -1), (r"\b(?:has|have|with)\s+no\s+(?:gold|money)", "gold", 0),
    (rf"\bidentif(?:y|ies)\s+(?:[\w']+\s+){{0,4}}?for\s+(?P<n>{N}){COINS}?(?:\s+(?:each|apiece|a\s+piece|an?\s+[\w-]+))?", "knows", None), (r"\bidentif(?:y|ies)\s+(?:[\w']+\s+){0,4}?(?:for\s+(?:free|nothing)|free\s+of\s+charge)|\bidentif(?:y|ies)\s+(?:things?|items?|everything|what\s+[\w' ]+)", "knows", 0),
    (rf"\b{NEVER}\s+identif(?:y|ies)(?:\s+(?:anything|things?|items?|magic(?:al)?\s+(?:items?|things?)))?", "knows", -1),
    (r"\b(?:has\s+|have\s+|there\s+(?:is|are)\s+)?(?:only\s+|just\s+|exactly\s+)?(?P<word>one|two|three|four|five|six|ten|\d+)\s+of\s+(?:each|every|everything)(?:\s+(?:kind|thing|item|ware|sort|one))?", "each", None),
    (r"\b(?:never\s+runs?\s+out(?:\s+of\s+(?:anything|them|it|these|those|[\w']+))?|(?:has|have|with)\s+(?:endless|unlimited|an?\s+endless|an?\s+unlimited)\s+(?:stocks?|supply|supplies|numbers?|amounts?)|as\s+many\s+as\s+(?:you|players?|one|they|anybody)\s+(?:likes?|wants?)|without\s+end)", "each", 0)))
ALWAYS = "always"
OPEN = re.compile(rf"\s*,?\s*(?:(?:\b(?:the|his|her|their)\s+)?\b{reacting.SHOPS}\s+|\b{HE}\s+)?(?:\b(?:is|are|stays?|keeps?)\s+)?(?:(?P<always>\b(?:always|day\s+and\s+night)\s+open|\bopen\s+(?:always|day\s+and\s+night|(?:a)?round\s+the\s+clock|all\s+(?:day|the\s+time)(?:\s+long)?|at\s+all\s+(?:hours|times)))|"
                  rf"(?:\bonly\s+)?(?:\bopens?\s+)?(?:\bonly\s+)?(?:(?P<night>\b(?:at|by|during\s+the)\s+night|\bafter\s+dark)|(?P<day>\bby\s+day(?:light)?|\bduring\s+the\s+day)|\b{reacting.TIME})){BY_CLAUSE}", re.I)
OF_EACH = re.compile(r"\s*(?:only\s+|just\s+|exactly\s+)?(one|two|three|four|five|six|ten|\d+)\s+of\s+(?:each|every)\s+(?:(?:kind|sort|type)\s+of\s+)?(?=\w)", re.I)
OUT = re.compile(rf"\s*,?\s*(?:\b(?:and|but)\s+)?\b(?:no\s+longer\s+(?:sells?|has|have)|no\s+more|without(?:\s+any)?|except(?:\s+for)?|but\s+(?:no|not|without)|{NEVER}\s+sells?(?:\s+any)?|no|not\s+any|nor)\s+", re.I)
IN = re.compile(rf"{ADVERBS}(?P<never>\b{NEVER}\s+buys?(?:\s+any)?|\bbuys?\s+no|\bbuys?\s+(?:everything|anything|all(?:\s+things)?),?\s+(?:but|except(?:\s+for)?|apart\s+from|save(?:\s+for)?))\s+|{ADVERBS}\bbuys?\s+(?:only\s+|back\s+)*", re.I)
AND_SELLS = re.compile(rf"(?:{HE}\s+)?{ADVERBS}{SELL}\s+", re.I)


# ---- goods in a row ------------------------------------------------------------------------------------------------
LIKE = re.compile(r"\w*(?:swords?|axes?|hammers?|maces?|flails?|morningstars?|clubs?|spears?|halberds?|scythes?|tridents?|lances?|kukris?|kamas?|sickles?|rapiers?|scimitars?|katanas?|whips?|quarterstaff|quarterstaves|slings?|crossbows?|arrows?|bolts?|bullets?|darts?|shurikens?|"
                  r"shields?|bucklers?|mail|plates?|breastplates?|leathers?|hides?|bracers?|scroll|wand|ring|robe|cloak|belt|boots?)$", re.I)  # things of the game by their usual names, for whoever hears a wish and has no palette at hand
A_NAME = re.compile(r"(?:the\s+)?[A-Z][\w'-]+(?:\s+(?:of|the|and|[A-Z][\w'-]+))*$")
ONE_OF = re.compile(r"(?:an?|the|one|another)\s+", re.I)
DOES = re.compile(r"(?:never|always|often|(?!always)[a-z]*[^s\W]s)\s+\w")  # "repairs armor", "greets dwarves": what somebody does besides
JUST_HOW = re.compile(rf"(?:(?:{goods.NOTHING}|{goods.MAGIC}|{goods.PLAIN}|{goods.FINE})(?:\s+|$))+", re.I)  # "ordinary and magic swords" are both


def number(text):
    return int(re.sub(r"[.,](?=\d{3}(?!\d))", "", text).rstrip(".,").replace(",", ".").split(".")[0] or 0)


def as_goods(words, first, wares, own, surely=True):
    """What these words are as goods, or None if they are something else: "swords", "a magic ring". first: they stand right behind "sells", so what the game doesn't have is meant as goods, too: "lamp oil",
    unless surely is False"""
    words = words.strip(" ,.")
    if not words or NO_GOODS.fullmatch(words) or re.match(r"(?:no|not|nor|without)\s", words, re.I):
        return None
    if not first and ONE_OF.match(words) and not re.match(goods.SOME_OF, words, re.I) and furniture.spans(words.lower()):  # "an innkeeper who sells ale, a long table and a bag": who knows
        return None
    if one := goods.good(words, wares, own):
        return None if not first and one.title and DOES.match(f"{one.lost} it") else one  # "who sells swords and repairs armor"
    plainly = re.sub(rf"^(?:(?:{goods.NOTHING}|{goods.MAGIC}|{goods.PLAIN}|{goods.FINE}|an?)\s+)+", "", words, flags=re.I)
    if first and surely and (A_NAME.fullmatch(words) or len(plainly.split()) < 4 and not re.search(r"\b(?:is|are|has|have|was|were)\b", plainly)) or LIKE.fullmatch(plainly.split()[-1]) and not DOES.match(plainly):
        return goods.Good(words, "", lost=words)
    return None


def unknown(words):
    """Whether these words among goods can be goods that nobody here knows: a few, and nobody who stands there, no furniture and nothing that is done"""
    return (len(words.split()) < 4 and not ONE_OF.match(words) and not re.match(rf"(?:\d+|{'|'.join(naming.MORE)})\s", words, re.I) and not NO_GOODS.match(words) and not DOES.match(words)
            and (not re.search(r"\w(?:ing|ed)\b", words) or MADE_SO.fullmatch(words)) and not furniture.spans(words.lower().split()[-1]) and not somebody(words) and not re.search(rf"\b{FOLK}$", words, re.I))


def somebody(words):
    """Whether these words name a person, by the trades that goods.py and the library "life" know"""
    head = re.split(r"\b(?:who|that|with|in|of|at|by|from)\b", re.sub(r"^[^:]{1,40}:\s*", "", words), maxsplit=1)[0]
    return bool(goods.of_trade(head) or doing.trade_of(head)) or bool(re.search(r"\b(?:m[ae]n|wom[ae]n|boys?|girls?|elf|elves|dwarf|dwarves|halflings?|gnomes?|half-?orcs?|orcs?|goblins?|persons?|widows?|lad(?:y|ies)|sailors?)\b", head, re.I))


def piece(text, at, wares=(), own=()):
    """The words from here to where they can't be the name of some goods any more -> (they, where they end)"""
    start = at + len(text[at:]) - len(text[at:].lstrip())
    hit = BREAK.search(text, min(start + 1, len(text)))
    end = hit.start() if hit else len(text)
    for more in reversed([*itertools.islice(re.finditer(r"\s+[\w']+", text[end:]), 4)] if re.match(r"\s", text[end:]) else ()):  # "scrolls of protection from evil", "Gloves of Fire and Ice": a name goes on where a row of goods would end
        if not re.search(r"\b(?:and|or|but|of|the|an?|for|from|with|to|in|at|on|by)$", more[0], re.I) and goods.is_name(text[start:end + more.end()], wares, own):
            return text[start:end + more.end()], end + more.end()
    return text[start:end], end


ABOUT_IT = re.compile(r"\s+(?:is|are|costs?|should|shall)\b", re.I)  # "and everything is 20 percent cheaper" has no goods in it


MADE_SO = re.compile(r"[a-z]{2,}ed [a-z-]*[^\Ws]s")  # "dried frogs"
IS_DONE = re.compile(rf"(?:{demands.ACTS}|{demands.STANDS})(?:e?s)?", re.I)  # "sings", "dances"
KIND_OF = re.compile(r"(?!(?:give|tell|buy|sell|sing|have|make|offer|play|need|want|know|like|love|hate|do|see|hear|take|help|teach|fight|eat|drink|read|write|the|an?)\b)[a-z-]*[^\Ws] [a-z-]*[^\Ws]s", re.I)  # "lucky charms"


def listed(text, at, wares, own, first=True, surely=True):
    """A row of goods from here on -> (where it ends, [Good]). It ends where something else begins: "swords and shields and greets dwarves" """
    out, end, waiting, how, ands = [], at, [], False, 0
    while True:
        joint = JOINT.match(text, at) if out or waiting or how else None
        start = joint.end() if joint else at
        if (out or waiting or how) and (not joint or OUT.match(text, at)) or joint and joint["with"] or start >= len(text) or term(text, start, Offer()):
            break
        if (out or waiting or not first) and demands.ANOTHER_DOES.match(text, start):  # "bread, her son Pip carries flour sacks"
            break
        words, stop = piece(text, start, wares, own)
        if not words.strip() or ABOUT_IT.match(text, stop) or (out or not first) and re.fullmatch(r"(?:everything|all)(?:\s+(?:of\s+it|else|there))?", words, re.I) and re.match(r"\s+(?:at|for)\s", text[stop:]):
            break
        if JUST_HOW.fullmatch(words) and JOINT.match(text, stop):
            at, how = stop, True
            continue
        last = bool(joint and (joint["last"] or joint["end"]))
        ands += last
        closes = last and ands == 1 and len(out) + len(waiting) > 1 and not IS_DONE.fullmatch(words)  # "wool, cheese and charms" is one row, but "ale and bread and sings" is something else
        if one := as_goods(words, first and not out, wares, own, surely):
            out, end, waiting = [*out, *waiting, one], stop, []
        elif out and unknown(words):
            waiting.append(goods.Good(words, "", lost=words))  # the game has none, but it stands among goods: "swords, lamp oil and ropes"
            if last and (closes or not re.search(r"[^s\W]s$", words) or A_NAME.fullmatch(words) or KIND_OF.fullmatch(words)):  # and at the end of them: "ropes and lamp oil". "swords and sings" is something else
                out, end, waiting = [*out, *waiting], stop, []
        else:
            break
        at = stop
    return end, out


# ---- everything about one shop ------------------------------------------------------------------------------------------
def term(text, at, offer):
    """One term of a trade that stands here: "for level 5", "at half price", "pays 40 percent" -> (where it ends, the offer with it), or None"""
    if hit := LEVEL.match(text, at):
        return hit.end(), offer._replace(level=max(1, min(max(yardstick.levels_in(hit[0])), yardstick.HIGHEST)))
    for said, value in PRICES:
        if hit := said.match(text, at):
            had = hit.groupdict()
            if had.get("asks"):
                return hit.end(), offer._replace(asks=max(1, number(had["asks"])))
            value = 1 - number(had["down"]) / 100 if had.get("down") else 1 + number(had["up"]) / 100 if had.get("up") else value
            return hit.end(), offer._replace(times=max(0.01, value)) if isinstance(value, float) else offer._replace(asks=value)
    for said, name, value in TERMS:
        if hit := said.match(text, at):
            if value is None:
                value = number(hit["n"]) if "n" in hit.groupdict() else int(hit["word"]) if hit["word"].isdigit() else naming.MORE[hit["word"].lower()]
            return hit.end(), offer._replace(**{name: value})
    if hit := OPEN.match(text, at):
        return hit.end(), offer._replace(hours=ALWAYS if hit["always"] else "20-6" if hit["night"] else "6-20" if hit["day"] else reacting.span_of(hit))
    if hit := FOR_FOLK.match(text, at):
        return hit.end(), offer
    return None


def brought(offer, hit, some):
    """What players can sell there, after a match of IN. "Buys everything but armor" takes an earlier "buys only weapons" back"""
    if not hit["never"]:
        return offer._replace(only=(*(offer.only or ()), *some))
    return offer._replace(never=(*offer.never, *some), only=() if re.search(r"\b(?:every|any|all)", hit["never"], re.I) else offer.only)


def follow(text, at, offer=Offer(), wares=(), own=(), surely=True):
    """Reads on behind "sells" -> (where the words about the shop end, the offer). surely: see as_goods"""
    begun, bought = at, False
    while True:
        joint = JOINT.match(text, at)
        start = joint.end() if joint else at
        if hit := term(text, at, offer) or joint and term(text, start, offer):
            at, offer = hit
            continue
        if (hit := OUT.match(text, at)) and (found := listed(text, hit.end(), wares, own))[1]:
            at, offer = found[0], offer._replace(less=(*offer.less, *found[1]))
            continue
        if (hit := IN.match(text, start)) and (found := listed(text, hit.end(), wares, own))[1]:
            at, offer, bought = found[0], brought(offer, hit, found[1]), True
            continue
        if hit := OF_EACH.match(text, at):
            offer, at = offer._replace(each=int(hit[1]) if hit[1].isdigit() else naming.MORE[hit[1].lower()]), hit.end()
            begun = begun if offer.goods else at
        verb = AND_SELLS.match(text, start) if start > begun else None
        if verb or at == begun or joint and not joint["with"] and not bought:
            here = verb.end() if verb else at if at == begun else start
            end, some = listed(text, here, wares, own, bool(verb) or at == begun, surely)
            if some:
                at, bought, offer = end, False, offer._replace(goods=(*offer.goods, *some))
                continue
        return at, offer


class Start(NamedTuple):
    start: int     # where the words about a shop begin
    at: int        # where begins what is sold
    who: str = ""  # whose it is, if that is somebody who is there already: "the smith", "Berta", "she"


DEFINITE = re.compile(rf"(?:^|[.;:!?\n,]\s*|\b(?i:and|but|while|where|then|let)\s+)(?P<who>(?i:the|his|her|their|our|my|both|all)\s+(?:(?!(?:who|that|which|and|with|where|an?)\b)[\w'-]+\s+){{1,6}}?|(?:(?i:old|young|little|big|blind|fat|mad|poor)\s+)?(?!(?:And|But|The|An?|His|Her|Their|Our|Two|Three|Four|Some)\b)[A-Z][\w'-]+\s+(?:(?:the\s+)?[A-Z][\w'-]+\s+)?"
                      rf"|(?i:{HE})\s+)(?P<adverbs>{ADVERBS})$")


def begun(text):
    """[Start] of all that is said about shops in these words"""
    masked, out = SAID.sub(lambda said: "_" * len(said[0]), text), []
    for hit in BEGINS.finditer(masked):
        before = masked[:hit.start("does")]
        clause = before[max(before.rfind(sign) for sign in ".;!?\n") + 1:]
        if NOT_SO.search(before) or TOLD.search(clause) or SELL_ALONE.match(hit["does"]) and not SEVERAL.search(before):
            continue
        known = DEFINITE.search(before) if not re.search(rf"\b{RELATIVE}{ADVERBS}$", before, re.I) else None
        out.append(Start(known.start("who"), hit.end("does"), known["who"].strip()) if known else Start(hit.start() + len(hit[0]) - len(re.sub(r"^\s*,?\s*(?:(?:and|but)\s+)?", "", hit[0], flags=re.I)), hit.end("does")))
    return out


# ---- the sentence that make_shop gets ------------------------------------------------------------------------------------
ASKS = re.compile(r"^\s*(?:(?:and|please)\s+)*(?:what|which|who|how|does|do|is|are|list|show|tell|look|check)\b|\?\s*$", re.I)
CLOSES = re.compile(r"\b(?:close|remove|delete|take\s+away|get\s+rid\s+of|shut)\s+(?:down\s+)?(?:(?P<who>(?:(?:the|his|her|their|this|that)\s+)?[\w' -]{2,40}?)(?:'s?|s')\s+)?(?:(?:the|his|her|their|this|that|its)\s+)?(?:shop|store)s?(?:\s+of\s+(?P<whose>[^.;]+))?|"
                    rf"\b(?:sells?\s+nothing(?:\s+(?:any\s?more|now|at\s+all))?|(?:{NEVER}|no\s+longer)\s+sells?\s+(?:anything|things?)(?:\s+any\s?more)?|(?:has|keeps?|have)\s+no\s+(?:shop|store)(?:\s+any\s?more)?|no\s+longer\s+(?:has|keeps?)\s+a\s+(?:shop|store))\b", re.I)
SHOP_OF = re.compile(r"(?:\b(?:to|from|in|into|out\s+of|at|of|for)\s+)?\b(?P<who>(?:the|his|her|their|our|an?)\s+[\w' -]{2,40}?|[A-Z][\w-]+(?:\s+[A-Z][\w-]+)?)(?:'s?|s')\s+(?:shop|store|stock|wares|shelves|goods|inventory|prices?)\b")
THE_SHOP = re.compile(r"(?:\b(?:to|from|in|into|out\s+of|at|of|for)\s+)?\b(?:the|this|that|her|his|their|its)\s+(?:shop|store|stock|wares|shelves|goods|inventory|prices?)\b(?:\s+of\s+(?P<who>(?:the|an?)\s+[\w' -]{2,40}?|[A-Z][\w-]+)(?=\s*(?:$|[,.:;])))?", re.I)
ADD = re.compile(r"\b(?:now\s+|also\s+|besides\s+)*(?:add|puts?|place|bring(?:\s+in)?|also|besides|has|have|gets?|needs?|stocks?|gives?\s+(?:him|her|them|it))\s+(?:also\s+|now\s+|more\s+)*", re.I)
TAKE = re.compile(rf"\b(?:take|remove|delete|throw|drop|leave|no\s+longer\s+(?:sells?|has|have)|sells?\s+no(?:\s+more)?|(?:{NEVER}|shall\s+not|should\s+not|shouldn't)\s+(?:also\s+)?sells?|no\s+more|no|without)\s+(?:away\s+|out\s+)?(?:any\s+|the\s+)?", re.I)
ALSO = re.compile(r"\b(?:also|besides|as\s+well|too|in\s+addition)\b", re.I)
TAIL = re.compile(r"\s*,?\s*\b(?:only|too|as\s+well|also|besides|now|again|from\s+now\s+on|here|there|out|away|off|in(?=\s*(?:$|[,.;])))\b", re.I)
WORD = re.compile(r"(?<![\w'])(?=\w)")
NOT_READ = re.compile(rf"\s*,?\s*\b(?:(?:and|but|who|that|which)\s+)*{ADVERBS}{SELL}\b", re.I)
SPOKEN = 0xE200  # stands for the first of what somebody says while the rest is read


def read(words, wares=(), own=()):
    """The whole sentence that make_shop gets -> an Offer. What is about no shop in it is who keeps it: "a stout blacksmith in an apron who sells weapons and armor" """
    quotes = []
    text = SAID.sub(lambda said: quotes.append(said[0]) or chr(SPOKEN + len(quotes) - 1), " ".join(str(words).replace("’", "'").split()).strip(" ."))
    whole = lambda said: re.sub(r"[\ue200-\ue2ff]", lambda hit: quotes[ord(hit[0]) - SPOKEN], said)
    if hit := CLOSES.search(text):
        return Offer(who=whole(keeper(hit["who"] or hit["whose"] or text[:hit.start()])), closes=True)
    offer, used, who = Offer(), [], ""
    for one in begun(text) or [Start(hit.start(), hit.end()) for hit in [re.search(r"\b(?:to\s+)?sell\b(?=\s+\w)", text, re.I)] if hit and not re.search(rf"\b(?:{NEVER}|no\s+longer|not)\s+(?:also\s+)?$", text[:hit.start()], re.I)]:
        if used and one.start < used[-1][1]:
            continue
        end, found = follow(text, one.at, Offer(), wares, own)
        tail = TAIL.match(text, end)
        if found.goods and (ALSO.search(text[one.start:one.at]) or tail and ALSO.search(tail[0])):  # "she also sells rings" and "she sells rings, too": the rest stays
            found = found._replace(more=found.goods, goods=())
        offer, who = joined(offer, found), who or one.who
        used.append((one.start, tail.end() if tail else end))
    for hit in [] if used else [*SELLER.finditer(text)]:
        end, some = listed(text, hit.end(), wares, own, surely=False)
        if some:
            offer = offer._replace(goods=(*offer.goods, *some))
            used.append((hit.end("who"), end))
    rest = without(text, used)
    if not used and (hit := FOR_SALE.search(rest)) and (some := listed(rest, hit.start("goods"), wares, own)[1]):
        offer, rest = offer._replace(goods=tuple(some)), without(rest, [hit.span()])
        used.append(hit.span())
    rest, offer = everywhere(rest, offer)
    if used:  # "the smith never buys potions and sells swords"
        rest, more = scattered(rest, (IN,), wares, own)
    else:
        rest, more, who = changes(rest, wares, own)
    offer = joined(offer, more)
    rest = without(rest, [hit.span() for hit in A_SHOP.finditer(rest)])
    if who and not NOBODY.fullmatch(who):
        return offer._replace(who=whole(keeper(who)), lost=whole("" if NOTHING.fullmatch(rest) else rest.strip(" ,.;:")))
    if hit := NOT_READ.search(rest):  # what wasn't understood is said, and is no part of a name
        rest, offer = rest[:hit.start()], offer._replace(lost=whole(rest[hit.start():].strip(" ,.;:")))
    return offer._replace(who=whole(keeper(rest)))


def everywhere(text, offer):
    """Takes out the terms of the trade wherever they stand: "for level 5, a smith who pays half" -> (the rest, the offer)"""
    at = 0
    while at < len(text):
        hit = term(text, at, offer) if at == 0 or not re.match(r"[\w']", text[at - 1]) else None
        if not hit or hit[1].hours != offer.hours and "open" not in text[at:hit[0]].lower() and (at or text[hit[0]:].strip(" ,.")):  # "and sleeps at night" is about somebody, "from 8 to 18" alone isn't
            at += 1
            continue
        end, offer = hit
        if re.match(BY_CLAUSE, text[end:]) or not LEVEL.match(text, at):  # "a level 5 blacksmith" keeps his level
            text = without(text, [(at, end)])
            at = 0
        else:
            at = end
    return text, offer


def changes(text, wares, own):
    """A sentence without "sells": "add ten healing potions to the smith's shop", "no scrolls", or only goods: "swords and shields" -> (what is left of it, an Offer, who keeps the shop)"""
    who = ""
    if hit := SHOP_OF.search(text) or THE_SHOP.search(text):
        who = hit["who"] or ""
        text = re.sub(r"^(?:\s*(?:is|are|has|have|gets?|needs?|now|should|shall|be|:|,)(?=\W|$))+\s*(?=\S)", "", without(text, [hit.span()])) if hit.start() < 3 else without(text, [hit.span()])
    end, plainly = follow(text, 0, Offer(), wares, own, surely=False)
    plainly = plainly if (plainly.goods or plainly.less) and not TAIL.sub("", text[end:]).strip(" ,.:") else None  # nothing but goods stands there
    if plainly and not any(one.lost for one in plainly.goods if one.title):
        return "", plainly, who
    rest, offer = scattered(text, (TAKE, ADD, IN), wares, own)
    return ("", plainly, who) if plainly and rest == text else (rest, offer, who)


def scattered(text, patterns, wares, own):
    """Goods that come, go or are bought, wherever that stands: "add ten healing potions", "never buys scrolls" -> (what is left of it, an Offer)"""
    offer, used, at = Offer(), [], 0
    while hit := min(filter(None, (one.match(text, n.start()) for n in WORD.finditer(text, at) for one in patterns)), key=lambda one: (one.start(), -one.end()), default=None):
        end, some = listed(text, hit.end(), wares, own, surely=hit.re is ADD and hit[0].split()[0].lower() in ("add", "put", "place", "bring"))
        if some:
            name = "less" if hit.re is TAKE else "more"
            offer = brought(offer, hit, some) if hit.re is IN else offer._replace(**{name: (*getattr(offer, name), *some)})
            tail = TAIL.match(text, end)
            end = tail.end() if tail else end
            used.append((hit.start(), end))
        at = max(end, hit.end())
    return without(text, used), offer


def joined(one, other):
    """Two parts of what somebody said. Where they differ the later one counts"""
    none = Offer()._asdict()
    out = {name: (*a, *b) if name in ("goods", "more", "less", "never") else a if b == none[name] and type(b) is type(none[name]) else b for (name, a), b in zip(one._asdict().items(), other)}
    return Offer(**out)


AND_FIRST = re.compile(r"^(?:and|but)\s+", re.I)
WHO_FIRST = re.compile(r"\s*,?\s*(who|that|which)\s", re.I)


def without(text, used):
    """A text without these spans. Of "a smith who sells swords and repairs armor" is left "a smith who repairs armor" """
    for start, end in sorted(used, reverse=True):
        after = text[end:].lstrip(" ,")
        if (who := WHO_FIRST.match(text, start, end)) and AND_FIRST.match(after) and DOES.match(rest := AND_FIRST.sub("", after)):
            after = f"{who[1]} {rest}"
        before = re.sub(rf"(?:\s*,?\s*\b(?:and|but|who|that|which|{'to|' * (not after)}now))*[\s,]*$", "", text[:start], flags=re.I)
        text = f"{before} {after if before else AND_FIRST.sub('', after)}".strip()
    return text


NOBODY = re.compile(rf"(?:{HE}|him|her|them|here|there|this|that|somebody|someone|everything|all|prices?|the\s+prices?|the\s+(?:shop|store))?", re.I)
AROUND = r"please|now|then|and|but|let|make|give|to|from|of|for|is|are|has|have|who|that|which|shall|should|can|will|also|sell|be|it|must|want|i|we|would|like"


NOTHING = re.compile(rf"(?:[\s,.;:]|\b(?:{AROUND}|everything|it\s+all|all\s+of\s+it|(?:all\s+)?(?:the|his|her|their|its)\s+(?:prices?|goods|wares|things)|prices?)\b)*", re.I)


def keeper(rest):
    """Who keeps the shop, by what is left of the sentence"""
    text = " ".join(THE_SHOP.sub(lambda hit: hit["who"] or "", SHOP_OF.sub(lambda hit: hit["who"], rest)).split()).strip(" ,.:;")
    text = re.sub(rf"^(?:(?:{AROUND})\s+)+", "", text, flags=re.I)
    text = re.sub(r"'s?$", "", re.sub(rf"(?:\s+(?:{AROUND}))+$|^(?:{AROUND})$", "", text, flags=re.I).strip(" ,.:;"))
    return "" if NOBODY.fullmatch(text) else text
