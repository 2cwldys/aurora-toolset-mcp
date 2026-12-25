"""Every engine function and constant with its comment, read from the user's own nwscript.nss: found by its name, part of a name or plain
words, shown when the compiler stumbles over it, and written as a page that people can read offline. Part of the library scripts; of the
engine it uses terrain.found_file for the file and allowed.WORKSPACE for the page. The game's texts stay on the user's computer.
Run as a program it writes the page and prints where.
"""
import difflib
import json
import math
import re
import sys
from functools import cached_property
from pathlib import Path
from typing import NamedTuple

if __name__ == "__main__":  # the runtime's Python puts no script's folder on the path
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]  # this library and the engine

import allowed
import entries
from entries import stem

PAGE_NAME = "nwscript_reference.html"
MAP = Path(__file__).with_name("guides") / "web.md"  # topic | words | page | what it answers | trust
BASE = ("void", "int", "float", "string", "object", "vector", "action")
CONSTANT = re.compile(r"\s*(?:const\s+)?(int|float|string|json|location|object|vector)\s+(\w+)\s*=\s*([^;]+?)\s*;\s*(?://\s*(.*))?$")
STRUCTURE = re.compile(r"#define\s+ENGINE_STRUCTURE_\d+\s+(\w+)")
PART = re.compile(r"[A-Z0-9]+(?![a-z])|[A-Z]?[a-z]+|\d+")  # GetIsPC -> Get, Is, PC
WORD = re.compile(r"[a-z0-9]+")
STOP = frozenset("a an the to of on in at is are be it its my me i we you your he she his her their them how do does can could should would will this that these those with for from into "
                 "and or some any one script function functions nwscript engine call code way which what when want need please something someone there before do doing thing things".split())
# what people say -> what the names and comments say
ALIKE = {"make": "action create", "spawn": "create object", "teleport": "jump", "kill": "death destroy", "remove": "destroy delete take", "delete": "destroy", "talk": "speak conversation", "say": "speak",
         "tell": "message speak", "walk": "move", "go": "move jump", "run": "move", "wait": "delay pause", "later": "delay", "after": "delay", "money": "gold", "monster": "creature", "npc": "creature",
         "person": "creature", "chest": "placeable", "hp": "hit point", "health": "hit point", "hurt": "damage", "dialog": "conversation", "dialogue": "conversation", "shop": "store",
         "merchant": "store", "quest": "journal", "player": "pc", "find": "get", "read": "get", "check": "get", "change": "set", "exp": "xp", "experience": "xp", "visual": "vfx", "glow": "visual vfx",
         "vanish": "destroy invisibility", "invisible": "invisibility", "title": "name", "fight": "attack", "angry": "hostile", "enemy": "hostile", "wear": "equip",
         "start": "start begin", "stop": "clear stop", "number": "int", "text": "string", "noise": "sound", "dark": "darkness"}
# parameters whose constants are not called like them: SetTrapDisarmDC's nSlot, EffectVisualEffect's nVisualEffectId
FAMILIES = {"VISUAL_EFFECT_ID": "VFX_", "VISUAL_EFFECT": "VFX_", "SLOT": "INVENTORY_SLOT_", "RACE": "RACIAL_TYPE_", "TRAP_TYPE": "TRAP_BASE_TYPE_"}
ORDERS = ("make", "let", "have", "force", "tell", "order")  # "make him sit": an Action.. function


class Function(NamedTuple):
    kind: str
    name: str
    params: tuple  # (type, name, default or "")
    doc: tuple

    @property
    def signature(self):
        return f"{self.kind} {self.name}({', '.join(f'{t} {n}' + (f'={d}' if d else '') for t, n, d in self.params)})"

    @property
    def summary(self):
        """The first sentence of its comment"""
        said = []
        for line in self.doc:
            if said and (not line or re.match(r"[-*>]|->|Note\b|For [Ee]xample|e\.g\.", line)):
                break
            said += [line] if line else []
        said = " ".join(said).lstrip("-* ")
        return short(re.split(r"(?<=[.!?])\s", said)[0], 110)


class Constant(NamedTuple):
    kind: str
    name: str
    value: str
    note: str


def short(text, most):
    return text if len(text) <= most else text[:most - 3].rsplit(" ", 1)[0] + "..."


def stems(text):
    return {stem(w) for w in WORD.findall(text.lower())}


def name_words(name):
    return {stem(w.lower()) for w in PART.findall(name)}


def asked(text):
    """The words of a question: [{stem: weight}], one for each word, with what else it may be called"""
    out = []
    for word in WORD.findall(text.lower()):
        if word in STOP:
            continue
        meant = {stem(other): 0.9 for other in ALIKE.get(word, ALIKE.get(word.removesuffix("s"), "")).split()}
        out.append(meant | {stem(word): 1.0})
    return out


def split_params(text):
    out = []
    for part in re.split(r",(?![^\[\]]*\])", text):
        if found := re.match(r"\s*(?:const\s+)?((?:struct\s+)?\w+)\s+(\w+)\s*(?:=\s*(.+?))?\s*$", part):
            out.append((found[1], found[2], (found[3] or "").replace(" ", "")))
    return tuple(out)


class Library:
    def __init__(self, text):
        self.functions, self.constants, self.structures = {}, {}, []
        lines = text.replace("\r\n", "\n").split("\n")
        self.structures = [m[1] for line in lines if (m := STRUCTURE.match(line))]
        kinds = "|".join((*BASE, *self.structures, r"struct\s+\w+"))
        head = re.compile(rf"\s*({kinds})\s+(\w+)\s*\(")
        doc, group, after_constant, at = [], "", False, 0
        while at < len(lines):
            line = lines[at].strip()
            at += 1
            if line.startswith("//"):
                if not doc:
                    group, after_constant = "", False
                doc.append(line[2:].strip())
                group = group or doc[-1].strip("-=* ")
            elif found := CONSTANT.match(line):
                self.constants[found[2]] = Constant(found[1], found[2], found[3].strip(), (found[4] or group).strip())
                doc, after_constant = [], True
            elif found := head.match(line):
                while ";" not in line.split("//")[0] and at < len(lines) and lines[at].strip():
                    line, at = f"{line} {lines[at].strip()}", at + 1
                if params := re.match(r"[^(]*\((.*)\)\s*;", line):
                    self.functions[found[2]] = Function(found[1], found[2], split_params(params[1]), tuple(doc))
                doc, group = [], ""
            else:
                doc = []
                if not line and after_constant:
                    group, after_constant = "", False

    # ---- which constants fit, and what belongs together --------------------
    def family(self, prefix):
        return [c for name, c in self.constants.items() if name.startswith(prefix)]

    def prefix_of(self, name):
        """OBJECT_TYPE_CREATURE -> OBJECT_TYPE_, if others are called like that"""
        parts = name.split("_")
        for end in range(len(parts) - 1, 0, -1):
            prefix = "_".join(parts[:end]) + "_"
            if len(self.family(prefix)) > 1:
                return prefix

    def fitting(self, function):
        """{parameter: [prefixes such as 'DURATION_TYPE_' and single constants]} as far as its comment, default or name tell"""
        params = [n for t, n, _ in function.params if t in ("int", "string")]
        found, current = {n: [] for n in params}, None
        for line in function.doc:
            if head := re.match(r"(?:-(?!>)|\*)\s*(\w+)", line):
                current = head[1] if head[1] in found else None
            named = [n for n in params if re.search(rf"\b{n}\b.*[A-Z]{{2,}}_", line)]  # "(CLASS_TYPE_*) based on nPosition" says nothing about nPosition
            target = current or (named[0] if len(named) == 1 else None)
            if target:
                for prefix, star, name in re.findall(r"\b([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*_)(\*|[Xx]+\b)|\b([A-Z][A-Z0-9_]{2,})\b", line):
                    what = prefix if star and self.family(prefix) else name if name in self.constants and name not in ("TRUE", "FALSE") else ""
                    if what and what not in found[target]:
                        found[target].append(what)
        for kind, name, default in function.params:
            if name not in found or found[name] or kind == "string":
                continue
            if default in self.constants and default not in ("TRUE", "FALSE") and (prefix := self.prefix_of(default)):
                found[name] = [prefix]
                continue
            guess = "_".join(PART.findall(name[1:])).upper()
            guess = FAMILIES.get(guess, guess + "_")
            if len(self.family(guess)) > 1:
                found[name] = [guess]
        for name, whats in found.items():
            others = tuple(w for other, theirs in found.items() if other != name for w in theirs if w.endswith("_"))
            families = [w for w in whats if w.endswith("_")]
            whats = [w for w in whats if w in families or not others or not w.startswith(others)]  # "if nType was CREATURE_TYPE_CLASS" names no value
            found[name] = [w for w in whats if w in families or not w.startswith(tuple(families))] if families else whats
        return {name: whats for name, whats in found.items() if whats}

    @cached_property
    def users(self):
        """prefix or constant -> ['ApplyEffectToObject(nDurationType)', ...]"""
        out = {}
        for function in self.functions.values():
            for param, whats in self.fitting(function).items():
                for what in whats:
                    out.setdefault(what, []).append(f"{function.name}({param})")
        return out

    def related(self, function, most=6):
        name = function.name
        out = [n for line in function.doc for n in re.findall(r"\b([A-Z][a-z]\w+)\b", line) if n in self.functions]
        other = [name.replace("Get", "Set", 1) if name.startswith("Get") else name.replace("Set", "Get", 1) if name.startswith("Set") else "",
                 name.removeprefix("Action") if name.startswith("Action") else f"Action{name}"]
        stripped = re.sub(r"(At|To)?(Location|Object)$", "", name)
        out += [n for n in other if n in self.functions]
        out += [n for n in self.functions if stripped != name and n.startswith(stripped) and len(n) <= len(stripped) + 10]
        out += [n for n in self.functions if n.startswith(name) and len(n) <= len(name) + 14]
        return [n for n in dict.fromkeys(out) if n != name][:most]

    # ---- finding -----------------------------------------------------------
    @cached_property
    def index(self):
        """[(function, words of its name, of its first sentence, of its whole comment)] and how often each word comes"""
        rows = [(f, name_words(f.name), stems(f.summary), stems(" ".join(f.doc))) for f in self.functions.values()]
        count = {}
        for _, name, _, doc in rows:
            for word in name | doc:
                count[word] = count.get(word, 0) + 1
        return rows, count

    def search(self, text, most=6):
        """Functions for plain words, best first"""
        words, (rows, count), scored = asked(text), self.index, []
        if not words:
            return []
        order = next(iter(WORD.findall(text.lower())), "") in ORDERS
        weight = {w: math.log(1 + len(rows) / (1 + count.get(w, 0))) for meant in words for w in meant}
        for function, name, first, doc in rows:
            score, hit = 0.0, 0
            for meant in words:
                best = max(strength * weight[w] * (6 if w in name else 2.5 if w in first else 1 if w in doc else 0) for w, strength in meant.items())
                score, hit = score + best, hit + (best > 0)
            if hit:
                score += 3 if order and function.name.startswith("Action") else 0
                scored.append((score * (hit / len(words)) ** 2 / (1 + 0.25 * len(name)), function.name, function))
        return [f for _, _, f in sorted(scored, key=lambda one: (-one[0], one[1]))[:most]]

    def search_constants(self, text, most=6):
        words = asked(text)
        if not words:
            return []
        scored = []
        for constant in self.constants.values():
            name = name_words(constant.name)
            hits = [max((s for w, s in meant.items() if w in name), default=0) for meant in words]
            if sum(map(bool, hits)) >= min(2, len(words)):
                scored.append((sum(hits) - 0.15 * len(name), constant.name, constant))
        return [c for _, _, c in sorted(scored, key=lambda one: (-one[0], one[1]))[:most]]

    def nearest(self, name, most=5, cutoff=0.6):
        """The right names for a wrong one. ALL_CAPITALS means a constant"""
        pool = self.constants if re.fullmatch(r"[A-Z0-9_]*_[A-Z0-9_]*", name) else self.functions
        lower, wanted = {n.lower(): n for n in pool}, name.lower()
        close = [(difflib.SequenceMatcher(None, n, wanted).ratio(), lower[n]) for n in difflib.get_close_matches(wanted, lower, most, cutoff)]
        return [n for ratio, n in close if ratio >= close[0][0] - 0.12]  # beside a near hit, far ones only mislead

    # ---- telling -----------------------------------------------------------
    def listed(self, constants, most):
        out = ", ".join(f"{c.name}={c.value}" for c in constants[:most])
        return out + (f", ... {len(constants) - most} more" if len(constants) > most else "")

    def about_function(self, function):
        out, room = [function.signature], 900
        for line in function.doc:
            if re.match(r"For [Ee]xample|void main", line) or len(line) > room:
                out.append("...")
                break
            if line:
                out.append(f"  {line}")
                room -= len(line)
        for param, whats in self.fitting(function).items():
            families = [w for w in whats if w.endswith("_")]
            said = [f"{w}* ({len(self.family(w))}): {self.listed(self.family(w), 6)}" for w in families[:3]]
            single = [self.constants[w] for w in whats if w not in families]
            said += [self.listed(single, 6)] if single else []
            out.append(f"{param} takes {'; '.join(said)}")
        if other := self.related(function):
            out.append("Related: " + ", ".join(other))
        return "\n".join(out)

    def about_constant(self, constant):
        out = [f"{constant.kind} {constant.name} = {constant.value}" + (f"  // {short(constant.note, 120)}" if constant.note else "")]
        if prefix := self.prefix_of(constant.name):
            others = self.family(prefix)
            out.append(f"One of {prefix}* ({len(others)}): {self.listed(others, 8)}")
            if used := self.users.get(prefix, []) + self.users.get(constant.name, []):
                out.append("Taken by: " + ", ".join(used[:6]) + (f" and {len(used) - 6} more" if len(used) > 6 else ""))
        elif used := self.users.get(constant.name):
            out.append("Taken by: " + ", ".join(used[:6]))
        return "\n".join(out)

    def about_structure(self, name):
        gives = [f.name for f in self.functions.values() if f.kind == name]
        takes = [f.name for f in self.functions.values() if any(t == name for t, _, _ in f.params)]
        return "\n".join([f"{name}: an engine type. {len(gives)} functions return it, {len(takes)} take it.",
                          "Return it: " + ", ".join(gives[:12]) + (" ..." if len(gives) > 12 else ""),
                          "Take it: " + ", ".join(takes[:12]) + (" ..." if len(takes) > 12 else "")])

    def lines(self, functions):
        return [f"{f.signature}" + (f"  -- {f.summary}" if f.summary else "") for f in functions]

    def answer(self, text):
        """All about one name, or the best names for a part of one, a family or plain words"""
        wanted = text.strip().removesuffix(";").removesuffix("()").strip()
        if signed := re.match(r"\s*(?:\w+\s+)?(\w+)\s*\(", wanted):
            wanted = signed[1]
        by_name = {n.lower(): n for n in (*self.constants, *self.functions)}
        if wanted.lower() in self.structures or wanted.lower() == "vector":
            return self.about_structure(wanted.lower())
        if wanted.lower() in by_name:
            name = by_name[wanted.lower()]
            told = self.about_function(self.functions[name]) if name in self.functions else self.about_constant(self.constants[name])
            return told if name == wanted else f"Scripts are case sensitive, it is {name}.\n{told}"
        if wanted.endswith(("*", "_")) and (found := self.family(wanted.rstrip("*").upper())):
            out = [f"{c.name} = {c.value}" for c in found[:60]] + ([f"... {len(found) - 60} more: ask for a longer beginning"] if len(found) > 60 else [])
            return "\n".join([f"{len(found)} constants begin with {wanted.rstrip('*').upper()}:", *out])
        if re.fullmatch(r"\w+", wanted):
            functions = [f for n, f in self.functions.items() if wanted.lower() in n.lower()]
            constants = [c for n, c in self.constants.items() if wanted.upper() in n]
            if len(wanted) > 2 and (functions or constants):
                out = [f"{len(functions)} functions and {len(constants)} constants contain {wanted}. One name gives all about it.",
                       *self.lines(sorted(functions, key=lambda f: len(f.name))[:10])]
                return "\n".join(out + ([self.listed(constants, 12)] if constants else []))
            if "_" in wanted and wanted.isupper() and (prefix := self.prefix_of(wanted)):
                others = self.family(prefix)
                return f"There is no {wanted}. Nearest: {', '.join(self.nearest(wanted, 3)) or 'none'}.\n{prefix}* ({len(others)}): {self.listed(others, 30)}"
            near = dict.fromkeys(self.nearest(wanted, 4) + [f.name for f in self.search(" ".join(PART.findall(wanted)), 3)])
            if near:
                told = [self.lines([self.functions[n]])[0] if n in self.functions else f"{n} = {self.constants[n].value}" for n in list(near)[:6]]
                return "\n".join([f"There is no {wanted}. Nearest:", *told])
        functions, constants = self.search(wanted), self.search_constants(wanted)
        if not functions and not constants:
            return f"No function or constant fits {text!r}. Say it with other words, or give a part of a name."
        out = [f"Functions for {text!r}, best first. One name gives all about it.", *self.lines(functions)]
        return "\n".join(out + (["Constants: " + self.listed(constants, 6)] if constants else []))

    # ---- when the compiler stumbles ----------------------------------------
    def hint(self, code, number, message):
        """What to say about the statement that begins on line `number`: wrong names and, when they don't fit, signatures"""
        lines = code.splitlines()
        if not 0 < number <= len(lines):
            return []
        bare = lambda text: re.sub(r"//.*", "", re.sub(r'"(?:\\.|[^"\\])*"', '""', text))
        statement = ""
        for line in lines[number - 1:number + 7]:
            statement += " " + bare(line)
            if re.search(r"[;{}]", bare(line)):
                break
        whole = bare(code)
        kinds = "|".join((*BASE, *self.structures, r"struct\s+\w+"))
        mine = set(re.findall(rf"\b(?:{kinds}|const\s+\w+)\s+(\w+)", whole))
        calls = [n for n in dict.fromkeys(re.findall(r"\b([A-Za-z_]\w*)\s*\(", statement)) if n not in mine and n not in ("if", "for", "while", "switch", "return")]
        capitals = [n for n in dict.fromkeys(re.findall(r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b", statement)) if n not in mine]
        out, misfit = [], "PARAMETERS" in message or "MISMATCHED" in message
        for name in calls:
            if name in self.functions:
                out += [f"  It is: {self.functions[name].signature}"] if misfit else []
            elif near := self.nearest(name, 2, 0.75):
                out.append(f"  There is no engine function {name}. Nearest: " + "; ".join(self.functions[n].signature for n in near))
            elif "#include" not in whole:
                out.append(f"  {name} is neither an engine function nor in this script. search_scripts(plain words, where='functions') finds one.")
        for name in capitals:
            if name not in self.constants and name not in calls and (near := self.nearest(name, 4, 0.7)):
                out.append(f"  There is no constant {name}. Nearest: " + ", ".join(f"{n}={self.constants[n].value}" for n in near))
        said = re.search(r"UNDEFINED IDENTIFIER \((\w+)\)", message)
        if said and said[1] not in calls + capitals:
            right = [n for n in (*self.functions, *self.constants) if n.lower() == said[1].lower() and n != said[1]]
            out += [f"  Scripts are case sensitive, it is {right[0]}."] if right else []
        return out[:5]

    # ---- the page for people -----------------------------------------------
    def page(self, notes=()):
        ours = {e.name.lower(): e for e in notes}
        rows = [[f.name, f.signature, "\n".join(f.doc) + (f"\n\nOur notes:\n{note.whole()}" if (note := ours.pop(f.name.lower(), None)) else "")] for f in self.functions.values()]
        rows = [[e.name, f"{e.name}: our note", e.whole()] for e in ours.values()] + rows
        rows += [[c.name, f"{c.kind} {c.name} = {c.value}", c.note] for c in self.constants.values()]
        data = json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c")
        count = f"{len(self.functions)} functions, {len(self.constants)} constants"
        return PAGE.replace("__COUNT__", count).replace("__DATA__", data)


PAGE = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<title>NWScript reference</title>
<style>
body { font: 15px/1.45 system-ui, sans-serif; max-width: 60em; margin: 0 auto; padding: 0 1em; color-scheme: light dark; }
header { position: sticky; top: 0; background: Canvas; padding: .6em 0; }
input { width: 100%; font: inherit; padding: .4em; box-sizing: border-box; }
code { font-weight: 600; white-space: pre-wrap; }
p { white-space: pre-wrap; margin: .2em 0 1.1em; opacity: .85; }
</style>
<header><input id="q" type="search" autofocus placeholder="A name, a part of one, or words"><small id="n"></small></header>
<p>__COUNT__, from the nwscript.nss of the game on this computer. The texts belong to the game's makers: this page is for you, don't share it.</p>
<main id="out"></main>
<script type="application/json" id="data">__DATA__</script>
<script>
const rows = JSON.parse(document.getElementById("data").textContent).map(r => [...r, r.join(" ").toLowerCase()]);
const box = document.getElementById("q"), out = document.getElementById("out"), count = document.getElementById("n");
function show() {
  const words = box.value.toLowerCase().split(/\\s+/).filter(Boolean);
  const first = words.join("");
  const rank = r => r[0].toLowerCase() === first ? 0 : r[0].toLowerCase().includes(first) ? 1 : words.every(w => r[0].toLowerCase().includes(w)) ? 2 : 3;
  const found = words.length ? rows.filter(r => words.every(w => r[3].includes(w))).sort((a, b) => rank(a) - rank(b)) : rows;
  count.textContent = found.length + " found" + (found.length > 200 ? ", the first 200 are shown" : "");
  out.replaceChildren(...found.slice(0, 200).flatMap(r => {
    const head = document.createElement("code"), text = document.createElement("p");
    head.textContent = r[1];
    text.textContent = r[2];
    return [head, text];
  }));
}
box.addEventListener("input", show);
show();
</script>
"""

_read = {}  # the last file's bytes -> its Library


def load(haks=()):
    """The Library of the nwscript.nss that these haks use, else the game's"""
    from terrain import found_file
    data = found_file("nwscript.nss", haks)[0]
    if data not in _read:
        _read.clear()
        _read[data] = Library(data.decode("cp1252", "replace"))
    return _read[data]


def names(haks=()):
    """Every engine name, or none if the game's file can't be read"""
    try:
        library = load(haks)
    except (ValueError, OSError):
        return set()
    return {*library.functions, *library.constants}


def write_page(haks=()):
    """-> the path of the page, which nothing opens by itself"""
    allowed.WORKSPACE.mkdir(exist_ok=True)
    path = allowed.WORKSPACE / PAGE_NAME
    path.write_text(load(haks).page(entries.everything().values()), "utf-8")
    return path


def reading(text, most=2):
    """Pages of the map in guides/web.md that fit the words: ['link (what it answers)']"""
    words = {stem(w) for w in WORD.findall(text.lower()) if w not in STOP}
    rows = [[cell.strip() for cell in line.split("|")[1:-1]] for line in MAP.read_text("utf-8").splitlines() if line.startswith("| ") and "https://" in line]
    scored = [(-len(words & stems(f"{row[0]} {row[1]}")), number, row) for number, row in enumerate(rows)]
    return [f"{row[2]} ({row[3]})" for score, _, row in sorted(scored)[:most] if -score >= min(2, len(words)) > 0]


def ask(text, haks=(), notes="", learned=None):
    """The answer of search_scripts(where='functions'): our own note that fits, then what the game's file says. notes: what was noted
    earlier, one fact a line. learned: the folder of what was learned on this computer"""
    wanted = text.strip().removesuffix("()")
    if wanted.lower() in ("html", "html page", "page"):
        path = write_page(haks)
        return f"Made {path} ({path.stat().st_size // 1024} KB). The user opens it in a browser, without internet."
    if wanted.lower().startswith("contribute "):
        return entries.contribution(wanted[11:], learned or "")
    more = wanted.lower().endswith(" more")
    wanted = wanted[:-5].strip() if more else wanted
    found = entries.find(wanted, learned)
    ours = "\n\n".join(e.whole() if more else e.brief() for e in found[:1])
    pages = [f"To read online (ask the user first): {page}" for page in reading(wanted)]
    if found and found[0].name.lower() == wanted.lower() and wanted not in load(haks).functions:
        return "\n".join([ours, *pages])  # a topic of ours, not a function
    library = load(haks)
    exact = wanted in library.functions
    related = [library.functions[n] for n in re.split(r",\s*", found[0].fields.get("related", "")) if n in library.functions] if found and not re.fullmatch(r"\w+", wanted) else []
    said = "\n".join(["Its functions (one name gives all about it):", *library.lines(related[:4])]) if related else library.answer(wanted)
    also = [f"Also noted: {', '.join(e.name for e in found[1:4])}"] if found[1:] else []
    known = [line for line in notes.splitlines() if len(wanted) > 3 and re.search(rf"\b{re.escape(wanted)}\b", line, re.I)]
    tail = entries.corrected_before(wanted, learned) if learned and exact else []
    return "\n".join([*([said, ours] if exact else [ours, said]), *also, *(["Noted earlier:", *known[-4:]] if known else []), *tail, *pages]).strip()


def hint(code, number, message):
    """For the compiler's answer. Nothing to say if the game's file can't be read"""
    try:
        return load().hint(code, number, message)
    except (ValueError, OSError):
        return []


if __name__ == "__main__":
    print(write_page())
