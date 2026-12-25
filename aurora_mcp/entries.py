"""Our own notes on writing scripts, one small text file each: read, checked, found, turned into hints about a script, and added to by what
is learned on this computer. Engine: the notes themselves come from a library that registers its folder with add(), and everything works
without one. Uses nothing of the game: whoever wants an entry's names checked hands over a scriptdocs.Library. Form: scriptbook/README.md
"""
import difflib
import json
import re
from pathlib import Path
from typing import NamedTuple

SURE = ("compiled", "seen in the game", "only read")
FIELDS = ("version", "sure", "words", "related", "sources")
SECTIONS = ("Does", "Use", "Not", "Pitfalls", "Example")
ON = ("call", "statement", "script")
STOP = frozenset("a an the to of on in is my how do i when what which for and it with make get set someone somebody something".split())
books = []  # folders of entries, as libraries register them
failed = {}  # script -> (code, errors) of the compile that didn't work, to learn from the one that does


def stem(word):
    for end in ("ing", "ed", "es", "s"):
        if word.endswith(end) and len(word) - len(end) >= 3 and not (end == "s" and word.endswith("ss")):
            word = word[:-len(end)]
            if end in ("ing", "ed") and len(word) > 3 and word[-1] == word[-2] and word[-1] not in "ls":
                word = word[:-1]
            break
    return word[:-1] if len(word) > 3 and word.endswith("e") else word


def add(folder):
    if Path(folder) not in books:
        books.append(Path(folder))


class Entry(NamedTuple):
    name: str
    fields: dict
    parts: dict  # section -> text
    checks: tuple  # {on, find, unless, hint, bad, good}
    text: str  # the file as it is
    learned: bool = False

    @property
    def example(self):
        found = re.search(r"```nss\n(.*?)```", self.parts.get("Example", ""), re.S)
        return found[1] if found else ""

    def brief(self):
        """A few lines, for a small model"""
        out = [f"{self.name}{' (learned on this computer)' if self.learned else ''}: {' '.join(self.parts.get('Does', '').split())}"]
        out += [f"Watch out: {line[2:]}" for line in self.parts.get("Pitfalls", "").splitlines() if line.startswith("- ")][:2]
        out += [f"Example:\n{self.example.rstrip()}"] if self.example else []
        return "\n".join(out + [f'"{self.name} more" gives all of it.'])

    def whole(self):
        return self.text.rstrip() + ("\n(Learned on this computer, not part of the shipped notes.)" if self.learned else "")


def read(text, learned=False):
    lines = text.replace("\r\n", "\n").split("\n")
    name = lines[0].removeprefix("# ").strip() if lines and lines[0].startswith("# ") else ""
    fields, parts, checks, part, code = {}, {}, [], None, False
    for line in lines[1:]:
        code ^= line.startswith("```")
        if not code and line.startswith("## "):
            part = line[3:].strip()
            if part == "Check":
                checks.append({})
            else:
                parts[part] = ""
        elif part == "Check":
            if found := re.match(r"(on|find|unless|hint|bad|good):\s?(.*)", line):
                checks[-1][found[1]] = found[2].strip()
        elif part:
            parts[part] += line + "\n"
        elif found := re.match(r"(\w+):\s*(.*)", line):
            fields[found[1]] = found[2].strip()
    return Entry(name, fields, {k: v.strip() for k, v in parts.items()}, tuple(checks), text.replace("\r\n", "\n"), learned)


def everything(learned=None):
    """{name in small letters: Entry}: the libraries' notes, then what was learned here under names they don't have"""
    out = {}
    for folder, own in [(f, False) for f in books] + ([(Path(learned), True)] if learned else []):
        for path in sorted(Path(folder).glob("*.md")):
            if path.name != "README.md":
                entry = read(path.read_text("utf-8"), own)
                out.setdefault(entry.name.lower() if not own or entry.name.lower() not in out else f"{entry.name.lower()} (here)", entry)
    return out


def names(entry):
    """What it looks like it is about: for a search"""
    return {stem(w) for w in re.findall(r"[a-z0-9]+", f"{entry.name} {entry.fields.get('words', '')} {' '.join(re.findall(r'[A-Z]?[a-z]+', entry.name))}".lower()) if len(w) > 1}


def find(text, learned=None):
    """The entries for a name or plain words, best first: [Entry]"""
    notes, wanted = everything(learned), text.strip().removesuffix("()").lower()
    if exact := [e for key, e in notes.items() if key in (wanted, f"{wanted} (here)")]:
        return exact
    if re.fullmatch(r"\w+", wanted):  # a function: the notes that name it, the one that names it first before the others
        about = [(related.index(wanted), e.name, e) for e in notes.values() if wanted in (related := re.split(r",\s*", e.fields.get("related", "").lower()))]
        if about:
            return [entry for _, _, entry in sorted(about, key=lambda one: one[:2])]
    asked = {stem(w) for w in re.findall(r"[a-z0-9]+", wanted) if w not in STOP}
    scored = []
    for entry in notes.values():
        title = {stem(w) for w in re.findall(r"[a-z0-9]+", entry.name.lower())}
        hits = asked & names(entry)
        if hits and (len(hits) >= min(2, len(asked)) or hits & title):
            scored.append((-len(hits) / len(asked) - 0.3 * len(hits & title), entry.name, entry))
    return [entry for _, _, entry in sorted(scored, key=lambda one: one[:2])]


# ---- hints about a script ---------------------------------------------------
def bare(code):
    """Without comments, and with empty strings; every line stays where it was"""
    return re.sub(r'"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*.*?\*/', lambda m: '""' if m[0].startswith('"') else "\n" * m[0].count("\n"), code.replace("\r\n", "\n"), flags=re.S)


def statements(code):
    """[(first line, last line, text)] of bare code, cut at ; { } that aren't inside parentheses"""
    out, start, depth = [], 0, 0
    for at, char in enumerate(code):
        depth += {"(": 1, ")": -1}.get(char, 0)
        if char in "{}" or char == ";" and depth <= 0:
            text = code[start:at]
            if text.strip():
                first = code.count("\n", 0, start + len(text) - len(text.lstrip())) + 1
                out.append((first, first + text.strip().count("\n"), " ".join(text.split())))
            start, depth = at + 1, 0
    return out


def flat(text):
    """Parentheses inside of the outer ones are emptied, and the spaces around commas go: 'f(a,g(),b)'"""
    out, depth = [], 0
    for char in text:
        depth += char == "("
        if depth <= 1 or depth == 2 and char in "()":
            out.append(char)
        depth -= char == ")"
    return re.sub(r"\s*([(),])\s*", r"\1", "".join(out))


def calls(text):
    """Each call in a statement, its own inner calls emptied"""
    for found in re.finditer(r"\b[A-Za-z_]\w*\s*\(", text):
        depth = 0
        for at in range(found.end() - 1, len(text)):
            depth += {"(": 1, ")": -1}.get(text[at], 0)
            if not depth:
                yield flat(text[found.start():at + 1])
                break


def matches(check, code):
    """The (first line, last line) where a check's pattern is in bare code"""
    if check.get("unless") and re.search(check["unless"], code):
        return []
    if check["on"] == "script":
        return [(code.count("\n", 0, m.start()) + 1, code.count("\n", 0, m.end()) + 1) for m in re.finditer(check["find"], code)]
    return [(first, last) for first, last, text in statements(code)
            if any(re.match(check["find"], one) for one in (calls(text) if check["on"] == "call" else [flat(text)]))]


def hints(code, before="", learned=None, most=3):
    """What is certainly wrong in the lines that are new since `before`: ['line 4: ... (notes: name)']"""
    lines = bare(code).split("\n")
    old = {line.strip() for line in bare(before).split("\n")}
    out = []
    for entry in everything(learned).values():
        for check in entry.checks:
            for first, last in matches(check, "\n".join(lines)):
                if any(line.strip() not in old for line in lines[first - 1:last]):
                    out.append((first, f"line {first}: {check['hint']} (notes: {entry.name})"))
                    break  # once is enough for each mistake
    return [text for _, text in sorted(out)[:most]]


# ---- what is learned here ---------------------------------------------------
def corrections(before, after, known):
    """The lines that were changed between a script that didn't compile and one that does, where they are about engine names"""
    old, new = before.replace("\r\n", "\n").split("\n"), after.replace("\r\n", "\n").split("\n")
    out = []
    for tag, i, i2, j, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == "replace" and i2 - i == j2 - j and i2 - i <= 3:
            for wrong, right in zip(old[i:i2], new[j:j2]):
                if about := sorted(set(re.findall(r"\b\w{4,}\b", right)) & known):
                    out.append({"names": about, "wrong": wrong.strip()[:160], "right": right.strip()[:160]})
    return out


def pairs(learned):
    path = Path(learned) / "corrected.json"
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return []


def corrected_before(name, learned):
    """What was once wrong and then right with this function, newest first"""
    return [f"Once wrong here: {one['wrong']}  ->  compiled as: {one['right']}" for one in reversed(pairs(learned)) if name in one["names"]][:2]


def after_compile(script, good, code, before, errors, known, learned):
    """What compiling says about the code itself. Remembers a failure, and keeps the correction once it compiles. A fault in here never spoils a compile"""
    if not good:
        failed[script] = code, errors
        return []
    try:
        if (was := failed.pop(script, None)) and (new := corrections(was[0], code, known)):
            Path(learned).mkdir(parents=True, exist_ok=True)
            kept = [one for one in pairs(learned) if one not in new]
            (Path(learned) / "corrected.json").write_text(json.dumps([*kept, *new][-200:], indent=1), "utf-8")
        return [f"Hint, {line}" for line in hints(code, before, learned)]
    except (OSError, ValueError, KeyError, re.error):
        return []


def note(name, text, learned):
    """Keeps a checked fact as an entry on this computer"""
    name = re.sub(r"[^\w-]+", "-", name.strip())[:60].strip("-") or "note"
    Path(learned).mkdir(parents=True, exist_ok=True)
    path, line = Path(learned) / f"{name}.md", " ".join(text.split())
    if path.is_file():
        entry = read(path.read_text("utf-8"), True)
        line = f"{entry.parts.get('Does', '')}\n{line}".strip()
    path.write_text(f"# {name}\nversion: NWN:EE\nsure: only read\nwords: {name}\nrelated: \nsources: learned on this computer\n\n## Does\n{line}\n", "utf-8", newline="\n")
    return f"Kept as your own script note {name!r}: search_scripts(where='functions') shows it from now on."


def contribution(name, learned):
    """A learned entry in the form of a contribution, for the user to read and to send themselves"""
    entry = next((e for e in everything(learned).values() if e.learned and e.name.lower() == name.strip().lower()), None)
    if not entry:
        return f"There is no note of your own called {name!r}. Yours: {', '.join(e.name for e in everything(learned).values() if e.learned) or 'none'}."
    text = re.sub(r'"[^"\n]*"', '"..."', entry.whole().split("\n(Learned on")[0])  # texts and tags of a module stay here
    text = re.sub(r"(?<![\w/])(?:[A-Za-z]:\\|/home/|/Users/)\S+", "(a path)", text)
    return (f"A draft for aurora_mcp/scriptbook/{entry.name}.md. NOTHING WAS SENT. Show the user all of it. They check that no names, module texts or paths are in it, fill in what is missing "
            f"(Use, Pitfalls, a compiled Example, sources) and send it themselves, as a pull request.\n\n{text}\n\n## Use\n(when to use it, and when not)\n\n## Pitfalls\n- (what goes wrong)\n\n## Example\n```nss\n```")


# ---- the form ---------------------------------------------------------------
def problems(entry, functions=None, constants=None, topics=()):
    """What is wrong with a shipped entry. functions, constants: the names that exist, to check what it names"""
    out = [f"no {key}" for key in FIELDS if key != "related" and not entry.fields.get(key)]
    out += [f"no section {part}" for part in ("Does", "Use", "Pitfalls", "Example") if not entry.parts.get(part)]
    out += [f"unknown section {part}" for part in entry.parts if part not in SECTIONS]
    out += [] if entry.name else ["the first line isn't '# name'"]
    out += [] if entry.fields.get("sure", SURE[0]) in SURE else [f"sure is one of {', '.join(SURE)}"]
    out += [] if entry.fields.get("version", "NWN").startswith("NWN:EE") else ["version begins with NWN:EE"]
    out += [] if entry.example or "Example" not in entry.parts else ["the example isn't a ```nss block"]
    out += [f"the source {one!r} is no link, nwscript.nss or game script" for one in re.split(r",\s*", entry.fields.get("sources", ""))
            if one and not re.match(r"https://\S+$|nwscript\.nss$|game script \w+$", one)]
    out += [f"{part} is longer than {most} letters" for part, most in (("Does", 400), ("Use", 500), ("Not", 400), ("Pitfalls", 900)) if len(entry.parts.get(part, "")) > most]
    for number, check in enumerate(entry.checks, 1):
        missing = [key for key in ("on", "find", "hint", "bad", "good") if not check.get(key)]
        if missing or check["on"] not in ON:
            out.append(f"check {number}: {'no ' + ', '.join(missing) if missing else 'on is one of ' + ', '.join(ON)}")
            continue
        if not matches(check, bare(check["bad"])):
            out.append(f"check {number}: its pattern doesn't find the bad example")
        if matches(check, bare(check["good"])):
            out.append(f"check {number}: its pattern finds the good example")
    if functions is not None:
        code = bare("\n".join([entry.example, *(c.get(k, "") for c in entry.checks for k in ("bad", "good"))]))
        mine = set(re.findall(r"\b(?:void|int|float|string|object|vector|location|effect|json|itemproperty)\s+(\w+)\s*\(", code))
        told = " ".join(entry.parts.get(part, "") for part in ("Does", "Use", "Not", "Pitfalls"))
        named = set(re.findall(r"\b([A-Za-z_]\w*)\(", told)) | ({*re.split(r",\s*", entry.fields.get("related", ""))} - {""} - set(topics))
        used = set(re.findall(r"\b([A-Za-z_]\w*)\s*\(", code)) if "#include" not in code else set()
        out += [f"there is no function {n}" for n in sorted((named | used) - mine - {"if", "for", "while", "switch", "return", "main", "StartingConditional", "guide", "search_scripts", "save_note"}) if n not in functions]
        if constants is not None:
            out += [f"there is no constant {n}" for n in sorted(set(re.findall(r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b", f"{code} {told}"))) if n not in constants and n not in mine and n not in ("OBJECT_SELF", "OBJECT_INVALID", "LOCATION_INVALID") and not re.search(rf"\b{n}_?\*", told)
                    and not n.startswith(("WP_", "WN_", "POST_", "NW_", "X2_"))]
    return out
