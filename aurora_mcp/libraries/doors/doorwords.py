"""What a sentence about a door says: which door is meant, how it looks and opens, its lock, its key and who has that, its trap, and what somebody hears who can't open it.
"The door to the cellar is locked, and the innkeeper has the key" gives no door a new look: the words before "is" only tell which one is meant"""
import re
from typing import NamedTuple

import leaves
import maker
import naming
import paintbox

QUOTED = re.compile(r"[\"“”]([^\"“”]+)[\"“”]|(?<![A-Za-z])['‘]([^'‘’]+(?:['’][a-z]+[^'‘’]*)*)['’](?![A-Za-z])")
THE = r"(?:the|an?|its?|this|that|my|our|his|her|their|one|some)"
DOOR = r"(?:trap ?doors?|doors?|doorways?|gates?|portcullis(?:es)?|entrances?|entry|exits?|passages?|hatch(?:es)?)"
KINDS = tuple((kind, re.compile(rf"\b(?:{words})\b", re.I)) for kind, words in (  # the first that fits counts
    ("portcullis", r"portcullis(?:es)?|(?:falling|drop) (?:gates?|grates?)"),
    ("rolling", r"(?:rolling|round|rollable|huge round|great round) (?:stones?|rocks?|boulders?)|mill ?stones?|boulders?|(?:stone|rock) (?:that|which) rolls?"),
    ("round", r"round (?:[\w-]+ ){0,4}(?:doors?|gates?)|(?:hobbit|halfling|burrow)(?:'s|s'|s)? (?:[\w-]+ ){0,2}doors?"),
    ("hidden", r"(?:secret|hidden|concealed|disguised) (?:[\w-]+ ){0,2}(?:doors?|passages?|entrances?|exits?|ways?)|(?:bookcase|bookshelf|cabinet|wardrobe) (?:doors?|that opens|which opens)"),
    ("web", r"(?:(?:giant )?(?:spider|spiders)(?:'s|'|s)? ?)?(?:cob)?webs?"),
    ("veil", r"veils?|(?:force|energy) ?fields?|(?:magic(?:al)?|arcane|shimmering|glowing|energy) (?:[\w-]+ )?(?:barriers?|curtains?|walls?|doors?)|barriers? of (?:pure )?(?:[\w-]+ )?(?:light|magic|energy|force)|"
             r"(?:walls?|curtains?|sheets?|doors?) of (?:pure )?(?:[\w-]+ )?(?:light|magic|energy|force)"),
    ("roots", r"roots?|vines?|thorns?|thorn bush(?:es)?|brambles?|briars?|thickets?|creepers?|(?:woven|living|twisted) branches"),
    ("curtain", r"curtains?|drapes?|drapery|(?:cloth|fabric|leather|beaded) (?:hangings?|doors?|flaps?)"),
    ("bars", r"(?:cell|prison|jail|gaol|cage|barred|lattice) (?:doors?|gates?)|(?:doors?|gates?) of (?:[\w-]+ )?bars|grat(?:e|ing)s?|grilles?|iron gates?|(?:door|gate) made of bars")))
FINE = re.compile(r"\b(?:panel(?:l?ed|s)?|noble|elegant|manor|mansion|palace|rich|ornate|polished|varnished|stately|painted|french|(?:stained )?glass|house)\b", re.I)
ANY = r"(?:(?:an?|the|two|some|its|small|little|large|big|heavy|tiny|round|square|old|thick|polished|shiny)\s+)*"
MORE = tuple((name, re.compile(rf"(?:\b(?:with|and|has|have|having|in it|on it)\s+|[,;]\s*|\b)(?P<look>{ANY}(?:[a-z]+ ){{0,2}}?)(?:{words})\b(?:\s+(?:in|on|at) (?:it|the (?:middle|front|door|top)|its (?:middle|front|top)))?", re.I)) for name, words in (
    ("glass", r"(?:stained[- ])?glass(?: (?:panes?|windows?|panels?))?|panes?(?: of glass)?"), ("window", r"(?:barred )?(?:windows?|peep ?holes?|spy ?holes?|viewing slots?|slots?|hatch)"),
    ("knocker", r"(?:door ?)?knockers?"), ("wheel", r"(?:hand ?)?wheels?"), ("ring", r"rings?(?: (?:as (?:a )?)?handles?)?|pull rings?"), ("knob", r"(?:door ?)?knobs?"), ("handle", r"(?:door ?)?handles?"),
    ("brace", r"braces?|cross ?boards?|z[- ]braces?|diagonal boards?"), ("thorns", r"thorn(?:s|y)?|spin(?:es?|y)|prickl(?:es|y)"), ("leaves", r"(?:green )?leaves|foliage|ivy")))
WAYS = tuple((way, re.compile(rf"(?:\b(?:that|which|and|it)\s+)?\b(?:{words})\b", re.I)) for way, words in (
    ("falls", r"draw ?bridge|(?:opens|falls|folds|comes) (?:open )?(?:down|downwards|outwards) (?:like|as) a (?:draw)?bridge|falls open"),
    ("down", r"(?:sinks?|slides?|lowers?|goes|drops?|moves?|sliding|sinking) (?:down(?:wards?)?|into the (?:floor|ground|earth))(?: (?:when|as) it opens)?|sinks?"),
    ("up", r"(?:rises?|slides?|lifts?|goes|is (?:pulled|drawn|raised)|moves?|opens?|sliding|rising) (?:up(?:wards?)?|into the ceiling)|rises?"),
    ("aside", r"(?:slides?|moves?|glides?|sliding|gliding|opens?) (?:aside|sideways|away|to the side|into the wall|open)|sliding"),
    ("roll", r"(?:rolls?|rolling) (?:aside|away|to the side|open)"),
    ("turn", r"swings? (?:open|on its hinges)|(?:opens?|turns?) on hinges|swinging")))
TWO = re.compile(r"\b(?:(?:with )?two (?:leaves|wings|halves)|double(?:[- ](?:leaf|leaved|winged))?(?= (?:[\w-]+ ){0,3}(?:doors?|gates?))|two-winged|(?:a )?pair of (?=(?:[\w-]+ ){0,3}(?:doors?|gates?)))", re.I)
ONE = re.compile(r"\b(?:(?:with )?(?:one|a single) (?:leaf|wing)|single(?= (?:[\w-]+ ){0,3}(?:door|gate)))\b", re.I)
ARCH = re.compile(r"\b(?:arched|with an? (?:round|arched|curved) top|round[- ]topped)\b", re.I)
AROUND = re.compile(r"[,;]?\s*\b(?:(?:and )?(?:in|with|inside|set in|set into) )?(?:an? |the )?(?P<look>(?:[\w-]+ ){1,3})(?:door ?frame|frame|archway|arch|surround)(?: around it)?\b", re.I)
WALL = re.compile(r"[,;]?\s*\b(?:and )?(?:in|set in|set into|inside) an? (?:(?P<look>(?:[\w-]+ ){1,3})wall|wall (?:made )?of (?P<of>(?:[\w-]+)(?: (?!with\b|and\b|that\b|which\b)[\w-]+){0,2}))\b(?: around it)?", re.I)  # the rest of the doorway around a round door

# ---- lock, key, trap ---------------------------------------------------------------------------------------------------------------
FREE = re.compile(r"\b(?:is |are |be |now |no longer |not )*(?:unlocked|not locked|no longer locked|without (?:a|any) lock|never locked|(?:can be )?opened by (?:anyone|anybody|everyone|everybody))\b", re.I)
LOCKED = re.compile(r"\b(?:(?:is |are |be |and |but |always |firmly |securely |well |stays? |kept )*(?:locked|barred(?! (?:windows?|doors?|gates?|cell|peep|hatch))|bolted|sealed)(?: (?:shut|up|tight(?:ly)?))?|(?:with|has|have) (?:an?|the) (?:[\w-]+ )?lock)\b", re.I)
HARD = re.compile(r"\b(?:lock )?(?:dc|difficulty)(?: of| is|:)? ?(\d{1,3})\b|\block(?: of| is|:)? ?(\d{1,3})\b|\b(very hard|hard|difficult|strong|good|complex|complicated|excellent|masterwork|masterly|dwarven|simple|easy|weak|cheap|poor|old|rusty|flimsy)(?: to pick\b| lock\b)", re.I)
HARDER = {"very hard": 38, "masterwork": 38, "masterly": 38, "dwarven": 38, "excellent": 35, "hard": 30, "difficult": 30, "complex": 30, "complicated": 30, "strong": 28, "good": 26, "simple": 15, "easy": 12, "old": 14, "rusty": 14,
          "poor": 10, "cheap": 10, "weak": 10, "flimsy": 8}
NO_PICK = re.compile(r"\b(?:no (?:thief|rogue|lock ?pick|one) can (?:pick|open) (?:it|the lock)|(?:the lock |it )?(?:can ?not|can't|cannot) be (?:picked|lockpicked)|unpickable|only (?:the|its|this|that|a) (?=(?:[\w'-]+ ){0,3}key (?:opens|fits|unlocks))|"
                     r"(?:opens|can be opened|is opened) only (?:with|by) (?=(?:the|its|a|an)\b[^,.;]*\bkey\b))", re.I)
FIRM = re.compile(r"\b(?:(?:it |and |but )*(?:can ?not|can't|cannot|can never) be (?:broken|bashed|destroyed|smashed|forced)(?: (?:down|open|in))?|(?:nobody|no one|nothing) can (?:break|bash|destroy|smash)(?: (?:it|down|open|in))*|indestructible|unbreakable)\b", re.I)
HITS = re.compile(r"\b(\d{1,5}) (?:hit ?points|hp)\b|\bhp ?(\d{1,5})\b", re.I)
OPEN = re.compile(r"\b(?:(?:stands?|is|are|be|left|starts?) (?:wide |half |already |always )?open|stands? ajar|is ajar|wide open)\b", re.I)
BEHIND = re.compile(r"[,;.]?\s*(?:\b(?:and|that|which|it)\s+)*\b(?:leads?\s+(?:in|down |up |out )?to\s+(?=(?:an?|another|two|three|several)\b)|behind (?:it|that|the (?:door|gate|curtain))\s+(?:is|are|lies|lie|there is|there are|waits|begins)\s+)"
                    r"(?P<what>(?:(?!,?\s*\b(?:and|but)\s+(?:its?\b|(?:un)?locked|trapped|(?:the|an?|my|our)?\s*(?:[\w'-]+\s+){1,4}?(?:has|have|holds?|carries|carry|keeps?)\b[^.;,]*\bkey)|,\s*(?:(?:un)?locked|trapped|its\b))[^.;!?\n])+)", re.I)
WHO = rf"(?!(?:to|of|in|at|for|from|into|that|which|it|who)\b)(?:(?:the|an?|my|our|his|her|old|young)\s+)?[\w'-]+(?:\s+(?!(?:has|have|holds?|carr\w+|keeps?|owns?|wears?|is|lies|and|key|to|of|in|at|who|that|which)\b)[\w'-]+){{0,3}}"
KEY = r"(?:(?:the|a|an|its|this|that|their)\s+)?(?P<key>(?:(?!(?:the|an?|its|is|are|has|have|needs?|requires?|takes?|opens?|with|by|to|of|and|but|for|in|it|only)\b)[\w'-]+\s+){0,4}?)keys?(?:\s+(?:to|for|of) (?:it|this|that|the (?:door|gate|lock)))?"
GIVEN = re.compile(rf"(?:[,;.]?\s*(?:\band\s+|\bbut\s+)?)\b(?:let\s+)?(?P<who>(?!let\b){WHO}(?:\s+of\s+(?:the\s+)?[\w'-]+)?)(?:\s+(?:who|that))?\s+(?:has|have|holds?|carries|carry|keeps?|owns?|wears?)\s+{KEY}\b", re.I)
HANDED = re.compile(rf"(?:[,;.]?\s*(?:\band\s+|\bbut\s+)?)\bgive(?:\s+(?P<who>(?!(?:the|its|a|an)\s+(?:(?!(?:the|its|an?)\b)[\w-]+\s+){{0,3}}keys?\b){WHO}?)\s+{KEY}|\s+(?P<key2>(?:the|its|a|an)\s+(?:[\w-]+\s+){{0,3}}?)keys?\s+to\s+(?P<who2>{WHO}))", re.I)  # "give the innkeeper its key", "give the key to the innkeeper"
LIES = re.compile(rf"(?:[,;.]?\s*(?:\band\s+|\bbut\s+)?)\b(?:(?:needs?|requires?|takes?|opens?(?: only)? (?:with|to|by)|(?:is|(?:can )?(?:only )?be) (?:opened|unlocked)(?: only)? (?:with|by)|with)\s+)?{KEY}\s*,?\s+(?:(?:which|that)\s+)?(?:is|lies|lay|hangs|waits|can be found|is (?:hidden|kept|held|carried|locked)|are|hidden|kept|held|carried)?\s*(?:in|inside|on|with|under|at|by|held by|carried by)\s+(?P<who>{WHO})", re.I)
OPENS = re.compile(rf"(?:[,;.]?\s*(?:\band\s+|\bbut\s+)?)(?:\b(?:it|which|that)\s+)?\b(?:(?:only\s+)?(?:needs?|requires?|takes?|wants?|(?:can )?(?:only )?be (?:opened|unlocked)(?: only)? (?:with|by)|opens?(?: only)?(?: with| to| by)?|unlocks?(?: only)?(?: with| by| to)?|is (?:opened|unlocked)(?: only)? (?:with|by)|for|with|and)\s+)?{KEY}\b(?:\s+(?:opens?|unlocks?|fits)(?: (?:it|the (?:door|gate|lock)))?)?", re.I)
NO_TRAP = re.compile(r"\b(?:no (?:more )?traps?(?: (?:on|in) it)?|without (?:a |any )?traps?|not trapped|no longer trapped|(?:the|its) trap (?:is gone|goes|is removed|removed))\b", re.I)
TRAP = re.compile(r"(?:[,;]?\s*(?:\b(?:and|with|has|have|is|are)\s+)*)\b(?:(?:(?P<how>[\w-]+)\s+)?(?:trapped|booby[- ]trapped)(?:\s+with\s+(?P<of>(?:(?:an?|some)\s+)?[\w-]+(?:\s+(?!for\b)[\w-]+)?)(?:\s+traps?)?)?|(?:an?|the|two|three|four|several|some|\d+)\s+(?P<kind>(?:[\w-]+\s+){0,2})traps?(?:\s+(?:on|in|at|before) (?:it|the (?:door|lock|gate)))?)", re.I)
LEVEL = re.compile(r"\b(?:for |at |of )?(?:a )?level (\d{1,2})\b", re.I)
TRAPS = {"weak": 1, "minor": 1, "simple": 1, "small": 1, "average": 5, "strong": 9, "dangerous": 9, "deadly": 14, "lethal": 14, "terrible": 14, "epic": 21}
SHUT = re.compile(r"\b(?:lock(?:ed)?|tr(?:y|ies|ied)|knocks?|shut|closed|barred|sealed|voice|answers?|whispers?|calls?|shouts?|hears?|told|tells|opens? (?:it|without)|can't|cannot|nobody)\b", re.I)
QUIET = re.compile(r"\b(?:heavy|solid|sturdy|massive|thick|big|large|great|tall|high|huge|simple|plain|ordinary|normal|new|beautiful|nice|good|proper|real|leaf|leaves|boards?|planks?|panel(?:l?ed|s)?|noble|elegant|manor|mansion|"
                   r"palace|rich|ornate|slabs?|frames?|varnished|stately|painted|french|house|straps?|wrought|reinforced|bound|fitted|look(?:s|ing)?|like|magic(?:al)?|arcane|shimmering|pure|force|energy|light|cell|prison|jail|dungeon|secret|hidden|"
                   r"concealed|disguised|giant|spiders?|living|woven|twisted|hobbit|halfling|vault|bank|barn|stable|castle|tavern|its|it|now|please|there|here|instead|also|too|else|whole|own|closed|shut|one|hangs?|hanging)\b", re.I)

# ---- which one ---------------------------------------------------------------------------------------------------------------------
BECOMES = re.compile(r"\b(?:becomes?|turns? into|changes? into|(?:is|are|gets?|shall|should|must|will) (?:replaced (?:by|with)|exchanged for)|(?:shall|should|must|will|needs? to|has to|have to) (?:be|have|get|become|look|open|slide|rise|sink|say)|"
                     r"gets?|looks?|has|have|is|are|says?|opens?|slides?|rises?|sinks?|stands?|needs?|requires?|can ?not|can't)\b|:", re.I)
START = re.compile(r"^\s*(?:(?:please|now|then|and|also)\s+)*(?:(?:make|build|hang|put|give|place|add|set|let|create|change|replace|turn|lock|unlock|bar|i want|i need|we need)\s+(?:me\s+|us\s+|in\s+|up\s+)?)?", re.I)
EVERY = re.compile(rf"\b(?:all|every|each)(?: of)?(?: (?:the|its|these|those))?(?P<how>(?: [\w-]+){{0,3}}?) {DOOR}\b|\b{DOOR} everywhere\b", re.I)
BETWEEN = re.compile(r"\b(?:in )?(?P<how>between)\s+(?P<what>(?:the\s+)?[\w'-]+(?:\s+(?!and\b)[\w'-]+){0,3}\s+and\s+(?:the\s+)?[\w'-]+(?:\s+(?!(?:is|are|with|and|has|have|shall|should|that|which|gets?|becomes?)\b)[\w'-]+){0,3})", re.I)
GOAL = re.compile(rf"\b(?P<how>that leads? (?:in)?to|which leads? (?:in)?to|leading (?:in)?to|(?:in )?between|in front of|next to|of|to|into|at|in|for|on|behind|beside|near|from|towards?|before)\s+"
                  rf"(?P<what>(?:(?:the|an?|my|our|his|her|their)\s+)?(?!(?:it|them|which|that)\b)[\w'-]+(?:\s+(?!(?:is|are|with|and|has|have|shall|should|must|that|which|gets?|becomes?|looks?|opens?|slides?|says?|locked|into|to|of|from|for|in|at)\b)[\w'-]+){{0,4}}"
                  rf"(?:\s+(?:of|to|in)\s+(?:the\s+)?[\w'-]+(?:\s+(?!(?:is|are|with|and|has|have|shall|should|that|which)\b)[\w'-]+){{0,2}})?)", re.I)
SPOT = re.compile(r"\b(?:at|near|by|on)\s+(?:x\s*=?\s*)?\(?\s*(\d{1,3}(?:\.\d+)?)\s*(?:,|/|\s)\s*(?:y\s*=?\s*)?(\d{1,3}(?:\.\d+)?)\s*\)?(?!\s*(?:hit|hp))", re.I)
SIDES = r"front|main|back|rear|side|outer|outside|inner|street|entrance|entry|first|last|north(?:ern|east|west)?|south(?:ern|east|west)?|east(?:ern)?|west(?:ern)?|left|right"


# "a prison with barred doors", "the doors are locked": all of them. "Heavy oak doors" are one doorway with two leaves
STATE = r"(?:locked|unlocked|barred|bolted|sealed|closed|trapped|cell|prison|jail)"
SO_ARE_ALL = re.compile(rf"\s*(?:with\s+)?(?:(?:the\s+)?(?:{STATE}(?:\s*,\s*(?:and\s+)?|\s+and\s+|\s+))+doors\b|the\s+doors\s+(?:are|stay|shall|should|must|will|have)\b)", re.I)
OF_ALL = re.compile(r"\b(?:trap ?doors|doors|gates)\s+(?:of|to|in)\s+(?:the|all|both|these|those)\s+(?:[\w'-]+\s+){0,3}?(?:[a-z]*(?:rooms|chambers|cells|houses|cottages|cabins|dormitories|offices|towers|tombs|crypts|cellars))\b", re.I)  # "the doors of the guest rooms"
COUNT = re.compile(rf"^(?P<before>\s*(?:(?:with|the|these|those|all|all the)\s+)?)(?!(?:a )?pair )(?P<many>{'|'.join(sorted(map(re.escape, naming.MORE), key=len, reverse=True))}|\d{{1,2}})\s+(?=(?:(?!(?:and|or|with|of|to|in|at|is|are)\b)[\w'-]+,?\s+){{0,5}}(?:trap ?doors|doors|gates|portcullis(?:es)?|hatches)\b)", re.I)  # "two locked iron doors". A pair of doors hangs in one doorway
NEXT = re.compile(rf"(?:[.;,]\s*(?:and\s+|but\s+)?|\s+and\s+)(?=(?:the|all|every|each)\s+(?:[\w'-]+\s+){{0,3}}{DOOR}\b(?:\s+(?:to|of|into|at|in|on|between|behind)\s[^,.;]*?)?\s+(?:is|are|becomes?|has|have|gets?|says?|opens?|leads?|slides?|looks?|shall|should|must|needs?|stands?|turns?|sinks?|rises?)\b)", re.I)


class Lock(NamedTuple):
    """What of a lock was said. locked: True, False or None if nobody spoke of it. dc: how hard it is, 0 if they didn't say. sure: only its key opens it. key: what the key is called, "" for none. who: who has it, or where it lies"""
    locked: bool | None = None
    dc: int = 0
    sure: bool = False
    key: str = ""
    who: str = ""


class Trap(NamedTuple):
    kind: str = ""   # "fire", or "" for any
    level: int = 0   # 0: they didn't say


class Wish(NamedTuple):
    which: tuple = ()         # ((how, words) such as ("to", "the cellar"),): the door that is meant. () for the one that players come in by
    every: bool | str = False  # "inside": all but the ones that lead out, if those shall be locked
    is_: str = ""             # how it looks now: "the iron door"
    plan: leaves.Plan | None = None  # None: it keeps its look
    lock: Lock = Lock()
    trap: Trap | None = None
    disarmed: bool = False
    text: str = ""            # what somebody hears who can't open it
    firm: bool = False        # nobody can break it
    hits: int = 0
    open: bool = False        # it stands open
    behind: str = ""          # what shall be behind it: "a wine cellar with barrels"
    unused: str = ""
    many: int = 1             # "two locked doors"


def apart(text):
    """-> [one sentence for each door]: "the front door is a red curtain, and the door to the cellar is locked" are two"""
    bare = QUOTED.sub(lambda hit: "_" * len(hit[0]), text)
    marks = [hit.span() for hit in NEXT.finditer(bare)]
    return [part.strip(" ,;.") + ("." if part.rstrip().endswith(".") else "") for part in (text[a:b] for a, b in zip([0, *(end for _, end in marks)], [*(start for start, _ in marks), len(text)])) if part.strip(" ,;.")]


def quotes_out(text):
    """-> (the sentence with the numbers of what stands in quotation marks, [those words])"""
    said = []

    def out(hit):
        said.append((hit[1] or hit[2]).strip())
        return f" quoted{'abcdefgh'[min(7, len(said) - 1)]} "
    return " ".join(QUOTED.sub(out, text).split()), said


def named_material(words):
    """The material that these words name, or "" """
    return next((phrase for _, _, phrase in paintbox.materials_in(words)), "")


def looks_like(words):
    """Whether they say how something looks: "dark oak", "iron bands", and not "the cellar" """
    plain = re.sub(r"^(?:(?:the|an?|my|our|old|new|heavy|thick|dark|light|pale|solid|rough|pure|plain)\s+)+", "", words.strip(), flags=re.I).lower()
    if any(pattern.search(plain) for kind, pattern in KINDS) or re.match(r"(?:light|magic|energy|force|bars|iron|planks?|panels?|boards?|glass|leaves)\b", plain):
        return True
    first = next(iter(sorted((a, b) for a, b, _ in [*paintbox.materials_in(plain), *paintbox.marks_in(plain)])), None)
    return bool(paintbox.is_look(plain)) or bool(first and first[0] == 0 and not re.search(r"\b(?:room|hall|cellar|tower|house|mine|bridge|garden|temple|gate|keep|forest|inn|tavern|shop|street|yard|quarter|chamber|cave|crypt)s?\b", plain))


def goals_out(text):
    """-> ([(how, words)] of the places in the sentence, the sentence without them)"""
    out, at = [], 0
    while hit := BETWEEN.search(text) or GOAL.search(text, at):
        what, end = hit["what"].strip(), hit.end()
        if len(words := what.split()) > 2 and paintbox.only_color(words[-1]):  # "make the door of the shop blue"
            what, end = " ".join(words[:-1]), hit.end() - len(words[-1]) - 1
        if re.fullmatch(r"(?:(?:the|an?)\s+)?(?:middle|top|front|door|lock|wall|floor|ground|ceiling|side|outside|inside|way|style|color|colour|key|same|least|once|all|day|night|level|it|them|pick|open|break|be|quoted\w)\b.*", what, re.I) or looks_like(what) or re.search(r"\bkey\b", what, re.I):
            at = hit.start("what")
            continue
        named = re.fullmatch(rf"(?:the\s+)?(.+?)\s+{DOOR}", what, re.I)  # "the key of the cellar door"
        named = named[1].lower() if named and hit["how"].lower() in ("of", "to", "for", "on", "at") else ""
        out.append(("side" if re.fullmatch(SIDES, named) else "called", named) if named else (hit["how"].lower(), what))
        text = f"{text[:hit.start()]} {text[end:]}"
        at = hit.start()
    return out, " ".join(text.split())


def which_one(text):
    """-> (the goals, whether all are meant, how it looks now, what is left of the sentence: how the door shall be)"""
    if first := START.match(text):
        text = text[first.end():]
        if re.search(r"\b(?:turn|change|replace)\b", first[0], re.I):  # "turn the wooden doors into iron ones"
            text = re.sub(r"\s(?:into|(?:with|by|to|for)(?=\s+an?\s))\s", " becomes ", text, count=1, flags=re.I)
        text += ("" if not (verb := re.search(r"\b(lock|unlock|bar)\b", first[0], re.I)) else " , unlocked" if verb[1].lower() == "unlock" else " , locked")
    text = re.sub(rf"^(\s*(?:the|all|every)\s(?:(?!\ban?\b)[^,.;])*?\b{DOOR}\b(?:(?!\b(?:an?|with|is|are|becomes?|has|have|gets?|looks?|opens?|leads?|needs?)\b)[^,.;])*?)(?<! in)(?<! at)(?<! to)(?<! of)(?<! on)(?<! by)(?<! near)(?<! beside)(?<! behind)\s+(?=an?\s)", r"\1 becomes ", text, count=1, flags=re.I)  # "make the door to the cellar an iron door"
    spot, text = cut(SPOT, text)
    every = EVERY.search(text)
    split = BECOMES.search(text)
    subject = text[:split.start()] if split else ""
    fixed = split and re.search(rf"\b(?:{DOOR}|curtain|web|barrier|one)\b", subject, re.I) and not re.match(r"\s*an?\s", subject, re.I) and "," not in subject
    if not fixed and re.match(rf"\s*(?:the|all|every|each)\s+(?:[\w'-]+\s+){{0,3}}{DOOR}\b", text, re.I) and (ends := re.search(r"[,;:]|\b(?:with|locked|unlocked|barred|trapped)\b", text)):  # "the door to the cellar, locked"
        fixed, subject, rest = True, text[:ends.start()], text[ends.start():]
    elif fixed:
        verb = split[0].lower()
        rest = text[split.end() if verb == ":" or re.search(r"become|into|replace|exchange|^gets?|look|^(?:is|are|has|have)$|\b(?:be|have|get)$", verb) else split.start():]
        rest = f"is {rest}" if verb in ("is", "are") or verb.endswith(" be") else f"with {rest}" if re.fullmatch(r"has|have|gets?|(?:shall|should|must|will|needs? to|has to|have to) (?:have|get)", verb) else rest
    else:
        rest = text
    goals, now, there = [], "", [("spot", f"{spot[1]}, {spot[2]}")] if spot else []
    if fixed:
        goals, left = goals_out(subject)
        left = re.sub(r"^\s*(?:the|all|every|each|this|that|my|our)\b(?: of)?(?: the)?\s*", "", left.strip(), flags=re.I)
        now = re.sub(rf"\b{DOOR}\b", " ", left, flags=re.I).strip()
        for side in re.findall(rf"\b(?:{SIDES})\b", now, re.I):
            goals.append(("side", side.lower()))
            now = re.sub(rf"\b{side}\b", " ", now).strip()
        if now and not (looks_like(now) or re.fullmatch(r"(?:wood(?:en)?|metal|stone|iron|steel|locked|closed|open|old|new|big|large|small|double|heavy)(?:\s+\w+)?", now, re.I)):  # "the cellar door"
            goals.append(("called", now))
            now = ""
        if every and every.start() > len(subject):
            every = None
    else:
        goals, rest = goals_out(rest)
        if hit := re.search(rf"\b({SIDES})\s+(?={DOOR}\b)", rest, re.I):
            goals.append(("side", hit[1].lower()))
            rest = f"{rest[:hit.start()]} {rest[hit.end():]}"
    return (*there, *goals), bool(every), now.lower(), " ".join(rest.split())


# ---- all of it ---------------------------------------------------------------------------------------------------------------------------
def cut(pattern, text, by=" "):
    """-> (the first hit or None, the text without it)"""
    hit = pattern.search(text)
    return hit, f"{text[:hit.start()]}{by}{text[hit.end():]}" if hit else text


def key_in(text):
    """-> (what the key is called or "", who has it, the sentence without that)"""
    called = who = ""
    if hit := HANDED.search(text):
        text = f"{text[:hit.start()]} , {hit['who'] or hit['who2']} has the {re.sub(r'^(?:the|its|an?)', '', hit['key'] or hit['key2'] or '', flags=re.I)} key {text[hit.end():]}"
    for pattern in (GIVEN, LIES, OPENS):
        if hit := pattern.search(text):
            if re.fullmatch(r"(?:which|that|it|who|the door)", hit.groupdict().get("who") or "", re.I):
                continue
            name = re.sub(r"^(?:(?:only|with|needs?|the|an?|its|and|but|by)\b\s*)+", "", (hit["key"] or "").strip(), flags=re.I)
            called = called if called and called != "key" else name
            whose, begin = (hit.groupdict().get("who") or "").strip(), hit.start()
            if pattern is GIVEN and (re.search(r"\b(?:to|of|in|at|for|from|into)\s+(?:the\s+)?$", text[:hit.start("who")], re.I) or re.search(rf"\b{DOOR}\b", whose, re.I)):  # "the door to the cellar has a brass key": the cellar has none
                whose, begin = "", hit.end("who")
            who = who or whose
            text = f"{text[:begin]} , {text[hit.end():]}"
            called = called or "key"
    if called and called != "key":
        called = f"{called} key"
    return called, who, " ".join(text.split())


def lock_in(text, key="", who="", sure=False):
    """-> (the Lock, the sentence without that). key, who, sure: what is known of it already"""
    more, text = cut(NO_PICK, text)
    sure = sure or bool(more)
    free, text = cut(FREE, text)
    hard, text = cut(HARD, text) if LOCKED.search(text) or key or re.search(r"\b(?:lock|pick|dc|difficulty)\b", text, re.I) else (None, text)
    shut = bool(LOCKED.search(text)) or bool(hard) or bool(key) or bool(sure)
    text = LOCKED.sub(" ", text)
    dc = int(hard[1] or hard[2] or HARDER[" ".join(hard[3].lower().split())]) if hard else 0
    return Lock(False if free else True if shut else None, min(dc, 250), bool(sure), key, who), re.sub(r"\b(?:to pick|locks?)\b", " ", text) if shut or free else text


def trap_in(text):
    """-> (the Trap or None, whether one shall go, the sentence without that)"""
    gone, text = cut(NO_TRAP, text)
    if gone:
        return None, True, text
    hit = next((hit for hit in TRAP.finditer(text) if not re.search(r"\bdoors?\b", hit[0], re.I)), None)
    if not hit:
        return None, False, text
    words = " ".join(filter(None, (hit["how"], hit["of"], hit["kind"]))).lower()
    level, words_ = LEVEL.search(text), [one for one in re.findall(r"[a-z-]+", words) if one not in ("a", "an", "some", "the", "is", "and", "with", "of", "cloud", "it")]
    strong = next((TRAPS[one] for one in words_ if one in TRAPS), 0)
    kind = next((one for one in words_ if one not in TRAPS), "")
    return Trap({"flames": "fire", "flame": "fire", "burning": "fire", "lightning": "electrical", "electric": "electrical", "cold": "frost", "ice": "frost", "poison": "gas", "poisonous": "gas", "spikes": "spike", "nets": "tangle", "net": "tangle",
                 "sound": "sonic", "magic": ""}.get(kind, kind), int(level[1]) if level else strong), False, LEVEL.sub(" ", f"{text[:hit.start()]} {text[hit.end():]}")


def plan_in(text, now="", quoted=()):
    """-> (the leaves.Plan of the words, or None if they say nothing about its look, what is left of them)"""
    said, more, look, trim_words = text, [], "", ""
    says, text = cut(re.compile(r"(?:[,;]?\s*(?:\b(?:and|with|that|which)\s+)*\b(?:(?:an?|the)\s+)?(?:sign|board|plate|words?|writing|text|inscription|name|letters)?\s*(?:on it\s+)?(?:(?:that|which)\s+)?(?:says?|reads?|saying|reading|with)?\s*)?quoted([a-h])", re.I), text)
    around = wall = ""
    for pattern in (AROUND, WALL):
        hit, rest = cut(pattern, text)
        if hit and looks_like(of := (hit.groupdict().get("of") or hit["look"]).strip()):
            around, wall, text = of if pattern is AROUND else around, of if pattern is WALL else wall, rest
    head = re.split(r"\b(?:with|that|which|whose|and)\b|[,;:]", text, maxsplit=1)[0]
    kind = next((kind for kind, pattern in KINDS if pattern.search(head)), None)
    way = None
    for name, pattern in WAYS:
        hit, text = cut(pattern, text)
        way = way or (name if hit else None)
    two, text = cut(TWO, text)
    one, text = cut(ONE, text)
    arch, text = cut(ARCH, text)
    if not kind:
        kind = next((kind for kind, pattern in KINDS if pattern.search(text) and kind not in ("roots", "bars", "web")), None)
    fine = bool(FINE.search(text))
    for name, pattern in MORE:
        if name in ("thorns", "leaves") and kind != "roots":
            continue
        hit, text = cut(pattern, text, " , " if name not in ("glass",) else " ")
        if hit:
            color = paintbox.only_color(re.sub(r"\b(?:an?|the|with|small|large|big|heavy)\b", " ", hit["look"] or "").strip())
            if name == "glass":
                more.append("stained glass" if "stained" in hit[0].lower() else f"{color} glass".strip())
                continue
            more.append(name)
            trim_words = trim_words or named_material(hit["look"] or "") or ("gold" if color == "golden" else f"{color} metal" if color else "")
    if kind == "hidden":
        import disguises
        import recipes
        behind = next((n for n in ("bookcase", "cabinet", "shelf", "barrel", "mirror", "statue", *disguises.OWN) if (n in recipes.SHAPES or n in disguises.OWN) and re.search(rf"\b{n}\b", re.sub(r"portrait|picture", "painting", re.sub(r"hearth|chimney", "fireplace", text.replace("bookshelf", "bookcase").replace("wardrobe", "cabinet"), flags=re.I), flags=re.I), re.I)), "bookcase")
        text = re.sub(r"\b(?:book ?shel(?:f|ves)|book ?cases?|cabinets?|wardrobes?|shel(?:f|ves)|barrels?|mirrors?|fireplaces?|hearths?|chimneys?|paintings?|portraits?|pictures?|looks? like|behind|disguised as|made to look like)\b", " ", text, flags=re.I)
    bare = text
    for _, pattern in KINDS:
        bare = pattern.sub(lambda hit: f" {' '.join(word for word in hit[0].split() if (named_material(word) or paintbox.only_color(word)) and not re.search(r'^(?:stones?|rocks?|glass|light)$', word))} ", bare)
    if kind in ("rolling",):
        bare = re.sub(r"\bstones?\b", " ", bare)
    bare = re.sub(rf"\b{DOOR}\b", " ", bare, flags=re.I)
    material = named_material(bare)
    stuff = paintbox.stuff(material).kind if material else ""
    if not kind:
        kind = "iron" if stuff == "metal" or re.search(r"\bvault\b", text, re.I) else "slab" if stuff in ("stone", "polished", "glass", "crystal") else "curtain" if stuff in ("cloth",) else "panels" if fine or any(one.endswith("glass") for one in more) else "planks"
    stand = {"metal": "gate", "stone": "wall", "cloth": "banner"}.get({"iron": "metal", "bars": "metal", "portcullis": "metal", "slab": "stone", "rolling": "stone", "curtain": "cloth", "veil": "cloth", "web": "cloth"}.get(kind, "wood"), "box")
    front, *rest = re.split(r"(?=\s*[,;:.]|\s\b(?:with|of|in|made|that|which|and|on|from|whose|has|covered|carved|engraved|decorated)\b)", f" {re.sub(r'^\s*(?:is|are|be)\b', '', bare)}", maxsplit=1)
    try:
        its = maker.understood(f"{front} {stand} {''.join(rest)}")
        main, trim, light, lit, patterns, fineness, unused = its.main, its.trim, its.light, its.lit, its.patterns, its.fine, its.unused
    except ValueError:
        main, trim, light, lit, patterns, fineness, unused = material, "", "", (), (), 1.0, re.sub(re.escape(material), " ", bare) if material else bare
    if kind in ("veil", "web"):  # it is only light, or only threads
        color = next(filter(None, (paintbox.only_color(word) for word in re.findall(r"[a-z]+", said.lower()) if word != "glowing")), "")
        main, trim = f"glowing {color} light" if color and kind == "veil" else f"{color} cloth" if color else "", ""
    unused = " ".join(re.sub(r"\b(?:is|are|be|a|an|the|with|and|or|of|on|in|that|which|to|as|at|by|for|has|have|but|so|from|door|gate|stained|made)\b", " ", QUIET.sub(" ", re.sub(r"[^\w' -]", " ", unused))).split())
    if says is not None and quoted:
        says = quoted["abcdefgh".index(says[1])]
    spoke = bool(material or main or trim or more or way or two or one or arch or patterns or around or wall or says or fine) or any(pattern.search(said) for _, pattern in KINDS) or bool(re.search(r"\b(?:planks?|boards?)\b", said, re.I))
    if not spoke:
        return None, unused
    if kind == "iron" and re.search(r"\bvault\b", said, re.I) and "wheel" not in more:
        more.append("wheel")
    if "handle" in more:
        more.remove("handle")
    if "studs" in patterns:
        more.append("studs")
    ways = leaves.KINDS[kind].ways
    if kind == "slab" and re.search(rf"\b{DOOR}\b", head, re.I):  # a slab sinks into the ground, and a door of stone turns
        ways = "turn", *(one for one in ways if one != "turn")
    if way and way not in ways:
        unused = f"{unused} {dict(turn='swings', aside='slides aside', down='sinks', up='rises', falls='falls open').get(way, way)}".strip()
        way = None
    if not arch and kind not in leaves.WALLED:  # it fills its doorway, so a wall can only be what is around it
        around, wall = around or wall, ""
    if says and kind in leaves.NO_SIGN:
        unused, says = f"{unused} the sign {says!r}".strip(), ""
    return leaves.Plan(kind, way or ways[0], 2 if two and not leaves.KINDS[kind].whole else 1 if one else 0, main, trim or trim_words, tuple(p for p in patterns if p != "frame" or kind in ("slab",)), light, tuple(lit), fineness, tuple(dict.fromkeys(more)), says or "",
                       behind if kind == "hidden" else "", around, bool(arch), wall), unused


def read(sentence):
    """-> the Wish of a sentence about one door"""
    text, quoted = quotes_out(str(sentence))
    if not text:
        raise ValueError('what: say how the door shall be, such as "a heavy oak door with iron bands, locked". Nothing was changed.')
    spoken, many = "", 1
    if counted := COUNT.match(text):
        many = int(counted["many"]) if counted["many"].isdigit() else naming.MORE[" ".join(counted["many"].lower().split())]
        text = counted["before"] + text[counted.end():]
    for n, words in enumerate(quoted):  # "it says 'Nobody is at home' when it is locked": that is heard, and stands on no sign
        mark = f"quoted{'abcdefgh'[min(7, n)]}"
        clause = next((part for part in re.split(r"[;]|\.(?=\s)|,(?=\s*(?:with|and)\b)", text) if mark in part), text)
        if SHUT.search(re.sub(r"quoted\w", " ", clause)) and not re.search(r"\b(?:sign|written|carved|board|plate|letters|inscription|engraved|painted)\b", clause, re.I):
            spoken = words
            heard = re.search(rf"[,;.]?\s*(?:\b(?:and|but|whoever|who|anybody|if|when|while)\b[^,;.]*?|\b(?:it|a voice|which|that)\b[^,;.]*?)?\b(?:says?|saying|hears?|answers?|whispers?|calls?|shouts?|reads?|is told|tells(?: \w+)?|with)?\s*:?\s*{mark}(?:\s*(?:when|if|while|as long as|to)\b[^,;.]*)?", text, re.I)
            text = f"{text[:heard.start()]} , {text[heard.end():]}" if heard else text.replace(mark, " ")
            if heard and LOCKED.search(heard[0]):
                text += " , locked"
    text = re.sub(r"\b(\w+)[- ](?:bound|shod|banded) (\w+)", r"\2 with \1 bands", re.sub(r"\bbones\b", "bone", re.sub(r"\bold (?:planks|boards|wood)\b", "old oak", text, flags=re.I), flags=re.I), flags=re.I)
    text = re.sub(rf"^((?:the|an?) (?:[\w'-]+ ){{0,3}}key) (?:to|for|of|opens) (the (?:[\w'-]+ ){{0,4}}?{DOOR}(?: (?:to|of) the [\w'-]+)?),? ((?:is|lies|hangs)\b.*)", r"\2, \1 \3", text, flags=re.I)  # "the key to the crypt door is in the desk"
    behind, text = cut(BEHIND, text)
    sure = bool(NO_PICK.search(text))
    key, who, text = key_in(text)  # first, or the door would be looked for "in the desk", where its key is
    goals, every, now, rest = which_one(text)
    every = every or many < 2 and bool(OF_ALL.search(text))
    lock, rest = lock_in(rest, key, who, sure)
    trap, gone, rest = trap_in(rest)
    firm, rest = cut(FIRM, rest)
    hits, rest = cut(HITS, rest)
    open_, rest = cut(OPEN, rest)
    plan, unused = plan_in(rest, now, quoted)
    if plan and not plan.leaves and not every and many < 2 and not re.search(rf"\b(?:the|these|those|some|both)\b[^,;]*\b(?:doors|gates)\b", text, re.I) and re.search(r"\b(?:doors|gates)\b", rest, re.I) and not leaves.KINDS[plan.kind].whole:  # "heavy oak doors": one doorway with two leaves
        plan = plan._replace(leaves=2)
    if not every and not goals and many < 2 and SO_ARE_ALL.match(str(sentence)):
        every, plan = "inside", plan and plan._replace(leaves=0)
    return Wish(goals, every, now, plan, lock, trap, gone, spoken, bool(firm), int(next(filter(None, hits.groups()))) if hits else 0, bool(open_), behind["what"].strip() if behind else "", unused, max(many, 1))
