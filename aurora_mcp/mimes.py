"""Verbs that no movement of the game shows: "a thief cuts purses", "a cook turns a spit over the fire", "a knight swears he is innocent". Whoever does them gets the nearest movement there is, and a
line above the head says the rest, "*cuts purses*": so people who build by hand do it, too. What has a movement of its own never comes here."""
import re
from typing import NamedTuple

BUSY = ("cut carve whittle pour mix sew stitch knit weave embroider spin polish shine sharpen peel slice grind crush pluck shell gut skin dye wring braid comb brush shear groom shave bandage nail oil grease wax trim prune weed plant "
        "water sow rake shovel bury light snuff tie untie patch fix repair assemble weigh measure press squeeze stuff fill empty decorate arrange sort stack pack unpack wrap unwrap fold stamp seal sign draw sketch scribble "
        "shuffle deal hoist coil splice load unload butter sprinkle season taste smear stoke scrape paint feed count mend chop saw dig brew write forge roll haul drag scrub knead churn "
        "pump copy lay melt dust fetch collect pull push steer shoe saddle")  # hands at work
SHOWN = ("gnaw clutch raise lift throw toss swing twirl balance flip clench shake tap blow sniff spit sneeze blush smile grin frown sigh wink stretch hop jump leap climb hug embrace kiss tease tickle pet stroke rob cheat sob grumble curse "
         "boast brag recite threaten scold nag juggle hiccup snore gasp gulp nibble chew lick spill drop catch hurl brandish wield hoard admire inspect examine search stalk hunt "
         "check plan open close lock unlock steal bless herd drive lead row swim bathe bleed limp smoke eavesdrop drill")  # nobody moves the hands for it, or not in a way that the game has
NOUNS = set("cut light plant water seal nail press pack stack wrap fold sign weed rake shovel brush comb patch measure fill oil wax dye skin shell gut trim load coil season taste curse raise lift throw swing flip tap blow sneeze smile "
            "grin frown sigh wink stretch hop jump leap hug kiss pet deal draw sketch stamp shine polish drop catch search hunt spit shave weave pour slice press snore gasp gulp lick spill spin tie mix sort feed count saw forge roll haul drag dig scrub "
            "pump copy dust shoe saddle steer pull push check plan lock open lead drive row smoke drill".split())  # "a floor of planks and nails"
PLURAL = NOUNS | {"braid", "stitch", "bandage", "groom", "stroke"}  # these need no such care behind their "a tailor stitches leather"
WITH = re.compile(r"\b(?:with|without|in|of|has|have|wears?|wearing|holding|carrying)\s+(?:(?:his|its|(?!(?:an?|the|and|or|who|that|which|while|then|but)\b)[\w'’-]*[^\W\ds])\s+){1,3}$", re.I)  # "with gray braids", "in white bandages". But "with a knife cuts", "with old scissors cuts"
GOES_ON = r"\s+(?:is|has|sits|stands|lies|sleeps|waits|lives|kneels|leans|rests|crouches|squats|walks|looks|watches|guards|sells|drinks|eats|sings|dances|plays|works|reads|talks|speaks|asks|says|tells|greets|begs|prays|comes|goes|runs|hides|fishes)\b"  # "with long nails sits at the well": no nail is sat
TURNS = r"(?:(?:the|an?|his|her|their)\s+)(?:[\w'-]+\s+)?(?:spits?|cranks?|wheels?|handles?|millstones?|roasts?|keys?|hourglass|meat)\b"  # nobody "turns to the door" with the hands
# Of several words: the first one is the verb. What comes behind it belongs to the line as with all others
PHRASES = {"work": ("hand out", "give out", "share out", "pass out", "take bets", "take money", "take coins", "take names", "take tickets", "hang up", "set the table", "set the tables", "clear the table", "clear the tables", "make the bed", "make the beds", "take orders", "pick pockets", "pick locks", "work the bellows", "work the loom", "blow up the fire"),
           "stand": ("call for help", "cry for help", "shout for help", "scream for help", "call out for help", "gnaw at", "look for", "look out of", "look through", "look after", "wait for", "hold hands", "try on", "put on", "take off", "flee from", "hide from", "run from", "do magic", "do tricks", "cast a spell", "cast spells", "work magic", "show off")}
SWORN = {"swear": "{}, I swear it!", "claim": "{}, believe me!", "insist": "{}, I tell you!", "vow": "{}, I give you my word!"}
STILL = r"(?:and|or|who|while|that|which|but|then|as|until|when|because|whose|where|if)"
VESSEL = r"in\s+(?:the|an?|his|her|their)\s+(?:[\w'-]+\s+)?(?:mortar|bowl|bucket|basket|pan|jug|cup|mug|goblet|bag|sack|tub|notebook|diary|ledger)\b"  # nobody stands in these: "grinds herbs in a mortar"
PLACE = rf"(?!{VESSEL})" + r"(?:next to|in front of|close to|at|on|in|by|near|beside|before|behind|around|against|over|under|inside|outside|through|across|along)\s+(?:the|an?|his|her|its|their|each|every)"
MASS = (r"(?:bread|meat|wood|firewood|timber|wool|hair|leather|cloth|cheese|fish|dough|grain|corn|flour|beer|wine|water|ale|mead|milk|cider|tea|hay|straw|iron|steel|stone|gold|silver|paper|parchment|glass|rope|fruit|ham|bacon|butter|salt|snow|sand|mud|earth|dirt|coal|grass|linen|silk"
        r"|thread|yarn|clay|wax|oil|honey|tobacco|soup|stew|armor|laundry|money|ice|bone|bark|moss|garlic|cabbage|pastry|cake|gravel|rubble|sugar|ink)\b")  # "cuts bread": it has no article and no plural
OWN = r"(?:the|an?|his|her|its|their|some|each|every|one|two|three|many|old|hot|fresh|small|big|him|them|it)\b|(?!" + STILL + r"\b)(?:[\w'’-]+\s+)?[\w'’-]+s\b|(?!" + STILL + r"\b)(?:[\w'’-]+\s+)?" + MASS  # what follows a verb that could be a noun: "cuts purses", "lights the candles"
FEW = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|some|others?|many|both|all)"
SEVERAL = rf"(?:[^\W\d_]*[^\W\d_s]s|\w*men|women|children|\w*people|\w*folk|who|that|they|{FEW})"
NO_VERB = r"(?:an?|the|of|with|in|on|at|his|her|their|its|my|your|no|for|to|from|by|under|over|wearing|holding|carrying|than|as)"  # before a noun: "a man with cuts"


def _forms(stem):
    """(he does, they do, doing) of "carry", "polish", "cut" """
    twice = stem[-1] if re.fullmatch(r"(?:cut|gut|wrap|unwrap|trim|spin|stir|flip|tap|hop|hug|pet|rob|sob|nag|brag|scrub|snip|spit|grin|knit|drop|chop|dig|drag|put|set|run|swim|eavesdrop)", stem) else ""
    does = f"{stem[:-1]}ies" if stem.endswith("y") and stem[-2] not in "aeiou" else f"{stem}es" if re.search(r"(?:s|x|z|ch|sh)$", stem) else f"{stem}s"
    return "does" if stem == "do" else does, stem, f"{stem[:-1] if stem.endswith('e') else stem + twice}ing"


ACTS = {form: (stem, kind, n) for kind, verbs in (("work", BUSY), ("", SHOWN)) for stem in verbs.split() for n, form in enumerate(_forms(stem))}
for kind, those in PHRASES.items():
    ACTS |= {f"{form} {tail}": (phrase, kind, n) for phrase in those for verb, _, tail in [phrase.partition(" ")] for n, form in enumerate(_forms(verb))}
ACTS |= {form: ("turn", "work", n) for n, form in enumerate(_forms("turn"))} | {form: (stem, "talk", n) for stem in SWORN for n, form in enumerate(_forms(stem))}
VERB = re.compile(rf"(?<![\w'’*-])(?P<verb>{'|'.join(sorted(ACTS, key=len, reverse=True))})(?![\w'’*-])", re.I)
REST = re.compile(rf"(?:\s+(?!{STILL}\b)(?!{PLACE}\b)[^\s,.;:!?\"“”*]+){{0,9}}", re.I)
CLAUSE = re.compile(r"(?:\s+that)?\s+(?P<who>he|she|they)\s+(?P<does>(?:(?:is|are)(?:\s+(?!" + PLACE + r"\b)[^\s,.;:!?\"]+)+|(?!is\b|are\b)[^,.;:!?\"\n]+))", re.I)  # "is innocent in the second cell": there they swear it. "Was robbed at the bridge": there it happened
MINE = {"he": "I", "she": "I", "they": "I", "his": "my", "her": "my", "their": "my", "him": "me", "them": "me", "is": "am", "are": "am", "has": "have", "were": "was", "himself": "myself", "herself": "myself"}
DOES = "|".join(f"{does}(?=\\s+(?:{TURNS if does == 'turns' else OWN}))" if stem in NOUNS or stem == "turn" else does for does, (stem, _, n) in ACTS.items() if not n) + rf"|(?:{'|'.join(stem for stem, _, n in ACTS.values() if n == 1)})(?=\s+(?:their|each other|one another)\b)"  # one pattern for all who only ask whether a verb is there


OVER_IT = re.compile(r"^\s+over(?=\s+(?:the|an?|his|her|their)\s+(?:[\w'-]+\s+)?(?:fire|flames|coals|embers|hearth|stove)\b)", re.I)  # "turns a spit over the fire": the cook is beside it


class Mime(NamedTuple):
    start: int
    end: int
    do: str  # a word of the movements: "work", "talk", or "" for whatever they do anyway
    line: str  # what stands above the head
    many: bool = False  # whether several do it
    phrase: bool = False  # of several words: "waits for a customer" is more than "waits"


# Where one stands for it, if nobody says another place: who sets the table stood at a wall
AT_IT = ((re.compile(r"\*(?:sets|clears|wipes|lays|scrubs|polishes) the (?:[\w-]+ )?tables?\b"), "table"), (re.compile(r"\*makes the (?:[\w-]+ )?beds?\b"), "bed"), (re.compile(r"\*\w+ the (?:[\w-]+ )?bellows\b"), "forge"), (re.compile(r"\*\w+ the loom\b"), "loom"))


def at_it(line, after):
    """" at the table" for "*sets the table*", and "" if these words say where, or nobody has to stand anywhere for it"""
    return next((f" at the {what}" for does, what in AT_IT if does.match(line)), "") if not re.match(rf"\s*(?:{PLACE})\b", after, re.I) else ""


def found(text, start=0, stop=None):
    """[Mime] in these words, each with all that belongs to it: "pours hot cider from a big kettle". Where somebody does it is no part of that"""
    out, stop = [], len(text) if stop is None else stop
    for hit in VERB.finditer(text, start, stop):
        stem, do, form = ACTS[hit["verb"].lower()]
        before = re.search(r"([\w'’-]+)(\W*)$", text[:hit.start()])
        if not before or before[2].strip(" ,") or re.fullmatch(NO_VERB, before[1], re.I) or out and hit.start() < out[-1].end:
            continue
        if form == 0 and stem in PLURAL and WITH.search(text[:hit.start()]) and (re.match(GOES_ON, text[hit.end():], re.I) or not re.match(rf"\s+(?:{OWN}|(?!{STILL}\b|{NO_VERB}\b)[a-z])", text[hit.end():], re.I)):
            continue
        joined = re.fullmatch(r"and|or|then|also", before[1], re.I) or "," in before[2]
        if form == 1 and not (re.fullmatch(SEVERAL, before[1], re.I) or joined and out and out[-1].many):  # "three guards polish the shields", but no "guard polish"
            continue
        after = text[hit.end():stop]
        if stem == "pack" and re.match(r"\s+(?:camel|horse|mule|donkey|pony|ponies|ox|animal|beast|train)", after, re.I):  # "three pack camels" pack nothing
            continue
        if stem == "turn" and not re.match(rf"\s+{TURNS}", after, re.I) or stem in NOUNS and not re.match(rf"\s+(?:{OWN})", text[hit.end():], re.I) and (joined and not out or not re.match(rf"\s*(?:$|[,.;:!?]|(?:{STILL}|{PLACE})\b)", after, re.I)):
            continue
        if stem in SWORN:
            if said := CLAUSE.match(text, hit.end()):  # "he" of "swears he is innocent" is no next person
                words = [MINE.get(word.lower(), word) for word in f"{said['who']} {said['does']}".split()]
                out.append(Mime(hit.start(), said.end(), do, SWORN[stem].format(" ".join(words)), form == 1))
            continue
        rest = re.sub(r"\s+(?:each other|one another|together)\b", "", REST.match(text, hit.end(), stop)[0], flags=re.I)
        many = form == 1 or form == 2 and bool(re.fullmatch(SEVERAL, before[1], re.I)) and before[1].lower() not in ("who", "that")
        out.append(Mime(hit.start(), REST.match(text, hit.end(), stop).end(), do, f"*{' '.join([_forms(stem.split()[0])[0], *stem.split()[1:], *rest.split()])}*", many, " " in stem))
    return out


def written(text, known=lambda text, one: False, seen=lambda text: text):
    """The same words so that everybody can read them who knows movements and lines: "a thief works *cuts purses*". known(text, a Mime): whether there is a movement for it. seen: the text without what stands in quotes"""
    read, lines = seen(text), []
    for one in reversed([one for one in found(read) if not known(read, one)]):
        lines.append(one.line if one.line.startswith("*") else f'says "{one.line}"')
        text = f"{text[:one.start]}{one.do}{'s' * (bool(one.do) and not one.many)}{at_it(one.line, read[one.end:])}{OVER_IT.sub(' at', text[one.end:])}"
    text = f"{text} {' '.join(reversed(lines))}" if lines else text  # behind all the rest: "works at the fire" stays in one piece
    return " ".join(text.split())
