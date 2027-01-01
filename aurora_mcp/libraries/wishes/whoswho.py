"""A wish as cast.py reads it. People tell in many ways who somebody is: "the teacher, Miss Adela Finch, is a strict old woman", "a nervous man called Olda", "the shepherd is Tobin, a pale young man",
and two sentences later what they wear. All of it is brought into one form here: "the teacher Miss Adela Finch, a strict old woman in a blue coat, ..". Each letter knows its place in the wish, for a
demand is always told in the user's own words"""
import re
from typing import NamedTuple

import cast
import demands
import doing
import groups
import roomsense
import whereto

ONE = rf"(?!{cast.NO_NAME}\b)[A-ZÀ-Þ](?:[\w-]|['’](?!s\b))*[a-zà-ÿ]"
NAME = rf"(?:(?:Mrs?|Dr|St)\.\s+)?{ONE}(?:\s+(?:(?:the|of|von|van|de)\s+)?{ONE})*(?![\w'’-])"
THE = r"(?i:the|his|her|their|our|my)"
NOUN = r"[a-z][a-z-]+"
KIND = rf"(?:{NOUN}\s+){{0,3}}?(?P<noun>{NOUN}(?:\s+(?:master|mistress|keeper|maid|mate|teller|hand|boy|girl|player))?)"
START = r"(?:^|(?<=[.!?;:,\n]\s)|(?<=[.!?][\"'”’]\s)|(?<=[.!?;:\n])|(?<=\band\s)|(?<=\bbut\s))"
SO = r"(?:called|named|by\s+the\s+name\s+of)"
BEING = r"(?:m[ae]n|wom[ae]n|boy|girl|lady|child|fellow|person|elf|dwarf|gnome|halfling|half-?(?:orc|elf)|orc|human|figure|creature)"
FIRST = r"(?:Old|Young|Little|Big|Fat|Mad|Blind|Poor)"
RANK = (r"(?:Judge|Magistrate|Captain|King|Queen|Prince|Princess|Duke|Duchess|Count|Countess|Baron|Baroness|Lord|Lady|Abbot|Abbess|Bishop|Sergeant|Commander|General|Mayor|Governor|Sheriff|Constable"
        r"|Doctor|Professor|Priest|Priestess|Knight|Innkeeper|Farmer|Baker|Butcher|Smith|Miller)")

# "The teacher, Miss Adela Finch, is a strict old woman", "The teacher, Adela, stands at the door"
BESIDE = re.compile(rf"(?P<who>{THE}\s+{KIND})\s*,\s+(?P<name>{NAME})\s*(?:(?P<is>,\s+(?:is|was)\s+(?=an?\s))|(?P<more>,\s+(?=an?\s))|,\s+(?=[a-z]))")
NO_PLACE = r"(?!(?:In|At|Near|From|To|On|By|Of|With|Under|Next|Over|After|Before|Beyond|Above|Below|Between|Among|Across|Along|Around|Opposite|During|For|As|When|While|If|Until|Today|Tomorrow|Tonight|Once|Finally|Later|Meanwhile|Nearby)\b)"
NOT_AT = "".join(rf"(?<!\b(?i:{word})\s)" for word in ("in", "at", "of", "to", "by", "for", "from", "near", "with", "under", "outside", "beyond", "before", "behind"))  # "with Oakford, the capital": a name behind these is a place as often as not
DOING = rf"(?:{cast.DOES}|(?!(?:is|has|was)\b)[a-z]{{2,}}s)\b"
# "Orla Finch: the mayor stands on the stage", "Orla Finch, the old mayor, wears a robe", "here lives Berta, the baker.", "Orla Finch is the mayor of the village and sits at the well"
FIRST_NAME = re.compile(rf"(?:{START}|(?<=[a-z]\s){NOT_AT}){NO_PLACE}(?P<name>{NAME})(?:\s*:\s+(?P<who>the\s+{KIND})|\s*,\s+(?!{THE}\s+{demands.NUMBER.pattern}\s)(?P<who2>{THE}\s+{KIND.replace('noun', 'noun2')})(?=\s*(?:[,.;!?\n]|\band\b|$))"
                        rf"(?P<end2>\s*,(?=\s+[a-z]+s\b))?|\s+(?:is|was)\s+(?P<who3>the\s+{KIND.replace('noun', 'noun3')}(?:\s+(?:of|in)\s+(?:(?:the|this|our)\s+)?[\w'’-]+)?)(?:(?=\s*(?:[,.;!?\n]|$))|(?P<end3>\s+and)(?=\s+[a-z]+s\b)))")
# "Berta: a baker in a white apron" is said as "Berta, a baker in a white apron", which everybody here reads
COLON = re.compile(rf"{START}{NO_PLACE}(?P<name>{NAME})(?P<sign>\s*:)\s+an?\s+")
# "Berta is a baker. She kneads dough"
IS_ONE = re.compile(rf"{START}{NO_PLACE}(?P<name>{NAME})(?P<is>\s+(?:is|was)\s+)(?P<what>an?\s+[^.!?;:\n]+?)(?P<end>\.\s+(?P<sub>{ONE}|He|She)\s+)(?={DOING})")
# "The harbor master, a nervous man called Olda, waits"
CALLED_SO = re.compile(rf"(?P<who>{THE}\s+{KIND})\s*,\s+(?P<what>an?\s+(?:[\w-]+\s+){{0,4}}?{BEING})\s+{SO}\s+(?P<name>{NAME})")
# "An old wanderer called Ysolde", "a tiny girl with red braids, called Pip, sits"
CALLED = re.compile(rf"(?P<who>(?i:an?|the|his|her|their|our|my)\s+{KIND})(?:(?P<more>\s+(?:with|in|from)\s+[^,.;:!?\n]+?),\s+(?P<so>{SO})|\s+{SO})\s+(?P<name>{NAME})(?P<end>\s*,(?=\s+[a-z]+s\b))?")
# "The shepherd is Tobin, a pale young man", "The cook is called Marla."
IS_CALLED = re.compile(rf"{START}(?P<who>{THE}\s+{KIND})\s+(?:is|was)\s+(?:{SO}\s+)?(?P<name>{NAME})(?=\s*(?:[,.;!?\n]|\band\b|$))")
# "Old Benno the caretaker sweeps"
TRADE = re.compile(rf"(?:(?P<first>{FIRST})\s+)?(?P<name>{ONE})\s+the\s+(?P<noun>{NOUN})(?![\w'’-])(?!\s+of\b)")
# "The cook Marla. Marla stirs the soup": the first says only who that is
ALONE = re.compile(rf"{START}(?P<who>{THE}\s+{KIND}\s+(?P<name>{NAME})(?:,\s+an?\s+[^.!?;\n]+)?)(?P<end>\.\s+(?P<sub>{ONE}|He|She)\s+)(?={DOING})")
# "The real thief is the kitchen maid Dora", "Our hero is a baker named Tom", "The murderer is the butler": there are no two
SAME = re.compile(rf"{START}(?P<who>{THE}\s+{KIND})\s+(?:is|was)\s+(?=(?:{THE}\s+(?:{NOUN}\s+){{1,3}}|(?i:an?)\s+(?:{NOUN}\s+){{1,3}}{SO}\s+){ONE}(?![\w'’-])|{THE}\s+(?:{NOUN}\s+)?(?P<other>{NOUN})\s*(?:[.,;!?\n]|$))")
# "Behind it sleeps the teacher. The teacher, Miss Adela Finch, is a strict old woman in green": the second sentence only tells who that is
DEFINES = re.compile(rf"(?:^|(?<=[.!?\n]\s)|(?<=[.!?\n]))(?P<who>{THE}\s+{KIND})(?:\s*,\s+(?P<name>{NAME})\s*,\s+(?:is|was)\s+(?P<what>an?\s[^.!?;\n]+)|\s+(?:is|was)\s+(?:{SO}\s+)?(?P<name2>{NAME})(?:\s*,\s+(?P<what2>an?\s[^.!?;\n]+))?)\s*(?P<end>[.!?]\s*|(?=\n)|$)")
HE_IS = re.compile(rf"(?<=[.!?\n])\s*(?P<sub>He|She)(?=\s+is\s+(?:{SO}\s+)?{NAME}\s*(?:[.,!?\n]|$))")
TWO_THINGS = re.compile(rf",?\s+(?:and|but|while)\s+(?:{THE}\s|(?i:he|she|it|they)\s|{ONE})|,\s+(?:and|but)\s")
CLERGY = {"Sister": "nun", "Father": "priest", "Brother": "monk"}  # "Sister Mildred, a young nun" is nobody's sister
# "Judge Harrow, a fat man in a red robe"
RANKED = re.compile(rf"(?<![\w'’-])(?P<rank>{RANK}|{'|'.join(CLERGY)})\s+(?P<name>{ONE})(?=\s*,\s+an?\s)")
WITH_RANK = re.compile(rf"(?:{RANK}|{'|'.join(CLERGY)})\s+(?P<name>{ONE})")  # "The priest, Father Aldous": his trade is told already
# "a crook in his hand", "a wreath on her head": where it is worn goes without saying
WHERE = re.compile(r"\s+(?:around|round|on|at|in|over|upon)\s+(?:his|her|their|its)\s+(?:neck|head|(?:left |right )?hands?|shoulders?|face|feet|belt|back|collar|waist|hips?|side|arms?|fingers?|chest|brow)(?![\w-])", re.I)
# "At his feet sits a jester": as "a jester sits at his feet"
FEET_FIRST = re.compile(rf"{START}(?P<a>at)(?P<place>\s+(?:his|her)\s+(?:feet|side))\s+(?P<does>{demands.STANDS})\s+(?P<who>(?:(?!\b(?:and|but|while|who|that)\b)[^.,;:!?\n])*[\w'’-](?:\s+and\s+(?:an?|two|three|his|her)\s+(?:[\w-]+\s+)?[\w-]+(?=\s*(?:[.,;!?\n]|$)))?)", re.I)
# "Before the altar, on which a bound sailor lies": as "on which lies a bound sailor"
WHICH_FIRST = re.compile(rf"(?<=\b)(?:on|in|at|under|behind|beside|before)\s+(?:which|whom)\s+(?P<who>(?:(?!\b(?:and|but|while|who|that|which|{demands.STANDS})\b)[^.,;:!?\n])*[\w'’-])\s+(?P<does>{demands.STANDS})(?=\s*(?:[.,;!?\n]|$))", re.I)
# "A gladiator stands in the arena with a trident": the weapon comes behind the place, and it is no "table with swords"
ARMED_BEHIND = re.compile(rf"\b(?P<who>(?:{demands.FIRST})\s+(?:(?!(?:and|or|who|that|with|in|on|at|of|to|by|{cast.DOES})\b)[\w'’-]+\s+){{0,3}}?(?P<noun>[\w'’-]+))(?P<does>\s+(?:{cast.DOES}|fights?|spars?|trains?|duels?|practi[cs]es?)\b(?:(?!\b(?:with|and|who|that|while)\b)[^.,;:!?\n])*?)"
                          rf"(?P<arms>\s+with\s+(?:(?:an?|two|his|her|their|the)\s+)?(?:(?!(?:and|with|the)\b)[\w'’-]+\s+){{0,2}}?{cast.IN_HAND}(?:\s+and\s+(?:(?:an?|two)\s+)?(?:[\w'’-]+\s+)?{cast.IN_HAND})?)(?=\s*(?:[.,;!?\n]|$)|\s+and\s)", re.I)
# "In the cellar giant rats live": without a number nobody knew where the place ends and who is there begins
THERE_FIRST = re.compile(rf"(?:^|(?<=[.;!?\n:])|(?<=\b(?:and|but))|(?<=\bwhile))\s*(?P<where>(?:in|inside|at|on|behind|before|beside|near|by|under|around|outside|in front of|next to)\s+(?:the|its|his|her|their)\s+(?:(?!(?:and|or|of|with|a|an|the|who|that)\b)[\w'’-]+\s+){{0,2}}?"
                         r"(?:" + roomsense.NOUN + r"|roofs?|gates?|walls?|yards?|courtyards?|squares?|streets?|bridges?|towers?|doors?|tables?|bar|corners?|gardens?|villages?|towns?|city|forests?|woods|rivers?|lakes?|ponds?|streams?|piers?|harbou?rs?|markets?|fields?|meadows?|camps?|arena|fires?|fireplace"
                         r"|wells?|throne|altars?|shore|beach|decks?|ships?|stairs|steps|roads?|paths?|counters?|stalls?|tents?|huts?|houses?|pits?|cages?|islands?|ground|floors?|grass|mud|sand|snow|water|green|dungeons?|mines?|tunnels?|passages?|shadows?|dark|trees?|cliffs?|hills?|ruins?))"
                         r"(?:,\s+(?:which|that|where)\s[^,.;:!?\n]{2,40},)?\s+(?P<who>(?:(?!(?:and|or|of|with|a|an|the|who|that|in|on|at)\b)[\w'’-]+\s+){0,3}?(?P<noun>[\w'’-]*(?:s|men|folk|children|people|mice)))(?=\s+(?!(?:and|or|of|with)\b)[a-z]+)", re.I)
HOLDERS = re.compile(r"\b(?:racks?|tables?|chests?|walls?|shel(?:f|ves)|barrels?|box(?:es)?|crates?|shops?|stalls?|cabinets?|cases?|carts?|counters?|stands?|smithy|armou?ry)$", re.I)
DEEDS = rf"(?!(?:hammers?|bows?|drums?|flutes?|lutes?)\b)(?:{cast.DOES}|is|are|hangs?|leads?)"
WITH_THEM = re.compile(rf"\s+(?:with|in)\s+(?:(?!\b(?:who|that|which)\b)[^.,;:!?\n])+?(?=\s*(?:[.,;:!?\n]|$)|\s+and\s+(?:{demands.FIRST}|{DEEDS})\s"  # "with long swords in their hands", "in brown robes": as far as the next deed
                       rf"|\s+{DEEDS}(?:\s*(?:[.,;:!?\n]|$)|\s+(?:{demands.FIRST}|at|in|on|by|to|near|beside|behind|under|from|around|through|with|over|into|every\w+|people|all|alone|there|here|\w+ly)\b)|\s+[a-z]+s\s+(?:an?|the|his|her|their|every(?:body|one)|all|people|those)\b)", re.I)
THE_REST = re.compile(r"\s*,?(?P<rest>\s+(?!(?:and|or|but|who|that|which|with|in|on|at|of|from|while|where)\b)[a-z]+s?\b(?:(?!,?\s+(?:and|but|while)\s+(?:an?|the|two|three|his|her|their|it|he|she|they)\b)[^.,;:!?\n])*)")
ITS_NOUN = re.compile(rf"(?<![\w'’-])(?P<first>an?|the|his|her|its|their|{demands.NUMBER.pattern})\s+(?P<noun>(?:(?!(?:and|or|of|with|in|on|at|by|as|that|which|who|to|for|from|behind|beside|under|near|over|across|above|against|around|through|is|are|stands?|lies?|hangs?|leads?|full|big|an?|the)\b)[\w'’-]+\s+){{0,3}}?(?!(?:and|or)\b)[\w'’-]+)(?=\s*(?:$|[.,;:!?\n]|(?:and|or|of|with|in|on|at|by|as|that|which|who|to|for|from|behind|beside|under|near|over|across|above|against|around|through|is|are|stands?|lies?|hangs?|leads?|full|big)\b))", re.I)
BEHIND_A_WORD = re.compile(r"\b(?:on|in|at|of|as|by|under|near|beside|behind|from|to|before|over|across|above|through|around|against)\s+$", re.I)
HAS = r"has(?!\s+(?:been|never|not|just|already|to|no|nothing|something|somebody|lost|found|gone|taken|stolen|hidden|come|seen|heard|fled|left|become|got|won|made|sworn|fallen|broken|forgotten|run|given|died|escaped|disappeared|vanished|arrived|returned|killed|worked|lived|waited|promised|refused|decided)\b)"  # "She has lost her slate" is nothing that she wears
LATER = re.compile(rf"(?:^|(?<=[.!?;\n]))\s*(?:(?:But|And|Also),?\s+)?(?P<sub>{ONE}|He|She)\s+(?P<does>(?:wears|{HAS}|carries|holds|is\s+(?:wearing|carrying|holding|dressed\s+in|clad\s+in))\s+[^.!?;\n]+)", re.M)
# "Marla stirs the soup and has red hair"
AND_HAS = re.compile(rf"(?:^|(?<=[.!?;\n]))\s*(?P<sub>{ONE}|He|She)\s+(?!(?:is|has|wears)\b)[a-z]+s\b[^.!?;\n]*?(?P<joint>\s*,?\s+and\s+)(?P<does>(?:wears|{HAS})\s+(?!(?:it|them|him|her)\b)[^.!?;\n]+)", re.M)
PIECE = re.compile(r"(?P<verb>wears|has|carries|holds|is\s+(?:wearing|carrying|holding|dressed\s+in|clad\s+in))\s+(?P<what>.+)$", re.S)


class Told(NamedTuple):
    text: str
    at: tuple  # the place of each of its letters in the wish, and -1 for one that nobody said

    def put(self, start, end, *pieces):
        """The same with these instead of what stands there: new words, (start, end) of words that stand somewhere in it, or (new words, start, end) for what is meant by those"""
        text = "".join(one if isinstance(one, str) else one[0] if len(one) > 2 else self.text[slice(*one)] for one in pieces)
        at = [place for one in pieces for place in ((-1,) * len(one) if isinstance(one, str) else self.at[slice(*one)] if len(one) < 3 else
                                                    (*self.at[one[1]:one[2]], *(-1,) * len(one[0]))[:len(one[0]) - 1] + (self.at[one[2] - 1],))]
        return Told(self.text[:start] + text + self.text[end:], (*self.at[:start], *at, *self.at[end:]))

    def said(self, start, end):
        """(start, end) in the wish of what stands here from start to end, or None if nobody said it"""
        there = [place for place in self.at[start:end] if place >= 0]
        return (min(there), max(there) + 1) if there else None

    def runs(self, start, end):
        """[(start, end)] in the wish, one for each piece of it that these words were put together from"""
        out = []
        for place in (place for place in self.at[start:end] if place >= 0):
            if out and place == out[-1][1]:
                out[-1][1] = place + 1
            else:
                out.append([place, place + 1])
        return [tuple(one) for one in out]

    def here(self, start, end):
        """(start, end) in this text of what stands so in the wish, or None if it isn't there any more"""
        there = [n for n, place in enumerate(self.at) if start <= place < end]
        return (there[0], there[-1] + 1) if there and there[-1] - there[0] < 2 * (end - start) else None


CROWD = re.compile(rf"(?<![\w'’-])(?P<first>an?|the|another)\s+(?P<size>(?:small|little|large|big|huge|great|growing|dense)\s+)?(?P<how>(?:angry|cheering|excited|noisy|curious|silent|drunken|laughing|hungry)\s+)?crowd(?!\s*:)(?!\s+of\s+{demands.NUMBER.pattern}\b)(?:\s+of\s+(?P<of>(?:(?!(?:the|his|her)\b)[a-z-]*[^s\W]\s+)?[a-z]+))?(?![\w'’-])", re.I)
FOR_THEM = re.compile(r"(?P<does>\b(?:performs?|plays?|sings?|dances?|juggles?|preach(?:es)?|speaks?|shows?|tells?|recites?|reads?|acts?|fights?)\b[^.,;:!?\n]*?)(?P<to>\s+(?:for|before|in front of|to))\s+$", re.I)
ITS_VERB = re.compile(r"\s+(?P<verb>(?:is|has|[a-z]+[^s\W]s|(?:watch|cross|push|rush|press|march)es))(?![\w'’-])", re.I)


def many_come(out, somebody):
    """"A crowd watches the juggler", "a bard sings for a crowd": a crowd was one person by that name, and those for whom somebody sings were nobody at all. The Told of it with six townsfolk"""
    for hit in [*CROWD.finditer(out.text)][::-1]:
        kind = (hit["of"] or "people").lower()
        if hit["first"].lower() == "the" and (earlier := CROWD.search(out.text, 0, hit.start())):
            kind, hit_the = (earlier["of"] or "people").lower(), "the "
        else:
            hit_the = ""
        if not (people := re.search(r"(?:people|onlookers|spectators|commoners)$", kind)) and not (kind.endswith("s") and somebody(kind.split()[-1])):
            continue
        those = f"the {'townsfolk' if people else kind}" if hit_the else f"{'four' if re.match('small|little', hit['size'] or '', re.I) else 'eight' if hit['size'] else 'six'} {(hit['how'] or '').lower()}{'townsfolk' if people else kind}"
        before = FOR_THEM.search(out.text[:hit.start()])
        whose = next((word for word in re.findall(r"[\w'’-]+", re.split(r"[.;:!?\n]", out.text[:before.start()])[-1].lower())[::-1] if somebody(word)), "") if before else ""
        if whose:
            out = out.put(before.start("to"), hit.end(), ". ", (those, hit.start(), hit.end()), f" stand in a circle around the {whose} and cheer")
        elif not before:
            verb = ITS_VERB.match(out.text, hit.end())
            said = {"is": "are", "has": "have"}.get(verb["verb"].lower()) or re.sub(r"(?<=[cs]h)es$|(?<=ss)es$|s$", "", verb["verb"]) if verb else ""
            watch = verb and not hit_the and re.match(r"\s+(?:watch|surround)", verb[0], re.I) and re.match(r"\s+(?:an?|the)\s+(?:[\w-]+\s+)?([\w'’-]+)", out.text[verb.end():])
            gathered = verb and re.match(r"\s+gathered(?=\s+(?:in|at|on|before|beside|around|near|outside|by)\b)", out.text[verb.end():], re.I)  # "has gathered before the gate"
            said, verb_end = "stand" if gathered else said, verb.end() + (gathered.end() if gathered else 0) if verb else 0
            said, ring = ("stand in a circle around", " and cheer") if watch and somebody(watch[1].lower()) else (said, "")
            out = out.put(at := verb.end() + watch.end(), at, ring) if ring else out
            out = out.put(hit.start(), verb_end or hit.end(), (those, hit.start(), hit.end()), *([" ", (said, verb.start("verb"), verb_end)] if verb else []))
    return out


def told(wish, somebody, beast=lambda noun: False):
    """The Told of a wish, and {a name: the same with its title}. somebody(noun) says whether that is a trade or a kind of people: "the village, Oakford, is a quiet place" tells of nobody. beast(noun): whether it is an animal or a monster"""
    out = Told(wish, (*range(len(wish)),))
    for start, end, pieces in groups.each_apart(wish, somebody):  # "Mira wears a green dress, Jorin a blue coat", "Mira sits at the bar, Jorin at the table"
        out = out.put(start, end, *pieces)
    out = many_come(out, somebody)
    for hit in [*THERE_FIRST.finditer(out.text)][::-1]:
        if (somebody(hit["noun"].lower()) or beast(hit["noun"].lower())) and re.match(rf"\s+(?:{cast.DOES}|{demands.STANDS}|{demands.ACTS})\b", out.text[hit.end():], re.I):
            out = out.put(hit.end("where"), hit.start("who"), ", two " if " " in hit["who"].strip() and not re.match(rf"{demands.FIRST}\s|(?:lots|dozens|plenty|few|all)\s", hit["who"], re.I) else ", ")  # "starving wolves" are two starving ones, and without a number the word before them was nobody's
    for hit in [*FEET_FIRST.finditer(out.text)][::-1]:
        if any(somebody(word) or cast.THERE_AT_HIS_FEET.fullmatch(word) for word in re.findall(r"[\w'’-]+", hit["who"].lower())):  # and not "at his side hangs a sword"
            out = out.put(*hit.span(), hit.span("who"), " ", hit.span("does"), " a", (hit.start("a") + 1, hit.end("a")), hit.span("place"))
    for hit in [*WHICH_FIRST.finditer(out.text)][::-1]:
        if any(somebody(word) for word in re.findall(r"[\w'’-]+", hit["who"].lower())):
            out = out.put(hit.start("who"), hit.end("does"), hit.span("does"), " ", hit.span("who"))
    for hit in [*ARMED_BEHIND.finditer(out.text)][::-1]:
        if somebody(hit["noun"].lower()) and not HOLDERS.search(hit["does"].strip()):
            out = out.put(hit.start("who"), hit.end("arms"), hit.span("who"), hit.span("arms"), hit.span("does"))
    for hit in [*whereto.DONE_BY.finditer(out.text)][::-1]:
        out = by_them(out, hit, somebody, beast)
    out, titled = she_or_he(name_behind(out, somebody), somebody), {}
    for hit in [*HE_IS.finditer(out.text)][::-1]:  # "A smith works in the forge. He is Borin, an old dwarf"
        if one := only_one(out.text[:hit.start("sub")], somebody):
            out = out.put(*hit.span("sub"), f"The {out.text[slice(*one)].split()[-1]}")
    out = known_before(out, somebody)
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
    for hit in [*IS_ONE.finditer(out.text)][::-1]:
        if someone(hit["what"], len(re.match(r"an?\s+", hit["what"])[0]), somebody) and not re.search(rf"\b{cast.DOES}\b", hit["what"], re.I) and (hit["sub"] in ("He", "She") or hit["sub"] in hit["name"].split()):
            out = out.put(*hit.span("end"), ", ").put(*hit.span("is"), ", ")
    at = 0
    while hit := WHERE.search(out.text, at):
        if cast.AT_HIS_FEET.match(hit[0]) and (who := re.search(r"[\w'’-]+$", out.text[:hit.start()])) and (somebody(who[0].lower()) or cast.THERE_AT_HIS_FEET.fullmatch(who[0])):  # "a jester at his feet" is somewhere, "a sword at his side" is worn
            at = hit.end()
        else:
            out = out.put(*hit.span())
    return out, titled


def all_of_one(text, start, likes):
    """The same as someone(), with every word for somebody that follows: "a skeleton knight" is one"""
    end = someone(text, start, likes)
    while end and (more := re.match(r"\s+([\w-]+)(?![\w'’-])", text[end:])) and likes(more[1]):
        end += more.end()
    return end


def by_them(out, hit, somebody, beast):
    """"A pearl on a pedestal, guarded by two lizardmen" as "a pearl on a pedestal, two lizardmen guard the pearl", and "a merchant followed by a dog greets them" as "a merchant greets them, a dog stands beside the merchant" """
    likes, those_there = lambda noun: somebody(noun) or beast(noun), []
    end = all_of_one(out.text, hit.end() + len(re.match(r"(?:(?:an?|the|one|his|her|its|their)\s+)?", out.text[hit.end():], re.I)[0]), likes)
    begins = max((one.end() for one in re.finditer(r"[.;!?\n]\s*", out.text[:hit.start()])), default=0)
    those = [one for one in ITS_NOUN.finditer(out.text[begins:hit.start()])]
    if not end or not those and not re.search(r"\bit\s*$", out.text[begins:hit.start()], re.I):
        return out
    if those:
        its = next((one for one in reversed(those) if not BEHIND_A_WORD.search(out.text[begins:begins + one.start()])), those[-1])
        noun = its["noun"]
    else:  # "It is guarded by ..": what the sentence before began with
        before = [one for one in ITS_NOUN.finditer(out.text[:begins])]
        last = max((one.end() for one in re.finditer(r"[.;!?\n]\s*", out.text[:max(begins - 2, 0)])), default=0)
        its = next((one for one in before if one.start() >= last), None)
        if not its:
            return out
        noun = its["noun"]
    if cast.THEIR_ROOM.search(out.text[begins:hit.end()]):  # "the armory is guarded by two guards": they stand in it
        return out
    begun = hit.end()
    while True:
        if more := WITH_THEM.match(out.text, end) or re.compile(r"\s+(?:who|that|which)\s+[^.,;:!?\n]*[\w'’-]").match(out.text, end):
            end = more.end()
        those_there.append((begun, end))
        joined = re.compile(rf"(?:\s*,\s*(?:and\s+)?|\s+and\s+){demands.FIRST}\s+", re.I).match(out.text, end)
        another = all_of_one(out.text, joined.end(), likes) if joined else 0
        after = another and (more.end() if (more := WITH_THEM.match(out.text, another)) else another)
        if not another or (hit["is"] or "," in joined[0]) and re.match(rf"(?:\s+who)?\s+{DEEDS}\b", out.text[after:]):  # "it is guarded by a troll and a merchant waits": he is somebody else
            break
        begun, end = another - len(out.text[joined.start():another].lstrip(" ,").removeprefix("and").lstrip()), another
    who = []
    for a, b in those_there:  # each with a deed of their own: "two soldiers with halberds and a dog guard the gate" would be read as a dog who guards it
        said = out.text[a:b]
        many = demands.number(said, "x") if re.match(demands.NUMBER.pattern, said, re.I) else 1 if re.match(r"(?:an?|the|one|his|her)\s", said, re.I) and not re.search(r"[^s]s$", re.split(r" (?:with|in|who) ", said)[0]) else 2
        who += [", ", (a, b), f" {whereto.done_by(hit['all'], many)} the {noun}"]
    if (to := re.search(r"\s+to(?P<goal>\s+.*?)(?=\s+by$)", hit["all"], re.I)) and somebody(noun.split()[-1].lower()):  # "a prisoner is led to the gallows by two guards": they are nearly there, and the guards beside them
        several, far = bool(re.search(r"[^s]s$", noun)), re.fullmatch(rf".*?\b(?:{doing.FAR})", to["goal"], re.I)
        does = " walk" + "s" * (not several) if far else f" stand{'s' * (not several)} before"
        return out.put(hit.start(), end, does, (hit.start("all") + (to.start() if far else to.start("goal")), hit.start("all") + to.end()), *who)
    if way := re.compile(r"\s+to\s+[^.,;:!?\n]*[\w'’-]").match(out.text, end):  # "a prisoner escorted by two guards to the gallows"
        return out.put(hit.start(), way.end(), " walk" if re.search(r"[^s]s$", noun) else " walks", way.span(), *who) if somebody(noun.split()[-1].lower()) else out.put(hit.start(), way.end(), way.span(), *who)
    if hit["is"] and re.fullmatch(r"is\s+|are\s+", hit["is"], re.I) and "," not in hit["joint"] and not re.search(r"that|which|who", hit["joint"], re.I):
        if those and somebody(noun.split()[-1].lower()):
            return out.put(hit.start(), end, " wait" if re.search(r"[^s]s$", noun) else " waits", *who)  # else "a king, two guards stand beside the king" would say it of all three
        return out.put(begins, end, *who[1:])
    rest = THE_REST.match(out.text, end)
    alone = those and not hit["is"] and re.match(r"\s*,?\s*(?:[.;:!?\n]|$)", out.text[end:]) and not re.search(rf"[\w'’]\s+{re.escape(its[0])}$", out.text[begins:begins + its.end()]) and somebody(noun.split()[-1].lower())
    return out.put(hit.start(), rest.end() if rest else end, *([rest.span("rest")] if rest else [" wait" if re.search(r"[^s]s$", noun) else " waits"] if alone else []), *who)  # what greets the guests may be cut out already, and "a merchant, a dog stands beside him" would be one line for both


def name_behind(out, somebody):
    """What they are first and the name behind it, as all frames here read it: "Orla Finch: the mayor stands on the stage" -> "The mayor Orla Finch stands on the stage" """
    for hit in [*FIRST_NAME.finditer(out.text)][::-1]:
        n = next(n for n in ("", "2", "3") if hit[f"who{n}"])
        if somebody(hit[f"noun{n}"]):
            begins = not re.search(r"[^.!?;\n\s][^.!?;\n]*$", out.text[:hit.start()])
            who = hit.span(f"who{n}")
            own = out.put(hit.start(), hit.end(), who, " ", named(out, hit), "" if not n or hit[f"end{n}"] else (who[1], hit.end())) if n != "3" else out.put(hit.start(), hit.end(), (who[0], hit.end("noun3")), " ", named(out, hit), (hit.end("noun3"), who[1]))
            out = Told(own.text[:hit.start()] + ("T" if begins else own.text[hit.start()]) + own.text[hit.start() + 1:], own.at) if own.text[hit.start()] == "t" else own
    for hit in [*COLON.finditer(out.text)][::-1]:
        if someone(out.text, hit.end(), somebody):
            out = out.put(*hit.span("sign"), ",")
    return out


def known_before(out, somebody):
    """With a name and with what they are where somebody is spoken of first, and not in a sentence that comes later"""
    at = 0
    while hit := DEFINES.search(out.text, at):
        at = hit.end()
        what = "what" if hit["what"] else "what2"
        said = next(iter(re.finditer(rf"(?<![\w'’-])(?i:an?|the|his|her|their|our|my)\s+(?:[a-z-]+\s+){{0,4}}?{re.escape(hit['noun'])}(?![\w'’-])", out.text[:hit.start()])), None)
        if not said or not somebody(hit["noun"]) or hit[what] and TWO_THINGS.search(hit[what]) or re.match(r"\s+(?:[A-ZÀ-Þ]|(?:called|named|of)\b)|\s*,\s+[A-ZÀ-Þ]", out.text[said.end():]):
            continue
        comma = "" if not hit[what] or re.match(r"\s*(?:[.,;:!?\n]|$)", out.text[said.end():]) else ","
        new = Told("", ()).put(0, 0, " ")
        new = Told(new.text + out.text[slice(*hit.span("name" if hit["name"] else "name2"))], new.at + out.at[slice(*hit.span("name" if hit["name"] else "name2"))])
        if hit[what]:
            new = Told(new.text + ", " + hit[what].rstrip() + comma, new.at + (-1, -1) + out.at[hit.start(what):hit.start(what) + len(hit[what].rstrip())] + (-1,) * len(comma))
        gone = out.put(*hit.span())
        out = Told(gone.text[:said.end()] + new.text + gone.text[said.end():], (*gone.at[:said.end()], *new.at, *gone.at[said.end():]))
        at = hit.start() + len(new.text)
    return out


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


SHE_HE = re.compile(r"(?<=[.!?;\n])\s*(?P<sub>He|She)\s+(?=[a-z])")
TELLS_SEX = re.compile(r"(?:\w*m[ae]n|\w+ess(?:es)?|kings?|queens?|lords?|lad(?:y|ies)|boys?|girls?|\w*(?:mother|father|daughter|brother|sister)s?|sons?|wi(?:fe|ves)|husbands?|widow(?:er)?s?|brides?|grooms?|nuns?|monks?|abbots?|friars?|\w*maids?|maidens?|princes?|dukes?|barons?|counts?|uncles?|aunts?|witch(?:es)?|wizards?|hags?)", re.I)


def only_one(before, somebody):
    """(start, end) of the only one of whom the last sentence tells, or None"""
    sentence = re.search(r"[^.!?;\n]+[.!?;\n]\s*$", before)
    those = [(sentence.start() + one.start(), sentence.start() + end) for one in re.finditer(r"(?<![\w'’-])(?:an?|the)\s+", sentence[0], re.I) if (end := someone(sentence[0], one.end(), somebody))] if sentence else []
    return those[0] if len(those) == 1 else None


def she_or_he(out, somebody):
    """"An old wanderer warms her hands. She has one eye": then the wanderer is a woman, whatever a sentence of hers is made into"""
    for hit in [*SHE_HE.finditer(out.text)][::-1]:
        one = only_one(out.text[:hit.start("sub")], somebody)
        if not one:
            continue
        end = one[1]
        noun = re.search(r"[\w-]+$", out.text[:end])
        first = next(re.finditer(rf"(?<![\w'’-])(?i:an?|the)\s+(?:[a-z-]+\s+){{0,4}}?(?P<noun>{re.escape(noun[0])})(?![\w'’-])", out.text[:end]), None)  # where that one is spoken of first
        if first and not TELLS_SEX.fullmatch(noun[0]) and not re.search(rf"\b(?:fe)?male\b|\b{TELLS_SEX.pattern}\b", first[0], re.I) and not re.match(rf",?\s+an?\s+(?:[a-z-]+\s+){{0,3}}?{TELLS_SEX.pattern}\b", out.text[first.end():], re.I):
            out = out.put(first.start("noun"), first.start("noun"), "female " if hit["sub"] == "She" else "male ")
    return out


def later(out, somebody):
    """What a sentence of its own says of somebody's clothes and things stands with them: "The caretaker Benno sweeps the floor. He wears a blue cap" """
    at = 0
    while hit := min(filter(None, (frame.search(out.text, at) for frame in (LATER, AND_HAS))), key=lambda hit: hit.start("does"), default=None):
        at = hit.end()
        spot = introduced(out.text, hit, somebody)
        pieces = [PIECE.match(out.text[a:b]) and (a, PIECE.match(out.text[a:b])) for a, b in parts(out.text, *hit.span("does"))]
        if spot is None or not all(pieces):
            continue
        new = []
        for a, piece in pieces:
            new += [" in " if re.match(r"wears|.*(?:wearing|in)$", piece["verb"], re.S) else " with ", (a + piece.start("what"), a + piece.end("what"))]
        long = len(out.text)
        moved = out.put(hit.start("joint"), hit.end()) if hit.re is AND_HAS else out.put(hit.start("sub"), hit.end() + (out.text[hit.end():hit.end() + 1] in ".!;"))  # first what stands further behind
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
        if not hit[0][-1:].isspace() or re.fullmatch(r"and|with|in|of|who|that|is|at|on|where|when|which|the|an?|his|her", hit[0].strip()):
            break
    return 0
