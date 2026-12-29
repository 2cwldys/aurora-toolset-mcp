"""Whether what players read is spelled right. No dictionary has to be fetched for it: the game's own texts are 12 MB of proofread words, in each language that is installed. A word is doubted if it never
stands there and one stands there often that it is only a slip away from: two letters changed places, one missing or too many, a vowel or a sound that is written like another.
    spelling.doubted(text, words)          [(the word as it stands there, the right one, where it begins)]
    spelling.of_module(files)              Report: rows of what is doubted, each with its place, and what to say
    spelling.put_right(files, {"Tavren": "Tavern"})   ({file: its new bytes}, how many), only in what players read
It is measured, too: of 97,000 words in five modules of the game 14 are doubted, and all of those are slips."""
import difflib
import functools
import re
import struct
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import find_game  # noqa: F401  (must come before nwn.environ is used)

import colortext
import everywhere
import palette
import windowbook
from module_check import load_gff, packed
from nwn.types import GenderedLanguage
from shelf import bench

WORD = re.compile(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)*")
TOKEN = re.compile(r"<[^<>]*>")  # <FirstName>, and the colors
TONGUES = ("English", "French", "German", "Italian", "Spanish", "Polish")
READ = {"name", "last name", "description", "line"}  # what everywhere.place_of calls the texts that players see
LEAST = 2000  # words that a list needs before anybody is told that they misspelled something
ENDS = ("'s", "\u2019s", "s", "es", "ed", "d", "ing", "ly", "er", "r", "ers", "ness", "less", "like", "y", "est", "able", "ish", "ward", "wards", "n")
FRONTS = ("un", "re", "in", "non", "over", "under", "out", "mis", "dis", "fore")
ALSO = (("our", "or"), ("ise", "ize"), ("isi", "izi"), ("isa", "iza"), ("yse", "yze"), ("tre", "ter"), ("lle", "le"), ("lli", "li"), ("ogue", "og"), ("ence", "ense"), ("grey", "gray"))  # British
VOWELS, SOUNDS = set("aeiouy"), {frozenset(two) for two in ("cs", "ck", "sz", "mn", "gj", "fv", "dt", "bp")}
OFTEN = 4  # whoever writes a word so often means it
MOST = 200
SIGNS = {"true", "false", "yes", "no", "right", "wrong", "none", "null"}  # an answer to a question, unless what stands there looks like that word
ALLOWED = "right_words.txt"


class Words:
    """All words of a language as the game uses them. texts: one long text"""
    def __init__(self, texts, english=True):
        self.many, self.small, self.sure, self.right = Counter(), Counter(), {}, set()
        for word, times in Counter(WORD.findall(TOKEN.sub(" ", texts))).items():
            self.many[word.lower().replace("\u2019", "'")] += times
            self.small[word] += times * word.islower()
        self.letters = sorted({letter for word, times in self.many.items() if times > 20 for letter in word if letter.isalpha()})
        if english:
            for line in Path(__file__).with_name("spelling.txt").read_text("utf-8").splitlines():
                wrong, is_, word = line.partition(" = ")
                if is_:
                    self.sure[wrong] = word
                elif not line.startswith("#"):
                    self.right |= set(line.split())

    def fine(self, word):
        """Whether the game says it, or a word that this one is made of"""
        many = self.many
        if many[word] or word in self.right or word.endswith("in") and many[word + "g"]:  # hearin'
            return True
        if any(many[word + end] >= 3 for end in ("s", "d", "ing")) or any(a in word and many[word.replace(a, b)] >= 3 for a, b in ALSO):
            return True
        for end in ENDS:
            stem = word[:-len(end)]
            if word.endswith(end) and len(stem) >= 3 and (stem in self.right or many[stem] >= 3 or many[stem + "e"] >= 3 or stem[-1] == stem[-2] and many[stem[:-1]] >= 3 or stem[-1] == "i" and many[stem[:-1] + "y"] >= 3):
                return True
        return (any(word.startswith(front) and len(word) - len(front) >= 4 and many[word[len(front):]] >= 3 for front in FRONTS)
                or any(many[word[:n]] >= 5 and many[word[n:]] >= 5 for n in range(3, len(word) - 2)))

    def near(self, word, name=False):
        """{what the game says often: how often} of all that is one slip away. The first letter is nearly never wrong"""
        out, long, many = {}, len(word) >= 6, self.many

        def put(one, least):
            if one != word and many[one] >= least:
                out[one] = many[one]
        for n in range(len(word) + 1):
            a, b = word[:n], word[n:]
            if len(b) > 1 and b[0] != b[1] and (a or not name):
                put(a + b[1] + b[0] + b[2:], 12)
            if a and b and (long or b[0] == a[-1]):
                put(a + b[1:], 6 if long else 12)
            for letter in self.letters if a else ():
                if long or letter in (a[-1], b[:1]):
                    put(a + letter + b, 6 if long else 12)
                if b and long and (letter in VOWELS and b[0] in VOWELS or frozenset((letter, b[0])) in SOUNDS):
                    put(a + letter + b[1:], 12)
        return out

    @functools.lru_cache(maxsize=50_000)  # noqa: B019  one of these lives as long as the program
    def right_for(self, word):
        """The word that was meant, or "". word: as it stands there"""
        low = word.lower().replace("\u2019", "'")
        if low in self.sure:
            return _like(word, self.sure[low])
        if len(low) < 4 or "'" in low or self.fine(low) or not (near := self.near(low, word[0].isupper())):
            return ""
        best = max(near, key=lambda one: near[one] * (3 if len(one) > len(low) else 1))  # a letter that is missing is likelier than one too many
        if word[0].isupper():  # it may be a name, and those are made up
            swapped, times = sorted(best) == sorted(low), near[best]
            if not (swapped and times >= 12 or times >= 60 and self.small[best] >= 30 and len(low) >= 7):
                return ""
        return _like(word, best)


def _like(word, other):
    """The other one with the capitals of this one"""
    return other.upper() if word.isupper() and len(word) > 1 else other[0].upper() + other[1:] if word[0].isupper() else other


@functools.lru_cache(maxsize=6)
def _known(path, stamp):
    data = Path(path).read_bytes()
    tongue, _, start = struct.unpack_from("<3I", data, 8)
    return tongue, Words(data[start:].decode("cp1250" if tongue == 5 else "cp1252", "replace"), tongue == 0)


def known():
    """{number of the language: a function that gives its Words} of what the game here has"""
    first = palette.talk_table()
    if not first:
        return {}
    out = {}
    for path in [first, *sorted(first.parents[2].glob("*/data/dialog.tlk"))]:
        try:
            with open(path, "rb") as file:
                tongue = struct.unpack_from("<8xI", file.read(12))[0]
            out.setdefault(tongue, functools.partial(lambda path: _known(str(path), path.stat().st_mtime_ns)[1], path))
        except (OSError, struct.error):
            continue
    return out


# ---- a text --------------------------------------------------------------------------------------------------
def words_in(text):
    """[(word, where it begins)] of what is read. What stands for a sound that somebody swallows, fallin' or 'tis, is left out"""
    shown = TOKEN.sub(lambda found: " " * len(found[0]), text)
    return [(found[0], found.start()) for found in WORD.finditer(shown) if "'" not in (shown[found.start() - 1:found.start()], shown[found.end():found.end() + 1])]


def doubted(text, words, left=frozenset()):
    """left: words in small letters that are right"""
    return [(word, right, at) for word, at in words_in(text) if word.lower() not in left and (right := words.right_for(word))]


# ---- what the user says is right -----------------------------------------------------------------------------
def _file():
    return bench.data / ALLOWED


def allowed():
    try:
        return frozenset(line.strip().lower() for line in _file().read_text("utf-8").splitlines() if line.strip())
    except OSError:
        return frozenset()


def allow(words):
    """These are right from now on, in each module"""
    _file().parent.mkdir(parents=True, exist_ok=True)
    _file().write_text("".join(f"{word}\n" for word in sorted(allowed() | {word.lower() for word in words})), "utf-8")


# ---- for the window of our own toolset ------------------------------------------------------------------------
def for_people(files):
    """What is doubted in all of the module, for its window "Check" """
    if not known():
        return {"who": "spelling", "title": "Spelling", "trouble": "words are looked up in the game's own texts, and those aren't here"}
    rows, said = of_module(files)
    return {"who": "spelling", "title": "Spelling", "there": True, "many": len(rows), "found": [{"key": row["key"], "wrong": row["wrong"], "right": row["right"],
            "words": f"{row['wrong']}, in the {row['what']}: {row['said']}" + (f" And {row['times'] - 1} more." if row["times"] > 1 else "")} for row in rows], "said": said}


def beside(sheet):
    """{field: [[the word as it stands there, the right one]]} of the settings of one thing, see asking.py. Only what players read, and that is what may have colors"""
    out, left, tables = {}, allowed(), known()
    for field in (one for tab in sheet["tabs"] for one in tab["fields"] if one.get("colors") and isinstance(one.get("now"), str)):
        tongue = field.get("tongue") or TONGUES[0]
        table = tables.get(TONGUES.index(tongue)) if tongue in TONGUES else None
        if table and field["now"].strip() and len((words := table()).many) >= LEAST and _language([field["now"], *["the of and"] * (tongue == TONGUES[0])], [words]):
            if doubts := list(dict.fromkeys((wrong, right) for wrong, right, _ in doubted(field["now"], words, left))):
                out[field["label"]] = doubts
    return out


# ---- a module ------------------------------------------------------------------------------------------------
class Report(NamedTuple):
    rows: list  # [{"key", "what", "file", "wrong", "right", "said": the words around it, "times": how often in all}]
    said: list  # [what else there is to say]


@functools.lru_cache(maxsize=12_000)
def _read(name, data):
    """((way, language or None, text), ...) of what players read in a file"""
    if name.endswith(windowbook.ENDING):
        try:
            return tuple(((way, what), None, text) for _, _, text, way, what in windowbook.texts(windowbook.read(data)))
        except ValueError:
            return ()
    if name.rpartition(".")[2] not in everywhere.TREES - {"fac"}:
        return ()
    return tuple((way, key.to_id() // 2 if isinstance(key, GenderedLanguage) else None, text) for _, key, text, way in everywhere._texts(load_gff(data)[0]) if text and _is_read(way))


def _is_read(way):
    return "VarTable" not in way and everywhere.SPOKEN.get(way[-1]) in READ


def _language(texts, there):
    """The Words that these texts are written in, or None. there: those that may be. Half of the words have to be known in it"""
    some = {word.lower() for text in texts for word, _ in words_in(text)}
    best = max(there, key=lambda one: sum(one.many[word] > 0 for word in some), default=None)
    return best if best and some and sum(best.many[word] > 0 or best.right_for(word) != "" for word in some) * 2 >= len(some) else None


def of_module(files):
    said, left, tables = [], allowed(), known()
    read = {name: _read(name, data) for name, data in sorted(files.items())}
    tongues = Counter(tongue for rows in read.values() for _, tongue, _ in rows if tongue is not None)
    if not tables:
        return Report([], ["The game's own texts aren't here, and words are looked up in them"])
    first = next(iter(tables))  # that of the game itself. The tables are there, so nobody is asked for the game: a computer of GitHub has none
    lists = {}  # {language as it is noted in the file: its Words}. Many write in their own one and note it as English
    for tongue in [*tongues, None]:
        texts = [text for rows in read.values() for _, one, text in rows if one == tongue]
        there = [one() for number, one in tables.items() if number in (tongue, first)]
        found = _language(texts, there) or _language(texts, [one() for one in tables.values()]) if texts else None
        lists[tongue] = found if found and len(found.many) >= LEAST else None
        if texts and not lists[tongue] and tongue is not None:
            said.append(f"What stands there as {TONGUES[tongue] if tongue < len(TONGUES) else 'another language'} is in none of the languages that the game has here, and wasn't looked at")
    times = Counter(word.lower() for rows in read.values() for _, _, text in rows for word, _ in words_in(text))
    rows, seen = [], Counter()
    for name, texts in read.items():
        lines = None
        for way, tongue, text in texts:
            for wrong, right, at in doubted(text, lists[tongue], left) if lists[tongue] else ():
                low = wrong.lower()
                if times[low] >= OFTEN and low not in lists[tongue].sure and (wrong[0].isupper() or sorted(low) != sorted(right.lower())):  # Tarin is no Train
                    continue
                seen[wrong] += 1
                if seen[wrong] > 1 or len(rows) >= MOST:
                    continue
                lines = everywhere.lines_of(name, files[name]) if lines is None else lines
                key, what = everywhere.place_of(name, way, lines)
                shown = TOKEN.sub("", text[:at])
                rows.append({"key": key, "what": what, "file": name, "wrong": wrong, "right": right, "said": everywhere._cut(colortext.plain(text), max(0, colortext.plain(text).find(wrong, max(0, len(shown) - 2))), len(wrong))})
    return Report([row | {"times": seen[row["wrong"]]} for row in rows], said)


def told(files):
    """The same for an agent"""
    rows, said = of_module(files)
    lines = [f"{row['wrong']} -> {row['right']}? | {row['file']}, {row['what']}" + (f", and {row['times'] - 1} more" if row["times"] > 1 else "") + f" | {row['said']}" for row in rows]
    how = ['set_properties("spelling", {"' + rows[0]["wrong"] + '": "' + rows[0]["right"] + '"}) puts it right wherever players read it, and {"' + rows[0]["wrong"] + '": true} says that it is meant so. Names are made up: '
           "ask the user before you change one"] if rows else ["No word that players read looks misspelled."]
    return "\n".join([*lines, *said, *how])


def meant(values):
    """What somebody says about words, {"Tavren": "Tavern", "Zvim": True} -> ([those that are right as they are], {word: the right one}). Whatever else stands there would go into the texts of the module"""
    right, words = [], {}
    for word, other in values.items():
        said = other.strip() if isinstance(other, str) else ""
        if other is True or said and said == word.strip():
            right.append(word)
        elif not re.search(r"[^\W\d_]", said) or said.lower() in SIGNS and not difflib.get_close_matches(said.lower(), [word.lower()], cutoff=0.7):
            raise ValueError(f"{word!r}: {other!r} is no word to put there. Give the right word, such as {{\"Tavren\": \"Tavern\"}}, or true without quotes if it is right as it is. "
                             "To take a word out, change that text itself. Nothing was changed.")
        else:
            words[word] = said
    return right, words


def put_right(files, words):
    """words: {as it stands there: the right one} -> ({file: its new bytes}, {word: how many times}). All in one go: what was put there is no word to be put right"""
    wanted = re.compile("|".join(everywhere._whole(word).pattern for word in sorted(words, key=len, reverse=True)))
    out, many = {}, Counter()

    def changed(text):
        def one(hit):
            many[hit[0]] += 1
            return words[hit[0]]
        return wanted.sub(one, text)
    for name, data in files.items():
        if not any(wanted.search(text) for _, _, text in _read(name, data)):
            continue
        if name.endswith(windowbook.ENDING):
            window = windowbook.read(data)
            for holder, key, text, _, _ in windowbook.texts(window):
                holder[key] = changed(text)
            out[name] = windowbook.written(window)
            continue
        root, form = load_gff(data)
        for holder, key, text, way in list(everywhere._texts(root)):
            if _is_read(way) and (new := changed(text)) != text:
                holder[key] = type(holder[key])(new)
        out[name] = packed(root, form)
    return out, many
