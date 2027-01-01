"""What somebody says of an ambush, a nest or waves of enemies -> who comes, how many, from where and when. Only their words: whom these mean in this module foes.py finds out, and which spots lairs.py.
A new word is one more line in a table here. What nobody understands is kept in lost, for the answer has to name it. Library "encounters"."""
import contextlib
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
    stood: str = ""    # the thing that comes to life: "the statue". It is gone when they are there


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
LATER = {"again": 600, "group": 20, "each time": 60}  # what "after a while" is, and "every time": so long after the last one is dead
FEW_AT_ONCE = 5  # what "not too many at the same time" is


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
NEVER = re.compile(rf"\b{THEY}(?:never|do(?:es)?n't|do(?:es)? not|won't|not|no)\s+(?:comes?\s+back|return|re-?spawn(?:s|ing)?|again)\b|(?<!\bat )\b(?:only\s+|just\s+)?once(?=\s*(?:$|[,.;!]|and\b|but\b))|\b(?:only|just)\s+(?:(?:triggers?|happens?|works?|begins?|starts?|spawns?|appears?|attacks?|comes?)\s+)?once\b(?!\s+(?:the|an?|they|somebody|someone|it|you|we|i)\b)|\b(?:triggers?|happens?)\s+(?:only\s+|just\s+)?once\b|\bone\s+time\s+only\b", re.I)
AGAIN = (re.compile(rf"\b{BACK}(?:\s+(?:after|every|each|in|within|once(?:\s+an)?)(?=\s))?\s+{TIME}(?:\s+later)?", re.I), re.compile(rf"\b(?:after|every|each|in)\s+{TIME}\s+{BACK}\b", re.I),
         re.compile(rf"\b{BACK}(?:\s+(?:after|in)\s+{A_WHILE}|\s+later|\s+(?P<each>(?:every|each)\s+(?:single\s+)?time))?(?!\w)", re.I))
ANEW = "\ue0fe"  # stands for "every time", where that begins a part of a sentence: "every time somebody walks by"
EACH_TIME = re.compile(rf"\b(?:(?:and|but|it|that|should|shall|must|will|happens?|starts?|begins?|works?|only|anew)\s+)*(?:(?:every|each)\s+(?:single\s+)?time\b|{ANEW})|{ANEW}|\balways(?=\s*(?:$|[,.;!]))", re.I)
EVERY = re.compile(rf"\b(?:every|each)\s+{TIME}", re.I)
UNTIL = re.compile(r"\b(?:until|till|as\s+long\s+as|while)\s+(?:(?:somebody|someone|the\s+(?:party|players?|heroes)|you|we|they|i)\s+(?:destroys?|breaks?|smash(?:es)?|burns?|kills?|closes?)\s+(?P<a>(?:the|a|an|its|their|this|that)\s+[\w' -]+?)"
                   r"|(?P<b>(?:the|a|an|its|their|this|that)\s+[\w' -]+?)\s+(?:(?:is|are|gets?|has\s+been)\s+(?:destroyed|broken|smashed|gone|burn(?:ed|t)|killed|dead|closed|intact|there|standing|alive|open)|stands?|lives?|exists?|burns?|remains?))(?=\s*(?:$|[,.;!]|and\b|but\b))", re.I)
LIMIT = re.compile(rf"\b(?:limit|keep|cap|restrict)(?:s|ed)?\s+(?:the\s+)?(?:(?:number|count|amount)s?\s+of\s+)?(?P<who>(?!it\b|them\b)[\w' -]+?)(?:\s+(?:count|numbers?|amounts?))?(?P<where>\s+(?:in|on|at|near)\s+(?:the|this|our)\s+[\w' -]+?)?"
                   rf"\s+(?:to|at|under|below)\s+(?:(?:just|only|about)\s+)*(?P<n>{N})(?:\s+big\s+guy)?(?:\s+(?:max(?:imum)?|{AT_ONCE}))?\b", re.I)
MOST = tuple(re.compile(said, re.I) for said in (
    rf"\b(?:(?:but|and|just|only|please)\s+)*not\s+(?:too|so|that)\s+(?P<n>many)(?:\s+of\s+them)?\s+{AT_ONCE}",
    rf"\b{THEY}(?:there\s+)?(?:(?:are|is|be)\s+)?(?:never|not|no)\s+more\s+than\s+(?P<n>{N})\b(?:\s+(?:of\s+(?:them|those|these)|enem(?:y|ies)|creatures?|monsters?)\b)?(?:\s+{AT_ONCE})?",
    rf"\b(?:but\s+|with\s+|like\s+|and\s+)*(?:at\s+most|up\s+to|max(?:imum)?\.?(?:\s+of)?|an?\s+(?:max(?:imum)?|(?:enemy\s+)?limit)\s+of)\s+(?P<n>{N})\b(?:\s+of\s+(?:them|those))?(?:\s+{AT_ONCE})?",
    rf"\b(?:just\s+|only\s+)?(?P<n>{N})\s+(?:(?:of\s+them\s+)?(?:max(?:imum)?|at\s+most)\b|(?:of\s+them\s+)?at\s+(?:once|a\s+time|the\s+same\s+time)\b)(?:\s+{AT_ONCE})?",
    rf"\blimit(?:s|ed)?\s+(?:(?:it|them|that|this)\s+)?(?:to|at)\s+(?:(?:just|only)\s+)*(?P<n>{N})\b(?:\s+(?:max(?:imum)?|{AT_ONCE}))?"))
TOTAL = re.compile(rf"\b{THEY}(?:there\s+(?:are|should\s+be)\s+)?{ROUGH}(?P<n>{N})\s+(?:of\s+them(?:\s+(?:in\s+)?(?:total|all\s+together|altogether|in\s+all))?|in\s+(?:total|all)|altogether|all\s+together)\b(?!(?<=of\sthem)\s+(?!and\b|but\b|with\b|then\b)\w)", re.I)
STRONGER = re.compile(r"\b(?:(?:and|but|that|which|who|they|each|every|the|one|wave|group|time|of|them|is|are|gets?|getting|becom(?:es?|ing)|grows?|growing|a|bit|little|always|with|then)\s+)*(?:stronger|harder|tougher|deadlier|more\s+(?:dangerous|difficult))"
                      r"(?:\s+(?:(?:each|every)\s+(?:time|wave|round)|than\s+(?:the\s+)?(?:last|one\s+before|previous|before)(?:\s+(?:one|wave))?|with\s+(?:each|every)\s+(?:wave|time|round)|and\s+(?:stronger|harder|tougher)|from\s+(?:wave|time)\s+to\s+(?:wave|time)))*", re.I)
A_FIGHT = r"(?:(?:surprise|boss|little|small|big)\s+)?(?:ambush|encounter|fight|battle|attack|surprise|trap)(?:e?s)?"
IT_IS = r"(?:it|they|this|that|the\s+[\w'-]+)\s+(?:shall|should|must)\s+be"
VERY = r"(?:(?:very|really|quite|rather|pretty|all)\s+)*"
EASY, HARD = rf"{VERY}(?:easy|weak|simple|harmless)", rf"{VERY}(?:hard|tough|difficult|dangerous|deadly|strong|challenging)"
TOO = ((-2, re.compile(r"\b(?:(?:and|but|that|nothing|not|they|is|are|it|a|bit|little|much|far|still|now|make|get|gets)\s+)*(?:easier|weaker|less\s+(?:hard|difficult|dangerous|deadly)|too\s+(?:hard|strong|difficult|dangerous|deadly|tough))\b(?!\s+(?:to|for\s+them\s+to)\b)", re.I)),
       (2, re.compile(r"\b(?:(?:and|but|that|nothing|not|they|is|are|it|a|bit|little|much|far|still|now)\s+)*too\s+(?:easy|weak|simple|boring)\b", re.I)),
       (-2, re.compile(rf"\b(?:make|keep)\s+(?:it|them|this|that|the\s+[\w'-]+)\s+{EASY}\b", re.I)), (2, re.compile(rf"\b(?:make|keep)\s+(?:it|them|this|that|the\s+[\w'-]+)\s+{HARD}\b", re.I)),
       (-2, re.compile(rf"\b{IT_IS}\s+{EASY}\b|\b{EASY}\s+(?={A_FIGHT}\b)", re.I)), (2, re.compile(rf"\b{IT_IS}\s+{HARD}\b|\b{HARD}\s+(?={A_FIGHT}\b)", re.I)),  # "a tough fight at the gate": nobody is called tough
       *((shift, re.compile(rf"(?:^|(?<=[,;.:!]))\s*(?:(?:and|but|something|rather|quite)\s+)*{how}(?=\s*(?:$|[,.;!]))", re.I)) for shift, how in ((-2, EASY), (2, HARD))))  # "goblins at the gate, easy please"
SEA = r"(?!\s+(?:of|on|from)\s+the\s+(?:sea|ocean|lake|water|shore|beach))"  # those waves are water
WAVES = re.compile(rf"\bwave\s+(?:after|upon)\s+wave(?:\s+of)?\b|\b(?:in\s+|with\s+|as\s+)?(?:(?P<n>{N})\s+)?(?:(?:big|small|separate|different|enemy)\s+)?(?:waves?|rounds){SEA}\b{SEA}(?:\s+(?:of|with))?", re.I)
PAUSE = re.compile(rf"\b(?:(?:and|with|every|each)\s+)*(?:(?:a|an)\s+(?:break|pause|delay|gap)\s+of\s+)?{TIME}\s+(?:in\s+between|between|apart|after\s+(?:each|one\s+an)other)(?:\s+(?:them|each(?:\s+(?:one|wave|group|of\s+them))?|(?:the\s+)?(?:waves|groups|two)))?", re.I)
# Which of several: "the first wave is four goblins, the second two ogres". The mark stands between them then
NEXT = "\ue0ff"
ORDER = re.compile(rf"\b(?:and\s+|then\s+)*(?:(?:the|a|in\s+the|for\s+the|as\s+the)\s+|(?=\w+\s+(?:waves?|groups?|rounds?)\b))(?P<which>first|second|third|fourth|fifth|sixth|next|last|final)\s*(?:(?:waves?|groups?|rounds?|ones?)\s*(?:(?:is|are|has|have|brings?|consists?\s+of|of|with|comes?\s+with)\b|:)?|(?=\s(?:{N}|an?)\s))", re.I)
ONCE = r"(?:(?:only|just|but|and|always|them|it|that|so|make|happen|happens)\s+)*"
A_TIME = {
    "rain": rf"{ONCE}(?:(?:when|if|while|during|in)\s+(?:it(?:'s|\s+is)?\s+rain(?:s|ing)|(?:the\s+|a\s+)?(?:rain(?:y\s+weather)?|storms?|stormy\s+weather)|raining)(?:\s+only)?|(?:stormy|rainy)(?=\s+(?:nights?|days?)))",
    "night": rf"{ONCE}(?:(?:at|by|during|in|through)\s+(?:the\s+)?(?:nights?(?:[- ]?times?)?|dark(?:ness)?(?:\s+hours)?|hours\s+of\s+darkness)|(?:after|from)\s+(?:dark|sunset|nightfall)|(?:when|once|while|as\s+soon\s+as)\s+(?:it(?:'s|\s+is|\s+gets|\s+turns)\s+(?:dark|night)"
             rf"|night\s+falls|the\s+sun\s+(?:is\s+down|sets|goes\s+down|has\s+set))|night[- ]?time|nightly|(?:every|each)\s+night|nights|(?:from\s+)?(?:dusk|sunset|nightfall|evening)\s+(?:to|till|until)\s+(?:dawn|sunrise|morning))(?:\s+(?:time\s+)?only)?",
    "day": rf"{ONCE}(?:(?:at|by|during|in|through)\s+(?:the\s+)?(?:day(?:[- ]?time|s|light)?(?:\s+time|\s+hours)?|broad\s+daylight)|(?:when|once|while|as\s+soon\s+as)\s+(?:it(?:'s|\s+is|\s+gets)\s+(?:light|day)|the\s+sun\s+(?:is\s+up|rises|comes\s+up|shines))|day[- ]?time|daily|(?:from\s+)?(?:dawn|sunrise|morning)\s+(?:to|till|until)\s+(?:dusk|sunset|nightfall|evening|night))(?:\s+only)?",
    "snow": rf"{ONCE}(?:when|if|while|during|in)\s+(?:it(?:'s|\s+is)?\s+snow(?:s|ing)|(?:the\s+|a\s+)?(?:snow(?:fall|storms?)?|blizzards?)|snowing)(?:\s+only)?",
    "23-2": rf"{ONCE}(?:at|around)\s+midnight(?:\s+only)?", "11-14": rf"{ONCE}(?:at|around)\s+(?:noon|midday)(?:\s+only)?", "5-8": rf"{ONCE}(?:at|around)\s+(?:dawn|sunrise)(?:\s+only)?", "17-20": rf"{ONCE}(?:at|around)\s+(?:dusk|sunset)(?:\s+only)?"}
A_TIME = {word: re.compile(rf"\b{said}\b", re.I) for word, said in A_TIME.items()}
CLOCK = {word: n for n, word in enumerate("midnight one two three four five six seven eight nine ten eleven twelve".split())} | {"noon": 12, "midday": 12}
AN_HOUR, OF_THE_DAY = rf"\d{{1,2}}|{'|'.join(CLOCK)}", r"(?:\s*(?:o'?\s?clock|h\b|:00))?(?:\s*(?P<{}>[ap]\.?m\b\.?|at\s+night|(?:in|at)\s+(?:the\s+)?(?:night|morning|evening|afternoon)))?"
HOURS = re.compile(rf"\b{ONCE}(?:from|between)\s+(?P<a>{AN_HOUR}){OF_THE_DAY.format('of_a')}\s*(?:to|until|till|and|-)\s*(?P<b>{AN_HOUR}){OF_THE_DAY.format('of_b')}(?=\s*(?:$|[^\w\s]|(?:and|but|only|at|in|on|by|near|when|with|while|or|then|there)\b))", re.I)  # "between two and four goblins" is no time
A_PARTY = re.compile(rf"\b(?:(?:for|with|as|we\s+are|we're)\s+(?:(?:a|our|my)\s+)?(?:party|group|team)|(?:a\s+)?party)\s+of\s+(?P<a>{N})(?=\s*(?:$|[,.;!]|(?:players|heroes|people|adventurers|(?:(?:at|of|with|on)\s+)?(?:level|lvl))\b))(?:\s+(?:players|heroes|people|adventurers))?|\bfor\s+(?P<b>{N})\s+(?:players|adventurers|characters|heroes|people)\b", re.I)
GONE = re.compile(r"^\W*(?:(?:please|can\s+you|now)\s+)*(?:remove|delete|take\s+away|take(?=\s[^\x22']{1,60}\s(?:away|out|off)\W*$)|get\s+rid\s+of|clear(?:\s+away)?)\s+(?P<what>.+?)(?:\s+(?:away|out|off))?\W*$", re.I)

FEW = rf"\d{{1,2}}|{'|'.join(word for word, n in CLOCK.items() if 0 < n and word not in ('noon', 'midday'))}"
RANGE = re.compile(rf"(?<!from\s)(?<!level\s)(?<!levels\s)\b(?:between\s+(?P<a>{FEW})\s+and\s+(?P<b>{FEW})|(?P<c>{FEW})(?:\s*[-–]\s*|\s+(?:to|or)\s+)(?P<d>{FEW}))(?=\s+(?!(?:o'?\s?clock|h|[ap]\.?m|and|but|at|in|on|by|when|with|only)\b)[a-z])", re.I)  # "2-4 goblins", "every 10 to 20 seconds"

# ---- when a group comes ----------------------------------------------------------------------------------------
WHEN = r"(?:only\s+)?(?:when(?:ever)?|once|as\s+soon\s+as|if|after)\s+"
DEAD = r"(?:dead|killed|slain|gone|defeated|beaten|down|fallen|dies?|died|falls?|fell|lost|cleared|finished|wiped\s+out|destroyed)"
THOSE = (r"(?:(?:all|both|most|each|every\s+one|everyone|everybody|every)(?:\s+of\s+(?:them|those|these))?(?:\s+the\s+\w+)?|the\s+(?:last|first|others?|rest|previous|second|third)(?:\s+(?:(?:one|wave|group|enem(?:y|ies)|two|three|few)s?(?:\s+of\s+them)?|of\s+(?:them|those)))?|they(?:\s+all)?|those|these|it|that)")
KILLS = r"(?:(?:i|we|you|they|the\s+(?:party|players?|heroes)|somebody|someone)\s+(?:have\s+|has\s+)?(?:kill(?:s|ed)?|slays?|defeat(?:s|ed)?|beat(?:s|en)?|clear(?:s|ed)?|finish(?:es|ed)?)\s+)"
SOMEBODY = r"(?:somebody|someone|anybody|anyone|(?:the|a|any)\s+(?:party|players?|heroe?s?|character|thief)|players|i|we|you|they|people)"
WHENEVER = re.compile(rf"\b(?:(?:every|each)\s+(?:single\s+)?time(?:\s+(?:when|that))?|whenever)\s+(?={SOMEBODY}\s)", re.I)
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
        r"at|by|to|for|during|because|every|again|shall|should|must|will|would|can|may|has|have|had|needs?|gets?|becomes?|each\s+(?:with|of)|area(?=\s*$)|spot(?=\s*$)|scene(?=\s*$)|encounter(?=\s*$))")
SO_MANY = r"(?:two|three|four|five|six|seven|eight|nine|ten|twelve|several|(?<!room\s)(?<!chamber\s)(?<!hall\s)(?<!number\s)\d{1,2})"
SO_MANY = rf"{SO_MANY}\s+(?!(?:{STOP}|{SO_MANY})\b)[a-z]"  # "in room 3 four goblins" is in room 3
A_PLACE = rf"(?:(?:the|a|an|our|my|its|their|each|every|both|this|that|some|all)\s+)?(?:very\s+)?(?:(?!{STOP}\b)[\w'\ue100\ue101.+-]+)(?:\s+(?!{STOP}\b|{SO_MANY})[\w'\ue100\ue101.+-]+){{0,4}}(?:\s+(?:of|to|into)\s+(?:the|a|an|this|that|our|my|its|their)\s+(?!{STOP}\b)[\w'-]+(?:\s+(?!{STOP}\b)[\w'-]+){{0,3}})?"
WHERE = re.compile(rf"(?:\b(?P<hides>{HIDES})\s+)?\b(?:(?P<from>{FROM})|(?P<at>{AT}))\s+(?P<what>{A_PLACE})(?:\s+(?:ambush\s+)?(?:area|spot|scene|encounter)\b)?", re.I)
TO = re.compile(r"(?:to|into|onto|for|towards?)\b", re.I)
NO_THING = re.compile(r"(?:(?:the|a|an|one|each|every|its|some|far|dark|very)\s+)*(?:corners?|middle|cent(?:er|re)|walls?|sides?|ends?|back|front|floor|ground|edges?|air|open|distance)(?:\s+of\s+(?:the|this|that|it|a)\b(?:\s+(?:room|area|chamber|map))?)?", re.I)  # "in the corner": nothing is called so
FOR_IT = re.compile(r"\s+(?:ambush(?:es)?|encounters?|fights?|scene|defen[cs]e|area|spot|system)$", re.I)  # "for the bridge ambush area" is about the bridge
SCENE = re.compile(r"^(?:an?\s+|the\s+|make\s+)*(?P<what>[\w' -]+?)\s+scene$", re.I)
THE_PARTY = (r"(?:(?:(?:the|our|my|a|any|some|all|every|passing|lone|unwary|innocent)\s+)*(?:party|players?|heroe?s?|adventurers?|group|travell?ers?|wanderers?|caravans?|merchants?|traders?|pilgrims?|visitors?|intruders?|strangers?|people|passers-?by)|us|me|you|them)\b")
# From which side they come: as somebody sees it who walks in there, or by the compass. "From behind the rocks", "at the back of the cave" and "from the east gate" are places, so nothing may follow that belongs to it
BOTH_SIDES, BEHIND, AHEAD, LEFT, RIGHT = "from both sides", "from behind", "from the front", "from the left", "from the right"
POINTS = tuple(f"from the {point}" for point in ("east", "northeast", "north", "northwest", "west", "southwest", "south", "southeast"))  # counterclockwise, as the game counts
AHEAD_OR_BEHIND = r"(?:in\s+front|front|ahead|before|behind|back|rear)"
A_POINT = r"(?:(?:north|south)(?:[\s-]?(?:east|west))?|east|west)(?:ern)?"
SIDES = re.compile(rf"\b(?:(?P<n>{N})\s+)?(?:from|on|at)\s+(?:both|two|all|each|every|either)\s+(?:sides?|directions?|flanks?)\b(?:\s+of\s+(?P<of>{A_PLACE}))?|\bfrom\s+(?:everywhere|all\s+(?:around|over))\b", re.I)
TWO_SIDES = re.compile(rf"\b(?:(?:from|on|to|in|at)\s+)?(?:the\s+|their\s+)?(?P<a>left|right|{AHEAD_OR_BEHIND}|{A_POINT})\s+and\s+(?:(?:from|on|to|in|at)\s+)?(?:the\s+|their\s+)?(?P<b>left|right|{AHEAD_OR_BEHIND}|{A_POINT})(?:\s+sides?)?(?=\s*(?:$|[^\w\s'-]|of\s|{STOP}\b))", re.I)  # "from ahead and behind": no joint
SURROUNDS = re.compile(r"\b(?:surround(?:s|ed|ing)?|encircl(?:es?|ed|ing)|close(?:s)?\s+in)\b", re.I)
FROM_WHERE = r"(?:from|on|at|to)\s+(?:(?:the|their|our|your|my)\s+(?:(?:party|players?|heroes)'?s?'?\s+)?)?"
A_SIDE = re.compile(rf"\b(?:(?:right|straight|directly)\s+)?(?:(?:(?P<behind>from\s+(?:behind|(?:the|their|our|your)\s+(?:rear|backs?))(?:\s+{THE_PARTY})?|(?:from\s+)?behind(?:\s+(?:{THE_PARTY}|(?:their|our|your|his|her|my)\s+backs?))?)"
                    rf"|(?P<ahead>from\s+(?:ahead|in\s+front|the\s+front|the\s+(?:other|opposite|far)\s+(?:side|end))(?:\s+of\s+{THE_PARTY})?|(?:from\s+)?(?:in\s+front|ahead)(?:\s+of\s+{THE_PARTY})?))(?=\s*(?:$|[^\w\s'-]|{STOP}\b))"
                    rf"|{FROM_WHERE}(?:(?P<left>left)|(?P<right>right)|(?P<point>{A_POINT}))(?:[\s-]+hand)?(?:\s+(?:side|flank))?(?:\s+of\s+(?P<of>{A_PLACE}))?(?=\s*(?:$|[^\w\s'-]|(?:{STOP})\b|(?:{N}|an?|some)\s)))", re.I)
NO_SIDE = re.compile(r"\b(?:from|out\s+of)\s+(?:(?P<up>above|below|overhead)|nowhere|the\s+blue|thin\s+air)(?=\s*(?:$|[^\w\s'-]|(?:and|at|in|on|when|with)\b))", re.I)
THE_WHOLE = re.compile(rf"(?:(?:the|this|that|our|my)\s+)?(?:roads?|paths?|way|streets?|trails?|tracks?|corridors?|passages?|tunnels?|area|map|land|region|module|{THE_PARTY})", re.I)  # "on the left side of the road" is on the left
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
                    rf"|(?:(?:comes?|walks?|pass(?:es)?|enters?|arrives?|approach(?:es)?|appears?|shows?\s+up)(?:\s+(?:(?:the|this|that)\s+(?:room|area|place|zone|map|spot|scene|trigger)|{BY_HERE}))*|{WALKS}(?:\s+{BY_HERE})+(?:\s+(?:the|this|that)\s+(?:room|area|place|zone|map|spot|scene|trigger)\b)?)(?=\s*(?:$|[,.;:!?]|(?:and|but|then|or|with|the|an?|some|{N})\b)))", re.I)
ONE_MORE = re.compile(r"^\W*(?:(?:and|then|now|also|please|make|put|add)\s+)*(?:another|one\s+more)(?:\s+one)?(?=\s+(?:in|at|on|near|by|behind|beside|before|from|for|with|where|further)\b)", re.I)  # "another one at the gate: two ogres"
THEM = rf"(?:ambush(?:es)?|surprises?|attacks?|waylays?|jumps?|raids?|robs?)\s+{THE_PARTY}"
SUFFER = re.compile(rf"\b(?:{THE_PARTY}|(?:(?:the|an?|some|all|every|any|our|my)\s+)?(?!(?:and|but|then|or|which|who|that|it|to)\b)[\w'-]+)\s+(?:(?:is|are|gets?|getting|will\s+be|(?:shall|should|must)\s+be)\s+)(?:(?:then|suddenly|also|always|often|sometimes)\s+)*(?:ambushed|attacked|waylaid|surprised|raided)\s+by\b", re.I)  # "merchants are ambushed by two wolves": they are not who comes
BY = re.compile(r"\b(ambush(?:ed)?|attack(?:ed)?|fight|encounter|raid(?:ed)?|surprised?)\s+by\b", re.I)
FIGHT = re.compile(rf"\b{THEM}\b|" r"\b(?:an?\s+|the\s+|some\s+|this\s+|another\s+)?(?:(?:nasty|good|nice|small|big|little|simple|random|enemy|surprise|deadly|boss)\s+)*(?:ambush(?:es)?|encounters?|fights?|battles?|attacks?|spawn(?:ers?|\s+points?)|surprise|trap|scene|setup)(?:\s+(?:set[ -]?up|area|spot|scene|encounter|point))?"
                   r"(?:\s+(?:of|with|by|against|for|from|where))?(?=\s|$)|\bambushed\s+by\b", re.I)
BOSS = re.compile(r"\b(?:as\s+)?(?:(?:the|a|an|their|its|our)\s+)?(?:(?:final|last|end|big|giant|main)\s+)?(?:boss(?:es)?|leaders?|captains?|warlords?|chiefs?|chieftains?|commanders?|ringleaders?)\b", re.I)
BOSS_LAST = re.compile(r"\b(?:final|last|end)[ -]?boss\b|\bboss\b.*\b(?:at|in)\s+the\s+end\b(?!\s+of)", re.I)
OF_THEM = re.compile(rf"(?:(?:and|but|with)\s+)?(?:(?P<n>{N})\s+of\s+(?:them|those|these)|the\s+(?:other\s+{N}|others?|rest|remaining(?:\s+(?:{N}|ones?))?)(?:\s+of\s+them)?)\b", re.I)
MORE = re.compile(r"\b(?:reinforcements?|re-?enforcements?|back-?up|more\s+(?:of\s+(?:them|those|the\s+same)|enem(?:y|ies)|monsters?)|more|others?|another\s+(?:group|wave|one|few)|help|support|friends|(?:the\s+)?(?:rest|same)(?:\s+of\s+them)?|new\s+ones)\b", re.I)
REINFORCED = re.compile(r"\b(?:re-?inforcements?|re-?enforcements?|back-?up|support|re-?inforces?)\b", re.I)
ALIVE = r"(?:(?:com(?:es?|ing)|spring(?:s|ing)?)\s+(?:alive|(?:back\s+)?to\s+life)|wak(?:es?|ing)(?:\s+up)?|awak(?:es?|ens?|ening)|stir(?:s|ring)?|moves?)"
VERBS = re.compile(rf"\b(?:(?:who|that|which|they|it|he|she|only|also|always|just|then|all|will|would|should|shall|must|can|may|might|to|be|being|is|are|was|were|has|have|had|gets?|starts?|begins?|try|tries)\s+)*(?:{ALIVE}|" r"comes?|coming|came|arriv(?:es?|ing|ed)|appear(?:s|ing|ed)?|attack(?:s|ing|ed)?|wait(?:s|ing|ed)?|hid(?:es?|ing|den)|lurk(?:s|ing)?|"
                   r"jump(?:s|ing)?|leap(?:s|ing)?|ris(?:es?|ing)|spawn(?:s|ing|ed)?|show(?:s|ing)?\s+up|pop(?:s|ping)?(?:\s+(?:up|out))?|crawl(?:s|ing)?|climb(?:s|ing)?|charg(?:es?|ing)|storm(?:s|ing)?|rush(?:es|ing)?|ambush(?:es|ing|ed)?|stand(?:s|ing)?|sit(?:s|ting)?|sleep(?:s|ing)?|guard(?:s(?=\s+(?:the|an?|it|our|my|his|her|their|this)\b)|ing)|emerg(?:es?|ing)|"
                   r"enter(?:s|ing)?|join(?:s|ing)?|help(?:s|ing)?|follow(?:s|ing)?|gather(?:s|ing)?|liv(?:es?|ing)|reinforc(?:es?|ing)|block(?:s|ing)?(?:\s+(?:the|their|our|your)\s+(?:way|road|path|passage)\b(?!\s+to\b))?|roam(?:s|ing)?|prowl(?:s|ing)?|exist(?:s|ing)?|fight(?:s|ing)?|happen(?:s|ing)?|set[ -]?up|placed?|there|here|"
                   r"drop(?:s|ping)?|descend(?:s|ing)?|swoop(?:s|ing)?|burst(?:s|ing)?|lung(?:es?|ing)|pounc(?:es?|ing)|creep(?:s|ing)?|sneak(?:s|ing)?|slither(?:s|ing)?|march(?:es|ing)?|pour(?:s|ing)?|dash(?:es|ing)?|surround(?:s|ing)?|encircl(?:es?|ing)|walk(?:s|ing)?|awak(?:es?|ens?|ing)|"
                   r"land(?:s|ing)|harass(?:es|ing)?|hunt(?:s|ing)?|chas(?:es?|ing)|stalk(?:s|ing)?|circl(?:es?|ing)|threaten(?:s|ing)?|approach(?:es|ing)?|pretend(?:s|ing)?(?:\s+to)?|"
                   r"materiali[sz](?:es?|ing)|surpris(?:es?|ing)|(?:fl(?:y|ies|ying)|swarm(?:s|ing)?|break(?:s|ing)?|step(?:s|ping)?|run(?:s|ning)?|fall(?:s|ing)?|dig(?:s|ging)?|turn(?:s|ing)?|wak(?:es?|ing)|clos(?:es?|ing)|li(?:es?|ying))\s+(?:in(?:\s+wait)?|out|down|over|up|around|through|forward)|fall(?:s|ing)?(?=\s*$))\b"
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
AT_ONCE_THEN = re.compile(r"\b(?:all\s+)?(?:at\s+once|(?:right|straight)\s+away|immediately|at\s+the\s+same\s+time)\b", re.I)  # which they do anyway if nobody says more
THEIR_END = re.compile(rf"\b({WHEN})(?:both\s+|all\s+)?(?:the|these|those)\s+[\w'-]+(?:\s+[\w'-]+)?(?:\s*,\s*(?:the\s+)?[\w'-]+(?:\s+[\w'-]+)?)*\s*,?\s+and\s+(?:the\s+)?[\w'-]+(?:\s+[\w'-]+)?\s+(?:are|have\s+been|were)\s+(?:all\s+|both\s+)?{DEAD}\b", re.I)  # "when the goblins and the archers are dead"
# What has no life until then: "two stone lions come to life", "the statue of a knight wakes", "the suits of armor stir"
LIFELESS = re.compile(r"(?:[\w'-]+\s+){0,2}?(?:(?P<thing>statues?|idols?|sculptures?|effig(?:y|ies)|suits?\s+of\s+armou?r|armou?rs?)(?:\s+of\s+(?:(?:an?|the|some|old|ancient)\s+)*(?P<of>[\w'-]+(?:\s+[\w'-]+)?))?|(?:stone|marble|bronze|granite|petrified)\s+(?P<who>(?!(?:golems?|giants?)\b)[\w'-]+))", re.I)
OPENS_IT = re.compile(rf"(?P<when>\b{WHEN}{SOMEBODY}\s+{DOES})\s+(?:it|them)\b", re.I)  # "two skeletons climb out of the coffin when somebody opens it"
NAMED_LAST = re.compile(r"\b(?:the|an?|their|its|his|her)\s+(?P<what>[\w'-]+(?:\s+[\w'-]+)?)\s*(?:,\s*)?$", re.I)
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


def between(hit):
    """"2-4 goblins" are three, and "three or four" are four, as they always were here"""
    low, high = (CLOCK.get(word.lower(), 0) or int(word) for word in (hit["a"] or hit["c"], hit["b"] or hit["d"]))
    return str((low + high + 1) // 2) if low < high else hit[0]


def hours(hit):
    """"From ten to four", "from 10 pm to 4 am", "between six and eight in the evening" -> "22-4", "18-20". Who gives no part of the day and goes back on the clock means the night"""
    def of(word, part):
        n, part = CLOCK[word.lower()] if word.lower() in CLOCK else int(word), re.sub(r"[^a-z]", "", (part or "").lower())
        late = part == "pm" or "evening" in part or "afternoon" in part or "night" in part and n >= 6
        return n % 12 + 12 * late if part and n <= 12 else n, bool(part) or word.lower() in ("midnight", "noon", "midday")
    (a, sure), (b, too) = of(hit["a"], hit["of_a"]), of(hit["b"], hit["of_b"])
    if not sure and a <= 12 and (a > b or too and b - 12 > a):
        a += 12
    elif sure and not too and b <= 12 and a < b + 12 and a >= 12:
        b += 12
    return f"{a % 24}-{b % 24}"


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
    hits, text = cut(HOURS, text)  # before "at night": "from ten at night to four"
    only += [hours(hits[0])] if hits else []
    for word, times in A_TIME.items():
        hits, text = cut(times, text)
        only += [word] if hits else []
    more["only"] = " ".join(only)
    hits, text = cut(PAUSE, text)
    pause = seconds(hits[0]) if hits else pause
    hits, text = cut(NEVER, text)
    more |= {"again": 0} if hits else {}
    for pattern in AGAIN:
        if "again" not in more:
            hits, text = cut(pattern, text)
            more |= {"again": seconds(hits[0]) if "unit" in pattern.groupindex else LATER["each time" if hits[0]["each"] else "again"]} if hits else {}
    more |= {"again": -1} if anew and more.get("again") != 0 else {}
    reinforced = REINFORCED.search(text)
    hits, text = cut(EVERY, text)
    if hits and "again" not in more:  # "goblins every ten minutes" begin anew, "a rat every ten seconds" are more and more of them
        more["every" if seconds(hits[0]) < 120 or more.get("until") or reinforced else "again"] = seconds(hits[0])
    hits, text = cut(LIMIT, text, lambda hit: f" {hit['who']}{hit['where'] or ''} ")
    for pattern in MOST:
        if not hits:
            hits, text = cut(pattern, text)
    more |= {"most": min(number(hits[0]["n"]), 40) if hits[0]["n"].lower() != "many" else FEW_AT_ONCE} if hits else {}
    hits, text = cut(STRONGER, text)
    more["stronger"] = bool(hits)
    hits, text = cut(EACH_TIME, text)  # after "stronger each time"
    more |= {"again": LATER["each time"]} if hits and "again" not in more else {}
    for shift, pattern in TOO:
        hits, text = cut(pattern, text)
        more |= {"shift": shift} if hits else {}
    in_turn = lambda hit: hit[0] if ENDS.search(text[:hit.start()]) or OVER.match(text[hit.end():]) else " " if hit["which"].lower() == "first" else f" {NEXT} "  # "when the last one is dead" is no order
    text = ORDER.sub(in_turn, text)
    hits, text = cut(WAVES, text)
    if hits:
        waves = max(1, min(next((number(hit["n"]) for hit in hits if hit["n"]), 3), 10)) * (1 if re.search(r"\b(?:of|with)$", hits[0][0], re.I) else -1)  # below 0: what each of them is may be said one after the other
    return text, said._replace(**more), waves, pause


def comes(clause):
    """-> (when, seconds, what, the clause without that)"""
    for when, pattern in WHENS:
        if hit := pattern.search(clause):
            rest = " ".join(f"{clause[:hit.start()]} {clause[hit.end():]}".split())
            its = next((" ".join(hit[name].split()) for name in ("a", "b", "c") if name in pattern.groupindex and hit[name]), "")
            when = next((how for how, does in HOW_USED.items() if does.search(hit[0])), when) if when == "used" else when
            its = re.sub(r"^(?:its|their|his|her)\s", "the ", re.sub(r"\s+(?:from|off|out\s+of)\s+.*$", "", its), flags=re.I)  # "when somebody disturbs its tomb", "takes the sword from the pedestal"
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
        clause = BY.sub(r"\1 of", " ".join(f"{clause[:hit.start()]} {clause[end:]}".split()))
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


def by_compass(point):
    """"South-Western" -> "from the southwest" """
    return f"from the {re.sub(r'ern$|[^a-z]', '', point.lower())}"


def at_that(of):
    """"On the left side of the bridge" is at the bridge, and "on the left side of the road" is on the left"""
    return f" at {of} " if of and not THE_WHOLE.fullmatch(of) else " "


def side_of(clause):
    """From which side they come -> (one of the forms above or "", the clause without it)"""
    for hit in A_SIDE.finditer(clause):
        if re.search(r"\bthem$", hit[0], re.I) and not VERBS.search(clause[:hit.start()]):  # "two archers behind them" stand behind the goblins, "two archers appear behind them" are behind the party
            continue
        side = BEHIND if hit["behind"] else AHEAD if hit["ahead"] else LEFT if hit["left"] else RIGHT if hit["right"] else by_compass(hit["point"])
        return side, " ".join(f"{clause[:hit.start()]}{at_that(hit['of'])}{clause[hit.end():]}".split())
    return "", clause


def apart(where):
    """"behind the rocks from the left" -> ("behind the rocks", "from the left"), each of them "" if it isn't said"""
    side = next((side for side in (BOTH_SIDES, BEHIND, AHEAD, LEFT, RIGHT, *POINTS) if re.search(rf"(?:^|\s){side}$", where, re.I)), "")
    return where[:len(where) - len(side)].strip(), side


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
    words = re.sub(r"(?:(?:^|\s+)(?:in|to|of|at|on|for|from|by|a|an|the|so|are|is|be|shall|should|must|will|would|can|may))+$", "", words)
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
    if (it := OPENS_IT.search(text)) and (thing := NAMED_LAST.search(text[:it.start()])):
        text = f"{text[:it.start()]}{it['when']} the {thing['what']}{text[it.end():]}"
    quotes, lost, begins = [], [], ""
    text = QUOTE.sub(lambda hit: quotes.append(((hit[1] or hit[2]).strip(), bool(re.search(r"\bfirst\b", hit[0][:hit.start(1 if hit[1] else 2) - hit.start()], re.I)))) or f" \ue000{len(quotes) - 1}\ue001 ", TITLED.sub(lambda hit: f"{hit[1]}{hit[2] or hit[3]}", text))
    text = RANGE.sub(between, text)
    looks, text = cut(LOOKS, WHENEVER.sub(f" {ANEW} when ", text))
    lost += [" ".join(hit[0].split()) for hit in looks]
    text = COMING.sub(lambda hit: " in " if hit["into"] else " at " if hit["onto"] else " ", text)
    text = re.sub(r"\bblock(?:s|ing)?\s+(?=(?:the|their|our)\s+(?:way|road|path|route)\s+(?:to|from|into)\b)", "on ", text, flags=re.I)
    text = PASSING.sub(" ", BY.sub(r"\1 of", SUFFER.sub("ambushed by", ONE_MORE.sub("an ambush", WHOM.sub(whom, text)))))
    text = TWO_SIDES.sub(lambda hit: f" {BOTH_SIDES} " if hit["a"].lower() != hit["b"].lower() else hit[0], text)
    text = BOTH_WAYS.sub(r"\1_and_\2", SPOT.sub(lambda hit: ("" if re.search(r"\b(?:at|near|by|around|from|to)\s$", hit.string[:hit.start()], re.I) else " at ") + f"{hit[1]}\ue100{hit[2]}".replace(".", "\ue101"), text))
    text, said, waves, pause = settings(THEIR_END.sub(r"\1all of them are dead", text), Said(), lost)
    text = AT_ONCE_THEN.sub(" ", text)
    groups, place, waiting, once, bare, nobodys, all_from, parted = [], "", None, bool(BOSS_LAST.search(text)), False, "", "", None
    hits, text = cut(TOTAL, text)
    total, at = number(hits[0]["n"]) if hits else 0, 0
    for joint in [*JOINT.finditer(text), None]:
        clause, before, at = text[at:joint.start() if joint else len(text)], text[:at], joint.end() if joint else at
        says, by_first = next((quotes[int(hit[1])] for hit in KEPT.finditer(clause)), ("", False))
        if by_first:  # the first of all who come, wherever that is said
            begins, says = begins or says, ""
        clause = KEPT.sub(" ", clause)
        sides, clause = cut(SIDES, clause, lambda hit: at_that(hit["of"]))
        on_each = 2 * next((number(hit["n"]) for hit in sides if hit["n"]), 0)  # "bandits, three on each side"
        when, after, its, clause = comes(clause)
        if odd := UNKNOWN_WHEN.search(clause):
            lost.append(odd[0])
            clause = clause[:odd.start()]
        side, clause = side_of(clause)
        nowhere, clause = cut(NO_SIDE, clause)  # they come out of nowhere in any case, but nobody of them down from above
        there, thing, clause, others = place_of(clause)
        others += [hit[0] for hit in nowhere if hit["up"]]
        out = " ".join(filter(None, (thing, BOTH_SIDES if sides or not (side or thing) and SURROUNDS.search(clause) else side)))
        if own := OF_THEM.match(clause):
            groups, clause, parted = part_of(groups, own, parted, clause[own.end():].strip(), bool(there or out or when))
        fight = FIGHT.search(clause)
        who, many, boss, more, left = somebody(FIGHT.sub(" ", clause))
        boss, lost = boss or bool(fight and re.search(r"\bboss\b", fight[0], re.I)), [*lost, *others, *left]
        if not groups and many and not (who or boss or more):  # "a group of four, goblins and wolves"
            total = total or many
        if (home := HOMES.search(who)) and said.until and said.until.split()[-1].lower().rstrip("s") == home[0].strip().lower().rstrip("s"):
            who, many, boss = "", 0, False  # "a spider nest, a spider every ten seconds until the nest is gone": the nest is no spider
        who = HOMES.sub("", who)
        stood = (LIFELESS.fullmatch(who) if re.search(rf"\b{ALIVE}\b", clause, re.I) else None)
        if stood:
            stood, who = f"the {who}", re.sub(r"^suits?\s+of\s+(?=(?:[\w'-]+\s+)?armou?r$)", "", stood["of"] or stood["who"] or stood["thing"], flags=re.I)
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
                groups[last] = old._replace(many=old.many or on_each, where=old.where or out or (there if there != place else ""), says=old.says or says, **({"when": when, "seconds": after, "what": its} if when and not old.when else {}))
            elif out:
                waiting = waiting or ("", 0, "")
                place, nobodys, all_from = place or thing, out, apart(out)[1]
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
        if bare and groups and who and (out or there) and not (when or groups[-1].where) and re.search(r"\b(?:and|plus)\s*$|,\s*$" if sides else r"\b(?:and|plus)\s*$", before, re.I):  # "three wolves and two bandits from both sides": all of them. "Four bandits, two archers behind the rocks": only these
            groups[-1] = groups[-1]._replace(where=out or there)
        many = many or on_each
        groups.append(Group("" if more and not says_something(who) else who, many, out or there or all_from, when, after, its, says, boss, bool(re.search(r"\bwith\s*$", before, re.I)) and not boss and not many, stood or ""))
        bare = not VERBS.search(clause)
    if some := [n for n, group in enumerate(groups) if not group.many] if total else []:  # "thirty in all": all who have no number share them
        left = max(len(some), total - sum(group.many for group in groups))
        for n, at in enumerate(some):
            groups[at] = groups[at]._replace(many=left // len(some) + (n < left % len(some)))
    if not groups and nobodys and (more_ or nobodys != place):  # "an ambush at the bridge from both sides": whoever that will be
        groups = [Group(where=nobodys)]
    if len([group for group in groups if group.boss]) > 1:  # "a boss fight: an ogre chief with four goblins" has one
        groups = [group for group in groups if group.who or not group.boss] if any(group.who and group.boss for group in groups) else groups
    groups = their_end(shared_out(groups))
    if waves < 0 and len(heaps(groups)) == -waves:  # "two waves: first four goblins, then two ogres"
        waves = 0
    if waves:
        groups = in_waves(groups, abs(waves), pause)
    elif pause >= 0:
        groups = [group._replace(when="after", seconds=pause) if n and group.when in ("", "dead") else group for n, group in enumerate(groups)]
    if begins and groups and not groups[0].says:
        groups[0] = groups[0]._replace(says=begins)
    if groups and groups[0].when in ("dead", "after") and not more_:  # nobody is there before the first ones
        groups[0] = groups[0]._replace(when="", seconds=0)
    return said._replace(groups=tuple(groups), place=place.replace("\ue100", ", ").replace("\ue101", "."), lost=tuple(" ".join(KEPT.sub(" ", one).replace(NEXT, " ").replace("_", " ").split()) for one in lost if says_something(KEPT.sub(" ", one))))


def part_of(groups, own, parted, besides, more):
    """"Four bandits, two of them from behind": two less of those before, and the words for the others -> (the groups, what the clause is then: "two bandits", which group was parted)"""
    base = next((n for n in range(len(groups) - 1, -1, -1) if groups[n].who), None)
    if base is None or not (more or besides):
        return groups, f"{own[0]} {besides}", parted
    if own["n"]:
        left = max(groups[base].many - number(own["n"]), 0)
        who = groups[base].who
        groups = [*groups[:base], *([groups[base]._replace(many=left)] if left or not groups[base].many else []), *groups[base + 1:]]
        return groups, f"{own['n']} {besides or who}", base if left else None
    nameless = [n for n in range(base + 1, len(groups)) if not groups[n].who]  # "six goblins: two from the left, the others from the right"
    if parted is None and 0 < sum(groups[n].many for n in nameless) < groups[base].many:
        groups = [one._replace(who=groups[base].who) if n in nameless else one._replace(many=one.many - sum(groups[n].many for n in nameless)) if n == base else one for n, one in enumerate(groups)]
        parted = base
    if parted is None:
        return groups, f"{own[0]} {besides}", None
    rest = groups[parted]
    return [*groups[:parted], *groups[parted + 1:]], f"{rest.many or ''} {rest.who} {besides}", None


def shared_out(groups):
    """"Six goblins, three from the left and three from the right" are six"""
    for base, one in enumerate(groups):
        end = next((n for n in range(base + 1, len(groups)) if groups[n].who or groups[n].boss or not groups[n].many), len(groups))
        if one.who and one.many and not one.where and end - base > 2 and sum(part.many for part in groups[base + 1:end]) == one.many:
            return [*groups[:base], *(part._replace(who=one.who) for part in groups[base + 1:end]), *shared_out(groups[end:])]
    return groups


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
SOON = r"^\W*(?:(?:and|but|please|now|then|ok(?:ay)?|hey|better|rather|also|so|no|oh|actually|maybe|perhaps|(?:can|could|would|will)\s+you|let's)[\s,]+)*"
WISH = r"(?:(?:i|we)(?:'d|\s+would)?\s+(?:want|like|prefer|need|wish)\s+)?"
SCENES = r"(?:ambush(?:es)?|encounters?|nests?|spawners?|fights?|waves?|attacks?)"
A_SCENE = re.compile(rf"\b(?:an?|one|some|another)\s+(?:[\w'-]+\s+){{0,2}}?{SCENES}\b", re.I)
FOLLOWS = re.compile(rf"^\W*(?:and|also|then|plus|additionally|in\s+addition|add|with|but)\b|\b(?:add|put|send|bring|give)\b.+\b(?:to|into|in)\s+(?:the|that|this|our)\s+(?:[\w'-]+\s+){{0,2}}?{SCENES}\b"
                     rf"|\b(?:the|that|this|our)\s+(?:[\w'-]+\s+){{0,2}}?{SCENES}\b.*\b(?:gets?|needs?|has|have|shall|should|must)\b", re.I)
TURNS = ("first", "second", "third", "fourth", "fifth", "sixth")
A_WAVE = rf"(?:{'|'.join(TURNS)}|last|final)\s+(?:waves?|groups?|rounds?)"
WITHOUT = re.compile(rf"{SOON}(?:without|no|leave\s+out|remove|delete|drop|take(?:\s+(?:out|away))?|get\s+rid\s+of)\s+(?:the\s+|any\s+)?(?P<who>{A_WAVE}|(?!(?:more|ones?|it|them|that|this|those|these|all|everything|everybody)\b)(?:(?!{SCENES}\b)[\w'-]+)(?:\s+(?!{SCENES}\b|from\b|out\b|in\b|at\b)[\w'-]+){{0,3}})(?:\s+(?:from|out\s+of|in|at)\s+.*)?\W*$", re.I)
THE_SCENE = r"(?P<which>it|that|(?:the|this|that|our)\s+.*?\b(?:ambush(?:es)?|encounters?|nests?|spawners?|fights?)\b.*?)"
MOVES = tuple(re.compile(rf"{SOON}{said}\s+.+?)\W*$", re.I) for said in (
    rf"(?:move|shift|put|set|take)\s+{THE_SCENE}\s+(?P<to>(?:to|at|in|on|near|by|beside|before|behind)", rf"(?:make|have|let)\s+{THE_SCENE}\s+(?:(?:be|happen|start|begin|lie)\s+)?(?P<to>(?:at|in|on|near|by|beside|before|behind)",
    rf"{THE_SCENE}\s+(?:shall|should|must)\s+(?:be|happen|start|begin|lie)\s+(?P<to>(?:at|in|on|near|by|beside|before|behind)"))
# Who of them is meant
THE = r"\b(?:the|these|those|our|my|their|its)\s+"
EACH = rf"(?:(?:(?:all|both|each|every\s+one)\s+of\s+)?(?:them|those|these)(?:\s+all)?|they(?:\s+all)?|it|that|all|every(?:body|one)|(?:all\s+)?(?:the|these|those)\s+(?:enem(?:y|ies)|monsters?|creatures?|attackers?|foes?|guys)|(?:the|this|that|our)\s+{SCENES})"
ONE = r"(?:(?:that|this|the)\s+one|him|her|he|she)"
SOME = re.compile(rf"(?P<n>{N})\s+of\s+(?P<whom>.+)", re.I)  # "one of the goblins"
BE = r"(?:(?:shall|should|must|could|can|will|would|may)\s+(?:(?:all|both|rather|better|now|really|also|instead|actually|just|only)\s+)*(?:be|become|turn\s+into)|to\s+be|are|is|become)"
# Others come instead: who goes, and who comes. In the last but one nobody says where one name ends, "make the goblin archers wolves"
SWAPS = tuple(re.compile(rf"{SOON}{WISH}{said}(?:\s+instead)?\W*$", re.I) for said in (
    r"(?:(?:replace|swap(?:\s+out)?|exchange|trade|substitute)\s+(?P<whom>[^;:]+?)\s+(?:with|by|for|against)|(?:change|turn|make)\s+(?P<what>[^;:]+?)\s+(?:into|to))\s+(?P<new>.+?)", r"(?P<new>.+?)\s+(?:instead|in\s+place)\s+of\s+(?P<whom>.+?)",
    r"(?:instead|in\s+place)\s+of\s+(?P<whom>[^;:]+?)\s*(?:[,:]\s*|(?=\b(?:i|we|use|take|have|put|send|there|let|make)\b))(?P<new>.+?)", rf"(?P<whom>[^;:]+?)\s+{BE}\s+(?P<new>.+?)", r"(?:make|have|let)\s+(?P<both>.+?)",
    r"(?P<new>.+?)\s+(?P<whom>instead)"))
HOW_MANY = (re.compile(rf"{SOON}{WISH}(?:(?:add|put|send|use|have|with|make\s+it|there\s+(?:should|shall|must)\s+be)\s+)*(?:(?P<n>{N})\s+)?(?P<how>more|extra|additional|further|fewer|less)\s+(?P<who>[\w' -]+?)\W*$", re.I),
            re.compile(rf"{SOON}(?:(?P<n>{N})\s+)(?P<who>[\w' -]+?)\s+(?P<how>more|fewer|less)\W*$", re.I), re.compile(rf"{SOON}{WISH}(?:make\s+it\s+)?(?P<how>only|just)\s+(?P<n>{N})\s+(?P<who>[\w' -]+?)\W*$", re.I))
FELLOWS = "fellows"  # what they are called while a sentence about all of them, or about a wave, is read: "they come from both sides"
THEY_DO = re.compile(rf"{SOON}(?P<lead>(?:let|have|make|put|move|send|place)\s+)?(?P<whom>(?!(?:it|that)\b){EACH}|{THE}{A_WAVE})\s+(?=\S)", re.I)
SOME_DO = re.compile(rf"{SOON}(?:(?:let|have|make|put|move|send|place)\s+)?(?P<n>{N})\s+of\s+(?P<whom>{EACH}|{THE}(?:(?!{STOP}\b)[\w'-]+\s+){{0,2}}?(?!{STOP}\b)[\w'-]+)\s+(?={STOP}\b|{VERBS.pattern})", re.I)
THE_REST = re.compile(rf"{SOON}(?:(?:let|have|make|put|move|send|place)\s+)?the\s+(?:other\s+{N}|others?|rest|remaining(?:\s+(?:{N}|ones?))?)(?:\s+of\s+them)?\b\s*", re.I)
PUTS = re.compile(rf"{SOON}(?:put|move|place|send|station|post|shift|set|bring)\b", re.I)
AT_THE_START = re.compile(r"\b(?:at\s+once|(?:right|straight)\s+away|immediately|at\s+the\s+same\s+time(?:\s+as\s+(?:them|the\s+(?:others|rest)))?|(?:together\s+)?with\s+(?:them|the\s+(?:others|rest))|from\s+the\s+(?:very\s+)?(?:start|beginning))\b", re.I)
PARTS = re.compile(r"\s*(?:[,;.]\s*(?:(?:and|but|then)\s+)?|\b(?:and|but|then)\s+)(?=(?:(?:please|also|then|now)\s+)?(?:the|these|those|they|it|there|make|move|put|let|have|without|replace|change|turn|swap|only|no|remove|one|two|three|instead)\b)", re.I)


def alike(one, other):
    last = lambda text: naming.singular(text.lower().split()[-1]) if text.split() else ""
    return last(one) == last(other) != ""


def named(groups):
    return ", ".join(dict.fromkeys(group.who or "the leader" for group in groups if group.who or group.boss)) or "those who fight there anyway"


def heaps(groups):
    """Who comes together -> [[0, 1], [2]]"""
    out = []
    for n, group in enumerate(groups):
        if group.when or not n:
            out.append([])
        out[-1].append(n)
    return out


def which(groups, whom):
    """Who of an ambush somebody means with "them", "the archers", "the leader" or "the second wave" -> the numbers of these groups, none if nobody there is called so"""
    every, whom = range(len(groups)), " ".join(whom.split())
    if re.fullmatch(EACH, whom, re.I):
        return [n for n in every if not groups[n].boss] or [*every]
    if re.fullmatch(ONE, whom, re.I):
        some = [n for n in every if groups[n].boss] or [n for n in every if groups[n].many == 1] or [*every]
        if len(some) != 1:
            raise ValueError(f"Who is \"{whom}\"? There come {named(groups)}. Nothing was changed.")
        return some
    if len(names := re.split(r"\s*(?:,|\band\b)\s*", whom)) > 1:  # "the goblins and the archers"
        some = [which(groups, name) for name in names]
        return sorted({n for each in some for n in each}) if all(some) else []
    if hit := re.fullmatch(rf"(?:(?P<who>.+?)\s+(?:of|in|from)\s+)?(?:{THE})?(?P<turn>\w+)\s+(?:waves?|groups?|rounds?)", whom, re.I):
        waves, turn = heaps(groups), hit["turn"].lower()
        at = TURNS.index(turn) if turn in TURNS else len(waves) - 1 if turn in ("last", "final") else len(waves)
        return [n for n in (waves[at] if at < len(waves) else ()) if not hit["who"] or n in which(groups, hit["who"])]
    name = re.sub(rf"^(?:(?:all|both)\s+(?:of\s+)?)?(?:{THE})?(?:{N}\s+)?", "", place_of(whom)[2], flags=re.I).strip()
    if not name or re.search(rf"\b{STOP}\b|\s(?:an?|the|{N})\s", name, re.I):  # part of a longer sentence
        return []
    if BOSS.search(name):
        led, name = [n for n in every if groups[n].boss], BOSS.sub(" ", name)
        return [n for n in led if alike(groups[n].who, name)] or led
    word = naming.singular(name.lower().split()[-1])
    some = [n for n in every if alike(groups[n].who, name)] or [n for n in every if word in map(naming.singular, groups[n].who.lower().split())]
    return [n for n in some if not groups[n].boss] or some or [n for n in every if not (groups[n].who or groups[n].boss)]  # whoever nobody has named can be anybody


def less(groups, at):
    """Without some of them. Who would have come with those comes when they would have"""
    out = []
    for heap in heaps(groups):
        left, head = [groups[n] for n in heap if n not in at], groups[heap[0]]
        out += [left[0]._replace(when=head.when, seconds=head.seconds, what=head.what), *left[1:]] if left else []
    if out and out[0].when in ("dead", "after"):  # nobody is there before the first ones
        out[0] = out[0]._replace(when="", seconds=0)
    return out


def taking(old, new):
    """A group with what is said of it now, and with what was said before where nothing is"""
    when = {"when": new.when, "seconds": new.seconds, "what": new.what} if new.when else {}
    return old._replace(who=new.who or old.who, many=new.many or old.many, where=new.where or old.where, says=new.says or old.says, boss=new.boss or old.boss, maybe=old.maybe and not new.who, **when)


def swapped(groups, at, new):
    """Others come instead of some, from where and when those came. A number of them, or several, stand for all of those together, unless these were one wave after the other of the same"""
    own = at if len(new) == 1 and not new[0].many or len({(groups[n].who.lower(), groups[n].many) for n in at}) == 1 else at[:1]
    out, gone = [], []
    for n, old in enumerate(groups):
        if n in own:
            first = taking(old, new[0])
            out += [first, *(one._replace(where=one.where or first.where) for one in new[1:])]
        else:
            gone += [len(out)] if n in at else []
            out.append(old)
    return less(out, gone)


def counted(groups, words):
    """"more goblins", "one archer less", "only two wolves" -> the groups then, or None"""
    hit = next(filter(None, (pattern.match(words) for pattern in HOW_MANY)), None)
    at = which(groups, hit["who"]) if hit else []
    if not any(groups[n].who for n in at):  # "two more wolves", and none were there: these come in addition
        return None
    how, by, out = hit["how"].lower(), number(hit["n"] or ""), list(groups)
    for n in at:
        many = groups[n].many or 4
        out[n] = groups[n]._replace(many=by if how in ("only", "just") else max(1, many - (by or many // 2)) if how in ("fewer", "less") else many + (by or max(1, many // 2)))
    return out


def swap(groups, words):
    """"make them ghouls", "the mage should be a troll", "wolves instead of the goblins" -> (the groups then, what else is said), or None if the words are about something else"""
    if some := counted(groups, words):
        return some, Said()
    for pattern in SWAPS if not re.match(r"\W*(?:it|that)\s+is\b", words, re.I) else ():
        if not (hit := pattern.match(words)):
            continue
        if "both" not in pattern.groupindex:
            pairs = [(hit["whom"] or hit["what"], hit["new"])]
        elif each := re.match(rf"({EACH}|{ONE})\s+(.+)", hit["both"], re.I):
            pairs = [each.groups()]
        else:
            said, ends = hit["both"].split() if re.match(THE, hit["both"], re.I) else [], {word for group in groups for word in group.who.lower().split()[-1:]}
            pairs = [(" ".join(said[:n]), " ".join(said[n:])) for n in sorted(range(min(len(said) - 1, 5), 0, -1), key=lambda n: said[n - 1].lower() not in ends)]  # first the name as it was said before
        for whom, new in pairs:
            if out := put_in(groups, whom, new):
                return out
    return None


def put_in(groups, whom, new):
    """swap for one pair of names: who goes, and who comes"""
    some, there = SOME.fullmatch(whom) if not re.fullmatch(EACH, whom, re.I) else None, re.fullmatch(rf"there|{N}", whom, re.I)
    if re.match(rf"(?:{STOP}|{DEAD}|or)\b", new, re.I) or not (some or there) and re.match(rf"(?:an?|{N})\s", whom, re.I):  # "make four goblins and two wolves attack" begins something new
        return None
    many = re.fullmatch(rf"{ROUGH}(?P<n>{N})(?:\s+of\s+them)?", new, re.I)
    now = Said(groups=(Group(many=number(many["n"])),)) if many else read(new, True)
    if not now.groups or not all(many or group.who or group.boss for group in now.groups) or re.fullmatch(rf"{SCENES}|{EASY}|{HARD}", now.groups[0].who, re.I):  # "make it a nest", "make it hard"
        return None
    if whom.lower() == "instead" and firm(new, now.groups[0]) and which(groups, now.groups[0].who):  # "the goblins attack from behind instead"
        return None
    first, rest = now.groups[0]._replace(where=now.groups[0].where or now.place), now._replace(groups=(), place="")
    if there:  # "there should be six goblins", "three archers instead of two"
        at = which(groups, first.who) or [0] * (len(groups) == 1) if first.who else []
    else:
        at = which(groups, "them" if whom.lower() == "instead" else some["whom"] if some else whom)
    if len(now.groups) == 1 and re.fullmatch(EACH, whom, re.I):  # "make them goblin archers" is about the archers, if there are some
        at = [n for n in at if alike(groups[n].who, first.who) and (first.many or len(first.who.split()) > len(groups[n].who.split()))] or at
    if not at and BOSS.search(whom) and not re.search(rf"\b{STOP}\b", whom, re.I) and not any(group.boss for group in groups):  # they had no leader yet
        return [*groups, first._replace(many=first.many or 1, boss=True), *now.groups[1:]], rest
    if some and at and groups[at[0]].many not in range(1, number(some["n"]) + 1):
        old, n = groups[at[0]], number(some["n"])
        return [*groups[:at[0]], old._replace(many=max(0, old.many - n)), first._replace(many=first.many or n, where=first.where or old.where), *groups[at[0] + 1:]], rest
    return (swapped(groups, at, [first, *now.groups[1:]]), rest) if at else None


def moves(words):
    """"move it to the chest", "it should be at the chest" -> (which ambush, what is said of it then), or None"""
    for pattern in MOVES if not WITHOUT.match(words) else ():
        if hit := pattern.match(words):
            to = re.sub(r"^(?:to|into)\b", "at", hit["to"], flags=re.I)
            now = read(to, True)
            if now.place or pattern is MOVES[0]:
                return hit["which"], now._replace(place=now.place or to, groups=tuple(group for group in now.groups if group.who or group.boss))
    return None


def heard(words):
    """A sentence about somebody who comes -> (what is said, whether it says that they come at once, the THEY_DO if it is about all of them or a wave, the words that were read)"""
    if they := THEY_DO.match(words):
        words = f"{they['lead'] or ''}the {FELLOWS} {words[they.end():]}"
    words, at_once = re.sub(r"\s+instead\W*$", "", PUTS.sub("put", words), flags=re.I), []
    if not re.search(rf"\b(?:{WHEN}|{N}\s+(?:of\s+(?:them|those|these)\s+)?at\s)", words, re.I):  # "never more than four at once"
        at_once, words = cut(AT_THE_START, words)
    return read(words, True), bool(at_once), they, words


def firm(words, group):
    """Whether somebody speaks of them as of those one knows: "the archers", not "four archers" """
    return bool(re.search(rf"{THE}(?:{N}\s+)?(?:(?!{N}\b)[\w'-]+\s+){{0,2}}?{re.escape(group.who)}(?![\w'-])", words, re.I) if group.who else group.boss and re.search(rf"{THE}(?:[\w'-]+\s+)?{BOSS.pattern}", words, re.I))


def of(groups, group, they=None):
    """Which groups one is that a sentence speaks of"""
    return which(groups, they["whom"] if they and group.who == FELLOWS else "them" if group == Group(where=group.where) else " ".join(filter(None, (group.who, "leader" * group.boss))))


def both(before, words):
    """"The goblins should be wolves and the mage comes from the altar" -> (the first, the second), if each of them changes something by itself. Else None"""
    shouts = [hit.span() for hit in QUOTE.finditer(words)]
    for joint in PARTS.finditer(words):
        one, other = words[:joint.start()], words[joint.end():]
        if any(a < joint.end() and joint.start() < b for a, b in shouts) or re.search(rf"\b{WHEN}[^,;.]*$", one, re.I) or A_SCENE.search(words):  # "when the goblins and the archers are dead"
            continue
        if re.match(THE, other, re.I) and not VERBS.search(other) and not re.search(rf"\b{BE}\b", other, re.I) and swap(before.groups, one):  # "..., the archers ghouls"
            other = f"make {other}"
        with contextlib.suppress(ValueError):
            if changes(before, one) and (THE_REST.match(other) and the_rest(before, one, other) != on_top(before, one) or changes(on_top(before, one), other)):
                return one, other
    return None


def of_those(said, at, words):
    """What is said of some groups, whatever they are called: "the fellows ..." """
    after = on_top(said._replace(groups=tuple(one._replace(who=f"{one.who} {FELLOWS}") if n in at else one for n, one in enumerate(said.groups))), words)
    return after._replace(groups=tuple(one._replace(who=one.who.removesuffix(FELLOWS).strip()) for one in after.groups))


def the_rest(before, one, other):
    """"Two of them from behind, the others from the front": the others are those of whom the first part says nothing"""
    was, now = {group._replace(many=0) for group in before.groups}, on_top(before, one)
    return of_those(now, [n for n, group in enumerate(now.groups) if group._replace(many=0) in was], THE_REST.sub(f"the {FELLOWS} ", other))


def some_do(before, hit, words):
    """"Two of them come from behind": so many of the biggest group, or of those who are named"""
    n, groups = number(hit["n"]), [*before.groups]
    at = max((at for at in which(groups, hit["whom"]) if groups[at].many > n), key=lambda at: groups[at].many, default=None)
    if at is None:
        raise ValueError(f"So many of them don't come in one group. There come {named(groups)}. Nothing was changed.")
    groups[at:at + 1] = [groups[at]._replace(many=groups[at].many - n), groups[at]._replace(many=n)]
    return of_those(before._replace(groups=tuple(groups)), [at + 1], f"the {FELLOWS} {words[hit.end():]}")


def changes(before, words):
    """Whether a sentence does something to an ambush, or to those who come in it, and leaves nothing out"""
    now = on_top(before, words) if moves(words) or about(before, words) or not read(words, True).groups else before
    return not now.lost and now != before._replace(lost=())


def about(before, words):
    """Whether a sentence is about some of those who come in an ambush: "the archers stand behind the crate" is, "four archers behind the crate" begins another one"""
    words = plain(words)
    before = before._replace(groups=before.groups or (Group(),))
    if hit := WITHOUT.match(words):
        return bool(which(before.groups, hit["who"]))
    if A_SCENE.search(words):
        return False
    if they := THEY_DO.match(words) or SOME_DO.match(words):
        return bool(which(before.groups, they["whom"]))
    try:
        if swap(before.groups, words) or both(before, words):
            return True
    except ValueError:  # "that one", and there are several
        return True
    said, _, _, words = heard(words)
    first = next(iter(said.groups), None)
    at = of(before.groups, first) if first and firm(words, first) else []
    return bool(any(before.groups[n].who or before.groups[n].boss for n in at) or first and first.boss and not first.who and not says_something(BOSS.sub(" ", words)))


def nobody(words):
    """Who shall become others, if they are named: "the dragons should be wolves" -> "dragons", else "" """
    for pattern in SWAPS[:4]:
        if (hit := pattern.match(plain(words))) and (whom := hit["whom"] or hit["what"]) and re.match(THE, whom, re.I) and not re.search(rf"\b{STOP}\b", whom, re.I) and any(group.who for group in read(hit["new"], True).groups):
            return re.sub(THE, "", whom, flags=re.I)
    return ""


def told_anew(groups, at, new, at_once):
    """The groups with what is said of some of them. What they call, and when they come, is about the first one of these: other waves of the same come after it. Who came together with it still comes when he did"""
    out = [taking(one, new._replace(who="", when="", says=new.says if n == at[0] else "")) if n in at else one for n, one in enumerate(groups)]
    heap = next(heap for heap in heaps(groups) if at[0] in heap)
    if at_once:  # "the mage comes with them"
        rest, late = less(out, at), [out[n]._replace(when="", seconds=0, what="") for n in at]
        end = len(heaps(rest)[0]) if rest else 0
    elif new.when and set(heap) - set(at):
        rest, late, end = less(out, at[:1]), [taking(out[at[0]], new._replace(who=""))], heap[-1]
    else:
        return [taking(one, new._replace(who="")) if n == at[0] else one for n, one in enumerate(out)]
    return [*rest[:end], *late, *rest[end:]]


def joined(groups, new, beside, last):
    """One group more: with the first ones, or with those it is said to come with, "and two wolves with the leader", or after all others"""
    heap = [heap for heap in heaps(groups) if set(beside) & set(heap)] or ([] if last else heaps(groups)[:1])
    new = new._replace(who=new.who or max((groups[n] for n in (heap[0] if heap else range(len(groups)))), key=lambda one: (bool(one.who), one.many), default=new).who)
    end = heap[0][-1] + 1 if heap else len(groups)
    return [*groups[:end], new, *groups[end:]]


def their_end(groups):
    """"When the goblins are dead": if some of them come in the same ambush, it is about these and not about somebody who stands there"""
    return [one._replace(when="dead", what="") if one.when == "dies" and any(alike(other.who, one.what) for other in groups[:n]) else one for n, one in enumerate(groups)]


def on_top(before, words):
    """What is said now of an ambush, "without the archers" or "it comes back after ten minutes", on top of all that was said before -> Said"""
    words, moved, other, they, at_once = plain(words), None, None, None, False
    groups = list(before.groups or (Group(),))  # nobody said yet who comes: then these are whoever fights there
    before = before._replace(groups=tuple(groups))
    if two := both(before, words):
        return the_rest(before, *two) if THE_REST.match(two[1]) else on_top(on_top(before, two[0]), two[1])
    if hit := WITHOUT.match(words):
        if not (at := which(groups, hit["who"])):
            raise ValueError(f"No {hit['who']} come in that ambush, only {named(groups)}. Nothing was changed.")
        return before._replace(groups=tuple(less(groups, at)), lost=())
    stands = PUTS.match(words)
    if moved := moves(words):
        before, new = before._replace(place=moved[1].place), moved[1]
    elif other := swap(groups, words):
        groups, new = other
    elif hit := SOME_DO.match(words):
        return some_do(before, hit, words)
    else:
        new, at_once, they, words = heard(words)
    stands = stands or they or any(words[hit.end():].lstrip().lower().startswith(new.place.lower()) for hit in (*VERBS.finditer(words), *re.finditer(rf"\b{BE}\b", words, re.I)))  # "the archers wait at the altar", not "the archers at the bridge"
    beside, last = which(groups, hit[1]) if (hit := re.search(rf"\bwith\s+({ONE}|{THE}[\w' -]+?)\W*$", words, re.I)) else [], False
    for group in new.groups:
        at = of(groups, group, they)
        if not at and group.who == FELLOWS:
            raise ValueError(f"There is no {re.sub(THE, '', they['whom'], flags=re.I)} in that ambush. There come {named(groups)}. Nothing was changed.")
        if at and (not group.many or firm(words, group)):
            groups = told_anew(groups, at, group._replace(where=group.where or (new.place if stands and not moved else "")), at_once)
        else:
            last = last or bool(group.when) or group.boss
            groups = joined(groups, group, beside, last)
    if not new.groups and not new.place and groups:
        when, after, its, _ = comes(words)
        if when in ALL_WAIT:  # "only when somebody opens the chest": all of them wait for that
            groups[0] = groups[0]._replace(when=when, seconds=after, what=its)
    groups = their_end(groups)
    if groups and groups[0].when in ("dead", "after"):  # nobody is there before the first ones
        groups[0] = groups[0]._replace(when="", seconds=0)
    more = {name: value for name, value in new._asdict().items() if name not in ("groups", "place", "lost", "stronger", "shift") and value != getattr(Said(), name)}
    return before._replace(**more, groups=() if groups == [Group()] else tuple(groups), shift=before.shift + new.shift + 2 * new.stronger, lost=new.lost)


def all_of(sentences):
    """What was said of an ambush, one sentence after the other -> Said"""
    said = read(sentences[0])
    for words in sentences[1:]:
        said = on_top(said, words)
    return said
