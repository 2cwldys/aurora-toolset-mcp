"""Names and texts in the languages of the game. A field that people read holds one text for each language, and for each a second one for a player who is a woman, where a language needs other words for her.

    asked("Name in German")                  -> ("Name", 4)           also "Name (German)", "Text (Polish, to women)", "10 (French)". Without a language ("Name", None)
    others(value)                            -> {"German": "Fass"}    what a field says in all languages but English
    say(value, "Fass", 4)                    -> the same field with this text for German, or without one if it is ""

The main words are those that a window shows when nobody asks for a language: the English ones, or else the first there are. Western languages share their letters. Polish, Korean, Chinese and Japanese have
others, and the game reads each text with those of its language, so that is how they stand in the file."""
import re

from nwn import gff
from nwn.types import GenderedLanguage, Language

import colortext
import gfftree
import palette

NAMES = {0: "English", 1: "French", 2: "German", 3: "Italian", 4: "Spanish", 5: "Polish", 128: "Korean", 129: "Chinese (traditional)", 130: "Chinese (simplified)", 131: "Japanese"}
SAID = {"english": 0, "en": 0, "french": 1, "fr": 1, "german": 2, "de": 2, "italian": 3, "it": 3, "spanish": 4, "es": 4, "polish": 5, "pl": 5, "korean": 128, "ko": 128, "traditional chinese": 129,
        "chinese traditional": 129, "simplified chinese": 130, "chinese simplified": 130, "chinese": 130, "zh": 130, "japanese": 131, "ja": 131}
LETTERS = {5: "cp1250", 128: "cp949", 129: "cp950", 130: "cp936", 131: "cp932"}
WOMEN = ", to women"
NOBODY = 0xFFFFFFFF
ENGLISH = GenderedLanguage.from_id(0)
TO_WOMEN = re.compile(r" (?:(?:as )?said )?(?:to|for) (?:a )?wom[ae]n$| fem(?:ale|inine)$")
SIGN = re.compile(f"{colortext.SIGN.pattern.replace('(', '(?:')}|{colortext.MARK.pattern}|{colortext.STOP}", re.S)
ASKED = re.compile(r"(.*?\S)\s*(?:\s+in\s+([^()\[\]]+(?:\([^()]*\))?[^()]*)|[(\[]\s*(.+?)\s*[)\]])", re.I | re.S)


def _far(cls, number):
    """The package knows six languages, and fell over a file with a word of Korean in it"""
    if number not in NAMES:
        return None
    one = int.__new__(cls, number)
    one._name_, one._value_ = NAMES[number].upper(), number
    cls._value2member_map_[number] = one
    return one


Language._missing_ = classmethod(_far)


def asked(name):
    """(what is meant, the number of its language, or None if none was named)"""
    if hit := ASKED.fullmatch(str(name).strip()):
        said = " " + " ".join(re.findall(r"[^\W\d_]+", (hit[2] or hit[3]).lower()))
        woman = TO_WOMEN.search(said)
        said = said[:woman.start()] if woman else said
        if said.strip() in SAID and (hit[3] or len(said) > 3):  # "Name (de)", but not "Name in de"
            return hit[1], 2 * SAID[said.strip()] + bool(woman)
    return name, None


def called(number):
    """ "German" or "German, to women" """
    return NAMES[number // 2] + WOMEN * (number % 2)


def main(value):
    """The key of the main words, or None if there are none"""
    there = [key for key, text in (getattr(value, "entries", None) or {}).items() if text]
    return ENGLISH if ENGLISH in there else next(iter(there), None)


def around(text, how):
    """how(words) for all but the signs of colors, whose three letters are numbers and belong to no language"""
    out, at = [], 0
    for sign in SIGN.finditer(text):
        out += how(text[at:sign.start()]), sign[0]
        at = sign.end()
    return "".join(out) + how(text[at:])


def read(text, key):
    """The words of a language with its own letters. text: as it was read, with those of the game that is installed here"""
    page = LETTERS.get(int(key.lang))
    return around(text, lambda words: words.encode(gfftree.letters(), "replace").decode(page, "replace")) if page else text


def fits(words, page):
    try:
        return words.encode(page)
    except UnicodeEncodeError:
        return None


def written(text, key):
    """The other way around. Letters that this language lacks can't stand in the file: a ValueError"""
    page = LETTERS.get(int(key.lang), gfftree.letters())

    def how(words):
        if (data := fits(words, page)) is None:
            letter = next(one for one in words if fits(one, page) is None)
            other = [f'"Name in {NAMES[n]}"' for n, its in LETTERS.items() if n != int(key.lang) and fits(words, its) is not None]
            raise ValueError(f"the game has no letter {letter!r} in {NAMES[int(key.lang)]}" + (f". Say which language it is, such as {' or '.join(other)}" if other else ""))
        return data.decode(gfftree.letters())
    return around(text, how)


def others(value):
    """{"German": its text}, colors as people write them. Without the English words, for nearly every text has those and a window shows them anyway"""
    return {called(key.to_id()): colortext.read(read(text, key)).replace("\r\n", "\n") for key, text in (getattr(value, "entries", None) or {}).items() if text and key != ENGLISH}


def own(value, number):
    """The words in this language, or "" where nobody has written any"""
    key = GenderedLanguage.from_id(number)
    return colortext.read(read((getattr(value, "entries", None) or {}).get(key, ""), key)).replace("\r\n", "\n")


def told(value):
    """What a window needs to know of it, see field_of in asking.py"""
    first = main(value)
    return {"in": others(value), **({"tongue": called(first.to_id())} if first and first != ENGLISH else {})}


def say(value, said, number=None):
    """The field with other words, and all languages that nobody spoke of as they are. value: the field as it is, or None. number: of the language, None: the main words. said "": without them.
    The number of a text of the game stays as in the toolset: the game shows it only where there are no words. So whoever adds a language to such a text keeps the game's words beside it"""
    there, strref = dict(getattr(value, "entries", {})), int(getattr(value, "strref", NOBODY))
    if number is None:
        key = ENGLISH if ENGLISH in there else next(iter(there), ENGLISH)
    else:
        key = GenderedLanguage.from_id(number)
        if not there and key != ENGLISH and str(said).strip() and (its := palette.text_of(strref)):
            there[ENGLISH] = its
    if str(said):
        there[key] = written("\n".join(str(said).splitlines()), key)
    else:
        there.pop(key, None)
    return gff.CExoLocString(gff.Dword(strref) if there else NOBODY, there)
