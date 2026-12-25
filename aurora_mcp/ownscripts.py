"""Scripts of the user: a list of tool calls with names to fill in, kept as one file each in workspace/scripts, to run again with other words, in another module or by somebody else.

{"name": "guard_post", "about": "two guards at a fire", "needs": {"where": "the well"}, "made_with": "update 115, people 1.0",
 "steps": [{"tool": "make_person", "with": {"who": "two dwarf guards", "next_to": "{where}"}, "as": "guards"},
           {"tool": "place", "with": {"area": "{guards.area}", "things": [{"what": "Campfire", "next_to": "{guards.name}"}]}}]}
needs: each name with an example of what goes in. as: later steps ask what this one made. {{word}} is the word in braces itself. Other keys are left as they are."""
import hashlib
import json
import re
from pathlib import Path

import oldnames

ASKED = re.compile(r"\{\{(\w+(?:\.\w+)?)\}\}|\{([a-z]\w*)(?:\.(\w+))?\}")
MADE = ("name", "code", "tag", "area", "x", "y")  # what a later step may ask of an earlier one
MOST = 40  # steps
NAME = r"[a-z][a-z0-9_]{2,40}"
# What must not get into a file that is passed on. workflow_harness/leaks.py knows more, and test_ownscripts.py holds these against it
PRIVATE = {"an e-mail address": r"[\w.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}",
           "a network address": r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])|(?<![\w:])(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}|(?<![\w:-])(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}(?![\w:-])",
           "a path on this computer": r"(?i)\b[a-z]:[\\/]|(?:^|[\\/])(?:users|home)[\\/]+[^\\/\s]",
           "a key or password": r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(?:gh[pousr]_|github_pat_|sk-|hf_|npm_|pypi-|xox[abeprs]-|[rs]k_live_)[\w-]{20,}|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|\bAIza[\w-]{35}|\beyJ[\w-]{10,}\.eyJ"
                                r"|discord(?:app)?\.com/api/webhooks/\d+|hooks\.slack\.com/services/|\b\d{8,10}:AA[\w-]{33}\b|\b[MNO][\w-]{23,25}\.[\w-]{6}\.[\w-]{27,}|://[^\s/:@]+:[^\s/@]{3,}@|(?i:\b(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key)[\"']?\s*[:=]\s*[\"']?[^\s\"']{8,})"}


def private(value):
    """What of it is nobody else's business -> its kinds"""
    texts = [*strings(value)]
    return [kind for kind, pattern in PRIVATE.items() if any(re.search(pattern, text) for text in texts)]


def strings(value):
    """Every text in it, also the names of its fields"""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, one in value.items():
            yield str(key)
            yield from strings(one)
    elif isinstance(value, (list, tuple)):
        for one in value:
            yield from strings(one)


def each_text(value, change):
    """The same with every text changed. The names of fields stay, so nothing that is filled in becomes one"""
    if isinstance(value, str):
        return change(value)
    if isinstance(value, dict):
        return {key: each_text(one, change) for key, one in value.items()}
    if isinstance(value, (list, tuple)):
        return [each_text(one, change) for one in value]
    return value


def with_names(value, examples):
    """What was said, with names in the places of these examples: the longest first, in one pass. What looks like a name already is kept as it is"""
    value = each_text(value, lambda text: re.sub(r"\{(\w+(?:\.\w+)?)\}", r"{{\1}}", text))
    by_text = {text: name for name, text in examples.items()}
    if not by_text:
        return value
    words = re.compile("|".join(rf"(?<!\w){re.escape(text)}(?!\w)" for text in sorted(by_text, key=len, reverse=True)))
    return each_text(value, lambda text: words.sub(lambda hit: "{" + by_text[hit[0]] + "}", text))


def asked_in(value):
    """The names that are to be filled in -> {(name, what of it, or "")}"""
    return {(hit[2], hit[3] or "") for text in strings(value) for hit in ASKED.finditer(text) if hit[2]}


def filled(value, words, made):
    """With everything filled in, in one pass: what goes in is never read again, so it can't bring a step or a tool of its own. made: {as: {what: value}}"""
    def of(hit):
        return made[hit[2]][hit[3]] if hit[3] else words[hit[2]]

    def change(text):
        if (whole := ASKED.fullmatch(text)) and whole[2]:
            return of(whole)  # a number stays a number
        return ASKED.sub(lambda hit: "{" + hit[1] + "}" if hit[1] else str(of(hit)), text)
    return each_text(value, change)


def in_order(script):
    """What is wrong with the file itself -> [sentences]"""
    if not isinstance(script, dict) or not isinstance(steps := script.get("steps"), list) or not 1 <= len(steps) <= MOST:
        return [f"it needs \"steps\", a list of 1 to {MOST}"]
    needs, wrong, known = script.get("needs") or {}, [], set()
    if not isinstance(needs, dict) or any(not re.fullmatch(r"[a-z]\w*", str(name)) for name in needs):
        return ['"needs" is {a name in small letters: an example}']
    for number, step in enumerate(steps, 1):
        if not isinstance(step, dict) or not isinstance(step.get("tool"), str) or not isinstance(step.get("with", {}), dict) or set(step) - {"tool", "with", "as"}:
            wrong.append(f'step {number} is not {{"tool": ..., "with": {{...}}, "as": ...}}')
            continue
        for name, what in sorted(asked_in(step.get("with", {}))):
            if what and (name not in known or what not in MADE):
                wrong.append(f"step {number} asks for {{{name}.{what}}}. " + (f"No earlier step is called {name!r}" if name not in known else f"What a step made has only {', '.join(MADE)}"))
            elif not what and name not in needs:
                wrong.append(f"step {number} asks for {{{name}}}, which is not among its needs")
        if one := step.get("as"):
            if not re.fullmatch(r"[a-z]\w*", str(one)) or one in known or one in needs:
                wrong.append(f"step {number}: as={one!r} is no name of its own")
            known.add(one)
    return wrong


def print_of(script):
    return hashlib.sha256(json.dumps(script, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def missing(script, words):
    """What still has to be said -> a sentence with the whole call, or "" """
    needs = script.get("needs") or {}
    lost = [name for name in needs if not str(words.get(name) or "").strip()]
    more = sorted(set(words) - set(needs))
    if not lost and not more:
        return "" if all("\n" not in str(text) for text in words.values()) else "Each of its words is one line. Nothing was done."
    call = f"run_skill({json.dumps(script['name'])}, {json.dumps({name: str(words.get(name) or "").strip() or example for name, example in needs.items()}, ensure_ascii=False)})"
    return ". ".join([f"It still needs {', '.join(lost)}"] * bool(lost) + [f"It knows no {', '.join(more)}"] * bool(more)) + f". Nothing was done. For example: {call}"


class Scripts:
    def __init__(self, folder, known):
        """folder: where the files lie. known: a file of ours with the prints of those that were saved or looked at here, so none can say that of itself"""
        self.folder, self.known = Path(folder), Path(known)

    def all(self):
        """{name: the script}, without those that can't be read"""
        found = {}
        for path in sorted(self.folder.glob("*.json")):
            try:
                found[path.stem.lower()] = self.read(path.stem)
            except ValueError:
                continue
        return found

    def read(self, name):
        """The script of this name, or None if there is none"""
        path = self.folder / f"{name}.json"
        if not re.fullmatch(NAME, name) or not path.is_file():
            return None
        try:
            script = json.loads(path.read_text("utf-8-sig"))
        except (OSError, ValueError) as err:
            raise ValueError(f"{path.name} can't be read: {err}") from err
        if wrong := in_order(script):
            raise ValueError(f"{path.name} is not in order: {'; '.join(wrong)}. Nothing was done.")
        steps = [(step, *oldnames.today(step["tool"], step.get("with"))) for step in script["steps"]]  # it was saved when a tool had another name
        return {**script, "name": name, "steps": [{**step, "tool": tool, "with": given} if renamed else step for step, tool, given, renamed in steps]}

    def prints(self):
        try:
            return json.loads(self.known.read_text("utf-8"))
        except (OSError, ValueError):
            return []

    def is_known(self, script):
        """Whether it was saved here, or shown to the user, exactly as it is now"""
        return print_of(script) in self.prints()

    def know(self, script):
        if not self.is_known(script):
            self.known.parent.mkdir(parents=True, exist_ok=True)
            self.known.write_text(json.dumps([*self.prints(), print_of(script)][-500:]), "utf-8")

    def save(self, name, about, calls, examples, made_with):
        """calls: [[tool, what it was called with, what it made: {name, code ...}]] -> the script"""
        if not re.fullmatch(NAME, name):
            raise ValueError("Use a short name in small letters, such as guard_post")
        examples = {key: str(text).strip() for key, text in examples.items()}
        if wrong := [key for key, text in examples.items() if not re.fullmatch(r"[a-z]\w*", key) or not text]:
            raise ValueError(f"params is {{a name in small letters: the words that were said}}. Wrong: {', '.join(wrong)}")
        steps, before = [], {}
        for number, (tool, given, made) in enumerate(calls, 1):
            given = with_names(given, examples)
            asked = {}
            for one, things in before.items():  # what an earlier step made is asked for, so it fits in another module, too
                asked |= {str(things[what]): f"{one}.{what}" for what in ("code", "name", "tag", "area") if len(str(things.get(what) or "")) > 2}
            given = each_text(given, lambda text: "{" + asked[text] + "}" if text in asked else text)
            steps.append({"tool": tool, "with": given, **({"as": f"step{number}"} if made else {})})
            if made:
                before[f"step{number}"] = made
        used = {f"{one}" for step in steps for one, what in asked_in(step["with"]) if what}
        steps = [{key: value for key, value in step.items() if key != "as" or value in used} for step in steps]
        if unused := sorted(set(examples) - {one for step in steps for one, what in asked_in(step["with"]) if not what}):
            raise ValueError(f"The words of {', '.join(unused)} were not said in these calls: {', '.join(repr(examples[one]) for one in unused)}. Nothing was saved.")
        script = {"name": name, "about": " ".join(about.split()), "needs": examples, "made_with": made_with, "steps": steps}
        if found := private(script):
            raise ValueError(f"A script is there to be passed on, and this one holds {' and '.join(found)}. Make it a name with params, or leave that call out. Nothing was saved.")
        if wrong := in_order(script):
            raise ValueError(f"It would not be in order: {'; '.join(wrong)}. Nothing was saved.")
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / f"{name}.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(script, indent=1, ensure_ascii=False), "utf-8")
        temp.replace(path)
        self.know(script)
        return script


def told(script):
    """One line for whoever chooses"""
    return f"- {script['name']}({', '.join(script.get('needs') or {})}): {script.get('about') or 'no word about it'} [script, {len(script['steps'])} steps]"


def in_words(tool, given):
    """A call, short enough to read"""
    text = ", ".join(f"{key}={json.dumps(value, ensure_ascii=False)}" for key, value in given.items())
    return f"{tool}({text if len(text) < 400 else text[:397] + '...'})"


def made_by(before, after, load, said=""):
    """What a step made, from the module's files before and after it -> {name, code, tag, area, x, y}, as far as there is such a thing. load: reads one of them. A new area counts most, then the
    blueprint that the answer names (said: it may have been there already, just the same), then a new one, then what was placed"""
    text = lambda value: str(next(iter(getattr(value, "entries", {}).values()), value if isinstance(value, str) else "")).strip()
    named = {code.lower() for code in re.findall(r"\bblueprint (\w+)", said)}
    changed = [name for name, data in after.items() if before.get(name) != data or name[:-4] in named and name[-4:-2] == ".u"]
    out = {}
    for name in sorted(changed, key=lambda one: (one[:-4] not in named, one in before)):
        if name.endswith(".are") and name not in before:
            return {"name": text(load(after[name]).get("Name")), "code": name[:-4], "area": name[:-4], "tag": str(load(after[name]).get("Tag") or "")}
        if name[-4:] in (".utc", ".utp", ".uti", ".utd", ".utm", ".utw", ".ute", ".uts", ".utt") and not out:
            fields = load(after[name])
            title = " ".join(filter(None, (text(fields.get(key)) for key in ("FirstName", "LastName")))) or text(fields.get("LocName")) or text(fields.get("LocalizedName"))
            out = {"name": title, "code": name[:-4], "tag": str(fields.get("Tag") or "")}
    for name in changed:
        if name.endswith(".git"):
            rows = lambda files: [row for key, value in (load(files[name]) if name in files else {}).items() if isinstance(value, list) and key != "VarTable" for row in value]
            old = [repr(row) for row in rows(before)]
            for row in rows(after):
                if repr(row) in old:
                    old.remove(repr(row))
                    continue
                code = str(row.get("TemplateResRef") or row.get("ResRef") or "").lower()
                if out and out["code"].lower() != code:
                    continue
                x, y = (next((row[key] for key in keys if key in row), None) for keys in (("XPosition", "X"), ("YPosition", "Y")))
                title = " ".join(filter(None, (text(row.get(key)) for key in ("FirstName", "LastName")))) or text(row.get("LocName")) or text(row.get("LocalizedName"))
                out = {"name": title or code, "code": code, "tag": str(row.get("Tag") or ""), **out, "area": name[:-4], **({"x": round(float(x), 1), "y": round(float(y), 1)} if x is not None and y is not None else {})}
                return out
    return {key: value for key, value in out.items() if value not in ("", None)}
