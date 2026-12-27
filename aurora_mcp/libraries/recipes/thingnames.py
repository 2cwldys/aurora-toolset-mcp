"""What people call the things of the game's tables: "the long sword", "swords", "fighters", "goblins", "fire traps" -> their rows. The names stand in the tables, also in those of the user's haks, and what else
is said for them in recipebook/names.txt. Longsword, long sword and long swords are one; a word with a slip in it is found if nothing else comes near"""
import difflib
import functools
import re
from pathlib import Path
from typing import NamedTuple

import naming
import palette
from owntables import read

NAMES = Path(__file__).with_name("recipebook") / "names.txt"
NOTHING = re.compile(r"(?i)\*+|deleted.*|padding|reserved|user|unused|bad ?strref|xp2spec.*|invalid|(?:bd|os)_.*")
LETTER = re.compile(r"\s+(?:[A-Z]|[1-9]|Male|Female)$")  # "Ogre, Mage A" and "Ogre, Mage B" are two looks of one
STEP = re.compile(r"\s*\(.*|\s+(?:[IVX]+|\+?\d+\S*)$")  # "Weapon Focus (club)", "Uncanny Dodge 2", "Summon Creature IV"
LONGEST = 7  # words of one name
LOOKS = frozenset("black white gray grey red green blue gold golden silver brown bronze copper brass old young small large big huge tiny male female dark light fat thin tall short".split())  # alone they name no creature: "with gold runes"


class Thing(NamedTuple):
    kind: str
    rows: tuple    # numbers of rows; of a kind without a table what stands for it, such as ("Str",)
    title: str     # "Longsword", or for several what they were called
    start: int = 0
    end: int = 0
    words: str = ""
    guess: bool = False  # written another way, and this comes near


class Kind(NamedTuple):
    name: str
    table: str
    label: str
    names: tuple
    loose: bool    # some words of a name are enough
    said: tuple    # (("sword", "blade"), "longsword, where NumDice is something")


@functools.lru_cache(20000)
def key(words):
    """What is compared: "Long Swords", "long-sword" and "longsword" are the same"""
    return "".join(tokens(words))


@functools.lru_cache(20000)
def tokens(words):
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", words) if not words.isupper() else words
    return tuple(naming.singular(word) for word in re.findall(r"[a-z0-9]+", re.sub(r"['’`]", "", words.lower())))


@functools.lru_cache(4)
def kinds(stamp=0):
    """{name: Kind} of names.txt"""
    out, here = {}, None
    for line in NAMES.read_text("utf-8").splitlines():
        line = line.split("#")[0].strip()
        if head := re.fullmatch(r"\[(\w+)(?::(.*))?\]", line):
            table, label, names, loose = ([part.strip() for part in (head[2] or "").split("|")] + [""] * 4)[:4]
            here = out[head[1]] = Kind(head[1], table, label, tuple(filter(None, map(str.strip, names.split(",")))), bool(loose), ())
        elif "=" in line and here:
            said, means = line.split("=", 1)
            here = out[here.name] = here._replace(said=(*here.said, (tuple(one.strip() for one in said.split(",")), means.strip())))
    return out


def text_of(cell):
    return " ".join(palette.text_of(int(cell)).split()) if cell and cell.isdigit() and int(cell) else ""


def plain(label):
    """Goblin_Chief_A -> Goblin Chief A"""
    return re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", str(label or "")).replace("_", " ").strip()


def where(table, words):
    """The rows of "NumDice is something and WeaponWield is not 9" """
    tests = []
    for part in re.split(r"\s+and\s+", words):
        hit = re.fullmatch(r"([^\s=]+)\s+is\s+(not\s+)?(.+)", part.strip())
        if not hit:
            raise ValueError(f"{part!r} is no condition: COLUMN is VALUE, or COLUMN is not VALUE")
        try:
            tests.append((table.column(hit[1]), bool(hit[2]), hit[3].strip()))
        except ValueError:  # an older table, or a small one: nothing has that value
            tests.append((None, bool(hit[2]), hit[3].strip()))

    def fits(row, at, other, value):
        cell = row[at] if at is not None else None
        same = cell is not None if value == "something" else cell is None if value == "****" else (cell or "").lower() == value.lower()
        return same != other
    return tuple(n for n, row in enumerate(table.rows) if all(fits(row, *test) for test in tests))


class Words:
    """The names of one kind in one table"""
    def __init__(self, kind, table):
        self.kind, self.table, self.titles, self.keys, self.heads, self.parts = kind, table, {}, {}, {}, {}
        label = table.column(kind.label) if kind.label and kind.label.lower() in map(str.lower, table.columns) else None
        columns = [table.column(name) for name in kind.names if name.lower() in map(str.lower, table.columns)]
        for n, row in enumerate(table.rows) if label is not None else ():
            mark = row[label]
            if not mark or NOTHING.fullmatch(mark):
                continue
            said = [name for at in columns if (name := text_of(row[at])) and not NOTHING.fullmatch(name)]
            self.titles[n] = said[0] if said else plain(mark)
            for name in {*said, *(STEP.sub("", one) for one in said), *(one.split(": ", 1)[1] for one in said if ": " in one), mark, plain(mark)}:  # "Epic Spell: Epic Warding"
                self.keys.setdefault(key(name), set()).add(n)
            if kind.loose:
                whole = LETTER.sub("", self.titles[n])
                self.heads.setdefault(key(LETTER.sub("", re.split(r"\s*[,.]", whole)[0])), set()).add(n)
                self.parts[n] = {*tokens(whole)}
        for said, means in kind.said if kind.table else ():
            rows = self.meant(means)
            if means == "-":  # what is called so is something else for people
                for one in said:
                    self.keys.pop(key(one), None)
            if len(rows) == 1 and not kind.names:  # a table without names for people: the first one here is the name
                self.titles[rows[0]] = said[0]
            for one in said if rows else ():
                if kind.loose or self.keys.get(key(one), set()) <= {*rows}:  # a table with a thing of that very name means that one
                    self.keys[key(one)] = {*rows}
        if not kind.label:
            self.titles = {n: next((said[0].title() if said[0] == said[0].lower() else said[0] for said, means in kind.said if re.fullmatch(rf"\s*{n}\s*", means)), f"row {n}") for n in range(len(table.rows))}

    def meant(self, means):
        if means.startswith("where "):
            return tuple(n for n in where(self.table, means[6:]) if n in self.titles or not self.kind.label)
        out = []
        for part in filter(None, map(str.strip, means.split(","))):
            out += [int(part)] * (int(part) < len(self.table.rows)) if part.isdigit() else sorted(self.keys.get(key(part), ()))
        return tuple(dict.fromkeys(out))

    def exact(self, words):
        """The rows that are called so, all of these words together"""
        if hit := (self.heads.get(key(words)) if self.kind.loose else None) or self.keys.get(key(words)):
            return tuple(sorted(hit))
        wanted = {*tokens(words)} if self.kind.loose and words.lower() not in LOOKS else ()
        return tuple(n for n, parts in self.parts.items() if wanted <= parts) if wanted else ()

    def near(self, words, cutoff=0.84):
        """(rows, how much it is like that) of a name that looks nearly like these words"""
        wanted = key(words)
        if len(wanted) < 4:
            return (), 0
        cutoff = max(cutoff, 0.88 if len(wanted) < 6 else 0)
        names = {*self.keys, *self.heads}
        hit = difflib.get_close_matches(wanted, [name for name in names if abs(len(name) - len(wanted)) < 4], 1, cutoff)
        return (tuple(sorted(self.keys.get(hit[0]) or self.heads[hit[0]])), difflib.SequenceMatcher(None, wanted, hit[0]).ratio()) if hit else ((), 0)

    def title(self, n):
        return self.titles.get(n) or f"row {n}"


@functools.lru_cache(64)
def _words(kind, data, texts):
    return Words(kind, read(data))


class Names:
    """Finds things in sentences. data(table) -> the bytes of a table as it counts now. texts: what tells one set of own texts from another"""
    def __init__(self, data, texts=""):
        self.data, self.texts, self.kinds = data, texts, kinds()

    def words(self, kind):
        try:
            return _words(self.kinds[kind], self.data(self.kinds[kind].table), self.texts)
        except (ValueError, KeyError):  # this game has no such table
            return None

    def title(self, kind, n):
        words = self.words(kind) if self.kinds[kind].table else None
        return words.title(n) if words else str(n)

    def find(self, kind, text, guess=False):
        """[Thing] of a kind in a sentence, the longest names first come: no two of them share a word. guess: also names with a slip"""
        kind = self.kinds[kind]
        words = self.words(kind.name) if kind.table else None
        spots = [(hit.start(), hit.end()) for hit in re.finditer(r"[a-z0-9]+(?:['’][a-z]+)?", text.lower())]
        out, taken = [], set()
        for many in range(min(LONGEST, len(spots)), 0, -1):
            for at in range(len(spots) - many + 1):
                if taken & {*range(at, at + many)}:
                    continue
                start, end = spots[at][0], spots[at + many - 1][1]
                said = text[start:end]
                if re.search(r"[,;:!?]|\.\s", said) or kind.table and many > 1 and LITTLE.fullmatch(said.split()[0]):
                    continue
                if kind.table:
                    rows = words.exact(said) if words and not (many == 1 and LITTLE.fullmatch(said)) else ()
                else:
                    rows = next((tuple(map(str.strip, means.split(","))) for names, means in kind.said if key(said) in map(key, names)), ())
                if rows:
                    taken |= {*range(at, at + many)}
                    out.append(Thing(kind.name, rows, self.called(words, rows, said), start, end, said))
        if guess and words and not out:
            best = ((), 0, 0, 0)
            for many in range(min(4, len(spots)), 0, -1):
                for at in range(len(spots) - many + 1):
                    said = text[spots[at][0]:spots[at + many - 1][1]]
                    if any(LITTLE.fullmatch(word) for word in (said.split()[0], said.split()[-1])):
                        continue
                    rows, like = words.near(said)
                    if like > best[1]:
                        best = rows, like, spots[at][0], spots[at + many - 1][1]
            if best[0]:
                out.append(Thing(kind.name, best[0], " and ".join(dict.fromkeys(words.title(n) for n in best[0][:3])) + " ..." * (len(best[0]) > 3), best[2], best[3], text[best[2]:best[3]], True))
        return sorted(out, key=lambda one: one.start)

    def called(self, words, rows, said):
        if words is None:
            return said
        names = list(dict.fromkeys(LETTER.sub("", words.title(n)) if words.kind.loose else words.title(n) for n in rows))
        if len(names) == 1:
            return names[0]
        bases = {STEP.sub("", name) for name in names}
        return bases.pop() if len(bases) == 1 else said


LITTLE = re.compile(r"(?:a|an|the|of|to|and|or|in|on|at|for|with|by|from|is|are|be|it|its|as|that|this|all|every|each|any|no|not|make|made|let|get|gets|give|gives|have|has|can|do|does|my|our|your|their|one|two|more|less|"
                    r"only|just|please|should|shall|will|would|may|must|i|we|you|they|them|if|so|than|then|now|new|own|set|change|up|down|out|off|over|under|about|into|per|low|high|very|too|also|but)", re.I)
