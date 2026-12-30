"""What a wish tells of somebody and nothing can show: "whose bread was stolen", "who lost his leg at the bridge", "because they were late", "Tobin is worried about the wolf". They say it themselves
when one speaks to them, in the user's own words. For telling.settles"""
import re

import demands
import furniture
from demands import Demand

BEAST = re.compile(r"\b(?:dogs?|cats?|horses?|chickens?|animals?|birds?|sheep|lambs?|ewes?|rams?|goats?|kids? of a goat|pigeons?|doves?|calf|calves|deer|cows?|pigs?|hens?|golems?|wol(?:f|ves)|bears?|rats?|ravens?|crows?|spiders?|snakes?|boars?|dragons?|skeletons?|zombies?|beasts?|monsters?)$", re.I)
SHE = re.compile(r"(?:ess|woman|women|wife|mother|lady|queen|girl|sister|daughter|widow|maid|\bnun|\bwitch|\bhag|\bbride|\baunt)s?\b", re.I)
HE = re.compile(r"\b(?:man|men|king|lord|boy|father|son|brother|husband|groom|prince|monk|uncle)s?\b", re.I)
END = r"[^,.;:!?\n]"
DID = (r"(?:(?:once|long ago|has|have|had|never|just|already|also|only|not)\s+)*(?:was|were|been|lost|came|fell|killed|left|fought|sailed|saw|found|went|grew|ran|fled|broke|stole|took|gave|swore|knew|heard|forgot|slept|drank|"
       r"ate|won|made|sold|bought|told|wrote|built|buried|died|sank|burnt|taken|seen|given|sworn|forgotten|(?!red\b|need\b|hundred\b|feed\b|speed\b|seed\b)[a-z]{2,}[^aeo\W]ed|[a-z]+eed(?<!need)|followed|escaped|survived|betrayed)")
WHOSE = re.compile(rf"\bwhose\s+(?P<what>(?!name\b)(?:[\w'’-]+\s+){{1,3}}?)(?P<does>(?:(?:has|have|had|is|are)\s+)?{DID}\b{END}*)", re.I)
WHO = re.compile(rf"\bwho\s+(?P<does>{DID}\b{END}*)", re.I)
FEELS = (r"(?:worried|afraid|scared|frightened|terrified|sad|angry|furious|jealous|proud|ashamed|lonely|desperate|homesick|tired|happy|in love|heartbroken|bored|hungry|thirsty|curious|suspicious|nervous|anxious|convinced|certain|sure|sorry"
         r"|grateful|unhappy|bitter|fond|weary)")
IS_SO = re.compile(rf"(?<![\w'’-])(?P<who>(?i:the|his|her|their)\s+(?:[a-z-]+\s+){{1,3}}?|(?:{demands.A_NAME})\s+|(?i:he|she|they)\s+)(?:is|are)\s+(?P<how>(?:(?:very|so|deeply|always|terribly|secretly|still|really)\s+)*{FEELS}\b{END}*)")
AND_IS = re.compile(rf"\s*,\s+(?P<is>is|are)\s+(?P<how>(?:(?:very|so|deeply|always|terribly|secretly|still|really)\s+)*{FEELS}\b{END}*)", re.I)
BECAUSE = re.compile(rf"\bbecause\s+(?P<sub>they|he|she|(?:his|her|their|the|an?|no|somebody|nobody|someone)\b[\w '’-]*?)\s+(?P<does>(?:(?:is|are|has|have|does not|do not|cannot|can't)\b|{DID}\b){END}*)", re.I)
GOES_ON = re.compile(r"\s*,?\s+(?:and|but|or|while|when)\s+(?=(?:then\s+|now\s+)?(?:[a-z]+s\b(?!\s+(?:is|are|was|were)\b)|(?:he|she|they)\s)).*$", re.S)
BY = re.compile(rf",\s+(?P<does>(?:[a-z]+ly\s+)?(?:betrayed|cursed|robbed|beaten|abandoned|banished|exiled|forgotten|wounded|bitten|haunted|hunted|cheated|despised|hated|loved|feared|disowned|blinded|burn(?:ed|t)|poisoned|enchanted|bewitched"
                rf"|deceived|rejected|cast out|driven out|left behind|raised|adopted|sent)\s+by\s+{END}+)", re.I)
BETWEEN = re.compile(r"(?:\s*,)?\s*(?:(?:with|in|wearing|from|called|named)\s[^.;:!?\n]*)?", re.I)
ABOUT = re.compile(r"\b(?:about|of)\s+(?P<topic>(?:his|her|their|the|an?)\s.+)$", re.I)
KNOWN = re.compile(r"\bwho\s+(?:(?:had|have|has|just|barely)\s+)*(?:fled|escaped|got away|ran away|survived)\b", re.I)  # telling.py has words for these
NOT_HER = r"(?:and|or|but|in|at|on|to|for|from|with|when|while|because|as|by|that|who|again|away|back|home|alone|the|an?)\b"


def heard(wish, some):
    """[(a demand of the kind "talk", what they say)]. Of one that is among the demands already, only longer, the start is the same"""
    folk = sorted((one for one in some if one.kind == "person" and one.many and not BEAST.search(one.words)), key=lambda one: one.start)
    taken = [(one.start, one.end) for one in some if one.kind in ("looks", "quest") or one.kind == "talk" and not re.match(r"who\b", one.words, re.I)]
    does = sorted(one.start for one in some if one.kind == "doing")  # "who was once a thief prays at the altar" ends where they do something
    out = []

    def cut(hit):
        """(where it begins, where it ends)"""
        begin = hit.start("does")
        end = min([hit.end(), *(start for start in does if begin < start < hit.end())])
        return hit.start(), begin + len(short(wish[begin:end].rstrip()))

    def add(who, start, end, text):
        end = start + len(wish[start:end].rstrip(" ,"))
        if who and not any(a < end and start < b for a, b in [*taken, *((one.start, one.end) for one, _ in out)]):
            out.append((Demand(wish[start:end], "talk", 1, who.words, start, place=who.place), sentence(text)))

    def feels(who, at):
        """ "The captain, who lost his leg, is afraid of the dragon" """
        if who and (hit := AND_IS.match(wish, at)):
            add(who, hit.start("is"), hit.start("how") + len(short(hit["how"])), so(hit["how"], who))

    for hit in WHOSE.finditer(wish):
        start, end = cut(hit)
        who = right_before(wish, folk, start)
        add(who, start, end, who and f"{'our' if who.many > 1 else 'my'} {hit['what']}{own_words(wish[hit.start('does'):end], who)}")
        feels(who, end)
    for hit in WHO.finditer(wish):
        if KNOWN.match(hit[0]):
            continue
        start, end = cut(hit)
        does_ = wish[hit.start("does"):end]
        if who := right_before(wish, folk, start):
            add(who, start, end, mine(does_, who))
            feels(who, end)
        elif (told := next((one for one in some if one.kind == "talk" and one.start < hit.start() and re.fullmatch(r"[\s,]*", wish[one.end:hit.start()])), None)) and (topic := ABOUT.search(told.words)):
            who = next((one for one in folk if one.words == told.about), None)  # "tells of her brother Hal, who never came back from the sea"
            add(who, start, end, who and f"{own_words(topic['topic'], who)} {own_words(does_, who)}")
    for hit in BY.finditer(wish):  # "A knight, betrayed by his brother, sits there"
        if who := right_before(wish, folk, hit.start()):
            end = hit.start("does") + len(short(hit["does"]))
            add(who, hit.start("does"), end, f"{'we were' if who.many > 1 else 'I was'} {own_words(wish[hit.start('does'):end], who)}")
    for hit in IS_SO.finditer(wish):
        if who := spoken_of(hit["who"].strip(), folk, hit.start()):
            add(who, hit.start(), hit.start("how") + len(short(hit["how"])), so(hit["how"], who))
    for hit in BECAUSE.finditer(wish):
        begin = max((stop.end() for stop in re.finditer(r"[.;!?\n]", wish[:hit.start()])), default=0)
        if (who := next((one for one in folk if begin <= one.start < hit.start()), None) or spoken_of("they" if re.match("they", hit["sub"], re.I) else "he", folk, hit.start())) and not any(a <= hit.start() < b for a, b in taken):
            start, end = cut(hit)
            does_ = wish[hit.start("does"):end]
            add(who, start, end, mine(does_, who) if is_them(hit["sub"], who) else f"{own_words(hit['sub'], who)} {own_words(does_, who)}")
    return out


def without(how, words, before=""):
    """The call for somebody without what they say themselves now: "a captain, at the bridge, is afraid of the dragon" would look for a bridge. before: what of these words was heard already, and is gone"""
    said = re.sub(r"^.*?\b(?=(?:is|are)\s)", "", words) if not re.match(r"(?:who|whose|because)\b", words, re.I) else words
    for part in (said, said[len(before):] if before and said.startswith(before) else ""):
        if part.strip():
            row = [r"[\w'’-]+(?:\s+[\w'’-]+){0,2}?" if re.fullmatch(r"him|her|them|his|their", word, re.I) else re.escape(word) for word in part.split()]  # there it is "his wife left the cook"
            how = re.sub(rf"\s*,?\s+{r'\s+'.join(row)}(?![\w'’-])(?:,(?=\s))?", "", how, flags=re.I)
    rest = r"\s+because\b" if said.lower().startswith("because") else rf"\s*,?\s+(?:is|are)\s+(?:[a-z]+\s+)?{FEELS}\b" if re.match("is|are", said, re.I) else ""  # the end of it was cut off already
    return re.sub(rf'{rest}[^,;"\\]*', "", how, count=1, flags=re.I) if rest else how


def short(does):
    """Without what the sentence goes on with: "lost his leg and begs at the gate" """
    return GOES_ON.sub("", does)


def so(how, who):
    return f"{'we are' if who.many > 1 else 'I am'} {own_words(short(how), who)}"


def right_before(wish, folk, at):
    """Whom "who" and "whose" mean: the one named last, with nothing between but what they wear"""
    those = [one for one in folk if one.end <= at]
    return those[-1] if those and BETWEEN.fullmatch(wish[those[-1].end:at]) else None


def spoken_of(words, folk, at):
    low = words.lower()
    before = [one for one in folk if one.start <= at]
    if low in ("he", "she", "they"):
        return next((one for one in reversed(before) if (one.many > 1) == (low == "they") and (low == "they" or (SHE if low == "he" else HE).search(one.words) is None)), None)
    last = furniture.one_of(low.split()[-1])
    return next((one for one in reversed(before) if any(last == furniture.one_of(word.lower()) for word in demands.known_as(one))), None)


def is_them(sub, who):
    low = sub.lower()
    return low == "they" if who.many > 1 else low in ("he", "she") and (SHE if low == "he" else HE).search(who.words) is None


def mine(does, who):
    """ "lost his leg" -> "I lost my leg", "were robbed" of two sailors -> "we were robbed" """
    said = own_words(does, who)
    if who.many > 1:
        return f"we {re.sub(r'^was', 'were', re.sub(r'^has', 'have', re.sub(r'^is', 'are', said)))}"
    return f"I {re.sub(r'^were', 'was', re.sub(r'^has', 'have', re.sub(r'^(?:is|are)', 'am', said)))}"


def own_words(words, who):
    """The same as they would say it of themselves"""
    if who.many > 1:
        return re.sub(r"\bthemselves\b", "ourselves", re.sub(r"\bthem\b", "us", re.sub(r"\bthey\b", "we", re.sub(r"\btheir\b", "our", words, flags=re.I), flags=re.I), flags=re.I), flags=re.I)
    if not SHE.search(who.words) and (HE.search(who.words) or not re.search(r"\b(?:she|hers?|herself)\b", words, re.I) or re.search(r"\b(?:he|his|him|himself)\b", words, re.I)):
        return re.sub(r"\bhimself\b", "myself", re.sub(r"\bhim\b", "me", re.sub(r"\bhis\b", "my", re.sub(r"\bhe\b(?:\s+(?P<is>is|has)\b)?", first, words, flags=re.I), flags=re.I), flags=re.I), flags=re.I)
    return re.sub(r"\bherself\b", "myself", re.sub(r"\bher\b", "me", re.sub(rf"\bher\b(?=\s+(?!{NOT_HER})[a-zA-Z])", "my", re.sub(r"\bshe\b(?:\s+(?P<is>is|has)\b)?", first, words, flags=re.I), flags=re.I), flags=re.I), flags=re.I)


def first(hit):
    return "I" + {"is": " am", "has": " have"}.get((hit["is"] or "").lower(), "")


def sentence(text):
    text = " ".join(str(text).split())
    return f"{text[:1].upper()}{text[1:]}."
