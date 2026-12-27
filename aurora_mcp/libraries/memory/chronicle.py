"""The story of a module: what was wished, made and decided in it, over all talks. One text file for each module, workspace/projects/NAME.md, which its user may read and change by hand:

    # harbor
    ## Decided
    - the cellar comes later
    ## Made
    ### 2026-12-25 13:04 "a dining hall with the king and his loyal servants"
    (claude-code, fast mode)
    - Royal Hall, a new area: a royal dining hall for a king
    - King Aldric, in Royal Hall: a king in a purple robe who sits on the throne

Lines are only put in or taken out, so whatever else the user writes there stays as it is, and is found by its words, too. The file never leaves this computer."""
import os
import re
import time
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import allowed
import parcel
import shelf
from naming import singular
from shelf import LOOSE, bench

PAUSE = 1800   # seconds without a step: what comes then is another wish, if nobody said which one it is
OPENING, WHOLE = 600, 2400  # characters that a talk hears when the module is opened, and when it asks for all
DECIDED, MADE = "Decided", "Made"
INTRO = "What was wished, made and decided in this module. The agents that build in it keep this, and whoever opens it next, Claude or a local agent, hears the newest of it. It is yours: change or take out what you like."
HEAD = re.compile(r'^###\s+(\d{4})-(\d\d)-(\d\d)(?:\s+(\d\d:\d\d))?\s*(?:"(.*)")?\s*$')
WISH = re.compile(r"^(?:the |their |my |user'?s? )*wish\b(?: was| is)?\s*[:=-]?\s*(.+)$", re.I)
FORGET = re.compile(r"^(?:please )?(?:forget|remove|drop|delete|no longer|not any ?more)\b[\s:,]*(?:about |that |the line about )*(.*)$", re.I)
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SMALL = set("a an the of in on and or with to for is are be it its that this at by from but as very some was were who which what we i my our there here did do does made make then has have had".split())
# What of a call is no part of the wish: names of files, places and settings
ASIDE = {"area", "to_area", "next_to", "hak", "code", "script", "tag", "to_tag", "user_said", "tileset", "name", "speaker", "copy_of", "facing", "around", "as_", "kind", "resref", "look_from"}
KINDS = {"new_area": "a new area", "write_conversation": "what they say", "link_areas": "linked", "edit_blueprint": "changed", "set_properties": "changed", "change_script": "script changed", "make_script": "a script",
         "write_script": "a script", "run_skill": "a script of steps", "shape_terrain": "the ground", "furnish": "furnished", "install_custom_content": "taken over", "store": "taken over", "add_haks": "haks", "change_2da": "a table"}
newest = {}  # {module: (what the last step belongs to, when it came)}
coming = {}  # {module: the user's words for what is made next}


class Wish(NamedTuple):
    when: str      # "Dec 25"
    clock: str
    words: str     # the user's, or ""
    lines: list


# ---- the file ----------------------------------------------------------------------------------------------------------------------
def path_of(module):
    name = Path(str(module)).name.removesuffix(".mod").removesuffix("_agent")
    return allowed.WORKSPACE / "projects" / f"{re.sub(r'[^A-Za-z0-9 _.-]', '_', name)}.md"


def read(module):
    try:
        return path_of(module).read_text("utf-8")
    except (OSError, UnicodeError):
        return ""


def written(module, text):
    path = path_of(module)
    path.parent.mkdir(parents=True, exist_ok=True)
    half = path.with_name(f"{path.name}.partial")  # so that nobody ever reads half of it
    half.write_text(text, "utf-8", newline="\n")
    os.replace(half, path)


def parts(text):
    """-> ([what was decided], [Wish], the oldest first, [what else the user wrote there])"""
    decided, wishes, own, where = [], [], [], None
    for line in text.splitlines():
        if line.startswith("## "):
            where = line[3:].strip().lower()
        elif hit := HEAD.match(line):
            wishes.append(Wish(f"{MONTHS[(int(hit[2]) - 1) % 12]} {int(hit[3])}", hit[4] or "", hit[5] or "", []))
        elif line.startswith("- ") and line[2:].strip():
            if where == MADE.lower() and wishes:
                wishes[-1].lines.append(line[2:].strip())
            elif where == DECIDED.lower():
                decided.append(line[2:].strip())
            elif where is not None:
                own.append(line[2:].strip())
        elif line.strip() and where not in (None, MADE.lower()):
            own.append(line.strip())
    return decided, wishes, own


def put_in(text, section, lines, name="module"):
    """The text with these lines at the end of that section. All else in it stays as it is"""
    rows = (text.strip("\n") or f"# {name}\n{INTRO}").split("\n")
    heads = [n for n, row in enumerate(rows) if row.startswith("## ")]
    at = next((n for n in heads if rows[n][3:].strip().lower() == section.lower()), None)
    if at is None:
        before = next((n for n in heads if rows[n][3:].strip().lower() == MADE.lower()), None) if section == DECIDED else None
        new = ["", f"## {section}", *lines]
        return "\n".join([*rows, *new] if before is None else [*rows[:before], *new[1:], "", *rows[before:]]) + "\n"
    end = next((n for n in heads if n > at), len(rows))
    while end > at + 1 and not rows[end - 1].strip():
        end -= 1
    return "\n".join([*rows[:end], *lines, *rows[end:]]) + "\n"


# ---- what was made -------------------------------------------------------------------------------------------------------------------
def short(text, most=160):
    text = " ".join(str(text).split())
    return text if len(text) <= most else text[:most - 3].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def words_of(given):
    """What was asked for in a call, in its own words"""
    if isinstance(things := given.get("things"), list):
        many = Counter()
        for thing in things:
            if isinstance(thing, dict):
                count = thing.get("many") or thing.get("count") or 1
                many[str(thing.get("what") or "")] += count if isinstance(count, int) else 1
        return ", ".join(f"{count} x {what}" if count > 1 else what for what, count in many.items() if what)
    texts = [" ".join(value.split()) for key, value in given.items() if key not in ASIDE and isinstance(value, str) and re.search(r"[^\W\d_]{3}", value)]
    texts += [", ".join(map(str, value)) for key, value in given.items() if key in ("buildings", "rooms", "lines", "wears", "haks") and isinstance(value, list) and value and all(isinstance(one, str) for one in value)]
    return "; ".join(dict.fromkeys(texts))


def title_of(area):
    """The name of an area that people see"""
    data = bench.own_files().get(f"{area}.are")
    return parcel.title(data) or area if data else area


def called_there(tool, words):
    """What its library calls that which a tool makes, by the words that it was made with: "traps" for grade(.., "one more trap before the crypt"). Its name where it has another word for it, "" for a tool that makes one thing"""
    library = next((one for one in shelf.SHELF.values() if any(each.do.__name__ == tool for each in one.tools)), None)
    those = [part for part in (library.parts if library else ()) if re.match(rf"{tool}\b", str(part[2]))]
    more = f"{words} . {re.sub(r'(?<=\w)(?!\w)', 's', words)}"  # "one more trap" is about traps
    return " and ".join(part[0] for part in those if len(those) == 1 or re.search(part[1], more, re.I)) or (library.name if those else "")


def line_of(step):
    """One step in one line: "King Aldric, in Royal Hall: a king in a purple robe who sits on the throne", "traps, in Old Mine: two before the crypt" """
    given, kind, words = step.given, KINDS.get(step.tool, ""), words_of(step.given)
    area = title_of(str(step.what.get("area") or given.get("area") or ""))
    if step.tool == "place":
        head = f"In {area}"
    elif step.tool == "link_areas":
        head, kind = area, f"linked with {title_of(str(given['to_area']))}" if given.get("to_area") else kind
    elif step.tool in ("furnish", "shape_terrain"):
        head = area
    else:  # what a chest got is loot, and neither "Chest" nor "grade"
        head = called_there(step.tool, words) or str(step.what.get("name") or given.get("name") or given.get("speaker") or given.get("title") or step.what.get("code") or "")
        if not head and (named := re.match(r"([A-Z][\w' -]{1,40}): (?=\S)", words)):  # make_rule("Ice Burst: a ball of blue fire")
            head, kind = named[1], re.sub(r"^make |^", "a ", step.tool.replace("_", " "), count=1)
        head = head or step.tool.replace("_", " ")
        words = re.sub(rf"^{re.escape(head)}\s*:\s+", "", words)  # who has a name in front of the words is not named twice
        head += f", in {area}" if area and area != head and step.tool != "new_area" else ""
    words = short(words, 200)
    return f"{head}{f', {kind}' if kind else ''}{f': {words}' if words and words != head else ''}"


def quoted(words):
    return short(words, 300).replace('"', "'")


def made(step):
    """shelf.MADE: this step is in the open module now"""
    if not (module := bench.its_module()):
        return
    name, now, text = path_of(module).stem, time.time(), read(module)
    of, when = newest.get(name, (None, 0))
    what = step.preview or (step.wishes[0] if step.wishes else 0)
    lines = []
    if of is None or of != what or now - when > PAUSE:
        words = coming.pop(name, "") or (step.wishes[0] if step.wishes else "")
        about = ", ".join(filter(None, (step.who, "fast mode" if step.quick else "")))
        lines = ["", f"### {time.strftime('%Y-%m-%d %H:%M', time.localtime(now))}" + (f' "{quoted(words)}"' if words else ""), *([f"({about})"] if about else [])]
        lines += [f'- then they said: "{quoted(more)}"' for more in step.wishes[1:] if len(more.split()) > 2]
        lines += [f'- and to what they saw: "{quoted(step.yes)}"'] if len(step.yes.split()) > 3 and step.yes not in step.wishes else []
    newest[name] = what, now
    written(module, put_in(text, MADE, [*lines, f"- {line_of(step)}"], name))


# ---- what the user said -------------------------------------------------------------------------------------------------------------------
def contents(text):
    """The words that say something, each as if there were only one of it"""
    return {singular(word) for word in re.findall(r"\w[\w'-]+", str(text).lower()) if word not in SMALL}


def fits(wanted, line):
    """How many of these words are in the line, also as the beginning of a longer one"""
    there = contents(line)
    return sum(any(word == one or len(word) > 3 and one.startswith(word) for one in there) for word in wanted)


def kept(module, words):
    """Keeps something that the user said -> what was done"""
    words, name = " ".join(words.split()), path_of(module).stem
    if hit := WISH.match(words):
        return wished(module, hit[1].strip(' "'))
    text = read(module)
    if (hit := FORGET.match(words)) and hit[1].strip():
        wanted, rows, inside, gone = contents(hit[1]), [], False, []
        for row in text.split("\n"):
            inside = row[3:].strip().lower() == DECIDED.lower() if row.startswith("## ") else inside
            if inside and row.startswith("- ") and wanted and fits(wanted, row) == len(wanted):
                gone.append(row[2:])
            else:
                rows.append(row)
        if not gone:
            return f"Nothing that was decided says {hit[1].strip()!r}. Decided is: {'; '.join(parts(text)[0]) or 'nothing yet'}."
        written(module, "\n".join(rows))
        return f"Forgotten: {'; '.join(gone)}."
    if any(line.lower() == words.lower() for line in parts(text)[0]):
        return "That is kept already."
    written(module, put_in(text, DECIDED, [f"- {short(words, 300)}"], name))
    return f"Kept for this module, also for later talks: {short(words, 300)}"


def wished(module, words):
    """The user's own words stand above what was just made, or above what is made next"""
    name, text = path_of(module).stem, read(module)
    rows, (_, when) = text.split("\n"), newest.get(name, (None, 0))
    last = next((n for n in range(len(rows) - 1, -1, -1) if HEAD.match(rows[n])), None)
    if last is not None and time.time() - when < PAUSE and not HEAD.match(rows[last])[5]:
        rows[last] = f'{rows[last].rstrip()} "{quoted(words)}"'
        written(module, "\n".join(rows))
        return "Kept with what was made for it."
    coming[name] = words
    return "Kept: it will stand above what you make now."


# ---- what is told ------------------------------------------------------------------------------------------------------------------------
def names_in(wish):
    """What came of a wish, only the names"""
    names = [line.split(": ")[0] for line in wish.lines if not line.startswith(("then they said", "and to what they saw"))]
    names = [*dict.fromkeys(re.sub(r", (?:in .*|a new area|changed|furnished|what they say|the ground)$", "", name) for name in names)]
    return ", ".join(names[:5]) + (f" and {len(names) - 5} more" if len(names) > 5 else "")


def briefly(wish):
    said = f' "{short(wish.words, 90)}"' if wish.words else ""
    return f"{wish.when}{said}: {names_in(wish) or 'nothing was made'}"


def opened():
    """shelf.OPENED: the newest of it, in few characters"""
    module = bench.its_module()
    decided, wishes, _ = parts(read(module)) if module else ([], [], [])
    if not decided and not wishes:
        return ""
    out = ["What was done in this module before. story() tells all of it, story(\"cellar\") finds what is about the cellar."]
    room = OPENING - len(out[0])
    if decided:
        line = "Decided: " + "; ".join(short(one, 110) for one in reversed(decided))
        out.append(short(line, room * 2 // 3))
        room -= len(out[-1])
    for n, wish in enumerate(reversed(wishes)):
        line = briefly(wish)
        if n and len(line) > room:
            out.append(f"{len(wishes) - n} before that, since {wishes[0].when}")
            break
        out.append(short(line, max(room, 150)))
        room -= len(out[-1])
    return "\n".join(out)


def loose():
    """[what is still open], as the libraries see it: people who say nothing, doors that lead nowhere"""
    files = {**bench.own_files()}
    return [line for ends in LOOSE for line in ends(files)]


def told(module, ask=""):
    """All of it, the newest first, or only what is about these words"""
    text = read(module)
    decided, wishes, own = parts(text)
    if wanted := contents(ask):
        return found(ask, wanted, decided, wishes, own) or f"Nothing that was made or decided here is about {ask!r}. {told(module)}"
    out = [f"The story of {path_of(module).stem}, also in {path_of(module)}, where the user may change it."] if text else []
    out += ["Decided:", *(f"- {short(one, 200)}" for one in decided)] if decided else []
    out += ["The user's own notes:", *(f"- {short(one, 200)}" for one in own[:12])] if own else []
    if open_ends := loose():
        out += ["Still open:", *(f"- {line}" for line in open_ends[:6])]
    room = WHOLE - sum(map(len, out))
    for n, wish in enumerate(reversed(wishes)):
        rows = [headed(wish), *(f"- {short(line, 140)}" for line in wish.lines)]
        if n and sum(map(len, rows)) > room:
            rows = [briefly(wish)]
        if n and len(rows[0]) > room:
            out.append(f"{len(wishes) - n} more before that, since {wishes[0].when}. story(\"a word\") finds what is about it.")
            break
        out += rows
        room -= sum(map(len, rows))
    return "\n".join(out) if text or open_ends else "Nothing was made or decided in this module yet, as far as anybody wrote it down. inspect_module() tells what is in it."


def headed(wish):
    return f"{wish.when}{f' {wish.clock}' if wish.clock else ''}" + (f' "{wish.words}"' if wish.words else "") + ":"


def found(ask, wanted, decided, wishes, own):
    """The lines that have most of these words, each below its wish. If the wish itself has them, all that came of it -> text, or "" """
    hits = [(fits(wanted, line), n, line) for n, those in ((-2, decided), (-1, own)) for line in those]
    for n, wish in enumerate(wishes):
        hits += [(fits(wanted, wish.words), n, ""), *((fits(wanted, line), n, line) for line in wish.lines)]
    best = max((many for many, *_ in hits), default=0)
    by_wish = {}
    for many, n, line in hits:
        if many and many == best:
            by_wish.setdefault(n, []).append(line)
    out = []
    for n in sorted(by_wish, key=lambda n: (n >= 0, -n))[:8]:
        lines = by_wish[n] if n < 0 or "" not in by_wish[n] else wishes[n].lines
        out += [["Decided:", "The user's own notes:"][n] if n < 0 else headed(wishes[n]), *(f"- {short(line, 200)}" for line in lines[:12])]
    return "\n".join(out)[:WHOLE]
