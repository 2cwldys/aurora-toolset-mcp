"""Calls that were refused or did nothing, and what worked instead: the second half of the logbook in agent_data/pitfalls.json, beside the faults of the toolset (pitfalls.py). Whoever calls the
tools, Claude or a local model, hears the way around in the answer when the same goes wrong again, and guide("pitfalls") begins with what went wrong most often.

Nothing of the user's is written down: a word of a message stays only if it stands in the texts of our own source and not in the call, and of the call that worked only the names of its arguments are kept.
An entry belongs to the function that refused. When that function changes, its cause may be gone, so the entry goes."""
import ast
import functools
import itertools
import json
import re
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASKED = "look_up"
SIGN = "calls"  # the entry of the logbook that holds them. It looks like one of a fault, for a server from before knows no others
MOST, DAYS, SURE, LONG = 120, 90, 3, 160  # entries kept, days until one that didn't come back goes, how often a name was mixed up until the server takes the right one itself, characters
VAIN = re.compile(r"\s*(?:Nothing (?:was|is|were)\b|FAILED\b|NOT (?:DONE|MADE|COMPILED)\b)")
COMPILER = re.compile(r"(?m)^\w+\.nss\(\d+\): ERROR: ([A-Z][A-Z ]*[A-Z])")


def compiler_said(text):
    """The message of the compiler in an answer about a script that didn't compile, or "" """
    found = COMPILER.search(text) if text.lstrip().startswith("NOT COMPILED") else None
    return found[1] if found else ""
NO_SLIPS = "NotAllowed", "OnlyATrial", "Halted", "PanicStop"  # the user's no, or their stop
WORD = re.compile(r"[^\W\d_][\w'’-]*|#")


@functools.lru_cache(400)
def source(file, _):
    """-> ({name of a function: its checksum}, {name of a function: the words of its texts}, the words of all texts in the file)"""
    text = Path(file).read_text("utf-8")
    data, sums, said = text.encode(), {}, {}
    begins = [0, *itertools.accumulate(len(line) + 1 for line in data.split(b"\n"))]  # of its lines. ast.get_source_segment looks for them anew for each function, a second for our largest file
    words = lambda tree: {word.lower() for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) for word in WORD.findall(node.value)}

    def walk(node, inside):
        for one in ast.iter_child_nodes(node):
            name = f"{inside}{one.name}" if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else ""
            if name and not isinstance(one, ast.ClassDef):
                sums[name], said[name] = zlib.crc32(data[begins[one.lineno - 1] + one.col_offset:begins[one.end_lineno - 1] + one.end_col_offset]), words(one)
            walk(one, f"{name}." if name else inside)
    tree = ast.parse(text)
    walk(tree, "")
    return sums, said, words(tree)


def read(file):
    try:
        path = HERE / file
        return source(str(path), path.stat().st_mtime_ns)
    except (OSError, SyntaxError, ValueError):
        return {}, {}, set()


def places(err):
    """[(file, function)] of our own source that the error went through, where it was raised at the end"""
    out, trace = [], getattr(err, "__traceback__", None)
    while trace:
        code = trace.tb_frame.f_code
        if (path := Path(code.co_filename)).is_relative_to(HERE):
            out.append((path.relative_to(HERE).as_posix(), code.co_qualname.replace("<locals>.", "")))
        trace = trace.tb_next
    return [one for one in out if one[1] in read(one[0])[0]]


def words_in(value):
    if isinstance(value, dict):
        return {word for one in value.values() for word in words_in(one)}
    if isinstance(value, (list, tuple, set)):
        return {word for one in value for word in words_in(one)}
    return {word.lower() for word in WORD.findall(value)} if isinstance(value, str) else set()


def plain(text, given, where):
    """What went wrong, without the names, the numbers and the words of this one time"""
    text = re.sub(r"^(?:\w+(?:Error|Exception|Problem): )", "", str(text).strip().split("\n")[0])[:600]
    text = re.sub(r"\d+(?:[.,]\d+)*", "#", re.sub(r"(?<!\w)'[^'\n]*'(?!\w)|\"[^\"\n]*\"|“[^”\n]*”", "*", text))
    own = set().union(*(read(file)[1].get(function, set()) for file, function in where)) if where else set()
    known = own | (set().union(*(read(file)[2] for file, _ in where)) - words_in(given) if where else set())
    text = WORD.sub(lambda hit: hit[0] if hit[0] == "#" or hit[0].lower() in known else "*", text)
    return re.sub(r"\*(?:[\s,;:/&-]*\*)+", "*", text)[:LONG].strip()


def paths(value, before=""):
    """{"things.next_to": [its values]} of a call: the names of all arguments, however deep"""
    out = {}
    for one in value if isinstance(value, (list, tuple)) else [value]:
        if isinstance(one, dict):
            for key, inner in one.items():
                name = f"{before}{key}"
                out.setdefault(name, []).append(inner)
                for deeper, some in paths(inner, f"{name}.").items():
                    out.setdefault(deeper, []).extend(some)
    return out


def swapped(before, after):
    """("steps.value", "steps.what") if the only thing that changed is what an argument is called"""
    old, new = paths(before), paths(after)
    gone, come = [one for one in old if one not in new], [one for one in new if one not in old]
    if len(gone) == len(come) == 1 and gone[0].rpartition(".")[0] == come[0].rpartition(".")[0] and old[gone[0]] == new[come[0]]:
        return gone[0], come[0]
    return None


def helped(before, after, between):
    """What was different in the call that worked, in the names of arguments only"""
    if hit := swapped(before, after):
        return f"{hit[1]} instead of {hit[0]}"
    old, new = paths(before), paths(after)
    said = [f"with {', '.join(come)}" if (come := [one for one in new if one not in old][:4]) else "", f"without {', '.join(gone)}" if (gone := [one for one in old if one not in new][:4]) else ""]
    if any(said):
        return ", ".join(filter(None, said))
    if other := [one for one in new if new[one] != old[one] and not any(deeper.startswith(f"{one}.") for deeper in new)]:
        return f"another value for {', '.join(other[:4])}"
    did = [one for one in between if one != ASKED]  # to read about it changes nothing yet
    return f"{did[-1]} first, then the same call again" if did else ""


class Deaf:
    """For what people do by hand in a window: it calls every setting by its right name, and what they change next is another wish and not what they had meant before. So nothing is learned from it or put right in it"""
    meant = staticmethod(lambda tool, given: (given, ""))
    failed = went = staticmethod(lambda *_: "")


class Slips:
    def __init__(self, path, known=lambda tool, text: "", freed=lambda: None):
        """known(tool, what it said) -> what stands about that somewhere here, for who is stuck. freed(): something that was refused works now, after look_up"""
        self.known, self.freed = known, freed
        self.path, self.open, self.told = Path(path), {}, set()  # open: {tool: (entry, what it was given, [tools that worked since])}, told: what this talk has heard already
        self.rows = [row for row in self.stored().get(SIGN, {}).get("calls", []) if self.counts(row)]

    def stored(self):
        try:
            seen = json.loads(self.path.read_text("utf-8"))
            return seen if isinstance(seen, dict) else {}
        except (OSError, ValueError):
            return {}

    @staticmethod
    def counts(row):
        """Whether an entry is whole, not too old, and about a function that is still the same"""
        try:
            return time.time() - row["last"] < DAYS * 86400 and read(row["file"])[0].get(row["function"]) == row["version"] and {"tool", "what", "times", "helped", "swaps"} <= {*row}
        except (KeyError, TypeError):
            return False

    def failed(self, tool, given, err, text=""):
        """A call was refused or did nothing -> a line with what helped before, or ''. text: what it answered, if it was no error"""
        if type(err).__name__ in NO_SLIPS:
            return ""
        where = places(err)
        file, function = where[-1] if where else ("aurora_mcp.py", tool)
        version = read(file)[0].get(function)
        if version is None:
            return ""
        what = f"NOT COMPILED {said}" if (said := compiler_said(text)) else plain(text or err, given, where or [(file, function)])  # the first line of each such answer is alike
        row = next((one for one in self.rows if (one["tool"], one["what"], one["function"]) == (tool, what, function)), None)
        if not row:
            self.rows.append(row := {"tool": tool, "what": what, "file": file, "function": function, "version": version, "times": 0, "helped": {}, "swaps": {}, "last": 0})
        stuck = (before := self.open.get(tool)) and (before[0] is row or before[1] == given)  # the same refusal twice, or the same call again
        row["times"], row["last"] = row["times"] + 1, time.time()
        self.open[tool] = row, given, []
        self.write()
        way = self.way(row)
        if way and (tool, what) not in self.told:
            self.told.add((tool, what))
            return f"\n(This went wrong {row['times'] - 1} time{'s' * (row['times'] != 2)} before on this computer. What helped then: {way}.)"
        if stuck and (tool, what, "known") not in self.told and (said := self.known(tool, str(text or err))):
            self.told.add((tool, what, "known"))
            return f"\n{said}"
        return ""

    def went(self, tool, given, answer=""):
        """A call went through. What it answers may still say that nothing came of it -> the same line, or ''"""
        text = answer if isinstance(answer, str) else next((one for one in answer if isinstance(one, str)), "") if isinstance(answer, list) else ""
        if VAIN.match(text):
            return self.failed(tool, given, None, text)
        failed = self.open.pop(tool, None)
        for *_, since in self.open.values():
            since.append(tool)
        if failed and ASKED in failed[2]:
            self.freed()
        if failed and (way := helped(failed[1], given, failed[2])):
            row = failed[0]
            row["helped"][way] = row["helped"].get(way, 0) + 1
            if hit := swapped(failed[1], given):
                row["swaps"][">".join(hit)] = row["swaps"].get(">".join(hit), 0) + 1
            self.write()
        return ""

    @staticmethod
    def way(row):
        return max(row["helped"], key=row["helped"].get, default="")

    def meant(self, tool, given):
        """Before a call: an argument inside of a list that was always meant to be another one gets its right name -> (what to call it with, what to say about that)"""
        said = []
        for row in self.rows:
            if row["tool"] != tool or len(row["helped"]) != 1 or len(row["swaps"]) != 1:  # another way helped, too: then it isn't certain
                continue
            (names, times), = row["swaps"].items()
            old, new = names.split(">")
            there = paths(given)
            if times >= SURE and "." in old and old in there and new not in there:
                given = renamed(given, old.split("."), new.rpartition(".")[2])
                said.append(f"\n({old} was taken as {new}, for that is what it was each time before.)")
        return given, "".join(said)

    def lines(self, tools=None, most=5, room=10 ** 6):
        """What went wrong most often, a line each. tools: only of these"""
        some = sorted((row for row in self.rows if (row["times"] > 1 or tools is None) and (tools is None or row["tool"] in tools and row["helped"])), key=lambda row: (-row["times"], -row["last"]))
        out = []
        for _, line in self.told_of(some[:most]):
            if sum(map(len, out)) + len(line) > room:
                break
            out.append(line)
        return out

    def told_of(self, rows=None):
        """[(entry, a line about it)]"""
        return [(row, f"- {row['tool']}: {row['what'].rstrip('.')}. {row['times']} time{'s' * (row['times'] != 1)}." + (f" What helped: {way}." if (way := self.way(row)) else ""))
                for row in (self.rows if rows is None else rows)]

    def write(self):
        """Only its own entry: the faults of the toolset beside it belong to pitfalls.Logbook"""
        self.rows = sorted(self.rows, key=lambda row: (row["times"] > 1, row["last"]))[-MOST:]
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            entry = {"words": "Calls that were refused, see slips.py", "type": "full", "where": "", "times": 0, "first": "", "last": "", "doing": {}, "helped": {}, "calls": self.rows}
            self.path.write_text(json.dumps({**self.stored(), SIGN: entry}, indent=1, ensure_ascii=False), "utf-8")
        except (OSError, RuntimeError):  # RuntimeError: a trial run that may not write there, see allowed.py
            pass  # the work itself doesn't depend on it


def renamed(value, way, name):
    if isinstance(value, (list, tuple)):
        return [renamed(one, way, name) for one in value]
    if not isinstance(value, dict):
        return value
    return {name if len(way) == 1 and key == way[0] else key: renamed(inner, way[1:], name) if len(way) > 1 and key == way[0] else inner for key, inner in value.items()}
