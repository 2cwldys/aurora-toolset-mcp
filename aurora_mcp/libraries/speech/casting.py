"""Which voice somebody has: from what they are, from the words that made them, and from what the user says about it. A new word is one more line in TRAITS.
All of these voices are made up: they are the voice of a program, made higher, larger or rougher. Nobody real is copied, and none of the game's speakers"""
import hashlib
import math
import re
from typing import NamedTuple

import portrait

MAN, WOMAN, CHILD = "man", "woman", "child"  # a program has no voice of a child: it begins with the higher one, a woman's
STEPS = 3  # so often counts "deeper"
SMALL = 0.95  # a woman's or a child's voice from a smaller body than this isn't understood any more: measured with the speech recognition of Windows, 9 words of 12 became 0. Their pitch still goes up
OWN, LONGEST = " ~ ", 300  # letters of the user's own words about a voice. The newest stay
MANY = 3   # voices to choose from, for each person


class Voice(NamedTuple):
    """Each as so many times the usual"""
    sex: str = MAN      # or WOMAN, or CHILD
    high: float = 1.0
    large: float = 1.0  # the body that it comes from
    fast: float = 1.0
    rough: float = 0.0  # 0 to 1
    number: int = 1     # which of the voices of the program
    who: str = ""       # tells one person from another, for a speaker with many voices: it stays when they get deeper or older
    born: float = 1.0   # how high it is by nature, before the user asked for deeper or higher
    like: portrait.Portrait | None = None  # in words, for a speaker that makes a voice of them

    def __repr__(self):
        """A line on the disk is called after this (dialogs.sound_name). who and born follow from the same words as all others, so they need no part in it, and what was spoken before they came keeps its name"""
        return f"Voice({', '.join(f'{name}={value!r}' for name, value in zip(self._fields[:6], self))})"


class Trait(NamedTuple):
    name: str     # as it is kept with the person
    group: str    # of these only one counts, the last
    pattern: str
    high: float = 1.0
    large: float = 1.0
    fast: float = 1.0
    rough: float = 0.0
    step: bool = False  # it changes what is there, and may be said again


TRAITS = [Trait("older", "age", r"older|more aged", 0.97, 1.0, 0.95, 0.12, True), Trait("younger", "age", r"younger", 1.06, 0.98, 1.03, 0.0, True),
          Trait("deeper", "height", r"deeper|lower", 0.92, 1.03, 1.0, 0.0, True), Trait("higher", "height", r"higher|brighter", 1.08, 0.98, 1.0, 0.0, True),
          Trait("rougher", "grit", r"rougher|hoarser|gruffer", 0.98, 1.0, 1.0, 0.25, True), Trait("slower", "pace", r"slower|more slowly|calmer", fast=0.92, step=True), Trait("faster", "pace", r"faster|quicker|more quickly", fast=1.09, step=True),
          Trait("old", "age", r"old|aged|elderly|ancient|grand(?:pa|ma|father|mother)|crone|(?:gray|grey|white)[ -](?:hair\w*|beard\w*)", 0.92, 1.04, 0.86, 0.3),
          Trait(CHILD, "age", r"child|kid|little (?:boy|girl)|boy|girl|urchin", 1.18, 0.95, 1.0), Trait("young", "age", r"young|youthful|lad|lass|maid(?:en)?", 1.1, 0.95, 1.05),
          Trait("deep", "height", r"deep|low|bass|dark voice", 0.84, 1.06), Trait("high", "height", r"high|squeaky|shrill|bright|thin voice", 1.17, 0.94),
          Trait("gruff", "grit", r"gruff|hoarse|rough|rasp(?:y|ing)|gravel\w*|croak\w*|grim|scarred", 0.95, 1.0, 0.97, 0.6), Trait("gentle", "grit", r"gentle|soft|warm|smooth|kind(?:ly)?|friendly|shy", 1.02, 1.0, 0.94),
          Trait("slow", "pace", r"slow(?:ly)?|calm|tired|sleepy|lazy|wise|dignified|solemn", fast=0.86), Trait("quick", "pace", r"fast|quick(?:ly)?|nervous|hasty|excited|cheerful", fast=1.13),
          Trait("giant", "kind", r"giant|giantess|ogre\w*|troll|demon|devil|dragon|golem|minotaur", 0.78, 1.16, 0.92, 0.3), Trait("half-orc", "kind", r"half-?orc|orc\w*|bugbear", 0.84, 1.12, 0.97, 0.4),
          Trait("dwarf", "kind", r"dwar(?:f|ves|ven)", 0.9, 1.07, 0.97, 0.22), Trait("goblin", "kind", r"goblin|kobold|imp|gremlin", 1.24, 0.87, 1.05, 0.15),
          Trait("halfling", "kind", r"halfling|gnome|pixie|fairy|sprite", 1.18, 0.9, 1.05), Trait("elf", "kind", r"(?:half-?)?el(?:f|ves|ven)|drow", 1.05, 0.97, 0.97),
          Trait("ghost", "kind", r"ghost|spirit|specter|undead|lich|vampire", 0.92, 1.05, 0.82, 0.15),
          Trait(WOMAN, "sex", r"wom[ae]n|female|lady|queen|princess|she|her"), Trait(MAN, "sex", r"m[ae]n|male|gentleman|king|prince|he|his")]
WHICH = re.compile(r"\b(?:the )?(?:(first|second|third)|(another|different|other)|voice (?:number )?([1-9])|([1-9]))(?: voice| one)?\b", re.I)
ORDER = {"first": 1, "second": 2, "third": 3}
RACES = {0: "dwarf", 1: "elf", 2: "halfling", 3: "halfling", 4: "elf", 5: "half-orc"}  # by the game's numbers: gnome and halfling sound alike
FILLING = r"sounds?|speaks?|says?|talks?|gets?|has|have|be|is|are|with|a|an|the|and|but|very|more|bit|little|voices?|like|please|of|in|to|much|rather|quite|somewhat|should|shall|give|again|aloud|out|loud|their|its|no|now|too"


def heard(words):
    """What the user says about a voice -> ([traits], which of the voices or 0, [words that nothing here knows]). -1: another one than now"""
    found, rest = [], words.lower()
    number = 0
    if hit := WHICH.search(rest):
        number = ORDER.get(hit[1]) or (-1 if hit[2] else int(hit[3] or hit[4]))
        rest = rest[:hit.start()] + rest[hit.end():]
    for trait in TRAITS:
        if re.search(rf"\b(?:{trait.pattern})\b", rest):
            found.append(trait)
            rest = re.sub(rf"\b(?:{trait.pattern})\b", " ", rest)
    return found, number, [word for word in re.findall(r"[^\W\d_][\w'-]*", rest) if not re.fullmatch(FILLING, word)]


def merged(kept, traits, number, own=""):
    """What is kept with somebody ("old deeper deeper 2"), with something new said about it. own: words that no trait stands for, "with a French accent": they are kept as they are, behind a ~, for a
    speaker that understands them"""
    kept, _, had = kept.partition(OWN)
    own = "; ".join(filter(None, ["" if own and own in had else had, own]))[-LONGEST:]
    words, which = kept.split(), 1
    if words and words[-1].isdigit():
        which = int(words.pop())
    by = {trait.name: trait for trait in TRAITS}
    words = [word for word in words if word in by]
    for trait in traits:
        if trait.step:
            other = next((one.name for one in TRAITS if one.step and one.group == trait.group and one is not trait), "")
            if other in words:  # "higher" after "deeper" takes that back
                words.remove(other)
            elif words.count(trait.name) < STEPS:
                words.append(trait.name)
        else:
            words = [word for word in words if by[word].group != trait.group] + [trait.name]
    which = which % MANY + 1 if number < 0 else min(number, MANY) or which
    return " ".join([*words, str(which)]) + (OWN + own if own else "")


def voice(name, kept, about="", race=6, sex=None):
    """The Voice of somebody. kept: see merged. about: the sentence that made them. The same person has the same one each time, and two guards don't sound alike"""
    all_of_it, (kept, _, own) = kept or "1", kept.partition(OWN)
    *words, which = (kept or "1").split()
    by, chosen = {trait.name: trait for trait in TRAITS}, {}
    for trait in [by[RACES[race]]] if race in RACES else []:
        chosen[trait.group] = trait
    for trait in heard(f"{name} {about}")[0] if name or about else ():
        if trait.group != "sex" or sex is None:  # what the body is counts more than a word of a sentence
            chosen.setdefault(trait.group, trait)
    chosen |= {by[word].group: by[word] for word in words if not by[word].step}
    out = [1.0, 1.0, 1.0, 0.0]
    for trait in [*chosen.values(), *(by[word] for word in words if by[word].step)]:
        out = [out[0] * trait.high, out[1] * trait.large, out[2] * trait.fast, max(out[3], trait.rough) if not trait.step else out[3] + trait.rough]
    dice = hashlib.sha1(f"{name.lower()} {which}".encode()).digest()
    out = [out[0] * (0.93 + dice[0] / 255 * 0.14), out[1] * (0.96 + dice[1] / 255 * 0.08), out[2] * (0.96 + dice[2] / 255 * 0.08), min(1.0, out[3])]
    its = chosen["sex"].name if "sex" in chosen and (sex is None or "sex" in {by[word].group for word in words}) else WOMAN if sex == 1 else MAN
    its = CHILD if CHILD in {trait.name for trait in chosen.values()} else its
    out[1] = out[1] if its == MAN else max(SMALL, out[1])
    made = re.split(r"[\"']|\bwho (?:says?|speaks?|tells?|sells?)\b", about)[0][:120]  # "an old innkeeper who says 'Come in!'"
    made = re.sub(rf"^\w+: |\b{re.escape(name)}\b[:,]?\s*", "", made)  # the tool that made them stands first in their comment
    like = portrait.drawn(name, its, [trait.name for trait in chosen.values()], [word for word in words if by[word].step], own, all_of_it, made)
    return Voice(its, *(round(value, 3) for value in out), int(which), dice.hex()[:12], round(math.prod(trait.high for trait in chosen.values()), 3), like)


def told(kept, one):
    """A voice in words"""
    kept, _, own = kept.partition(OWN)
    *words, which = (kept or "1").split()
    counted = [f"{'much ' * (words.count(word) > 1)}{word}" for word in dict.fromkeys(words) if word not in (MAN, WOMAN, CHILD)]
    return f"voice {which}: a {one.sex}'s" + (f", {', '.join(counted)}" if counted else "") + (f", {own}" if own else "")
