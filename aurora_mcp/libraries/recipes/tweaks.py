"""From a sentence to a change of the game's tables: "arrows stack to 500 and potions weigh nothing" -> which recipe, whose rows, what instead of what. Sentences are cut where a new wish begins, so that each part is
understood as a whole; a part without a name goes on with the one before. What nobody understands is named, never guessed at. The recipes are data, see recipecards.py; nothing is written here"""
import difflib
import functools
import re
from typing import NamedTuple

import amounts
import recipecards
import thingnames
from amounts import Amount
from thingnames import Thing

SPELLED = [(re.compile(pattern), instead) for pattern, instead in (
    (r"[‘’`´]", "'"), (r"[“”«»]", '"'), (r"[–—]", "-"), (r"\bcan'?t\b|\bcannot\b", "can not"), (r"\bwon'?t\b", "will not"), (r"n't\b", " not"), (r"\b(do|does|is|are|should|did|was)nt\b", r"\1 not"), (r"\bno[ -]one\b", "nobody"),
    (r"\b(any|every|some) (?=one\b(?! of))", r"\1"), (r"\bany ?longer\b|\bany ?more\b", "anymore"), (r"\bpl[sz]\b", "please"), (r"\bthx\b", "thanks"), (r"\bu\b", "you"), (r"\bwanna\b", "want to"), (r"\blemme\b", "let me"), (r"\bgimme\b", "give me"), (r"armour", "armor"), (r"\b(?:armor class|a\.c\.)(?= |$|[,.;])", "ac"), (r"colour", "color"), (r"\bhit ?points?\b|\bhps?\b", "hit points"), (r"\bhit ?(?:die|dice)\b|\bhd\b", "hit die"),
    (r"\bskill ?points?\b", "skill points"), (r"\b(?:xps?|exp|eps?)\b", "experience"), (r"\bdmg\b", "damage"), (r"\blvls?\b|\blv\b", "level"), (r"\blevelup\b", "level up"), (r"\bgoldpieces?\b", "gold pieces"),
    (r"\b(focus|speciali[sz]ation|criticals?|crits?|proficiency) (?:in|with|for|of) (?:the |an? )?(?=\w)(?!my |our |this |all |every)", r"\1 "), (r"\bfavou?r(?:ed|ite)\b", "favored"), (r"\b(?:spell ?level|spell ?circle|circle) (?:of |to )?(\d+)\b", r"circle \1"), (r"\blevel[- ](\d+)[- ](?=spells?\b)", r"circle \1 "), (r"\b(\d+)(?:st|nd|rd|th)[- ](?:level (?=spells?\b)|circle\b)", r"circle \1 "),
    (r"\b(?:spell ?levels?|spell ?circles?)\b", "circle"), (r"&", " and "), (r"\b(?:in|on|for|of) (?:my|our|the|this) (?:own )?(?:module|world|server|game|campaign|setting)\b", " "), (r"\bmovementspeed\b", "movement speed"), (r"\bper cent\b", "percent"), (r"\s+", " "))]
FILL = frozenset("""a an the to of on in at for from with by as is are am be been being was were will would shall should can could may might must do does did done have has had having get gets getting got give gives giving given gave
    make makes making made let lets set sets setting put puts change changes changing changed turn turns turned want wants wanted need needs like i we my our me us you your they their them it its he she his her him this that these those there
    please game games module modules server servers world player players character characters pc pcs who which what so and or but also too then than now only just even still always all every each any both either own instead rather
    new if when while because since how much many more some such not no never anymore longer up down out off into onto per one ones thing things kind kinds sort sorts same other others another allowed able possible us
    table tables 2da row rows column value number go goes going keep keeps become becomes start starts begin begins count counts works work use used default normally normal usually everywhere here again back please thanks thank hello hi ok okay yes
    hey could'nt really very quite total totally whole entire entirely maximum max minimum min most least about around exactly value values number numbers amount amounts something anything raise raised raises lower lowered lowers increase increased
    increases reduce reduced reduces decrease decreased decreases double doubled half cut standard vanilla original ones'""".split())
NOT = re.compile(r"\b(?:not|never|nobody|no|none|without|neither|nor|forbid(?:den)?|ban(?:ned)?|disallow(?:ed)?|prevent(?:ed)?|stop(?:s|ped)?|remove[ds]?|disabled?|take away)\b")
NEEDS = re.compile(r"\b(?:needs?|needing|requires?|requiring|requirements?|prerequisites?(?: of| for)?|without|no|not|have|has|after|only with)\s+(?:the |an? |feat |to have )*$")
STRONG = re.compile(r"\b(?:a )?(?:strength|str) (?:of )?(\d+)\b|\b(\d+) (?:points of )?strength\b")
EXCEPT = re.compile(r"\b(?:except(?: for)?|but not|other than|apart from|save for|excluding|without|but(?= (?:the |for )?\w+s?\b))\s+(?:for |the |all )*$")
LIKE = re.compile(r"\b(?:like|as (?:well|good|fast|bad|many|much) as|as (?:those|that) of|same (?:\w+ ){0,3}(?:as|of)|equal to|of)\s+(?:an? |the |those of |that of |a normal )*$")
OLD = re.compile(r"\b(?:instead of|rather than|and not|not|no longer|in place of)\s+(?:the |an? )?$")  # what comes behind is how it was
CUT = re.compile(r"\s*(?:[;\n!?]+|\.(?=\s|$)|,(?!\d)(?: and| but| then| also)?|\s(?:and|but|while|whereas|plus(?! \d)|as well as|then|also)(?= ))\s*")
LEADS = re.compile(r"^(?:please|can you|could you|would you|i(?: would|'d)? (?:like|want)(?: you)?(?: to)?|i need|we (?:want|need)|make it so(?: that)?|make sure(?: that)?|let us|how about|what if|is it possible (?:to|that)|for my (?:module|server|world)|"
                   r"on my (?:module|server|world)|in my (?:module|server|world)|it should be so that|from now on)\b[ ,]*")
POLITE = re.compile(r"\b(?:please|thanks?(?: you)?|thx|ok(?:ay)?|hello|hi|hey|if possible|if you can|in my (?:module|world|server|game)|for me|so|too|also|then)\b")
TIMES = {"second": 1, "round": 6, "turn": 60, "minute": 60, "hour": 3600}  # seconds: a round of the game has six, and ten of them are a turn
FILE = re.compile(r"\b[\w-]+\.[a-z]\w{2}\b|\b[a-z]+_\w+")  # song.bmu, c_mything
MOST = 9  # parts of a sentence that are tried together


def simple(text):
    """The sentence in small letters, with one way to write what people write in many"""
    text = f" {text.strip()} ".lower()
    for pattern, instead in SPELLED:
        text = pattern.sub(instead, text)
    text = text.strip()
    while text != (shorter := LEADS.sub("", text)):
        text = shorter
    return text


class Wish(NamedTuple):
    """One part of a sentence, as a recipe understands it"""
    card: object
    things: dict           # {kind: Thing}
    amount: object = None  # an Amount, a Thing (the feat it needs, the class it is like), or a name of the recipe: ("name", "slow")
    levels: object = None
    lost: tuple = ()       # words that say nothing to it
    lacks: tuple = ()      # "item", "amount": what it would still need
    score: float = 0
    words: str = ""
    start: int = 0
    end: int = 0
    carried: tuple = ()    # what it took from the part before


def vocabulary(known={}):  # noqa: B006  kept until a recipe changes
    """The words by which the recipes know what is meant"""
    cards = recipecards.all_cards()
    if known.get("cards") is not cards:
        known |= {"cards": cards, "words": {word for card in cards for field in ("say", "weak") for word in re.findall(r"[a-z]{4,}", card.field(field)) if word not in FILL}}
    return known["words"]


def its_number(one):
    """Where the number of an amount stands: "2 more" may share the "more" with "more feats" """
    hit = re.search(rf"{amounts.NUMBER}|^(?:an?|one)\b", one.words)
    return (one.start + hit.start(), one.start + hit.end()) if hit else (one.start, one.end)


def meets(a, b, spans):
    return any(a < end and start < b for start, end in spans)


class Reader:
    """names: a thingnames.Names"""
    def __init__(self, names):
        self.names = names
        self.found = functools.lru_cache(400)(lambda kind, text, guess: tuple(names.find(kind, text, guess)))
        self.much = functools.lru_cache(400)(lambda text: tuple(amounts.amounts(text)))
        self.understood = {}

    def read(self, text):
        """-> [Wish], those that lack something among them, in their order"""
        text = simple(text)
        if text not in self.understood:
            self.understood[text] = self.parted(text)
        self.text = text
        return [*self.understood[text]]

    def parted(self, text):
        self.text, self.cards = text, self.asked(text)
        parts, at = [], 0
        for cut in CUT.finditer(text):
            if re.sub(POLITE, "", text[at:cut.start()]).strip(" ,"):
                parts.append((at, cut.start()))
            at = cut.end()
        if re.sub(POLITE, "", text[at:]).strip(" ,"):
            parts.append((at, len(text)))
        parts = [(start, start + len(text[start:end].rstrip(" ,"))) for start, end in parts][:40]
        best = {0: (0.0, ())}  # {how many parts are read: (how well, wishes)}
        for n in range(len(parts)):
            if n not in best:
                continue
            good, before = best[n]
            for m in range(n + 1, min(len(parts), n + MOST) + 1):
                wish = self.part(parts[n][0], parts[m - 1][1], before[-1] if before else None)
                total = good + (10 + wish.score if wish and not wish.lacks else -6 + (min(wish.score, 5) / 4 if wish else 0) - (m - n))
                if m not in best or total > best[m][0]:
                    best[m] = (total, (*before, wish or Wish(None, {}, words=text[parts[n][0]:parts[m - 1][1]], start=parts[n][0], end=parts[m - 1][1])))
        return [*best[len(parts)][1]] if parts else []

    def settled(self, text):
        """read, and a second look at what stayed unclear: names and words with a slip in them, "arows stak to 500". What a slip was taken for stands in the thing that was guessed"""
        wishes, out = self.read(text), []
        whole = self.text
        for n, wish in enumerate(wishes):
            if not wish.card or wish.lacks:
                before = out[-1] if out else None
                right = self.righted(wish.words)
                self.text = right
                self.cards = self.asked(right)
                again = self.part(0, len(right), before, guess=True)
                self.text = whole
                if again and not again.lacks:
                    wish = again
            out.append(wish)
        return out

    def righted(self, text):
        """The sentence with the words of the recipes written as they are there: "stak" is stack"""
        words = vocabulary()

        def one(hit):
            word = hit[0]
            if len(word) < 4 or word in FILL or word in words or thingnames.key(word) in words or any(self.names.find(kind, word) for kind in ("item", "class", "race", "skill")):
                return word
            near = difflib.get_close_matches(word, [other for other in words if abs(len(other) - len(word)) < 3 and other[0] == word[0]], 1, 0.8)
            return near[0] if near else word
        return re.sub(r"[a-z]+", one, text)

    def asked(self, text):
        """The recipes that could be meant at all"""
        return [card for card in recipecards.all_cards() if any(pattern.search(text) for pattern in card.say) or self.by_unit(card, text)]  # a bare one is always asked: "*" fits any word

    @staticmethod
    def by_unit(card, text):
        return bool(card.takes in ("die", "dice") and re.search(r"(?<![\w.])\d* ?d ?\d+\b", text) or any(re.search(rf"\d ?{re.escape(unit)}\b|\b(?:hundred|thousand|{amounts.SMALL}) {re.escape(unit)}\b", text) for unit in card.unit))

    def part(self, start, end, before, guess=False):
        """The recipe that understands this part best -> Wish or None"""
        tried = [wish for card in self.cards if (wish := self.fits(card, start, end, before, guess))]
        if before and before.card and not before.card.answers and (wish := self.fits(before.card, start, end, before, guess, carried=True)):
            tried.append(wish)
        return max(tried, key=lambda wish: (not wish.lacks, wish.score), default=None)

    def fits(self, card, start, end, before, guess, carried=False):
        text = self.text[start:end]
        its = list(dict.fromkeys(kind for kind in (*card.of, card.takes) if kind in self.names.kinds))
        found = {kind: [one for one in self.found(kind, text, False)] for kind in its}
        said = []
        for pattern in card.say:
            for hit in pattern.finditer(text):
                longer = any(one.start <= hit.start() and hit.end() <= one.end and one.end - one.start > hit.end() - hit.start() for kind in its for one in found[kind])
                if not longer and not meets(*hit.span(), [span for span, _, _ in said]):
                    some = recipecards.pieces(hit)
                    said.append((hit.span(), sum(len(text[begins:ends].split()) for begins, ends in some), some))
        spans = [piece for _, _, some in said for piece in some]
        much, strong = self.much(text), [hit.span() for hit in STRONG.finditer(text)] if ("row", "strengths") in card.rows else []
        much = [one for one in much if not meets(one.start, one.end, strong)]
        units = [(unit.start(), unit.end()) for one in much for name in card.unit if (unit := re.compile(rf" ?{re.escape(name)}(?![\w-])").match(text, one.end))]
        rolled = card.takes in ("die", "dice") and any(one.how == "dice" for one in much)
        bare = card.bare and any(found[kind] for kind in card.of)
        if card.bare:
            if not bare:
                return None
            said, spans = [], []
        if not said and not units and not rolled and not carried and not bare or any(pattern.search(text) for pattern in card.never):
            return None
        if carried and said:
            return None
        weak = [hit.span() for pattern in card.weak for hit in pattern.finditer(text)]
        found = {kind: [one for one in some if not meets(one.start, one.end, units) and (not meets(one.start, one.end, spans) or not self.names.kinds[kind].table)] for kind, some in found.items()}
        every = [(one.start, one.end) for some in found.values() for one in some]
        found = {kind: [one for one in some if not any(start <= one.start and one.end <= end and end - start > one.end - one.start for start, end in every)] for kind, some in found.items()}  # "small shields" are no feat Small
        for kind in its[1:]:  # "elves" are no Favored Enemy: Elves, if a race is asked for first
            first = {(one.start, one.end) for one in found[its[0]]}
            if left := [one for one in found[kind] if (one.start, one.end) not in first]:
                found[kind] = left
            elif found[kind] and len(found[its[0]]) > len(found[kind]):
                found[its[0]] = [one for one in found[its[0]] if (one.start, one.end) not in {(it.start, it.end) for it in found[kind]}]
            else:
                found[kind] = []
        for kind, some in found.items():  # "leather armor has no armor check penalty": the second armor is none
            found[kind] = [one for one in some if not any(start <= one.start and one.end <= end for start, end in weak)] or some
            if card.takes == "one of" and len(found[kind]) > 1:  # "torches are on the weapons page"
                found[kind] = [one for one in found[kind] if one.words not in card.names] or found[kind]
        score = max((1.5 + words for _, words, _ in said), default=0) + 0.8 * max(0, len(said) - 1) + 2.0 * bool(units) + 2.0 * (rolled and not said)
        score += max((0.5 + len(one.words.split()) for kind in card.of for one in found[kind]), default=0) if bare else 0
        lacks, things, took, used = [], {}, [], [*spans, *units, *strong]
        value = second = None
        if card.takes == "like" or card.takes in card.of:  # "rogues hit like fighters", and the second one is the measure
            some = found[card.of[0]]
            after = [one for one in some if (LIKE if card.takes == "like" else NEEDS).search(text[:one.start])]
            if len(some) > 1 and (after or card.takes != "like"):
                value = second = after[-1] if after else some[-1]
                if card.takes != "like" and re.search(r"\b(?:no|not|without|never)\b", text[some[0].start:value.end]) and not value.guess:
                    value = value._replace(guess=True)  # that very one not any more
                found[card.of[0]] = [one for one in some if one is not value]
        for kind in card.of:
            some = [one for one in found[kind] if one is not second]
            out = [one for one in some if EXCEPT.search(text[:one.start])]
            named = [one for one in some if one not in out] or some  # "archers without point blank shot": without what else?
            out = [one for one in out if one not in named]
            if not named and not guess and before and kind in before.things and (carried or not card.field("else")):
                things[kind], score = before.things[kind], score + 1.2
                took.append(kind)
            elif named:
                rows = tuple(dict.fromkeys(row for one in named for row in one.rows if row not in {gone for other in out for gone in other.rows}))
                things[kind] = Thing(kind, rows, " and ".join(filter(None, (", ".join(one.title for one in named[:-1]), named[-1].title))), named[0].start + start, named[-1].end + start, text[named[0].start:named[-1].end], named[0].guess)
                things[kind] = things[kind]._replace(title=things[kind].title + (f" without {' and '.join(one.title for one in out)}" if out else ""))
                used += [(one.start, one.end) for one in some] + [EXCEPT.search(text[:one.start]).span() for one in out]
                score += 2
            elif guess and (near := self.found(kind, " ".join(self.unsaid(text, used, card)), True)):
                at = text.find(near[0].words)
                things[kind] = near[0]._replace(start=at + start, end=at + len(near[0].words) + start)
                used.append((at, at + len(near[0].words)))
                score += 1.5
            elif card.field("else"):
                things[kind] = self.names.find(kind, card.field("else"))[0] if self.names.find(kind, card.field("else")) else Thing(kind, (), card.field("else"))
                score += 0.7
            else:
                lacks.append(kind)
        level = next(iter(amounts.levels(text)), None)
        amount, spots = (value, [(value.start, value.end)]) if value else self.amount(card, text, much, found, level, things, spans, before if carried else None)
        used += spots
        if card.takes == "level" or any(str(side) in ("levels", "low", "last", "upto", "above") for side in (*sum(card.rows, ()), *(worth.slot for _, worth in (*card.sets, *card.new)))):
            used += [(level.start, level.end)] if level else []
        else:
            level = None
        if amount is None and "unsaid" in card.names and not carried:
            amount = ("name", "unsaid")
        if amount is None and card.takes not in ("nothing", "") and not card.answers:
            lacks.append("amount")
        elif amount is not None:
            score += 2 if spots else 1
        if carried and not spots and not any(kind not in took for kind in things):
            return None
        lost = self.unsaid(text, used, card)
        if carried and lost:  # another matter begins here
            return None
        if not card.answers and any(pattern.fullmatch(word) for word in lost for other in self.cards if other is not card and not other.bare for pattern in other.say):
            lacks.append("sense")  # "a quiver costs 5 gold" is no matter of stacks, though quivers are
        spare = [one for one in much if not meets(one.start, one.end, [*used, *weak]) and one.how not in ("step", "everybody", "nobody", "nothing")]
        if took and lost and not carried:  # "and a quiver costs 5 gold": what is a quiver?
            lacks += [kind for kind in took if kind not in lacks]
        score -= min(4, len(lost)) * 1.5 + 2.0 * len(spare)
        if card.answers:
            score -= 0.4
            named = [hit.span() for hit in FILE.finditer(text)]
            lost = [word for word in re.finditer(r"[\w'][\w'-]*", text) if word[0] in lost and not meets(*word.span(), [*((one.start, one.end) for one in much), *named])]
            lost = [word[0] for word in lost]
        return Wish(card, things, amount, level, tuple(lost), tuple(lacks), score, text, start, end, tuple(took))

    def unsaid(self, text, used, card):
        """The words that nothing here has understood"""
        weak = [*amounts.olds(text), *(hit.span() for pattern in card.weak for hit in pattern.finditer(text))]
        return [word[0] for word in re.finditer(r"[\w'][\w'-]*", text) if not meets(*word.span(), [*used, *weak]) and word[0].strip("'") not in FILL and not re.fullmatch(rf"{amounts.MORE}|{amounts.LESS}|{amounts.LITTLE}|{amounts.MUCH}", word[0])]

    def amount(self, card, text, much, found, level, things, spans, before):
        """What the recipe takes, out of this part -> (it, [(start, end)] of its words)"""
        subject = [(one.start, one.end) for kind in card.of for one in found.get(kind, ())]  # "half plate", "half-orcs"
        free = [one for one in much if not meets(one.start, one.end, subject) and (not meets(*its_number(one), spans) or one.how in ("step", "times", "nothing", "everybody", "nobody", "unlimited"))]
        negated = [hit for hit in NOT.finditer(text)]
        names = sorted(card.names, key=len, reverse=True)
        spell = lambda name: re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])")
        given = next(((("name", name), [hit.span()]) for name in names if (name not in recipecards.SPECIAL or card.takes in ("one of", "like")) and name not in ("yes", "no") for hit in spell(name).finditer(text) if not OLD.search(text[:hit.start()]) and not (text[:hit.start()].endswith("from ") and " to " in text[hit.end():])), (None, []))
        first = lambda *hows: next(((one, [(one.start, one.end)]) for how in hows for one in free if one.how in how), (None, []))
        special = lambda how: next((((("name", how), [(one.start, one.end)])) for one in free if one.how == how and how in card.names), (None, []))
        match card.takes:
            case "nothing" | "":
                return (None, [hit.span() for hit in negated])
            case "yes":
                no = bool(negated) != bool(re.search(r"\b(?:no longer (?:forbidden|banned)|without (?:any )?(?:restriction|limit)|not (?:only|just))\b", text))
                return ("name", "no" if no else "yes"), [hit.span() for hit in negated]
            case "everybody":
                if given[0]:
                    return given
                for how in ("nobody", "everybody"):
                    if (hit := special(how))[0]:
                        return hit
                return (("name", "nobody"), [hit.span() for hit in negated]) if negated and "nobody" in card.names else (("name", "everybody"), []) if re.search(r"\b(?:all|any|free|without|no)\b", text) else (None, [])
            case "one of":
                if given[0]:
                    return given
                if (hit := first(("range", "times", "set")))[0] and (name := next((name for name in names if name in (hit[0].words, re.sub(r"\D", "", hit[0].words), "-".join(map(str, hit[0].n)) if hit[0].how == "range" else "")), None)):
                    return ("name", name), hit[1]
                return (("name", "any"), [hit.span() for hit in negated]) if negated and "any" in card.names else first(("step",))
            case "die":
                if (hit := first(("dice",)))[0] and hit[0].n[0] == 1:
                    return hit[0]._replace(how="set", n=hit[0].n[1]), hit[1]
                return first(("set",), ("plus", "times"), ("step",))
            case "dice":
                return hit if (hit := first(("dice",)))[0] else first(("times", "plus"), ("step",))
            case "size":
                return first(("size",))
            case "level":
                if level:
                    return level, [(level.start, level.end)]
                for how in ("unlimited", "nothing"):
                    if (hit := special(how))[0]:
                        return hit
                if given[0]:
                    return given
                return (("name", "nothing"), [hit.span() for hit in negated]) if negated and "nothing" in card.names else (amounts.Levels(hit[0].n, hit[0].n, hit[0].start, hit[0].end, hit[0].words), hit[1]) if (hit := first(("set",)))[0] else hit
            case "like":
                return given if given[0] else first(("step",))
            case "times":
                hit = given if given[0] else first(("set", "times"))
                if given[0]:
                    return hit
                return (hit[0]._replace(how="set"), hit[1]) if hit[0] else first(("plus",), ("step",))
            case "number":
                if card.signed:
                    free = [one._replace(how="set") if one.how == "plus" and re.match(r"[+-]|plus |minus |.* (?:extra|additional)$", one.words) else one for one in free]  # "2 extra attacks" are two
                if "seconds" in card.unit:
                    free = [one._replace(n=amounts.plain(one.n * TIMES[unit[1]]), end=one.end + unit.end()) if one.how in ("set", "plus") and (unit := re.match(r" ?(second|round|minute|turn|hour)s?\b", text[one.end:])) else one for one in free]
                if "%" in card.unit:  # "30% spell failure" is a number here, and "30% less" is none
                    free = [one._replace(how="set", n=amounts.plain(one.n * 100)) if one.how == "times" and re.fullmatch(r"(?:(?:to|at|only|of) )?[\d.,]+ ?(?:%|percent)(?: of)?", one.words) else one for one in free]
                for how in ("unlimited", "nobody", "everybody", "any"):
                    if (hit := special(how))[0]:
                        return hit
                if (hit := first(("set",), ("times", "plus")))[0]:
                    return hit
                if (hit := first(("nothing",)))[0]:
                    return (("name", "nothing") if "nothing" in card.names else hit[0]._replace(how="set", n=0)), hit[1]
                if given[0]:
                    return given
                if hit := next((hit for hit in negated if hit[0] in ("no", "without", "not", "none")), None):
                    return (("name", "nothing") if "nothing" in card.names else Amount("set", 0, *hit.span(), hit[0])), [hit.span()]
                if (hit := first(("step",)))[0]:
                    return hit
                for words, way in ((amounts.UP, 1), (amounts.DOWN, -1)):
                    if hit := re.search(rf"\b(?:{words})\b", text):
                        return Amount("step", way, *hit.span(), hit[0]), [hit.span()]
                return None, []
        some = [one for one in found.get(card.takes, ()) if card.takes not in card.of]  # another row: the feat that it needs
        if "any" in card.names and (hit := re.search(rf"\b(?:any|every|all|whichever|whatever) {card.takes}\b", text)):
            return ("name", "any"), [hit.span()]
        if some:
            rows = tuple(dict.fromkeys(row for one in some for row in one.rows))
            whole = some[0]._replace(rows=rows, title=" or ".join(one.title for one in some), guess=bool(re.search(r"\b(?:no|not|without)\b[^,]*$", text[:some[0].start])))  # guess: that very one not any more
            return whole, [(one.start, one.end) for one in some]
        for how in ("any", "everybody", "nobody", "nothing"):
            if (hit := special(how))[0]:
                return hit
        if given[0]:
            return given
        negated = [hit for hit in negated if hit[0] not in ("nobody", "never")]
        return (("name", "nothing"), [hit.span() for hit in negated]) if negated and "nothing" in card.names else (None, [])
