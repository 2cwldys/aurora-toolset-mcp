"""Reads what the script editor's compiler said, and explains it.

The editor draws its compiler output itself and never gives the text to other programs, so it is looked up in the memory of
the running toolset. Nothing there is changed.
"""
import ctypes
import re
import time
from ctypes import wintypes
from pathlib import Path

from shelf import Hook
from shield import Memory, kernel32

HINTS = Hook("compiler.HINTS")  # what libraries say about an error: hint(code, number, message) -> [lines]
NAMES = Hook("compiler.NAMES", tools=False)  # what a script can call, for whoever writes one in a window: names(haks) -> [[name, how it is called, what it does]]
CASTS = Hook("compiler.CASTS", tools=False)  # who can cast a spell without the game, a pair: (spells(find) -> [Spell], cast(row of spells.2da, files, find, {question: answer}, "area/kind/number" of whom it is cast at) -> as in TRIES, with "spell": its name)
PLAYS = Hook("compiler.PLAYS", tools=False)  # who can play a whole module without the game, deed by deed: a pair, plays({name: bytes} of the module, find(name) -> bytes or None, given) -> what the page has to show then, see playthrough.played, and told(files, find, words, way) -> the same in words for an agent, see playsteps.told. The last one counts
TALKS = Hook("compiler.TALKS", tools=False)  # who can play a conversation without the game, a pair: (played(name, files, find, {question: answer}, [the answers of the player so far]) -> where it stands then, tour(name, files, find) -> what it does, in a few words)
TRIES = Hook("compiler.TRIES", tools=False)  # who can play a compiled script without the game: tries(script, {name: bytes} of the module, find(name) -> bytes or None, {question: answer}) -> see enacting.played. The last one counts
AFTER = Hook("compiler.AFTER")  # and about a script that the agent changed, once it was compiled: after(script, good, code, before, errors, data) -> [lines]
READS = Hook("compiler.READS")  # what stands in a script that compiles and yet does something else than whoever wrote it means: reads(code, before) -> [lines]. before: what stood there already, "" if all of it counts
SUMMARY = re.compile(rb"\d[\d/.\- ]{5,12} (\d{1,2}):(\d\d):(\d\d)(?: ([AP])M)?: ([ -~]{3,200})")
DETAIL = re.compile(rb"[A-Za-z0-9_]{1,16}\.nss(?:\(\d+\))?: [ -~]{3,300}")
GUIDE = Path(__file__).with_name("guides") / "nwscript.md"


class Region(ctypes.Structure):
    _fields_ = [("base", ctypes.c_uint64), ("whole", ctypes.c_uint64), ("first", wintypes.DWORD), ("part", wintypes.WORD),
                ("size", ctypes.c_uint64), ("state", wintypes.DWORD), ("protect", wintypes.DWORD), ("kind", wintypes.DWORD)]


kernel32.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]


def regions(memory):
    """[(address, bytes)] of the toolset's own data"""
    at, found = 0, Region()
    while at < 0xFFFFFFFF and kernel32.VirtualQueryEx(memory.handle, at, ctypes.byref(found), ctypes.sizeof(found)):
        if found.state == 0x1000 and found.kind == 0x20000 and found.protect == 4 and found.size < 1 << 27:
            try:
                yield found.base, memory.read(found.base, found.size)
            except RuntimeError:
                pass  # given back to Windows just now
        at = found.base + found.size


def age(match):
    """Seconds since the time written in a summary line."""
    hour, minute, second, half = int(match[1]), int(match[2]), int(match[3]), match[4]
    if half:
        hour = hour % 12 + (12 if half == b"P" else 0)
    now = time.localtime()
    return ((now.tm_hour - hour) * 3600 + (now.tm_min - minute) * 60 + now.tm_sec - second) % 86400


def places(block, words):
    """Where they stand. Looking for a few letters takes a hundredth of the time that looking for a whole line takes, and there are hundreds of megabytes"""
    at = block.find(words)
    while at >= 0:
        yield at
        at = block.find(words, at + 1)


def pick(data, script, within, before=()):
    """-> (summary, [error lines], everything found) of the newest compile of that script in the last `within` seconds, or
    None. before: everything found after the compile before this one, because old lines stay in memory for a while."""
    summaries, details, name = [], {}, f"'{script}'".encode().lower()
    for base, block in data:
        for at in places(block, name):
            for hit in SUMMARY.finditer(block, max(0, at - 230), at + 230):
                if hit.start(5) <= at < hit.end(5) and age(hit) <= within:
                    summaries.append((age(hit), hit[5].decode("latin1").strip()))
        for at in places(block, b".nss"):
            start = at
            while start > max(0, at - 16) and (block[start - 1:start].isalnum() or block[start - 1:start] == b"_"):
                start -= 1
            if hit := DETAIL.match(block, start):
                details[base + start] = hit.group().decode("latin1").strip()
    if not summaries:
        return None
    found = set(details.items())
    said = {text for _, text in found - set(before)} or {text for _, text in found}
    # a copy that was partly overwritten is the beginning or the end of the whole line
    said = sorted(a for a in said if not any(a != b and (b.startswith(a) or b.endswith(a)) for b in said))
    return min(summaries)[1], said, found


def result(pid, script, within=15, before=()):
    memory = Memory(pid)
    try:
        return pick(regions(memory), script, within, before)
    finally:
        memory.close()


def causes():
    """{message: real cause} from the table in the nwscript guide"""
    table = GUIDE.read_text("utf-8").split("## Compiler errors")[1]
    rows = re.findall(r"^\| ([A-Z][^|]+) \| ([^|]+) \|$", table, re.M)
    return {re.sub(r" \(.*", "", name).strip(): cause.strip() for name, cause in rows}


def explain(line, script="", code=""):
    """An error with its likely cause and the code around it."""
    out, known = [line], causes()
    for name in sorted(known, key=len, reverse=True):
        if name in line.upper():
            out.append(f"  Likely cause: {known[name]}")
            break
    place = re.match(r"(\w+)\.nss\((\d+)\)", line)
    if place and place[1].lower() == script.lower() and code:
        lines, number = code.splitlines(), int(place[2])
        out += [f"  {'>' if n == number else ' '} {n}: {lines[n - 1]}" for n in range(max(1, number - 2), number + 2)
                if n <= len(lines)]
        out += [said for hint in HINTS for said in hint(code, number, line)]  # an unknown name in a declaration is told as something else
    elif place and place[1].lower() != script.lower():
        out.append(f"  The mistake is in the included file {place[1]}, not in {script}.")
    return "\n".join(out)
