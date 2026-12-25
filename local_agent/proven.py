"""What local models have proven they can use: each tool and each library of the server, counted from the talks that trials.py keeps. Nobody writes anything down by hand, so what is added later
stands in the list by itself, as not proven yet.

    runtime\\python.exe local_agent\\trials.py proven              from the talks on this computer
    runtime\\python.exe local_agent\\trials.py proven FOLDER ...   from those in other folders

Proven: a local model called it, it worked, and all checks of that wish were right afterwards. They look at what the wish asked for, so it is no promise about everything that a tool can do."""
import asyncio
import json
import re
from pathlib import Path
from typing import NamedTuple

import footprint
from module_check import read_module

MAKER = re.compile(r"\| ([a-z]\w*) \d[\d.]* \| \d{4}-")  # in the line of footprint.py: whose work it is
STATES = "proven", "worked, but not all of the wish was right", "called, never worked", "not proven yet", "can't be proven yet, for its work leaves no line in a module"


class Wish(NamedTuple):
    trial: str
    model: str
    day: str
    words: str
    worked: set     # tools that did what they were called for
    failed: set     # tools that only gave errors
    libraries: set  # that did something in a call that worked, or whose work is in the saved module
    right: dict     # {check: bool}


def made_by(old, new):
    """The libraries that made something in a module since it was saved the last time. old, new: {file: bytes}"""
    return {hit[1] for name, data in new.items() if old.get(name) != data and (hit := MAKER.search(footprint.found(data)))}


def files_of(path):
    try:
        return read_module(path, tries=1) if path.is_file() else {}
    except RuntimeError:  # a run that was cut off may leave half a file
        return {}


def wishes_of(talk):
    """The wishes of a kept talk that were judged. One that was broken off proves nothing, neither way"""
    day, _, trial, model = (talk.parent.name.split("_", 3) + ["", "", ""])[:4]
    words, calls, by, number = "", [], set(), 0
    for line in talk.read_text("utf-8", "replace").splitlines():
        try:
            said = json.loads(line)
        except ValueError:  # the last line of a run that was cut off
            continue
        if "wish" in said:
            words, calls, by = said["wish"], [], set()
        elif "call" in said:
            calls.append((said["call"], bool(said.get("fine"))))
            by |= {str(one).split()[0] for one in said.get("by", ()) if said.get("fine")}  # "rooms 1.0"
        elif "right" in said:
            number += 1
            theirs = said["libraries"] if "libraries" in said else made_by(*(files_of(talk.with_name(f"{n}.mod")) for n in (number - 1, number)))  # talks from before it was written down
            worked = {name for name, fine in calls if fine}
            yield Wish(trial, model, f"{day[:4]}-{day[4:6]}-{day[6:8]}", words, worked, {name for name, _ in calls} - worked, by | set(theirs), said["right"])


def judged(name, wishes, library=False, silent=()):
    """-> (which of STATES, the wish that shows it, in how many wishes it worked, in how many of those everything was right)"""
    used = [one for one in wishes if name in (one.libraries if library else one.worked)]
    good = [one for one in used if one.right and all(one.right.values())]
    if good:
        return 0, good[-1], len(used), len(good)
    if used:
        return 1, max(used, key=lambda one: sum(one.right.values()) / max(1, len(one.right))), len(used), 0
    failed = [one for one in wishes if not library and name in one.failed]
    return (2, failed[-1], 0, 0) if failed else (4 if library and name in silent else 3, None, 0, 0)


def row(kind, name, state):
    number, one, used, good = state
    if not one:
        return f"| {kind} {name} | {STATES[number]} | | | |"
    missed, words = [check for check, fine in one.right.items() if not fine], one.words if len(one.words) < 90 else one.words[:87] + "..."
    return (f"| {kind} {name} | {STATES[number]}{': ' + ', '.join(missed) + ' missing' if number == 1 and missed else ''} | {good} of {used} | {one.model}, {one.day} | "
            f"{one.trial}: {words.replace('|', '/')} |")


def table(tools, libraries, wishes, silent=()):
    """The list for people. tools: {its name: the library it comes from, or ""}, libraries: their names, silent: those whose work nobody can see in a module"""
    wishes = sorted(wishes, key=lambda one: one.day)
    rows = [(one, "library", one, judged(one, wishes, True, silent)) for one in libraries] + [(library, "tool", name, judged(name, wishes)) for name, library in tools.items()]
    rows.sort(key=lambda one: (not one[0], one[0], one[1] != "library", one[3][0], one[2]))  # each library with its tools, then what the engine itself has
    lines = ["| What | State | All right in | Shown by | With the wish |", "|---|---|---|---|---|", *(row(*one[1:]) for one in rows), ""]
    for kind, title in (("tool", "Tools"), ("library", "Libraries")):
        some = [sum(one[3][0] == state for one in rows if one[1] == kind) for state in range(len(STATES))]
        lines.append(f"{title}: {some[0]} of {sum(some)} proven, {some[1]} worked in a wish that wasn't all right, {some[2]} never worked, {some[3]} not proven yet"
                     + (f", {some[4]} can't be proven yet." if some[4] else "."))
    return "\n".join([*lines, f"From {len(wishes)} judged wishes, built by {', '.join(sorted({one.model for one in wishes})) or 'no model yet'}."])


def main(folders):
    import aurora_mcp  # only here: it opens all libraries
    import shelf
    theirs = {tool.do.__name__: library.name for library in shelf.SHELF.values() for tool in library.tools}
    tools = {tool.name: theirs.get(tool.name, "") for tool in asyncio.run(aurora_mcp.mcp.list_tools())}
    lines = {*theirs.values(), *(shelf.of(do).name for do in (*(one.made for one in shelf.MAKERS), *(one.before for one in shelf.GIVERS if one.before)) if shelf.of(do))}  # around these the engine calls footprint.by
    print(table(tools, [*shelf.SHELF], [wish for folder in folders for talk in sorted(Path(folder).glob("*/talk.jsonl")) for wish in wishes_of(talk)], {*shelf.SHELF} - lines))
    return 0
