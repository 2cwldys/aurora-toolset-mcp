"""Everything that is known here, ready to be searched. Each source, such as a guide, a page of the wiki, the tools or what a library knows, is a batch: its passages with their words, and the questions people ask about
them (questions.txt). A question is understood (plainwords.py) and weighed against all of them.

To read all that takes about a second, so the batches lie in one file, agent_data/known.db, that every server on this computer reads and writes: Claude and the local agents each have one of their own.
A batch is found by what it was made of, never by its age: a guide that was changed is another batch, and so is one that other code would make. Nobody waits for the file: who can't read it makes the batch himself,
and who can't write it leaves that to the next one. A file that is broken, or of an older form, is made anew. Engine: it knows no library."""
import collections
import contextlib
import functools
import hashlib
import heapq
import itertools
import marshal
import math
import re
import sqlite3
import sys
import threading
import time
import zlib
from pathlib import Path
from typing import NamedTuple

import plainwords
from plainwords import STOP, WORD, parts, plain, root, split, stem, weak

ENOUGH = 0.55  # so much of the question, weighed by how rare its words are, stands in a passage that answers it
NAME = re.compile(r"\b(?:\w+\.2da|[a-z]+_\w+|[A-Z][A-Z0-9]*_\w+|[A-Z][a-z]+(?:[A-Z]+[a-z0-9]*)+)\b")  # traps.2da, nw_it_torch001, EFFECT_TYPE_*, GetIsPC
BUILT = "mended in this MCP"
CODE = re.compile(r"\b\w+\.(?:py|cmd|sh|md)\b|\b(?:mcp|python|unittest|test suite|github|workflow harness|traceback)\b", re.I)
SCRIPT = re.compile(r"\b(?:scripts?|functions?|nwscript|code|int|float|void|\w+\(\))|[a-z][A-Z]")
TABLE = re.compile(r"\b(?:2da|tables?|rows?|columns?|\w+\.2da)\b", re.I)

# What the ranking goes by. They were found with the questions of test_questions.py: whoever changes one runs it, for what helps one question may hurt ten others
RAREST = 5.5  # what a word weighs at most: one that stands in a single passage is no better sign than one that stands in ten
LOST = 5.2    # a word that nobody here knows weighs so much: then something else is meant, unless all the rest fits well
LITTLE = 0.3  # what a weak word weighs of that
EVEN = 0.7    # weights ** this: so one rare word alone doesn't decide
SLIP, ALIKE, ROOT, SEVERAL = 0.8, 0.6, 0.7, 0.9  # how well a word stands for the one that was said: put right, of the same meaning, of the same root, for several words
TITLE, NAMED, BESIDE, WHOLE = 0.8, 1.0, 0.25, 0.2  # what more it is worth if the words stand in the heading, if a name is in its call, if they stand side by side, and if the heading holds little else
LONG = 0.06   # a long passage has many words by chance
STUCK = 0.35  # who is stuck with a tool wants to know about that tool
ASKED, UNASKED, SMALL, DENIES = 2.0, 0.8, 0.5, 2.0  # what it is worth to be like a question that is answered there, what words of that take away that weren't asked for, and what a small word counts in it, or one that says "not"
CLOSE = 0.3   # what is told comes so near to the best one
UNMET = 0.05  # a passage without the word that says most, one that is rare here, answers so much less of the question
HEADED = 0.4  # what guests wrote only answers a question if so much of it stands in the heading: a long finding has many words by chance, and somebody else's heading says what it is about
BULK = 1500   # a source with more passages than that counts as so many when it is about how rare a word is: else ten thousand scripts would decide what is rare in the guides
# {beginning of where: (its number, what it is worth beside a guide)}
KINDS = {"about ": 0.1, "the game's table ": -0.5, "function": -0.5, "lesson": -0.25, BUILT: 0.5}


class Find(NamedTuple):
    """A passage that may answer something"""
    where: str       # "guide terrain, Roads"
    call: str        # what opens the whole: guide("terrain")
    text: str
    words: str = ""  # what else it is found by


class Batch(NamedTuple):
    """The passages of one source, ready to be searched. It is never changed, so several questions may read it at once"""
    finds: tuple   # (where, call, text, words) of each passage
    kinds: bytes   # which of KINDS each is, from 1 on; 0: none of them
    long: tuple    # what its score is divided by, since it is long
    words: dict    # {stem: (how many passages have it, how many get it from a question, those with it in the heading, those with it in the text or a question, the questions with it)}
    roots: dict    # {root: stems that have it}
    spoken: dict   # {word as it is written: how often}
    asked: tuple   # of each question that is answered here: (its stems, those of weak words, those of small words, the passages that answer it)


def for_builders(question):
    """Whether somebody asks about this program and its tests, not about a module"""
    return CODE.search(question) is not None


def called(find):
    """The name that the call of a function has in it: look_up("GiveGoldToCreature", ...)"""
    return find.call.partition('"')[2].partition('"')[0] if find.where == "function" else ""


def place_of(find):
    """How questions.txt calls where a passage stands: "guide terrain", "about make_item", "lesson inn", "function GetIsPC", "script nw_o2_boss", else the beginning of its where"""
    if found := re.match(r'guide\("(study )?([\w-]+)[":]', find.call):
        if find.where.startswith("lesson " if found[1] else "guide "):
            return f"{'lesson' if found[1] else 'guide'} {found[2]}"
    return f"function {called(find)}" if find.where == "function" else re.sub(r"^the game's (table|script) ", r"\1 ", re.sub(r"^script note ", "note ", find.where)).partition(", ")[0]


def batch(finds, lines=()):
    """finds: [Find]. lines: of questions.txt, those that are about them"""
    finds, spoken, own, heads, bodies, whole, stemmed = [*dict.fromkeys(finds)], collections.Counter(), collections.Counter(), collections.defaultdict(list), collections.defaultdict(list), {}, {}

    def said(text):
        """-> the words of a text, and their stems"""
        tokens = {*plainwords.TOKEN.findall(text)}
        for token in tokens.difference(whole):
            whole[token] = some = parts(token)
            stemmed[token] = tuple(map(stem, some))
        return {*itertools.chain.from_iterable(map(whole.get, tokens))}, {*itertools.chain.from_iterable(map(stemmed.get, tokens))}
    long = []
    for n, find in enumerate(finds):  # there can be ten thousand of them, so what is done for each word is left to Python's own loops
        (head, tops), (body, texts) = said(f"{find.where} {find.words} {called(find)}"), said(find.text)
        spoken.update(head | body)
        own.update(tops | texts)
        for word in tops:
            heads[word].append(n)
        for word in texts:
            bodies[word].append(n)
        long.append(1 + LONG * math.log(1 + len(texts)))
    asked, having, told, there = [], {}, {}, {}
    for n, find in enumerate(finds) if lines else ():
        there.setdefault(place_of(find).lower(), []).append(n)
    for line in lines:
        place, _, questions = line.rpartition(": ")
        name, _, words = (one.strip() for one in place.partition(" ~ "))
        some = there.get(name.lower(), [])
        if words and some:  # as they are written if they stand somewhere so, else in capital letters or not
            texts = {n: f"{finds[n].where} {finds[n].text}" for n in some}
            some = [n for n in some if words in texts[n]] or [n for n in some if words.lower() in texts[n].lower()]
        for question in questions.split(";") if some else ():
            words = WORD.findall(plain(question))
            strong, little, small = {stem(one) for one in words if one not in STOP and not weak(one)}, {stem(one) for one in words if weak(one) and one not in STOP}, plainwords.small(words)
            little -= strong
            for word in words:
                spoken[word] = spoken.get(word, 0) + 1
            for word in strong | little:
                having.setdefault(word, []).append(len(asked))
                told.setdefault(word, set()).update(some)
            if strong or little:
                asked.append((tuple(strong), tuple(little), tuple(small), tuple(some)))
    words = {word: (own.get(word, 0), len(told.get(word, ())), tuple(heads.get(word, ())), tuple(sorted({*bodies.get(word, ()), *told[word]}) if word in told else bodies.get(word, ())), tuple(having.get(word, ()))) for word in {**own, **told}}
    roots = {}
    for word in words:
        if len(word) > 3 and word.isalpha() and (short := root(word)) != word:
            roots.setdefault(short, []).append(word)
    return Batch(tuple(map(tuple, finds)), bytes(kind_of(find) for find in finds), tuple(long), words, {short: tuple(some) for short, some in roots.items()}, dict(spoken), tuple(asked))


def light(small):
    """What the small words weigh together"""
    return sum((DENIES if word == "not" else SMALL) ** EVEN for word in small)


def kind_of(find):
    return next((n for n, begin in enumerate(KINDS, 1) if find.where.startswith(begin)), len(KINDS) + 1 if find.call == 'guide("pitfalls")' else 0)


# ---- which of it answers --------------------------------------------------------------------------------------------
class Search:
    """Weighs passages by how rare the words are that they share with the question, and by how much it is like one that is answered there"""
    def __init__(self, finds=(), batches=None, alike=(), private=(), guests=(), headed=0):
        """finds: [Find], or batches: [Batch] that were made of them. alike: [{word: what it is called here}] of libraries. private: numbers of the batches with words of the user. guests: [Batch] of what others
        wrote. They are weighed by themselves, see guests_say, so nothing that is ours is found less well because they are here. headed: how much of a question a heading must have"""
        self.batches, self.alike, self.private, self.headed = [batch(finds)] if batches is None else [*batches], [plainwords.synonyms()[0], *alike], frozenset(private), headed
        self.guests = Search(batches=guests, alike=alike, headed=HEADED) if guests else None
        self.own, self.told, self.many, self.rareness, self.heavy, self.last = {}, {}, 0, {}, {}, None
        for one in self.batches:
            share = min(1, BULK / (len(one.finds) or 1))
            self.many += len(one.finds) * share
            for word, (own, told, *_) in one.words.items():
                if own:
                    self.own[word] = self.own.get(word, 0) + own * share
                if told:
                    self.told[word] = self.told.get(word, 0) + told * share

    @functools.cached_property
    def known(self):
        """The stems of what is written here, without those that only a question or a note of the user has: such a word may be somebody's name"""
        return {word for n, one in enumerate(self.batches) if n not in self.private for word, row in one.words.items() if row[0]}

    def rare(self, word):
        """What a word says: the fewer passages have it, the more"""
        if word not in self.rareness:
            self.rareness[word] = 0.6 if word == "no" else min(RAREST, math.log(1 + self.many / (1 + (self.own.get(word) or self.told.get(word, 0)))))
        return self.rareness[word]

    def spoken(self, word):
        return sum(one.spoken.get(word, 0) for one in self.batches)

    @functools.cached_property
    def speller(self):
        known = {}
        for one in self.batches:
            for word, many in one.spoken.items():
                known[word] = known.get(word, 0) + many
        for word in self.alike[0]:
            known[word] = known.get(word, 0) + 20
        return plainwords.Speller({**known, **dict.fromkeys(STOP, 10000)})

    def beside(self, a, b):
        """Whether two words stand side by side somewhere here"""
        look, first, second = re.compile(rf"\b{a}[ -]?{b}", re.I), stem(a), stem(b)
        for one in self.batches:
            if first in one.words and second in one.words:
                both = {*one.words[first][2], *one.words[first][3]} & {*one.words[second][2], *one.words[second][3]}
                if any(look.search(f"{one.finds[n][0]} {one.finds[n][2]}") for n in both):
                    return True
        return False

    def stands_for(self, word):
        """{stem: how well it stands for this word} of all that is written here"""
        mine, here = stem(word), lambda other: other in self.own or other in self.told
        out = {**dict.fromkeys(filter(here, plainwords.others(word, self.alike)), ALIKE), **({mine: 1.0} if here(mine) else {})}
        if len(mine) > 3:
            short = root(mine)
            for other in filter(here, {short, *(other for one in self.batches for other in one.roots.get(short, ()))}):
                out.setdefault(other, ROOT)
        return out

    def weight(self, word, also):
        """What a word of the question weighs: one that is rare here only because people here say another one for it weighs no more than that"""
        mine, others = stem(word), [self.rare(other) for other in also if other != stem(word)]
        weight = max(others) if mine not in also else min(self.rare(mine), max(others)) if others and word in self.alike[0] else self.rare(mine)
        return weight * (LITTLE if weak(word) else 1)

    def meaning(self, question):
        """-> ([(word, its weight, {stem: how well it stands for the word})], the stems of the small words)"""
        said = plain(question)
        out, seen, words = [], set(), WORD.findall(said)
        whole = f" {' '.join(words)} "
        small, several = plainwords.small(words), [(some.split(), here) for some, here in plainwords.synonyms()[1] if some in whole]
        for n in range(len(words) - 1, 0, -1):  # "tile set", if tileset is what stands here
            if len(both := words[n - 1] + words[n]) > 5 and words[n - 1] not in STOP and words[n] not in STOP and self.spoken(both) > 2:
                words[n - 1:n + 1] = [both]
        for word in words:
            if word in STOP:
                continue
            if len(word) < 2 and not word.isdigit() or stem(word) in seen:
                continue
            seen.add(stem(word))
            if also := self.stands_for(word):
                if stem(word) not in also and (meant := self.speller.meant(word)) and meant not in STOP:  # placable: more likely a placeable than a place
                    also = {**also, **{other: much * SLIP for other, much in self.stands_for(meant).items() if much * SLIP > also.get(other, 0)}}
                out.append((word, self.weight(word, also), also))
            elif "_" in word:  # a name that nobody here knows: its parts may say what it is
                for part in word.split("_"):
                    if part and part not in STOP and stem(part) not in seen and (also := self.stands_for(part)):
                        seen.add(stem(part))
                        out.append((part, self.weight(part, also), also))
            elif two := next(((word[:n], word[n:]) for n in range(3, len(word) - 2) if self.spoken(word[:n]) > 3 and self.spoken(word[n:]) > 3 and not STOP & {word[:n], word[n:]} and self.beside(word[:n], word[n:])), None):
                for part in two:  # loadscreen
                    out.append((part, self.weight(part, also := self.stands_for(part)), also))
            elif (meant := self.speller.meant(word)) in STOP:
                small.add(stem(meant))
            elif meant:
                also = {other: much * SLIP for other, much in self.stands_for(meant).items()}
                out.append((meant, self.weight(meant, also) if also else LOST, also))
            elif not weak(word):  # a word that says little, and that nobody here knows, says nothing: awful
                out.append((word, LOST, {}))
        for some, here in several:
            if also := {one: SEVERAL for one in map(stem, here) if one in self.own or one in self.told}:
                out = [(word, weight * (LITTLE if word in some and not weak(word) else 1), others) for word, weight, others in out]  # whoever jumps out of the bushes means no jump
                out.append((here[0], 0.7 * max(map(self.rare, also)), also))
        return out, small

    def heard(self, question):
        """The words of a question as they are understood: "a tavren in the forrest" is about a tavern and a forest"""
        return " ".join(word for word, _, _ in self.meaning(question)[0])

    def weighs(self, number, question):
        """What all words of a question that is answered here weigh together"""
        if (number, question) not in self.heavy:
            strong, little, small, _ = self.batches[number].asked[question]
            self.heavy[number, question] = sum(self.rare(word) ** EVEN for word in strong) + sum((LITTLE * self.rare(word)) ** EVEN for word in little) + light(small)
        return self.heavy[number, question]

    def ranked(self, question, near=""):
        """[(how much of the question it answers, 0 to 1, Find, its score)], the 60 best. near: a name that makes a passage fit better, such as the tool that is stuck"""
        if self.last and self.last[0] == (question, near):
            return self.last[1]
        words, small = self.meaning(question)
        weights = [weight for _, weight, _ in words]
        evened, whole = [weight ** EVEN for weight in weights], sum(weights)
        full, little, builders, names = sum(evened), light(small), for_builders(question), NAME.findall(question)
        worth = [0, *KINDS.values(), 0.2]  # as kind_of counts them; the last is the guide to pitfalls
        worth[2] = 0.3 if TABLE.search(question) else worth[2]
        worth[3] = 0 if SCRIPT.search(question) else worth[3]
        built = [*KINDS].index(BUILT) + 1
        ways = [sorted((much * min(1, self.rare(other) * (LITTLE if weak(word) else 1) / weight), other) for other, much in also.items()) for word, weight, also in words]
        found, most = [], max(weights, default=0)
        for number, one in enumerate(self.batches if full else ()):
            if not builders and {*one.kinds} == {built}:
                continue
            cover, part, title, like, close, met = {}, {}, {}, {}, {}, set()
            for way, weight, even in zip(ways, weights, evened):
                tops, texts, asked = {}, {}, {}  # {passage: how well the word is met there}; the best comes last, so it stays
                for much, other in way:
                    if row := one.words.get(other):
                        tops.update(dict.fromkeys(row[2], much))
                        texts.update(dict.fromkeys(row[3], much))
                        asked.update(dict.fromkeys(row[4], much))
                for n, much in tops.items():
                    title[n] = title.get(n, 0) + even * much
                    if texts.get(n, 0) < much:
                        texts[n] = much
                for n, much in texts.items():
                    cover[n] = cover.get(n, 0) + weight * much
                    part[n] = part.get(n, 0) + even * much
                for n, much in asked.items():
                    close[n] = close.get(n, 0) + even * much
                if weight == most:
                    met.update(texts)
            for n, much in close.items():
                _, _, others, passages = one.asked[n]
                much += light(small.intersection(others))
                much /= full + little + UNASKED * max(0, self.weighs(number, n) - much)
                for passage in passages:
                    if like.get(passage, 0) < much:
                        like[passage] = much
            for n, much in part.items():
                if one.kinds[n] == built and not builders:  # who builds a module has no use for it
                    continue
                much /= full
                kind, alike = worth[one.kinds[n]], like.get(n, 0)
                if near and is_about(Find(*one.finds[n]), near):
                    kind += STUCK
                score = much * much * (1 + TITLE * title.get(n, 0) / full + kind + (NAMED if names and any(f'("{name}"' in one.finds[n][1] for name in names) else 0)) / one.long[n]
                if self.headed and title.get(n, 0) / full < self.headed:
                    continue
                found.append((score + (ASKED * alike ** 1.5 * (1 + kind) if alike else 0), -number, -n, max(cover[n] / whole, alike) - (UNMET if most >= LOST and n not in met else 0)))
        rows = [(part, Find(*self.batches[-number].finds[-n]), score) for score, number, n, part in heapq.nlargest(60, found)]
        rows = sorted(((part, find, score * self.closer(find, words)) for part, find, score in rows), key=lambda row: -row[2])
        self.last = (question, near), rows
        return rows

    def closer(self, find, words):
        """How much more a passage is worth because the words stand side by side in it, as in the question, and because its heading is about nothing else"""
        text, more = [stem(word) for word in split(f"{find.where} {find.text}")], 1
        if len(words) > 1:
            spots = [{n for n, word in enumerate(text) if word in also} for _, _, also in words]
            more += BESIDE * sum(any(n + far in after for n in spot for far in (1, 2, 3, -1, -2)) for spot, after in zip(spots, spots[1:])) / (len(words) - 1)
        head = {stem(word) for word in split(f"{find.where} {called(find)}") if word not in STOP and word not in ("guide", "about", "lesson", "function", "script", "note", "table", "2da")}
        if met := [word for word in head if any(word in also for _, _, also in words)]:
            more += WHOLE * sum(map(self.rare, met)) / sum(map(self.rare, head))
        return more

    def best(self, question, near=""):
        """[(how much of the question it answers, 0 to 1, Find)], best first"""
        return [(part, find) for part, find, _ in self.ranked(question, near)]

    def answers(self, question):
        """Those that are about the question, not only about a word of it, and come near to the best one. []: nothing here answers it"""
        rows = self.ranked(question)
        return [(part, find) for part, find, score in rows if score >= CLOSE * rows[0][2]] if any(part >= ENOUGH for part, *_ in rows[:3]) else []

    def guests_say(self, question):
        """What others wrote about it, as answers has it, and whether the question names one of them. The name says who is asked, so it doesn't count as a word that they would have to answer"""
        if not self.guests:
            return [], False
        names = {find[0].partition(", ")[0] for one in self.guests.batches for find in one.finds}
        rest = re.sub(rf"\b(?:{'|'.join(map(re.escape, names))})\b", " ", question, flags=re.I)
        return [row for row in self.guests.answers(rest) if row[0] >= ENOUGH], rest != question


def is_about(find, tool):
    """Whether a passage speaks of a tool: "place" alone is an ordinary word"""
    if find.where.startswith("about "):
        return find.where == f"about {tool}"
    return re.search(rf"(?<![\w`]){re.escape(tool)}\(|`{re.escape(tool)}\b", find.text) is not None


# ---- where it lies --------------------------------------------------------------------------------------------------
FORM = 1        # of the file. One of an older form is made anew, one of a newer form belongs to a newer program
PATIENCE = 0.3  # seconds to wait for a server that writes: to make a batch anew takes less than that
AGE = 30        # days after which a batch that nobody asked for goes
FICKLE = 3      # a source that was another one so often while this program ran isn't worth the disk
MADE = {}       # {key: Batch} of what this program has read or made


class Source(NamedTuple):
    """Where passages come from, and what they go by: as long as that is the same, so are they"""
    name: str              # "guide terrain"
    goes_by: tuple         # texts, bytes, numbers, the Paths of files, which count by what is in them, and the Code that makes the passages
    finds: object          # () -> [Find], only asked if they aren't there yet
    lines: tuple = ()      # of questions.txt that are about it
    private: bool = False  # words of the user: they stay out of the file, and none of them counts as known here, see lookup.goes_out
    guest: bool = False    # others wrote it, about more than what is done here, see Search.guests_say


def stamp(path):
    """The size and the time of a file: as long as both stay, this program doesn't read it again"""
    try:
        there = path.stat()
        return there.st_size, there.st_mtime_ns
    except OSError:
        return None


def digest(given):
    """The same for the same content. given: texts, bytes, numbers, and tuples of them"""
    sign = hashlib.blake2b(digest_size=16)

    def take(one):
        if isinstance(one, (tuple, list)):
            sign.update(b"(%d" % len(one))
            for part in one:
                take(part)
        else:
            data = one if isinstance(one, bytes) else str(one).encode("utf-8", "surrogatepass")
            sign.update(b"%d:" % len(data))
            sign.update(data)
    take(given)
    return sign.digest()


class Code:
    """Files of the program that make passages: other code may make others of the same guide"""
    def __init__(self, files):
        self.files = {path: stamp(path) for path in sorted(files)}

    @functools.cached_property
    def sure(self):
        """Whether what stands in them is still what this program was started with"""
        return self.sign is not None and all(stamp(path) == before for path, before in self.files.items())

    @functools.cached_property
    def sign(self):
        """What stands in them"""
        with contextlib.suppress(OSError):
            return digest([path.read_bytes() for path in self.files])


HERE = Code(Path(__file__).with_name(name) for name in ("catalog.py", "lookup.py", "plainwords.py", "shelf.py", "study.py"))


class Catalog:
    """All batches of the sources that are asked, in memory as long as they stay the same, and in one file for whoever comes next"""
    def __init__(self, path):
        self.path, self.turn = Path(path), threading.RLock()
        self.stamps, self.files, self.changes = {}, {}, {}  # {name of a source: (what it goes by, its key)}, {path: (its stamp, what is in it)}, {name: how often it was another one}
        self.last, self.now, self.unsaved, self.broken, self.day, self.more = None, None, {}, None, 0, set()  # more: the keys of what is kept besides the batches

    def key(self, source):
        """What a batch is found by, for all that has a part in it, and whether it may lie in the file"""
        goes_by = tuple((str(one), stamp(one)) if isinstance(one, Path) else one for one in source.goes_by), source.lines
        if (before := self.stamps.get(source.name)) and before[0] == goes_by:
            return before[1]
        inside = (self.inside(one) if isinstance(one, Path) else one.sign if isinstance(one, Code) else one for one in source.goes_by)
        key = digest((FORM, sys.version_info[:2], sys.byteorder, HERE.sign, source.name, *inside, source.lines))
        self.changes[source.name] = self.changes.get(source.name, -1) + 1
        self.stamps[source.name] = goes_by, key
        return key

    def inside(self, path):
        """What is in a file, as a digest"""
        if (now := stamp(path)) is None:
            return b""
        if self.files.get(path, (None,))[0] != now:
            try:
                self.files[path] = now, digest(path.read_bytes())
            except OSError:
                return b""
        return self.files[path][1]

    def search(self, sources, alike=()):
        """-> Search through all that these sources know now"""
        with self.turn:
            keys = [self.key(source) for source in sources]
            if self.last != (keys, [*map(id, alike)]):
                lost = {key: source for key, source in zip(keys, sources) if key not in MADE}
                MADE.update(self.read([key for key, source in lost.items() if not source.private]))
                for key, source in lost.items():
                    if key not in MADE:
                        MADE[key] = batch(source.finds(), source.lines)
                        if not source.private and self.changes[source.name] < FICKLE and self.key(source) == key and all(one.sure for one in (HERE, *source.goes_by) if isinstance(one, Code)):
                            self.unsaved[key] = MADE[key]  # but not what changed while it was read, and not what an older program makes of a newer guide
                mine = [(MADE[key], source) for key, source in zip(keys, sources) if not source.guest]
                self.now = Search(batches=[one for one, _ in mine], alike=alike, private=[n for n, (_, source) in enumerate(mine) if source.private],
                                  guests=[MADE[key] for key, source in zip(keys, sources) if source.guest and MADE[key].finds])
                if len(MADE) > 3 * len(keys) + 100:  # guides that are being written leave many behind
                    for key in [*MADE][:-2 * len(keys)]:
                        if key not in keys:
                            del MADE[key]
                self.last = keys, [*map(id, alike)]
            if self.unsaved or self.day != today():
                self.write([key for key, source in zip(keys, sources) if not source.private])
            return self.now

    def prepare(self, sources, alike=()):
        """Makes what the file hasn't yet, such as the guides of an update, so that no question has to wait for it. What lies there is not even read"""
        with self.turn:
            lost = {key for key in (self.key(source) for source in sources if not source.private) if key not in MADE}
            if lost - {key for key, in self.found("key", [*lost])}:
                self.search(sources, alike)

    @contextlib.contextmanager
    def opened(self, wait):
        base = sqlite3.connect(self.path, timeout=wait, isolation_level=None)
        try:
            yield base
        finally:
            base.close()

    def found(self, columns, keys):
        """-> [row] of the file. Nothing if there is none, if it is broken, of another form, or busy for too long"""
        if keys and self.path.is_file():
            try:
                with self.opened(PATIENCE) as base:
                    if base.execute("PRAGMA user_version").fetchone()[0] == FORM:
                        return base.execute(f"SELECT {columns} FROM batch WHERE key IN ({','.join('?' * len(keys))})", keys).fetchall()
            except sqlite3.Error as err:
                self.broken = stamp(self.path) if is_broken(err) else None
        return []

    def rows(self, keys):
        """-> {key: its bytes} of what lies in the file and is whole"""
        return {key: data for key, sign, data in self.found("key, sign, data", keys) if sign == zlib.crc32(data, zlib.crc32(key))}

    def read(self, keys):
        """-> {key: Batch}. One that is whole and yet no batch is made anew, like one that isn't there"""
        out = {}
        for key, data in self.rows(keys).items():
            with contextlib.suppress(EOFError, ValueError, TypeError):
                out[key] = Batch(*marshal.loads(data))
        return out

    def kept(self, name, goes_by, make):
        """Something large that isn't searched by meaning, such as all scripts of the game in one text: bytes, from the file if they lie there"""
        key = digest((FORM, name, goes_by))
        with self.turn:
            if key in self.unsaved:
                return self.unsaved[key]
            if not (data := self.rows([key]).get(key)):
                data = self.unsaved[key] = make()
            if self.unsaved or key not in self.more:
                self.more.add(key)
                self.write()
            return data

    def write(self, keys=()):
        """Puts what was made into the file, all of it or nothing. keys: of the batches that are in use. Nobody waits: who finds the file busy leaves it for the next question"""
        day = today() if keys else self.day
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if self.broken and self.broken == stamp(self.path):  # else another server has made it anew already
                for path in (self.path, self.path.with_name(self.path.name + "-journal")):
                    path.unlink(missing_ok=True)
            self.broken = None
            with self.opened(0) as base:
                base.execute("PRAGMA synchronous=OFF")  # it can always be made again, so nobody has to wait for the disk
                base.execute("PRAGMA cache_size=-100000")  # all of it at the end and at once: so the others can read until then
                base.execute("BEGIN IMMEDIATE")
                if (form := base.execute("PRAGMA user_version").fetchone()[0]) > FORM:
                    self.unsaved, self.day = {}, day
                    return
                if form < FORM:
                    base.execute("DROP TABLE IF EXISTS batch")
                    base.execute("CREATE TABLE batch (key BLOB PRIMARY KEY, sign INTEGER, used INTEGER, data BLOB)")
                    base.execute(f"PRAGMA user_version={FORM}")
                for key, one in self.unsaved.items():
                    data = one if isinstance(one, bytes) else marshal.dumps(tuple(one))
                    base.execute("INSERT OR REPLACE INTO batch VALUES (?, ?, ?, ?)", (key, zlib.crc32(data, zlib.crc32(key)), today(), data))
                keys = [*keys, *self.more]
                base.execute(f"UPDATE batch SET used = ? WHERE key IN ({','.join('?' * len(keys))}) AND used < ?", (today(), *keys, today()))
                base.execute("DELETE FROM batch WHERE used < ?", (today() - AGE,))
                base.execute("COMMIT")
            self.unsaved, self.day = {}, day
        except sqlite3.Error as err:
            self.broken = stamp(self.path) if is_broken(err) else None
        except (OSError, RuntimeError):  # RuntimeError: a trial run that may not write there, see allowed.py
            self.unsaved, self.day = {}, day


def is_broken(err):
    return getattr(err, "sqlite_errorcode", 0) & 255 in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB)


def today():
    return int(time.time() // 86400)
