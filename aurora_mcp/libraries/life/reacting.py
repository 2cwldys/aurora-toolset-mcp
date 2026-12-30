"""How somebody reacts, from the words of a sentence: "greets dwarves with 'Well met, cousin!'", "runs away and calls the guards when she is attacked", "if somebody draws a weapon, they say 'Put
that away!', and after ten seconds they attack", "follows whoever feeds it", "at noon they all come to the long table", "at ten the guards change places", "the shop is open from eight to six".
Each reaction becomes one line of text in a variable, which people can read and change: "sees dwarf | Well met, cousin!". scripts/au_react.nss acts by it, living.py writes it into the files.
What is read here goes on inside the sentence as signs that no other reader looks at (hidden), for who somebody is and what they do is read by others."""
import json
import re
from typing import NamedTuple

import dialogs
import doing
import furniture
import naming

HIDES, MASK = 0xF0000, 0x100000  # where the signs begin that stand for a reaction, and for something that is said
SIGN, SAID = "[\U000f0000-\U000fffff]+", "[\U00100000-\U0010ffff]"
WITH_VERB = rf"(?:\bbows?)?{SIGN}"  # with the verb that stands for it, see in_place
EVENTS = ("sees", "leaves", "weapon", "attacked", "robbed", "opened", "spell", "fed", "rain", "dies")  # what can happen, as the script calls it. And "hour12"
SWAP = "each other's place"  # where they are in the hours after they changed places


class Reacts(NamedTuple):
    rows: tuple = ()    # "WHEN WHO | what", each a variable AU_REACT_1, AU_REACT_2 ...
    times: tuple = ()   # ((hours "12-14" or "rain", do, how, what), ...): what they do then, and where
    does: tuple = ()    # ("follow", how, whom) or ("lead", how, where to)
    shop: str = ""      # the hours in which it is open, "8-18"
    keeps: str = ""     # "visit": it remembers players, "ever": also after the game was closed
    stops: tuple = ()   # the beginnings of rows that shall be gone, or "all"
    lost: tuple = ()    # what nobody understands, in the user's words
    watch: str = ""     # the thing that nobody may open, "chest": the one beside them

    def __bool__(self):
        return any(self)

    def __add__(self, other):
        return Reacts(self.rows + other.rows, self.times + other.times, other.does or self.does, other.shop or self.shop, max(self.keeps, other.keeps, key=("", "visit", "ever").index), self.stops + other.stops, self.lost + other.lost, other.watch or self.watch)


# ---- the words -------------------------------------------------------------------------------------
RACES = {"dwarf": r"dwar(?:f|fs|ves|ven|vish)", "elf": r"el(?:f|ves|ven|vish)", "gnome": r"gnom(?:es?|ish)", "halfling": r"halflings?", "half-elf": r"half[- ]?el(?:f|ves|ven)", "half-orc": r"(?:half[- ]?)?orcs?|orcish", "human": r"humans?"}
CLASSES = {"barbarian": r"barbarians?", "bard": r"bards?", "cleric": r"clerics?|priests?|priestess(?:es)?", "druid": r"druids?", "fighter": r"fighters?|warriors?", "monk": r"monks?", "paladin": r"paladins?", "ranger": r"rangers?", "rogue": r"rogues?",
           "sorcerer": r"sorcerers?|sorceress(?:es)?", "wizard": r"wizards?|mages?|magicians?", "shadowdancer": r"shadow ?dancers?", "harper": r"harpers?", "archer": r"arcane archers?", "assassin": r"assassins?", "blackguard": r"blackguards?",
           "champion": r"champions?(?: of torm)?|divine champions?", "weaponmaster": r"weapon ?masters?", "palemaster": r"pale ?masters?", "shifter": r"shifters?", "defender": r"dwarven defenders?", "disciple": r"(?:red )?dragon disciples?"}
WHO = {**RACES, **CLASSES, "woman": r"wom[ae]n|lad(?:y|ies)|females?|girls?", "man": r"m[ae]n|males?|lords?|gentlem[ae]n|boys?", "good": r"good|good-hearted", "evil": r"evil|wicked", "lawful": r"lawful", "chaotic": r"chaotic", "enemy": r"enem(?:y|ies)|foes?|hostile",
       "friend": r"friends?|allies|ally|friendly", "armed": r"armed", "thief": r"thie(?:f|ves)|robbers?|pickpockets?", "attacker": r"attackers?|assailants?", "again": r"known|familiar|returning", "new": r"unknown|new",
       **{f"kin:{one}": said for one, said in {"tiefling": r"tieflings?", "aasimar": r"aasimars?", "drow": r"drows?|dark el(?:f|ves|ven)", "duergar": r"duergars?|(?:gray|grey) dwar(?:f|ves)", "svirfneblin": r"svirfneblins?|deep gnomes?", "genasi": r"genasis?"}.items()}}
LONG_FIRST = sorted(((said, word) for word, said in WHO.items()), key=lambda one: -len(one[0]) if " " in one[0] or "[- ]" in one[0] else 0)
ANYBODY = r"(?:any|some|every)(?: ?(?:body|one))(?: else)?|(?:the |a |all |any |every |other |each )*(?:players?(?: characters?)?|visitors?|strangers?|passers-?by|customers?|guests?|travell?ers?|adventurers?|newcomers?|others|people|persons?|folk|characters?|heroes|hero)|all(?: others| the others)?|whoever|(?:the )?rest"
IDLE = rf"(?:{ANYBODY}|an?|the|any|every|all|each|some|other|others|those|these|who|that|which|is|are|one|ones|else|of|race|very)"
GESTURES = {"salute": "*salutes*", "bow": "*bows*", "nod": "*nods*", "wave": "*waves*", "smile": "*smiles*", "curtsy": "*bows*", "growl": "*growls*", "laugh": "*laughs*"}
REACT_TO = {rf"(?:reacts?|answers?) to {said}(?:\s*(?:[:,]|by|with)(?:\s+saying)?)?": what for said, what in {r"(?:an? )?(?:drawn )?weapons?(?: being drawn)?": "a weapon is drawn", r"(?:an? )?(?:attacks?|blows?)": "attacked", r"(?:an? )?(?:thefts?|robber(?:y|ies))": "robbed", r"(?:the )?rain": "it rains"}.items()}
WHO_DOES = re.compile(r"\b(attacks?|fights?|(?:runs?|flees?)(?: away)? from|calls? (?:the guards?|for help))(?: against| on)?\s+(?:(?:any|every|some)(?:body|one)|those|people|(?:the |a )?players?|whoever)(?: who| that)?\s+(?=(?:draws?|pulls?|attacks?|hits?|steals?|robs?|casts?|comes?|enters?|leaves?|approach|opens?|touch(?:es)?|loots?|plunders?|empt(?:y|ies)|search(?:es)?|unlocks?|breaks?|takes?)\b)", re.I)  # "attack anyone who draws a weapon"
HE, ME = r"(?:he|she|it|they)", r"(?:him|her|it|them|himself|herself)"
VERBS_OF_HELP = {"help": "guard", "for help": "guard", "alarm": "guard"}
NUMBERS = {**{word: n for word, n in naming.MORE.items() if n > 1 and re.fullmatch(r"[a-z]+", word) and word not in ("couple", "pair", "few", "several", "dozen", "both", "many", "some")}, "one": 1}
NUMBER = rf"(?:\d{{1,3}}|(?:{'|'.join(sorted(map(re.escape, NUMBERS), key=len, reverse=True))})\b)"
# How somebody is met: the verb, what the lines are if none is said, and whether "everybody" alone is meant so. "Greets visitors with 'Hello!'" is a conversation, and stays one
MEETS = {r"greet(?:s|ing)?|hail(?:s|ing)?|welcom(?:es?|ing)": ("Greetings, traveller.", "Good day to you."), r"salut(?:es?|ing)": ("*salutes*",), rf"(?:bow(?:s|ing)?|curts(?:y|ies|ying)) (?:to|before)|kneel(?:s|ing)? (?!{furniture.TO_A_SIDE})to": ("*bows*",),
         r"wav(?:es?|ing) (?:at|to)": ("*waves*",), r"bark(?:s|ing)? at": ("*barks*",), r"(?:growl|snarl)(?:s|ing)? at": ("*growls*",), r"hiss(?:es|ing)? at": ("*hisses*",), r"insult(?:s|ing)?|mock(?:s|ing)?|taunt(?:s|ing)?": ("*mocks* What are you supposed to be?",),
         r"warn(?:s|ing)?(?! (?:[\w-]+ ){0,3}(?:of|about|against|that)\b)|threaten(?:s|ing)?": ("Watch your step here.",), r"curs(?:es?|ing)": ("A curse on you!",), r"spit(?:s|ting)? at": ("*spits on the ground*",), r"(?:smil(?:es?|ing)|wink(?:s|ing)?) at": ("*smiles*",), r"laugh(?:s|ing)? at": ("*laughs*",),
         r"nod(?:s|ding)? (?:at|to)": ("*nods*",), r"attack(?:s|ing)?": ("-> attacks",), r"(?:flee|fled|run|runs|flees|fleeing|running|hides|hiding)(?: away)? from": ("-> runs away",), r"call(?:s|ing)?": ()}
# "whoever comes in" is everybody. For the script it was somebody by the name of Come
COMERS = re.compile(rf"\b((?:{'|'.join(said for said, usual in MEETS.items() if usual and usual[0][:2] != "->")})\s+)(?:whoever|(?:any|every|some) ?(?:body|one) (?:who|that)|(?:those|people|all) (?:who|that))\s+(?:comes?|walks?|steps?|pass(?:es)?|enters?|arrives?|goes|go|gets?|approach(?:es)?)"
                    r"(?:\s+(?:in|inside|by|near|nearer|past|along|close|closer|up|through|over|here|(?:to )?(?:them|him|her|it)|(?:(?:in)?to |through |at )?the (?:door|gate|hall|room|house|tavern|inn|shop|temple|castle)))*(?![\w'-])", re.I)
SHOWN = {r"bow(?:s|ing)?|curts(?:y|ies)": "*bows*", r"salut(?:es?|ing)": "*salutes*", r"wav(?:es?|ing)": "*waves*", r"laugh(?:s|ing)?|giggl(?:es?|ing)": "*laughs*", r"bark(?:s|ing)?": "*barks*", r"(?:growl|snarl)(?:s|ing)?": "*growls*", r"hiss(?:es|ing)?": "*hisses*",
         r"cheer(?:s|ing)?|applaud(?:s|ing)?|clap(?:s|ping)?": "*cheers*", r"(?:cry|cries|weep(?:s|ing)?|sob(?:s|bing)?)": "*weeps*", r"smil(?:es?|ing)": "*smiles*", r"nod(?:s|ding)?": "*nods*", r"wag(?:s|ging)?(?: (?:its|his|her) tail)?": "*wags its tail*", r"spit(?:s|ting)?": "*spits on the ground*",
         r"(?:scream|shriek)(?:s|ing)?": "*screams*", r"(?:yell|shout|howl)(?:s|ing)?(?!\s+(?:for|at|to|the|out)\b)": "*yells*"}
SAY = r"(?:says?|saying|said|shouts?|shouting|yells?|yelling|calls?(?: out)?|calling(?: out)?|cries|cry|crying|screams?|screaming|mutters?|muttering|whispers?|whispering|growls?|warns?|asks?|answers?|repl(?:y|ies)|greets?|sings?|tells?|snaps?|barks?)"
THE_ONE = rf"(?:(?:the|all(?: the)?|both)\s+(?!(?:of|time)\b)[a-z'-]+|(?!(?-i:{HE}|They|She|He|It|All|Everybody|Everyone|The|Both|We)\b)(?-i:[A-Z][\w'-]+(?: [A-Z][\w'-]+)?))"  # who goes there, by name or as "the guards"
WHOM = rf"(?:(?:to )?(?:{ME}|{ANYBODY}|you|me))"
LINES = rf"{SAID}(?:[\s,]*(?:\b(?:and|or|then)\b)?[\s,]*{SAID})*"
LINK = r"(?:[\s,]*\b(?:and|but|then|also|always|first|immediately|at once|just|only|either|or|so|will|shall|should|must|can|to)\b)*[\s,:]*"
WHEN = r"\b(?:if|when|whenever|as soon as|once|every time|each time|in case)\b"
SOME = r"(?P<who>[^,.;:!?]*?)"
THINGS = r"(?:chests?|crates?|box(?:es)?|barrels?|coffers?|strong ?box(?:es)?|cash ?box(?:es)?|wardrobes?|cupboards?|cabinets?|desks?|drawers?|safes?|treasures?|sacks?|urns?|sarcophag(?:us|i)|coffins?|tombs?|graves?|(?:book)?shel(?:f|ves)|tills?|armoires?|trunks?|kegs?)"
THING = rf"(?P<thing>(?:(?:one|any) of\s+)?(?:the|her|his|their|its|that|an?|any|(?-i:[A-ZÀ-Þ][\w-]*(?:\s+[A-ZÀ-Þ][\w-]*)?)['’]s?)\s+(?:(?!(?:and|or|who|that|{HE[3:-1]})\b)[a-z'-]+\s+){{0,2}}?{THINGS})(?![\w'-])"
OPENS = r"(?:(?:tr(?:y|ies)\s+to\s+)?(?:opens?|touch(?:es)?|loots?|plunders?|empt(?:y|ies)|search(?:es)?|unlocks?|breaks?(?:\s+(?:into|open))?|robs?)|(?:steals?|takes?)(?:\s+(?:something|anything|things|gold|money))?\s+(?:from|out\s+of)|looks?\s+into)"
PLACE_HERE = r"(?:\s+(?:in|inside|into|to|at|near|by|on|around|before|through)\s+(?:(?:the|her|his|its|their|this|that|an?)\s+)?(?:(?!and\b|or\b|then\b|the\b|he\b|she\b|it\b|they\b)[\w'-]+)|\s+(?:here|there|inside|again|nearby))?"
CONDITIONS = (  # what happened: (pattern, the word for it, more words about whoever did it)
    (rf"{SOME}\s+{OPENS}\s+{THING}", "opened", ""),
    (rf"{THING.replace('P<thing>', 'P<opened>')}\s+(?:is|are|gets?)(?:\s+being)?\s+(?:opened|touched|looted|plundered|emptied|searched|unlocked|broken(?:\s+(?:into|open))?|robbed)", "opened", ""),
    (r"(?:being )?robbed\b", "robbed", ""),  # before the next: "when robbed" is the theft itself, and nobody who comes back

    (rf"{SOME}\s+(?:has |had |have )?(?:already |once |ever )?(?:stole|stolen|robbed)(?:\s+(?:something|anything|{ME}|from {ME}|before))*", "sees", "thief"),
    (rf"{SOME}\s+(?:has |had |have )(?:already |once |ever )?attacked(?: (?:{ME}|before))*", "sees", "attacker"),
    (rf"(?:{HE}|one of them|somebody|someone|anybody)\s+(?:is|are|gets?)(?: being)? (?:attacked|hit|hurt|wounded|beaten|threatened)", "attacked", ""),
    (rf"{SOME}\s+(?:attacks?|hits?|hurts?|strikes?)(?:\s+{ME})?(?=\s*(?:[,.;:]|$|or\b|and\b|{SAID}|{HE}\b|the\b))", "attacked", ""),
    (rf"(?:{HE}|somebody|someone)\s+(?:is|are|gets?)(?: being)? robbed", "robbed", ""),
    (r"(?:being )?(?:attacked|hit|hurt|wounded|beaten|threatened)\b", "attacked", ""),
    (r"dying\b", "dies", ""),
    (rf"{SOME}\s+(?:steals?|robs?|tries to steal|picks? (?:(?:his|her|their|a) )?pockets?)(?:\s+(?:something|anything|from {ME}|{ME}))*", "robbed", ""),
    (rf"(?:a |any )?(?:weapons?|swords?|blades?|steel) (?:is|are) (?:drawn|pulled|shown)(?P<who>){PLACE_HERE}", "weapon", ""),
    (rf"{SOME}\s+(?:draws?|pulls?|holds?|carr(?:y|ies)|bears?|shows?|raises?|waves?|unsheathes?|has|have)(?: out)?\s+(?:(?:an?|any|his|her|their|the)\s+)?(?:drawn )?(?:weapons?|swords?|blades?|steel|kni(?:fe|ves)|axes?|daggers?)(?: drawn| out| in (?:the|his|her|their) hands?)?{PLACE_HERE}", "weapon", ""),
    (rf"{SOME}\s+(?:casts?|uses?|works?)\s+(?:an? )?(?:spells?|magic)(?:\s+(?:at|on|near|around)\s+{ME})?{PLACE_HERE}", "spell", ""),
    (rf"{SOME}\s+(?:feeds?(?:\s+{ME})?|gives?\s+{ME}\s+(?:some |a |an )?(?:food|meat|bones?|bread|cheese|fish|something to eat|treats?|apples?))|(?:{HE})\s+(?:is|gets?) fed(?P<by>)", "fed", ""),
    (rf"{HE}\s+(?:die|dies|is killed|are killed|falls)", "dies", ""),
    (rf"{SOME}\s+(?:comes?|walks?|steps?|gets?)\s+back{PLACE_HERE}|(?P<back>[^,.;:!?]*?)\s+returns?{PLACE_HERE}", "sees", "again"),
    (rf"{SOME}\s+(?:leaves?|goes away|walks? away|goes|departs?)(?:\s+(?:the )?[\w'-]+)?", "leaves", ""),
    (rf"{SOME}\s+(?:comes?|walks?|steps?|gets?)(?:\s+too)?\s+(?:near(?:er)?|close(?:r)?|in|inside|by|past|along|up)(?:\s+to {ME}|\s+{ME})?{PLACE_HERE}|(?P<near>[^,.;:!?]*?)\s+(?:enters?|approach(?:es)?|appears?|arrives?|passes|pass|comes?|is (?:near|close|here|around))(?:\s+{ME}|\s+by)?{PLACE_HERE}", "sees", ""),
    (rf"{HE}\s+(?:sees?|meets?|spots?|notices?|hears?)\s+(?P<seen>[^,.;:!?]*?)(?=\s*(?:[,.;:!?]|$|{SAID}|\b{HE}\b))", "sees", ""),
    (rf"(?:{ANYBODY}|you|{HE})\s+(?:is|are)\s+(?P<is>[^,.;:!?\U00100000-\U0010ffff]*?)(?=\s*(?:[,.;:!?]|$|{SAID}|\b{HE}\b))", "sees", ""),
    (r"it\s+(?:rains?|is raining|starts to rain|begins to rain|pours|snows?|is snowing|starts to snow|begins to snow|storms?)|there is (?:rain|snow)|the (?:rain|snow|storm) (?:comes|falls|begins|starts)|the weather (?:is|gets|turns) (?:bad|wet|foul)", "rain", ""),
)
OTHERS_WORK = rf"it (?:is|gets|grows) (?:dark|night)|night falls|(?:one |you |somebody |a |the )?(?:players? )?(?:{HE} )?(?:is |are )?(?:clicks?|speaks?|spoken|talks?|asks?|asked)\b"  # doing.py and speaking.py know these
HOURS = {"noon": 12, "midday": 12, "midnight": 0, "dawn": 6, "sunrise": 6, "dusk": 18, "sunset": 18, "nightfall": 20}
HOUR = rf"(?:(?:{NUMBER})(?::\d\d)?(?:\s*(?:o['’]?clock|a\.?m\.?|p\.?m\.?|h\b))?(?:\s+(?:in the (?:morning|afternoon|evening)|at night))?|{'|'.join(HOURS)})"
SPANS = {r"in the mornings?|every morning": "6-12", r"in the afternoons?|every afternoon": "12-18", r"in the evenings?|every evening": "18-22", r"at (?:noon|midday|lunch ?time)": "12-14", r"at midnight": "0-2", r"at (?:dawn|sunrise|daybreak)": "6-8", r"at (?:dusk|sunset|nightfall)": "18-20",
         r"at (?:dinner|supper) ?time": "18-20", r"at breakfast(?: time)?": "7-9"}
FROM_TO = rf"(?:from|between)\s+(?P<open>{HOUR})\s*(?:to|till|until|and|-)\s*(?P<shut>{HOUR})"
TIME = rf"(?:every day )?(?:{FROM_TO}|(?P<span>{'|'.join(SPANS)})|at\s+(?P<at>{HOUR}))(?: every day| each day)?"
SHOPS = r"(?:shops?|stores?|stalls?|smithy|forge|tavern|inn|bakery|counter|business|booth)"


# ---- what others don't look at ------------------------------------------------------------------------
def hidden(reacts):
    """A reaction as signs inside a sentence"""
    return "".join(chr(HIDES + ord(c)) for c in json.dumps(reacts, separators=(",", ":")))


def opened(line):
    """-> (the sentence without such signs, Reacts)"""
    found, line = Reacts(), to_bed(str(line))
    for one in re.findall(SIGN, line):
        for part in re.findall(r"\[.*?\](?=\[|$)", "".join(chr(ord(c) - HIDES) for c in one)):
            tuples = lambda value: tuple(map(tuples, value)) if isinstance(value, list) else value
            found += Reacts(*tuples(json.loads(part)))
    return (cleaned(re.sub(WITH_VERB, " ", line)), found) if found else (line, found)


def to_bed(text):
    """Who goes to sleep in the evening is not up again at ten: that is their night, and no hour"""
    for said in TO_BED:
        text = said.sub(lambda hit: f"{hit['before']}at night", text)
    return text


def cleaned(text):
    text = re.sub(r"\s+([,.;:!?])", r"\1", " ".join(text.split()))
    text = re.sub(r"(?:[\s,;]*\b(?:and|but|who|that|which|then|also|he|she|it|they|is|are)\b)+(?=\s*(?:[,.;:]|$))", "", text)
    return re.sub(r"^[\s,.;]+|[\s,;]+$", "", re.sub(r"([,.;:])(?:\s*[,.;])+", r"\1", text)).strip()


TO_BED = tuple(re.compile(said, re.I) for said in (r"\b(?P<before>)(?:in the evenings?|every evening)\b(?=[^.,;!?\n]*\bsleeps?\b)", r"(?P<before>\bsleeps?\b[^.,;!?\n]*?)\b(?:in the evenings?|every evening)\b"))


def read(line, names=(), here=()):
    """-> (who it is, a doing.Doing, Reacts) of a line. names, here: see doing.understood"""
    text, reacts = opened(line)
    return *doing.understood(text, names, here=here), reacts


def lost(words):
    """What isn't understood, without the small words before it"""
    return re.sub(r"^[\s,]*(?:(?:and|but|who|that|which|then|also)\b\s*)*", "", words).strip(" ,")


def quiet(line):
    """The sentence as it was before, for where nobody can use a reaction: its words are told as not used then"""
    text, found = opened(line)
    return f"{text} {' '.join(found.lost)} {' '.join(row.replace(' | ', ' ') for row in found.rows)}".strip() if found else text


class Masked:
    """A sentence in which each thing that is said is one sign"""
    def __init__(self, text):
        self.said = []
        self.text = re.sub(rf"{dialogs.QUOTED}|\*[^*\n]+\*", self.mask, str(text))

    def mask(self, hit):
        self.said.append(hit[0])
        return chr(MASK + len(self.said) - 1)

    def lines(self, signs):
        """What these signs say, as it is spoken in the game"""
        out = []
        for sign in re.findall(SAID, signs):
            raw = self.said[ord(sign) - MASK]
            out.append((raw if raw.startswith("*") else dialogs.whole(raw[1:-1])).replace(" | ", ", "))
        return out

    def back(self, text):
        return re.sub(SAID, lambda hit: self.said[ord(hit[0]) - MASK], text)


# ---- who is meant -------------------------------------------------------------------------------------
def who_is(words, names=False):
    """-> [the words for the script, one string for each kind of people who are meant], [""] for everybody, or None if nobody knows these people: "dwarves and elven women" are ["dwarf", "elf woman"]. names: "dogs", whom no word is for, are those with that name"""
    text = " ".join(str(words or "").lower().replace("’", "'").split()).strip(" ,")
    if not text or re.fullmatch(rf"(?:{ANYBODY}|{ME})", text):
        return [""]
    text = re.sub(r"\s+in \w+(?:ish|ven|common|draconic)$", "", text)  # a language
    more, back = [], r"(?:(?:an?|the|his|her|their|some|any)\s+)?"
    def item(kind):
        def take(hit):
            first, last = (hit["item"].strip().rsplit(" ", 1) + [""])[:2] if " " in hit["item"].strip() else ("", hit["item"].strip())
            more.append(f"{kind}:{re.sub(r'[^a-z0-9]+', '_', f'{first} {furniture.one_of(last)}').strip('_')}")
            return " "
        return take
    text = re.sub(rf"\b(?:who|that)?\s*(?:has |have |had )?(?:stole|stolen|robbed)(?: something)?(?: (?:from )?{ME})?(?: before)?", " thief ", text)
    text = re.sub(rf"\b(?:who|that)?\s*(?:has |have |had )?attacked {ME}(?: before)?", " attacker ", text)
    text = re.sub(rf"\b(?:who|that|whom)\s+(?:(?:come|comes|came) back|return(?:s|ed)?|{HE} (?:knows?|has met|have met|met)(?: before| already)?)", " again ", text)
    text = re.sub(rf"\b(?:who|that|whom)\s+{HE} (?:has|have) (?:never|not) (?:met|seen)(?: before)?", " new ", text)
    text = re.sub(r"\b(?:(?:with|of|above|over) )?(?:level )?(\d+)(?: or| and)? (?:more|higher|above|up|over)(?: levels?)?\b|\b(?:above|over|from) level (\d+)(?: on)?\b", lambda hit: more.append(f"level{hit[1] or int(hit[2]) + (hit[0].split()[0] != 'from')}+") or " ", text)
    text = re.sub(r"\b(?:with|of )?(?:level )?(\d+)(?: or| and)? (?:less|lower|below|under|down)(?: levels?)?\b|\b(?:below|under|up to) level (\d+)\b", lambda hit: more.append(f"level{hit[1] or int(hit[2]) - (not hit[0].startswith('up'))}-") or " ", text)
    text = re.sub(r"\bof (?:the )?(?:race|people) (?P<item>[\w' -]+?)(?=\s+(?:who|with|and|or)\b|$)|\bof (?:the )?(?:race|people) of (?P<of>[\w']+)", lambda hit: item("kin")({"item": furniture.one_of(hit["item"] or hit["of"])}), text)
    text = re.sub(r"\bof (?:the )?class (?P<item>[\w' -]+?)(?=\s+(?:who|with|and|or)\b|$)", item("class"), text)
    text = re.sub(r"\b(?:members?|friends|brothers|sisters|people) of (?:the |his |her )?(?P<item>[\w' -]*?(?:guild|order|faction|clan|house|brotherhood|sisterhood|temple|church|cult|watch|company|circle)(?: of(?: the)? [\w']+)?)", item("member"), text)
    text = re.sub(r"\b(?:with|holding|bearing)(?: a| their| any)? (?:drawn )?(?:weapons?|swords? drawn)(?: drawn| in hand)?\b", " armed ", text)
    text = re.sub(rf"\b(?:who|that)?\s*(?:wear|wears|wearing|is wearing|are wearing|dressed in|in)\s+{back}(?P<item>[\w'-]+(?: (?!and\b|or\b|who\b)[\w'-]+){{0,3}})", item("wears"), text)
    text = re.sub(rf"\b(?:who|that)?\s*(?:carry|carries|carrying|holding|hold|holds|bearing|with|has|have|having|own|owns)\s+{back}(?P<item>[\w'-]+(?: (?!and\b|or\b|who\b)[\w'-]+){{0,3}})", item("has"), text)
    out = []
    for part in re.split(r"\s*,\s*(?:and |or )?|\s+(?:and|or|as well as)\s+", text):
        found, left = [], f" {part} "
        named = re.fullmatch(r"\s*(?:the|his|her|its|their|this|that)\s+([a-z][\w'-]*(?: [\w'-]+){0,2})\s*", left)
        for said, word in LONG_FIRST:
            if re.search(rf"(?<![\w-])(?:{said})(?![\w-])", left):
                found.append(word)
                left = re.sub(rf"(?<![\w-])(?:{said})(?![\w-])", " ", left)
        left = re.sub(rf"(?<![\w-])(?:{IDLE})(?![\w-])", " ", left).strip()
        if named and (left or named[1] in ("king", "queen")) and not re.fullmatch(IDLE, named[1]):  # "the king": one of those who are there
            out.append(" ".join([f"@{re.sub(r'[^a-z0-9]+', '_', named[1])}", *more]))
        elif left and names and re.fullmatch(r"[a-z'-]{2,}[^s\W]s", left):
            out.append(" ".join([f"@{furniture.one_of(left)}", *found, *more]))
        elif left:
            return None
        else:
            out.append(" ".join([*found, *more]))
    return list(dict.fromkeys(out)) or None


LIKE = {"good", "evil", "lawful", "chaotic", "armed"}  # words for what somebody is like; the others name them
MANY = {"dwarf": "dwarves", "elf": "elves", "half-elf": "half-elves", "woman": "women", "man": "men", "enemy": "enemies", "thief": "thieves", "again": "those it met before", "new": "those it never met", "time3": "those it meets for the third time",
        "attacker": "those who attacked it", "shadowdancer": "shadowdancers", "weaponmaster": "weapon masters", "palemaster": "pale masters"}


def called(words):
    """Who is meant by the words of a row, for people: "evil wizard level10+" are "evil wizards of level 10 or more", "@king" is "the king" """
    nouns, behind, like = [], [], [word for word in words if word in LIKE]
    for word in words:
        kind, _, what = word.partition(":")
        what = what.replace("_", " ")
        if word.startswith("@"):
            nouns.append(f"the {word[1:].replace('_', ' ')}")
        elif hit := re.fullmatch(r"level(\d+)([+-])", word):
            behind.append(f"of level {hit[1]} or {'more' if hit[2] == '+' else 'less'}")
        elif kind == "not":
            behind.append(f"but no {what}")
        elif what:
            (nouns if kind in ("kin", "class") else behind).append({"wears": f"with {what} on", "has": f"with {what}", "member": f"of the {what}"}.get(kind, f"{what}s"))
        elif word not in LIKE:
            nouns.append(word if word == "man" else MANY.get(word, f"{word}s"))
    if len(nouns) > 1 and nouns[-1] in ("women", "man"):  # "dwarf woman"
        nouns[-2:] = [f"{next((one for one, many in MANY.items() if many == nouns[-2]), nouns[-2].removesuffix('s'))} {'women' if nouns[-1] == 'women' else 'men'}"]
    nouns = ["men" if one == "man" else one for one in nouns]
    return " ".join([*like, *([" and ".join(nouns)] if nouns else ["people"] if like else ["everybody"] if not behind else ["those"]), *behind])


def in_words(row):
    """A row as (when, what) for people: ("Greets dwarves", "Well met, cousin!")"""
    head, *does = row.split(" | ")
    words = head.split()
    events = [word for word in words if word in EVENTS or word.startswith("hour")]
    who = called([word for word in words if word not in events and word != "or"])
    names = {"sees": f"{'Greets' if does and does[0][:1] not in '-*' else 'Sees'} {who}", "leaves": "When somebody leaves" if who == "everybody" else f"When {who} leave{'s' * who.startswith('the ')}", "weapon": "When a weapon is drawn", "attacked": "When attacked", "robbed": "When robbed", "opened": "When their chest is opened",
             "spell": "When a spell is cast on it", "fed": "When fed", "rain": "When it rains", "dies": "When it dies"}
    when = " or ".join(names.get(one) or f"At {one[4:]} o'clock" for one in events)
    if who != "everybody" and not {"sees", "leaves"} & set(events):
        when += f" by {who}"
    return re.sub(r" or When ", " or ", when), " / ".join(one.removeprefix("-> ") for one in does)


# ---- what happens, and what they do then ----------------------------------------------------------------
def condition(text, at):
    """What stands behind "when" -> (["attacked or robbed", ...]: the beginnings of the rows, where it ends, "her chest" that is opened) or None"""
    events, who, end, thing = [], [""], None, ""
    while True:
        best = None
        for said, event, more in CONDITIONS:
            hit = re.compile(rf"\s*{said}", re.I).match(text, at)
            if not hit:
                continue
            words = next((hit.group(name) for name in ("who", "back", "near", "seen", "is") if name in hit.groupdict() and hit.group(name)), "")
            words = re.sub(rf"^\s*(?:or|and)\s+|^\s*(?:{HE}|you)\s*$", "", words, flags=re.I)
            people = who_is(words, True)
            if people is None or re.search(WHEN, words):
                continue
            best, thing = (event, [" ".join(filter(None, (one, more))) for one in people], hit.end()), hit.groupdict().get("thing") or hit.groupdict().get("opened") or thing
            break
        if best is None:
            break
        event, people, end = best
        if events and people != who and who != [""] and people != [""]:
            break
        events, who, at = [*events, event], people if people != [""] else who, end
        joint = re.compile(rf"\s*,?\s*(?:or|and)\s+(?:{WHEN}\s*)?", re.I).match(text, end)
        if not joint or not events:
            break
        at = joint.end()
    if end is None:
        return None
    return [" ".join(filter(None, (" or ".join(dict.fromkeys(events)), one))) for one in who], end, thing


class Chain(NamedTuple):
    does: list      # "Put that away!", "*bows*", "-> attacks after 10"
    end: int
    subject: str    # "the guards", if it was said who does it
    start: int      # behind that


def chain(masked, at, till=None, first=True):
    """What somebody does, one after the other, from there on -> Chain, or None"""
    text, does, subject, wait, end, start = masked.text[:till], [], "", 0, at, at
    delay = re.compile(rf"\s*(?:after|within|in)\s+(?:about |another )?(?P<n>{NUMBER})\s+(?P<unit>seconds?|rounds?|minutes?)(?:\s+later)?|\s*(?P<m>{NUMBER})\s+(?P<of>seconds?|rounds?|minutes?)\s+later", re.I)
    he = re.compile(rf"\s*(?:{HE}(?:\s+(?:all|both|each))?|everybody|everyone|all of them)\s+", re.I)
    nouns = [re.compile(rf"\s*({THE_ONE})\s+", re.I), *(re.compile(rf"\s*((?:the|all(?: the)?|both|our|his|her|an?)\s+[a-z'-]+(?:\s+[a-z'-]+){{{more}}})(?<!\san)(?<!\s[ao])(?<!\sthe)(?<!\sh[ie][sr])(?<!\s[iao][nft])(?<!\swith)\s+", re.I) for more in range(3))]  # "a guard with a bow says .." doesn't bow
    say = re.compile(rf"\s*(?:(?:{SAY})(?:\s+{WHOM})?(?:\s+(?:with|that))?[\s,:]*)?({LINES})(?:\s+to\s+{ME})?", re.I)
    calls = re.compile(r"\s*(?:(?:calls?|calling|shouts?|shouting|screams?|screaming|cries|crying|yells?|yelling)(?: for)?|alerts?|alerting|warns?|fetch(?:es)?|gets?)\s+(?:(?:the|her|his|their|for|all|other|nearby|city|town)\s+)*(?P<whom>help|guards?m?e?n?|watch|soldiers?|knights?|[a-z]+s)\b(?: for help| to help| nearby)?|\s*(?:raises?|raising|sounds?|gives?)\s+(?:the )?alarm", re.I)
    flees = re.compile(rf"\s*(?:(?:runs?|running|hurr(?:y|ies)|bolts?|goes)\s+(?:away|off|for (?:his|her|its|their) li(?:fe|ves)|outside|out|(?:in)?to the (?:nearest |farthest )?(?:door|exit|guards?))|flees?|fleeing|escapes?|hides?|hiding)(?: from {ME})?(?: in fear| in panic)?", re.I)
    attacks = re.compile(rf"\s*(?:attacks?|attacking|fights?(?: back)?|strikes?|kills?|draws? (?:his|her|its|their) (?:weapons?|swords?|blades?))(?:\s+(?:{ME}|the (?:player|thief|attacker|intruder|stranger|offender)))?(?: at once)?(?![\w'-])", re.I)
    follows = re.compile(rf"\s*(?P<stop>stops? )?follow(?:s|ing)?(?:\s+(?:{ME}|{ANYBODY}|the (?:player|thief|stranger)))?(?: around| everywhere| for ever| from then on)*(?![\w'-])", re.I)
    shown = [(re.compile(rf"\s*(?:{said})(?:\s+(?:at|to|before|with joy|happily|loudly|angrily|sadly)(?:\s+{ME})?)*(?![\w'-])", re.I), line) for said, line in SHOWN.items()]
    while True:
        here = re.compile(LINK if does else rf"(?:[\s,]*\b(?:who|that|which)\b)?{LINK}", re.I).match(text, at).end()
        if hit := delay.match(text, here):
            wait = NUMBERS.get((hit["n"] or hit["m"]).lower()) or int(hit["n"] or hit["m"])
            wait *= {"r": 6, "m": 60}.get((hit["unit"] or hit["of"])[0].lower(), 1)
            here = re.compile(r"[\s,]*").match(text, hit.end()).end()
        if hit := he.match(text, here):
            here = re.compile(LINK, re.I).match(text, hit.end()).end()
        elif not does and first and (hits := [hit for noun in nouns if (hit := noun.match(text, here)) and chain(masked, hit.end(), till, False)]):
            subject, start = hits[0][1], hits[0].end()
            here = re.compile(LINK, re.I).match(text, start).end()
        if hit := calls.match(text, here):
            whom = (hit["whom"] or "guard").lower()
            does.append(f"-> calls {'guard' if whom == 'help' or whom.startswith('guard') else furniture.one_of(whom)}")
        elif hit := say.match(text, here):
            does += masked.lines(hit[1])
        elif hit := flees.match(text, here):
            does.append("-> runs away")
        elif hit := attacks.match(text, here):
            does.append("-> attacks" + (f" after {wait}" if wait else ""))
        elif hit := follows.match(text, here):
            does.append("-> stops following" if hit["stop"] else "-> follows")
        else:
            hit = next((hit for said, line in shown if (hit := said.match(text, here)) and (does.append(line) or True)), None)
        if not hit:
            break
        at = end = hit.end()
        for tail in (r"\s*(?:,\s*)?(?:at once|immediately|from now on|loudly|angrily|again)(?=\s*(?:[,.;:]|$|and\b))",):
            if more := re.compile(tail, re.I).match(text, at):
                at = end = more.end()
        if (hit := delay.match(text, at)) and does[-1] == "-> attacks":  # "they attack after ten seconds"
            wait = NUMBERS.get((hit["n"] or hit["m"]).lower()) or int(hit["n"] or hit["m"])
            does[-1] += f" after {wait * {'r': 6, 'm': 60}.get((hit['unit'] or hit['of'])[0].lower(), 1)}"
            at = end = hit.end()
        wait = 0
    return Chain(sorted(does, key=lambda one: one == "-> runs away"), end, subject, start) if does else None  # whoever calls for help first knows where to run


def begins(text, till, at=0):
    """Where a part of a sentence can begin that ends there, the first ones first"""
    start = max((hit.end() for hit in re.finditer(r"[.;!?\n]\s*", text[at:till])), default=0) + at
    return [start, *(hit.start() for hit in re.finditer(rf"(?:\s*,)?\s*\b(?:who|that|which|and|but|{HE})\b|\s*,", text[:till], re.I) if hit.start() > start)]


def one_more(text, at):
    """"and the queen" behind "bows to the king": -> (the words, where they end) or None. The queen is there already, and "and sweep" is what they do next"""
    hit = re.compile(rf"\s*(?:,|\band\b|\bor\b)\s*(?:and |or )?(?P<the>(?:the|his|her|its|their)\s+)?(?P<who>[\w'-]+)(?=\s*(?:[,.;!?]|$|{SIGN}|\band\b))", re.I).match(text, at)
    if not hit or not hit["the"] and (hit["who"].endswith("s") or doing.understood(f"they {hit['who']}")[1].busy or any(re.match(rf"(?:{said})\b", f"{hit['who']}{to}", re.I) for said in (*SHOWN, *MEETS) for to in (" to", " at"))):
        return None
    return hit["who"], hit.end()


def verbs_before(text, till):
    """Where somebody can begin to do something in the middle of a part, "a merchant at the stall says 'Buy!' when ..": no noun as in "with a bow" """
    start = max((hit.end() for hit in re.finditer(r"[.;!?\n]\s*", text[:till])), default=0)
    return [hit.start() for hit in re.finditer(r"\s+(?=[a-z])", text[:till]) if hit.start() > start and not re.search(r"\b(?:an?|the|his|her|its|their|with|of|in|at|\w+ing)$", text[:hit.start()], re.I)]


def hour_of(words):
    low = words.lower()
    if low in HOURS:
        return HOURS[low]
    n = next((NUMBERS[word] for word in sorted(NUMBERS, key=len, reverse=True) if re.match(rf"{re.escape(word)}\b", low)), None)
    n = int(re.match(r"\d+", low)[0]) if n is None else n
    late = re.search(r"p\.?m|afternoon|evening|at night", low)
    return ((n % 12 + 12 if n >= 6 or not re.search("at night", low) else n) if late else n % 12 if re.search(r"a\.?m|morning", low) else n) % 24


def span_of(hit):
    """The hours of a TIME: "8-18" for "from eight to six" """
    if hit["span"]:
        return next(hours for said, hours in SPANS.items() if re.fullmatch(said, hit["span"], re.I))
    if hit["at"]:
        n = hour_of(hit["at"])
        return f"{n}-{(n + 2) % 24}"
    a, b = hour_of(hit["open"]), hour_of(hit["shut"])
    plain = re.fullmatch(NUMBER, hit["shut"], re.I) or re.search(r"o['’]?clock", hit["shut"], re.I)
    return f"{a}-{(b + 12) % 24 if plain and b <= a and b < 12 and a < 13 else b}"


GOES = re.compile(rf"\s*(?:all |both )?(?:comes?|goes|go|gather|gathers|meets?|walks?|hurr(?:y|ies)|runs?|moves?|returns?|retires?|stays?|is|are|sits?|takes? shelter|shelters?)(?: together| back| over)?"
                  rf"(?:\s+(?P<how>to|at|into|inside|in|around|under|by|near|on|before|behind)\b)?\s*\b(?P<what>indoors|inside|home|(?:(?:the|an?|his|her|its|their)\s+)?[\w'-]+(?:\s+(?!(?:and|when|if|at|from|in|every|on|by)\b)[\w'-]+){{0,2}})?\s*$", re.I)


NIGHTS = r"(?:every night|at night|by night|(?:in|during) the night|after dark|when (?:the )?night falls|when it (?:is|gets|grows) dark)"  # doing.py knows what they do then, but not that they go home


def act_in(words):
    """What is done, and where, from the words between "at noon" and the end -> (do, how, what) or None"""
    low = re.sub(rf"^\s*(?:(?:{HE}|who|that|and|all|both|everybody|everyone|of them)\s+)+", "", words, flags=re.I).strip(" ,")
    rest, does = doing.understood(low, speech=False)
    if does.day and does.day.do and not does.night and not rest.strip(" ,.") and not (does.day.do == "sit" and not does.day.what):
        return does.day.do, does.day.how, does.day.what
    if (hit := GOES.match(low)) and (hit["what"] or (hit["how"] or "").lower() == "inside"):
        what = doing.shorter(hit["what"] or "inside")
        if what in ("inside", "indoors", "roof"):
            return "stand", "in", "inside"
        if what == "home":
            return "stand", "in", "home"
        return ("sit" if re.search(r"\btables?$|\bbench(?:es)?$", what) else "stand"), {"to": "at", "into": "in", None: "at"}.get(hit["how"] and hit["how"].lower(), (hit["how"] or "at").lower()), what
    return None


# ---- who changes places --------------------------------------------------------------------------------
CHANGE = r"(?:changes?|swaps?|switch(?:es)?|trades?|exchanges?)\s+(?:(?:their|the)\s+)?(?:(?:places?|posts?|positions?|sides?|stations?|spots?)(?:\s+with\s+(?:each\s+other|one\s+another))?|with\s+(?:each\s+other|one\s+another))(?![\w'-])"
AN_HOUR = rf"(?:at\s+{HOUR}|{'|'.join(SPANS)})"
MOMENTS = rf"(?:(?:every|each)\s+(?P<every>(?:(?:{NUMBER}|other|second)\s+)?hours?)|(?P<at>{AN_HOUR}(?:\s*(?:,\s*and|,|and)\s*(?:{AN_HOUR}|{HOUR}))*)(?:\s+(?:every|each)\s+day)?)"


# ---- what befalls somebody else ------------------------------------------------------------------------
# "When someone attacks the merchant he yells", "whoever steals from the baker is attacked by the guards": it happens to one and may be said of another. Whom it happens to knows it, so they are the one who does something then:
# they yell, or they call the guards, who come and fight whoever it was
HARM, THEFT = r"(?:attacks?|hits?|hurts?|strikes?|threatens?|beats?)", r"(?:steals?(?:\s+(?:something|anything|bread|food|goods?))?\s+from|robs?)"
WHOEVER = rf"(?:whoever|(?:{ANYBODY}|those|people|all)\s+(?:who|that))"
VICTIM = rf"(?P<whom>(?:him|her|them)(?=\s*(?:[,.;:!?]|$|\b(?:against|from|and|is|are|gets?|will|shall)\b))|(?:he|she|they)(?=\s+(?:is|are|gets?)\b)|(?:the|his|her|their|our)\s+(?!(?:guards?|thie(?:f|ves)|player)\b|(?:[a-z'-]+\s+){{0,2}}{THINGS}\b)" r"(?:(?!(?:and|or|who|that|is|are)\b)[a-z'-]+\s+){0,2}?[a-z'-]+|(?-i:(?!(?:The|He|She|It|They|A|An)\b)[A-Z][\w'-]+(?:\s[A-Z][\w'-]+)?))"
HELPER = r"(?P<by>(?:all\s+)?(?:the|his|her|their|both)\s+(?:(?!(?:and|or|who|that|is|are)\b)[a-z'-]+\s+)??[a-z'-]+)"
OFFENDER = rf"(?:{ME}|the\s+(?:thie(?:f|ves)|robbers?|attackers?|offenders?|intruders?|strangers?|players?)|{WHOEVER.replace('|(?:', '(?!)|(?:', 1)})"
FIGHT = rf"(?:attack|fight|kill|strike|seize|arrest|chase|hunt|grab)(?:e?s)?(?:\s+(?:down\s+)?{OFFENDER})?"
HELP = rf"(?:(?:come|run|rush|hurr(?:y|ie))s?(?:\s+running)?(?:\s+(?:and|to))?(?:\s+(?:help|defend|protect)(?:\s+{ME})?|\s+{FIGHT}|\s+(?:to\s+)?(?:{ME}|(?:his|her|its|their)\s+(?:help|aid|rescue|side)))?|(?:help|defend|protect)s?(?:\s+{ME})?|{FIGHT})(?:\s+(?:at once|immediately))?(?=\s*(?:[,.;:!?]|$|\band\b))"
IT_HAPPENS = rf"{WHEN}\s+(?:(?:{ANYBODY}|you|{HE})\s+(?:tries\s+to\s+)?(?:{HARM}|(?P<theft>{THEFT}))\s+{VICTIM}|{VICTIM.replace('whom', 'it')}\s+(?:is|are|gets?)(?:\s+being)?\s+(?:attacked|hit|hurt|wounded|beaten|threatened|(?P<robbed>robbed)))\s*,?\s*(?:then\s+)?"
BEFALLS = tuple(re.compile(said, re.I) for said in (
    rf"{IT_HAPPENS}(?P<own>{HE}\s+(?=[a-z])|(?=(?:runs?|flees?|calls?|yells?|screams?|says?|shouts?)\b))", rf"{IT_HAPPENS}{HELPER}\s+{HELP}",
    rf"\b{WHOEVER}\s+(?:tries\s+to\s+)?(?:{HARM}|(?P<theft>{THEFT}))\s+{VICTIM}\s+(?:is|are|gets?|will\s+be|shall\s+be)\s+(?:attacked|killed|beaten|struck\s+down|arrested|seized|chased|hunted(?:\s+down)?|fought)\s+by\s+{HELPER}",
    rf"(?P<whom>(?:the|an?)\s+[a-z-]+|(?-i:[A-Z][\w-]+))['’]s\s+(?P<by>(?:[a-z-]+\s+)?[a-z-]+)\s+(?:attack|fight|kill|strike|chase|hunt|arrest)(?:e?s)?\s+{WHOEVER}\s+(?:{HARM}|(?P<theft>{THEFT}))\s+(?:him|her)\b",
    rf"{HELPER}\s+(?:attack|fight|kill|strike|chase|hunt|arrest)(?:e?s)?(?:\s+down)?\s+{WHOEVER}\s+(?:tries\s+to\s+)?(?:{HARM}|(?P<theft>{THEFT}))\s+{VICTIM}(?=\s*(?:[,.;:!?]|$|\band\b))",
    rf"\b{WHOEVER}\s+(?P<opens>{OPENS}\s+{THING})\s+(?:is|are|gets?|will\s+be|shall\s+be)\s+(?:attacked|killed|beaten|struck\s+down|arrested|seized|chased|hunted(?:\s+down)?|fought)\s+by\s+{HELPER}",
    rf"{WHEN}\s+(?:{ANYBODY})\s+(?P<opens>{OPENS}\s+{THING})\s*,?\s*(?:then\s+)?{HELPER}\s+{HELP}",
    rf"{HELPER}\s+(?:protect|defend)s?\s+{VICTIM}(?:\s+(?:from|against)\s+(?:(?P<theft>(?:any\s+)?thie(?:f|ves)|robbers?|theft)|[a-z' -]+?))?(?=\s*(?:[,.;:!?]|$|\band\b))"))


def befallen(text):
    """The same with whom it happens to as the one who does something: "The baker calls the guards when robbed" """
    def said(hit):
        had = hit.groupdict()
        if had.get("opens"):
            return f"{had['by']} attack{'s' * (not had['by'].lower().endswith('s'))} when somebody {had['opens']}"
        whom, what = had.get("whom") or had.get("it"), "robbed" if had.get("theft") or had.get("robbed") else "attacked"
        whom = {"him": "he", "her": "she", "them": "they"}.get(whom.lower(), whom)
        if had.get("by"):
            by = had["by"].split()[-1].lower()
            return f"{whom} calls the {by if by.endswith('s') or by in ('guard', 'watch', 'guardsmen', 'watchmen') else by + 's'} when {what}"
        return f"when {what}, {whom} "
    for one in BEFALLS:
        text = one.sub(said, text)
    return text


def each_of(line):
    """"Whoever attacks the king or the queen is killed by the knights" befalls two: a line for each"""
    said = Masked(line)  # what somebody says in quotes stays as it is
    line = said.text
    for hit in re.finditer(rf"{VICTIM}\s+(?:or|and)\s+(?P<other>(?:the|his|her)\s+(?!{THINGS}\b)[a-z'-]+)(?=\s*(?:[,.;:!?]|$|\b(?:is|are|gets?|will|shall|against|from|and)\b))", line, re.I):
        first, ends = max(line.rfind(mark, 0, hit.start()) for mark in ".!?;") + 1, re.search(r"[.!?;]|$", line[hit.end():]).start() + hit.end()
        other = f"{line[first:hit.start()]}{hit['other']}{line[hit.end():ends]}".strip()
        if befallen(other) != other and befallen(one := line[first:hit.end("whom")] + line[hit.end():ends]) != one:
            return [said.back(line[:hit.end("whom")] + line[hit.end():]), said.back(other)]
    return [said.back(line)]


# ---- a whole sentence ---------------------------------------------------------------------------------
class Reader:
    """Takes everything out of one line that is a reaction. What is left keeps its order, with signs where something was"""
    def __init__(self, line):
        self.masked, self.taken = Masked(line), []  # taken: [(the words, what they mean)]
        self.masked.text = befallen(to_bed(self.masked.text))
        self.masked.text = re.sub(rf"\b(greet[^.;!?\n]*?\s)(?:with|by) an? (?:\w+ )?({'|'.join(GESTURES)})\b", lambda hit: f"{hit[1]}with {self.masked.mask([GESTURES[hit[2].lower()]])}", self.masked.text, flags=re.I)
        self.masked.text = COMERS.sub(r"\1everybody", self.masked.text)
        self.masked.text = WHO_DOES.sub(lambda hit: f"{re.sub(' from$', ' away' * ('away' not in hit[1]), hit[1])} when somebody ", self.masked.text)
        self.masked.text = re.sub(rf"\b(?:{'|'.join(REACT_TO)})", lambda hit: next(f"when {what}, " for said, what in REACT_TO.items() if re.fullmatch(said, hit[0], re.I)), self.masked.text, flags=re.I)
        for step in (self.stops, self.leads, self.shop, self.changes, self.remembers, self.conditions, self.follows, self.meets, self.times, self.nights):
            step()
        self.text = self.masked.back(self.masked.text)

    def take(self, start, end, reacts, subject=""):
        """These words are understood. subject: whom they are about. It stays, and so does "she", unless the same sentence says it or all before it is about that one alone"""
        text = self.masked.text
        before, after = text[:start], text[end:]
        self.taken.append((self.masked.back(re.sub(SIGN, "", text[start:end])).strip(" ,"), reacts))
        so_far, then = re.sub(SIGN, "", before), re.sub(SIGN, "", after)
        here, alone = f"{re.split(r'[.!?;\n]', so_far)[-1]} {re.split(r'[.!?;\n]', then)[0]}", about_one(so_far)
        noun = furniture.one_of(subject.split()[-1].lower()) if subject and not re.fullmatch(HE, subject, re.I) else ""
        said = subject if noun and not re.search(rf"\b{re.escape(noun[:-1] if noun.endswith('f') else noun)}", so_far + then if alone else here, re.I) else ""
        if not noun and not alone and not here.strip(" ,") and (she := re.findall(r"\b(?:he|she)\b", text[start:end], re.I)):  # "Berta, a baker, and two guards. She calls the guards when robbed"
            said = she[0 if reacts.does else -1]
        ends = "." if re.search(r"[.!?]['\"”’]$", self.taken[-1][0]) and re.match(r"\s+[A-ZÀ-Þ]", after) else ""  # "greets elves with 'Welcome.' A bard .."
        self.masked.text = f"{before} {said} {hidden(reacts)}{ends} {after}"

    def leads(self):
        """"leads the player to the crypt and waits when they fall behind" """
        said = rf"{LINK}(?:\b(?:who|that|he|she|it|they)\s+)?\b(?:leads?|guides?|brings?|takes?|escorts?|shows?)\s+(?:{ANYBODY}|them|you)\s+(?:the way\s+)?(?:in)?to\s+(?P<what>(?:(?:the|an?|his|her|their)\s+)?[\w'-]+(?:\s+(?!(?:and|when|if|while|but|who|he|she|it|they|at|by)\b)[\w'-]+){{0,2}})" \
               rf"(?:\s*,?\s*(?:and|but)?\s*(?:{HE}\s+)?waits?(?:\s+for {ME})?(?:\s+(?:if|when|whenever|until|while)\s+{HE}\s+(?:falls?|stays?|lags?|is|are|gets?|comes?|catch(?:es)?)(?:\s+(?:too )?(?:far )?(?:behind|slow|back|up|away))?)?)?"
        if hit := re.search(said, self.masked.text, re.I):
            self.take(*hit.span(), Reacts(does=("lead", "to", doing.shorter(hit["what"]))))

    def shop(self):
        text = self.masked.text
        said = rf"{LINK}(?P<who>(?:(?:the|her|his|their|its|my|our|a|whose)\s+)?(?:[\w'-]+\s+)?{SHOPS}|\b(?:who|that|he|she|it|they)\b)?\s*(?:is|are|stays?|keeps?(?:\s+(?:the |his |her |a )?{SHOPS})?)?\s*(?:only )?(?:open(?:s|ed)?|sells?(?: \w+)?|trades?|does business|has (?:his|her|a|the) {SHOPS} open)\s+(?:only )?"
        hit = re.search(rf"{said}{TIME}", text, re.I)
        hours = span_of(hit) if hit else ""
        if not hit and (hit := re.search(rf"{said}at\s+(?P<open>{HOUR})\s*(?:,|and)+\s*(?:it |he |she )?closes?\s+at\s+(?P<shut>{HOUR})", text, re.I)):
            hours = span_of({"span": None, "at": None, "open": hit["open"], "shut": hit["shut"]})
        if hit:
            self.take(*hit.span(), Reacts(shop=hours), hit["who"] if hit["who"] and re.search(SHOPS, hit["who"], re.I) else "")

    def changes(self):
        """"At ten the guards change places", "two guards who swap posts every two hours" """
        text = self.masked.text
        first = re.search(rf"\b{MOMENTS}\s*,?\s*(?P<who>(?:(?:the|all|both|her|his|their|these)\s+)*(?:(?!(?:and|or|who|that)\b)[a-z'-]+\s+){{0,3}}?[a-z'-]+)\s+{CHANGE}", text, re.I)
        if hit := first or re.search(rf"{LINK}(?:\b(?:who|that|they|both|all)\s+)*\b{CHANGE}(?:\s*,?\s*{MOMENTS})?", text, re.I):
            hours = sorted({hour for one in re.findall(rf"\b{HOUR}", hit["at"] or "", re.I) if (hour := hour_of(one)) is not None} | {int(span.split("-")[0]) for said, span in SPANS.items() if re.search(rf"\b(?:{said})", hit["at"] or "", re.I)})
            if hit["every"]:
                step = 1 if re.match(r"hour", hit["every"], re.I) else 2 if re.match(r"other|second", hit["every"], re.I) else hour_of(hit["every"].split()[0]) or 24
                hours = list(range(0, 24, step))[1:] + [24]
            ends = hours[1::2] + [hours[0] if len(hours) > 1 else hours[0] + 12] * (len(hours) % 2) if hours else []  # they stay so until the next time. One time a day: for twelve hours
            spans = [f"{one}-{other % 24}" for one, other in zip(hours[::2], ends)]
            who = first["who"] if first and not re.fullmatch(rf"{HE}(?:\s+(?:all|both))?", first["who"], re.I) else ""
            self.take(*hit.span(), Reacts(times=tuple((span, "stand", "", SWAP) for span in spans)) if spans else Reacts(lost=(f"{lost(self.masked.back(hit[0]))} (when?)",)), who)

    def remembers(self):
        """"She remembers the player: the second time she says 'You again!'", also after a theft"""
        said = rf"{LINK}(?:\b(?:who|that|he|she|it|they)\s+)?\b(?P<never>never forgets?|remembers?|recogni[sz]es?|does(?:n['’]t| not) forget)\s+(?P<whom>[^,.;:!?\U00100000-\U0010ffff]*?)(?P<ever>\s+(?:for ever|forever|always|for good))?(?=\s*(?:[,.;:!?]|$|and\b|when\b|if\b|{SAID}))"
        for hit in reversed([*re.finditer(said, self.masked.text, re.I)]):
            words = re.sub(r"\b(?:every|a|the|any)\s+(?:face|visitor|player)s?\b|\bwho(?:m)? (?:he|she|it|they) (?:has |have )?met\b", "", hit["whom"], flags=re.I).strip()
            whom = who_is(words)
            if whom is None:
                continue
            row = "Thief! Out!" if "thief" in whom else "You! I have not forgotten what you did." if "attacker" in whom else ""
            self.take(*hit.span(), Reacts(rows=tuple(f"sees {one} | {row}" for one in whom if row), keeps="ever" if hit["ever"] or hit["never"].lower().startswith("never") else "visit"))
        times = {r"first": "new", r"second|next|other|2nd": "again", r"third|3rd": "time3", r"fourth": "time4", r"fifth": "time5"}
        said = rf"(?:[\s,:]*\b(?:and|but))*[\s,:]*(?:(?:on|at)\s+)?\b(?:the\s+)?(?P<nth>{'|'.join(times)})\s+(?:time|visit|meeting)(?:\s+(?!says?\b)(?:that\s+)?(?:(?:{HE}|the player|a player|somebody|you)\s+)(?:meets?|sees?|comes?|visits?|returns?|enters?)(?:\s+(?:back|{ME}|again|by|in|the player))*)?[\s,:]*" \
               rf"|(?:[\s,:]*\b(?:and|but))*[\s,:]*(?P<also>(?:also\s+)?after\s+(?:an?\s+|being\s+|having been\s+)?(?:fight|theft|attack|robbery|attacked|robbed)(?:\s+or\s+(?:an?\s+|being\s+)?(?:fight|theft|attack|robbery|attacked|robbed))?)[\s,:]*|(?:[\s,:]*\b(?:and|but))*[\s,:]*(?P<then>(?:from then on|after that|later|when they meet again))[\s,:]*"
        start = 0
        while hit := re.compile(said, re.I).search(self.masked.text, start):
            start = hit.end()
            if found := chain(self.masked, hit.end()):
                who = [next(word for one, word in times.items() if re.fullmatch(one, hit["nth"], re.I))] if hit["nth"] else ["again"] if hit["then"] else [
                    *(["attacker"] if re.search(r"fight|attack", hit["also"], re.I) else []), *(["thief"] if re.search(r"theft|robb", hit["also"], re.I) else [])]
                self.take(hit.start(), found.end, Reacts(rows=tuple(" | ".join([f"sees {one}", *found.does]) for one in who), keeps="visit"), found.subject)
                start = hit.start()

    def conditions(self):
        """"if somebody draws a weapon, they say ..", "runs away when she is attacked" """
        start = 0
        while hit := re.compile(WHEN, re.I).search(self.masked.text, start):
            start, text = hit.end(), self.masked.text
            if re.compile(rf"\s*(?:{OTHERS_WORK})", re.I).match(text, hit.end()):
                continue
            stop = re.compile(r"[.;!?\n]|$").search(text, hit.end()).start()
            found = condition(text, hit.end())
            before = next(((at, does) for at in (*begins(text, hit.start()), *verbs_before(text, hit.start())) if (does := chain(self.masked, at, hit.start())) and not re.sub(LINK, "", text[does.end:hit.start()], flags=re.I)), None)
            behind = chain(self.masked, found[1]) if found else None
            if found and found[0] == ["rain"] and not behind and not before:
                if went := self.when_it(hit, found[1], stop, "rain"):
                    start = went
                    continue
            if found and before and not (behind and behind.does and re.match(r"\s*,", text[found[1]:])):  # "she runs away when .., and calls the guards"
                more = behind.does if behind else []
                self.take(before[1].start, behind.end if behind else found[1], self.rows(found, [*before[1].does, *more]))
            elif found and behind:
                self.take(max(0, self.linked(hit.start())), behind.end, self.rows(found, behind.does), behind.subject)
            else:  # it is said when, but nobody understands what or when
                at = before[1].start if before else self.linked(hit.start())
                if found and (more := re.compile(rf"\s*,?\s+(?:and|while|but)\s+(?=(?:an?|the|his|her|its|their|some|several|others|another|{NUMBER})\b)|\s*,\s*(?=(?:an?|the)\b.*?\b(?:is|are|\w+s)\b)", re.I).match(text, found[1])):
                    stop = more.start()  # "when somebody comes near, and two children play": they are there all the same
                self.take(at, stop, Reacts(lost=(lost(self.masked.back(text[at:stop])),)))
            start = 0

    def linked(self, at):
        """Where the small words begin that stand before this place"""
        return re.compile(r"(?:[\s,]*\b(?:and|but|who|that|also)\b)*[\s,]*$", re.I).search(self.masked.text[:at]).start()

    @staticmethod
    def rows(found, does):
        """found: from condition()"""
        does, heads = sorted(does, key=lambda one: one == "-> runs away"), found[0]
        return Reacts(rows=tuple(" | ".join([head, *does]) for head in heads), keeps="visit" if any(re.search(r"\b(?:again|new|thief|attacker|time\d)\b", head) for head in heads) else "", watch=doing.shorter(found[2]) if found[2] else "")

    def when_it(self, hit, end, stop, hours):
        """What they do and where while it rains or at an hour, before or behind the words for that -> whether something was found"""
        text = self.masked.text
        first = re.search(r"(?:^|[,.;!?\n]|\b(?:and|but|who|that))\s*$", text[:hit.start()], re.I)  # "sweeps, and when it rains goes inside", but "works from eight to six and sleeps at night"
        return next((went for way in ((self.behind, self.before) if first else (self.before, self.behind)) if (went := way(hit, end, hours))), 0)

    def behind(self, hit, end, hours):
        text = self.masked.text
        behind = re.compile(r"[\s,]*(?P<words>[^,.;!?\n]*)").match(text, end)
        who = re.match(rf"\s*(?P<noun>{THE_ONE})\s+(?!{SAID})", behind["words"], re.I)
        words = behind["words"][who.end():] if who else behind["words"]
        if words.strip() and (act := act_in(words)):
            return self.took(self.linked(hit.start()), behind.end(), Reacts(times=((hours, *act),)), who["noun"] if who else re.match(rf"\s*(?:{HE}\b)?", words, re.I)[0].strip())
        return 0

    def before(self, hit, end, hours):
        text = self.masked.text
        for at in begins(text, hit.start()):
            words = re.sub(rf"^{LINK}", "", text[at:hit.start()], flags=re.I)
            who = re.match(rf"\s*(?P<noun>{THE_ONE})\s+", words, re.I)
            if act := act_in(words[who.end():] if who else words):
                return self.took(at, end, Reacts(times=((hours, *act),)), who["noun"] if who else "")
        return 0

    def took(self, start, end, reacts, subject):
        self.take(start, end, reacts, "" if re.fullmatch(HE, subject or "", re.I) else subject)
        return max(1, start)

    def follows(self):
        """"follows whoever feeds it", "follows the knight" """
        said = rf"{LINK}(?:\b(?:who|that|he|she|it|they)\s+)?(?<!stop )(?<!stops )\bfollow(?:s|ing)?\s+(?P<whom>(?:whoever|anybody who|anyone who|everybody who|everyone who|the (?:player|one) who)\s+(?P<what>[^,.;:!?]*?)(?=\s*(?:[,.;:!?]|$|and\b))|(?:{ANYBODY})(?![\w'-])|(?:(?:the|his|her|its|their)\s+)(?!(?:road|path|way|river|trail|orders?|rules?|laws?|call)\b)[\w'-]+(?:\s+(?!(?:and|who|at|in|on|by|with|when|if|from|everywhere|around|through|during|while|all|to)\b)[\w'-]+){{0,2}}|(?-i:[A-Z])[\w'-]+)(?:\s+(?:around|everywhere|all day|all the time|wherever {HE} goes?))?"
        if not (hit := re.search(said, self.masked.text, re.I)):
            return
        if hit["what"]:
            found = condition(f"somebody {hit['what']}", 0)
            if found and found[1] == len(f"somebody {hit['what']}"):
                self.take(*hit.span(), self.rows(found, ["-> follows"]))
            else:
                self.take(*hit.span(), Reacts(lost=(lost(self.masked.back(hit[0])),)))
        elif re.fullmatch(ANYBODY, hit["whom"], re.I):
            self.take(*hit.span(), Reacts(rows=("sees | -> follows",)))
        else:
            more = one_more(self.masked.text, hit.end())  # "follows the king and the queen" made one more queen
            self.take(hit.start(), more[1] if more else hit.end(), Reacts(does=("follow", "near", doing.shorter(hit["whom"]))))

    def meets(self):
        """"greets dwarves with 'Well met!', and women with 'My lady.'", "tells elves 'Go home!'" """
        verbs = "|".join(f"(?P<m{n}>{said})" for n, said in enumerate(MEETS))
        whom, sign = r"(?P<who>[^.;:!?\U00100000-\U0010ffff]*?)", r"\s*(?:\s(?:with|by saying|saying|and says?|as)\s)?[\s,:]*"
        said = re.compile(rf"(?P<link>{LINK}(?:\b(?:who|that|he|she|it|they)\s+)?)\b(?:(?:{verbs})\s+{whom}(?:{sign}(?P<lines>{LINES})|(?!\s*\bin\s[^.;:!?,\U00100000-\U0010ffff]*{sign}{SAID})(?!\s*\b(?:who|that)\b)(?P<none>(?=\s*(?:[,.;!?]|$|{SIGN}|\bon sight\b|\b(?:and|but|who|when|if|at|in|from|by)\b))(?:\s+on sight)?))"
                          rf"|{SAY}\s+(?P<first>{LINES})\s+to\s+(?P<to>[^,.;:!?]*?)(?=\s*(?:[,.;!?]|$|\b(?:and|but|who|when|if)\b))|(?:tells?|says? to|asks?)\s+(?P<told>[^,.;:!?\U00100000-\U0010ffff]*?)[\s,:]*(?P<says>{LINES}))", re.I)
        start, there = 0, re.match(r"\s*(?:(?:all|both)(?: the)?|the) [\w'-]+s\b", self.masked.text, re.I)  # "the guards" who are there already have their conversation
        while hit := said.search(self.masked.text, start):
            start = hit.start() + max(1, len(hit["link"]))
            n = next((n for n in range(len(MEETS)) if hit[f"m{n}"]), None)
            who = who_is(hit["who"] if n is not None else hit["to"] or hit["told"], n is not None)
            lines = self.masked.lines(hit["lines"] or hit["first"] or hit["says"] or "")
            usual = [*MEETS.values()][n] if n is not None else ()
            if not lines and not usual:
                continue
            plain = n not in (None, 0) and usual and usual[0][0] in "*-" and hit["lines"]  # "bows to dwarves and says 'Hail!'": both
            rows = []
            if who is None:
                if (hit["lines"] or hit["says"] or hit["first"]) and not re.fullmatch(rf"(?:{WHOM})?", (hit["who"] or hit["to"] or hit["told"] or "").strip(), re.I):
                    self.take(hit.start(), hit.end(), Reacts(lost=(lost(self.masked.back(hit[0])),)))
                    start = 0
                continue
            if who == [""] and not there and (lines or usual[0][:2] == "->"):  # that is the beginning of a conversation, see dialogs.py. Whom one attacks at sight is what a faction is for
                continue
            rows += [" | ".join([f"sees {one}".strip(), *(usual if plain else ()), *(lines or usual)]) for one in who]
            end = hit.end()
            while not lines and (next_ := re.compile(r"\s*(?:,|\band\b|\bor\b)\s*(?:and |or )?([\w'-]+)(?=\s*(?:[,.;!?]|$|\band\b))", re.I).match(self.masked.text, end)) and (others := who_is(next_[1])) not in (None, [""]):  # "barks at cats and wizards"
                rows += [" | ".join([f"sees {one}", *usual]) for one in others]
                end = next_.end()
            while not lines and (more := one_more(self.masked.text, end)):  # "bows to the king and the queen"
                rows, end = [*rows, *(" | ".join([f"sees {one}".strip(), *usual]) for one in who_is(f"the {more[0]}", True) or ())], more[1]
            if (then := chain(self.masked, end, first=False)) and then.does[0][:2] == "->":  # "and attacks them after ten seconds"
                rows, end = [" | ".join([row, *then.does]) for row in rows], then.end
            more = re.compile(rf"\s*[,;]?\s*(?:(?:and|but|or)\s+)?(?:{HE}\s+)?(?:greets?\s+|to\s+)?(?P<who>[^.;:!?,\U00100000-\U0010ffff]+?){sign}(?P<lines>{LINES})", re.I)
            while (next_ := more.match(self.masked.text, end)) and (others := who_is(next_["who"], True)) is not None and not re.search(rf"\b(?:{SAY})\s*$", next_["who"], re.I):
                rows += [" | ".join([f"sees {one}".strip(), *(usual if plain else ()), *self.masked.lines(next_["lines"])]) for one in others]
                end = next_.end()
            self.take(hit.start(), end, Reacts(rows=tuple(rows), keeps="visit" if any(re.search(r"\b(?:again|new|thief|attacker)\b", row.split(" | ")[0]) for row in rows) else ""))
            start = 0

    def times(self):
        """"at noon they all come to the long table", "works at the forge from eight to six", "at noon she says 'Lunch!'" """
        start = 0
        while hit := re.compile(rf"\b{TIME}", re.I).search(self.masked.text, start):
            start, hours = hit.end(), span_of(hit)
            stop = re.compile(r"[.;!?\n]|$").search(self.masked.text, hit.end()).start()
            if self.when_it(hit, hit.end(), stop, hours):
                start = 0
            elif found := chain(self.masked, hit.end()):
                self.take(self.linked(hit.start()), found.end, Reacts(rows=(" | ".join([f"hour{hours.partition('-')[0]}", *found.does]),)), found.subject)
                start = 0

    def nights(self):
        """"at night they go home". What doing.py knows of the night is left to it"""
        said = rf"(?:goes|go|walks?|returns?|retires?)(?: back)?\s+(?P<how>to|into|in)?\s*(?P<what>home|inside|indoors|(?:the|his|her|their|its) (?!bed\b)[\w'-]+)(?=\s*(?:[,.;!?\n]|$|and\b|{NIGHTS}))"
        hit = re.search(rf"\b{NIGHTS}[\s,]*(?P<who>{THE_ONE}|{HE})?(?: all| both)?\s*{said}", self.masked.text, re.I) or re.search(rf"(?P<who>{THE_ONE}|\b{HE}|\bwho)?(?: all| both)?\s*\b{said}\s*{NIGHTS}", self.masked.text, re.I)
        if hit:
            what = doing.shorter(hit["what"])
            self.take(self.linked(hit.start()), hit.end(), Reacts(times=(("20-6", "stand", "in", "inside" if what == "indoors" else what),)), "" if re.fullmatch(rf"{HE}|who", hit["who"] or "", re.I) else hit["who"] or "")

    def stops(self):
        said = rf"{LINK}(?:\b(?:who|that|he|she|it|they)\s+)?\b(?:no longer|does(?:n['’]t| not)|do(?:n['’]t| not)|shall not|stops?|never)\s+(?:(?P<all>react(?:s|ing)?(?: to (?:anything|anybody|anyone|players?|him|her|them))?)|(?:greet(?:s|ing)?|react(?:s|ing)? to)\s+(?P<who>[^,.;:!?]*?))(?:\s+(?:any ?more|any longer))?(?=\s*(?:[,.;:!?]|$))"
        if hit := re.search(said, self.masked.text, re.I):
            who = None if hit["all"] else who_is(re.sub(r"\s+any ?more$", "", hit["who"]))
            self.take(*hit.span(), Reacts(stops=("all",)) if hit["all"] or who == [""] else Reacts(stops=tuple(f"sees {one}" for one in who)) if who else Reacts(lost=(lost(hit[0]),)))


KEEPS = ("merchant", "innkeeper", "smith")  # the trades that keep a shop
EVERY = r"(?:all|every ?(?:body|one)|they|them|all of them|all (?:the )?people|the people|folk)(?: here| there| all)?"


def earlier(words, lines):
    """The number of the last line that makes those who are meant by "the guards", or None"""
    one = re.sub(r"(?<=[^s])s$", "", words.lower())
    many = rf"(?<![\w'-]){re.escape(one)}(?:s|es)?(?![\w'-])"
    makes = lambda line: re.split(r"\b(?:with|who|that|in|at|on|by|near)\b|[,.;]", re.sub(WITH_VERB, "", line).lower())[0]
    return next((n for n in reversed(range(len(lines))) if re.search(many, makes(lines[n])) and not re.match(r"\W*the\b", lines[n], re.I)), None)


def before_it(lines, shop):
    """The number of the line that "she", or "the shop", belongs to: never one about everybody. A shop is a trader's, or that of the one who was made just before; None: whoever keeps one there"""
    those = [n for n, line in enumerate(lines) if (words := re.sub(WITH_VERB, "", line).strip()) and words not in ("everybody", "whoever keeps the shop")]
    if shop:
        makes = lambda n: re.split(r"\b(?:who|that|with|for|of|at|by|in)\b|[,.;]", re.sub(WITH_VERB, "", lines[n]))[0]
        return next((n for n in reversed(those) if doing.trade_of(makes(n)) in KEEPS), those[-1] if those and those[-1] == len(lines) - 1 and not re.match(r"\W*the\b", lines[-1], re.I) else None)
    return those[-1] if those else None


ONE_MORE = re.compile(rf"(?:[.!?]+\s+|\s*,\s*(?:(?:and|while|but)\s+)?|\s+(?:and|while|but|with)\s+)(?=(?:an?|the|his|her|its|their|some|several|others|another|{NUMBER})\b)|[.!?]+\s+(?=\S)|\n", re.I)  # where somebody else may begin
SEVERAL = re.compile(rf"\b(?:and|both|all|some|several|many|others|they|{'|'.join(word for word in NUMBERS if word != 'one')})\b|\b\d+\b", re.I)


def of_several(line):
    """Whether more people than one may be in it: "a maid sweeps the floor and a guard ..", or a story of several sentences"""
    return bool(ONE_MORE.search(Masked(re.sub(WITH_VERB, "", line).strip(" .!?")).text))


def about_one(line):
    """Whether all of it is about one person, or nothing was said yet: "Berta, a baker. She sweeps the floor." """
    said = re.sub(r"[.!?;]+\s+(?=(?:he|she)\b)", " ", re.sub(r"^(\W*(?-i:[A-ZÀ-Þ])[\w'’ -]*),\s+(?=(?:an?|the)\s)", r"\1: ", line.strip(" ,.;!?")), flags=re.I)
    return ";" not in said and not of_several(said) and not re.match(rf"\W*(?:(?:the|both|all|some)\s+)*(?!one\b)(?:{NUMBER})\s", said, re.I)


def in_place(text):
    """Of several people in one text each keeps what is their own: a sign stays where its words stood, behind a verb if no other is there, "and the others bow<sign>". Who tells these people
    apart later looks for a verb, and gave the bow of "two sweep the floor and the others bow to the king" to those who sweep. opened takes it away again"""
    text = re.sub(rf"([.!?]+)\s*({SIGN})\s*(?:[.!?]+|$)", r" \2\1", text)  # "When a player comes near, he waves." is about the one before
    def shown(hit):
        so_far = re.split(r"[.!?;\n]\s+", Masked(re.sub(WITH_VERB, "", text[:hit.start()])).text)[-1].strip(" ,")
        own = ONE_MORE.split(so_far)[-1].strip(" ,")
        if not own or not re.search(r"\w$", own) or doing.understood(own)[1].busy:
            return hit[0]
        among = so_far if not doing.understood(so_far)[1].busy else own  # "the king and the queen bow"
        many = SEVERAL.search(among) or furniture.one_of(among.split()[-1].lower()) != among.split()[-1].lower()
        return f" {'bow' if many else 'bows'}{hit[0].strip()}"
    return re.sub(rf"\s*{SIGN}", shown, text)


def taken(who):
    """The words for people, line by line, with signs in place of their reactions. A line that only says what "she" or "they" do then belongs to those before it"""
    out = []
    for line in (one for said in str(who).split("\n") for one in each_of(said)):
        text = Reader(line).text if line.strip() else line
        rest, reacts = opened(text)
        if not reacts:
            out.append(line)
            continue
        shop = re.fullmatch(rf"\W*(?:(?:the|her|his|their)\s+)?{SHOPS}\W*", rest, re.I)
        alone = re.fullmatch(rf"\W*(?:(?:the|her|his|their)\s+)?(?:{SHOPS}|{HE})?\W*", rest, re.I)
        of_these = re.fullmatch(r"\W*(?:the|all(?: the)?|both(?: the)?)\s+([\w' -]+?)\W*", rest, re.I)
        if of_several(rest):
            out.append(in_place(text))
        elif of_these and (n := earlier(of_these[1], out)) is not None and not of_several(out[n]):  # "two guards at the door", and then "the guards say .."
            out[n] = f"{out[n]} {hidden(reacts)}"
        elif alone and not shop and (she := re.findall(r"\b(?:he|she)\b", Masked(line).text, re.I)) and any(map(about_one, out[:-1])) and (re.match(r"\W*[A-ZÀ-Þ][\w'’ -]*[,:]\s", out[-1]) or not about_one(out[-1])):
            out.append(f"{she[-1]} {hidden(reacts)}")  # behind "two guards" she is somebody of an earlier line, and shelf.Folk.lines_of knows who
        elif alone and out and not re.search(r"\b(?:they|all)\b", line, re.I) and out[-1].strip() and (n := before_it(out, bool(shop))) is not None and not of_several(out[n]):
            out[n] = f"{out[n]} {hidden(reacts)}"
        elif shop:
            out.append(f"whoever keeps the shop {hidden(reacts)}")
        elif not rest.strip(" .,") and re.search(r"\b(?:they|all|everybody|everyone)\b", Masked(line).text, re.I):
            out.append(f"everybody {hidden(reacts)}")
        else:
            out.append(f"{rest} {hidden(reacts)}")
    return "\n".join(out)


# ---- the variables --------------------------------------------------------------------------------------
def exact(row):
    """How exactly the beginning of a row says who is meant: the script takes the first one that fits"""
    words = [word for word in row.split(" | ")[0].split() if word not in EVENTS and word != "or"]
    return -sum({"new": 0.5, "again": 0.5}.get(word, 2 if word[0] == "@" or word in ("thief", "attacker") or word.startswith("time") else 1) for word in words)


def joined(old, new, stops=()):
    """The rows of somebody with new ones: one that begins the same takes the place of the old one"""
    head = lambda row: row.split(" | ")[0]
    gone = {head(row) for row in new} | set(stops)
    return sorted(dict.fromkeys([*(row for row in old if head(row) not in gone and "all" not in stops), *new]), key=exact)
