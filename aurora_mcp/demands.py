"""What a wish asks for, one demand after another. A wish of three sentences has thirty of them, and a small model that shall keep them in its head forgets half. So the program takes them from the
wish before anybody begins, always in the user's own words. The engine knows nothing of kings and wells: the libraries hear what they know (HEARS). What none of them hears is no less asked for: it
stays in the list and counts as not met, so nothing is lost in silence. Whether something is "scary" no file can tell: that is for the user's eyes, and stands outside of the count."""
import functools
import itertools
import os
import re
from typing import NamedTuple

import colortext
import furniture
import naming
import riding
import whereto
from module_check import load_gff
from shelf import Hook

HEARS = Hook("demands.HEARS", tools=False)  # hears(the wish, what all heard the first time) -> [Demand]: what a library knows of in it. It is asked three times, and the last answer counts
WHOLE = Hook("demands.WHOLE", tools=False)  # the same as HEARS, asked before all others: nobody else hears anything inside of these words. In "greets dwarves with 'Well met!'" are neither dwarves to be made nor a well
CHECKS = Hook("demands.CHECKS", tools=False)  # check(a Demand, {name: bytes} of the module or the preview, the names of the areas that count) -> (its state, why), or None if this library can't tell. (MISSING, why, True) is the last word: there is a table, but none with chairs for four
PLACED = Hook("demands.PLACED", tools=False)  # settles(the wish, [Demand]) -> the same ones, each with the name of the place to which it belongs, and the call for each place: asked once, when all is heard
MEANT = Hook("demands.MEANT", tools=False)  # finds(words such as "the queen" or "the long table", {name: bytes}, areas) -> [(the area, its entry in the .git)]: whom or what they mean, so that one library can say where the other's things are
STATUES = Hook("demands.STATUES", tools=False)  # named(words such as "a statue of a woman", what stands right behind them) -> how many letters of that belong to the statue, too (" with a jug"), or None if this library has no such statue
# What a demand is about, in the order in which things are made: nobody can sit at a table before it stands there
KINDS = ("world", "area", "room", "thing", "person", "looks", "doing", "talk", "text", "scene", "shop", "mood", "loot", "trap", "fight", "way", "quest", "rule")
OPEN, THERE, WRONG, MISSING, CROSSED, EYES = "open", "there", "wrong", "missing", "crossed out", "for your eyes"
UNHEARD = "no library knows how to check this"
ASKED = "What was asked for:"  # so begins the count in the answer of a preview
TASTE = re.compile(r"\b(?:(?:very|really|quite|so|as) )?(?:nice(?:ly)?|pretty|beautiful(?:ly)?|scary|creepy|spooky|eerie|cool|awesome|amazing|epic|lovely|cozy|cosy|interesting|exciting|impressive|gorgeous|stunning"
                   r"|(?:lead|run|go|vanish|disappear)(?:e?s)? (?:away |off |down )?in(?:to)? the (?:dark|darkness|distance|deep|depths|fog|mist)|realistic|believable|lively|fun|funny|atmospheric|magnificent|majestic)\b", re.I)
# Words that ask for nothing by themselves: how somebody speaks to an agent, and what holds a sentence together
SMALL = set("""quietly silently calmly peacefully happily merrily cheerfully lazily idly proudly patiently gently slowly softly through stand stands standing lie lies lying hang hangs hanging lean leans leaning a about above all also am an and any are as at be been below but by can could did do does each every for from get give gives go had has have having he her here hers him his home how i i'd i'll i'm in into is it
    its just let like make makes me my need now of on one or our out please put set she should so some than that the their them then there these they this those to too up us want wants was we were what when where which while who
    around filled full live lives will with wear wears wearing hold holds holding carry carries carrying dressed clad armed would you your add build create place bring called named""".split())
LEAVE_OUT = re.compile(r'\bleave out:\s*"([^"]+)"[.\s]*', re.I)  # how the page says that the user crossed one out, and how they may type it
# Words that only ask or tell about what is there: "why doesn't the guard walk?", "the ghoul never moves". "Can you make ...?" wishes for something
OF_WHAT_IS = re.compile(r"(?:(?:and|but|so|ok(?:ay)?|hm+|hey|well|also)\b[\s,]*)*(?:(?:why|who|whom|whose|where|what|which|when|how|do|does|did|is|are|was|were|has|have|am)\b"
                        r"|(?:the|my|our|your|his|her|its|their|this|that|these|those|he|she|it|they|nobody|no one|none of|some of|one of|all of)\b(?!.*\b(?:shall|should|must|may|needs?|has to|have to)\b).*\b(?:never|not|still|stuck|only|\w+n['’]t)\b)", re.I)
END = re.compile(r"[.;:!?\n]+|,|\b(?:and|but|then)\b", re.I)


# What stands before a noun: "three old servants", "the king". And the colors that people name
FIRST = r"(?:an?|the|his|her|their|its|my|our|some|several|many|both|another|one|two|three|" + "|".join(sorted((re.escape(word) for word in naming.MORE), key=len, reverse=True)) + r"|\d{1,2})"
SHADES = r"(?:red|blue|green|white|black|brown|gold(?:en)?|silver|purple|yellow|gr[ae]y|orange|pink|violet|crimson|scarlet)"
GROUPS = re.compile(r"(?:(?P<many>[\w-]+)\s+)?(?:groups|bands|gangs|pairs|packs|squads)\s+of\s+(?:[\w-]+\s+){0,2}$", re.I)
NUMBER = re.compile(rf"(?<![\w'’-])(?:{'|'.join(sorted(map(re.escape, naming.MORE), key=len, reverse=True))}|\d{{1,2}})(?![\w'’-])", re.I)
MANY = 5  # "many candles" are at least so many


class Demand(NamedTuple):
    words: str         # as they stand in the wish: never a model's own
    kind: str = ""     # one of KINDS, "" if no library knows it
    many: int = 1      # how many of it, 0: none of it shall be there
    about: str = ""    # whose it is: the words of another demand, "two guards" for "in blue"
    start: int = -1    # where the words begin in the wish. -1: the first place where they stand
    area: str = ""     # where it was looked for
    state: str = OPEN
    why: str = ""      # what is wrong or missing, or why nobody can say it
    place: str = ""    # the name of the area where it belongs, if the wish has several places: only there it is looked for, once that area is there
    how: str = ""      # the call that brings it, written out: a small model takes it as it stands. AREA in it stands for the name of the area. A second line is another way, for when the first didn't help

    @property
    def end(self):
        return self.start + len(self.words)


OF_ITSELF = re.compile(rf"(?<=\s)(?:{'|'.join(sorted(map(re.escape, naming.MORE), key=len, reverse=True))}|\d{{1,2}})[ -](?:posters?|storey(?:ed)?|story|storied|legged|headed|handed|sided|armed|wheeled|masted|pronged|cornered|pointed|foot|meters?|metres?|seater)\b", re.I)


def number(words, noun):
    """How many: 2 of "two old guards", 2 also of "his guards", who are more than one, and 8 of "four groups of goblins" """
    if re.match(r"(?:many|lots of|plenty of|dozens of|rows of|a lot of)\b", words, re.I):
        return MANY
    words = OF_ITSELF.sub(lambda hit: "-" * len(hit[0]), words)  # one bed, and it has the four posts
    those = [int(hit[0]) if hit[0].isdigit() else naming.MORE[" ".join(hit[0].lower().split())] for hit in NUMBER.finditer(words)]
    said = next((many for many in those if many > 1), those[0] if those else 0)  # "the three guards" are three
    several = 2 if (furniture.one_of(noun.lower()) != noun.lower() or re.search(r"(?:men|children|people|mice|geese|oxen)$", noun, re.I)) and not noun.endswith("folk") and not re.match(r"some(?:thing|body|one)\b", words, re.I) else 1  # and Berta is one, as "something with tentacles" is
    groups = GROUPS.search(words[:len(words) - len(noun)])
    if groups and (of := NUMBER.search(words, groups.start() + groups[0].index(" of "), len(words) - len(noun))):  # "a pack of four wolves"
        return number(of[0], "x")
    return max(said, 2) * 2 if groups else said if said > 1 else several  # "a row of lamps" is more than one


ACTS = r"(?:roll|stir|carry|shovel|push|pull|drag|haul|load|pour|throw|chase|grind|peel|count|taste|shout|scrub|wash|dig|sew|weave|knit|lift|bake|brew|argue|laugh|weep|whisper|sing|dance|pray|kneel|drink|eat|sleep|sit|write|paint|polish|sharpen|unload|stack|throw|catch|mend|repair|sweep)"  # what several of them do, and never a noun: "two roll barrels"

STANDS = r"(?:sits?|stands?|lies?|lie|sleeps?|waits?|lives?|kneels?|hangs?|crouch(?:es)?|lurks?|rests?|squats?|lounges?|dwells?|works?|sings?|dances?|walks?|paces|plays?|drinks?|eats?|prays?|grazes?|leans?)"  # what comes before whoever does it: "in the corner sits an old man"


# What a sentence about somebody goes on with that isn't about them: "an old knight in chains, the third is empty and its door stands open"
NEXT_SUBJECT = re.compile(r"(?:,|;|\band\b)\s+(?:(?:and|but|while)\s+)?(?P<at>(?:one|another)(?:\s+of\s+the)?\s+(?:[\w-]+\s+)?(?:cells?|rooms?|chambers?|beds?|chairs?|seats?|tables?|stalls?|cages?|coffins?|graves?|tombs?|doors?|windows?|thrones?)\s+(?:is|stands?|lies|remains)\b|(?:in\s+|on\s+|at\s+)?the\s+(?:first|second|third|fourth|fifth|sixth|last|next|other)(?:\s+one)?\s+(?:is|are|has|have|stands?|lies?|something|nobody|nothing|there)\b"
                          r"|(?:the|its|his|her|their)\s+(?:(?!(?:and|who|with|in|on|at|by|to)\b)[\w-]+\s+)?(?:doors?|gates?|windows?|shutters?|walls?|floor|ceiling|roof|candles?|torch(?:es)?|lamps?|bells?)\s+(?:is|are|stands?|hangs?|burns?|creaks?|rings?|closes?|opens?|shuts?|flickers?)\b"
                          r"|(?:(?:the|distant|church|some)\s+)?(?:bells\s+(?:ring|toll|chime)|wolves\s+howl|owls\s+hoot|crickets\s+chirp|waves\s+(?:crash|roar|break)|thunder\s+(?:rolls|rumbles|roars)|gulls\s+(?:cry|scream)|ravens\s+(?:caw|cry)|crows\s+(?:caw|cry)|drums\s+(?:beat|sound)|dogs\s+bark|birds\s+sing|(?:the\s+)?wind\s+(?:howls|blows|whistles)|(?:smoke|steam|fog|mist)\s+(?:rises|drifts|curls|hangs))\b"
                          r"|(?:(?:the|some|old|dusty|dark|ghostly|glowing|magic(?:al)?|strange|enchanted|many|two|three|four|five|six)\s+){0,2}(?:books|candles|portraits|paintings|pictures|eyes|faces|chairs|swords|plates|skulls|lanterns|torches|lights|orbs|runes|crystals|shadows|banners|flags|leaves|snowflakes|feathers|sparks|embers|fireflies|cobwebs|curtains|chains)"
                          r"\s+(?:float|hover|stare|gaze|glare|look|watch|glow|glint|flicker|burn|sway|swing|hang|whirl|swirl|spin|fly|drift|fall|flutter|rattle|clatter|creak|dance|line|lie|cover|stand)\b"
                          r"|(?:the\s+(?:crowd|audience|spectators|onlookers)|everybody|everyone)\s+(?:cheers?|laughs?|claps?|roars?|boos?|applauds?|shouts?|sings?|watch(?:es)?)\b)", re.I)

STANDS_THERE = re.compile(r"(?:,\s+(?:and|but|while)|;(?:\s+(?:and|but|while))?|\bwhile)\s+(?:an?|\d+|two|three|four|five|six|seven|eight|nine|ten|twelve|some|several|many)\s+(?!(?:few|couple|pair|first|second|third|fourth|fifth|sixth|last|of)\b)"
                          rf"(?:(?!(?:and|or|who|that|which|them|these|those)\b)[\w'’-]+\s+){{1,4}}?(?:is|are|burns?|(?:(?:that|which)\s+)?{STANDS})\b"
                          r"|(?:,\s+(?:and|but|while)|;(?:\s+(?:and|but|while))?|\bwhile)\s+(?:the|his|her|their|its)\s+(?!(?:first|second|third|fourth|fifth|sixth|last|next|other)\b)(?:(?!(?:and|or|who|that|which|with|of|one|ones)\b)[\w'’-]+\s+){1,3}?(?:lies?|lie|hangs?|leans?|rests?|(?:is|are)\s+(?:hidden|locked|buried|kept|empty|full|open|broken|closed))\b"
                          r"|,\s+(?:and\s+)?an?\s+(?:(?!(?:and|or|who|that|which|with|of)\b)[\w'’-]+\s+){1,2}?(?:runs|leads|warns|points|rises|lies|hangs|leans|burns|glows|bubbles|stretches|winds|flickers|creaks|floats|drifts|reads)\b", re.I)  # "a cat sleeps in the kitchen, and a chest stands in the bedroom": the cat stood there


SOME = r"(?:an?|\d+|two|three|four|five|six|seven|eight|nine|ten|twelve|some|several|many)\s+(?!(?:few|couple|pair|of)\b)"
TELLS_OF = r"\b(?:about|of|for)\s+(?:his|her|their|its|the|\d+)\s+[^,.;:!?\n]*"
DOES_NOTHING_TO = r"(?:who|that|which)\s+(?:(?:never|always|often|only)\s+)?[a-z]+s"
ONE_MORE = (re.compile(rf"{DOES_NOTHING_TO}(?P<at>,)\s+{SOME}[^,.;:!?\n]*(?:,\s+{SOME}[^,.;:!?\n]*)*,?\s+and\s+{SOME}", re.I),  # "a keeper who never sleeps, a staircase and a chest": nobody sleeps a staircase
            re.compile(rf"{TELLS_OF}(?P<at>,)\s+(?:{SOME}[^,.;:!?\n]*\band\s+|and\s+){SOME}", re.I),  # "tells you about his lost shovel, an open grave and two crows on a fence": the grave is there, and nothing that is told of
            re.compile(r"\b(?:his|her|their)\s+(?:(?!and\b)[\w'’-]+\s+){1,3}?(?P<at>and)\s+(?:\d+|two|three|four|five|six|seven|eight|nine|ten|twelve|some|several|many)\s+(?!of\b)[a-z]", re.I))  # "mending his net and three gulls on a pier"
A_BAND_OF = r"(?:band|council|patrol|crew|gang|congregation|garrison|audience|group|pack|gang|troupe|choir|company|squad|party|team|family|circle|crowd|herd|flock|swarm|column|line|row|caravan|convoy|procession|horde|host|mob|gathering|cluster)"  # "a band of three musicians" are three, and the band is nothing beside them
ANOTHER_DOES = re.compile(rf"(?:an?|the|his|her|their|its)\s+(?:(?!(?:and|or|who|that|which|with|of|for|at)\b)[\w'’-]+\s+){{1,4}}?(?:{ACTS}(?:e?s)|carries|(?:sit|stand|sleep|wait|work|sing|play|lean|kneel)s)\s+(?!(?:for|at|and|or)\b)[a-z]", re.I)  # "her son Pip carries flour sacks"


def its_end(wish, start, end):
    """Where the words about somebody end that begin at start: at the end, or where the sentence goes on with another subject"""
    if (thing := IN_IT.match(wish, start)) and re.search(r"\bwith\s+(?:[\w'’-]+\s+){1,5}$", wish[:start] + " "):
        return thing.start("does")
    more = [hit.start("at") for said in ONE_MORE if (hit := said.search(wish, start)) and hit.start("at") < end]  # the last of the list may be somebody, and then end is before them
    return min([*(hit.start() for said in (NEXT_SUBJECT, STANDS_THERE) if (hit := said.search(wish, start, end))), *more], default=end)


IN_IT = re.compile(r"\s+(?:in|inside|on|at|before|beside|behind|around)\s+(?:it|them)\s+(?P<does>stands?|lies?|lie|hangs?|leans?|rises?|is|are)\b", re.I)  # "A hut with an old witch in it stands by the pond": it is the hut that does


FULL_OF = re.compile(r"\b(?:full\s+of|(?:filled|crowded|packed|swarming|crawling|teeming|infested|overrun)\s+(?:with|by))\s+(?=(?:[a-z-]+\s+){0,2}$)", re.I)  # "a cave full of bats": of these there are more than two


def whole(wish, start):
    """Where the words for somebody begin: "three old servants", not "servants" alone"""
    if full := FULL_OF.search(wish[:start]):
        return full.end()
    clause = re.split(r"[,.;:!?\n]|\b(?:and|with|in|at|by|on|for|where|who|whose|that|which|to|full\s+of)\b", wish[:start])[-1]
    groups = GROUPS.search(clause)
    hits = [hit for hit in re.finditer(rf"(?<![\w'’-]){FIRST}(?=\s)", clause[:groups.start() + len(groups["many"] or "") + 1] if groups else clause, re.I) if not OF_ITSELF.match(clause, hit.start())]  # "a four poster bed" is one
    if hits and re.match(rf"\s+(?:{ACTS}|(?<=one\s){ACTS}(?:e?s))\s", clause[hits[-1].end():], re.I):  # "two dwarves stir, two roll barrels, one shovels coal"
        return start
    if hits and (turned := [hit for hit in re.finditer(rf"\b{STANDS}\s+", clause[hits[-1].end():], re.I) if clause[hits[-1].end():][:hit.start()].strip() or not re.fullmatch("an?|the", hits[-1][0], re.I)]):  # "behind the bar stands Berta", "on the throne sits King Aldric"
        return start - len(clause) + hits[-1].end() + turned[-1].end()
    if hits and len(clause[hits[-1].end():].split()) < 5:
        return start - len(clause) + hits[-1].start()
    return start - len(clause) + groups.start() if groups else start


LET_IN = r"(?:secret\s+|right\s+|magic\s+)?(?:password|passphrase|pass ?word|watchword|code ?word|word|papers?|permits?|pass|tickets?|invitations?|letter of safe conduct|seal|badge)"  # what a guard asks for before somebody may go in
WHO_IS = re.compile(r"(?P<name>[A-ZÀ-Þ][\w'’-]+(?:\s+(?:the\s+)?[A-ZÀ-Þ][\w'’-]+)?)(?:\s*,|\s+is|\s+was)\s+an?\s")  # "Marta, a stout innkeeper"


A_NAME = r"[A-ZÀ-Þ](?:[\w-]|['’](?!s\b))*(?:\s+(?:(?:the|of|von|van|de)\s+)?[A-ZÀ-Þ](?:[\w-]|['’](?!s\b))*)*"
HAS_NAME = (re.compile(rf"(?:an?|the|his|her|their|our|my)\s+(?:[a-z-]+\s+)*?(?P<noun>[a-z-]+)\s*(?:,|\b(?:is|was|with|in|from|called|named)\b)(?:.*(?:\b(?:called|named|by the name of|is|was)|,))?\s*(?P<name>{A_NAME})$", re.S),
            re.compile(rf"(?:(?:Old|Young|Little|Big|Fat|Mad|Blind|Poor)\s+)?(?P<name>[A-ZÀ-Þ][\w'’-]+)\s+the\s+(?:[a-z-]+\s+)*(?P<noun>[a-z-]+)$"))
OF_RANK = r"(?:Miss|Mrs?|Mister|Madam|Madame|Dame|Sir|Lord|Lady|Father|Mother|Brother|Sister|Judge|Captain|King|Queen|Doctor|Dr|Professor)\.?"


def with_name(words):
    """("teacher", "Miss Adela Finch") of "the teacher, Miss Adela Finch", ("man", "Olda") of "a nervous man called Olda", ("caretaker", "Benno") of "Old Benno the caretaker", or None"""
    hit = next(filter(None, (one.fullmatch(re.sub(r"^[A-Z](?=(?:n|he|is|er|heir|ur|y)?\s)", lambda first: first[0].lower(), str(words))) for one in HAS_NAME)), None)
    return hit and (hit["noun"], hit["name"])


def the_one(words):
    """How to speak of somebody who stands there already: "the stout innkeeper", or by the name before what they are, "Marta" """
    if its := with_name(words):
        return its[1]
    return hit["name"] if (hit := WHO_IS.match(str(words))) else re.sub(rf"^{FIRST}\s+", "the ", str(words), flags=re.I)


def known_by(words):
    """The words by which somebody is spoken of later: "smith" and "Borin" of "the old smith Borin" or of "Borin, an old smith", and "smith" alone of "an old smith" """
    said = str(words).split()
    if its := with_name(words):
        return [its[0], next((word for word in its[1].split() if not re.fullmatch(OF_RANK, word)), its[1])]
    if hit := WHO_IS.match(str(words)):
        return [said[-1], hit["name"].split()[0]]
    names = [word for n, word in enumerate(said) if n and word[:1].isupper() and all(other[:1].isupper() for other in said[n:])]
    return [*said[:len(said) - len(names)][-1:], *([word for word in names if not re.fullmatch(OF_RANK, word)] or names)[:1]] if names else said[-1:]


def known_as(one):
    """known_by() of a person's demand. Its call may have a name that the wish tells only later: "the smith works. The smith, Borin, is .." """
    noun, *name = known_by(one.words)
    title = re.match(rf'make_person\([^)"]*"AREA", who="({A_NAME}):', getattr(one, "how", "") or "") if not name else None
    words = [word for word in title[1].split() if not re.fullmatch(OF_RANK, word)] if title and noun.lower() not in title[1].lower().split() else []
    return [noun, *(name or words[:1])]


NOTHING = Demand("", start=0)  # what the second round is told if nobody heard anything in the first: some libraries only then say what they know


def only_asks(wish):
    """Whether somebody only asks or tells about what is there, and wishes for nothing"""
    return all(OF_WHAT_IS.match(one.strip()) for one in re.split(r"(?<=[.!?\n])\s+", wish.strip()) if one.strip())


BROKE = []  # what libraries stumbled over while they read the last wish, for told()


def broke(asks, error):
    """A fault in one library must not stop the work, and nobody may miss it either: one wrong name in it, and a wish of forty people had none. Our tests stop here, and an answer names it"""
    if os.environ.get("AURORA_LOUD"):
        raise error
    said = f"{getattr(asks, '__module__', '')} stumbled over it ({type(error).__name__}: {error})"
    if said not in BROKE:
        BROKE.append(said)


BAND_OF_SOME = re.compile(rf"\b(?:an?|the)\s+(?:[a-z-]+\s+)?{A_BAND_OF}\s+of\s+(?={NUMBER.pattern}\s+(?!(?:{ACTS}|{STANDS}|and|who|that|in|on|at)\b)[a-z])", re.I)  # of "an audience of twenty villagers" twenty villagers are there, and no audience beside them


def heard(wish):
    """[Demand] of a wish, in the order in which they stand in it. Each library is asked three times, each time with what all of them heard before: only when somebody has heard the guard, another one hears what he tells of, and a third that the ship in it is none to build"""
    for said in (LEAVE_OUT, BAND_OF_SOME):
        wish = said.sub(lambda hit: " " * len(hit[0]), str(wish))  # every other word keeps its place
    full, ends = wish, [hit.start("to") for hit in whereto.ARRIVES.finditer(wish)]
    wish, rides = riding.hidden(whereto.arrives(wish))
    out = ()
    BROKE.clear()
    for n in range(3):
        out = each_heard(wish, tuple(out) or (NOTHING,) * (n > 0))
    for settles in PLACED:
        try:
            out = [*settles(wish, tuple(out))]
        except Exception as error:  # as in heard_by: then all of it belongs to one place
            broke(settles, error)
    places = {(one.start, one.words) for one in out if one.kind == "area"}
    out = [one for one in out if one.kind != "room" or (one.start, one.words) not in places]  # "a goblin lair in a cave": one cave, and not also one inside of it
    does = {one.start: one.end for one in out if one.kind == "doing"}
    out = [one for one in out if one.kind not in ("thing", "looks") or does.get(one.start, 0) < one.end or not re.match(r"[a-z]+s\b", one.words)]  # who "rocks the cradle", "picks apples" or "sews a dress" has no rocks, no picks and no dress on
    longer = {(one.start, one.end) for one in out if one.kind in ("room", "area", "thing")}
    out = [one for one in out if one.kind != "thing" or not any(start == one.start and end > one.end and wish[one.end] == " " for start, end in longer)]  # "a stone hut" is no stone
    out = [one for one in out if one.kind != "thing" or one.about or not any(other.kind == "thing" and not other.about and other.start < one.start and other.end == one.end for other in out)]  # "flour sacks" are no sacks besides
    out = [by_its_name(wish, one) for one in out]
    out = [*out, *(one for one in unheard(wish, out) if not lies_there(wish, one, out))]
    out = [one._replace(words="".join(full[one.start + n] if one.start + n in ends or one.start + n - 1 in ends else letter for n, letter in enumerate(one.words))) if any(one.start <= at < one.end for at in ends) else one for one in out]  # the user's own words
    out = mounted(full, out, rides) if rides else out
    return sorted((one._replace(how=re.sub(r"(?<=\S) {2,}(?=\S)", " ", one.how)) for one in out), key=lambda one: (one.start, one.end))  # "two burning wagons" has a hole where "burning" stood


def mounted(wish, some, rides):
    """The same demands with what riding.hidden() took out of the wish: the call for somebody names their horse, and the horse is a demand about them"""
    own = lambda one: one._replace(words=wish[one.start:one.end]) if any(one.start < end and start < one.end for start, end, _ in rides) else one
    some = [own(one) for one in some]
    for start, end, horse in rides:
        if riding.OF_STONE.search(wish[:start]):
            of = wish[:start].split()[-1]
            longer = lambda how: "\n".join(sorted((re.sub(rf"\b{re.escape(of)}\b(?! {re.escape(horse)})", lambda hit: f"{hit[0]} {horse}", way) for way in how.split("\n")),
                                                  key=lambda way: way.startswith("make_thing(")))  # a shape of a knight stands on his own feet, and the game has a statue of its own
            near = max((one.end for one in some if one.end <= start and one.kind == "thing"), default=None)
            some = [one._replace(words=wish[one.start:end] if one.end == near else one.words, how=longer(one.how)) if one.kind == "thing" and one.start < start else one for one in some]
            continue
        who = max((one for one in some if one.kind == "person" and one.many and one.start < start and not re.search(r"[.;:!?\n]", wish[one.end:start])), key=lambda one: one.start, default=None)
        if not who:
            some.append(Demand("", wish[start:end], start=start))
            continue
        bare, given = re.escape(who.words), {}
        for n, one in enumerate(some):
            if (one is who or one.about == who.words) and "make_person(" in one.how:
                how, many = re.subn(rf'(who="(?:[^":]{{1,40}}: )?(?:{bare}|the {re.escape(who.words.split(" ", 1)[-1])}))(?![\w\'’-])', lambda hit: f"{hit[1]} {horse}", one.how, flags=re.I)
                given[n] = one._replace(how=how if many else re.sub(r'(who="[^"]*)"', lambda hit: f'{hit[1]}, {horse}"', one.how))
        some = [given.get(n, one) for n, one in enumerate(some)]
        who = next(one for one in some if one.kind == "person" and one.start == who.start)
        some.append(Demand(wish[start:end], "looks", about=who.words, start=start, place=who.place, how=who.how))
    return some


def by_its_name(wish, one):
    """Of "a mountain pass" somebody heard the mountain, and the area is called Mountain Pass: then all of these words are heard"""
    name = re.match(rf"(?:{FIRST}\s+)?{re.escape(one.place)}(?![\w'’-])", wish[one.start:], re.I) if one.kind == "area" and one.place and one.start >= 0 else None
    return one._replace(words=name[0]) if name and len(name[0]) > len(one.words) else one


LAND = re.compile(r"\b(?:lakes?|rivers?|streams?|brooks?|seas?|ocean|coast|shore|beach|ponds?|swamps?|marsh(?:es)?|forests?|woods?|mountains?|hills?|deserts?|fields?|meadows?)$", re.I)


def lies_there(wish, one, some):
    """Whether these words only say that a place lies in its land: "a village beside a lake" has the lake in the same area, and whoever is in the village is beside it"""
    if one.state != OPEN or not re.fullmatch(r"(?:right |close |near )?(?:beside|near|next to|close to|close|along|around|by|at)", one.words, re.I):
        return False
    before, after = (next((other for other in some if other.kind in ("area", "room") and (wish[other.end:one.start] if side else wish[one.end:other.start]).isspace()), None) for side in (1, 0))
    return bool(before and after and before.place == after.place and LAND.search(after.words))


def each_heard(wish, before):
    """What the libraries hear, each once, in the user's own words"""
    out, left = apart(wish, before)
    long_ago, told = tales(before)
    for hears in HEARS:
        for one in heard_by(hears, left, before, wish, out):
            if one.kind not in ("talk", "quest") and any(start <= one.start < end for start, end in (told if one.kind == "mood" else long_ago)):
                continue
            out.append(one)
    return out


TALE = re.compile(r"\b(?:tells?|telling|speaks?|talks?|sings?|dreams?|boasts?|complains?|remembers?|knows?|warns?|explains?|whispers?|confess(?:es)?)\b(?:\s+[\w'’-]+){0,4}?\s+(?P<tale>(?:of|about|how|why|when|where|who|what|that|the (?:way|day|night|time))\b.*)$", re.I | re.S)
LONG_AGO = re.compile(r"\b(?:was|were|had|lost|sank|came|fell|died|drowned|killed|slew|stole|took|broke|burnt|fled|fought|found|went|left|ate|built|saw|once|long ago|years ago)\b|\b(?:is|are)\s+(?:dead|gone|missing|lost)\b"
                      r"|\b(?:that|who|which|he|she|they|it|never|and)\s+(?!need|feed|breed|speed|bleed)[a-z]{2,}ed\b", re.I)


def tales(some):
    """Where somebody tells a story -> ([(start, end)] of what was long ago, [the same of each story]). Of "the storm that sank his ship" is nothing in the tavern where it is told, not even the ship. "Warns of the
    troll under the bridge" is about somebody who is there"""
    told = [(one.start + hit.start("tale"), one.end, hit["tale"]) for one in some if one.kind == "talk" and (hit := TALE.search(one.words))]
    return [(start, end) for start, end, words in told if LONG_AGO.search(words)], [(start, end) for start, end, _ in told]


TOLD_OF = re.compile(r"\b(?:tells?|knows?|speaks?|talks?|whispers?|warns?|dreams?|asks?|confess(?:es)?|complains?)\s+(?:[\w'’]+\s+){0,3}?(?:of|about|for|where)\s+(?:(?:an?|the|his|her|their|my|its)\s+)?$", re.I)


ONE_ALONE = re.compile(r"(?:^|[.;!?\n]\s*)(?:an?\s+(?:[a-z-]+\s+){0,4}?(?!(?:who|that|which|and|or)\b)[\w'’-]+|(?-i:[A-ZÀ-Þ][\w'’-]+))\s+$", re.I)
AND_ANOTHER = re.compile(rf"\s*(?:,|,?\s*\band\b)\s*(?:an?|the|his|her|their|{NUMBER.pattern})\s", re.I)  # "A merchant greets the guests, a dog sleeps": without a word between them both would sleep
SUBJECT = re.compile(r"(?:^|[.;!?\n]\s*)(?:the|his|her|their|our|my)\s+(?:[a-z-]+\s+){0,3}?[\w'’-]+\s+$", re.I)  # "The mayor greets everybody": without anything that he does he would be somebody who is only spoken of


GREETED = re.compile(r"(?P<does>(?:^|.*\s)(?:greet|welcom|salut|hail)(?:e?s|ing)?)\s+(?P<whom>(?:the|an?|his|her|their)\s+(?:[\w'’-]+\s+)?(?!(?:player|visitor|guest|stranger|travell?er|newcomer|customer|other|rest|party|hero|adventurer)\b)(?P<who>[a-z-]+))$", re.I)


def who_is_greeted(one, wish):
    """Where in "greets the guard" the guard begins, if that is one person of whom the wish says nothing else: somebody has to stand there. -1 for "greets dwarves", and for a guard who is there anyway"""
    hit = GREETED.match(one.words) if one.kind == "doing" else None
    who = hit["who"].lower() if hit else ""
    if not hit or furniture.one_of(who) != who or who.endswith("s") or any(furniture.one_of(word) == who for word in re.findall(r"[a-z-]+", f"{wish[:one.start]} {wish[one.end:]}".lower())):
        return -1
    return hit.start("whom")


def apart(wish, before=()):
    """What a library hears as a whole, and the wish without it -> ([Demand], the wish, where every other word keeps its place). Whoever looks for people and things in a wish by itself looks into that one:
    of "four goblins ambush the party" nobody stands there"""
    out, left = [], wish
    for hears in WHOLE:
        for one in heard_by(hears, wish, before, wish, out):
            if one.kind == "thing" and TOLD_OF.search(wish[:one.start]):
                continue  # "a monk knows of a hidden door" asks for his words, and for no door
            out.append(one)
            does = "waits" if one.kind in ("talk", "doing") and len(one.words) > 6 and (SUBJECT.search(left[:one.start]) or ONE_ALONE.search(left[:one.start]) and AND_ANOTHER.match(wish, one.end)) else ""
            ends = "." if re.search(r"[.!?]['\"”’]$", one.words) and re.match(r"\s+[A-ZÀ-Þ]", wish[one.end:]) else " "  # 'greets everybody with "Welcome!" Berta is a baker'
            if (at := who_is_greeted(one, wish)) > 6:
                left = left[:one.start] + "beside".ljust(at) + left[one.start + at:]
                continue
            left = left[:one.start] + does.ljust(len(one.words) - 1) + ends + left[one.end:]
    films = [one for one in out if one.kind == "scene"]  # the words that appear in a cutscene are a part of it
    out = [one for one in out if one.kind == "scene" or not any(film.start <= one.start and one.end <= film.end for film in films)]
    screen = [one for one in out if one.kind == "text"]  # "when somebody comes in, 'You feel cold' appears on the screen": nobody there says it
    return [one for one in out if one.kind == "text" or not any(text.start <= one.start and one.end <= text.end for text in screen)], left


JOINTS = r"(?:and|with|but|then|plus|also|where|in which|on which|at which|of|for|there|while)"


def without(text, some):
    """A wish without these demands and what joined them to the rest: "a crypt where four skeletons ambush the party, and an old priest" -> "a crypt, and an old priest" """
    for one in sorted(some, key=lambda one: -one.start):
        before, after = re.sub(rf"(?:[ \t,;]*\b{JOINTS})*[ \t,;]*$", "", text[:one.start], flags=re.I), text[one.end:]
        if before.endswith(":"):  # "Last chamber: four goblins ambush the party, a chest": that name goes only if nothing else stands behind it
            if after.strip(" \t")[:1] in ("", ".", ";", "!", "?", "\n"):
                before = before[:max(before.rfind(sign) for sign in ".;!?\n") + 1]
            else:
                before, after = f"{before} ", re.sub(rf"^(?:[ \t,;:]*\b{JOINTS}\b)*[ \t,;:]*", "", after, flags=re.I)
        if not before or before[-1] in ".!?\n":
            after = re.sub(rf"^(?:[ \t,;:.!?]*\b{JOINTS}\b)*[ \t,;:.!?]*", "", after, flags=re.I)
            after = after.removeprefix("\n") if before[-1:] in ("", "\n") else f" {after}"
        elif after.strip() and before[-1] != " " and after.lstrip(" \t")[0] not in ",.;:!?\n":
            before += ","
        text = before + after
    return text.strip() if any(word.lower() not in SMALL for word in re.findall(r"[^\W_][\w'’-]*", text)) else ""  # not "please" alone


def the_doer(wish, folk, at):
    """The one of these who does what stands at this place: whoever is told of last before it, and in "a merchant followed by a dog greets the guests" the merchant. None if nobody is"""
    those = [one for one in folk if one.start < at]
    if those and not re.search(r"[^\s,]", re.sub(r"^\s+(?:with|in)\s+[^.,;:!?\n]*", "", wish[those[-1].end:at])) and (first := behind_by(wish, those)) and first[0]:
        return first[0]
    return those[-1] if those else None


def behind_by(wish, those):
    """(who is told of before "followed by" or None,) if the last one of these stands behind such a word: what comes next is no longer said of the dog. "A chest guarded by a knight and a wizard" has nobody before it.
    None if the last one is told of for himself"""
    first = len(those) - 1
    while first >= 0 and not (by := whereto.by_whom(wish, those[first].start)):
        if not first or not re.fullmatch(r"(?:\s+(?:with|in)\s+[^.,;:!?\n]*?)?\s*(?:,\s*(?:and\s+)?|\band\s+)", wish[those[first - 1].end:those[first].start], re.I):
            return None
        first -= 1
    if first < 0 or by["is"]:  # "it is guarded by a troll, and a merchant waits": that sentence is over
        return None
    return those[first - 1] if first and not re.search(r"[.;:!?\n]", wish[those[first - 1].end:by.start()]) else None,


def heard_by(hears, text, before, wish, so_far):
    """What one library hears in this text, each with its place in the wish"""
    try:
        found = [*hears(text, before)]
    except Exception as error:  # what it would have heard stays in the list as unheard
        return broke(hears, error)
    for one in found:
        if one.start >= 0 and "  " in one.words and text.startswith(one.words, one.start):  # "sings in the            Inn": a name that somebody else has heard as a whole
            one = one._replace(words=wish[one.start:one.start + len(one.words)])
        start = one.start if one.start >= 0 and wish.startswith(one.words, one.start) else wish.find(one.words)
        if start < 0 or not one.words.strip() or one.kind not in KINDS or any((start, one.words, one.kind) == (other.start, other.words, other.kind) for other in so_far):
            continue  # words that the user never said are no demand of theirs
        yield one._replace(start=start)


def is_named(words, end, some):
    """Whether these words are only the name of somebody who was asked for already, and what they say or do begins right behind it: "Pip" of "Pip has lost her slate" """
    said = [word for word in words.split() if not re.fullmatch(OF_RANK, word)]
    return bool(said) and all(word[:1].isupper() for word in said) and any(0 < one.start - end < 3 and one.kind in ("talk", "quest", "doing", "shop") for one in some) and any(
        one.kind == "person" and one.many == 1 and set(said) <= set(re.findall(r"[^\W_][\w'’-]*", one.words)) for one in some)


NAMES_A_THING = re.compile(r"\s+(?:lamps?|lights?|lanterns?|signs?|troughs?|barrels?|jugs?|buckets?|pumps?|tanks?|wheels?|mills?|carts?|wagons?|wardens?|guards?|lil(?:y|ies)|bottles?|skins?|jars?|butts?|urchins?|musicians?|vendors?|sellers?|traders?|preachers?|performers?|artists?|cleaners?|sweepers?|dogs?|cats?|kids?|children)\b", re.I)  # "a street lamp" and "a tavern sign" ask for no street and no tavern
WHERE_NOW = re.compile(r"(?:outside|inside|front of (?:the|his|her|their|its|it)(?: [\w'’-]+)?)", re.I)  # "Outside, in the market square, a crier ..", "In front of the courthouse lies the market square"


IN_A_TOWN = re.compile(r"(?:an?\s+)?(?:(?!(?:and|or|with|of)\b)[\w'’-]+\s+){0,3}?(?:cit(?:y|ies)|towns?|villages?|ports?|harbou?rs?|capital|settlement|metropolis|kingdom|empire)", re.I)  # "a smithy in a dwarven city": who tells of its inside wants the smithy, see sites.ITS_LAND
BY_A_PLACE = re.compile(r"(?:right |just |very )?(?:beside|near|nearby|close|edge|outskirts|border|margin|(?:hidden )?(?:high|deep|far)(?: up)?)", re.I)  # "a camp at the edge of a forest": one area has both


def unheard(wish, some):
    """What is left of the wish: a demand for each piece of a sentence that says something and that no library heard"""
    left = list(wish)
    for one in some:
        left[one.start:one.end] = "\0" * len(one.words)
    out = []
    for hit in TASTE.finditer("".join(left)):
        out.append(Demand(hit[0], start=hit.start(), state=EYES))
        left[hit.start():hit.end()] = "\0" * len(hit[0])
    text, start = "".join(left), 0
    for end in [hit.span() for hit in re.finditer(rf"\0+|{END.pattern}", text, re.I)] + [(len(text), len(text))]:
        says = [hit for hit in re.finditer(r"[^\W_][\w'’-]*", text[start:end[0]]) if hit[0].lower().replace("’", "'") not in SMALL]
        if says:
            first, last = start + says[0].start(), start + says[-1].end()
            if not (len(says) == 1 and re.search(r"\bthe\s+$", wish[:first], re.I) and any(one.kind in ("area", "room", "thing", "person") and re.search(rf"\b{re.escape(furniture.one_of(wish[first:last].lower()))}\b", one.words.lower()) for one in some)
                    or is_named(wish[first:last], last, some)
                    or wish[first:last].lower() == "empty" and re.search(r"\b(?:is|are|stands?|remains?|lies)\s+$", wish[:first], re.I) and any(one.kind in ("room", "thing") and 0 < first - one.end < 10 for one in some)
                    or IN_A_TOWN.fullmatch(wish[first:last]) and re.search(r"\b(?:in|of|by|near|at)\s+(?:the\s+)?$", wish[:first], re.I) and any(one.kind in ("area", "room") and one.many and 0 < first - one.end < 12 and not re.search(r"[.;:!?\n]", wish[one.end:first]) for one in some)
                    or wish[first:last].lower() in ("room", "place", "area") and re.search(r"\b(?:of|in|from|across|through) the\s+$", wish[:first], re.I)  # "in the middle of the room" is said already
                    or wish[first:last].lower() in {one.place.lower() for one in some if one.kind == "area"}  # "on the green of Applewick": the area is called so
                    or WHERE_NOW.fullmatch(wish[first:last]) and any(one.place and 0 <= one.start - last < 60 for one in some) and any(one.kind == "area" for one in some)  # who comes then has that place
                    or re.fullmatch(r"(?:up|down)stairs", wish[first:last], re.I) and any(one.kind == "area" and 0 < one.start - last < 20 and "tairs" in one.how for one in some)  # "Upstairs there are three bedrooms", and the stairs lead to them
                    or BY_A_PLACE.fullmatch(wish[first:last]) and any(one.kind in ("area", "room") and one.many and 0 < one.start - last < 9 for one in some) and any(one.kind in ("area", "room") and one.end <= first for one in some)
                    or re.fullmatch(rf"{NUMBER.pattern} of (?:them|these|those) \w+", wish[first:last], re.I) and any(one.kind == "person" and 0 < one.start - last < 3 for one in some)):  # "in six of them lie sick people"
                out.append(Demand(wish[first:last], start=first, why=UNHEARD))  # but "In the forest a hermit sleeps", after "a forest in the north", says only where he is
        start = end[1]
    return out


@functools.lru_cache(24)
def opened(data):
    """The fields of a file, only to look at: thirty checks read the same area, and once takes long enough"""
    return load_gff(data)[0]


def homes(some, files, areas):
    """{the name of a place: its area, if it is there}: as people see it, or as the file is called"""
    names = {}
    for area in areas if any(one.place for one in some) else ():
        try:
            names[area] = colortext.title(opened(files[f"{area}.are"])["Name"]).lower()
        except Exception:  # an area without a name, or one that nobody can read: then it is looked for everywhere, as before
            continue
    return {place: next((area for area, name in names.items() if place.lower() in (name, area)), "") for place in {one.place for one in some if one.place}}


def checked(some, files, areas):
    """The same demands, each with its state as the files show it. What nobody can check stays open, and so does what a faulty check says"""
    out, every, home = [], areas, homes(some, files, areas)
    for one in some:
        areas = (home[one.place],) if home.get(one.place) else every
        if one.state in (CROSSED, EYES):
            out.append(one)
            continue
        how, state, why, best = one.how, OPEN, UNHEARD, THERE if one.many else WRONG  # a smithy inside or outside: who has seen it is right, also of what shall not be there
        for check in CHECKS if one.kind else ():
            try:
                its = check(one, files, areas)
            except Exception:  # a table or picture of the game that isn't there: then nobody has seen it, and it doesn't count
                continue
            if its and its[0] in (THERE, WRONG, MISSING) and len(its) > 2:  # this library knows better than all others, and maybe also what is to be done now: a village with one house needs houses, not another village
                state, why, how = *its[:2], its[3] if len(its) > 3 else how
                break
            if its and its[0] in (THERE, WRONG, MISSING):
                state, why = its if state == OPEN or its[0] == best else (state, why)
                if its[0] == best:
                    break
        if state == OPEN and one.place and one.many == 1 and one.how.startswith("new_area("):  # no library knows how "a school" looks, but whether there is an area of that name, anybody sees. "Three chambers" are no name
            state, why = (THERE, "") if home.get(one.place) else (MISSING, f"there is no area called {one.place}")
        out.append(one._replace(state=state, why=why, how=how, area=areas[0] if len(areas) == 1 else ""))
    return [of_those_there(one, out) for one in out]


def of_those_there(one, some):
    """The same demand, but its call speaks of "the cook" if a cook is there already: "A cook stirs the soup" said once more brought a second one, and then a third"""
    if one.kind not in ("doing", "looks") or one.state not in (MISSING, WRONG) or not one.about:
        return one
    who = next((each for each in some if each.kind == "person" and each.words == one.about and each.state == THERE and each.many), None)
    same = who and re.compile(rf'(who="){re.escape(who.words)}(?=[\s,"\\])')
    if same and same.search(one.how):  # what they have was said when they were made: with that again in the sentence it is about one more
        one = one._replace(how=re.sub(r"(?:, (?:not hostile|without weapons))+(?=\"|\\\\n)", "", same.sub(lambda hit: hit[1] + the_one(who.words), one.how)))
    return one


def next_door(some, files, links, area, most=8):
    """The same demands of one area, and what is missing there but stands where its ways lead to: a wish with a village, its tavern and the cellar below is one wish, and Marta behind the bar
    was "missing" in the village. links: as in gameplay.transitions -> (the demands, {another area: [its words]})"""
    left, others, found = [area], [], {}
    while left and len(others) <= most:
        here = left.pop(0)
        others.append(here)
        left += [to for to in dict.fromkeys(link["to_area"] for link in links if link["from_area"] == here and link["to_area"]) if to not in others and to not in left]
    out = [*some]
    for other in others[1:]:
        todo = [n for n, one in enumerate(out) if one.state in (MISSING, WRONG) and one.many]
        for n, its in zip(todo, checked([out[n] for n in todo], files, (other,))):
            if its.state == THERE:
                out[n] = its._replace(area=other)
                found.setdefault(other, []).append(its.words)
            elif (its.state, out[n].state) == (WRONG, MISSING):  # she is there, but doesn't ask for anything yet: better than "nobody is there who could"
                out[n] = its._replace(area=other)
    return out, found


def meant(words, files, areas):
    """[(area, its entry in the .git)] of all that these words mean, whichever library knows it"""
    out = []
    for finds in MEANT:
        try:
            out += [one for one in finds(words, files, areas) or () if not any(one[1] is other[1] for other in out)]
        except Exception:  # as in checked
            continue
    return out


def spot(entry):
    """(x, y, z) of something in a .git, in meters: people and things have other names for it"""
    return tuple(float(entry.get(name, entry.get(f"{name}Position", 0))) for name in "XYZ")


def counted(some):
    """(how many are met, of how many). What the user crossed out and what only their eyes can judge don't count; what nobody can check counts as not met"""
    of = [one for one in some if one.state not in (CROSSED, EYES)]
    return sum(one.state == THERE for one in of), len(of)


def share(met, of):
    """In percent, never rounded up: 94.9 are 94"""
    return met * 100 // of if of else 100


def told(some, most=8, beside=()):
    """The count in a few lines, for an answer. beside: {the name of another area: [the words that came true there]}"""
    met, of = counted(some)
    with_whom = lambda one: f"{one.words!r}" + (f" ({one.about})" if one.about else "") + (f": {one.why}" if one.why and one.why != UNHEARD else "")
    group = lambda title, those: [f"{title}: {'; '.join(map(with_whom, those[:most]))}{f'; and {len(those) - most} more' if len(those) > most else ''}."] if those else []
    lines = [f"{met} of {of} demands of the user were found in the files ({share(met, of)} %)."] if of else []
    lines += [f"Of these in {name}, where a way leads from here: {'; '.join(words[:most])}{f'; and {len(words) - most} more' if len(words) > most else ''}." for name, words in dict(beside).items()]
    lines += group("Missing", [one for one in some if one.state == MISSING]) + group("Not as they said", [one for one in some if one.state == WRONG]) + group("No library can check, so look yourself", [one for one in some if one.state == OPEN])
    lines += [f"A fault of ours, and none of this wish: {'; '.join(BROKE[:3])}. What that library would have heard is missing here. Look at the wish yourself."] if BROKE else []
    return "\n".join(lines + ([f"For the user's own eyes: {', '.join(one.words for one in some if one.state == EYES)}."] if any(one.state == EYES for one in some) else []))


def short(some, most=5):
    """The count for the user, in one or two sentences: "31 of 33. Missing: a cook; blue (the queen)." """
    met, of = counted(some)
    names = lambda those: "; ".join(one.words + (f" ({one.about})" if one.about else "") for one in those[:most]) + (f" and {len(those) - most} more" if len(those) > most else "")
    groups = (("Missing", [one for one in some if one.state == MISSING]), ("Not as you said", [one for one in some if one.state == WRONG]), ("I can't check", [one for one in some if one.state == OPEN]),
              ("For your own eyes", [one for one in some if one.state == EYES]))
    return " ".join([f"{met} of {of} that you asked for." if of else "", *(f"{title}: {names(those)}." for title, those in groups if those)]).strip()


def filled(one, tries=0, area=""):
    """The same call with its area in it: where this one belongs, or else the one that is worked on"""
    return way(one, tries).replace("AREA", one.area or one.place or area or "the area")


def gap(some, area="", most=5):
    """What is still missing of what is only shown so far, for the end of a preview's answer, with the call that brings the first of it. "" if nothing is, for then there is nothing to do"""
    met, of = counted(some)
    left = [one for one in in_order(some) if one.state in (MISSING, WRONG)]
    if not left:
        return ""
    names = "; ".join(one.words + (f" ({one.about})" if one.about else "") + (f": {one.why}" if one.state == WRONG and one.why else "") for one in left[:most]) + (f"; and {len(left) - most} more" if len(left) > most else "")
    blind = sum(one.state == OPEN for one in some)
    call = next((said for one in left if 0 < len(said := filled(one, area=area)) < 200), "")  # of a cart track nobody knows a call, but of the shrine after it
    return (f"{ASKED} {met} of {of} are there. Missing: {names}." + (f" {blind} more can't be checked." if blind else "") + " Add what is missing to this preview before you ask for the yes."
            + (f" First: {call}" if call else ""))


# In which order a long wish is made, for people and models alike: (what the part is called, the kinds in it)
PARTS = (("The place, in one new_area call with rooms and mood", ("world", "area", "room", "way", "mood")), ("What stands there", ("thing",)), ("Who is there, all in one make_person call with a line for each, dressed and busy as I said", ("person",)),
         ("What they say", ("talk", "quest")), ("What appears on the screen", ("text", "scene")), ("What they sell", ("shop",)), ("What lies and waits there", ("loot", "trap", "fight")), ("And also", ("rule", "")))
LONG = 12  # demands: a shorter wish needs no order


def outline(some):
    """A long wish in the order in which it is best made, in the user's words: a small model that begins with what was said last puts people into a hall that isn't there. "" for a short one"""
    of = [one for one in some if one.state not in (CROSSED, EYES)]
    if len(of) < LONG:
        return ""
    parts = [(title, [one.words for one in of if one.kind in kinds]) for title, kinds in PARTS]
    return "\n".join(f"{n}. {title}: {'; '.join(dict.fromkeys(words))}" for n, (title, words) in enumerate((part for part in parts if part[1]), 1))


def way(one, tries=0):
    """The call that brings it, another one after each try if its library knows several"""
    ways = one.how.split("\n")
    return ways[min(tries, len(ways) - 1)]


def next_ones(some, tries=None, most=6, ways=3):
    """What a model shall do next: the missing and wrong ones of the kind that comes first in the order of making, at most so many, for more it forgets. What was tried `ways` times is left alone,
    and what belongs to somebody or something that isn't there at all comes along with it. tries: {(where it begins, its words): how often}"""
    tries, gone = tries or {}, {one.words for one in some if one.kind in ("person", "thing") and not one.about and one.state == MISSING}
    left = [one for one in in_order(some) if one.state in (MISSING, WRONG) and tries.get((one.start, one.words), 0) < ways and one.about not in gone]
    left = [*itertools.takewhile(lambda one: one.kind == left[0].kind, left)]  # goods beside a merchant wait until the merchant is there
    return [one for one in left if tries.get((one.start, one.words), 0) == tries.get((left[0].start, left[0].words), 0)][:most]


class Ledger:
    """The wish that is worked on now, kept by the server and not by a model: it outlives a talk that grows too long, and it counts what the files hold, whatever anybody says of it"""
    def __init__(self):
        self.words, self.module, self.before, self.some, self.seen, self.crossed = "", None, {}, [], None, set()

    def cross(self, words):
        """The user crossed something out: 'Leave out: "a dog"' -> whether it was said"""
        gone = {" ".join(one.lower().split()) for one in LEAVE_OUT.findall(str(words))}
        self.crossed |= gone
        self.some = [one._replace(state=CROSSED, why="") if one.words.lower() in self.crossed else one for one in self.some]
        return bool(gone)

    def now(self, words, module, files, before=None):
        """[Demand] of the user's words with their states. Only the areas count that changed since the wish began: who stood there before was not made for it. before: the files as they were then,
        if the wish is first heard of when a part of it is shown already"""
        parts = {name: data for name, data in files.items() if name[-4:] in (".are", ".git", ".utc", ".uti", ".utp", ".utd", ".utm", ".dlg", ".jrl", ".2da", ".ifo")}  # a table: one for a hak, as it is only shown so far. module.ifo: rules of the whole module
        if not (self.words and words.startswith(self.words.rstrip(" ."))) or module != self.module:  # what they add to a wish belongs to it
            self.before, self.module, self.seen, self.crossed = before or parts, module, None, set()
        if words != self.words:
            self.some, self.seen, self.words = heard(words), None, words
            self.cross(words)  # with what they crossed out before
        if self.seen != parts:
            areas = tuple(sorted({name[:-4] for name, data in parts.items() if name[-4:] in (".are", ".git") and self.before.get(name) != data}))
            self.some, self.seen = self.elsewhere(checked(self.some, files, areas), files, areas), parts
        return self.some

    @staticmethod
    def elsewhere(some, files, areas):
        """What belongs to the first place of a wish only because no other one is said for it, is looked for in all that was made for this wish: the barrels stand in the cellar, and were missing in the village"""
        first = next((one.place for one in sorted(some, key=lambda one: one.start) if one.kind == "area" and one.place), "")
        if len(areas) < 2 or not first or not (home := homes(some, files, areas).get(first)):
            return some
        mine = [one for one in some if one.place == first and one.kind != "area"]
        found = iter(next_door(mine, files, [{"from_area": home, "to_area": other} for other in areas if other != home], home)[0])
        return [next(found) if one.place == first and one.kind != "area" else one for one in some]

    def look_again(self):
        """A hak was written. A rule of the game that was asked for stands in there, and no file of the module tells of it"""
        self.seen = None


BY_SOMEBODY = re.compile(r'^furnish\([^\n]*?what="[^"]*?\b(?:behind|before|beside|next to|near|in front of|above|over)\s+(?:(?:the|an?|his|her|their)\s+)?([^",]+)"', re.I)  # "a painting behind the judge"


KEEPS = re.compile(r"\s+(?:(?:who|also|now|still)\s+)*(?:sells?|offers?|trades?|deals?|keeps?|runs?|has|have)\b")


def made_with(one):
    """By which words somebody is known whom this brings along, in small letters: a person, or whoever keeps a new shop, "the merchant Ada sells wool" """
    if one.kind == "shop" and (who := KEEPS.split(one.words, maxsplit=1)[0]) != one.words:
        return {word.lower() for word in known_by(who)}
    return {word.lower() for word in known_as(one)} if one.kind == "person" else set()


def in_order(some):
    """As they are made: the kinds one after another, and in each as they were said. What nobody knows comes last, and a cellar comes after the house in which it is"""
    own = lambda one: (KINDS.index(one.kind) if one.kind in KINDS else len(KINDS), one.start)
    makes = {}
    for one in some:
        for name in re.findall(r'^new_area\(name="([^"]+)"', one.how):
            makes.setdefault(name, one)

    beside = {}  # what stands next to somebody comes after them: "a merchant sells wool"
    for one in some:
        first = one.how.split("\n")[0]
        if one.kind in KINDS and (hit := re.search(r'next_to"?\s*[:=]\s*"([^"]+)"', first) or BY_SOMEBODY.match(first)) and one.kind != "person":
            said = {hit[1].lower(), re.sub(r"^(?:the|an?|his|her|their)\s+", "", hit[1].lower())} | ({" ".join(hit[1].lower().split()[-n:]) for n in (1, 2)} if hit.re is BY_SOMEBODY else set())  # "before Judge Harrow" is before Harrow, too
            who = next((each for each in some if each.many and said & made_with(each)), None) or next((each for each in some if each is not one and each.kind == "thing" and hit[1].lower() in map(str.lower, re.findall(r'^make_\w+\([^\n]*?\bname="([^"]+)"', each.how))), None)
            if who and own(who) > own(one):  # a rack beside the Weapon Stall: first the stall
                beside[one] = who

    def when(one):
        if one in beside:
            return own(beside[one])[0], float("inf"), one.start  # when all people are there
        inside = re.match(r'new_area\((?:(?!, then |\n).)*?inside_of="([^">]+?) > ', one.how)
        first = makes.get(inside[1]) if inside else None
        return max(own(one), (*own(first), one.start)) if first and first is not one else own(one)
    return sorted(some, key=when)


def ticks(some):
    """The list for the preview page: [{"words", "state", "why", "area", "about"}], in the order in which it was said"""
    return [{"words": one.words, "state": one.state, "why": one.why, "area": one.area, "about": one.about} for one in some]


def plain(some):
    """As a list that can be written down as JSON"""
    return [one._asdict() for one in some]


def read(rows):
    """And back again. What an older or newer version wrote besides is left out"""
    return [Demand(**{name: value for name, value in row.items() if name in Demand._fields}) for row in rows]
