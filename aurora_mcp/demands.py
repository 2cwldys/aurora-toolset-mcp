"""What a wish asks for, one demand after another. A wish of three sentences has thirty of them, and a small model that shall keep them in its head forgets half. So the program takes them from the
wish before anybody begins, always in the user's own words. The engine knows nothing of kings and wells: the libraries hear what they know (HEARS). What none of them hears is no less asked for: it
stays in the list and counts as not met, so nothing is lost in silence. Whether something is "scary" no file can tell: that is for the user's eyes, and stands outside of the count."""
import re
from typing import NamedTuple

from shelf import Hook

HEARS = Hook("demands.HEARS", tools=False)  # hears(the wish, the demands so far) -> [Demand]: what a library knows of in it
CHECKS = Hook("demands.CHECKS", tools=False)  # check(a Demand, {name: bytes} of the module or the preview, the names of the areas that count) -> (its state, why), or None if this library can't tell
# What a demand is about, in the order in which things are made: nobody can sit at a table before it stands there
KINDS = ("world", "area", "room", "thing", "person", "looks", "doing", "talk", "mood", "loot", "trap", "way", "quest")
OPEN, THERE, WRONG, MISSING, CROSSED, EYES = "open", "there", "wrong", "missing", "crossed out", "for your eyes"
UNHEARD = "no library knows how to check this"
TASTE = re.compile(r"\b(?:(?:very|really|quite|so|as) )?(?:nice(?:ly)?|pretty|beautiful(?:ly)?|scary|creepy|spooky|eerie|cool|awesome|amazing|epic|lovely|cozy|cosy|interesting|exciting|impressive|gorgeous|stunning"
                   r"|realistic|believable|lively|fun|funny|atmospheric|magnificent|majestic)\b", re.I)
# Words that ask for nothing by themselves: how somebody speaks to an agent, and what holds a sentence together
SMALL = set("""a about above all also am an and any are as at be been below but by can could did do does each every for from get give gives go had has have having he her here hers him his how i i'd i'll i'm in into is it
    its just let like make makes me my need now of on one or our out please put set she should so some than that the their them then there these they this those to too up us want wants was we were what when where which while who
    will with wear wears wearing hold holds holding carry carries carrying dressed clad armed would you your add build create place bring called named""".split())
END = re.compile(r"[.;:!?\n]+|,|\b(?:and|but|then)\b", re.I)


class Demand(NamedTuple):
    words: str         # as they stand in the wish: never a model's own
    kind: str = ""     # one of KINDS, "" if no library knows it
    many: int = 1      # how many of it, 0: none of it shall be there
    about: str = ""    # whose it is: the words of another demand, "two guards" for "in blue"
    start: int = -1    # where the words begin in the wish. -1: the first place where they stand
    area: str = ""     # where it was looked for
    state: str = OPEN
    why: str = ""      # what is wrong or missing, or why nobody can say it
    tried: tuple = ()  # the ways that were gone already

    @property
    def end(self):
        return self.start + len(self.words)


def heard(wish):
    """[Demand] of a wish, in the order in which they stand in it"""
    wish, out = str(wish), []
    for hears in HEARS:
        try:
            found = [*hears(wish, (*out,))]
        except Exception:  # a fault in one library must not stop the work: what it would have heard stays in the list as unheard
            continue
        for one in found:
            start = one.start if one.start >= 0 and wish.startswith(one.words, one.start) else wish.find(one.words)
            if start < 0 or not one.words.strip() or one.kind not in KINDS or any((start, one.words, one.kind) == (other.start, other.words, other.kind) for other in out):
                continue  # words that the user never said are no demand of theirs
            out.append(one._replace(start=start))
    return sorted([*out, *unheard(wish, out)], key=lambda one: (one.start, one.end))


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
            out.append(Demand(wish[first:last], start=first, why=UNHEARD))
        start = end[1]
    return out


def checked(some, files, areas):
    """The same demands, each with its state as the files show it. What nobody can check stays open, and so does what a faulty check says"""
    out = []
    for one in some:
        if one.state in (CROSSED, EYES):
            out.append(one)
            continue
        state, why = OPEN, UNHEARD
        for check in CHECKS if one.kind else ():
            try:
                its = check(one, files, areas)
            except Exception:  # a table or picture of the game that isn't there: then nobody has seen it, and it doesn't count
                continue
            if its and its[0] in (THERE, WRONG, MISSING):
                state, why = its
                break
        out.append(one._replace(state=state, why=why))
    return out


def counted(some):
    """(how many are met, of how many). What the user crossed out and what only their eyes can judge don't count; what nobody can check counts as not met"""
    of = [one for one in some if one.state not in (CROSSED, EYES)]
    return sum(one.state == THERE for one in of), len(of)


def share(met, of):
    """In percent, never rounded up: 94.9 are 94"""
    return met * 100 // of if of else 100


def told(some, most=8):
    """The count in a few lines, for an answer"""
    met, of = counted(some)
    with_whom = lambda one: f"{one.words!r}" + (f" ({one.about})" if one.about else "") + (f": {one.why}" if one.why and one.why != UNHEARD else "")
    group = lambda title, those: [f"{title}: {'; '.join(map(with_whom, those[:most]))}{f'; and {len(those) - most} more' if len(those) > most else ''}."] if those else []
    lines = [f"{met} of {of} demands of the user were found in the files ({share(met, of)} %)."] if of else []
    lines += group("Missing", [one for one in some if one.state == MISSING]) + group("Not as they said", [one for one in some if one.state == WRONG]) + group("No library can check, so look yourself", [one for one in some if one.state == OPEN])
    return "\n".join(lines + ([f"For the user's own eyes: {', '.join(one.words for one in some if one.state == EYES)}."] if any(one.state == EYES for one in some) else []))


def in_order(some):
    """As they are made: the kinds one after another, and in each as they were said. What nobody knows comes last"""
    return sorted(some, key=lambda one: (KINDS.index(one.kind) if one.kind in KINDS else len(KINDS), one.start))


def plain(some):
    """As a list that can be written down as JSON"""
    return [one._asdict() | {"tried": [*one.tried]} for one in some]


def read(rows):
    """And back again. What an older or newer version wrote besides is left out"""
    return [Demand(**{name: tuple(value) if name == "tried" else value for name, value in row.items() if name in Demand._fields}) for row in rows]
