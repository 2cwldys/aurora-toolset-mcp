"""The voices that somebody can get, to be heard before they get one: the rows of soundset.2da, found by what the toolset calls them, such as "Dwarf, Male, Guard, Gruff\""""
import re

import gamesounds
import hakbox
import wavebox
from palette import text_of
from shelf import bench

MOST = 12
CALLED = r"(?:voices?|sound ?sets?)"
ASKS = re.compile(rf"\s*(?:(?:what|which|a|the|some)\s+)?{CALLED}\s*(?:$|:|(?:of|for|like|are there)\b)|.*\b{CALLED}\s*$", re.I)  # "voices of a gruff dwarf", "a gruff voice"; "voices in a crowd" is a sound
LITTLE = set("a an the and or of for like with some somebody someone who is are there what which voice voices sound sounds set sets soundset soundsets".split())
SAME = {"woman": "female", "women": "female", "girl": "female", "lady": "female", "man": "male", "men": "male", "boy": "male", "dwarven": "dwarf", "elven": "elf", "orc": "half-orc", "kid": "child"}


def named(haks=()):
    """{its row: what it is called} of all voices"""
    table = hakbox.read_table("soundset", haks)[0]
    cell = lambda row, name: str(row[table.column(name)] or "")
    return {n: (text_of(int(cell(row, "STRREF"))) or cell(row, "LABEL"), cell(row, "RESREF").lower()) for n, row in enumerate(table.rows) if cell(row, "STRREF").isdigit()}


def fits(words, name):
    """How many of the words it is called by. "Male" isn't in "Female\""""
    parts = [part for part in re.split(r"[^\w-]+", name.lower()) if part]
    return sum(any(part in (word, word + "er", word + "r") or len(word) > 3 and part.startswith(word[:5]) for part in parts) for word in words)


def wanted(text):
    """The words of a wish that say who speaks, and how"""
    return [SAME.get(word, word) for word in dict.fromkeys(re.findall(r"[\w-]+", re.sub(r"'s\b", "", text.lower()))) if word not in LITTLE]


def meant(text, where=""):
    """Whether whole voices are looked for: said so, or "a gruff voice" with one that is called so"""
    if where or not ASKS.match(text):
        return where == "voices"
    words = wanted(text)
    return not words or any(fits(words, name) for name, _ in named(tuple(bench.module_haks())).values())


def find(text, haks=()):
    """-> (rows as soundbook.find has them, each with "says": what kind of sound, and which files), [what to say]"""
    haks = haks or tuple(bench.module_haks())
    words, there, rows, said = wanted(text), named(haks), [], []
    marks = {n: fits(words, name) for n, (name, _) in there.items()}
    best = max(marks.values(), default=0)
    if words and not best:
        return [], [f"No voice is called so. Some that are there: {'; '.join(sorted({name for name, _ in there.values()})[:16])}."]
    some = sorted((n for n in marks if marks[n] == best), key=lambda n: -fits(words, there[n][0].split(",")[0])) if words else [*there]  # who it is counts before how they are
    for n in some:
        name, code = there[n]
        entries = gamesounds.set_of(code, haks)
        says = {kind: files for kind, numbers in gamesounds.KINDS.items() if (files := [*dict.fromkeys(entries[one][0] for one in numbers if entries.get(one, ("",))[0])])}
        first = next((data for kind in ("hello", "select", "battlecry", *says) for file in says.get(kind, ()) if (data := gamesounds.data_of(file, haks))), None)
        if first is None:
            continue
        try:
            sound = wavebox.read(first)
        except ValueError:
            continue
        twice = sum(other == name for other, _ in there.values()) > 1
        rows.append({"take": str(n) if twice else name, "name": name, "from": f"voice {n}", "data": first, "wave": wavebox.shape(sound), "like": ", ".join(says), "says": says, "near": best < len(words)})
        if len(rows) == MOST:
            break
    if len(some) > len(rows) == MOST:
        said.append(f"{len(some)} voices fit, these are {MOST} of them. One word more, such as guard, noble or older, finds the others.")
    return rows, said
