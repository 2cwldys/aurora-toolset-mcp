"""A wish as cast.py reads it. People tell in many ways who somebody is: "the teacher, Miss Adela Finch, is a strict old woman", "a nervous man called Olda", "the shepherd is Tobin, a pale young man",
and two sentences later what they wear. All of it is brought into one form here: "the teacher Miss Adela Finch, a strict old woman in a blue coat, ..". Each letter knows its place in the wish, for a
demand is always told in the user's own words"""
import re
from typing import NamedTuple

import cast

ONE = rf"(?!{cast.NO_NAME}\b)[A-ZÀ-Þ](?:[\w-]|['’](?!s\b))*[a-zà-ÿ]"
NAME = rf"(?:(?:Mrs?|Dr|St)\.\s+)?{ONE}(?:\s+(?:(?:the|of|von|van|de)\s+)?{ONE})*(?![\w'’-])"
THE = r"(?i:the|his|her|their|our|my)"
NOUN = r"[a-z][a-z-]+"
KIND = rf"(?:{NOUN}\s+){{0,3}}?(?P<noun>{NOUN}(?:\s+(?:master|mistress|keeper|maid|mate|teller|hand|boy|girl|player))?)"
START = r"(?:^|(?<=[.!?;:,\n]\s)|(?<=[.!?;:\n])|(?<=\band\s)|(?<=\bbut\s))"
SO = r"(?:called|named|by\s+the\s+name\s+of)"
BEING = r"(?:m[ae]n|wom[ae]n|boy|girl|lady|child|fellow|person|elf|dwarf|gnome|halfling|half-?(?:orc|elf)|orc|human|figure|creature)"
FIRST = r"(?:Old|Young|Little|Big|Fat|Mad|Blind|Poor)"
RANK = (r"(?:Judge|Magistrate|Captain|King|Queen|Prince|Princess|Duke|Duchess|Count|Countess|Baron|Baroness|Lord|Lady|Abbot|Abbess|Bishop|Sergeant|Commander|General|Mayor|Governor|Sheriff|Constable"
        r"|Doctor|Professor|Priest|Priestess|Knight|Innkeeper|Farmer|Baker|Butcher|Smith|Miller)")

# "The teacher, Miss Adela Finch, is a strict old woman", "The teacher, Adela, stands at the door"
BESIDE = re.compile(rf"(?P<who>{THE}\s+{KIND})\s*,\s+(?P<name>{NAME})\s*(?:(?P<is>,\s+(?:is|was)\s+(?=an?\s))|(?P<more>,\s+(?=an?\s))|,\s+(?=[a-z]))")
# "The harbor master, a nervous man called Olda, waits"
CALLED_SO = re.compile(rf"(?P<who>{THE}\s+{KIND})\s*,\s+(?P<what>an?\s+(?:[\w-]+\s+){{0,4}}?{BEING})\s+{SO}\s+(?P<name>{NAME})")
# "An old wanderer called Ysolde", "a tiny girl with red braids, called Pip, sits"
CALLED = re.compile(rf"(?P<who>(?i:an?|the|his|her|their|our|my)\s+{KIND})(?:(?P<more>\s+(?:with|in|from)\s+[^,.;:!?\n]+?),\s+(?P<so>{SO})|\s+{SO})\s+(?P<name>{NAME})(?P<end>\s*,(?=\s+[a-z]+s\b))?")
# "The shepherd is Tobin, a pale young man", "The cook is called Marla."
IS_CALLED = re.compile(rf"{START}(?P<who>{THE}\s+{KIND})\s+(?:is|was)\s+(?:{SO}\s+)?(?P<name>{NAME})(?=\s*(?:[,.;!?\n]|\band\b|$))")
# "Old Benno the caretaker sweeps"
TRADE = re.compile(rf"(?:(?P<first>{FIRST})\s+)?(?P<name>{ONE})\s+the\s+(?P<noun>{NOUN})(?![\w'’-])(?!\s+of\b)")
# "The cook Marla. Marla stirs the soup": the first says only who that is
ALONE = re.compile(rf"{START}(?P<who>{THE}\s+{KIND}\s+(?P<name>{NAME})(?:,\s+an?\s+[^.!?;\n]+)?)(?P<end>\.\s+(?P<sub>{ONE}|He|She)\s+)(?={cast.DOES}\b)")
# "The real thief is the kitchen maid Dora", "Our hero is a baker named Tom", "The murderer is the butler": there are no two
SAME = re.compile(rf"{START}(?P<who>{THE}\s+{KIND})\s+(?:is|was)\s+(?=(?:{THE}\s+(?:{NOUN}\s+){{1,3}}|(?i:an?)\s+(?:{NOUN}\s+){{1,3}}{SO}\s+){ONE}(?![\w'’-])|{THE}\s+(?:{NOUN}\s+)?(?P<other>{NOUN})\s*(?:[.,;!?\n]|$))")
CLERGY = {"Sister": "nun", "Father": "priest", "Brother": "monk"}  # "Sister Mildred, a young nun" is nobody's sister
# "Judge Harrow, a fat man in a red robe"
RANKED = re.compile(rf"(?<![\w'’-])(?P<rank>{RANK}|{'|'.join(CLERGY)})\s+(?P<name>{ONE})(?=\s*,\s+an?\s)")
WITH_RANK = re.compile(rf"(?:{RANK}|{'|'.join(CLERGY)})\s+(?P<name>{ONE})")  # "The priest, Father Aldous": his trade is told already
# "a crook in his hand", "a wreath on her head": where it is worn goes without saying
WHERE = re.compile(r"\s+(?:around|round|on|at|in|over|upon)\s+(?:his|her|their|its)\s+(?:neck|head|(?:left |right )?hands?|shoulders?|face|feet|belt|back|collar|waist|hips?|side|arms?|fingers?|chest|brow)(?![\w-])", re.I)
HAS = r"has(?!\s+(?:been|never|not|just|already|to|no|nothing|something|somebody|lost|found|gone|taken|stolen|hidden|come|seen|heard|fled|left|become|got|won|made|sworn|fallen|broken|forgotten|run|given|died|escaped|disappeared|vanished|arrived|returned|killed|worked|lived|waited|promised|refused|decided)\b)"  # "She has lost her slate" is nothing that she wears
LATER = re.compile(rf"(?:^|(?<=[.!?;\n]))\s*(?:(?:But|And|Also),?\s+)?(?P<sub>{ONE}|He|She)\s+(?P<does>(?:wears|{HAS}|carries|holds|is\s+(?:wearing|carrying|holding|dressed\s+in|clad\s+in))\s+[^.!?;\n]+)", re.M)
PIECE = re.compile(r"(?P<verb>wears|has|carries|holds|is\s+(?:wearing|carrying|holding|dressed\s+in|clad\s+in))\s+(?P<what>.+)$", re.S)


class Told(NamedTuple):
    text: str
    at: tuple  # the place of each of its letters in the wish, and -1 for one that nobody said

    def put(self, start, end, *pieces):
        """The same with these instead of what stands there: new words, or (start, end) of words that stand somewhere in it"""
        text = "".join(one if isinstance(one, str) else self.text[slice(*one)] for one in pieces)
        at = [place for one in pieces for place in ((-1,) * len(one) if isinstance(one, str) else self.at[slice(*one)])]
        return Told(self.text[:start] + text + self.text[end:], (*self.at[:start], *at, *self.at[end:]))

    def said(self, start, end):
        """(start, end) in the wish of what stands here from start to end, or None if nobody said it"""
        there = [place for place in self.at[start:end] if place >= 0]
        return (min(there), max(there) + 1) if there else None

    def here(self, start, end):
        """(start, end) in this text of what stands so in the wish, or None if it isn't there any more"""
        there = [n for n, place in enumerate(self.at) if start <= place < end]
        return (there[0], there[-1] + 1) if there and there[-1] - there[0] < 2 * (end - start) else None


def told(wish, somebody):
    """The Told of a wish, and {a name: the same with its title}. somebody(noun) says whether that is a trade or a kind of people: "the village, Oakford, is a quiet place" tells of nobody"""
    out, titled = Told(wish, (*range(len(wish)),)), {}
    for frame, write in ((RANKED, ranked), (SAME, same), (CALLED_SO, called_so), (BESIDE, beside), (IS_CALLED, lambda out, hit: out.put(hit.end("who"), hit.end(), " ", named(out, hit))), (CALLED, called), (TRADE, trade)):
        at = 0
        while hit := frame.search(out.text, at):
            noun = CLERGY.get(hit["rank"], hit["rank"].lower()) if frame is RANKED else hit["noun"]
            at = hit.start() + 1
            if somebody(noun) and (frame is not SAME or not hit["other"] or somebody(hit["other"])) and (frame is not CALLED or not hit["more"] or not any(map(somebody, re.findall(NOUN, hit["more"])))):
                at, long = hit.end(), len(out.text)
                if long_name := WITH_RANK.fullmatch(hit[0] if frame is RANKED else hit["name"] or "" if "name" in frame.groupindex else ""):
                    titled[long_name["name"]] = long_name[0]
                out = write(out, hit)
                at = max(0, at + len(out.text) - long)
    out = later(out, somebody)
    for hit in [*ALONE.finditer(out.text)][::-1]:
        if somebody(hit["noun"]) and not re.search(rf"\b{cast.DOES}\b", out.text[hit.end("name"):hit.end("who")], re.I) and (hit["sub"] in ("He", "She") or hit["sub"] in hit["name"].split()):
            out = out.put(*hit.span("end"), ", " if "," in hit["who"] else " ")
    while hit := WHERE.search(out.text):
        out = out.put(*hit.span())
    return out, titled


def ranked(out, hit):
    start, end = hit.span("rank")
    out = out.put(start, end, "the " if re.search(r"(?:[\w,])\s+$", out.text[:start]) else "The ", (start, end))
    if noun := CLERGY.get(hit["rank"]):  # another word that stands where theirs stood
        return Told(out.text[:start + 4] + noun + out.text[end + 4:], (*out.at[:start + 4], *(out.at[start + 4],) * len(noun), *out.at[end + 4:]))
    return small(out, start + 4)


def same(out, hit):
    """Who is told to be somebody else is that one. If they were spoken of before, there is nobody new at all"""
    if hit["other"] and re.search(rf"\b{re.escape(hit['noun'])}\b", out.text[:hit.start()], re.I):
        return out.put(hit.start(), out.text.index(hit["other"], hit.end()) + len(hit["other"]))
    return out.put(*hit.span())


def named(out, hit):
    """(start, end) of the name without a title that says once more what they are"""
    return hit.start("name") + (one.start("name") if (one := WITH_RANK.fullmatch(hit["name"])) else 0), hit.end("name")


def small(out, at):
    """With a small letter there"""
    return Told(out.text[:at] + out.text[at].lower() + out.text[at + 1:], out.at)


def called_so(out, hit):
    return out.put(hit.end("who"), hit.end(), " ", named(out, hit), ", ", hit.span("what"))


def beside(out, hit):
    return out.put(hit.end("who"), hit.end(), " ", named(out, hit), ", " if hit["is"] or hit["more"] else " ")


def called(out, hit):
    return out.put(hit.end("who"), hit.end(), " ", hit.span("name"), *([hit.span("more")] if hit["more"] else []), "" if hit["more"] or not hit["end"] else hit.span("end"))


def trade(out, hit):
    return small(out.put(hit.start(), hit.end(), "The ", *([hit.span("first"), " "] if hit["first"] else []), hit.span("noun"), " ", hit.span("name")), hit.start() + 4)


def later(out, somebody):
    """What a sentence of its own says of somebody's clothes and things stands with them: "The caretaker Benno sweeps the floor. He wears a blue cap" """
    at = 0
    while hit := LATER.search(out.text, at):
        at = hit.end()
        spot = introduced(out.text, hit, somebody)
        pieces = [PIECE.match(out.text[a:b]) and (a, PIECE.match(out.text[a:b])) for a, b in parts(out.text, *hit.span("does"))]
        if spot is None or not all(pieces):
            continue
        new = []
        for a, piece in pieces:
            new += [" in " if re.match(r"wears|.*(?:wearing|in)$", piece["verb"], re.S) else " with ", (a + piece.start("what"), a + piece.end("what"))]
        long = len(out.text)
        moved = out.put(hit.start("sub"), hit.end() + (out.text[hit.end():hit.end() + 1] in ".!;"))  # first what stands further behind
        own = Told("".join(one if isinstance(one, str) else out.text[slice(*one)] for one in new), tuple(place for one in new for place in ((-1,) * len(one) if isinstance(one, str) else out.at[slice(*one)])))
        out = Told(moved.text[:spot] + own.text + moved.text[spot:], (*moved.at[:spot], *own.at, *moved.at[spot:]))
        at = max(0, at + len(out.text) - long)
    return out


def parts(text, start, end):
    """[(start, end)] of "has one eye", "wears a yellow scarf" in "has one eye and wears a yellow scarf" """
    cuts = [start, *(place for hit in re.finditer(r"\s*,?\s+and\s+(?=(?:wears|has|carries|holds)\b)|,\s+(?=(?:wears|has|carries|holds)\b)", text[start:end]) for place in (start + hit.start(), start + hit.end())), end]
    return [*zip(cuts[::2], cuts[1::2])]


def introduced(text, hit, somebody):
    """Where words about the one who is meant belong: behind what they are, in the sentence that brings them in. None: nobody knows who that is"""
    before = text[:hit.start("sub")]
    if hit["sub"] in ("He", "She"):
        sentence = re.search(r"[^.!?;\n]+[.!?;]\s*$", before)
        those = [(one.start(), end) for one in re.finditer(r"(?<![\w'’-])(?:an?|the|his|her|their|our|my)\s+", sentence[0], re.I) if (end := someone(sentence[0], one.end(), somebody))] if sentence else []
        if not those or sum(1 for start, _ in those if not re.search(r",\s*$", sentence[0][:start])) > 1:
            return None
        spot = sentence.start() + those[0][1]
        spot += len(re.match(rf"(?:\s+{NAME})?", text[spot:])[0])
    else:
        named = [one for one in re.finditer(rf"(?<![\w'’-]){re.escape(hit['sub'])}(?:\s+{ONE})*(?![\w'’-])", before)]
        if not named:
            return None
        spot = named[0].end()
    what = re.match(r"(?:\s*,\s+|\s+is\s+)an?\s+", text[spot:])
    return what and someone(text, spot + what.end(), somebody) or spot


def someone(text, start, somebody):
    """Where the word for somebody ends that stands there, with up to four words before it: "nervous old man". 0 for none"""
    for hit in re.finditer(r"[\w-]+(?![\w'’-])\s*", text[start:]):
        if hit.start() and not re.match(r"[\w-]", text[start + hit.start():]) or len(text[start:start + hit.start()].split()) > 4:
            break
        if somebody(hit[0].strip()):
            return start + hit.start() + len(hit[0].rstrip())
        if not hit[0][-1:].isspace() or re.fullmatch(r"and|with|in|of|who|that|is|at|on", hit[0].strip()):
            break
    return 0
