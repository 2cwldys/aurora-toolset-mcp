"""Who plays which part in a wish, one whole sentence for each of them, as make_person reads it: with all that is said of somebody, and only that, who "him" is, which of four guards stand where, that "one of
them an ambassador" is one of the six, and that the chef "in the kitchen beside the hall" is in the kitchen"""
import re
from typing import NamedTuple

import demands
import dialogs
import doing
import furniture
import groups
import mimes
import naming
import openair
import people
import roomsense
import whereto
from demands import NUMBER, number

SIDE = r"(?:between|with|for|to|of|at|by|near|beside|behind|before|around|after|among|over|on|in|from|next to|in front of|against|about)"
VERB = (r"(?:guards?|leads?|serves?|watch(?:es)?|helps?|follows?|protects?|loves?|hates?|teach(?:es)?|feeds?|holds?|carr(?:y|ies)|brings?|attacks?|greets?|praises?|hunts?|chases?|looks? after|cares? for|tends?|joins?|meets?|sees?|calls?|orders?|"
        r"lets?|frees?|judges?|has|have|gives?|tells?|asks?)")
OBJECT = re.compile(rf"\b(?:{SIDE}|{VERB})\s+$", re.I)  # before somebody who is not the one that the sentence is about
HANDLED = re.compile(rf"\b(?:{'|'.join(does for does, (_, _, n) in mimes.ACTS.items() if not n)})\s+(?:(?:his|her|their|its)\s+)?$", re.I)  # "waters the camels": they are what the driver does
AMONG = re.compile(rf"(?:,\s*)?(?P<many>{NUMBER.pattern})\s+of\s+(?:them|these|whom|which)\s+(?:(?:is|are)\s+)?$|\bamong (?:them|these|whom)\s+(?:(?:is|are|there (?:is|are))\s+)?$", re.I)
LEADS = re.compile(r"\bleads?\s+(?:them|the \w+)\b", re.I)
GENERAL = re.compile(r"\b(?:people|persons|souls|inhabitants|residents|villagers|townsfolk|citizens|locals)$", re.I)
LIVES = re.compile(r"\s+(?:(?:who|that)\s+)?(?:lives?|dwells?|stays?|are|is)\s+(?:there|here|in it|inside)\b", re.I)
PART = re.compile(rf"(?:^|(?<=[,.;:])|\band\b)\s*(?P<many>{NUMBER.pattern}|one|another|the others?|the rest)(?:\s+of\s+(?:them|these|those))?\s+(?=(?:{SIDE}|[a-z]+s?\b))", re.I)
WHO = re.compile(r"\b(?P<him>him|her|them|(?<=beside )it|(?<=behind )it|(?<=near )it)\b(?!\s+[a-z]+(?:\s+(?:on|in|at|who|with)\b|\s*[,.;]|$|\s+(?:begs?|stands?|sits?|waits?|sleeps?|works?)\b))", re.I)  # "her guard" is somebody else
ITEM = r"(?:(?!(?:and|each|with|who)\b)[\w'-]+\s?){1,3}"
EACH = re.compile(rf",?\s*\b(?:one\s+)?(?:each\s+)?(?:for|of|from)\s+(?P<list>{ITEM}(?:,\s*{ITEM})+,?\s*\band\s+{ITEM})", re.I)
# what somebody holds, or has at the belt
IN_HAND = (r"(?:weapons?|(?:long|short|great|bastard |two-handed )?swords?|(?:battle|great|hand)?axes?|(?:long|short|cross)?bows?|(?:quarter)?sta(?:ff|ffs|ves)|(?:war)?hammers?|spears?|halberds?|maces?|daggers?|kni(?:fe|ves)"
           r"|scythes?|sickles?|clubs?|flails?|morningstars?|rapiers?|scimitars?|katanas?|slings?|whips?|tridents?|pikes?|lances?|shields?|torch(?:es)?|lanterns?|wands?|crooks?|canes?|walking sticks?)")
DOES = (r"(?:sits?|stands?|plays?|sleeps?|guards?|walks?|works?|patrols?|lies?|lie|kneels?|drinks?|eats?|dances?|sings?|waits?|reads?|prays?|cooks?|talks?|rests?|keeps?|watch(?:es)?|leans?|begs?|wanders?|haunts?|paces?|sweeps?|serves?|carr(?:y|ies)|holds?|"
        r"wears?|cleans?|hides?|plays?|fish(?:es)?|mends?|repairs?|argues?|laughs?|snores?|coughs?|sneezes?|yawns?|growls?|barks?|howls?|purrs?|bleats?|moos?|neighs?|clucks?|meows?|squabbles?|quarrels?|bickers?|(?:arm[- ]?)?wrestles?|writes?|brews?|rings?|tends?|digs?|chops?|saws?|trains?|lifts?|hands?|stirs?|sharpens?|whets?|fights?(?=\s+(?:with|each|against|over|for))|bakes?|sews?|knits?|weaves?|cheers?|gambles?|juggles?|weeps?|mourns?|whispers?|studies|study|rolls?|shovels?|peels?|counts?|tastes?|shouts?|waves?|hammers?|polish(?:es)?|grinds?|kneads?|pours?|hauls?|loads?|stacks?|drags?|throws?|paints?|pulls?|push(?:es)?|howls?|barks?|crawls?|chases?|boasts?|moans?|groans?|screams?|runs?|rows?|shovels?|scrubs?|wash(?:es)?|feeds?|builds?|loads?|gossips?|quarrels?|fights?|swims?|jumps?|climbs?|flies|fly|flutters?|grazes?|hums?|murmurs?|mutters?|points?(?= (?:at|to))|calls? out|announces?|warms?(?= (?:his|her|their))|" + mimes.DOES + ")")
ASKS = re.compile(r"\s*(?:,\s*)?\b(?:(?:and\s+)?(?:who\s+)?(?:alone\s+)?knows?\s+(?:who|what|where|how|why|when|that|about|of|which)|asks? (?:for|the|about)|tells?|warns?|says?|complains?|praises?|explains?|speaks? of|gives? the quest)\b.*$", re.I | re.S)
AWAY = re.compile(r"\b(?:never (?:arrived|came(?: back| home)?|returned)|(?:is|are|was|were) (?:gone|missing|lost)|(?:has|have) (?:been (?:gone|missing|lost|stolen|kidnapped|abducted|taken|dead)|run away|gone missing)|ran away|disappeared|vanished|died|fell(?! (?:asleep|in love|in with|ill|to)\b)|drowned|(?:is|are|was|were) (?:dead|killed|buried|kidnapped|abducted|taken))\b", re.I)
HE_IS = re.compile(r"(?:^|[;,.]|\band\b)\s*(?:he|she|they)\s+(?:is|are)\s+(?P<how>[^.;,!?\n]+)", re.I)
HURT = re.compile(r"\b(?:wounded|injured|hurt|dying|unconscious|sick|ill)\b", re.I)
# What people say, and how one says the same so that somebody can stand there and do it
PLAINER = ((r"\b(?:crawl|scuttle|skitter|slither|swarm)(?P<s>s?)\s+(?:over|across|along|up|on|about|around)\s+(?:the|its|their)\s+[\w-]+", r"wander\g<s> around"),
           (r"\b(?:block|bar|obstruct)(?P<s>s?)\s+(?:the|their|his|her|our)\s+(?:way|path)\b", r"stand\g<s> on the road"), (r"\b(?:block|bar|obstruct)(?P<s>s?)\s+(?:the|their|his|her|our)\s+(?=road|street)", r"stand\g<s> on the "), (r"\b(?:block|bar|obstruct)(?P<s>s?)\s+the\s+(?=(?:[\w-]+\s+)?(?:bridge|entrance|exit|door|gate|passage|stairs|tunnel)\b)", r"stand\g<s> before the "),
           (r"\b(?:who\s+|that\s+)?lie(?P<s>s?)\s+(?:(?:dead|wounded|sick|injured|drunk)\s+)?in\s+(?:the|an?|his|her|their)\s+(?:field|snow|mud|grass|road|street|sand|gutter|corner|tent|shelter|hut|ditch)\b", r"sleep\g<s> on the ground"),
           (r"\bstir(?P<s>s?)\s+(?:an?|the|his|her|their)\s+(?:[\w-]+\s+){0,2}?(?P<pot>kettle|cauldron|pot|vat)\b(?:\s+(?:in front of|behind|beside|next to|near|before|outside)\s+(?:the|an?)\s+[\w-]+)?", r"stir\g<s> the \g<pot>"), (r"\bhold(?P<s>s?)\s+(?:his|her|their|an?|the)\s+(?:[\w-]+\s+)?(?P<kid>child|children|baby|son|daughter|boy|girl)\b", r"stand\g<s> beside the \g<kid>"),
           (r"\b(?:carry|carries|haul(?P<s>s)?|drag(?P<t>s)?|bring(?P<u>s)?)\s+[\w-]+(?:\s+[\w-]+)?\s+(?=from\s+the\b)", "walks "),
           (r"\bplay(?P<s>s?)\s+for\s+(?=the\b)", r"play\g<s> beside "),
           (r"\b(?:who\s+|that\s+)?lie(?P<s>s?)\s+(?:wounded\s+)?on the (?:ground|floor)\b", r"sleep\g<s> on the ground"), (r"\bin\s+furs?\b(?!\s+(?:coat|cloak|robe|armou?r))", "in a fur coat"), (r"\bplay(?P<s>s?)\s+(?:cards|dice|chess|games?)\s+(?=at\b)", r"sit\g<s> "), (r"\bplay(?P<s>s?)\s+(?:cards|dice|chess)\b", r"sit\g<s> together"), (r"\barm[- ]?wrestle(?P<s>s?)\b(?!\s+(?:at|on|beside|in|with)\b)", r"sit\g<s> together"), (r"\barm[- ]?wrestle(?P<s>s?)\b(?=\s+at\b)", r"sit\g<s>"), (r"\bkeep(?P<s>s?)\s+the\s+(?P<bar>bar|counter|inn)\b", r"stand\g<s> behind the bar"),
           (r"\bhaunt(?P<s>s?)\s+the\b", r"wander\g<s> around in the"), (r"\bhaunt(?P<s>s?)(?:\s+(?:it|them|this place|there))?(?=\s*(?:[,.;!?]|$|and\b))", r"wander\g<s> around"), (r"\b(?:look|care)(?P<s>s?)\s+(?:after|for)\b|\btend(?P<t>s?)(?:\s+to)?\b(?=\s+(?:the|an?|two|three)\b)", r"stand\g<s> beside"), (r"\bwatch(?P<s>(?:es)?)\s+(?=the\b)(?!the\s+(?:gallows|scaffold|stage|hanging|execution|fire|flames|campfire|bonfire|river|sea|waves|fountain|arena)\b)", r"guard "),
           (r"\bsell(?P<s>s?)\s+[^,.;]*?\b(?:at|from|behind)\s+(?:an?|the|his|her)\s+(?=(?:[\w-]+\s+)?(?:stall|stand|booth|counter)\b)", r"stand\g<s> behind the "), (r"\bsell(?P<s>s?)\s+(?:(?:his|her|their|fresh|some|stolen|old|strange|cheap|smuggled|hot)\s+)*[\w-]+", r"stand\g<s>"),
           (r"\s+(?:at|on|near)\s+the\s+(?:edge|border|end|rim|outskirts)\s+of\s+the\s+[\w-]+(?=\s+(?:next to|beside|near|at|by|behind)\s)", ""),
           (r"\bnext to\s+(?:two|three|four|five|six|seven|eight|nine|ten|twelve|some|several|many)\s+(?:[\w-]+\s+)?(?=[\w-]+(?:\s*(?:$|[,.;])))", "beside the "),
           # What nobody can do there, in the words for the nearest thing that somebody can: they are at the right place and look busy
           (r"(?<!the )(?<!his )(?<!her )(?<!an )(?<!a )(?<!to )\b(?:train|practi[sc]e)(?P<s>s?)\b(?!\s*(?:$|[.,;:!?]|(?:in|at|on|by|near|beside|before|behind|outside|inside|together|and|while|each|one)\b))(?!(?:\s+[\w'-]+){0,3}\s+(?:\w*swords?|swordplay|fighting|fencing|combat|spears?|\w*axes?|\w*staffs?|staves|weapons?|fists|clubs?|sticks?|maces?|daggers?|tridents?|halberds?|rapiers?|blades?)\b)(?:\s+(?!(?:at|in|on|by|beside|next|near|behind|before|under|outside|inside|while|with|and|who|around)\b)[\w'-]+){0,6}", r"work\g<s>"),
           (r"\b(?:shovel|throw|put|load|pour|toss)(?P<s>s?)\s+[\w-]+(?:\s+[\w-]+)?\s+(?:in|into|onto|on)\s+(?:an?|the|his|her|their)\s+(?=(?:[\w-]+\s+)?(?:furnace|stove|oven|forge|fire|cauldron|kettle|pot)\b)", r"work\g<s> at the "),
           (r"\bchase(?P<s>s?)\s+(?:each other|one another)\b", r"wander\g<s> around"), (r"\beat(?P<s>s?)\s+(?!(?:at|in|on|with|and|beside|together|from)\b)(?:[\w-]+\s+){0,2}?[\w-]+(?=\s*(?:$|[,.;]|\b(?:at|in|on|with|and|beside|together|from)\b))", r"eat\g<s>"),
           (r"\b(?:lift|push|pull|roll|heave|carve|examine|inspect|search|ring|strike|pet|stroke|brush|groom)(?P<s>s?)\s+(?:an?|the|his|her|their)\s+(?=[a-z])", r"stand\g<s> beside the "), (r"\bstrikes\s+(?:an?|the)\s+(?=[a-z])", "stands beside the "),
           (r"\b(?:hand|give|share|deal|pass)(?P<s>s?)\s+out\s+(?:[\w-]+\s+){1,3}from\s+(?:an?|the|his|her)\s+", r"stand\g<s> beside the "),
           (r"\bplay(?P<s>s?)\s+(?:hide[- ]and[- ]seek|tag|catch|ball|leapfrog)\b|\bromp(?P<r>s?)\b", r"run\g<s> around"), (r"\b(?:hide|cower|crouch)(?P<s>s?)\b", r"stand\g<s>"), (r"\b(?:lurk|loiter|linger)(?P<s>s?)\b", r"wait\g<s>"), (r"\bbet(?P<s>s?)\b(?=\s+(?:at|on)\b)", r"stand\g<s>"),
           (r"\b(?:run|race|hop|trot)(?P<s>s?)\s+(?:from\s+(?P<a>[\w-]+)\s+to\s+(?P=a)|around|about|to and fro)\b", r"wander\g<s> around"),
           (r"\bspeak(?P<s>s?)\s+to\b", r"talk\g<s> with"), (r"\b(?:walk|stroll)(?P<s>s?)\s+(?:around|about)\b", r"wander\g<s> around"), (r"\bsit(?P<s>s?)\s+in\s+a\s+cage\b", r"rest\g<s> in the cage"), (rf"\bmourn(?P<s>s?)(?:{doing.MOURNED})?", r"weep\g<s>"), (r"\bgive(?P<s>s?)\s+(?:[a-z]+\s+)?(?:advice|directions|counsel)\b(?:\s+to\s+(?:(?:the|all|lost|young)\s+)?[a-z]+)?", r"talk\g<s>"), (r"\baround\s+around\b", "around"))
# somebody "at a stall", of whom nothing else is said any more since the shop has their goods
BEHIND = re.compile(r"^(?P<who>(?:(?!\b(?:stand|sit|work|wait|sleep|drink|lean|walk|talk|pray|sing|play|dance|look|eat|haggle|shout)s?\b|(?<=[a-z] )(?<!\ban )(?<!\bthe )(?<!\btwo )(?<!\bthree )(?<!\bsome )(?:cook|guard)s\b)[^,.;])*?)\s+at\s+(?:an?|the(?:\s+(?:other|next))?|another|his|her|their)\s+(?=(?:[\w-]+\s+)?(?:stall|booth|counter)\b)", re.I)
FROM = re.compile(r"\s*\bfrom\s+the\s+(?P<where>(?:(?:far|high|deep)\s+)?(?:desert|north|south|east|west|mountains|islands|jungle|forest|sea|coast|steppe|swamp|city|capital))\b", re.I)
LEVEL_OF = r"\blevel (\d+)"
DROPPED = (r"\s*\bgreets?\s+the\s+players?\b", r"\s*\bin\s+(?:chains|shackles|irons|fetters)\b", LIVES.pattern, r"\s+(?:who|which|that)\s+(?:live|lives)\b[^,.;]*")


TRADE = re.compile(r"(?:officer|overseer|\w*master|\w*mistress|foreman|foremen|headman|warden|keeper)$", re.I)  # trades that people.py has no clothes for, so that it takes only the other word as their name


LAID = re.compile(r"\b(?:wounded|injured|dying|unconscious|sick|dead|slain|drunken?)\b", re.I)
CAUGHT = r"\bin\s+(?:chains|shackles|irons|fetters|a cage|the cage)\b|\b(?:captured|captive|chained|shackled|imprisoned|prisoner|convict|hostage)s?\b"


ITS_THINGS = re.compile(rf",?\s+and\s+(?:an?|the|some|{NUMBER.pattern})\s+(?![^,.;]*\b(?:with|who)\b)[^,.;]*$", re.I)  # "a cellar crawling with spiders, and a chest": it is the cellar that has one


NOWHERE = -2  # they are only told of
ANOTHER = r"\b(?:whose|tells?|telling|speaks?|talks?|says?|warns?|asks?|looks? for|(?:of|for|about|with) (?:the|an?|his|her|their|its))\b"  # after these it is something else that is gone: "a captain tells of a ship that never came back"


TO_BRING = re.compile(r"\bto\s+(?:bring|take|give|deliver|hand|carry|send|show|tell)\s+(?:[\w'’-]+\s+){0,4}?(?:to\s+)?$", re.I)
AT_HIS_FEET = re.compile(r"\s+at\s+(?:his|her)\s+(?:feet|side)\b", re.I)
THERE_AT_HIS_FEET = re.compile(r"(?:dog|hound|mastiff|pupp|wol[fv]|cat|kitten|bear|lion|tiger|panther|lamb|falcon|raven|servant|child)(?:s|y|ies|es|ren)?|(?:sit|lie|sleep|kneel|stand|rest|play|crouch|wait|doze|snore|curl)(?:e?s|ing)?|lying|dozing|up", re.I)  # what stands before "at his feet" when somebody is there, and not "a sword at his side"
INSTRUMENT = re.compile(r"\b(?:organs?|(?:grand\s+)?pianos?|harpsichords?|spinets?|clavichords?|harps?|lutes?|lyres?|drums?|fiddles?|violins?|flutes?|pipes?|horns?|bagpipes?|bells?)\b", re.I)
BEFORE_WHOM = re.compile(r"(?:\b(?:stands?|waits?|kneels?|sits?)\s+|(?<=[\w'’-]\s))(?:in front of|before|behind|beside|next to)\s+(?P<who>(?:the|an?)\s+[\w'’-]+(?:\s+[\w'’-]+)?)\s+(?P<there>(?:under|underneath|beneath|at|by|near)\s+(?:the|an?)\s+[^,.;:\n]+)$", re.I | re.M)


class Figure(NamedTuple):
    """Somebody in the wish"""
    start: int
    end: int
    what: str      # "smugglers"
    many: int
    line: str      # what make_person gets, "" for nobody new: they are counted among others
    title: str = ""
    place: int = -1  # where in the wish it is said where they are, if that is somewhere else


ROOMS = re.compile(r"(?:kitchen|hall|room|chamber|library|cellar|corner|middle|cell|tower|garden|yard|store|dungeon|chapel|attic|tent)s?$", re.I)


def sentence(wish, at):
    ends = dialogs.sentence_ends(wish)
    return max((end for start, end in ends if start < at and end <= at), default=0), min((start for start, end in ends if start >= at and (end > start or start > at)), default=len(wish))


def single(what):
    """"three old fishermen" -> "fisherman" """
    return furniture.one_of(what.lower().split()[-1])


def spelled(many):
    return next((word for word in ("one two three four five six seven eight nine ten eleven twelve".split()) if naming.MORE.get(word, 1 if word == "one" else 0) == many), str(many))


def trimmed(text):
    """Without the joints that are left at both ends"""
    text = re.sub(r"(?::|,)\s*(?:he|she|it|they)$|\s*,\s*(?:on|in|at|under|behind|beside|before)$", "", re.sub(r"\s+", " ", text).strip(" ,;:"), flags=re.I)  # "the wolf that takes a lamb every night: he asks you ..."
    while (short := re.sub(r"^(?:and|but|while|then)\s+|,?\s+and\s+(?:his|her|their|its)$|,\s+for\s+(?:\w+\s+)?players?\b.*$|,\s+the only one who\b.*$|[\s,]*\b(?:and|but|while|with|who|that|which|is|are|to|for|then|gives?|who gives?|among them)$|(?:\s*,|\s+and)\s+(?:and\s+)?(?:at the end|in the middle)$", "", text, flags=re.I).strip(" ,;:")) != text:
        text = short
    return text


def cut(wish, start, end, gone):
    """A piece of the wish without what stands in these places"""
    out = [" " if any(a <= start + n < b for a, b in gone) else letter for n, letter in enumerate(wish[start:end])]
    return "".join(out)


TAIL = re.compile(rf",?\s+and\s+(?:at last|finally|then)$|,\s+and\s+(?!(?:(?:an?|the|his|her|their|two|three)\s+[^,]*\b(?:in|with|who)\b)|{DOES}\b|with\b|in\b)[a-z]+\s+(?:of|leads?)\s+[^,.;]*$|,\s+and\s+(?!(?:{DOES}|with|in|who)\b)(?:[a-z-]+\s+){{1,5}}?(?:stands?|lies?|hangs?|burns?|grows?)\b[^,.;]*$|,\s+an?\s+(?:[\w-]+\s+){{1,2}}that\b[^,.;]*$", re.I)  # "a cow in a pen, and sacks of grain": the sacks aren't hers


IN_THEM = re.compile(rf"(?P<many>{demands.NUMBER.pattern})\s+of\s+(?:them|these|those)\s+(?P<does>lies?|sits?|sleeps?|stands?)\s+(?P<who>[^,.;]+)", re.I)
ARMS = r"(?:(?:cross|long|short)?bows?|(?:short|long|great)?swords?|(?:battle|hand|great)?axes?|spears?|clubs?|daggers?|knife|knives|maces?|(?:war)?hammers?|halberds?|scythes?|pikes?|tridents?|scimitars?|rapiers?|flails?|whips?|sickles?|staffs?|staves|shields?|torch(?:es)?|pitchforks?)"


A_MARKET = re.compile(r"\b(?:markets?|bazaars?)\b(?!\s+(?:towns?|villages?|days?|halls?))", re.I)
THEIR_GOODS = re.compile(r"\bsell(?P<s>s?)\s+(?:(?!(?:at|from|behind|in|on|to|beside|near|by|under|and|while|who)\b)[\w'’-]+\s*)+(?=[\s,.]*(?:\band)?\s*$)", re.I)


def at_their_goods(line, wish):
    """Who sells something on a market stands at the tables with the goods, which new_area has put there. They stood somewhere in the cave"""
    if not A_MARKET.search(wish) or re.search(r"\b(?:stalls?|booths?|counters?|tables?|carts?|shops?|blankets?|rugs?)\b", wish, re.I):
        return line
    return THEIR_GOODS.sub(lambda hit: f"stand{hit['s']} behind the tables", line)


def plainer(line):
    if (home := FROM.search(line)) and '"' not in line:  # where somebody is from shows in the skin, and they speak of it
        skin = {"desert": " with tan skin", "jungle": " with dark skin", "south": " with tan skin", "north": " with fair skin"}.get(home["where"].split()[-1].lower(), "")
        line = f"{line[:home.start()]}{skin}{line[home.end():]}, says 'It is a long way back to the {home['where'].lower()}, and I miss it already.'"
    line = BEHIND.sub(r"\g<who> stand behind the ", TAIL.sub("", line))
    for said, better in PLAINER:
        line = re.sub(said, lambda hit: re.sub(r"\\g<(\w+)>", lambda one: hit[one[1]] or "", better), line, flags=re.I)
    for said in DROPPED:
        line = re.sub(said, "", line, flags=re.I)
    line = re.sub(r"\b(at|beside|near|behind|before|guards?)\s+an?\s+", r"\1 the ", line)
    line = re.sub(rf"(\b(?:in|at)\s+the\s+[\w-]+)\s+with(?!\s+(?:(?:an?|the)\s+)?(?:[\w-]+\s+)?{ARMS}\b)(?:\s+(?:an?|the))?\s+[\w-]+(?:\s+and\s+[\w-]+)?$", r"\1", line)  # "in the hut with a stove", but "at the fire with a crossbow"
    line = re.sub(r"\bguard(s?)\s+the\s+(?:way|path|road|passage|entrance|exit)s?(?:\s+(?:to|out|in|into)\b.*)?$", r"guard\1 the exit", line, flags=re.I)
    line = re.sub(r"\bguard(s?)\s+the\s+(?=(?:trader|king|queen|lord|lady|man|woman|prisoner|merchant|husband)\b)", r"stand\1 beside the ", line, flags=re.I)
    if re.match(r"(?:[A-Z][\w' ]*:\s*)?(?:an?|the|one)\s", line, re.I):  # one of three who "stand beside him"
        line = re.sub(r"(?<!^a )(?<!^A )(?<!^the )\b(stand|sit|wander|walk|sleep|lie|wait|guard(?=\s+(?:the|an?|it|him|her|his|them|their|both|each|every)\b)|patrol|kneel|work|rest)(?=\s|$)(?!\s+on the wall)", lambda hit: hit[1] if re.match(r"the\s", line, re.I) and re.search(r"(?:(?<!s)s|men|children|people)\s$", line[:hit.start()]) else hit[1] + "s", line, count=1)  # "the soldiers sleep"
    line = re.sub(r"(\b(?:in|at|into)\s+the\s+[\w-]+)\s+(?:beside|next to|near|behind|above|below)\s+the\s+[\w-]+", r"\1", line)  # "in the kitchen beside the hall" says where the kitchen is
    line = re.sub(r"(\b(?:beside|behind|at)\s+the\s+[\w-]+)\s+(?:in front of|before|behind|near|beside|next to)\s+(?:the|an?)\s+[\w-]+", r"\1", line)  # one place is enough: "beside the cauldron in front of the hut"
    line = re.sub(r"\bsit(s?)\s+at\s+desks?\b", r"sit\1 at the desks", line)
    line = re.sub(r"\b(sits?|stands?|lies?|works?|kneels?|sleeps?)\s+(at|in|on|beside|near|behind|before)\s+an?\s+(?!(?:[\w-]+\s+)?(?:row|line|queue|circle|ring|group|crowd|huddle|bunch)\b)", r"\1 \2 the ", line, flags=re.I)
    return trimmed(re.sub(r"\s+(?:live|dwell)s?$", "", trimmed(line), flags=re.I))  # "where a smith and a baker live" says nothing of what they do


NO_NAME = r"(?:He|She|It|This|That|These|Those|There|Here|The|They|We|You|One|Who|What|His|Her|Their|My|Our|Your|Its|An?|Another|Each|Every|Everybody|Somebody|Nobody|Inside|Outside|Then|Now|Behind|Beside|Under|Upstairs|Downstairs)"
IS_A = re.compile(rf"(?:^|[,;:]|\b(?:and|but|while|where|because|for))\s*(?:(?:his|her|their|my|our|the|His|Her|Their|My|Our|The)\s+[a-z]+\s+)?"
                  rf"(?P<name>(?:(?:Old|Young|Little|Big|Fat|Mad|Blind)\s+)?(?!{NO_NAME}\b)[A-Z][\w'’-]*[a-zà-ÿ](?:\s+(?:the\s+)?[A-Z][\w'’-]+)?)\s+(?:is|was)\s+$")


THEIRS = re.compile(rf"(?:his|her|their|my|our)\s+(?:[a-z-]+\s+){{1,3}}(?P<name>(?!{NO_NAME}\b)[A-Z][\w'’-]*[a-zà-ÿ])(?![\w'’-])", re.A)


FIRST_WORD = r"(?:An?|The|His|Her|Their|My|Our|Its|Some|Several|Many|Both|Another|One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|Eleven|Twelve)\b"
CALLED = re.compile(rf"\s+(?P<name>(?!{NO_NAME}\b)[A-Z](?:[\w-]|['’](?!s\b))*[a-zà-ÿ](?:\s+(?:(?:the|of|von|van|de)\s+)?(?!{NO_NAME}\b)[A-Z](?:[\w-]|['’](?!s\b))*[a-zà-ÿ])*)(?![\w'’-])")
GHOSTS = re.compile(r"(?P<dead>ghosts?|spirits?|spect(?:er|re)s?|skeletons?|zombies?)\s+of\s+(?:(?:former|dead|old|long dead|fallen)\s+)?$", re.I)


GHOST_OF = re.compile(rf"(?:(?:an?|the|his|her|their|two|some|several)\s+)?{GHOSTS.pattern[:-1]}(?:{demands.FIRST}\s+)?", re.I)

# "Marta, a stout innkeeper with red hair, serves behind the bar", but not "Outside, a guard sleeps" and "Candles, a guard and a dog"
WHO_IS = re.compile(rf"(?:^|[.!?;:,]\s|[.!?][\"'”’]\s|\b(?:and|but|while|where|because)\s)\s*(?P<name>(?:(?:Old|Young|Little|Big|Fat|Mad|Blind)\s+)?(?!(?:{NO_NAME}|[A-Z]\w*ly|Nearby|Below|Above|Tonight|Today|Everywhere|Somewhere|Elsewhere|Meanwhile|Later|First|Next"
                    r"|Finally|Please|Yes|Also|Maybe|Perhaps|Besides|Further|Farther|Rain|Snow|Fog|Night|Day|Music|Yard|North|South|East|West|If|When|At|In|On|By|With|For|From|To|And|But|Or)\b)[A-ZÀ-Þ][\w'’-]*[a-zà-ÿ](?:\s+(?:the\s+)?[A-ZÀ-Þ][\w'’-]+)?)\s*,\s+$")


def before_them(wish, start, end):
    """The match of a name that stands before what somebody is: "Marta, " or "Marta is " before "a stout innkeeper", or None"""
    if not re.match(r"an?\s", wish[start:end], re.I):
        return None
    said = wish[sentence(wish, start)[0]:start]
    if (hit := WHO_IS.search(said)) and (furniture.spans(hit["name"].lower()) or re.match(rf"\s*(?:,\s*)?(?:and|or)\s|\s*,\s*{demands.FIRST}\s", wish[end:], re.I) and hit["name"].endswith("s")):
        return None
    return hit or IS_A.search(said)


def introduced(wish, folk):
    """The same people, each only once: "the old smith Borin" are his words, too, and "the ghosts of five actors" are five and not six"""
    out = []
    for start, end, what in folk:
        if hit := CALLED.match(wish, end):
            end = hit.end()
        if out and (hit := GHOSTS.search(wish[out[-1][0]:start])) and out[-1][0] + hit.end() == start and out[-1][1] == out[-1][0] + hit.end("dead"):
            start = out.pop()[0]
        out.append((start, end, what))
    return out


def name_of(wish, start, end, what):
    """"Borin" of "the old smith Borin" """
    at = wish.rfind(what, start, end) + len(what)
    return hit["name"] if (hit := CALLED.match(wish, at)) and hit.end() == end else ""


WHOSE = r"(?:(?:the|an?|his|her|their|my|our)\s+)?(?:[\w-]+\s+)?[\w-]+(?:['’]s|s['’])\s+"  # "the bride's fat uncle"
ANYBODY = r"(?:m[ae]n|wom[ae]n|person|fellow|figure|creature)$"  # of these nobody asks for one more: "a dwarven brewer, a stout man with a red beard"
BEING = r"(?:m[ae]n|wom[ae]n|boys?|girls?|el(?:f|ves)|dwar(?:f|ves)|gnomes?|halflings?|half-?\s?(?:orc|elf)|human|person|fellow|figure|creature)$"


def theirs(wish, start, end):
    """"her son Pim", if it is these words. As soon as there is a Pim in the module the name belongs to them already"""
    return (hit := THEIRS.match(wish, start)) and (hit.start("name") == end + 1 or hit.end() == end) and hit


def named(wish, spots):
    """{which of them: their name} for whoever a sentence tells of so: "Pim is a frightened boy who hides in the cellar", and else for "her son Pim" """
    out = {n: hit["name"] for n, (start, end, _) in enumerate(spots) if (hit := before_them(wish, start, end))}
    out |= {n: hit["name"] for n, (start, end, _) in enumerate(spots) if (hit := theirs(wish, start, end)) and hit["name"] not in out.values()}
    return out | {n: name for n, one in enumerate(spots) if n not in out and re.match(rf"(?:an?|the|his|her|their|my|our)\s|{WHOSE}|[A-Z][a-z]+\s+[a-z]", wish[one[0]:one[1]], re.I) and (name := name_of(wish, *one)) and name not in out.values()}


BESIDES = re.compile(rf"(?:\s*,\s*(?:and\s+)?|\s+and\s+)(?:an?|some|several|{NUMBER.pattern})\s+(?P<item>(?:(?!(?:and|or|who|that|with)\b)[\w'’-]+\s+){{0,3}}?(?!(?:and|or|who|that|with)\b)[\w'’-]+)(?=\s*(?:[,.;:!?\n]|$)|\s+(?:and|with|in|on|at|beside|near|stands?|is|are)\b)", re.I)


def alone(text, said, things=()):
    """ "Three ghouls and a chest": the chest stands there, too, and is nothing of theirs"""
    item = BESIDES.match(text, len(said)) if text.startswith(said) else None
    known = item and (any(end == len(item["item"]) for _, end, _ in furniture.spans(item["item"].lower())) or any(f" {words.lower()}".endswith(f" {item['item'].lower()}") for words in things))
    if not known and text.startswith(said) and (item := next((hit for hit in ALSO_THERE.finditer(text, len(said)) if any(text[hit.end():].lower().startswith(words.lower()) for words in things)), None)) and not re.search(rf"\b(?!wears?\b){DOES}\b", text[len(said):item.start()], re.I):  # "a king who wears a crown, a throne on a dais"
        return text[:item.start()]  # "two watchtowers with archers on them, a big fire": nobody does anything in it, so it is a list
    if not known and text.startswith(said) and (last := next((hit for words in things if (hit := re.search(rf"\s+and\s+{re.escape(words)}[\s,]*$", text, re.I))), None)) and re.fullmatch(rf"\s+(?:on|in|at|under|near|by|beside|behind|before)\s+(?:the|an?)\s+(?:(?!(?:with|who|that|and)\b)[\w'-]+\s*)+", text[len(said):last.start()], re.I):
        return text[:last.start()]  # "a cat on the counter and a crystal ball": the ball is the next one in the list
    return said if known else text


A_ROOM = r"(?P<room>(?:(?!(?:with|and|of|for|where)\b)[\w'-]+\s+){0,1}?(?:chamber|room|hall|cell|cave|cavern|vault|armou?ry|treasury|library|kitchen|cellar|alcove|niche|passage|corridor))"
THEIR_ROOM = re.compile(rf"^\s*(?:and\s+)?(?:(?:on|to|behind|next to|beyond|at)\b[^.,;:]*?\b(?:is|lies|opens)\s+an?\s+(?:[\w-]+\s+)??{A_ROOM}\b[^.;:]*?(?:\bwith\s+|,\s*|\band\s+|\b(?:guarded|watched|protected)\s+by\s+)|(?:the|its)\s+{A_ROOM.replace('?P<room>', '?P<its>')}\s+is\s+(?:guarded|watched|protected)\s+by\s+)$", re.I)  # "On the left is a chamber with nets, guarded by two lizardmen"
IN_A_ROOM = re.compile(rf"^\s*(?:and\s+)?(?:in|inside)\s+an?\s+{A_ROOM}\s*,?\s*$", re.I)  # "In a side chamber two ghouls eat"
ON_THEM = re.compile(r"\s+(?:up\s+)?(?P<how>on|in|inside)\s+(?:them|it|top)\b", re.I)
AS_LARGE = r"(?:\s+(?:about\s+)?\d[\d.]*\s*(?:m|meters?|metres?|feet|ft|steps|paces)\s+(?:high|tall|long|wide|deep|across|broad))?"  # "a tower 30 m high with a wizard in it"
INSIDE_OF = rf"{roomsense.NOUN}|huts?|cottages?|houses?|farmhouses?|cabins?|shacks?|mills?|towers?|lighthouses?|castles?|palaces?|manors?|tents?|cages?"  # nobody is on these, and everybody can be in them
IN_GROUPS = re.compile(rf"\s+in\s+(?:{NUMBER.pattern})\s+(?:groups|bands|packs|teams)\b(?=\s*[:,])", re.I)  # "Ten orcs in three groups: four sleep .."
ON_WHICH = re.compile(rf"\b(?:the|an?|his|her|their|its)\s+(?P<what>[a-z-]+)\s*,?\s+(?P<how>on|in|at|under|behind|beside|before)\s+(?:which|whom|it)$", re.I)
ALSO_THERE = re.compile(rf",\s+(?:and\s+)?(?=(?:an?|the|{NUMBER.pattern})\s)", re.I)
OF_THE_NEXT = re.compile(rf"\b(?:(?:his|her|their)|(?:an?|the)\s+(?:[\w-]+\s+)?{demands.A_BAND_OF}\s+of)\s+$", re.I)
BAND_BESIDE = re.compile(rf"(?:,|\band)\s+an?\s+(?:[\w-]+\s+)?{demands.A_BAND_OF}\s+of\s+$", re.I)  # "thirty guests and a band of three musicians": the guests have nothing to do with them
ONE_DOES = re.compile(r"\s+(?!(?:less|unless|across|always|sometimes|besides|as|has|upstairs|downstairs|towards|inwards)\b)[a-z]+[^s\W]s\b(?!\s+(?:who|that|of)\b)")  # "milks a cow and a maid sweeps", "a goblin sells rings and a troll waits": the cow sweeps nothing, and the goblin doesn't wait
SOUGHT = re.compile(r"\b(?:find|finds|rescue|save|free|seek|bring back|miss(?:es)?|look(?:s|ing)? for|search(?:es|ing)? for)\s+$", re.I)


def in_between(wish, start, at, there_too):
    """"a cook, a cellar with" before rats -> "cellar": what comes after somebody in a list, a room or a thing, and has the next ones with it. "" if there is none"""
    there = [hit for hit in ALSO_THERE.finditer(wish, start, at) for words in there_too if wish[hit.end():at].lower().startswith(words.lower()) and re.fullmatch(r"\s+with\s+", wish[hit.end() + len(words):at], re.I)]
    return re.sub(rf"^(?:an?|the|{NUMBER.pattern})\s+", "", next(words for words in there_too if wish[there[-1].end():at].lower().startswith(words.lower())), flags=re.I).lower() if there else ""


def figures(wish, folk, talks=(), things=(), played=(), rooms=()):
    """[Figure] for [(start, end, noun)]. talks: [(start, end)] of what they say, for that is no part of how they look. played: [(start, words)] of instruments that somebody else heard, whose words are gone from the wish.
    rooms: the words for each, and for a boat. In a list they stand beside somebody as a thing does"""
    things = [*things, *rooms]
    painted = furniture.on_pictures(wish)  # "a portrait of the king and his queen": neither is there
    out, spots, last, crowd = [], [one for one in folk if not any(a <= one[0] < b for a, b in painted)], {}, {}
    kind = lambda n: bool(OBJECT.search(before := wish[sentence(wish, spots[n][0])[0]:spots[n][0]]) or AMONG.search(before) or HANDLED.search(before)) and bool(re.search(r"\w", before)) and any(sentence(wish, spots[n][0])[0] <= one[0] < spots[n][0] for one in spots[:n])
    gets = [any(start <= one[0] and one[1] <= end for start, end in whereto.those_who_get(wish)) for one in spots]  # "a mother shows her son the stars": the stars are what she does, and nothing of his
    objects = [kind(n) or gets[n] or any(a < spots[n][0] < b for a, b in talks) for n in range(len(spots))]  # and who is in a quest: "Whoever brings the priest the candle gets a potion"
    objects = [it and not BAND_BESIDE.search(wish[:one[0]]) for it, one in zip(objects, spots)]
    skip, names = set(), named(wish, spots)
    front = [wish.rindex(hit["name"], 0, one[0]) if (hit := before_them(wish, *one[:2])) else one[0] for one in spots]  # "a cook sleeps, and Tom, a farmer, sits": the cook ends before Tom
    front = [min(at, begin + hit.start("place")) if (hit := TURNED.search(wish[(begin := sentence(wish, one[0])[0]):one[0]])) else at for at, one in zip(front, spots)]  # "a barmaid stands there, and at the table sit four sailors": she ends before the table
    front = [min(at, begin + hit.start("place")) if (hit := ASIDE.search(wish[(begin := sentence(wish, one[0])[0]):one[0]])) else at for at, one in zip(front, spots)]  # "a knight stands there, and to the right a priest kneels"
    front = [min(at, begin + hit.start("place")) if (hit := PLACED_FIRST.search(wish[(begin := sentence(wish, one[0])[0]):one[0]])) else at for at, one in zip(front, spots)]  # "a baker sells bread at a stall, and by the well an old man sleeps": the well isn't his
    front = [min(at, hit.start()) if (hit := OF_THE_NEXT.search(wish[:one[0]])) else at for at, one in zip(front, spots)]  # "a miller, his two daughters", "thirty guests and a band of three musicians"
    for n, (start, end, what) in enumerate(spots):
        if n in skip:
            continue
        begin, stop = sentence(wish, start)
        stop = demands.its_end(wish, end, stop)
        said, many = wish[start:end], number(wish[start:end], what.lower())
        many = demands.MANY if many == 2 and demands.FULL_OF.search(wish[:start]) and not NUMBER.search(said) else many
        many = 6 if many == 2 and not NUMBER.search(said) and not re.search(rf"\b(?:{NUMBER.pattern}|his|her|their)\s+(?:[\w-]+\s+)?$", wish[:start], re.I) and IN_ROWS.fullmatch(what.split()[-1]) and THERE_TO_SEE.match(wish, end) else many
        if n not in names and (hit := theirs(wish, start, end)) and hit["name"] in names.values():  # "her son Pim", of whom a sentence of his own tells more
            continue
        again = re.match(r"(?:the|his|her|their)\s", said, re.I) and next((one for one in reversed(out) if single(what) in map(furniture.one_of, one.what.lower().split()) and (single(what) == furniture.one_of(one.what.lower().split()[-1]) or not re.fullmatch(people.HANDLES, one.what.split()[-1], re.I))), None)  # the goats of a goat herder are not himself
        if again and (name := name_of(wish, start, end, what)):  # "an ancient red dragon .. The dragon Smolder sleeps": now it has a name, and of "trolls" one has
            if again.many == 1 and not again.title and again.line:
                out[out.index(again)] = again = again._replace(title=name, line=f"{name}: {again.line.partition(': ')[2] or again.line}")
            elif again.many > 1:
                again = None
        if again:
            one = again
            if one.title == "" and one.many > 1 and (does := re.match(rf"\s+(?:{DOES}|speaks?)\b[^,.;]*", wish[end:stop], re.I)):  # "the fire teacher speaks to six pupils": one of the four
                which = [word for word in re.findall(r"[a-z]+", said.lower()) if word not in ("the", "his", "her", "their") and furniture.one_of(word) != single(what)]  # "the pupils" are all of them, and no kind of pupil
                lines = one.line.split("\n")
                if which and (k := next((k for k, line in enumerate(lines) if all(word in line.lower() for word in which)), None)) is not None:
                    act = does[0]
                    for a, b, noun in [spots[j] for j in range(n + 1, len(spots)) if spots[j][0] < end + does.end()]:
                        act = re.sub(rf"{re.escape(wish[a:b])}.*$", f"the {noun}", act)
                    lead = re.search(r"\bin\s+the\s+[\w-]+\s*$", wish[begin:start], re.I)
                    lines[k] = plainer(f"{lines[k]} {act.strip()} {lead[0].lower().strip() if lead else ''}")
                    one = again._replace(line="\n".join(lines))
                    out[out.index(again)] = one
            last["them" if one.many > 1 else "him"] = one
            continue
        follow = [k for k in range(n + 1, len(spots)) if spots[k][0] < stop]
        title = names.get(n, "") if many == 1 else ""
        start2, what2 = start, what
        whose = bool(title) and not re.match(r"an?\s", said, re.I)  # "her son Pim"
        # "the headmistress, an old elf in a purple robe, stands ...", "her husband, a trader, never came": two words for one
        first = ""  # "an old lighthouse keeper" of "the old lighthouse keeper Osgar, a one-eyed man": both are said of him
        if follow and re.fullmatch(r"(?:\s+of\s+(?:the|an?)\s+[\w-]+)?\s*,\s*", wish[end:spots[follow[0]][0]]) and (title or re.match(rf"(?:the|his|her|their)\s|{WHOSE}", said, re.I) or re.search(ANYBODY, spots[follow[0]][2], re.I) and not re.search(BEING, what, re.I) or re.fullmatch(r"[A-Z][a-zà-ÿ]+", said)) \
                and re.match(r"an?\s", wish[spots[follow[0]][0]:], re.I) and many == 1 and (re.search(BEING, spots[follow[0]][2], re.I) or "," in wish[spots[follow[0]][1]:stop]):
            bare = re.sub(rf"^(?:{WHOSE}|(?:the|his|her|their|my|our|an?)\s+)", "", said, flags=re.I)
            first, title = (f"a{'n' * (bare[:1].lower() in 'aeiou')} {re.sub(rf'[ ]+{re.escape(title)}$', '', bare)}", title) if title else (f"a{'n' * (bare[:1].lower() in 'aeiou')} {bare}" if re.match(r"(?:dwarven|elven|gnomish|orcish|halfling|half-)", bare, re.I) else "", bare)
            skip.add(follow[0])
            start_of, (start2, end2, what2) = start, spots[follow[0]]
            follow = follow[1:]
        same = many > 1 and follow and re.fullmatch(r"\s*,\s*", wish[end:spots[follow[0]][0]]) and not re.match(rf"{demands.FIRST}\b", wish[spots[follow[0]][0]:], re.I) \
            and (rest := re.match(rf"[^,.;]*,\s+(?!(?:and|or|{demands.FIRST})\b)(?=[a-z])", wish[spots[follow[0]][1]:stop], re.I)) and not any(one[0] == spots[follow[0]][1] + rest.end() for one in spots) and spots[follow[0]]
        if same:  # "three drowned sailors, zombies in rags, attack everybody" are three
            skip.add(follow[0])
            follow = follow[1:]
        subjects = [front[k] for k in follow if not objects[k]]
        till = min([*subjects, stop])
        if objects[n]:  # only what is said of themselves: up to the next verb of the other one
            whole = wish[end:min([spots[k][0] for k in follow] + [stop])]
            own = re.match(r"(?:\s+(?:from|of)\s+(?:the\s+)?[\w-]+)?(?:\s+who\s+[^,.;]+|\s*(?:,\s*)?(?:in(?!\s+front\b)|with|wearing|holding|who|that)\s+(?:(?!\b(?:at|sits?|stands?|in front)\b|:\s)[^,.;])+)?", whole if start not in crowd else re.split(r"\s+(?:behind|beside|near)\b", whole)[0], re.I)
            own = own if own[0] or not re.match(r"\s+(?:in|with)\b", whole) else re.match("", whole)
            text = said + (own[0] if own else "")
            if (group := next((one for one in reversed(out) if "chamber" in one.line and one.start >= begin), None)) and re.search(r"\bthe last\b[^,.;]*$", wish[begin:start], re.I):  # "the last with a shaman"
                text += f" who stands {group.line.split('stand ')[-1]}"
            room = re.match(r"\s*(?:in|inside)\s+(?:the|an?)\s+((?:[\w-]+\s+)?[\w-]+?)\s*,?\s+(?:the|an?|his|her|one|two|three|four)\s", wish[begin:start], re.I)
            text += f" in the {room[1]}" if room and ROOMS.search(room[1]) and re.search(r"\bwho\s+\w+\s+(?:at|on|beside)\s+[\w-]+(?:\s+[\w-]+)?\s*$", text, re.I) else ""  # "In the classroom she speaks to six pupils who sit at desks"
            at_feet = AT_HIS_FEET.match(wish, end)
            text = f"{text} at her feet" if at_feet else text
            text = text if at_feet or re.search(r"\s(?:at|in|on|beside|near)\s+(?:the|an?)\s|\bwho\b", text[len(said):]) else f"{text} {here(wish, begin, start)}"
        else:
            text, k = wish[start:till] if not title else wish[start2:till], n
            while k + 1 < len(spots) and spots[k + 1][0] < stop and re.fullmatch(r"\s*(?:,|and|,\s*and)\s*", wish[spots[k][1]:spots[k + 1][0]], re.I) and not title and not TURNED.search(wish[begin:start]) \
                    and not (many > 1 and re.match(r"\s+(?:who|that)\s+[a-z]+[^s\W]s\b", wish[spots[k + 1][1]:], re.I)) \
                    and not (ONE_DOES.match(wish, spots[k + 1][1]) and (re.search(r"[^\s,.;:!?]", wish[sentence(wish, start)[0]:start]) or re.search(r"\s{4}", wish[spots[k][1]:spots[k + 1][0]]))):  # "three wolves and a bigger one guard him": all of them do. But in "eight prisoners and a captain who carries the key" only he has it
                k += 1
            listed = k > n and "," == wish[spots[k - 1][1]:spots[k][0]].strip() and not re.match(rf"[^,.;]*\b{DOES}\b", wish[spots[k][1]:stop], re.I)  # "a wizard, a cat on the counter and a ball": only the cat is there
            if k > n and not listed:
                more = [front[j] for j in range(k + 1, len(spots)) if spots[j][0] < stop and not objects[j]]
                both = re.sub(rf"^\s+(?:in(?!\s+front\b)|with|wearing|holding|carrying|armed with)\s+(?:(?!\b{DOES}\b)[^,.;])+", " ", wish[spots[k][1]:min([*more, stop])], flags=re.I)  # "two knights and a princess in a blue gown wait": the gown is hers
                text = said + both
            if follow and AMONG.search(wish[begin:spots[follow[0]][0]]) and not re.search(rf"\b{DOES}\b", wish[end:spots[follow[0]][0]], re.I) and (does := re.match(rf"[^,.;]*,\s*(?P<does>{DOES}\b[^,;.]*)", wish[spots[follow[0]][1]:stop], re.I)):
                text, crowd[spots[follow[0]][0]] = f"{trimmed(AMONG.sub('', wish[start:spots[follow[0]][0]]))} {does['does'].strip()}", does["does"].strip()  # "six knights, one of them a squire, stand in the yard"
            for a, b, noun in [spots[j] for j in follow if objects[j] and spots[j][0] < till and not AMONG.search(wish[begin:spots[j][0]])]:  # of the others only who they are
                own = re.match(rf"(?:\s+(?:in(?!\s+front\b)|with)\s+(?!(?:a|the)\s+map)(?:(?!\b(?:at|near|behind|beside|in front|{DOES})\b)[^,.;])+|\s+(?:who|that)\s+(?:(?!\b(?:at|near|in front)\b)[^,.;])+)?", wish[b:], re.I)[0].rstrip()
                if (among := re.search(r"\s+between\s+$", wish[start:a], re.I)) and (both := wish[start + among.start():b] + own) in text:  # "The judge sits between two guards": it is they who stand on both sides of him
                    text = text.replace(both, "", 1)
                    crowd.setdefault(a, f"stand beside {title or 'the ' + single(what)}")
                    continue
                if (pair := re.search(r"\s+with\s+$", wish[start:a], re.I)) and (both := wish[start + pair.start():b] + own) in text:  # "a mother with a child begs": the child is made by itself, and stands beside her
                    text = text.replace(both, "", 1)
                    room = in_between(wish, start, a, things)
                    if held := re.search(r"\b(cage|tent|hut|cell)\s+with\s+$", wish[start:a], re.I):  # "a hobgoblin guards a cage with a captured elf": the elf is in it
                        crowd.setdefault(a, f"{'rest' if held[1].lower() == 'cage' else 'stand'} in the {held[1].lower()}")
                        continue
                    crowd.setdefault(a, f"stand {'in' if ROOMS.search(room) else 'beside'} the {room}" if room else f"stand beside {title or 'the ' + single(what)}")
                    continue
                text = text.replace(wish[a:b] + own, f"the {noun}", 1) if not re.match(r"(?:her|his|their)\s", wish[a:b], re.I) or any(a == one[0] and it for one, it in zip(spots, gets)) else text.replace(wish[a:b] + own, "", 1)
            lead = re.search(rf"(?:^|[,;:]|\band\b)\s*(?:{furniture.NEXT_TO}|at|in|inside|on|near|by(?=\s+the\s+(?!(?:way|time|hour|light|hand|name|order|thousands?|dozens?)\b))|beside|behind|under|around|before|{furniture.TO_A_SIDE})\s+the\s+([\w'-]+(?:\s+[\w'-]+)?)(?:{furniture.OF_ITS_ROOM})?\s*,?\s*$", wish[begin:start], re.I)  # "in the kitchen two servants"
            which = NEXT_ROOM.fullmatch(lead[1]) if lead else None  # "in the first cell sits a thief, in the second an old knight"
            if which and (room := room_meant(wish, start)):
                text = f"{trimmed(text)}{'' if re.search(rf'{chr(92)}b{DOES}{chr(92)}b', text, re.I) else ' stands' if many == 1 else ' stand'} in the {which[0]} {room}"
                lead = None
            inside = lead and ROOMS.search(lead[1]) and not re.match(r"\W*(?:and\s+)?(?:behind|beside|before|around|near|next to|in front of|under)\b", lead[0], re.I) and not re.match(r"(?:corner|middle|cent(?:er|re))\b", lead[1], re.I)
            text = f"{trimmed(text)} in the {lead[1]}" if inside else text
            its = re.split(rf"(?=,?\s+and\s+(?:an?|the|{NUMBER.pattern})\s)", trimmed(text)[len(said):], maxsplit=1, flags=re.I)[0]  # "... a woman prays, and a banner hangs at the wall": the wall isn't hers
            bare = re.sub(rf"^\s+(?:in|with|wearing)\s+(?:an?|his|her)\s+(?:(?!{DOES}\b)[\w-]+\s+){{1,4}}(?={DOES}\b)", " ", its, flags=re.I)  # "behind the stalls a thief in a gray hood waits": what they wear is no other place
            if lead and not inside and not AT_HIS_FEET.match(wish, end) and (at := re.search(rf"\b(?:{furniture.NEXT_TO}|on|at|under|near|by(?=\s+the\s+(?!(?:way|time|hour|light|hand|name|order|thousands?|dozens?)\b))|beside|behind|around|before|{furniture.TO_A_SIDE}|in(?=\s+the\s+(?:corner|middle|cent(?:er|re))\b))\s+the\s+(?!(?:first|second|third|next|last|same|other|morning|evening|night|day|afternoon|weekend|moment|end(?!\s+of\s+the))\b)[^,]+", lead[0], re.I)) and re.match(rf"(?:\s*,\s+(?:whose|who|that)\s[^,.;:]*,)?\s+{DOES}\b", bare, re.I) \
                    and not re.search(r"\s(?:in|on|at|under|near|beside|behind|around|before|by|to|into|over|along|through)\s", re.sub(r"\bpoints?\s+at\b", "", bare, flags=re.I), re.I):
                text = f"{trimmed(said + its)} {at[0].strip().lower()}{text[len(said + its):]}"  # "On the bridge two trolls wait"
        if many == 1 and not title and not objects[n] and text.startswith(said):  # "a fiddler and a drummer play": each of them plays
            text = said + re.sub(rf"^(\s+)((?!\w+s\b)(?={DOES}\b)[a-z]+)\b", lambda hit: f"{hit[1]}{hit[2]}{'es' if re.search('(?:ch|sh|x|o)$', hit[2]) else 's'}", text[len(said):])
        what_of = re.search(rf"\b(?P<what>[a-z-]+){AS_LARGE}\s+with\s+$", wish[begin:start], re.I)
        if what_of and (on := ON_THEM.match(wish, end)):  # "two watchtowers with archers on them": nobody gets up there
            rest = alone(said + wish[on.end():till], said, things)[len(said):] if on.end() < till and not re.match(r"\s+(?:stand|lie|hang|lean|is|are)(?:s|es)?\b", wish[on.end():till], re.I) else ""  # "A hut with a witch in it stands by the pond": the hut does
            where = f"in the {what_of['what'].lower()}" if on["how"].lower() != "on" and re.fullmatch(INSIDE_OF, what_of["what"], re.I) else f"beside the {furniture.one_of(what_of['what'].lower())}"
            text = f"{said}{rest} {where}" if where.startswith("in ") else f"{said} stand{'s' * (many == 1)} {where}{rest}"
        elif what_of and re.search(r"\bat its (?:far )?end\b", text, re.I):
            text = re.sub(r"\bat its (?=(?:far )?end\b)", "at the ", text, flags=re.I)
        if (there := THEIR_ROOM.search(wish[begin:start]) or begin > 0 and IN_A_ROOM.search(wish[begin:start])) and (there.re is IN_A_ROOM or re.search(r"\b(?:with|by)\s+$", there[0], re.I) or not re.search(rf"\b{DOES}\b", text[len(said):], re.I)) and not re.search(r"\s(?:in|inside|at the door of)\s+(?:the|an?)\s", text[len(said):], re.I):
            text = f"{trimmed(text)} in the {(there['room'] or there['its']).lower()}"
        text = IN_GROUPS.sub("", text)
        if same:
            dead = re.fullmatch(r"ghosts|spirits|skeletons|zombies", same[2], re.I)
            text = f"{said[:-len(what)]}{naming.singular(same[2].lower()) + ' ' if dead else ''}{what}{wish[same[1]:till]}"
        inside = next((b for a, b in talks if a < start < b), 0)
        if inside and (whose or not title) and re.match(r"\s+and\s+[a-z]+s\b", wish[inside:]):  # "Marta begs the player to find her son Pim and pays 100 gold": she pays, not he
            text = wish[start:inside]
        base = start if not title else start2
        gone = [(a - base, b - base) for a, b in talks if a >= base]
        if not objects[n]:
            text = ASKS.sub("", cut(text, 0, len(text), gone) if text.startswith(wish[base:base + 12]) and len(text) <= till - base else text)
            text = alone(text, said, things) if not title else text
            text = ITS_THINGS.sub("", text) if demands.FULL_OF.search(wish[:start]) else text
            text = re.sub(r"\s+:\s.*$", "", text, flags=re.S)  # "asks for help: his flour is gone" is what they say
            text = re.sub(r"\s*,?\s+(?:and|while)\s+(?:something|somebody|someone|a\s+voice)\s+(?:unseen\s+)?[a-z]+s\b.*$", "", text, flags=re.S | re.I)  # "counts nuggets, and something growls in the dark": one hears it, see listened.UNSEEN
            text = re.sub(r"\s*,?\s+and\s+it\s+[a-z]+s\b.*$", "", text, flags=re.S) if not objects[n] else text  # "Tobin is worried about the wolf, and it lurks in the wood": it is the wolf that does
            if ":" in wish[begin:start] and (does := re.search(r"\bwho\b", text)) and (item := re.search(rf",\s+(?:and\s+)?(?:an?|{NUMBER.pattern})\s", text[does.end():], re.I)):
                text = text[:does.end() + item.start()]  # "a hall: a table, six thieves who drink, a practice dummy, and hammocks" is a list of what is there, and the dummy isn't theirs
        if not title and re.search(r"\bat the (?:very )?end\s*(?:is|waits|sits|stands|lives)?\s*$", wish[begin:start], re.I) and many == 1 and "chamber" not in text:
            text = f"{trimmed(text)} who stands at the end of the last chamber"
        if (party := re.search(LEVEL_OF, wish, re.I)) and many == 1 and re.search(r"\b(?:chief(?:tain)?|boss|warlord|overlord|matriarch|patriarch)$", what, re.I) and not re.search(LEVEL_OF, text, re.I):
            text = f"{trimmed(text)}, level {2 + int(party[1])}"  # whoever leads them is the hardest fight
        if what.lower().split()[-1] == "one" or said.lower() == "another":  # "a bigger one", "another sleeps"
            if not (before := next((one for one in reversed(out)), None)):
                continue
            text = re.sub(r"\bone\b", single(before.what), text, count=1) if said.lower() != "another" else re.sub(r"^another\b", f"another {single(before.what)}", text, flags=re.I)
            what = single(before.what)
            if re.match(r"(?:an?|the)\s+(?:bigger|larger|stronger)\b", text, re.I):  # not only by its name: stronger than those it is with
                text = re.sub(r"\b(?:bigger|larger|stronger)\s+", "", trimmed(text), count=1, flags=re.I) + f", level {2 + int(party[1]) if (party := re.search(LEVEL_OF, wish, re.I)) else 5}"
        its = text[len(said):] if text.lower().startswith(said.lower()) else text  # "two guards" is no verb
        who_does = re.match(rf"\s+(?:who|that)\s+(?={DOES}\b)", its, re.I)  # "Behind the altar kneels a priest who prays" does both
        if (turned := TURNED.search(wish[begin:start])) and (who_does or not re.search(rf"\b{DOES}\b", its.partition(",")[0], re.I)):  # "In the corner sits an old man", "There sits Vivienne"
            which = ON_WHICH.search(wish, begin, begin + turned.end("place"))  # "before the altar, on which lies a sailor"
            deed = " ".join(filter(None, (re.sub(r"(?<=[^s])s$", "", turned["does"].lower()), f"{which['how']} the {which['what']}".lower() if which else "" if re.fullmatch(r"there|here|.*\b(?:it|them|which|whom)", turned["place"].strip(), re.I) else turned["place"].strip().lower())))
            deed += f" {room}" if re.search(rf"\bin the {ORDINAL}$", deed) and (room := room_meant(wish, start)) else ""
            head, *tail = [said, f" and {its[who_does.end():]}"] if who_does else re.split(r"(?=,)", text, maxsplit=1)
            text = f"{trimmed(head)} {re.sub(r'^([a-z]+)', lambda hit: hit[0] + 's' * (many == 1), deed)}{''.join(tail)}"
            for k in follow:  # "In the corner sit an old man and a witch"
                if objects[k] or re.search(rf"[.;:]|\b(?:{DOES}|who|while)\b", wish[end:spots[k][0]], re.I) or not re.search(r"(?:,|\band)\s*$", wish[end:spots[k][0]], re.I):
                    break
                crowd.setdefault(spots[k][0], deed)
        elif many == 1 and not objects[n] and start not in crowd and not re.search(rf"\b(?:{DOES}|performs)\b", text, re.I) and not re.match(r"\s*[a-z]{3,}[^s\W]s(?![\w'’-])(?!\s*,)", text.replace(wish[start:end], "", 1)) and (mate := next((spots[k] for k in follow if not objects[k]), None)) and re.search(r"\band\s+$", wish[end:front[spots.index(mate)]], re.I) \
                and (both := BOTH_DO.search(wish[mate[1]:stop])) and not re.search(r"\b(?:behind|beside|before|around|near|next to|in front of|with) (?:him|them|her(?!\s+(?!(?:with|and|at|in|on|under|near|while)\b)\w))\b", both["does"], re.I):  # who stands "behind him" is not he himself. "The bride Elena, a young woman in white, and the groom Tomas, a man in black, stand in front of a priest"
            deed = both["does"].strip()
            for a, b, noun in reversed([one for one in spots if mate[1] + both.start("does") <= one[0] < mate[1] + both.end("does")]):
                deed = deed.replace(wish[a:b], f"the {noun}", 1)
            crowd[start] = deed
        text = re.sub(r"\s*,?\s+for\s+\d+\s+(?:gold|gp|coins?)\b.*$", "", text, flags=re.I | re.S)  # what the player gets
        if start in crowd and not AT_HIS_FEET.search(text) and not re.search(rf"\b{DOES}\b", text.replace(wish[start:end], "", 1), re.I):  # "a guard" says who, and not what they do
            text = f"{trimmed(text)} {re.sub(r'^([a-z]+)', lambda hit: hit[0] + 's' * (many == 1), crowd[start])}"
        if many > 1 and not re.match(rf"{NUMBER.pattern}\b|(?:some|many|several|a few|all|both|the|his|her|their|an?)\b", text.strip(), re.I):  # "chickens": two at least
            text = f"{spelled(many)} {text.strip()}"
        them = next((one for one in IN_THEM.finditer(wish, 0, stop) if start in (one.start(), one.start("who"))), None)
        if them and (these := re.search(r"([\w-]+)\s*,?\s+(?:and\s+)?(in|on|at)\s+$", wish[:them.start()], re.I)):  # "ten beds, in six of them lie sick people who moan"
            text = f"{them['many']} {re.sub(r'[ ]+who[ ].*$', '', trimmed(them['who']))} {'sleep' if them['does'].lower().startswith(('lie', 'sleep')) else them['does'].lower().removesuffix('s')} {these[2]} the {these[1].lower()}"
        many, lines, ends = parts(wish, spots, n, many, text, stop, out)
        if among := re.search(r"\bamong (?:them|these|whom)\b", wish[end:stop], re.I):  # they do what all of them do
            does = re.search(rf"\b{DOES}\b[^,]*", lines[0] if lines else "", re.I)
            crowd |= {one[0]: re.sub(r"^(\w+?)s\b", r"\1", plainer(does[0])) for one in spots[n + 1:] if end + among.start() < one[0] < stop} if does else {}
        lines = in_groups(lines, wish[start:end], what) if many > 2 and demands.GROUPS.search(wish[start:end][:-len(what)]) else lines
        if title and re.match(rf"(?!{FIRST_WORD})[A-Z][a-z]+\s+[a-z]", said):  # "High priestess Nerissa": of her nobody says "the"
            lines = [re.sub(r"^([A-Z])(?=[a-z]+\s+[a-z])", lambda hit: f"a{'n' * (hit[1] in 'AEIOU')} {hit[1].lower()}", line, count=1) for line in lines]
        if title:  # it stands before the line already, and "Ulla: a potter Ulla" would say it twice
            lines = [re.sub(rf"\s+{re.escape(title)}(?![\w'’-])", "", line, count=1) for line in lines]
        if re.match(WHOSE, said, re.I) and lines and lines[0].startswith(said[:8]):  # "the bride's fat uncle" is no bride
            lines = [re.sub(rf"^{WHOSE}", "the " if many == 1 else "", line, flags=re.I) for line in lines]
        feet = AT_HIS_FEET.search(wish, end, stop)
        theirs_is_it = feet and any(end < one[0] < feet.start() for one in spots)  # "a knight stands there with a squire at his side": the squire is there, not the knight
        lines = [called(AT_HIS_FEET.sub("" if theirs_is_it else " beside him", line), last, out) for line in lines]
        if of_it := [hit[0].lower() for hit in INSTRUMENT.finditer(wish, begin, start)] + [hit[0].lower() for at, words in played if begin <= at < start for hit in INSTRUMENT.finditer(words)] if start > begin else []:  # "an organ, and a bard plays it"
            lines = [re.sub(r"\b(play(?:s|ing)?)\s+it\b", rf"\1 the {of_it[-1]}", line, flags=re.I) for line in lines]
        if "him" in last and TO_BRING.search(wish[begin:start]):  # "asks you to bring his daughter a ring": nobody has to bring anything to who stands beside him
            lines = [f"{line.removesuffix(beside)} stands at the entrance" if line.endswith(beside := f" stands beside {known_as(last['him'])}") else line for line in lines]
        if objects[n] and "him" in last and SOUGHT.search(wish[begin:start]):  # nobody has to look for a son who stands beside her
            lines = [line.removesuffix(f" stands beside {known_as(last['him'])}") for line in lines]
        if whose:
            lines = [re.sub(r"^(?:his|her|their|my|our)\s+", "a ", line, flags=re.I) for line in lines]
        if first:
            lines = [f"{first}, {lines[0]}"]
        if dead := GHOST_OF.match(said):  # "the ghosts of five actors"
            lines = [re.sub(rf"^{GHOST_OF.pattern}", f"{'a' if many == 1 else spelled(many)} {naming.singular(dead['dead'].lower())} ", line, flags=re.I) for line in lines]
        if title:
            woman = re.search(r"(?:ess|woman|wife|mother|lady|queen|girl|sister|daughter|widow)$", title, re.I)
            lines = [f"{title[:1].upper()}{title[1:]}: {re.sub(rf'^((?:an?|the)[ ](?:[a-z-]+[ ])*?)({re.escape(what2)})', lambda hit: hit[0] + (' woman' if woman and not re.search('wom[ae]n', hit[0]) else ''), lines[0], flags=re.I)}"]
        elif many == 1 and TRADE.search(what) and len(lines) == 1:  # "the harbor master" would be called Harbor
            title = " ".join(word[:1].upper() + word[1:] for word in re.sub(rf"^(?:(?:{demands.FIRST}|old|young|fat|captured|wounded|tall|little)\s+)+", "", said, flags=re.I).split())
            lines = [f"{title}: {lines[0]}"]
        if re.search(LEADS, wish[start:stop]) and (group := next((one for one in reversed(out) if one.many > 1), None)):
            name = f"{single(group.what).capitalize()} Leader"
            goes = " wanders and" if re.search(r"\b(?:cross|wander|walk|march|roam|patrol|stroll)(?:e?s|ing)?\b", group.line, re.I) else ""  # they are on their way, and so is who leads them
            lines, title = [f"{name}: " + re.sub(r"\s+leads?\b", f"{goes} leads", one, count=1) for one in lines], name
        if re.search(CAUGHT, f"{said} {wish[end:min([other[0] for other in spots[n + 1:]] + [stop])]}", re.I):  # nobody leaves a captive a dagger
            lines = [f"{trimmed(one)}, without weapons" for one in lines]
        if re.search(r"\b(?:camp ?fire|bonfire)\b", wish, re.I):  # there are no chairs around it, and nobody minds
            lines = [re.sub(r"\bsit(s?)\s+(?:around|at|by|beside|near)\s+(?:the|a|their)\s+((?:camp ?|bon)?fire)\b", r"sit\1 on the ground around the \2", one, flags=re.I) for one in lines]
        figure = Figure(start, end, what, many, "\n".join(filter(None, (plainer(at_their_goods(line, wish)) for line in lines))), title)
        figure = hurt(wish, figure, stop)
        if LAID.search(said) and figure.line and not re.search(rf"\b{DOES}\b", figure.line, re.I):  # whoever is wounded or dead doesn't stand around
            figure = figure._replace(line=f"{figure.line} {'sleeps' if many == 1 else 'sleep'} on the ground")
        out.append(figure)
        if many > 1 or "him" not in last or not feet or theirs_is_it:  # who sits at the feet of a king isn't the next "he"
            last["them" if many > 1 else "him"] = figure
    return counted(wish, with_theirs(wish, before_whom(some_are(wish, each_named(wish, out)))))


def with_place(line, where):
    """ "Grumm: the big troll, not hostile" -> "Grumm: the big troll near the bridge, not hostile" """
    who, tail = re.match(r"(.*?)((?:, (?:not hostile|without weapons))*)$", re.sub(r"\s+lives?(?:\s+among\s+[\w-]+)?$", "", line)).groups()
    return f"{who} {where}{tail}"


def on_their_side(wish, figures, sites):
    """A gorge or a river has two sides, and "on this side a camp: ... Aldo, his wife" says where these are. sites: [(start, end, words)] of the places that were named. Whoever has no place of their own
    gets the one that was named last before them -> the figures"""
    if len(sites) < 2 or not (openair.BEYOND.search(wish.lower()) or openair.HERE.search(wish.lower())):
        return figures
    done = []
    for one in figures:
        its = max((site for site in sites if site[0] <= one.start), default=None)
        noun = its and re.sub(r"\s+(?:of|over|with|in|on|at|by|near|across)\b.*$", "", its[2].strip(), flags=re.I).split()[-1].lower()
        lines = [line if not line or HAS_PLACE.search(line) or re.search(r"\b(?:behind|beside|before|next to|near|in front of) \S+", line) else with_place(line, f"near the {noun}") for line in one.line.split("\n")] if noun else []
        done.append(one._replace(line="\n".join(lines)) if lines else one)
    return done


MANY_DO = re.compile(r"\b(?P<does>sit|stand|kneel|wait|lie|sleep|rest|kneel|pray)\s+(?P<where>(?:on|at|in|around|before|by|near|along|beside|behind)\s+(?!front\b)[^,.;:\n]+)$", re.I | re.M)


HAS_PLACE = re.compile(r"\b(?:on|at|in front of|by|near|beside|behind|before|around|under|next to|against)\s+(?:the|an?|his|her|their)\s", re.I)


def with_theirs(wish, out):
    """"Eight guests sit on benches, among them a fat uncle, who snores": so he is on a bench as well, and not on the grass before the altar"""
    done = [*out]
    for n, many in enumerate(done):
        if many.many < 2 or not (hit := MANY_DO.search(many.line)):
            continue
        for k in range(n + 1, len(done)):
            between, one = wish[many.end:done[k].start], done[k]
            if re.search(r"[.!?\n]", between):
                break
            if AMONG.search(between) and one.line and "\n" not in one.line and not HAS_PLACE.search(one.line) and hit["where"].strip() not in one.line:
                lone = one.many == 1
                does = "" if re.search(rf"\b{DOES}\b", one.line, re.I) else f" {hit['does']}{'s' if lone else ''}"
                done[k] = one._replace(line=f"{one.line}{does} {hit['where'].strip()}")
    return done


def before_whom(out):
    """"They stand in front of a priest under an arch of roses": it is the priest who is under it, and they are before him"""
    done = [*out]
    for n, one in enumerate(done):
        if not (hit := BEFORE_WHOM.search(one.line)):
            continue
        whom = re.sub(r"^(?:the|an?)\s+", "", hit["who"], flags=re.I).lower()
        other = next((k for k, figure in enumerate(done) if k != n and figure.many == 1 and figure.line and whom in (single(figure.what), figure.what.lower(), figure.title.lower())), None)
        if other is None:
            continue
        done[n] = one._replace(line=BEFORE_WHOM.sub(lambda hit: hit[0][:hit.start("there") - hit.start()].rstrip(), one.line))
        if not re.search(rf"\b{DOES}\b", done[other].line.lower().partition(whom)[2], re.I):  # "the guard" guards nothing
            done[other] = done[other]._replace(line=f"{done[other].line} stands {hit['there'].strip()}")
    return done


def some_are(wish, out):
    """"Six sailors sit there. Two of them are dwarves", "one of them is an old woman": they are among those who were named before, and do what those do"""
    done = [*out]
    for n, one in enumerate(done):
        begin, _ = sentence(wish, one.start)
        hit = re.match(rf"(?:.*,)?\s*(?:and\s+)?(?P<many>{NUMBER.pattern}|one)\s+of\s+(?:them|these|those)\s+(?:is|are)\s+(?P<kind>.*)$", wish[begin:one.end], re.I | re.S)
        whole = next((k for k in range(n - 1, -1, -1) if done[k].many > 1 and done[k].line), None)
        if not hit or not one.line or whole is None or any(begin <= other.start < one.start and other is not done[whole] for other in done):
            continue
        all_, few = done[whole], number(hit["many"], "x") if hit["many"].lower() != "one" else 1
        lines = all_.line.split("\n")
        if few >= all_.many or len(lines) not in (1, all_.many):
            continue
        noun = single(all_.what)
        tail = re.sub(rf"^(?:[^:\n]*:\s*)?.*?\b{re.escape(noun)}[a-z]*\b", "", lines[-1], count=1, flags=re.I)
        if len(lines) == 1:
            lines = [re.sub(rf"^(?:{demands.FIRST})\s+", f"{'a' if all_.many - few == 1 else spelled(all_.many - few)} ", lines[0], flags=re.I)]
        else:
            lines = lines[:-few]
        kind = trimmed(re.sub(r"^(?:an?|the)\s+", "", hit["kind"], flags=re.I))
        does = tail if few > 1 or not re.search(rf"\b{DOES}\b", one.line, re.I) else ""
        own = one.line if few == 1 else f"{spelled(few)} {single(kind)} {all_.what} called {single(kind).title()} {noun.title()}"
        done[whole] = all_._replace(line="\n".join(lines), many=all_.many - few)
        done[n] = one._replace(line=f"{f'Old {noun}'.title() if few == 1 and re.search('old', kind, re.I) else noun.title()}: {own}{tail}" if few == 1 and does else f"{own}{tail}", many=few)
    return done


def each_named(wish, out):
    """"Two smiths work there: a dwarf with a red beard and an old woman": those two are the two smiths, and nobody comes besides"""
    done = [*out]
    for n, one in enumerate(done):
        those = done[n + 1:n + 1 + one.many]
        if not 2 <= one.many <= 8 or len(those) < one.many or not one.line or "\n" in one.line or any(other.many != 1 or not other.line or "\n" in other.line for other in those):
            continue
        said, last = sentence(wish, one.start), sentence(wish, those[-1].start)
        between = wish[one.end:those[0].start]
        colon = re.search(r":\s*$", between) and last == said
        names = all(re.match(r"[A-Z][a-zà-ÿ]+$", wish[other.start:other.end]) for other in those) and len(re.findall(r"[.;!?\n]", between)) == 1 and re.search(r"[.;!?\n:]\s*$", between)
        if not colon and not names:
            continue
        noun, does = single(one.what), re.search(rf"\b{DOES}\b.*$", one.line, re.I | re.S)
        for k, other in enumerate(those, n + 1):
            line = re.sub(r"^((?:[^:\n]*:\s*)?(?:an?|the)\s+(?:[\w-]+\s+){0,3}?(?:m[ae]n|woman|el[fv]\w*|dwarf|gnome|halfling|half-\w+|orc|human|person|boy|girl))\b", rf"\1 {noun}", other.line, count=1, flags=re.I) if noun not in other.line.lower() else other.line
            act = re.sub(r"^([a-z]+)", lambda hit: hit[0] if hit[0].endswith("s") else hit[0] + "s", re.split(r",| on both ", does[0])[0].strip()) if does and not re.search(rf"\b{DOES}\b|,\s+[a-z]+s\b", line, re.I) else ""
            line = re.sub(r"^((?:[^:\n]*:\s*)?(?:an?|the)\s+)", rf"\1{dead[1].lower()} ", line, count=1, flags=re.I) if (dead := re.match(r"\S+\s+(ghost|spirit|spect(?:er|re)|skeleton|zombie)\s", one.line, re.I)) else line  # the ghosts of a king, a queen and a jester
            done[k] = other._replace(line=f"{line} {act}".strip())
        done[n] = one._replace(line="")
    return done


def here(wish, begin, start):
    """Where the sentence is, for those who are only spoken of in it: "sit at the long table" of "six guests sit at the long table, one of them an ambassador" """
    if AMONG.search(wish[begin:start]) or re.search(r"\bwith\s+$|\band\s+$|,\s*$", wish[begin:start]):
        hits = [*re.finditer(rf"\b(?:sits?|stands?|plays?|wanders?|walks? around|rests?|kneels?|works?|sleeps?)\b(?:\s+{SIDE}\s+(?:the|an?|his|her|their)\s+(?:[\w-]+\s+)?[\w-]+)?", wish[begin:start], re.I)]
        if hits:
            verb, _, rest = hits[-1][0].partition(" ")
            verb, one = re.sub(r"(?<!s)s$", "", verb), bool(re.match(r"(?:an?|one|the|his|her)\s", wish[start:], re.I))
            return f"{verb}{'s' * one} {rest}".strip()
    if hit := re.search(r"\b(?:talks?|speaks?|sits?|stands?|waits?)\s+(?:with|to|beside|near|before)\s+$", wish[begin:start], re.I):
        after = re.match(r"\s*[\w-]*\s*(?:at|in|near|by|beside)\s+(?:the|an?)\s+[\w-]+", wish[start:][len(re.match(r"\S+\s*\S*", wish[start:])[0]):], re.I)
        return f"stand {after[0].strip()}" if after else ""
    return ""


ORDINAL = r"(?:first|second|third|fourth|fifth|sixth|seventh|eighth|last|next|other)"
NEXT_ROOM = re.compile(rf"{ORDINAL}(?=\s+one$|$)(?:\s+one)?", re.I)
ORDERED = re.compile(rf"\bthe\s+{ORDINAL}\s+(?P<room>[a-z]+)\b", re.I)


def room_meant(wish, at):
    """"cell" for "in the second", if the first one was a cell"""
    return next((one["room"] for one in reversed([*ORDERED.finditer(wish, 0, at)]) if ROOMS.search(one["room"])), "")


PLACED_FIRST = re.compile(r"(?:[;,:]|\b(?:and|while|but)\b)\s*(?P<place>(?:by|at|on|in|under|near|beside|behind|around|before|next to|in front of)\s+(?:the|an?|his|her|their)\s+(?:(?!(?:and|or|who|that|with|of)\b)[\w'’-]+\s+){0,2}?(?!(?:and|or|who|that|with|of)\b)[\w'’-]+),?\s*$", re.I)  # "and by the well an old man sleeps"
ASIDE = re.compile(rf"(?:^|[,;:]|\b(?:and|while|but)\b)\s*(?P<place>(?:on|at|{furniture.TO_A_SIDE})\s+the\s+{furniture.UNNAMED}(?:\s+of\s+the\s+[\w'’-]+)?(?:\s*,)?|{furniture.LIES}{furniture.OF_ROOM})\s*$", re.I)
TURNED = re.compile(rf"(?:^|[,;:]|\b(?:and|where))\s*(?P<place>there|here|(?:(?:right|just|deep)\s+)?(?:{furniture.TO_A_SIDE}|{furniture.NEXT_TO}|in front of|on top of|next to|in|on|at|behind|beside|under|near|before|by|around|among|against|inside|between|above|below)\s+[\w'’-]+(?:\s+(?!and\b)[\w'’-]+){{0,4}}?)\s+(?P<does>{demands.STANDS})\s+$", re.I)
# "With a dog beside him" is his own, but of "with bows stand behind him" only the bows are theirs, and where they stand is somebody else's
HIS_OWN = re.compile(r",?\s*with\s+(?:(?!(?<!who )(?<!that )(?<!which )\b(?:stands?|sits?|waits?|kneels?|lies?|walks?|sleeps?|crouch(?:es)?)\b)[^,;.])*\b(?:around|beside|near|behind|before)\s+(?:him|her|them)\b", re.I)
BOTH_DO = re.compile(r"(?:^|[\s,])(?P<does>(?:stand|sit|wait|dance|sleep|kneel|walk|lie|talk|drink|eat|play|work|argue|sing|hide|pray|rest|fight|watch|guard)\b(?!s\b)[^,.;]*)", re.I)


def known_as(one):
    """How others speak of somebody: Marta, but the Harbor Master and the old elf"""
    if not one.title and re.fullmatch(r"[A-ZÀ-Þ][a-zà-ÿ]{2,}", one.what) and one.line.startswith(one.what):  # "Marta begs ..": a name is all that was said of her
        return one.what
    return one.title if one.title[:1].isupper() and not TRADE.search(one.title) and not one.title.endswith("Leader") else f"the {one.title or one.what}"


def called(text, last, out):
    """The same with the names of those whom "him", "her" and "them" mean"""
    def who(hit):
        said = hit["him"].lower()
        old = last.get("them" if said == "them" else "him")
        if said == "her" and (woman := next((one for one in reversed(out) if one.many == 1 and re.search(r"(?:ess|woman|wife|mother|lady|queen|girl|maid)$", one.what, re.I)), None)):
            old = woman
        if said == "it" and old and not doing.is_beast(f"{old.what} {old.title or ''}"):  # an audience is no "it" while there is a stage: what_it_is() knows the thing
            return hit[0]
        return known_as(old) if old else hit[0]
    text = HIS_OWN.sub("", text)
    if (whose := re.match(r"(?:her|his|their|its)\s+([\w-]+(?:\s+[\w-]+)?)", text, re.I)) and "him" in last:
        if any(re.search(r"s$|m[ae]n$|children$", word) and furniture.one_of(word) != word and not re.fullmatch(DOES, word)
               for word in whose[1].split()[:2 if re.match(rf"\s+(?:{DOES}|in|with|who|and)\b|\s*,", text[whose.end():], re.I) else 1]):  # "his black cats sleep" are two at least, "his dragon coughs" is one
            return f"two {text.partition(' ')[2]}"
        full = re.match(rf"(?P<own>\S+)\s+(?P<one>(?:(?!(?:in|with|who|that|{DOES})\b)[\w'-]+\s*)+)(?P<looks>(?:(?:in|with)\s+(?:(?!\b{DOES}\b)[^,.;])+)?)(?P<does>.*)$", text, re.I | re.S)
        beside = f"stands beside {known_as(last['him'])}"
        if not full:
            return f"a {whose[1].split()[0]} {beside}"
        does = WHO.sub(who, full["does"]).strip() if re.match(rf"{DOES}\b", full["does"].strip(), re.I) else beside  # what they do counts more than whose they are
        return " ".join(f"{'an' if re.match('(?!uni|one)[aeiou]', full['one'], re.I) else 'a'} {full['one']} {full['looks']} {does}".split())
    return WHO.sub(who, text)


IN_ROWS = re.compile(r"guests|mourners|onlookers|spectators|worship?pers|believers|parishioners|villagers|townsfolk|townspeople|pupils|nobles|courtiers", re.I)
THERE_TO_SEE = re.compile(r"\s+(?:(?:sit|kneel|pray|stand|wait)\s+(?:\w+\s+)?(?:in|on|between)\s+(?:the\s+)?(?:long\s+|wooden\s+)?(?:pews?|bench(?:es)?|rows?|stands)|watch|cheer|listen|applaud|clap)\b", re.I)  # "guests sit in the pews": two in a cathedral are no wedding
ONE_MORE = re.compile(rf"(?:,\s*(?:and\s+|while\s+)?|\s+(?:and|while)\s+(?=an?\s+(?:second|third|fourth|fifth|sixth)\b))(?:(?P<more>an?\s+(?:second|third|fourth|fifth|sixth)(?:\s+one)?)|(?P<many>one|{NUMBER.pattern})(?:\s+of\s+them)?|(?P<rest>the\s+(?:others?|rest)))\s+(?={DOES}\b|[a-z]+s?\s+(?:the|an?|his|her|their|at|in|on|beside)\b)", re.I)


def there_too(line, rest, noun, name, many):
    """"Three guards stand at the gate. One of them wears a red cloak": "a guard wears a red cloak" stands at the gate, too. rest: what all of them do, "guards stand at the gate" """
    look = rf"\s+(?:in(?!\s+front\b)|with)\s+(?:(?!\b{DOES}\b|\bwears?\b|\bha(?:s|ve)\b)[^:,.;])+?"
    has = re.match(rf"(?P<who>\S+\s+(?:{re.escape(noun)}|{re.escape(name)}))(?P<looks>{look})?\s+(?:(?P<wears>wears?|(?:is|are)\s+(?:dressed|clad)\s+in)|carr(?:ies|y)|holds?|has|have)\s+(?P<what>[^,;:]+)$", line, re.I)
    does = re.match(rf"{re.escape(name)}(?P<looks>{look})?(?P<does>\s+(?:{DOES}|at|by|near|before|beside|behind|on|under|in front of)\b.*)$", rest, re.I | re.S)
    if not has or not does:
        return line
    looks = has["looks"] or does["looks"] or ""  # "three monks in brown robes": the one with a book wears one, too
    return f"{has['who']}{looks} {'and' if has['wears'] and re.match(r'[ ]+in ', looks, re.I) else 'in' if has['wears'] else 'with'} {has['what']}{groups.of_one(does['does']) if many == 1 else does['does']}"


def parts(wish, spots, n, many, text, stop, out):
    """What is said of some of them: "four guards: two at the door, two beside the throne", or a sentence later "two play cards, one sleeps" -> (how many of them are still to be made by this name, [a line for each
    part], where that ends)"""
    start, end, what = spots[n]
    noun, name = single(what), re.sub(rf"^(?:{demands.FIRST}\s+)+", "", wish[start:end], flags=re.I)
    after = wish[end:]
    if each := EACH.search(text):
        kinds = [part.strip() for part in re.split(r",\s*(?:and\s+)?|\s+and\s+", each["list"]) if part.strip()]
        if len(kinds) == many:
            rest = trimmed(text[len(name) + len(wish[start:end]) - len(name):each.start()])
            return many, [f"{one[:1].upper()}{one[1:]} {noun.capitalize()}: a {noun} of {one} in {hue(one)} robes {rest}".strip() for one in kinds], stop
    if (of := re.match(rf"{re.escape(wish[start:end])}\s+of\s+({NUMBER.pattern})\b", text, re.I)) and number(of[1], "x") > 1:  # "a crowd of ten"
        many = number(of[1], "x")
        text, noun, name = f"{of[1]} townsfolk{re.sub(r'^( [a-z]+?)(?:(?<=ch)es|s)( |$)', lambda hit: hit[1] + hit[2], text[of.end():])}", "townsfolk", "townsfolk"
    if many > 1 and ":" not in text and (one := ONE_MORE.search(text)) and not AMONG.search(text) and not re.match(r"(?:an?|the)\s", text, re.I):
        # "three robbers dig, and one holds a lantern" are three, "two guards play dice, a third one walks" are three as well, and what "the others" do is said of somebody else
        count = 1 if one["more"] or (one["many"] or "one").lower() == "one" else number(one["many"], "x")
        first, does = trimmed(text[:one.start()]), trimmed(text[one.end():])
        if one["rest"]:
            text = first
        elif one["more"] or count < many:
            left = many if one["more"] else many - count
            first = re.sub(rf"^(?:{demands.FIRST})\s+", f"{'a' if left == 1 else spelled(left)} ", first, flags=re.I)
            looks = re.match(rf"\S+\s+(?:[\w-]+\s+)*?{re.escape(name)}(?P<looks>\s+in\s+(?:(?!{DOES}\b)[\w-]+\s+){{1,3}}?)(?={DOES}\b)", first, re.I)
            line = f"{'a' if count == 1 else spelled(count)} {noun if count == 1 else name}{looks['looks'].rstrip() if looks else ''} {does}"
            return left + count, [first, there_too(line, re.sub(rf"^(?:{demands.FIRST})\s+", "", first, flags=re.I), noun, name, count) if re.search(r"\bof\s+(?:them|these|those)\b", one[0], re.I) else line], stop
    named = [spots[k] for k in range(n + 1, len(spots)) if spots[k][0] < stop and AMONG.search(wish[end:spots[k][0]])]
    if (each := re.match(rf"(?P<who>(?:an?|one)\s.*?\b{DOES}\s+(?:in|at|beside|behind|before|near|on))\s+each\s+(?:of\s+(?:the\s+)?)?(?:(?P<many>{NUMBER.pattern})\s+)?(?P<at>[\w-]+)(?P<rest>.*)$", text, re.I | re.S)) and many == 1:  # "a guard stands beside each door"
        many = min(number(each["many"], "x") if each["many"] else 2, 6)
        return many, [f"{each['who']} the {single(each['at'])}{re.sub(r'^,?[ ]*(?:all|each)(?= in | with )', '', each['rest'])}"] * many, stop
    if (some := re.search(rf",?\s+(?:and\s+)?(?P<many>{NUMBER.pattern})\s+of\s+them\s+(?:(?:is|are)\s+)?(?:an?\s+)?(?P<kind>[a-z-]+)$", trimmed(text), re.I)) and not any(end < one[0] < stop for one in spots) and number(some["many"], "x") < many:  # "six visitors watch, two of them children"
        few, first = number(some["many"], "x"), trimmed(text)[:some.start()]
        does = re.search(rf"\b{DOES}\b.*$", first, re.I | re.S)
        return many, [re.sub(rf"^(?:{demands.FIRST})\s+", f"{'a' if many - few == 1 else spelled(many - few)} ", first, flags=re.I), f"{'a' if few == 1 else spelled(few)} {some['kind']} {does[0] if does else ''}".strip()], stop
    if named:  # those who are named are some of them. After "among them" all that follow
        among = [spots[k] for k in range(n + 1, len(spots)) if named[0][0] <= spots[k][0] < stop] if re.search(r"among (?:them|these)", wish[end:stop], re.I) else named
        many = max(0, many - sum(number(wish[a:b], c.lower()) for a, b, c in among))
        text = re.split(rf",?\s*(?:\bamong (?:them|these|whom)|\b{NUMBER.pattern}\s+of\s+(?:them|these|whom|which)|\bone\s+of\s+(?:them|these|whom|which))\b", text, flags=re.I)[0]
        text = re.sub(rf"^(?:{demands.FIRST}\s+)+", f"{spelled(many)} ", text, flags=re.I)
        return many, [text] if many else [], stop
    span = wish[end:stop] if (colon := re.match(r"[^,.;:!?\n]{0,60}:", after)) and not any(end <= one[0] < end + colon.end() for one in spots) else ""
    begin = end
    if not span and many > 1:  # in one of the next sentences, before there is somebody else to whom it belongs
        for a, b in [sentence(wish, at) for at in [hit.end() + 1 for hit in re.finditer(r"[.!?\n]", wish[end:]) for hit in [re.compile("").match(wish, end + hit.start())]] if at < len(wish)][:3]:
            first = re.match(rf"\s*(?P<many>{NUMBER.pattern}|one)\s+(?:of them\s+)?{DOES}\b", wish[a:b], re.I)
            comma = wish.find(",", a + first.end(), a + first.end() + 12) if first else -1  # "two of them arm wrestle, a parrot sits on the bar": the parrot has a part of its own
            if first and not any(a <= one[0] < (comma if comma >= 0 else a + first.end() + 12) for one in spots):
                span, begin = wish[a:min((one[0] for one in spots if comma >= 0 and comma < one[0] < b), default=b)], a
                break
    hits = [hit for hit in PART.finditer(span) if re.match(rf"(?:{DOES}|{SIDE})\b", span[hit.end():], re.I) and not any(begin + hit.start("many") <= one[0] < begin + hit.end() + 1 for one in spots)] if span else []
    if not hits:
        return many, [text], stop
    lines, used = [], 0
    for hit, following in zip(hits, [*hits[1:], None]):
        count = number(hit["many"], "x") if NUMBER.fullmatch(hit["many"]) else 1
        does = trimmed(span[hit.end():following.start() if following else len(span)])
        used += count
        lines.append(f"{'a' if count == 1 else spelled(count)} {noun if count == 1 else name} {'stands ' if re.match(SIDE, does, re.I) and count == 1 else 'stand ' if re.match(SIDE, does, re.I) else ''}{does}")
    if used < many:
        rest = re.sub(rf"^(?:{demands.FIRST}\s+)+", "", LIVES.sub("", trimmed(text.partition(":")[0])), flags=re.I)
        lines = [there_too(lines[0], rest, noun, name, used)] if len(lines) == 1 else lines
        alone = re.fullmatch(rf"{re.escape(name)}(?P<does>\s.+)", rest, re.I | re.S)  # "three monks kneel in the hall. Two of them hold books": the third one kneels as well
        lines.insert(0, f"a {noun}{groups.of_one(alone['does']) if alone else ''}" if many - used == 1 else f"{spelled(many - used)} {rest}")
    looks = None if IN_GROUPS.match(after) else re.match(rf"\s+((?:in(?!\s+front\b)|with)\s+(?:(?!\b{DOES}\b)[^:,.;])+)", after)
    here = rf"\S+\s+(?:{re.escape(name)}|{re.escape(noun)})(?![\w'’-])"  # what they wear stands with who they are: "three monks in brown work at the desks"
    return many, [f"{who[0]} {looks[1].strip()}{line[who.end():]}" if looks and used >= many and (who := re.match(here, line, re.I)) else line for line in lines], stop


ORDINALS = "first second third fourth fifth sixth seventh eighth".split()


def in_groups(lines, said, what):
    """"four groups of goblins, the last with a shaman": each group in a chamber of its own, one after another. In the first one is who comes in, and in the last whoever waits at the end"""
    groups = min(number(demands.GROUPS.search(said[:-len(what)])["many"] or "two", "x"), 6)
    return [f"two {what} stand in the {ORDINALS[n + 1] if n + 1 < groups else 'last'} chamber" for n in range(groups)]


def hue(kind):
    """The color that fits what somebody teaches or serves"""
    return next((color for words, color in (("fire|flame|sun|war|blood", "red"), ("ice|frost|water|sea|cold|storm|air|sky", "light blue"), ("illusion|dream|mind|enchant|charm", "violet"), ("necromanc|death|undead|shadow|dark|curse", "black"),
                                            ("nature|earth|plant|healing|life|poison", "green"), ("light|holy|abjur|protect", "white"), ("alchem|gold|divin", "golden")) if re.search(words, kind, re.I)), "gray")


def hurt(wish, one, stop):
    """What a later sentence says of how somebody is: "he is wounded and alive" """
    away = re.match(rf"(?:,[^,.;]*,)?(?:(?!{ANOTHER})[^,.;:])*?{AWAY.pattern}", wish[one.end:stop], re.I)
    if not away:
        return one
    for hit in re.finditer(r"\b(?:him|her|them|he|she|they)\b", wish[stop:], re.I):  # where they are found again
        at = stop + hit.start()
        a, b = sentence(wish, at)
        if re.search(rf"\b(?:{VERB})\s+(?:him|her|them)\b", wish[a:b], re.I):
            how = HE_IS.search(wish[a:min(len(wish), b + 90)])
            line = re.sub(rf"[\s,]*{AWAY.pattern}", "", one.line, flags=re.I)
            return one._replace(place=a, line=f"{line} {'sleeps on the ground' if how and HURT.search(how['how']) else 'waits'}")
    if re.search(r"\b(?:died|fell|drowned|dead|killed|buried)$", away[0], re.I) and re.match(r"(?:an?|the)\s", wish[one.start:one.end], re.I):
        return one  # "a warrior who fell in battle lies there": he is seen. Her husband is only told of
    again = re.search(rf"\b{re.escape(single(one.what))}\b(?!['’])", wish[stop:], re.I)
    return one if again else one._replace(place=NOWHERE, line="")


def counted(wish, out):
    """"Twelve people live there" counts all of them: only who isn't named is still to be made. And who are "trolls" at first can be told one by one later: "the big troll Grumm", "two smaller trolls" """
    done = []
    for one in out:
        if GENERAL.search(one.what) and LIVES.match(wish[one.end:]):
            rest = one.many - sum(max(other.many, 1) for other in out if other is not one and not re.search(r"\b(?:dogs?|cats?|horses?|chickens?|animals?|birds?|wol(?:f|ves)|rats?|cows?|pigs?|sheep|goats?|hounds?)$", other.what, re.I))
            one = one._replace(line=f"{spelled(rest)} townsfolk wander around" if rest > 0 else "")
        elif one.many == 2 and one.start + len(one.what) == one.end and not one.title and not re.search(rf"\b{DOES}\b|\b(?:in|with)\b", one.line, re.I) and sum(max(other.many, 1) for other in out if other.start > one.start and single(other.what) == single(one.what)) >= 2:
            one = one._replace(line="")
        done.append(one)
    return done
