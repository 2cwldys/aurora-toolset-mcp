"""What somebody says of an ambush, a nest or waves of enemies -> who comes, how many, from where and when. Only their words: whom these mean in this module foes.py finds out, and which spots lairs.py.
A new word is one more line in a table here. What nobody understands is kept in lost, for the answer has to name it. Library "encounters"."""
import re
from typing import NamedTuple

import naming
import yardstick


class Group(NamedTuple):
    who: str = ""      # in their words, without number, place and time: "goblin archers". "": the same as those before
    many: int = 0      # 0: nobody said
    where: str = ""    # where they come from: "behind the rocks". "": out of sight
    when: str = ""     # "": at once. "dead": when all before them are. "after": some seconds later. "alarm": when one is raised. "dies": when what is dead. "used", "taken", "broken": when somebody does that to what
    seconds: int = 0
    what: str = ""
    says: str = ""     # what the first of them calls
    boss: bool = False
    maybe: bool = False  # it was only a part of a sentence, "with arrows": if nobody is called so, it was about something else


class Said(NamedTuple):
    groups: tuple = ()
    place: str = ""    # where people walk into it: "at the bridge"
    only: str = ""     # "night", "day", "rain", "snow", or the hours "22-4". Several with a space between
    again: int | None = None  # seconds until all of it begins once more, 0 never, -1 with every night (or whatever "only" says). None: nobody said
    every: int = 0     # seconds from one group to the same one once more, however many are left
    until: str = ""    # what has to be gone to end that: "the nest"
    most: int = 0      # never more of them at once
    stronger: bool = False  # each group more than the one before
    shift: int = 0     # levels above or below a fair fight
    level: int = 0
    party: int = yardstick.PARTY
    gone: str = ""     # what shall be taken away: "the ambush at the bridge"
    lost: tuple = ()   # what nobody here understands


# ---- numbers and times -----------------------------------------------------------------------------------
COUNTS = naming.MORE | {"thirty": 30, "forty": 40, "fifty": 50, "half a dozen": 6, "a handful of": 3, "many": 8, "lots of": 8, "a lot of": 8, "tons of": 10, "a couple": 2, "one or two": 2, "two or three": 3,
                        "three or four": 4, "a single": 1, "a lone": 1, "single": 1, "lone": 1, "another": 1, "the": 0, "no": 0}
COUNTS.pop("a stack of", None), COUNTS.pop("a pile of", None)
GROUPS = {"pair": 2, "couple": 2, "trio": 3, "patrol": 3, "handful": 3, "group": 4, "bunch": 4, "squad": 4, "party": 4, "team": 4, "pack": 5, "band": 5, "gang": 5, "flock": 5, "troop": 6, "warband": 6, "nest": 4, "den": 4,
          "swarm": 8, "crowd": 8, "mob": 8, "horde": 10, "army": 10, "host": 10, "legion": 12, "dozen": 12}
N = rf"(?:\d{{1,3}}|{'|'.join(sorted((re.escape(word) for word in COUNTS if word not in ('the', 'no')), key=len, reverse=True))})"
TIMES = {"half an": 0.5, "half a": 0.5, "a": 1, "an": 1, "one": 1, "a couple of": 2, "a couple": 2, "a few": 3, "several": 5, "some": 5} | {word: many for word, many in COUNTS.items() if many > 1 and " " not in word and word not in ("some", "several")}
UNITS = {"s": 1, "m": 60, "h": 3600}
ROUGH = r"(?:(?:like|about|around|roughly|maybe|say|just|only|another|at least|approximately|ca\.?)\s+)*"
TIME = rf"{ROUGH}(?P<n>\d+(?:\.\d+)?|{'|'.join(sorted(map(re.escape, TIMES), key=len, reverse=True))})?\s*-?\s*(?P<unit>s(?:ec(?:ond)?s?)?|m(?:in(?:ute)?s?)?|h(?:(?:ou)?rs?)?)\b(?P<half>\s+and\s+a\s+half)?"
A_WHILE = r"(?:(?:quite\s+)?a\s+(?:while|bit|time|moment)|some\s+time)"
LATER = {"again": 600, "group": 20}  # what "after a while" is


def number(word):
    word = " ".join(word.lower().split())
    return int(word) if word.isdigit() else COUNTS.get(word, 0)


def seconds(hit):
    many = (hit["n"] or "1").lower()
    many = float(many) if many[0].isdigit() else TIMES[" ".join(many.split())]
    return max(1, round((many + 0.5 * bool(hit["half"])) * UNITS[hit["unit"][0].lower()]))


# ---- what is said about all of it --------------------------------------------------------------------------
AT_ONCE = r"(?:at\s+(?:once|a\s+time|the\s+same\s+time|one\s+time|any\s+(?:one\s+)?time)|together|(?:in\s+)?total)"
THEY = r"(?:(?:that|which|who|and|but|they|it|these|those|will|would|should|can|must|to|also|always|keeps?|then|only|just|make|them|sure|so)\s+)*"
BACK = rf"{THEY}(?:(?:comes?|coming|came|are|is|be|gets?|rises?|pops?)\s+back|return(?:s|ing)?|re-?spawn(?:s|ing|ed)?|re-?set(?:s|ting)?|re-?appear(?:s|ing)?|repeat(?:s|ing)?|(?:comes?|spawns?|appears?|attacks?|rises?)\s+again|again)(?:\s+again)?"
NEVER = re.compile(rf"\b{THEY}(?:never|do(?:es)?n't|do(?:es)? not|won't|not|no)\s+(?:comes?\s+back|return|re-?spawn(?:s|ing)?|again)\b|(?<!\bat )\b(?:only\s+|just\s+)?once(?=\s*(?:$|[,.;!]|and\b|but\b))|\bone\s+time\s+only\b", re.I)
AGAIN = (re.compile(rf"\b{BACK}(?:\s+(?:after|every|each|in|within|once(?:\s+an)?)(?=\s))?\s+{TIME}(?:\s+later)?", re.I), re.compile(rf"\b(?:after|every|each|in)\s+{TIME}\s+{BACK}\b", re.I),
         re.compile(rf"\b{BACK}(?:\s+(?:after|in)\s+{A_WHILE}|\s+later)?(?!\w)", re.I))
EVERY = re.compile(rf"\b(?:every|each)\s+{TIME}", re.I)
UNTIL = re.compile(r"\b(?:until|till|as\s+long\s+as|while)\s+(?:(?:somebody|someone|the\s+(?:party|players?|heroes)|you|we|they|i)\s+(?:destroys?|breaks?|smash(?:es)?|burns?|kills?|closes?)\s+(?P<a>(?:the|a|an|its|their|this|that)\s+[\w' -]+?)"
                   r"|(?P<b>(?:the|a|an|its|their|this|that)\s+[\w' -]+?)\s+(?:(?:is|are|gets?|has\s+been)\s+(?:destroyed|broken|smashed|gone|burn(?:ed|t)|killed|dead|closed|intact|there|standing|alive|open)|stands?|lives?|exists?|burns?|remains?))(?=\s*(?:$|[,.;!]|and\b|but\b))", re.I)
LIMIT = re.compile(rf"\b(?:limit|keep|cap|restrict)(?:s|ed)?\s+(?:the\s+)?(?:(?:number|count|amount)s?\s+of\s+)?(?P<who>(?!it\b|them\b)[\w' -]+?)(?:\s+(?:count|numbers?|amounts?))?(?P<where>\s+(?:in|on|at|near)\s+(?:the|this|our)\s+[\w' -]+?)?"
                   rf"\s+(?:to|at|under|below)\s+(?:(?:just|only|about)\s+)*(?P<n>{N})(?:\s+big\s+guy)?(?:\s+(?:max(?:imum)?|{AT_ONCE}))?\b", re.I)
MOST = tuple(re.compile(said, re.I) for said in (
    rf"\b{THEY}(?:there\s+)?(?:(?:are|is|be)\s+)?(?:never|not|no)\s+more\s+than\s+(?P<n>{N})\b(?:\s+(?:of\s+(?:them|those|these)|enem(?:y|ies)|creatures?|monsters?)\b)?(?:\s+{AT_ONCE})?",
    rf"\b(?:but\s+|with\s+|like\s+|and\s+)*(?:at\s+most|up\s+to|max(?:imum)?\.?(?:\s+of)?|an?\s+(?:max(?:imum)?|(?:enemy\s+)?limit)\s+of)\s+(?P<n>{N})\b(?:\s+of\s+(?:them|those))?(?:\s+{AT_ONCE})?",
    rf"\b(?:just\s+|only\s+)?(?P<n>{N})\s+(?:(?:of\s+them\s+)?(?:max(?:imum)?|at\s+most)\b|(?:of\s+them\s+)?at\s+(?:once|a\s+time|the\s+same\s+time)\b)(?:\s+{AT_ONCE})?",
    rf"\blimit(?:s|ed)?\s+(?:(?:it|them|that|this)\s+)?(?:to|at)\s+(?:(?:just|only)\s+)*(?P<n>{N})\b(?:\s+(?:max(?:imum)?|{AT_ONCE}))?"))
TOTAL = re.compile(rf"\b{THEY}(?:there\s+(?:are|should\s+be)\s+)?{ROUGH}(?P<n>{N})\s+(?:of\s+them(?:\s+(?:in\s+)?(?:total|all\s+together|altogether|in\s+all))?|in\s+(?:total|all)|altogether|all\s+together)\b", re.I)
STRONGER = re.compile(r"\b(?:(?:and|but|that|which|who|they|each|every|the|one|wave|group|time|of|them|is|are|gets?|getting|becom(?:es?|ing)|grows?|growing|a|bit|little|always|with|then)\s+)*(?:stronger|harder|tougher|deadlier|more\s+(?:dangerous|difficult))"
                      r"(?:\s+(?:(?:each|every)\s+(?:time|wave|round)|than\s+(?:the\s+)?(?:last|one\s+before|previous|before)(?:\s+(?:one|wave))?|with\s+(?:each|every)\s+(?:wave|time|round)|and\s+(?:stronger|harder|tougher)|from\s+(?:wave|time)\s+to\s+(?:wave|time)))*", re.I)
TOO = ((-2, re.compile(r"\b(?:(?:and|but|that|they|is|are|it|a|bit|little|much|far|still|now|make|get|gets)\s+)*(?:easier|weaker|less\s+(?:hard|difficult|dangerous|deadly)|too\s+(?:hard|strong|difficult|dangerous|deadly|tough))\b(?!\s+(?:to|for\s+them\s+to)\b)", re.I)),
       (2, re.compile(r"\b(?:(?:and|but|that|they|is|are|it|a|bit|little|much|far|still|now)\s+)*too\s+(?:easy|weak|simple|boring)\b", re.I)))
SEA = r"(?!\s+(?:of|on|from)\s+the\s+(?:sea|ocean|lake|water|shore|beach))"  # those waves are water
WAVES = re.compile(rf"\bwave\s+(?:after|upon)\s+wave(?:\s+of)?\b|\b(?:in\s+|with\s+|as\s+)?(?:(?P<n>{N})\s+)?(?:(?:big|small|separate|different|enemy)\s+)?(?:waves?|rounds){SEA}\b{SEA}(?:\s+(?:of|with))?", re.I)
PAUSE = re.compile(rf"\b(?:(?:and|with|every|each)\s+)*(?:(?:a|an)\s+(?:break|pause|delay|gap)\s+of\s+)?{TIME}\s+(?:in\s+between|between|apart|after\s+(?:each|one\s+an)other)(?:\s+(?:them|each(?:\s+(?:one|wave|group|of\s+them))?|(?:the\s+)?(?:waves|groups|two)))?", re.I)
# Which of several: "the first wave is four goblins, the second two ogres". The mark stands between them then
NEXT = "\ue0ff"
ORDER = re.compile(rf"\b(?:and\s+|then\s+)*(?:the|a|in\s+the|for\s+the|as\s+the)\s+(?P<which>first|second|third|fourth|fifth|sixth|next|last|final)\s*(?:(?:waves?|groups?|rounds?|ones?)\s*(?:(?:is|are|has|have|brings?|consists?\s+of|of|with|comes?\s+with)\b|:)?|(?=\s(?:{N}|an?)\s))", re.I)
ONCE = r"(?:(?:only|just|but|and|always|them|it|that|so|make|happen|happens)\s+)*"
A_TIME = {
    "rain": rf"{ONCE}(?:(?:when|if|while|during|in)\s+(?:it(?:'s|\s+is)?\s+rain(?:s|ing)|(?:the\s+|a\s+)?(?:rain(?:y\s+weather)?|storms?|stormy\s+weather)|raining)(?:\s+only)?|(?:stormy|rainy)(?=\s+(?:nights?|days?)))",
    "night": rf"{ONCE}(?:(?:at|by|during|in|through)\s+(?:the\s+)?(?:nights?(?:[- ]?times?)?|dark(?:ness)?(?:\s+hours)?|hours\s+of\s+darkness)|(?:after|from)\s+(?:dark|sunset|nightfall)|(?:when|once|while|as\s+soon\s+as)\s+(?:it(?:'s|\s+is|\s+gets|\s+turns)\s+(?:dark|night)"
             rf"|night\s+falls|the\s+sun\s+(?:is\s+down|sets|goes\s+down|has\s+set))|night[- ]?time|nightly|(?:every|each)\s+night|nights)(?:\s+(?:time\s+)?only)?",
    "day": rf"{ONCE}(?:(?:at|by|during|in|through)\s+(?:the\s+)?(?:day(?:[- ]?time|s|light)?(?:\s+time|\s+hours)?|broad\s+daylight)|(?:when|once|while|as\s+soon\s+as)\s+(?:it(?:'s|\s+is|\s+gets)\s+(?:light|day)|the\s+sun\s+(?:is\s+up|rises|comes\s+up|shines))|day[- ]?time|daily)(?:\s+only)?",
    "snow": rf"{ONCE}(?:when|if|while|during|in)\s+(?:it(?:'s|\s+is)?\s+snow(?:s|ing)|(?:the\s+|a\s+)?(?:snow(?:fall|storms?)?|blizzards?)|snowing)(?:\s+only)?",
    "23-2": rf"{ONCE}(?:at|around)\s+midnight(?:\s+only)?", "11-14": rf"{ONCE}(?:at|around)\s+(?:noon|midday)(?:\s+only)?", "5-8": rf"{ONCE}(?:at|around)\s+(?:dawn|sunrise)(?:\s+only)?", "17-20": rf"{ONCE}(?:at|around)\s+(?:dusk|sunset)(?:\s+only)?"}
A_TIME = {word: re.compile(rf"\b{said}\b", re.I) for word, said in A_TIME.items()}
HOURS = re.compile(rf"\b{ONCE}(?:from|between)\s+(\d{{1,2}})(?:\s*(?:o'?clock|h|:00))?\s+(?:to|until|till|and|-)\s+(\d{{1,2}})(?:\s*(?:o'?clock|h|:00)\b)?(?!\s*(?:seconds?|minutes?|m\b))", re.I)
A_PARTY = re.compile(rf"\b(?:(?:for|with|as|we\s+are|we're)\s+(?:(?:a|our|my)\s+)?(?:party|group|team)|(?:a\s+)?party)\s+of\s+(?P<a>{N})(?=\s*(?:$|[,.;!]|(?:players|heroes|people|adventurers|(?:(?:at|of|with|on)\s+)?(?:level|lvl))\b))(?:\s+(?:players|heroes|people|adventurers))?|\bfor\s+(?P<b>{N})\s+(?:players|adventurers|characters|heroes|people)\b", re.I)
GONE = re.compile(r"^\W*(?:(?:please|can\s+you|now)\s+)*(?:remove|delete|take\s+away|get\s+rid\s+of|clear(?:\s+away)?)\s+(?P<what>.+?)\W*$", re.I)

# ---- when a group comes ----------------------------------------------------------------------------------------
WHEN = r"(?:only\s+)?(?:when(?:ever)?|once|as\s+soon\s+as|if|after)\s+"
DEAD = r"(?:dead|killed|slain|gone|defeated|beaten|down|fallen|dies?|died|falls?|fell|lost|cleared|finished|wiped\s+out|destroyed)"
THOSE = (r"(?:(?:all|both|most|each|every\s+one|everyone|everybody|every)(?:\s+of\s+(?:them|those|these))?(?:\s+the\s+\w+)?|the\s+(?:last|first|others?|rest|previous|second|third)(?:\s+(?:(?:one|wave|group|enem(?:y|ies)|two|three|few)s?(?:\s+of\s+them)?|of\s+(?:them|those)))?|they(?:\s+all)?|those|these|it|that)")
KILLS = r"(?:(?:i|we|you|they|the\s+(?:party|players?|heroes)|somebody|someone)\s+(?:have\s+|has\s+)?(?:kill(?:s|ed)?|slays?|defeat(?:s|ed)?|beat(?:s|en)?|clear(?:s|ed)?|finish(?:es|ed)?)\s+)"
SOMEBODY = r"(?:somebody|someone|anybody|anyone|(?:the|a|any)\s+(?:party|players?|heroe?s?|character|thief)|players|i|we|you|they|people)"
DOES = r"(?:opens?|opened|loots?|looted|uses?|used|pulls?|pulled|touch(?:es|ed)?|push(?:es|ed)?|press(?:es|ed)?|rings?|rung|strikes?|struck|hits?|beats?|takes?|taken|took|steals?|stolen|reads?|breaks?|broken|destroys?|destroyed|disturbs?|disturbed|lights?|lit|robs?|robbed|clicks?(?:\s+on)?|blows?)"
A_THING = r"(?:the|a|an|that|this|their|its|his|her)\s+[\w'-]+(?:\s+(?!(?:when|and|but|or|then|with|who|that|comes?|appears?|in|on|at|is|are|gets?|has|have)\b)[\w'-]+){0,3}(?:\s+in\s+room\s+\d+)?"
WHENS = (  # the first that fits counts
    ("alarm", re.compile(rf"\b(?:{WHEN}(?:(?:the|an?|{SOMEBODY}|one\s+of\s+them|the\s+guards?|their)\s+)?(?:(?:sounds?|raises?|raised|rings?|gives?|hears?)\s+)?(?:the\s+|an?\s+)?alarm(?:\s+(?:bell\s+)?(?:sounds?|rings?|goes\s+off|starts?|is\s+(?:raised|given|sounded|rung)))?"
                         rf"|{WHEN}(?:they|one\s+of\s+them|the\s+first(?:\s+one)?|somebody|someone)\s+(?:calls?|shouts?|cries|screams?)\s+(?:out\s+)?for\s+help|on\s+(?:the\s+|an\s+)?alarm"
                         rf"|{WHEN}(?:(?:they|one\s+of\s+them|the\s+first(?:\s+one)?|any\s+of\s+them)\s+(?:is|are|gets?)\s+(?:attacked|hurt|wounded|hit|noticed|seen|spotted|in\s+trouble)|the\s+(?:fight(?:ing)?|battle|combat)\s+(?:begins?|starts?|breaks\s+out)))\b", re.I)),
    ("used", re.compile(rf"\b{WHEN}(?:{SOMEBODY}\s+{DOES}\s+(?P<a>{A_THING})|(?P<b>{A_THING})\s+(?:is|gets|are|has\s+been)\s+{DOES}\b|(?P<c>the\s+(?:[\w'-]+\s+)?(?:bell|gong|horn|drums?|chimes?))\s+(?:rings?|sounds?|is\s+heard|beats?))", re.I)),
    ("dead", re.compile(rf"\b(?:{WHEN}{THOSE}\s*(?:'s|\s(?:is|are|was|were|has|have|lies?|gets?|got))?\s*(?:been\s+)?(?:all\s+)?{DEAD}|{WHEN}{KILLS}{THOSE}|(?:only\s+)?after\s+(?:the\s+(?:first|last|previous|second)\s+(?:wave|group|ones?|two|three)|them|that|those|these)"
                        r"|(?:at|in)\s+the\s+(?:very\s+)?end(?!\s+of)|finally|last\s+of\s+all|afterwards?|as\s+(?:the\s+|a\s+)?(?:last|final)\s+(?:one|wave|enemy))\b", re.I)),
    ("dies", re.compile(rf"\b{WHEN}(?:{KILLS}(?P<a>{A_THING})|(?P<b>{A_THING})\s+(?:(?:is|are|has|have|was|gets)\s+)?(?:been\s+)?{DEAD})\b", re.I)),
    ("after", re.compile(rf"\b(?:after|in|with\s+a\s+delay\s+of|with)\s+{TIME}(?:\s+(?:later|delay|more))?(?!\w)", re.I)),
    ("after", re.compile(rf"\b{TIME}\s+(?:later|after(?:wards?|\s+that)?)\b", re.I)),
    ("later", re.compile(rf"\b(?:after\s+{A_WHILE}|{A_WHILE}\s+later|later(?:\s+on)?|soon\s+after(?:wards?)?|after\s+a\s+timer)\b", re.I)))
ALL_WAIT = ("used", "taken", "broken", "dies", "alarm")
HOW_USED = {"taken": re.compile(r"\b(?:tak(?:es?|en)|took|steals?|stolen|loot(?:s|ed)?|rob(?:s|bed)?)\b", re.I), "broken": re.compile(r"\b(?:breaks?|broken|destroy(?:s|ed)?)\b", re.I)}
ENDS, OVER = re.compile(r"\b(?:when(?:ever)?|once|after|if|as\s+soon\s+as|until|of)\s*$", re.I), re.compile(rf"\s*(?:all\s+)?{DEAD}\b", re.I)
UNKNOWN_WHEN = re.compile(r"\b(?:only\s+)?(?:when(?:ever)?|if|while|unless|during|because|(?<!\bit )so(?=\s+(?:that|they|players?|people|the|we|i|it|you)\b)|until|except)\b.*$", re.I)

# ---- where ------------------------------------------------------------------------------------------------------
FROM = r"from\s+(?:behind|under|below|above|inside|within|between|over|the\s+direction\s+of|out\s+of|both\s+sides(?:\s+of)?)|out\s+of|on\s+both\s+sides(?:\s+of)?|on\s+the\s+other\s+side\s+of|behind|beneath|underneath|under|below|above|among(?:st)?|amid(?:st)?|between|from"
AT = (r"on\s+the\s+(?:way|road|path|route)\s+(?:to|from|into|towards?)|on\s+top\s+of|in\s+front\s+of|next\s+to|close\s+to|inside(?:\s+of)?|outside(?:\s+of)?|within|before|beside|around|along|across|through|near(?:\s+to)?|by(?!\s+(?:\d|two|three|four|five|six|seven|eight|nine|ten|some|a\s+(?:few|group|band|pack|gang)))|at(?!\s+(?:first|last|least|most|once|all|random)\b)|on|in(?!\s+(?:total|all|turn)\b)|over|(?:to|into|onto|for|towards?)(?=\s+(?:the|a|an|our|my|each|every)\s)")
AT = rf"(?:guard(?:s|ing)|protect(?:s|ing)|block(?:s|ing)|defend(?:s|ing)|watch(?:es|ing)(?:\s+over)?)(?=\s+(?:the|a|an|our|my|each|every)\s)|{AT}"
HIDES = r"(?:hid(?:es?|ing|den)|lurk(?:s|ing)?|crouch(?:es|ed|ing)?|conceal(?:ed)?|in\s+hiding|sneak(?:s|ing)?|camouflaged)"
COVER = re.compile(r"\b(?:rocks?|boulders?|stones|trees?|trunks?|bush(?:es)?|shrubs?|hedges?|woods|undergrowth|thicket|shadows?|grass|reeds?|barrels?|crates?|carts?|wagons?|walls?|roofs?|hills?|cliffs?|ledges?|ridges?|pillars?|columns?|curtains?|statues?|coffins?|graves?|tombs?|sarcophag\w+|holes?|nests?|webs?)\b", re.I)
A_WAY = re.compile(r"\b(?:bridges?|roads?|paths?|ways?|pass|passages?|corridors?|crossings?|crossroads?|ford|trails?|streets?|tracks?|alleys?|gates?|doors?|entrances?|entry|exits?|stairs?|steps)\b", re.I)
STOP = (rf"(?:{FROM}|{AT}|when|once|after|if|until|while|who|that|which|with|and|or|but|then|comes?|coming|arrives?|appears?|attacks?|attacking|waits?|waiting|jumps?|leaps?|rises?|rush(?:es)?|spawns?|shows?|are|is|only|never|not|as|please|pls|"
        r"to|for|during|because|every|again|shall|should|must|will|would|can|may|has|have|had|needs?|gets?|becomes?|each\s+(?:with|of)|area(?=\s*$)|spot(?=\s*$)|scene(?=\s*$)|encounter(?=\s*$))")
A_PLACE = rf"(?:(?:the|a|an|our|my|its|their|each|every|both|this|that|some|all)\s+)?(?:very\s+)?(?:(?!{STOP}\b)[\w'\ue100\ue101.+-]+)(?:\s+(?!{STOP}\b)[\w'\ue100\ue101.+-]+){{0,4}}(?:\s+(?:of|to|into)\s+(?:the|a|an|this|that|our|my|its|their)\s+(?!{STOP}\b)[\w'-]+(?:\s+(?!{STOP}\b)[\w'-]+){{0,3}})?"
WHERE = re.compile(rf"(?:\b(?P<hides>{HIDES})\s+)?\b(?:(?P<from>{FROM})|(?P<at>{AT}))\s+(?P<what>{A_PLACE})(?:\s+(?:ambush\s+)?(?:area|spot|scene|encounter)\b)?", re.I)
TO = re.compile(r"(?:to|into|onto|for|towards?)\b", re.I)
NO_THING = re.compile(r"(?:(?:the|a|an|one|each|every|its|some|far|dark|very)\s+)*(?:corners?|middle|cent(?:er|re)|walls?|sides?|ends?|back|front|floor|ground|edges?|air|open|distance)(?:\s+of\s+(?:the|this|that|it|a)\b(?:\s+(?:room|area|chamber|map))?)?", re.I)  # "in the corner": nothing is called so
FOR_IT = re.compile(r"\s+(?:ambush(?:es)?|encounters?|fights?|scene|defen[cs]e|area|spot|system)$", re.I)  # "for the bridge ambush area" is about the bridge
SCENE = re.compile(r"^(?:an?\s+|the\s+|make\s+)*(?P<what>[\w' -]+?)\s+scene$", re.I)
SIDES = re.compile(rf"\b(?:{N}\s+)?(?:from|on)\s+(?:both|two|all|each|either)\s+sides?\b(?!\s+of)|\b(?:left\s+and\s+right|right\s+and\s+left)\b", re.I)
PASSING = re.compile(r"\b(?:somewhere\s+)?(?:on|along)\s+(?:the|their|our|its|his|her)\s+(?:way|road|path|route|journey)(?:\s+through(?:\s+(?:here|there|it|the\s+(?:area|map)))?)?(?=\s*(?:$|[,.;:!]|(?:and|with|by|when|at|in|for|from|then|but|who|that)\b))", re.I)  # which is where they lie in any case
SPOT = re.compile(r"(?:(?<=\bat )|(?<=\bnear )|(?<=\bby )|(?<=\baround )|(?<=\bfrom )|(?<=[a-z] to )|(?=\())\(?\s*(?:x\s*=?\s*)?(\d+(?:\.\d+)?)\s*(?:m\s*)?[,/]\s*(?:y\s*=?\s*)?(\d+(?:\.\d+)?)(?:\s*m\b)?\s*\)?"
                  r"(?!\s*(?:s|secs?|seconds?|mins?|minutes?|h|hours?)\b)", re.I)  # "at 45, 30": no two parts of a sentence, as in "in room 3, 20 seconds between them"
IN_ROOM = re.compile(r"\s+(?:in|inside|of)\s+(room\s+\d+)\b", re.I)  # "the chest in room 4": there may be one in each
WAY_IN = re.compile(r"\b(?P<at>(?:on|at|by|near|along)\s+)?(?:the|their|our|your|my)\s+way\s+(?P<which>in|out)\b(?!\s+(?:to|of|the|an?|room)\b)", re.I)

# ---- who ----------------------------------------------------------------------------------------------------------
JOINT = re.compile(rf"\s*(?:[;,.!?:]+|{NEXT}|\b(?:and|then|but|plus|led\s+by|(?:together|along|and)\s+with|as\s+well\s+as|accompanied\s+by|including|with)\b)\s*", re.I)
LEAD = re.compile(r"^(?:\s*(?:hey|hi|hello|ok(?:ay)?|so|and|also|then|now|please|pls|plz|maybe|just|well|oh|whoops|oops|btw|like|really|only|first|at\s+first|(?:can|could|would)\s+(?:you|u|we)(?:\s+(?:please|help\s+me))?|help\s+me|(?:i|we)(?:'d|'ll|\s+would|\s+will)?\s+(?:also\s+)?"
                  r"(?:like|want|need|wish|have)(?:\s+to\s+(?:have|see|add|make|get))?|let\s+(?:me|us)|let|give\s+me|make(?:\s+(?:it\s+(?:so|that)|me|us|sure))?|put|place|add|create|spawn|set\s*up|build|have|need|get|bring|send|do|use|there(?:'s|\s+(?:is|are|was|were|should\s+be|shall\s+be|must\s+be|will\s+be))|"
                  r"it(?:'s|\s+is)|that|this|the\s+following)\b)+", re.I)
# Whom they wait for: "ambush whoever opens the gate" is about the gate, and "whoever comes along" about nothing
WHOM = re.compile(rf"\b(?P<does>ambush(?:es)?|attacks?|surprises?|waylays?|jumps?|raids?|robs?|waits?\s+for|lurks?\s+for)\s+(?:whoever|whomever|(?:(?:any|every)(?:one|body)|people|players|those|all)(?:\s+(?:who|that))?)\b"
                  rf"(?:\s+(?:(?P<uses>{DOES})(?=\s+(?:the|an?|that|this|their|its|it|them)\b)|(?P<goes>(?:enters?|cross(?:es)?|pass(?:es)?|reach(?:es)?|(?:walks?|comes?|goes|go|gets?|steps?)\s+(?:over|across|through|past|into|to|near|onto|on))(?=\s+(?:the|an?|that|this)\b))"
                  r"|(?:comes?|walks?|goes|go|pass(?:es)?|travels?|gets?|wanders?|strays?|is|are)(?:\s+(?:in|by|along|there|here|through|near|past|that\s+way|this\s+way))?\b))?", re.I)
# Somebody comes near: that is when it begins anyway. Where they come to is its place: "as soon as somebody enters the last chamber"
WHOEVER = rf"(?:{WHEN}{SOMEBODY}|for\s+(?:whoever|whomever|(?:(?:any|every)(?:one|body)|people|players|those|all)\s+(?:who|that)))(?:\s+(?:tr(?:y|ies)|wants?)\s+to)?"
BY_HERE = r"(?:(?:too|very|really|a\s+bit|any)\s+)?(?:in(?:side)?|by|along|there|here|through|around|near(?:by|er)?|close(?:r|\s+by)?|past|this\s+way|that\s+way)(?:\s+(?:to\s+)?(?:it|them|there|here))?"
WALKS = r"(?:comes?|walks?|steps?|strays?|wanders?|travels?|moves?|runs?|rides?|gets?|goes|go|is|are)"
COMING = re.compile(rf"\b{WHOEVER}\s+(?:(?:(?P<into>enters?|(?:{WALKS}|arrives?)\s+in(?:to|side(?:\s+of)?)?)|(?P<onto>reach(?:es)?|cross(?:es)?|pass(?:es)?|approach(?:es)?|arrives?\s+at|{WALKS}\s+(?:(?:too|very|right|all\s+the\s+way)\s+)?(?:to|at|on(?:to)?|over|across|through|past|along|by"
                    rf"|near(?:\s+to)?|(?:close|up)\s+to)))\s+(?!(?:the|this|that)\s+(?:room|area|place|zone|map|spot|scene|trigger)\b)(?=(?:the|an?|this|that|our|my|its|their|each|every|any|one\s+of)\s|room\s+\d)"
                    rf"|(?:(?:comes?|walks?|pass(?:es)?|enters?|arrives?|approach(?:es)?|appears?|shows?\s+up)(?:\s+(?:(?:the|this|that)\s+(?:room|area|place|zone|map|spot|scene|trigger)|{BY_HERE}))*|{WALKS}(?:\s+{BY_HERE})+)(?=\s*(?:$|[,.;:!?]|(?:and|but|then|or|with|the|an?|some|{N})\b)))", re.I)
ONE_MORE = re.compile(r"^\W*(?:(?:and|then|now|also|please|make|put|add)\s+)*(?:another|one\s+more)(?:\s+one)?(?=\s+(?:in|at|on|near|by|behind|beside|before|from|for|with|where|further)\b)", re.I)  # "another one at the gate: two ogres"
THE_PARTY = (r"(?:(?:(?:the|our|my|a|any|some|all|every|passing|lone|unwary|innocent)\s+)*(?:party|players?|heroe?s?|adventurers?|group|travell?ers?|wanderers?|caravans?|merchants?|traders?|pilgrims?|visitors?|intruders?|strangers?|people|passers-?by)|us|me|you|them)\b")
THEM = rf"(?:ambush(?:es)?|surprises?|attacks?|waylays?|jumps?|raids?|robs?)\s+{THE_PARTY}"
SUFFER = re.compile(rf"\b(?:{THE_PARTY}|(?:(?:the|an?|some|all|every|any|our|my)\s+)?(?!(?:and|but|then|or|which|who|that|it|to)\b)[\w'-]+)\s+(?:(?:is|are|gets?|getting|will\s+be|(?:shall|should|must)\s+be)\s+)(?:(?:then|suddenly|also|always|often|sometimes)\s+)*(?:ambushed|attacked|waylaid|surprised|raided)\s+by\b", re.I)  # "merchants are ambushed by two wolves": they are not who comes
BY = re.compile(r"\b(ambush(?:ed)?|attack(?:ed)?|fight|encounter|raid(?:ed)?|surprised?)\s+by\b", re.I)
FIGHT = re.compile(rf"\b{THEM}\b|" r"\b(?:an?\s+|the\s+|some\s+|this\s+|another\s+)?(?:(?:nasty|good|nice|small|big|little|simple|random|enemy|surprise|deadly|boss)\s+)*(?:ambush(?:es)?|encounters?|fights?|battles?|attacks?|spawn(?:ers?|\s+points?)|surprise|trap|scene|setup)(?:\s+(?:set[ -]?up|area|spot|scene|encounter|point))?"
                   r"(?:\s+(?:of|with|by|against|for|from|where))?(?=\s|$)|\bambushed\s+by\b", re.I)
BOSS = re.compile(r"\b(?:as\s+)?(?:(?:the|a|an|their|its|our)\s+)?(?:(?:final|last|end|big|giant|main)\s+)?(?:boss(?:es)?|leaders?|captains?|warlords?|chiefs?|chieftains?|commanders?|ringleaders?)\b", re.I)
BOSS_LAST = re.compile(r"\b(?:final|last|end)[ -]?boss\b|\bboss\b.*\b(?:at|in)\s+the\s+end\b(?!\s+of)", re.I)
MORE = re.compile(r"\b(?:reinforcements?|re-?enforcements?|back-?up|more\s+(?:of\s+(?:them|those|the\s+same)|enem(?:y|ies)|monsters?)|more|others?|another\s+(?:group|wave|one|few)|help|support|friends|(?:the\s+)?(?:rest|same)(?:\s+of\s+them)?|new\s+ones)\b", re.I)
REINFORCED = re.compile(r"\b(?:re-?inforcements?|re-?enforcements?|back-?up|support|re-?inforces?)\b", re.I)
VERBS = re.compile(r"\b(?:(?:who|that|which|they|it|he|she|only|also|always|just|then|all|will|would|should|shall|must|can|may|might|to|be|being|is|are|was|were|has|have|had|gets?|starts?|begins?|try|tries)\s+)*(?:comes?|coming|came|arriv(?:es?|ing|ed)|appear(?:s|ing|ed)?|attack(?:s|ing|ed)?|wait(?:s|ing|ed)?|hid(?:es?|ing|den)|lurk(?:s|ing)?|"
                   r"jump(?:s|ing)?|leap(?:s|ing)?|ris(?:es?|ing)|spawn(?:s|ing|ed)?|show(?:s|ing)?\s+up|pop(?:s|ping)?(?:\s+(?:up|out))?|crawl(?:s|ing)?|climb(?:s|ing)?|charg(?:es?|ing)|storm(?:s|ing)?|rush(?:es|ing)?|ambush(?:es|ing|ed)?|stand(?:s|ing)?|sit(?:s|ting)?|sleep(?:s|ing)?|guard(?:s(?=\s+(?:the|an?|it|our|my|his|her|their|this)\b)|ing)|emerg(?:es?|ing)|"
                   r"enter(?:s|ing)?|join(?:s|ing)?|help(?:s|ing)?|follow(?:s|ing)?|gather(?:s|ing)?|liv(?:es?|ing)|reinforc(?:es?|ing)|block(?:s|ing)?|roam(?:s|ing)?|prowl(?:s|ing)?|exist(?:s|ing)?|fight(?:s|ing)?|happen(?:s|ing)?|set[ -]?up|placed?|there|here|"
                   r"drop(?:s|ping)?|descend(?:s|ing)?|swoop(?:s|ing)?|burst(?:s|ing)?|lung(?:es?|ing)|pounc(?:es?|ing)|creep(?:s|ing)?|sneak(?:s|ing)?|slither(?:s|ing)?|march(?:es|ing)?|pour(?:s|ing)?|dash(?:es|ing)?|surround(?:s|ing)?|encircl(?:es?|ing)|walk(?:s|ing)?|awak(?:es?|ens?|ing)|"
                   r"materiali[sz](?:es?|ing)|surpris(?:es?|ing)|(?:fl(?:y|ies|ying)|swarm(?:s|ing)?|break(?:s|ing)?|step(?:s|ping)?|run(?:s|ning)?|fall(?:s|ing)?|dig(?:s|ging)?|turn(?:s|ing)?|wak(?:es?|ing)|li(?:es?|ying))\s+(?:in(?:\s+wait)?|out|down|over|up|around|through|forward)|fall(?:s|ing)?(?=\s*$))\b"
                   r"(?:\s+(?:out|in|up|down|over|forth|together|suddenly|running|rushing|charging|flying|storming|crawling|us|the\s+(?:party|players?|heroes)|them|him|her|you|me|people|travell?ers|passers-?by|(?:whoever|(?:any|every)(?:one|body)\s+who)\s+\w+(?:\s+(?:in|by|along|there|here|through|near|past|it|that\s+way|this\s+way|the\s+\w+))?|any(?:one|body)|every(?:one|body)))*(?![\w'-])", re.I)
FILLER = re.compile(r"\b(?:(?:an?\s+)?mix(?:ed|ture)?(?:\s+of)?|please|pls|plz|maybe|just|like|really|very|actually|basically|kind\s+of|sort\s+of|also|too|at\s+first|first|at\s+least|about|around|suddenly|only|even|enemies(?=\s+(?:too|as\s+well))|as\s+well|to\s+make\s+it\s+(?:fair|fun|interesting|exciting|hard(?:er)?|easi?er|a\s+challenge)|"
                    r"is\s+too\s+annoying|(?<=\s)(?:enem(?:y|ies)|monsters?|mobs?|minions?|creatures?)|so\s+(?:it's|that\s+it\s+is)\s+(?:fair|fun)|trigger(?:s|ed)?(?:\s+by\s+" + SOMEBODY + r")?|some\s+typos\s+here|wrong\s+key|make\s+sure|the\s+(?:number|amount|count)\s+of|for\s+an?\s+(?:encounter|ambush|fight)|scene|area|in\s+hiding|then|there|it|so|new)\b", re.I)
BOTH_WAYS = re.compile(r"\b(back|up|round|on|to|over)\s+and\s+(forth|down|round|off|fro|over)\b", re.I)  # one word, no joint
HOW = re.compile(r"\s+(?P<how>(?:at\s+)?(?:random(?:ly)?|quickly|slowly|silently|quietly|secretly|occasionally|sometimes|constantly|regularly|often))$|\s+(?P<whom>(?<!\bof )(?:the|their|our|my)\s+.+)$", re.I)  # "reinforce the front line"
SOURCE = re.compile(r"\b(?:nests?|dens?|hives?|cocoons?|eggs?|webs?|burrows?|holes?|pits?|coffins?|sarcophag(?:us|i)|graves?|tombs?|portals?|rifts?|spawners?|lairs?)$", re.I)  # what they come out of until it is gone
HOMES = re.compile(r"(?<=\w)\s+(?:nests?|dens?|lairs?|camps?|hives?|hideouts?)$", re.I)  # "the spider nest": the spiders
# Between any marks, also 'Don't move!': one between two letters belongs to its word
MARKED = r"(?:[\"“”]([^\"“”]+)[\"“”]|(?<!\w)'((?:[^'\"]|(?<=\w)'(?=\w))+)'(?!\w))"
TITLED = re.compile(rf"\b((?:at|in|on|near|to|by|from|behind|before|beside|into|of|the|called|named|to\s+as)\s+){MARKED}", re.I)  # "at the 'Rusty Anchor'": a name, and nobody says it
QUOTE = re.compile(r"(?:\b(?:(?:and|who|which|that|they|he|she|it|one|the\s+first|of\s+them|with|the|a)\s+)*(?:shout(?:s|ing)?|cr(?:y|ies|ying)|yell(?:s|ing)?|call(?:s|ing)?|say(?:s|ing)?|scream(?:s|ing)?|roar(?:s|ing)?|words?|battle\s*cry)(?:\s+(?:out|at|to|towards?|the|party|players?|heroes|them|you|loudly))*\s*[:,]?\s*)?" + MARKED, re.I)
KEPT = re.compile("\ue000(\\d+)\ue001")
# How somebody looks: an encounter takes its people as they are in the palette or in the module
CLOTHES = (r"(?:armou?r|cloth(?:es|ing)?|outfits?|dress(?:es)?|gowns?|robes?|uniforms?|tunics?|helmets?|helms?|hats?|hoods?|crowns?|cloaks?|capes?|boots|shoes|gloves|gauntlets|masks?|rags|leathers?|furs?|silks?|velvet|chain|chain\s?mail|scale\s?mail|half\s?plate|"
           r"full\s?plate|plate|mail|shirts?|coats?|jackets?|scar(?:f|ves)|veils?|turbans?|beards?|hair|eyes?|scars?|tattoos?|wings|horns|red|blue|green|white|black|brown|gold|silver|purple|yellow|gr[ae]y|orange)")
ARMS = r"(?:swords?|axes?|bows?|crossbows?|spears?|daggers?|kni(?:fe|ves)|clubs?|maces?|hammers?|staffs?|staves|sticks?|pitchforks?|torch(?:es)?|shields?|blades?|scythes?|whips?|halberds?|claws)"
LOOKS = re.compile(rf"\b(?:(?:all\s+)?(?:dressed\s+|clad\s+)?in|with|wearing|who\s+wears?|wielding|holding|carrying|armed\s+with)\s+(?:(?:an?|the|his|her|their|its|one|two)\s+)?(?:(?!{STOP}\b)[\w'-]+\s+){{0,4}}?(?:{CLOTHES}|{ARMS})"
                   rf"(?:\s+and\s+(?:(?:an?|the|his|her|their|its)\s+)?(?:(?!{STOP}\b)[\w'-]+\s+){{0,3}}?(?:{CLOTHES}|{ARMS}))?(?=\s*(?:$|[,.;:!?]|(?:{STOP}|ambush(?:es)?|surprises?|waylays?|raids?|robs?|hides?|hiding|lurks?|lies?|stands?|sits?|charges?|storms?)\b))", re.I)
SMALL = set("a an the of to in on at for from by with and or but that this it its they them their there is are be was were so as some any all i we you me my our us will would should can do does get gets up out then than".split())


def says_something(text):
    return [word for word in re.findall(r"[^\W_][\w'-]*", text) if word.lower() not in SMALL]


def cut(pattern, text, each=None):
    """-> (the hits, the text without them)"""
    hits = [*pattern.finditer(text)]
    return hits, " ".join(pattern.sub(each or " ", text).split()) if hits else text


def settings(text, said, lost):
    """What is said about all of it, wherever it stands -> (the text without it, the same with it, how many waves, the seconds between them or -1)"""
    more, waves, pause = {}, 0, -1
    hits, text = cut(A_PARTY, text)
    if hits and (many := number(hits[0]["a"] or hits[0]["b"])):
        more["party"] = min(many, 12)
    hits, text = cut(yardstick.A_LEVEL, text, "\ue002")
    if some := [level for hit in hits for level in yardstick.levels_in(hit[0])]:
        more["level"] = round(sum(some) / len(some))
        if not 1 <= more["level"] <= yardstick.HIGHEST:
            raise ValueError(f"Levels go from 1 to {yardstick.HIGHEST}, not {more['level']}. Nothing was changed.")
        asks = re.search(r"\bwhen\b[^,;.]*\ue002", text)  # "only when the player is level 15" is something else than how strong they are
        if asks:
            lost.append(asks[0].replace("\ue002", hits[0][0]))
            more.pop("level")
            text = text.replace(asks[0], " ")
        text = " ".join(re.sub(r"(?:\bfor\s+)?(?:\b(?:an?|the|our|my)\s+)?(?:\b(?:party|group|team|players?|heroes|adventurers?|characters?)\s+)?(?:\b(?:of|at|with|on)\s+)?\ue002(?:\s*(?:party|group|team|players?|heroes|adventurers?|characters?)\b)?", " ", text).split())
    hits, text = cut(UNTIL, text)
    if hits:
        more["until"] = " ".join((hits[0]["a"] or hits[0]["b"]).split())
    only, anew = [], re.search(r"\b(?:every|each)\s+(?:single\s+)?(?:night|day|evening|morning)\b|\b(?:nightly|daily)\b", text, re.I)
    for word, times in A_TIME.items():
        hits, text = cut(times, text)
        only += [word] if hits else []
    hits, text = cut(HOURS, text)
    only += [f"{int(hits[0][1]) % 24}-{int(hits[0][2]) % 24}"] if hits else []
    more["only"] = " ".join(only)
    hits, text = cut(PAUSE, text)
    pause = seconds(hits[0]) if hits else pause
    hits, text = cut(NEVER, text)
    more |= {"again": 0} if hits else {}
    for pattern in AGAIN:
        if "again" not in more:
            hits, text = cut(pattern, text)
            more |= {"again": seconds(hits[0]) if "unit" in pattern.groupindex else LATER["again"]} if hits else {}
    more |= {"again": -1} if anew and more.get("again") != 0 else {}
    reinforced = REINFORCED.search(text)
    hits, text = cut(EVERY, text)
    if hits and "again" not in more:  # "goblins every ten minutes" begin anew, "a rat every ten seconds" are more and more of them
        more["every" if seconds(hits[0]) < 120 or more.get("until") or reinforced else "again"] = seconds(hits[0])
    hits, text = cut(LIMIT, text, lambda hit: f" {hit['who']}{hit['where'] or ''} ")
    for pattern in MOST:
        if not hits:
            hits, text = cut(pattern, text)
    more |= {"most": min(number(hits[0]["n"]), 40)} if hits else {}
    hits, text = cut(STRONGER, text)
    more["stronger"] = bool(hits)
    for shift, pattern in TOO:
        hits, text = cut(pattern, text)
        more |= {"shift": shift} if hits else {}
    in_turn = lambda hit: hit[0] if ENDS.search(text[:hit.start()]) or OVER.match(text[hit.end():]) else " " if hit["which"].lower() == "first" else f" {NEXT} "  # "when the last one is dead" is no order
    text = ORDER.sub(in_turn, text)
    hits, text = cut(WAVES, text)
    if hits:
        waves = max(1, min(next((number(hit["n"]) for hit in hits if hit["n"]), 3), 10))
    return text, said._replace(**more), waves, pause


def comes(clause):
    """-> (when, seconds, what, the clause without that)"""
    for when, pattern in WHENS:
        if hit := pattern.search(clause):
            rest = " ".join(f"{clause[:hit.start()]} {clause[hit.end():]}".split())
            its = next((" ".join(hit[name].split()) for name in ("a", "b", "c") if name in pattern.groupindex and hit[name]), "")
            when = next((how for how, does in HOW_USED.items() if does.search(hit[0])), when) if when == "used" else when
            return ("after" if when == "later" else when), seconds(hit) if when == "after" else LATER["group"] if when == "later" else 0, its, rest
    return "", 0, "", clause


def place_of(clause):
    """-> (the place where people walk into it, the place where these come from, the clause without both, [further places])"""
    at, out, more = "", "", []
    while hit := WHERE.search(clause):
        what = FOR_IT.sub("", hit["what"].strip())
        words = " ".join(f"{hit['from'] or hit['at']} {what}".split())
        head = re.split(r"\s+(?:of|to|into)\s+", what)[0].split()[-1:]  # "the mining cart tracks" are tracks
        cover = hit["from"] or not TO.match(hit["at"]) and (COVER.search(" ".join(head)) or hit["hides"] and not A_WAY.search(what))
        end = hit.end()
        if not cover and not at and (room := IN_ROOM.match(clause, end)):
            words, end = f"{words} in {room[1]}", room.end()
        clause = " ".join(f"{clause[:hit.start()]} {clause[end:]}".split())
        if not says_something(what) or re.fullmatch(r"(?:(?:the|an?|this|our)\s+)?(?:ambush|encounter|fight)", what, re.I):  # "for an encounter"
            continue
        if NO_THING.fullmatch(what):
            more.append(words)
        elif cover and not out:
            out = words
        elif not cover and not at:
            at = words
        else:
            more.append(words)
    if hit := SCENE.match(clause):
        at, clause = at or f"at the {hit['what']}", ""
    return at, out, clause, more


def somebody(words):
    """What is left of a part of a sentence -> (who, how many, whether the boss, whether they are like those before, [what it says besides])"""
    boss, words, left = bool(BOSS.search(words)), BOSS.sub(" ", words), []
    more, words = bool(MORE.search(words)), MORE.sub(" ", words)
    words = " ".join(VERBS.sub(" ", words).split())
    words = " ".join(LEAD.sub(" ", words).split())
    if hit := re.search(r"\b(?:that|who|which)\b(?P<does>.*)$", words, re.I):  # "that wander about": more than a verb of ours
        left += [hit[0]] if says_something(hit["does"]) else []
        words = words[:hit.start()].strip()
    if re.match(r"(?:then\s+)?(?:they|he|she|it|we|i|you|players?|people)\b", words, re.I) and says_something(words):
        return "", 0, boss, more, [*left, words]
    if re.match(r"(?:an?\s+|the\s+)?(?:enemy\s+)?limit\b", words, re.I):  # a limit without a number
        return "", 0, boss, more, [*left, words]
    words = " ".join(FILLER.sub(" ", words).split())
    while hit := HOW.search(words):
        left, words = [*left, hit["how"] or hit["whom"]], words[:hit.start()]
    if re.match(r"(?:for|to|because|about|as|than|like|by)\s", words, re.I):  # "for visibility issues"
        return "", 0, boss, more, [*left, words]
    many, before = 0, ""
    while hit := re.match(rf"(?:(?P<n>{N})|(?P<the>the|these|those|their|his|her|our|my|its|all|both|this|that|of))\b(?:\s+(?P<group>{'|'.join(GROUPS)})s?\s+of\b)?\s*|(?P<alone>{'|'.join(GROUPS)})s?\s+of\s+", words, re.I):
        its = number(hit["n"] or "")
        group = GROUPS.get((hit["group"] or hit["alone"] or "").lower(), 0)
        many = its * group if group and its > 1 else group or (its if its > 1 or not many else many)
        words = words[hit.end():]
        if not words or hit.end() == 0:
            break
    if hit := re.fullmatch(rf"(?P<who>.+?)\s+(?P<group>{'|'.join(GROUPS)})", words, re.I):  # "a skeleton army"
        words, before = hit["who"], hit["group"].lower()
        many = max(many, 1) * GROUPS[before]
    words = re.sub(r"(?:(?:^|\s+)(?:in|to|of|at|on|for|from|by|a|an|the|so|are|is))+$", "", words)
    return " ".join(words.split()), many, boss, more, left


def whom(hit):
    does = re.sub(r"\s+for$", "", hit["does"], flags=re.I)
    return f"{does} the party when somebody {hit['uses']}" if hit["uses"] else f"{does} the party at" if hit["goes"] else f"{does} the party"


def plain(words):
    """The same with one name for one thing: the way in is the entrance, wherever that is said, but not in what somebody shouts"""
    words = " ".join(str(words).replace("’", "'").replace("‘", "'").split())
    shouts = [hit.span() for hit in QUOTE.finditer(words)]
    return WAY_IN.sub(lambda hit: hit[0] if any(a <= hit.start() < b for a, b in shouts) else f"{'at ' if hit['at'] else ''}the {'entrance' if hit['which'].lower() == 'in' else 'exit'}", words)


def read(what, more_=False):
    """more_: it is about an ambush that is there already, so whoever comes "when all are dead" may be the first one in this sentence"""
    text = plain(what)
    if gone := GONE.match(text):
        return Said(gone=gone["what"])
    quotes, lost, begins = [], [], ""
    text = QUOTE.sub(lambda hit: quotes.append(((hit[1] or hit[2]).strip(), bool(re.search(r"\bfirst\b", hit[0][:hit.start(1 if hit[1] else 2) - hit.start()], re.I)))) or f" \ue000{len(quotes) - 1}\ue001 ", TITLED.sub(lambda hit: f"{hit[1]}{hit[2] or hit[3]}", text))
    looks, text = cut(LOOKS, text)
    lost += [" ".join(hit[0].split()) for hit in looks]
    text = COMING.sub(lambda hit: " in " if hit["into"] else " at " if hit["onto"] else " ", text)
    text = PASSING.sub(" ", BY.sub(r"\1 of", SUFFER.sub("ambushed by", ONE_MORE.sub("an ambush", WHOM.sub(whom, text)))))
    text = BOTH_WAYS.sub(r"\1_and_\2", SPOT.sub(lambda hit: ("" if re.search(r"\b(?:at|near|by|around|from|to)\s$", hit.string[:hit.start()], re.I) else " at ") + f"{hit[1]}\ue100{hit[2]}".replace(".", "\ue101"), text))
    text, said, waves, pause = settings(text, Said(), lost)
    groups, place, waiting, once, bare = [], "", None, bool(BOSS_LAST.search(text)), False
    hits, text = cut(TOTAL, text)
    total, at = number(hits[0]["n"]) if hits else 0, 0
    for joint in [*JOINT.finditer(text), None]:
        clause, before, at = text[at:joint.start() if joint else len(text)], text[:at], joint.end() if joint else at
        says, by_first = next((quotes[int(hit[1])] for hit in KEPT.finditer(clause)), ("", False))
        if by_first:  # the first of all who come, wherever that is said
            begins, says = begins or says, ""
        clause = KEPT.sub(" ", clause)
        sides, clause = cut(SIDES, clause)
        when, after, its, clause = comes(clause)
        if odd := UNKNOWN_WHEN.search(clause):
            lost.append(odd[0])
            clause = clause[:odd.start()]
        there, out, clause, others = place_of(clause)
        out = "from both sides" if sides and not out else out
        fight = FIGHT.search(clause)
        who, many, boss, more, left = somebody(FIGHT.sub(" ", clause))
        boss, lost = boss or bool(fight and re.search(r"\bboss\b", fight[0], re.I)), [*lost, *others, *left]
        if not groups and many and not (who or boss or more):  # "a group of four, goblins and wolves"
            total = total or many
        if (home := HOMES.search(who)) and said.until and said.until.split()[-1].lower().rstrip("s") == home[0].strip().lower().rstrip("s"):
            who, many, boss = "", 0, False  # "a spider nest, a spider every ten seconds until the nest is gone": the nest is no spider
        who = HOMES.sub("", who)
        if boss and says and groups and not says_something(who) and not groups[-1].says:  # "three highwaymen, the leader says": one of them
            at_ = next((n for n, group in enumerate(groups) if group.boss), len(groups) - 1)
            groups[at_], boss, says = groups[at_]._replace(says=says), False, ""
        then = bool(re.search(rf"(?:\bthen|{NEXT})\s*$", before, re.I))
        if not (says_something(who) or boss or more or many and (there or out or when)):
            lost += [who] if who else []
            place, last = place or there, len(groups) - 1
            if when and not groups or when and waiting is None and joint:  # "when the last one is dead, a boss comes"
                waiting = when, after, its
            elif groups:
                if when in ALL_WAIT and all(not group.when for group in groups):  # "four goblins and a wolf, only when somebody opens the chest": all of them wait for that
                    groups[0], when = groups[0]._replace(when=when, seconds=after, what=its), ""
                old = groups[last]
                groups[last] = old._replace(where=old.where or out or (there if there != place else ""), says=old.says or says, **({"when": when, "seconds": after, "what": its} if when and not old.when else {}))
            elif out:
                waiting = waiting or ("", 0, "")
                place = place or out
            continue
        if waiting and not when:
            when, after, its = waiting
        waiting = None
        if not place:
            place, there = there, ""
        if not when and groups:
            when, after = ("dead", 0) if then or boss and (waves or once) else ("after", LATER["group"]) if more else ("", 0)
        if not when and more and not groups and not says_something(who):
            when = "alarm" if REINFORCED.search(clause) and not said.every else ""
        if bare and (out or there) and not (when or groups[-1].where) and re.search(r"\b(?:and|plus)\s*$|,\s*$" if sides else r"\b(?:and|plus)\s*$", before, re.I):  # "three wolves and two bandits from both sides": all of them. "Four bandits, two archers behind the rocks": only these
            groups[-1] = groups[-1]._replace(where=out or there)
        groups.append(Group("" if more and not says_something(who) else who, many, out or there, when, after, its, says, boss, bool(re.search(r"\bwith\s*$", before, re.I)) and not boss and not many))
        bare = not VERBS.search(clause)
    if some := [n for n, group in enumerate(groups) if not group.many] if total else []:  # "thirty in all": all who have no number share them
        left = max(len(some), total - sum(group.many for group in groups))
        for n, at in enumerate(some):
            groups[at] = groups[at]._replace(many=left // len(some) + (n < left % len(some)))
    if waves:
        groups = in_waves(groups, waves, pause)
    elif pause >= 0:
        groups = [group._replace(when="after", seconds=pause) if n and group.when in ("", "dead") else group for n, group in enumerate(groups)]
    if begins and groups and not groups[0].says:
        groups[0] = groups[0]._replace(says=begins)
    if groups and groups[0].when in ("dead", "after") and not more_:  # nobody is there before the first ones
        groups[0] = groups[0]._replace(when="", seconds=0)
    return said._replace(groups=tuple(groups), place=place.replace("\ue100", ", ").replace("\ue101", "."), lost=tuple(" ".join(KEPT.sub(" ", one).replace(NEXT, " ").replace("_", " ").split()) for one in lost if says_something(KEPT.sub(" ", one))))


def in_waves(groups, waves, pause):
    """"Three waves of undead, then a boss": the first group comes so many times, and all who come at once with it"""
    first = [group for n, group in enumerate(groups) if not n or not group.when and not group.boss and all(not one.when for one in groups[1:n + 1])]
    rest, then = groups[len(first):], {"when": "after" if pause >= 0 else "dead", "seconds": max(pause, 0)}
    if len(first) == waves > 1:  # "three waves: goblins, wolves, an ogre"
        return [first[0], *(group._replace(**then) for group in first[1:]), *rest]
    out = [*first]
    for _ in range(waves - 1):
        out += [group._replace(**then) if not n else group._replace(says="") for n, group in enumerate(first)]
    return out + rest


# ---- what is said of an ambush that is there ---------------------------------------------------------------------------
SOON = r"^\W*(?:(?:and|but|please|now|then|ok(?:ay)?|hey|better|rather|also)\s+)*"
SCENES = r"(?:ambush(?:es)?|encounters?|nests?|spawners?|fights?|waves?|attacks?)"
FOLLOWS = re.compile(rf"^\W*(?:and|also|then|plus|additionally|in\s+addition|add|with|but)\b|\b(?:add|put|send|bring|give)\b.+\b(?:to|into|in)\s+(?:the|that|this|our)\s+(?:[\w'-]+\s+){{0,2}}?{SCENES}\b"
                     rf"|\b(?:the|that|this|our)\s+(?:[\w'-]+\s+){{0,2}}?{SCENES}\b.*\b(?:gets?|needs?|has|have|shall|should|must)\b", re.I)
WITHOUT = re.compile(rf"{SOON}(?:without|no|leave\s+out|remove|delete|drop|take(?:\s+(?:out|away))?|get\s+rid\s+of)\s+(?:the\s+|any\s+)?(?P<who>(?!(?:more|ones?|it|them|that|this|those|these|all|everything|everybody)\b)(?:(?!{SCENES}\b)[\w'-]+)(?:\s+(?!{SCENES}\b|from\b|out\b|in\b|at\b)[\w'-]+){{0,3}})(?:\s+(?:from|out\s+of|in|at)\s+.*)?\W*$", re.I)
INSTEAD = re.compile(rf"{SOON}(?:make\s+(?:it|them|that|those)|(?:it|there|they|those)\s+(?:shall|should|must)\s+be)\s+(?P<rest>(?={N}\s)(?!a\s+(?:bit|little)\b).+|[\w'-]+\s+instead\W*)$", re.I)
OTHERS = re.compile(rf"{SOON}(?:(?:make|turn)\s+(?:it|them|those|the\s+(?P<whom>[\w'-]+))(?:\s+into)?|(?:they|those|the\s+(?P<they>[\w'-]+))\s+(?:are|(?:shall|should|must)\s+be))\s+(?:all\s+|real\s+)?(?P<rest>[\w' -]+?)(?:\s+instead)?\W*$", re.I)
MOVED = re.compile(rf"{SOON}(?:move|shift|put|set|take)\s+(?P<which>it|that|(?:the|this|that|our)\s+.*?\b{SCENES}\b.*?)\s+(?P<to>(?:to|at|in|on|near|by|beside|before|behind)\s+.+?)\W*$", re.I)


def alike(one, other):
    last = lambda text: naming.singular(text.lower().split()[-1]) if text.split() else ""
    return last(one) == last(other) != ""


def others(before, words):
    """"make them goblin archers", "the goblins should be skeletons" -> (which of the groups that is, who comes instead), or None if it was about something else"""
    hit = OTHERS.match(words)
    now = read(hit["rest"], True) if hit else None
    if not hit or now.lost or len(now.groups) != 1 or not now.groups[0].who or now._replace(groups=()) != Said():
        return None
    at = next((n for n, one in enumerate(before.groups) if alike(one.who, hit["whom"] or hit["they"] or now.groups[0].who)), None)
    return None if at is None else (at, now.groups[0])


def on_top(before, words):
    """What is said now of an ambush, "without the archers" or "it comes back after ten minutes", on top of all that was said before -> Said"""
    words = plain(words)
    if hit := MOVED.match(words):
        return before._replace(place=re.sub(r"^(?:to|into)\b", "at", hit["to"], flags=re.I), lost=())
    if hit := WITHOUT.match(words):
        left = [group for group in before.groups if not alike(group.who, hit["who"])]
        if len(left) == len(before.groups):
            raise ValueError(f"No {hit['who']} come in that ambush, only {', '.join(dict.fromkeys(group.who for group in before.groups if group.who)) or 'those who fight there anyway'}. Nothing was changed.")
        if left and left[0].when in ("dead", "after"):
            left[0] = left[0]._replace(when="", seconds=0)
        return before._replace(groups=tuple(left), lost=())
    instead = INSTEAD.match(words)
    if not instead and (other := others(before, words)):
        at, group = other
        return before._replace(groups=(*before.groups[:at], before.groups[at]._replace(who=group.who, many=group.many or before.groups[at].many, boss=group.boss or before.groups[at].boss), *before.groups[at + 1:]), lost=())
    new, groups = read(re.sub(r"\s+instead\W*$", "", instead["rest"]) if instead else words, True), list(before.groups)
    for group in new.groups:
        known = next((n for n, one in enumerate(groups) if alike(one.who, group.who)), 0 if instead and len(groups) == 1 else None)
        if known is not None and (instead or not group.many):  # "the archers stand behind the crate"
            groups[known] = groups[known]._replace(**{name: value for name, value in group._asdict().items() if value and name != "maybe"})
        else:
            groups.append(group._replace(who=group.who or next((one.who for one in groups[::-1] if one.who), "")))
    more = {name: value for name, value in new._asdict().items() if name not in ("groups", "place", "lost", "stronger", "shift") and value != getattr(Said(), name)}
    return before._replace(**more, groups=tuple(groups), shift=before.shift + new.shift + 2 * new.stronger, lost=new.lost)


def all_of(sentences):
    """What was said of an ambush, one sentence after the other -> Said"""
    said = read(sentences[0])
    for words in sentences[1:]:
        said = on_top(said, words)
    return said
