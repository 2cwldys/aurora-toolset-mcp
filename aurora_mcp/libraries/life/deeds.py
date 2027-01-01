"""What people do in a wish, where they do it and what they have to say, and whether that is so: for demands.HEARS and demands.CHECKS. It reads what living.py and the conversations left in the files of the
module or of a preview. Whom and what the words mean, the other libraries tell (demands.MEANT)"""
import functools
import itertools
import math
import re
from typing import NamedTuple

import cages
import colortext
import company
import creatures
import demands
import dialogs
import doing
import furniture
import leftright
import mimes
import nearest
import plans
import roomsense
import reacted
import speaking
import terrain
import tilebook
import tilesense
import whereto
from demands import MISSING, THERE, WRONG, Demand
from shelf import bench

SHOWN = [said for line, said in doing.GESTURES.items() if line in ("*weeps*", "*shivers*", "*yawns*", "*coughs*", "*murmurs*", "*hums*", "*shouts*", "*growls*", "*barks*", "*howls*", "*bleats*", "*moos*", "*neighs*", "*clucks*", "*meows*", "*purrs*", "*{}*")]  # what is shown now and then, and heard as something that they do
DEED = re.compile(rf"\b(?:trains?|training|practi[cs]es?|drills?)(?=\s+with\s+(?:(?!(?:the|his|her|their|an?)\b)[\w-]+\s+){{0,2}}(?:{doing.BLADES})(?![\w'’-]))|\bplay(?:s|ing)?\s+(?:{doing.TOY}|with\s+(?:an?|the|his|her|their|some)\s+(?:[\w'’-]+\s+)??(?:marbles|blocks|puppets?))\b|" + r"\b(?:is|are)\s+(?:(?:badly|very|gravely|so|quite|only)\s+)?(?:sick|ill|wounded|hurt|injured)\b|\b(?:hold|giv|mak|deliver)(?:e?s|ing)\s+(?:(?:an?|the|his|her|their|long|short|solemn|fiery)\s+)*(?:speech(?:es)?|sermons?|lectures?|eulogy)\b|\barm[- ]?wrestl(?:es?|ing)\b|\b(?:quarrel|bicker|squabbl)(?:e?s|ing|e)?\b(?!\s+over\b)|"
                  rf"{doing.LIES_DEAD.pattern.replace('?P<one>', '?:')}|{doing.TIED.pattern.replace('?P<one>', '?:').replace('?P<to>', '?:')}|" + rf"\bmourn(?:s|ing)?(?:{doing.MOURNED})?|" + r"\bgiv(?:es?|ing)\s+(?:[a-z]+\s+)?(?:advice|directions|counsel)\b(?:\s+to\s+(?:(?:the|all|lost|young)\s+)?[a-z]+)?|\bkeep(?:s|ing)?\s+(?:watch|guard)\b|\b(?:sit|sleep|guard|patrol|dance|work|sweep|pray|kneel|read|play|sing|beg|rest|talk|speak(?=s?\s+(?:to|with)\b)|chat|gossip|haggle|bargain|flirt|listen|drink|eat|feast|serve|cook|walk|mend|repair|sell|watch|stand|wait|juggle|hammer|bake|tend|cheer|laugh|sway|pace"
                  r"|wander|roam|haunt|prowl|lurk|stroll|march|perform|worship|chant|celebrat|chop|clean|wash|rins|scrub|stir|argu|whisper|stagger|lean|squat|study)(?:e?s|ing|e)?\b|\b(?:sitting|begging|chatting|chopping|stirring|studies|lies?|lying)\b"
                  rf"|\b(?:{doing.CREEPS}|{doing.BLOCKS})"
                  rf"|\b(?:bring|fetch)(?:e?s|ing)?\s+{doing.ITS}{doing.BROUGHT}(?:\s+and\s+{doing.ITS}{doing.BROUGHT})?\b"
                  rf"|\b(?:{doing.forms(doing.HANDS)}|{doing.HANDS.replace(' ', '|')})(?=(?: up| down)? {doing.ITS}{doing.OBJECT}\b)|{doing.CROSSES.pattern.replace('?P<one>', '').replace('(?P<ing>ing)', 'ing')}|{doing.WATCHED.pattern.replace('?P<ends>', '?:')}|{'|'.join(said.pattern.replace('?P<one>', '?:').replace('?P<ing>', '?:').replace('?P<where>', '?:') for said, *_ in doing.STANDS_FOR)}|\b(?:hides?|hiding|lurks?|lurking|(?:sneak|creep|slink|prowl)(?:s|ing)?(?=\s+(?:in|at|by|behind|beside|near|among|around|between)\b)|linger(?:s|ing)?|loiter(?:s|ing)?|gather(?:s|ing)?(?=\s+(?:at|around|round|near|in|on|before|beside|by|behind)\b)|crouch(?:es|ing)?|flutter(?:s|ing)?|scurr(?:y|ies|ying)|fish(?:es|ing)|runs?|running|chas(?:es?|ing) (?:each other|one another))(?=\s+(?:{doing.WHERE}|among)\b)|\b(?:runs?|running|hurr(?:y|ies|ying)|limp(?:s|ing)?)(?=\s+to\s+(?:the|an?|his|her|their)\s+{doing.places()})|\b(?:{'|'.join(SHOWN)})(?![\w'-])|\bgraz(?:es?|ing)\b|\b(?:hides|lurks|crouches)(?=\s*(?:[,.;:!?\n]|$)|\s+(?:with|while|when|and|there|alone)\b)|(?<!\ba )(?<!\bthe )(?<!\bto )\b(?:{doing.VERBS['spar']})(?![\w'-])|(?<!\ba )(?<!\bthe )(?<!\bto )\b(?:knit|sew|weave|dig|spin|paint)s?(?=\s*(?:[,.;:!?\n]|$)|\s+(?:(?:{doing.WHERE}|and|while|outside|together|there)\b))|\bwarm(?:s|ing)? (?:his|her|their) (?:cold )?(?:hands|feet|fingers)\b|\b(?:writ(?:es?|ing) (?:[\w']+ ){{1,3}}down|tak(?:es?|ing) (?:the )?(?:minutes|notes))\b", re.I)
CROSSED = re.compile(rf"{doing.CROSSES.pattern}\s+(?:the|an?|their|his|her|its)\s+(?:(?!(?:and|who|that|while|with|in|on|at)\b)[\w'’-]+\s+)??(?!(?:and|who|that|while|with|in|on|at)\b)[\w'’-]+(?:\s+of\s+the\s+[\w'’-]+)?(?=\s*(?:$|[,.;:!?\n]|(?:and|who|that|while|with|in|on|at)\b))", re.I)
WATCHES_IT = re.compile(rf"{doing.WATCHED.pattern}\s+the\s+[a-z]+(?:\s+(?:in (?:complete |total )?silence|silently|quietly))?(?![\w'’-])", re.I)
FAR_FROM = re.compile(r"\s+from\s+(?:the |an? |his |her |their )?[\w'-]+(?:\s+[\w'-]+)?\s+to\s+(?:the |an? |his |her |their )?[\w'-]+(?:\s+and back)?|\s+(?:between)\s+(?:the )?[\w'-]+\s+and\s+(?:the )?[\w'-]+", re.I)
PLACE = re.compile(rf"(?:\s+in\s+(?:an?|the|their)\s+(?:row|line|circle|ring|queue|group))?\s+(?P<how>in\s+the\s+(?:shade|shadow)s?\s+of|{doing.OF_THE_ROAD}|{doing.WHERE}|among|{furniture.TO_A_SIDE})\s+(?!(?:an?|the)\s+(?:row|line|circle)\b)(?P<what>{doing.EDGE.pattern.replace('?P<of>', '?:')}|(?:(?:the|an?|his|her|its|their|each|every)\s+)?(?:(?:two|three|four|five|six|seven|eight|nine|ten|twelve|several|\d+)\s+(?=[\w'’-]+\s+(?!(?:and|or|who|that|which|with|in|on|at|by|near|from|to|of|while|for|is|are|because|since|so|as|until|when|if|but|where|whose)\b)[\w'’-]))?(?:(?:small|little|large|big|huge|low|high|tall|old|new|broken|rough|simple|round|long|narrow|wide)\s+(?=[\w'’-]+\s+[\w'’-]))?(?:(?!(?:and|or|who|that|with|in|on|at|by|near|from|to|while|for)\b)[\w'’-]+)(?:\s+(?!(?:and|or|who|that|which|with|in|on|at|by|near|from|to|of|while|for|is|are|because|since|so|as|until|when|if|but|where|whose)\b)[\w'’-]+)?)(?![\w'’-])", re.I)
AT_THEM = re.compile(r"\b(beside|behind|before|near|around|in front of|next to|one of|between) them(?=[\"\s,])", re.I)
CLOSE = re.compile(rf"\s+(?:{doing.TOGETHER}|in (?:complete |total )?silence(?![\w'’-]))", re.I)  # "stand in a circle"
BESIDE = re.compile(r"\s+(?:in front of|beside|next to|behind|near|around|before|opposite|with|to|at)\s*(?=\s(?:an?|the|his|her|their|two|three|four|five|six|seven|eight|nine|ten|twelve|some|\d+)\s|\s*[A-Z]|\s*$)")
FULL_OF = re.compile(r"\s+(?:full\s+)?of\s+(?!(?:the|his|her|its|their|them|an?|all|it)\b)(?:(?:fresh|hot|cold|dry|old|red|white|golden|dirty|clean)\s+)?[\w'’-]+", re.I)
OVER_WHAT = re.compile(r"\s+(?:about|over)\s+(?:(?:an?|the|his|her|their|its|some)\s+)?(?:[\w'’-]+\s+){0,2}?[\w'’-]+(?:\s+of\s+(?:(?:an?|the|his|her|their|its|some)\s+)?(?:[\w'’-]+\s+)??[\w'’-]+)?(?=\s*(?:$|[,.;:!?\n]|(?:and|while|at|in|on|by|beside|near|who|that|of)\b))", re.I)  # "haggles with a farmer over a pig", "over the price of a cow"
OBJECT = re.compile(r"\s+hide[- ]and[- ]seek\b|\s+(?:(?:the|an?|his|her|its|their|some)\s+)?(?:(?:hot|cold|warm|fresh|sweet|spiced|dark|white|red|green|old|new|big|small|long|short|heavy|golden|silver|wooden|hitching|good|fine|clean|dirty|thick|thin|stolen|roasted|rare|precious|ancient|dried|rotten|bubbling|boiling|steaming|simmering|herb(?=\s+beds?)|vegetable(?=\s+(?:beds?|patch))|flower(?=\s+beds?))\s+(?=[\w'’-]+)(?!(?:and|or|in|on|at)\b))*(?!(?:and|or|who|that|which|with|to|for|from|while|then|quietly|together|there|here)\b)(?!(?:" + doing.WHERE + r")\b)[\w'’-]+", re.I)
SOME = re.compile(rf"(?P<many>{demands.NUMBER.pattern})(?:\s+of\s+them)?(?=\s+(?:{doing.WHERE})\s)", re.I)
PART = re.compile(rf"(?<![\w'’-])(?P<many>one|{demands.NUMBER.pattern})\s+", re.I)
JUST_BEFORE = re.compile(rf"(?:{PART.pattern}(?:of\s+(?:them|these|those)\s+)?|(?<![\w'’-])(?P<next>an?\s+(?:second|third|fourth|fifth|sixth)(?:\s+one)?)\s+)$", re.I)
TURNED = re.compile(rf"(?:^|(?<=[.;,:!?\n])|\b(?:and|while|but)\b)\s*(?P<all>(?P<place>(?:{doing.WHERE}|among|between|{furniture.TO_A_SIDE})\s+(?:(?!\b(?:and|who|that|which)\b)[^.;,:!?\n]){{2,40}}?)\s+(?P<does>{DEED.pattern}))\s*$", re.I)  # "In the corner sits an old man"
LED = re.compile(rf"(?:^|(?<=[.;,:!?\n])|\b(?:and|while|but)\b)\s*(?P<all>(?P<place>(?:{furniture.NEXT_TO}|on|at|under|near|beside|behind|around|before|by|{furniture.TO_A_SIDE}|in\s+front\s+of|in(?=\s+the\s+(?:corner|middle|cent(?:er|re)|first|second|third|fourth|fifth|sixth|last|next|other)\b))\s+the\s+(?:[\w'’-]+\s+)?[\w'’-]+)(?:{furniture.OF_ITS_ROOM})?)\s*,?\s*$", re.I)  # "On the bridge two trolls wait"
TELLS = re.compile(r"\b(?:tells?|telling|speaks? of|talks? (?:of|about)|says? that|warns?|asks?(?: (?:(?:the |every )?(?:players?|visitors?|strangers?|guests?|travell?ers?)|(?:every|any)(?:body|one)))? for(?= (?:the|an?|their|his|her) " + demands.LET_IN + r"\b)|asks? for|(?:wants?|demands?)(?: to see| to hear)? (?:the|an?|their|his|her) " + demands.LET_IN + r"\b|complains?|explains?|confess(?:es)?|admits?|reveals?|whispers?(?= (?:to|that|of|about)\b)|suspects?|knows?(?= (?:of|about|that|what|which|when|where|how|who|why)\b)|(?:wants?|demands?)(?= [\w-]+ (?:gold|coins)\b))\b[^.;:!?\n]*", re.I)
ALL_TALK = re.compile(r"\b(?:(?:every ?(?:body|one)|all(?: of them)?|they(?: all)?|each(?: of them)?) (?:has|have|shall have|should have) (?:something|a line|lines) to say|(?:do |write |with |and |has |have )?(?:(?:their|some|his|her|the) )?(?:own )?dialogues?|conversations?)\b", re.I)
SHE = re.compile(r"(?:ess|woman|wife|mother|lady|queen|girl|sister|daughter|widow|maid|aunt|witch|bride)$", re.I)
TO_THEM = re.compile(r"(?:tells?|telling|warns?|asks?)\s+(?:(?!and\b)[\w'’-]+\s+){1,6}?(?:who|what|how|why|when|where|of|about|that)\b", re.I)  # "tells the children how the king lost his crown"
HIM = re.compile(r"\b(?:him|her)$", re.I)
TOWARDS = re.compile(rf"\b(?:{doing.WHERE}|with|to|for|of|from|over|after|serves?|guards?|watch(?:es)?)\s*$", re.I)  # before "the king" of "kneels before the king", who is not the next one to be spoken of
# what somebody may do in the files when the wish says this. A child that plays cheers, a guard who watches patrols
FITS = {"pray": ("pray", "worship"), "worship": ("pray", "worship"), "play": ("play", "cheer", "dance", "laugh"), "guard": ("guard", "patrol", "stand"), "stand": ("stand", "guard", "talk", "work", "drink", "cheer", "laugh", "beg", "play"),
        "talk": ("talk", "sit", "drink"), "drink": ("drink", "sit"), "work": ("work", "sweep"), "rest": ("rest", "sit", "sleep"), "beg": ("beg",), "spar": ("spar",), "patrol": ("patrol",)}
OTHERS = {"watch": "guard", "kneel": "pray", "sell": "stand", "lean": "stand", "hid": "stand", "lurk": "stand", "linger": "stand", "loiter": "stand", "gather": "stand", "crouch": "stand", "squat": "rest", "fish": "stand", "lie": "sleep", "serv": "work", "walk": "patrol", "march": "patrol", "stroll": "patrol", "chas": "patrol", "run": "patrol", "eat": "drink", "feast": "drink"}
SEATED = re.compile(r"\b(?:tables?|desks?|bars?|counters?|bench(?:es)?|chairs?|armchairs?|stools?|thrones?|pews?|couch(?:es)?|sofas?|beds?|saddles?)$", re.I)  # there one sits on something, and anywhere else on the ground
ON_WHICH = re.compile(r"\b(?:the|an?|his|her|their|its)\s+(?P<what>[a-z-]+)\s*,?\s+(?P<how>on|in|at|under|behind|beside|before)\s+(?:which|whom)\s+$", re.I)
REACH = {"near": 9, "around": 7, "round": 7, "in": 5, "by": 6, "before": 7}  # meters. For all else NEAR
NEAR = 5
WRITE = "Write that talk yourself, with write_conversation and speaker=\"{who}\"{more}"
# What happened to somebody before they stood there: nothing shows it but what they say. The words for it, and others that say the same
PAST = {r"fled|escaped|got away|ran away": r"\b(?:fled|flee\w*|ran|run\w*|escap\w+|got (?:away|out))\b", r"survived": r"\b(?:surviv\w+|alive|lived)\b", r"lost (?:\w+ )?\w+": r"\b(?:lost|lose|gone)\b", r"(?:was|were) (?:robbed|attacked|betrayed|cursed|captured)": r"\b(?:rob\w*|stole\w*|attack\w*|betray\w*|curs\w+|captur\w+|caught)\b"}
WITH_THEM = re.compile(rf"(?:\s+(?:with|in)\s+(?:(?!\b(?:who|that|which)\b|\b(?:{DEED.pattern}))[^.,;:!?\n])+?)?\s*,?\s+(?=(?P<does>)(?!(?:and|or|but|who|that|which|with|in|on|at|of|from|while|where)\b)[a-z]+s?\b)", re.I)
HAPPENED = re.compile(rf"\bwho\s+(?:(?:had|have|has|just|barely)\s+)*(?:{'|'.join(PAST)})\b", re.I)
CHOICE = re.compile(r"\b(?:the |a )?players? (?!(?:may|can|could)(?: not| never)? rest\b)(?:may|can|could|shall|should|must|has to|have to|is able to|decides?|chooses?)\b[^.;:!?\n]*|\b(?:the )?[\w-]+ (?:lets?|frees?|spares?|pardons?|helps?|gives?)\b[^.;:!?\n]*\bor not\b", re.I)
SMALL_TALK = re.compile(r"(?:tells?|telling|speaks?|talks?|says?|warns?|asks?|begs?|the|an?|of|about|that|who|what|for|player|players|them|him|her|his|their|its|is|are|was|were|and|to|from|in|on|at|never|came|has|have|with|happened|explains?|complains?|me|you|us|how|why|where|not|or|lets?|may|can|could|shall|should|must|gives?|if|whether|but|this|than|then|there|whose|because|they|she|once)$", re.I)


# What a sentence goes on with: "Berta, a baker in a white apron, yawns", "a boy who whistles". Only where a verb can stand
THEN_DOES = re.compile(r"(?:^|(?<=[,;:])|\b(?:and|who|that|then|while|he|she|also|always|often|never|quietly|slowly|loudly|happily|sadly))?\s*\b(?!(?:is|has|was|wears|holds|carries|does|says|this|his|hers|its|yes|as|us|unless|always|perhaps|sells|gives|asks|wants|needs|likes|loves|hates|knows|lives)\b)(?P<verb>[a-z]{2,}s)\b(?!['’])")


@functools.lru_cache(maxsize=512)
def as_made(clause):
    """What make_person makes of "yawns", "pours beer" or "milks the cow": a word for does(), such as "work" or "*yawns*". "" if it means nothing there. So a wish hears whatever can be made, and not what stands in a second list"""
    rest, its = doing.understood(clause)
    if re.sub(r"\b(?:the|an?|and|there|here|it|again)\b|\W", "", rest):
        return ""
    act = its.day or its.night
    return act.do if act and act.do else its.says[0] if its.says else ""


SAID = re.compile(rf"[\s,:]*(?:{dialogs.QUOTED})")


class Again(NamedTuple):
    """Somebody is spoken of once more: their first words, and where they stand now"""
    words: str
    end: int
    start: int


# ---- hearing ------------------------------------------------------------------------------------------------------
def spoken_of(wish, so_far):
    """[(a person's demand, where the words about them end)]: up to the next one, or to the end of the sentence"""
    folk = with_their_kind([one for one in so_far if one.kind == "person" and one.many])
    taken, out = [(one.start, one.end) for one in so_far if one.kind == "person"], []
    for one in folk[:]:  # "The harbor master tells of a ship", three sentences later. And of "the smith Borin" both, "the smith" and "Borin"
        noun, *name = demands.known_as(one)
        for hit in re.finditer(rf"\b(?:the|his|her|their)\s+(?:[\w-]+\s+)?{re.escape(furniture.one_of(noun))}s?\b(?!['’])" + (rf"|(?-i:\b{re.escape(name[0])}\b)(?!['’])" if name else ""), wish[one.end:], re.I):
            start, end = one.end + hit.start(), one.end + hit.end()
            if all(end <= a or start >= b for a, b in taken):
                taken.append((start, end))
                folk.append(Again(one.words, end, start))
    for hit in OF_THEM.finditer(wish):  # "Three monks kneel in the hall. One of them sleeps"
        if before := [one for one in folk if isinstance(one, Demand) and one.many > 1 and one.start < hit.start()]:
            folk.append(Again(before[-1].words, hit.end(), hit.start()))
    folk.sort(key=lambda one: one.start)
    for hit in HE.finditer(wish):  # "A bard sits by the fire. He plays the lute"
        if (one := who_is(hit[0].lower(), wish, folk, hit.start())) and all(hit.end() <= a or hit.start() >= b for a, b in taken):
            folk.append(Again(one.words, hit.end(), hit.start()))
    turned = {one.start: hit.start("all") for one in folk if isinstance(one, Demand) and (hit := TURNED.search(wish[:one.start]))}  # "Beside the king stand two guards": they stand, and not the king
    folk = sorted((one for one in folk if isinstance(one, Demand) or not any(begins <= one.start < start for start, begins in turned.items())), key=lambda one: one.start)
    ends, gets = dialogs.sentence_ends(wish), whereto.those_who_get(wish)  # "a mother tells her son a story and stirs the soup": it is the mother who stirs
    for one in folk:
        till = min((start for start, _ in ends if start >= one.end), default=len(wish))  # "Four guards: two at the door" goes on
        if later := [turned.get(other.start, other.start) for other in folk if one.end <= other.start < till and not TOWARDS.search(wish[one.end:other.start]) and not any(a <= other.start < b for a, b in gets)]:
            till = min(later)
        if isinstance(one, Demand) and (does := WITH_THEM.match(wish, one.end, till)) and (before := demands.behind_by(wish, [other for other in folk if other.start <= one.start])):  # "a chest guarded by two skeletons stands in the crypt": it is the chest that stands there
            if before[0]:
                out.append((Again(before[0].words, does.end(), does.end()), demands.its_end(wish, does.end(), till)))
            till = does.start("does")
        out.append((one, demands.its_end(wish, one.end, till)))
    return out


def with_their_kind(folk):
    """ "Three wolves and a bigger one": it is a bigger wolf, whoever asks who does something or who "he" is"""
    out = []
    for one in folk:
        kind = re.search(r"[\w'’-]+$", out[-1].words) if out and re.search(r"(?<!^another)\sone$", one.words, re.I) else None  # "another one" is "another", and the call for them says who that is
        out.append(one._replace(words=f"{one.words[:-3]}{furniture.one_of(kind[0].lower())}") if kind else one)
    return out


OF_THEM = re.compile(rf"(?:^|(?<=[.;!?\n]\s)|(?<=\n))(?P<many>one|{demands.NUMBER.pattern})\s+of\s+(?:them|these|those)(?=\s+[a-z])", re.I)
HE = re.compile(r"(?<![\w'’-])(?<!\bthat )(?<!\bbecause )(?<!\bif )(?<!\bwhen )(?<!\buntil )(?<!\bwhether )(?<!\bwhat )(?<!\bhow )(?<!\bwhere )(?<!\bwhy )(?<!\bbefore )(?<!\bafter )(?<!\bthan )(?<!\bas )(?<!\bso )(?:he|she|they)(?=\s+[a-z])", re.I)
A_MAN = re.compile(r"(?:\bm[ae]n|king|lord|\bboys?|father|\bsons?|brothers?|husbands?|grooms?|monks?|uncles?)$", re.I)


def who_is(he, wish, folk, at):
    """Whom "he", "she" or "they" means: the first one who fits in the last sentence that has one, for of him it was told"""
    fits = [one for one in folk if one.start < at and (he == "they") == (getattr(one, "many", 0) > 1 if isinstance(one, Demand) else not one_of_them(one, folk))
            and not (he == "he" and SHE.search(one.words) or he == "she" and A_MAN.search(one.words) or he != "they" and ANIMAL.search(one.words))]
    if not fits:
        return None
    begin = max((end for _, end in dialogs.sentence_ends(wish) if end <= fits[-1].start), default=0)
    fits = [one for one in fits if one.start >= begin]
    return next((one for one in fits if he != "they" and (SHE if he == "she" else A_MAN).search(one.words)), fits[0])  # of a miner and a queen "she" is the queen


def one_of_them(again, folk):
    """Whether somebody who is spoken of once more is a single one"""
    return next((one.many == 1 for one in folk if isinstance(one, Demand) and one.words == again.words), True)


IT = re.compile(r"\bit\s+(?=[a-z]+s\b)", re.I)
HOME = re.compile(r"huts?|houses?|homes?|cottages?|cabins?|farmhouses?|barns?|(?:wind|water)?mills?|shacks?|manors?|inns?|taverns?|towers?|lighthouses?|smithy", re.I)
ANIMAL = re.compile(r"\b(?:wolf|dog|cat|horse|bear|dragon|spider|rat|raven|crow|goat|sheep|cow|pig|bird|snake|lion|tiger|panther|boar|deer|ox|hound|beast|monster|creature|troll|golem|ghost)$", re.I)
WHEN = re.compile(r"(?:^|[.;!?\n]|,|\band)\s*(?:(?P<day>by day|during the day|in the (?:morning|afternoon)|every (?:day|morning))|(?P<night>at night|by night|in the evenings?|every (?:night|evening)|after dark|at (?:dusk|midnight)))\s*,?\s+(?:(?:the|his|her|their)\s|(?!An?\s)[A-ZÀ-Þ]|(?:he|she|they|everybody|everyone|all)\s)[^.;!?\n]*$")

BY_TIME = re.compile(rf"(?:^|\s+)(?:(?P<day>{doing.DAY})|(?P<night>{doing.NIGHT}))(?![\w'’-])", re.I)  # "stands at the gate by day"


def when(wish, start):
    """(where it begins, " at night") for the deed there, if its sentence begins with the time: "In the evening Tobin sleeps in the hut" doesn't take his day from him"""
    said = WHEN.search(re.sub(r"\b(?:In the|At|By|Every|During|After)\b", lambda hit: hit[0].lower(), wish[:start]))
    return (said.start("day" if said["day"] else "night"), " by day" if said["day"] else " at night") if said else (-1, "")


# "a cook at the stove", "two guards beside the door", "a king on the throne": without any verb, but where they are is said all the same
ONLY_THERE = re.compile(r"\s+(?P<how>at|on|by|beside|behind|before|near|under|next to|in front of|in(?=\s+(?:the|an?)\s+(?:[\w'’-]+\s+)?(?:corner|middle|cent(?:er|re))\b))\s+(?:the|an?|his|her|their|one)\s+"
                        r"(?!(?:way|time|hour|light|hand|name|order|moment|beginning|run|hunt|lookout|ready|age|cost|mercy|command|request|verge|brink|edge of|other|same|first|second|third|next|last|morning|evening|night|day|afternoon|weekend|feet|foot|side|back|head|heels|own|end|(?:[\w'’-]+\s+)?(?:stalls?|booths?|counters?))\b)[a-z]", re.I)  # what stands on a stall and behind it, wares.py knows


AT_HIS_FEET = re.compile(r"\s*,?\s+(?P<at>at\s+(?:his|her)\s+(?:feet|side))\b", re.I)  # "a king on the throne, a jester at his feet"


SO_MANY_GROUPS = re.compile(rf"in\s+(?P<many>{demands.NUMBER.pattern})\s+(?:groups|bands|parts|halves|teams)", re.I)  # "ten orcs in three groups: four sleep, three ..."


def verbs_until(wish, start, till):
    """[a match of DEED] before till. Of "brushes a horse" the horse is the next somebody, and what cuts the wish there no longer sees that something is brushed"""
    return [hit for _, hit in sorted({hit.start(): hit for hit in (*DEED.finditer(wish, start, till), *DEED.finditer(wish, start)) if hit.start() < till}.items())]


def with_place(call, words):
    """The call, and as another way what it needs: nobody can stand beside a throne that isn't there"""
    place = PLACE.search(doing.tied(BY_TIME.sub("", words), False))
    what = re.sub(rf"^{demands.FIRST}\s+", "", place["what"], flags=re.I) if place else ""
    if what and place["how"].lower() in ("in", "inside") and HOME.fullmatch(what) and (who := re.search(r'who="((?:[A-ZÀ-Þ][\w-]+ )+)?', call)):  # "Tobin sleeps in the hut": the one outside has a door, and nothing behind it yet
        name = f"{who[1].strip()}'s {what.title()}" if who[1] else what.title()
        return f'{call}\nnew_area(name="{name}", inside_of="AREA > {what}"), then {call}'
    return f"{call}\nfurnish(area=\"AREA\", what=\"{with_a(what)}\") if it isn't there yet, then {call}" if what and furniture.spans(what.lower()) else call


def with_a(what):
    return what if furniture.one_of(what) != what else f"{'an' if what[0].lower() in 'aeiou' else 'a'} {what}"


def hears(wish, so_far=()):
    out, folk = [], spoken_of(wish, so_far)
    taken = [(one.start, one.end) for one in so_far if one.kind == "looks" or one.kind == "mood" and not demands.TOLD_OF.search(wish[:one.start])]  # "tells of the storm": there is none
    free = lambda start, end: all(end <= a or start >= b for a, b in taken)

    def add(start, end, kind, about, many=1, how="", sure=False):
        end = start + len(re.sub(r"(?:[\s,]|\b(?:and|but|while|then|or|(?:for|before|to)\s+(?:an?|the)))+$", "", wish[start:end], flags=re.I))
        if kind == "doing" and (home := re.match(r"\s+home(?:wards?)?(?=\s*(?:[.,;:!?\n]|$)|\s+(?:and|while|through|along|from|in)\b)", wish[end:], re.I)):
            end += home.end()  # "a hunter drags a deer home"
        how = re.sub(r'\s+(?:for|before|to)\s+(?:an?|the)(?=")', "", how)  # "performs for a crowd": the crowd are people of their own
        end = furniture.whole_name(wish, start, end) if kind == "doing" else end
        if kind == "doing" and not free(start, end) and (name := re.search(r"\s+(?:called|named)\b", wish[start:end])):  # "drinks in a tavern called the Rusty Anchor": its name is heard already
            end = start + name.start()
        if end > start and (free(start, end) or sure and all(a >= start or b <= start for a, b in taken)):
            taken.append((start, end))
            if kind == "doing" and AT_THEM.search(how) and (they := who_is("they", wish, [one for one, _ in folk if one.words != about], start)):  # "a priest prays beside them": nobody is called "them"
                how = AT_THEM.sub(rf"\1 {demands.the_one(they.words)}", how)
            out.append(Demand(wish[start:end], kind, many, about, start, how=how))

    of_others = lambda one, at: any(one.start < other.start and wish[other.end:at].strip().lower() in ("who", "that") for other in so_far if other.kind == "person" and other.end <= at)
    for one, till in folk:
        who, about, whole = demands.the_one(one.words), one.words, ""  # they stand there already when this is asked for
        if re.fullmatch(r"the (?:more|others)", who) and (said := re.search(r'who="[\w\'’-]+ ([\w\'’-]+)', getattr(one, "how", ""))):
            who, about, whole = f"the {said[1]}", f"{one.words.split()[0]} {said[1]}", one.how  # "Ten more" are ten more villagers, and nobody is called More
        if one.words.lower() == "another one":  # and "the one" would be nobody
            whole = getattr(one, "how", "")
        if isinstance(one, Again) and OF_THEM.match(wish, one.start):  # the call for all of them says what each part does
            whole = next((other.how for other in so_far if other.kind == "person" and other.words == one.words), "")
        begin = lambda at: one.start if isinstance(one, Again) and not wish[one.end:at].strip() else at  # with their name, which nobody else hears a second time
        if isinstance(one, Demand) and (hit := TURNED.search(wish[:one.start]) or LED.search(wish[:one.start])) and (hit["place"].lower() in one.how.lower() or re.search(r"\s(?:him|her)$", hit["place"], re.I) or AT_HIS_FEET.fullmatch(f" {hit['place']}") and " beside " in one.how) and not any(hit.start("all") < other.end and other.start < one.start for other in so_far if other.kind in ("person", "talk", "quest")):
            add(*hit.span("all"), "doing", about, 1, one.how)
        if isinstance(one, Demand) and (hit := whereto.by_whom(wish, one.start)):
            add(*hit.span("all"), "doing", about, one.many, one.how)
        for hit in HAPPENED.finditer(wish, one.end, till):
            add(hit.start(), hit.end(), "talk", one.words, 1, WRITE.format(who=who, more=f", where they say that they {re.sub(r'^who ', '', hit[0], flags=re.I)}"))
        for hit in whereto.TOLD_TO.finditer(wish, one.end):  # "tells the children a story": the children are the next to be spoken of, and still a part of what this one does
            if hit.start() < till and not re.match(r"\s+(?:of|about|how|why|when|where|who|that)\b", wish[hit.end():], re.I):  # "a story of the sea" is one that a player can hear, too
                place = PLACE.match(wish, hit.end())  # ".. a story at the bar"
                add(begin(hit.start()), place.end() if place else hit.end(), "doing", about, getattr(one, "many", 1), with_place(f'make_person(area="AREA", who="{who} {hit[0]}{place[0] if place else ""}")', place[0] if place else ""), sure=True)
        for hit in doing.given_to(wish, one.end):
            if hit.start() < till:
                add(begin(hit.start()), hit.end(), "doing", about, getattr(one, "many", 1), f'make_person(area="AREA", who="{who} {hit[0]}")', sure=True)
        for hit in TELLS.finditer(wish, one.end, till):
            end = hit.end()
            if end == till and (re.search(r"\b(?:who|what|how|why|when|where|of|about|that|the (?:way|day|night|time))\s*$", hit[0], re.I) or TO_THEM.match(wish, hit.start())):  # "knows who the murderer was": he is part of what is known
                end = till + len(re.match(r"[^,.;:!?\n]*", wish[till:])[0])
            add(begin(hit.start()), end, "talk", one.words, 1, WRITE.format(who=who, more=""))
        if isinstance(one, Demand) and not demands.TOLD_OF.search(wish[:one.start]) and ONLY_THERE.match(wish, one.end, till) and (place := PLACE.match(wish, one.end, till)):
            add(place.start("how"), place.end(), "doing", about, one.many, with_place(f'make_person(area="AREA", who="{who} {"sit" if place["how"].lower() == "on" and SEATED.search(place["what"]) else "stand"}{"s" * (one.many == 1)}{place[0]}")', place[0]))
        if groups := re.compile(rf"\s+(?P<all>{SO_MANY_GROUPS.pattern})", re.I).match(wish, one.end, till):
            add(*groups.span("all"), "doing", about, getattr(one, "many", 1), getattr(one, "how", ""))
        lord = next((other.words for other, ends in reversed(folk) if other.start < one.start and other.words != one.words and (other.many if isinstance(other, Demand) else 1) == 1 and not ((at := AT_HIS_FEET.search(wish, other.end, ends)) and not any(other.end < third.start < at.start() for third, _ in folk))), None)  # "a jester at his feet. A dog sleeps at his feet": both lie at the king's
        if (at := AT_HIS_FEET.match(wish, one.end, till)) and (other := lord):
            add(at.start("at"), at.end(), "doing", about, getattr(one, "many", 1), f'make_person(area="AREA", who="{who} beside {demands.the_one(other)}")')
        for hit in SOME.finditer(wish, one.end, till):
            if place := PLACE.match(wish, hit.end(), till):
                add(hit.start(), place.end(), "doing", one.words, demands.number(hit["many"], "x"), with_place(f'make_person(area="AREA", who="{hit["many"]} of {who} stand{place[0]}")', place[0]))
        for hit in furniture.books_held(wish, one.end, till):
            some = JUST_BEFORE.search(wish, one.end, hit.start()) or OF_THEM.match(wish, one.start)  # ".. kneel there, and one of them holds a book"
            add(begin(some.start(some.lastgroup if some.lastgroup else "many") if some else hit.start()), hit.end(), "doing", about, (1 if some.lastgroup == "next" else demands.number(some["many"], "x")) if some else getattr(one, "many", 1), whole or getattr(one, "how", "") or f'make_person(area="AREA", who="{who} {hit[0]}")')
        for hit in mimes.found(wish, one.end, till):  # "cuts purses", "pours hot cider": no movement shows it, but a line above the head
            if (hit.phrase or not DEED.match(wish, hit.start)) and not any(other.start <= hit.start < other.end for other in so_far if other.kind in ("quest", "person", "talk")):
                end = place.end() if (place := PLACE.match(wish, hit.end, till)) else hit.end
                end = time.end() if (time := BY_TIME.match(wish, end, till)) else end
                if of_others(one, hit.start):  # "two boys watch a knight who polishes his armor"
                    continue
                some = JUST_BEFORE.search(wish, one.end, hit.start)
                add(some.start(some.lastgroup) if some else begin(hit.start), end, "doing", about, (1 if some.lastgroup == "next" else demands.number(some["many"], "x")) if some else getattr(one, "many", 1), whole or with_place(f'make_person(area="AREA", who="{who} {wish[hit.start:end]}")', wish[hit.end:end]))
        for hit in verbs_until(wish, one.end, till):
            if any(other.start <= hit.start() < other.end for other in so_far if other.kind == "quest"):
                continue  # "begs the player to find her son" is the quest, and nothing that she does besides
            if re.search(r"\b(?:never|no\s+longer|cannot|can't|doesn't|don't|won't)\s+$", wish[:hit.start()], re.I):
                continue  # "an old keeper who never sleeps" lay in his bed
            if of_others(one, hit.start()):
                continue  # "the teacher speaks to six pupils who sit at desks": it is they who sit
            if re.search(r"\b(?:on|in|at|under|behind|beside|before)\s+which\s+(?:an?|the|two|three|his|her|their)\s[^,.;:!?\n]*$", wish[one.end:hit.start()], re.I):
                continue  # "a merchant opens a chest, in which a sword lies": it isn't the merchant
            if re.search(doing.A_NOUN, wish[:hit.start()], re.I) or re.match(r"\s+of\b", wish[hit.end():]) and not re.search(r"(?:s|ing)$", hit[0], re.I) or any(other.start <= hit.start() < other.end for other in so_far if other.kind in ("person", "thing", "room")):
                continue
            if re.fullmatch(demands.STANDS, hit[0], re.I) and any(other.kind == "person" and other.start > hit.start() and not wish[hit.end():other.start].strip() for other in so_far):
                continue  # "Two monks kneel before the altar, on which lies a sailor": it is he who lies
            end, before = hit.end(), ""
            if said := SAID.match(wish, end):  # "shouts 'Halt! Who goes there?'"
                end = said.end()
            elif (near := BESIDE.match(wish, end, till)) and (mate := next((other for other in so_far if other.kind == "person" and near.end() <= other.start <= near.end() + 1), None)):  # "stand in front of a priest": he is somebody himself
                before = f" {near[0].strip()} {demands.the_one(mate.words)}"
            elif over := CROSSED.match(wish, hit.start(), till) or WATCHES_IT.match(wish, hit.start(), till):  # "crosses the dunes": what comes behind is where they are
                end = over.end()
            elif way := FAR_FROM.match(wish, end, till):
                end = way.end()
            elif act_of(hit[0]) == "talk" and (over := OVER_WHAT.match(wish, end, till)):  # "argue about water": what it is about
                end = over.end()
                if place := PLACE.match(wish, end, till):
                    end = place.end()
            elif (way := doing.to_there().match(wish, hit.start())) and way.end() <= till:
                end = way.end()
            else:
                if act_of(hit[0]) == "spar" and (arms := doing.FOUGHT_WITH.match(wish, end, till)) and free(end, arms.end()):  # else "with axes" is what they have in hand already
                    end = arms.end()
                if row := doing.IN_A_ROW.match(wish, end, till) or CLOSE.match(wish, end, till):
                    end = row.end()
                elif not PLACE.match(wish, end, till) and (what := OBJECT.match(wish, end, till)):
                    end = what.end()
                    if full_of := FULL_OF.match(wish, end, till):  # "a sack of flour" is one thing, and where it is carried comes behind
                        end = full_of.end()
                    if onto := re.compile(r"\s+(?:onto|into)\s+(?:the|an?|his|her|its|their)\s+(?:[\w'’-]+\s+)?[\w'’-]+(?=\s*(?:$|[,.;:!?\n]|(?:and|while|at|in|on|beside|near)\b))", re.I).match(wish, end, till):  # "haul sacks onto a cart"
                        end = onto.end()
                if time := BY_TIME.match(wish, end, till):
                    end = time.end()
                if place := PLACE.match(wish, end, till) or re.compile(r"\s+for\s+[\w'’-]+").match(wish, end, till):  # "begs for water"
                    end = place.end()
                    if tail := CORNER_ON.match(wish, end, till):
                        end = tail.end()
                if time := not time and BY_TIME.match(wish, end, till):
                    end = time.end()
            what, end = wish[hit.start():end] + before, mate.end if before else end
            if before and (over := OVER_WHAT.match(wish, end)):
                what, end = what + over[0], over.end()
            what, begins = (f"{what}{(said := when(wish, hit.start()))[1]}", said[0])
            if end == hit.end() and (which := ON_WHICH.search(wish[:one.start])) and not wish[one.end:hit.start()].strip():  # "the altar, on which a sailor lies"
                what = f"{what} {which['how'].lower()} the {which['what']}"
            if lord:
                what = AT_HIS_FEET.sub(f" beside {demands.the_one(lord)}", what)
            if (him := HIM.search(what)) and (other := next((other.words for other, _ in reversed(folk) if other.start < one.start and other.words != one.words and (other.many if isinstance(other, Demand) else 1) == 1), None)):
                what = what[:him.start()] + demands.the_one(other)  # "next to Tobin", and not "next to the shepherd is Tobin"
            some = JUST_BEFORE.search(wish, one.end, hit.start())  # "four guard the entrance" of the twelve: so many do it, and no more
            add(some.start(some.lastgroup) if some else begins if begins >= 0 and isinstance(one, Again) and free(begins, one.start) else begin(hit.start()), end, "doing", about, 1, whole or with_place(f'make_person(area="AREA", who="{who} {what}")', what))
        for hit in THEN_DOES.finditer(wish, one.end, till):
            at = hit.start("verb")
            if re.match(r"bows\b", wish[at:], re.I) and re.search(r"(?:swords?|spears?|arrows?|axes|daggers?|knives|shields?|clubs?|maces?|staffs|staves)\s*,?\s*(?:(?:and|or)\s+)?$", wish[:at], re.I):  # "swords, spears, bows"
                continue
            if of_others(one, at):  # "villagers listen to a bard who plays the lute"
                continue
            if (hit.start() > one.end or wish[one.end:at].strip()) and not re.search(r"(?:[,;:]|\b(?:and|who|that|then|while|he|she|\w+ly|also|always|often))\s*$", wish[:at]) or any(it.start <= at < it.end for it in out) or any(other.start <= at < other.end for other in so_far if other.kind not in ("thing", "looks", "doing", "talk")):
                continue
            stop = re.search(r"[.;:!?\n]|,|\s+(?:and|but|while|who|when|until)\b|$", dialogs.quiet(wish)[at:till]).start() + at
            if as_made(wish[at:stop]):
                end = min([stop, *(other.start for other in so_far if at < other.start < stop and other.kind == "person")])
                add(begin(at), end, "doing", about, 1, whole or with_place(f'make_person(area="AREA", who="{who} {wish[at:stop]}")', wish[at:stop]), sure=True)  # "sews a dress" wears none
    for hit in re.finditer(rf"\b(?P<who>he|she)\s+(?P<tells>{TELLS.pattern})", wish, re.I):  # "When one brings him the news, he tells the way he was robbed": nobody is named in the whole sentence
        if before := [one for one, _ in folk if one.start < hit.start() and getattr(one, "many", 1) == 1 and not re.search(r"\bones?$", one.words, re.I) and bool(SHE.search(one.words)) == (hit["who"].lower() == "she")]:
            who = demands.the_one(before[-1].words)
            add(*hit.span("tells"), "talk", before[-1].words, 1, WRITE.format(who=who, more=""))
    for hit in IT.finditer(wish):  # "the wolf that takes a lamb every night: .. and it lurks at the edge of the wood"
        if (before := [one for one, _ in folk if one.start < hit.start() and isinstance(one, Demand)]) and before[-1].many == 1 and ANIMAL.search(before[-1].words) and (deed_ := DEED.match(wish, hit.end())):
            place = PLACE.match(wish, deed_.end())
            end = place.end() if place else deed_.end()
            end += len(re.match(r"(?:\s+of\s+(?:the|an?)\s+[\w'’-]+)?", wish[end:])[0]) if place else 0
            add(hit.start(), end, "doing", before[-1].words, 1, with_place(f'make_person(area="AREA", who="{demands.the_one(before[-1].words)} {wish[hit.end():end]}")', wish[hit.end():end]))
    for hit in CHOICE.finditer(wish):
        if before := [one for one, _ in folk if one.start < hit.start()]:
            add(*hit.span(), "talk", before[-1].words, 2, WRITE.format(who=demands.the_one(before[-1].words), more=", with one answer of the player for each choice"))
    if folk:
        for hit in ALL_TALK.finditer(wish):
            add(*hit.span(), "talk", "everybody", 1, 'make_person(area="AREA", who="everybody has something to say")')
    return out


# ---- looking ------------------------------------------------------------------------------------------------------
def act_of(verb):
    """A word of doing.ORDER for "sits", "kneeling" or "serve" """
    low = verb.lower()
    stem = re.sub(r"(?:ing|es|s|e)$", "", low)
    if doing.TIED.match(low):
        return "rest"
    if doing.LIES_DEAD.match(low):
        return "dead"
    if doing.shown(low):
        return doing.shown(low)
    if re.fullmatch(r"l(?:ies?|ying)", low):  # its stem is too short for the list
        return "sleep"
    if re.fullmatch(doing.VERBS["spar"], low) or re.match(r"(?:fight|brawl|wrestl|spar|duel|fenc|box|train|practi[cs]|drill|exercis|cross)", low):
        return "spar"
    if re.match(r"flutter|scurr", low):
        return "patrol"
    if re.match(r"graz|warm", low):
        return "stand"
    if low in doing.HANDS.split() or re.fullmatch(doing.forms(doing.HANDS), low):
        return "work"
    if its := next((do for word, do in OTHERS.items() if stem.startswith(word) or word.startswith(stem) and len(stem) > 2), None):
        return its
    return next((do for do, said in doing.VERBS.items() for form in (low, f"{low}s", f"{low}es") if re.match(rf"(?:{said})(?!\w)", f"{form} the food")), "")


BESIDES = {"laugh": "*laughs*", "drink": "*raises a cup*", "cheer": "*cheers*"}  # the lines with which living.py shows it


def plainly(line):
    """A line without its articles: "*gnaws at the bone*" is what was wished with "gnaws at a bone", for the bone lies there by then"""
    return re.sub(r"\b(?:an?|the)\s+", "", str(line), flags=re.I)


def does(entry, points, time=""):
    """What somebody does by the files: {words of doing.ORDER}, by "day", at "night" or at any time. The game's own walk has only waypoints and no variable"""
    has = {str(one["Name"]): one["Value"] for one in entry.get("VarTable") or ()}
    at_night = time == "night" and bool(has.get("AU_DO_N"))  # else they do at night what they do by day
    own = {str(has[name]) for name in (("AU_DO_N",) if at_night else ("AU_DO",) if time else ("AU_DO", "AU_DO_N")) if has.get(name)}
    tag = str(entry.get("Tag", ""))
    many = sum(bool(re.fullmatch(rf"W[PN]_{re.escape(tag)}_\d+", point, re.I)) for point in points)
    own |= {"sleep"} if any(name.startswith("AU_SAY_") and "*snores*" in str(value) for name, value in has.items()) else set()  # on a bench, where they sit
    besides = {word for word, line in BESIDES.items() if any(name.startswith("AU_SAY_") and str(value) == line for name, value in has.items())}  # while they sit
    return besides | (own | ({"patrol"} if many > 1 and not at_night else set()) | ({"guard"} if f"POST_{tag}" in points and not at_night else set()) or {"stand"}), has


def by_night(entry, area, files):
    """The same somebody at the mark for the night, if that lies in this area: in the .git they stand where they are by day"""
    mark = next((str(one["Value"]) for one in entry.get("VarTable") or () if str(one["Name"]) == "AU_AT_N"), "")
    here = next((one for one in demands.opened(files[f"{area}.git"]).get("WaypointList", ()) if mark and str(one.get("Tag", "")) == mark), None)
    return {**entry, **{f"{name}Position": value for name, value in zip("XYZ", demands.spot(here))}} if here else entry


def is_same(one, other):
    return one is other or other.get("VarTable") is not None and one.get("VarTable") is other.get("VarTable")  # by_night() makes a copy


CORNER_ON = re.compile(rf"(?<=corner)\s+(?:on|to|at)\s+the\s+{furniture.UNNAMED}", re.I)


def in_order(words):
    """ "In the corner sits" as "sits in the corner", and "On the bridge" with a space before it, as behind a verb"""
    words = doing.sided(words)
    if hit := TURNED.match(words):
        return f"{hit['does']} {hit['place'][0].lower()}{hit['place'][1:]}"
    return f" {words[0].lower()}{words[1:]}" if LED.match(words) else words


def names_nothing(what):
    """Whether these words can mean something that no file lists, such as a gate or a quay that is a part of the ground"""
    low = re.sub(rf"^(?:{demands.FIRST}|each|every)\s+", "", doing.with_its_edge(what.lower()))
    return bool(re.fullmatch(rf"(?:[\w'-]+\s+)?(?:{doing.FAR}|{doing.WATER}|{doing.PATHS}|gates?|gateways?|walls?|corners?|middle|cent(?:er|re)|head|end|floor|ground|stages?|cells?|crowd|player|bridges?|green|{furniture.UNNAMED})", low) or re.search(rf"^the {doing.WOODS}$", f"the {low}"))


@functools.lru_cache(maxsize=64)
def tree_line(are_data):
    """Where the trees of an area begin, by its tiles. None if its tileset isn't one of the game: a check knows of no hak"""
    try:
        return tilesense.where_trees_begin(are_data, tilebook.read(str(demands.opened(are_data)["Tileset"]).lower()))
    except (ValueError, KeyError):
        return None


def within(what, entry, area, files):
    """Whether somebody goes to another area at night that is called so: "Tobin sleeps in the hut" is told by the mark of his bed in Tobin's Hut"""
    noun, night = re.sub(rf"^{demands.FIRST}\s+", "", what.lower()), {str(one["Name"]): str(one["Value"]) for one in entry.get("VarTable") or ()}.get("AU_AT_N")
    if not night:
        return False
    for other in (name[:-4] for name in files if name.endswith(".are") and name[:-4] != area and f"{name[:-4]}.git" in files):  # all of them: who asks looks into one area only
        if re.search(rf"\b{re.escape(noun)}\b", colortext.title(demands.opened(files[f"{other}.are"])["Name"]).lower()):
            root = demands.opened(files[f"{other}.git"])
            if any(str(one.get("Tag", "")) == night for kind in ("WaypointList", "Placeable List") for one in root.get(kind, ())):
                return True
    return False


BETWEEN = re.compile(r"\s+between\s+(?:(?:two|some)\s+of\s+)?(?P<what>(?:(?!\band\b)[^.;,:!?\n])+)$", re.I)


def is_between(what, entry, area, files, areas, told):
    """Whether two of those are beside somebody, not both on one side. None if nobody and nothing there is called so"""
    those = [demands.spot(one)[:2] for where, one in demands.meant(what, files, areas) if where == area and not is_same(one, entry)]
    if len(those) < 2:
        told.append(f"no two of {what} are there")
        return False if those else None
    x, y, _ = demands.spot(entry)
    return any(max(math.dist((x, y), a), math.dist((x, y), b)) <= NEAR and (a[0] - x) * (b[0] - x) + (a[1] - y) * (b[1] - y) < 0 for a, b in itertools.combinations(those, 2))


MOUTH = 7.6  # a door at the end of a passage: who guards it stands where the passage opens into the room, see company.py


A_ROW = re.compile(r"\b(?P<which>last|back|rear|first|front)\s+rows?\b", re.I)


def in_row(which, x, y, area, files, areas):
    """Whether somebody is at the first or the last row of the seats, or False if there are none"""
    kinds = [[one for where, one in demands.meant(noun, files, areas) if where == area and "Bearing" in one] for noun in ("pews", "benches", "chairs")]
    seats = max(kinds, key=len)
    ahead = lambda one: demands.spot(one)[0] * math.sin(float(one["Bearing"])) - demands.spot(one)[1] * math.cos(float(one["Bearing"]))
    edge = (max if which.lower() in ("first", "front") else min)(map(ahead, seats)) if seats else 0
    return any(abs(ahead(one) - edge) < 0.6 and math.dist(demands.spot(one)[:2], (x, y)) < NEAR for one in seats)


def is_near(place, entry, area, files, areas, told, wide=0):
    """Whether somebody is where the words say. None if nothing in the files has that name, though it can be there. wide: how far that may be at least, as in a circle of many"""
    how, what = place["how"].lower(), place["what"]
    if HIM.match(what):
        return None
    if within(what, entry, area, files):
        return True
    part = furniture.part_of(what) if names_nothing(what) else ""
    at_wall, sided = None, part in ("left", "right") or part.startswith("corner ")
    if sided or part in ("wall", "corner", "middle") and f"{area}.are" in files:  # the room tells it
        plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
        there = leftright.in_part(plan, area, *demands.spot(entry)[:2], part) if sided or plan.tileset(area).interior else (leftright.in_part(plan, area, *demands.spot(entry)[:2], part) or None) if part == "wall" else None  # outside a cliff is as good, and a house is found below
        if there or sided:
            return there
        at_wall = there if part == "wall" else None  # nobody says how large a corner is, or the middle: whoever stands beside it is left to the eyes
    x, y, _ = demands.spot(entry)
    if row := A_ROW.search(what):
        return in_row(row["which"], x, y, area, files, areas)
    those = [one for where, one in demands.meant(what, files, areas) if where == area and not is_same(one, entry)]
    if f"{area}.are" in files and doing.shore(re.sub(rf"^{demands.FIRST} ", "", what.lower()), [(creatures.called(one), 0, 0) for one in those]):  # and not the smith's water trough
        plan, river = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()), doing.RIVER.search(what)
        if edge := plan.shore(area, what) if river else plan.shore(area):
            if place["how"].lower() in ("in", "inside", "into") and plan.ground(area).wet(x, y):
                return True
            return any(math.dist((x, y), spot) < NEAR + 5 for spot in edge)  # one spot for each corner of a tile, ten meters apart
    if f"{area}.are" in files and doing.by_a_road(re.sub(rf"^{demands.FIRST} ", "", doing.with_its_edge(what.lower())), [(creatures.called(one), 0, 0) for one in those]):
        beside, down = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()).roads(area)
        if beside or down:
            return any(math.dist((x, y), spot[:2]) < NEAR for spot in (*beside, *down))
    if re.search(r"(?:^|\s)(?:walls?|corners?)$", what, re.I) and names_nothing(what):
        those = [one for one in those if re.fullmatch(r"(?:\w+ )?(?:walls?|corners?)", creatures.called(one), re.I)]  # a wall map is no wall
    if not those and re.search(rf"^the {doing.WOODS}$", f"the {re.sub(rf'^{demands.FIRST} ', '', doing.with_its_edge(what.lower()))}") and (edge := tree_line(bytes(files[f"{area}.are"]))) is not None:
        return any(math.dist((x, y), spot) < NEAR + 3 for spot in edge)
    if not those:
        told.append("" if names_nothing(what) else f"no {re.sub(rf'^{demands.FIRST} ', '', what)} is there")
        return at_wall if names_nothing(what) else False
    reach = max(REACH.get(how, NEAR), wide)
    return any(away(one, x, y) <= (max(reach, MOUTH) if "LinkedToFlags" in one else reach) for one in those)


def away(one, x, y):
    """How far somebody is from a thing, or from the nearest wall of a house: an inn is eighteen meters deep, and nobody sits in its middle"""
    walls = [(a * terrain.TILE, b * terrain.TILE) for a, b in one.get("Covers", ())]
    return min(math.hypot(max(a - x, 0, x - a - terrain.TILE), max(b - y, 0, y - b - terrain.TILE)) for a, b in walls) if walls else math.dist((x, y), demands.spot(one)[:2])


def is_row(spots, many):
    """Whether so many of these spots lie on one line, each at most 2 m from the next"""
    for (x, y), (a, b) in itertools.combinations(spots, 2):
        far = math.dist((x, y), (a, b)) or 1
        line = sorted(((p - x) * (a - x) + (q - y) * (b - y)) / far for p, q in spots if abs((p - x) * (b - y) - (q - y) * (a - x)) / far < 0.4)
        run = most = 1
        for one, other in itertools.pairwise(line):
            run = run + 1 if other - one < 2.1 else 1
            most = max(most, run)
        if most >= many:
            return True
    return False


def in_full(demand):
    """The same, with what "another" is: "a pupil reads, another sleeps". The call that brings them says it"""
    if (short := roomsense.OF_SEVERAL.search(demand.words)) and (room := re.search(rf"\bin the {short['which']} ({roomsense.NOUN})(?![\w'’-])", demand.how, re.I)):  # "in the second lies a skeleton": the second cell
        demand = demand._replace(words=f"{demand.words[:short.end()]} {room[1]}{demand.words[short.end():]}")
    kind = re.search(r'who="(?:[^":]*:\s*)?another\s+([^"\\]*?[\w-]+)', demand.how) if demand.about.lower() in ("another", "another one") else None
    return demand._replace(about=f"a {kind[1]}") if kind else demand


def deed(demand, files, areas):
    demand = in_full(demand)
    told, words = [], in_order(doing.sided(doing.FIGHTS.sub(r"\g<does>", doing.over_it(whereto.arrives(demand.words)))))
    if AT_HIS_FEET.search(f" {words}") and (whom := re.search(r"( beside [^\"]+)\"", demand.how)):  # the call says who "he" is
        words = AT_HIS_FEET.sub(whom[1], f" {words}")
    if whereto.DONE_BY.fullmatch(f" {words} ") and (whom := re.search(r"\b((?:guards?|stands? (?:beside|around)) the [^\",.]+)", demand.how)):  # "guarded by": the call says what they guard
        words = re.sub(r"^guards? the ", "guard at the ", whom[1])
    elif whereto.DONE_BY.fullmatch(f" {words} ") and (room := re.search(r"\bin the [^\",.]+", demand.how)):  # "the armory is guarded by two guards"
        words = f"stand {room[0]}"
    if re.fullmatch(r"\w+", words) and (place := re.search(rf'\b{words}( (?:on|in|at|under|behind|beside|before) the [\w-]+)"', demand.how)):  # of "on which a sailor lies" only the call says on what
        words += place[1]
    if (them := AT_THEM.search(f"{words} ")) and (whom := re.search(rf"{re.escape(them[1])} (the [^\",.]+?)(?=\"|\\n|,)", demand.how)):  # the call says who they are
        words = f"{words[:them.start()]}{them[1]} {whom[1]}{words[them.end():]}"
    words = doing.tied(doing.shaded(words), doing.is_beast(demand.about))
    row = doing.IN_A_ROW.search(words)
    words = f"{words[:row.start()]}{words[row.end():]}" if row else words
    if re.search(r"\bin the water\b", words) and (bath := next((name.lower() for area in areas if f"{area}.git" in files for one in demands.opened(files[f"{area}.git"]).get("Placeable List", ()) if cages.BATH.search(name := creatures.called(one))), "")):
        words = re.sub(r"\b(?:on the (?:ground|floor) )?in the water\b", f"in the {bath}", words)  # of a bathhouse the water is that of its pool
    time = BY_TIME.search(words)
    words, time = (f"{words[:time.start()]}{words[time.end():]}", time.lastgroup) if time else (words, "")
    words = f" {words}" if re.match(rf"(?:{doing.WHERE})\s", words, re.I) and not DEED.search(words) else words  # "Behind the tower an old woman sleeps": a place is looked for behind a space
    those = demands.meant(demand.about, files, areas)
    if not those:
        return MISSING, "nobody is there who could do it"
    if re.match(r"leads?\s+(?:them|the)\b", words) and any("patrol" in does(entry, {str(one.get("Tag", "")) for one in demands.opened(files[f"{area}.git"]).get("WaypointList", ())})[0] for area, entry in those):
        return THERE, ""  # on the way with those who follow
    if hit := SO_MANY_GROUPS.fullmatch(words.strip()):
        apart = {(tuple(sorted(does(entry, set())[0])), area, *(round(one / 8) for one in demands.spot(entry)[:2])) for area, entry in those}
        many = demands.number(hit["many"], "x")
        return (THERE, "") if len({one[0] for one in apart}) >= many or len(apart) >= many else (WRONG, "they all do the same at one place")
    told_so = f"{'they' if demand.many > 1 else 'who'} {words}"
    mime = next((one for one in mimes.found(told_so) if one.phrase or not DEED.match(told_so, one.start)), None)
    whom = re.search(rf"\b{re.escape(words)}\b[^\"]*", demand.how.partition('who="')[2].partition('"')[0]) if mime and len(words.split()) == 1 else None  # of "brushes a horse" the horse is somebody himself, and only the call still tells what is brushed
    shown = doing.has_a_movement(*(f"who {whom[0]}", mime) if whom else (told_so, mime)) if mime else ""
    behind = told_so[mime.end:] if mime else ""  # where they do it: the herbs "in a mortar" are no place
    verb = DEED.search(words) if not SOME.match(words) and not mime else None
    wanted = act_of(verb[0]) if verb else as_made(its[0]) if not SOME.match(words) and (its := re.search(rf"\b{re.escape(words.split()[-1])}\b[^\"]*", demand.how.partition('who="')[2].partition('"')[0]) if len(words.split()) < 2 else re.search(re.escape(words) + r"[^\"]*", demand.how) or [words]) else ""
    if gets := next((words[start:end] for start, end in whereto.those_who_get(words)), ""):  # "serves cake to the guests": beside them, as doing.understood says it
        wanted, verb, words = "talk", None, f" beside {gets}"
    if mime:
        wanted, mime = shown if shown in doing.VERBS else "", mime if not shown else None
    if not verb and furniture.HOLDS_A_BOOK.search(words):
        wanted = "*turns a page*"
    if over := doing.QUARRELS.search(words):  # over a bone is no place, and only animals growl
        wanted = "*growls*" if doing.GROWLS.search(demand.about) else "talk"
    where = CLOSE.sub("", f"{words[:over.start()]}{words[over.end():]}" if over else words)  # "hand in hand", "in a half circle before the altar": how they stand, and no place
    where = re.sub(rf"\s+{mimes.VESSEL}", "", where, flags=re.I)
    place = PLACE.search(behind if mime or shown else where) if not FAR_FROM.search(words) else None
    if place and (HIM.match(place["what"]) or re.fullmatch(r"it|them", place["what"].strip())):  # the call that brings it says who "him" is, and what "it" is
        call = demand.how.partition('who="')[2]
        place = PLACE.search(call, max(len(demand.about), call.find(verb[0]) if verb else 0)) or place  # "in a blue dress sits beside the king": where somebody sits is told after the verb
    amid = BETWEEN.search(words)
    noun = re.sub(r"\W+$", "", demand.about).split()[-1].lower()
    part = PART.match(words)
    if re.match(r"an?\s+(?:second|third|fourth|fifth|sixth)\b", words, re.I):  # one more than those who were counted
        part = re.match(r"(?P<many>an?)\b", words, re.I)
    many = min(demand.many, len(those)) if not verb else min(demands.number(part["many"], "x") if part else demands.number(demand.about, noun), len(those))
    if many > 1 and re.search(rf"\b{re.escape(words)}\s+and\s+(?:{DEED.pattern})|\b(?:{DEED.pattern})\s+and\s+{re.escape(words)}", demand.how, re.I):  # "ten villagers stand and sit": some do this and the others that
        many = max(1, many // 3)
    lines = demand.how.partition('who="')[2].partition('"')[0].split("\\n")
    if verb and not part and len(lines) > 1 and (its := next((line for line in lines if re.match(demands.NUMBER.pattern, line, re.I) and re.search(rf"\b{re.escape(verb[0])}\b", line, re.I)), None)):
        many = min(many, demands.number(its, noun))  # "seven children sit at the desks, and three of them stand": four sit
    good, open_, wrong, spots = 0, 0, [], []
    for area, entry in those:
        points = {str(one.get("Tag", "")) for one in demands.opened(files[f"{area}.git"]).get("WaypointList", ())}
        its, has = does(entry, points, time)
        entry = by_night(entry, area, files) if time == "night" else entry
        name = creatures.called(entry) or str(entry.get("Tag", ""))
        if wanted == "beg" and (asks := doing.BEGS.search(words)) and any(name.startswith("AU_SAY_") and stems(asks["what"]) & stems(str(value)) for name, value in has.items()):
            its = {*its, "beg"}  # sits in the cage, and it can be read what is begged for
        if wanted == "sleep" and "dead" in its and re.match(r"l(?:ies?|ying|ay)\b", verb[0] if verb else "", re.I):  # "a dead horse lies on the road"
            its = {*its, "sleep"}
        if wanted == "sit" and doing.is_beast(name):  # it sits by itself, and no chair is for it
            its = {*its, "sit"}
        if wanted == "sit" and "rest" in its and not (place and SEATED.search(place["what"].strip())):  # around a fire, in a cage
            its = {*its, "sit"}
        if mime and not any(name.startswith("AU_SAY_") and (plainly(value) == plainly(mime.line) or mime.line[0] == "*" and plainly(value).startswith(f"{plainly(mime.line)[:-1]} ")) for name, value in has.items()):  # of "brushes a horse" the horse is somebody himself
            wrong.append(f"nothing above {name} says that they do it")
            continue
        if wanted.startswith("*"):
            if not any(name.startswith("AU_SAY_") and wanted.strip("*").split()[0] in str(value) for name, value in has.items()):
                wrong.append(f"{name} never {wanted.strip('*').split()[0]}" if wanted != "*turns a page*" else f"{name} holds no book")
                continue
        elif wanted and not its & {*FITS.get(wanted, ()), wanted}:
            wrong.append(f"{name} does {' and '.join(sorted(its))}")
            continue
        near = is_between(amid["what"], entry, area, files, areas, told) if amid else is_near(place, entry, area, files, areas, told, 5 + 0.36 * many if re.search(r"\b(?:circle|ring)\b", words, re.I) else 0) if place and not wanted.startswith("*points") else True  # one points at what is far away
        if near and wanted == "sleep" and place and place["how"].lower() in ("on", "upon", "across") and beside_the_slab(place["what"], has, area, files):
            wrong.append(f"{name} lies on the ground beside it")
            continue
        good, open_ = good + (near is True), open_ + (near is None)
        spots += [demands.spot(entry)[:2]] * (near is not False)
        if near is False:
            wrong.append(f"{name} is not {(amid or place)[0].strip()}")
    if row and many > 1 and good + open_ >= many and not is_row(spots, many):
        return WRONG, "they don't stand in one row"
    if good >= many:
        return THERE, ""
    if good + open_ >= many:
        return None
    return WRONG, "; ".join(dict.fromkeys([*filter(None, told), *[*dict.fromkeys(wrong)][:3]]))


def beside_the_slab(what, has, area, files):
    """Whether somebody who should lie on an altar or a table lies before it: there is one on which there is room, and they are no higher than the floor"""
    if float(has.get("AU_UP") or 0) > 0.3:
        return False
    store = furniture.Store(tuple(bench.module_haks()) if hasattr(bench, "module_haks") else (), files)
    those = [store.standing(one) for where, one in demands.meant(what, files, (area,)) if where == area]
    return any(found and found[1] not in company.SAME["bed"] and company.upon(found[0]) for found in those)


def stems(words):
    return {furniture.one_of(word)[:6] for word in re.findall(r"[a-z]{3,}", words.lower()) if not SMALL_TALK.match(word)}


def every_npc(lines):
    for line in lines:
        yield line
        for answer in line["replies"]:
            yield from every_npc(answer["replies"])


GREETS = re.compile(r"(?:(?:and|who)\s+)?(?:greets?|welcomes?|invites?)\s+(?:in\s+)?(?:the\s+|every\s+|all\s+)?(?:players?|visitors?|guests?|everybody|everyone)(?:\s+in)?", re.I)
GREETING = re.compile(r"\b(?:welcome|greetings?|hello|hail|well met|good (?:day|morning|evening|night)|come in|be greeted)\b", re.I)


def talk(demand, files, areas):
    if demand.about == "everybody":
        there = [area for area in areas if f"{area}.git" in files]
        mute = [creatures.called(demands.opened(files[f"{area}.git"])["Creature List"][n]) for area in there for n in speaking.silent(files, area)]
        many = sum(len(demands.opened(files[f"{area}.git"]).get("Creature List", ())) for area in there)
        return (MISSING, "nobody is there who could speak") if not many else (THERE, "") if not mute else (MISSING, f"silent: {', '.join(mute[:5])}")
    demand = in_full(demand)
    those = demands.meant(demand.about, files, areas)
    if not those:
        return MISSING, "nobody is there who could say it"
    past = next((others for said, others in PAST.items() if HAPPENED.fullmatch(demand.words) and re.search(rf"\b(?:{said})$", demand.words, re.I)), None) or (GREETING.pattern if GREETS.fullmatch(demand.words) else None)
    said = reacted.HELLO.search(demand.words)
    wanted, best, spoken, most = stems(said["said"]) if said else stems(demand.words) - stems(demand.about), 0, False, 0
    for _, entry in those:
        has = {str(one["Name"]): str(one["Value"]) for one in entry.get("VarTable") or ()}
        file = f"{str(entry.get('Conversation', '')).lower()}.dlg"
        lines = dialogs.lines_in(files[file]) if file in files else []
        most = max([most, *(len(line["replies"]) for line in every_npc(lines))])
        said = " ".join(line["text"] for line in dialogs.every(lines)) + " " + " ".join(value for name, value in has.items() if name.startswith("AU_SAY_"))
        spoken = spoken or bool(said.strip())
        best = max(best, len(wanted & stems(said)) if not past else 99 * bool(re.search(past, said, re.I)))
    if not spoken:
        return MISSING, "says nothing"
    if demand.many > 1:  # a choice of the player
        return (MISSING, "that talk gives the player no choice") if most < demand.many else (THERE, "") if wanted and best * 2 >= len(wanted) else None  # whether it is this choice, only a reader can tell
    if not wanted:
        return THERE, ""
    return (THERE, "") if best * 2 >= len(wanted) else (WRONG, "speaks, but not of that")


def checks(demand, files, areas):
    if demand.kind == "doing" and reacted.heard_in(demand.words)[0]:  # reacted.py looks at those
        return None
    demand = demand._replace(about=nearest.said_plainly(demand.about)) if demand.about else demand  # a snake is one of the game's cobras
    return None if not demand.about else deed(demand, files, areas) if demand.kind == "doing" else talk(demand, files, areas) if demand.kind == "talk" else None
