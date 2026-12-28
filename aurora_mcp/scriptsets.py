"""Sets of scripts: all that hangs on the events of a guard, a door or an area, kept once under a name and given to others with one step, in every module.

A set is a small .ini in workspace/script_sets, with the names of events that the original toolset uses for its own script sets. give() and keep() are two more settings of a window, see fieldbook.py.
A set holds the names of the scripts and not the scripts themselves: in a module that lacks one of them that is said, and it can be made there afterwards. Engine."""
import re

import allowed

CALLED = {"OnSpellCastAt": "OnSpellCast", "OnUsed": "OnUse", "OnAreaTransitionClick": "OnClick", "OnUnLock": "OnUnlock"}  # what the original toolset calls otherwise in such a file
NAME = re.compile(r"[\w' -]{1,40}")
LINE = re.compile(r"^[ \t]*(On\w+)[ \t]*=[ \t]*([^\r\n]*?)[ \t]*$", re.M | re.I)


def folder():
    return allowed.WORKSPACE / "script_sets"


def files():
    return sorted(folder().glob("*.ini"), key=lambda path: path.stem.lower()) if folder().is_dir() else []


def read(path):
    """{event: its script}"""
    return dict(LINE.findall(path.read_text("cp1252", "replace")))


def listed():
    """[(name, [name, what is in it])] for a list to choose from"""
    out = []
    for path in files():
        many = sum(1 for code in read(path).values() if code)
        out.append((path.stem, [path.stem, f"{many} script{'s' * (many != 1)}"]))
    return out


def found(name):
    return next((path for path in files() if path.stem.lower() == name.lower()), None)


def give(events, script, together):
    """-> how(): writes all events of this window that the set knows. script: how one of them is written. together: puts several fields into one answer"""
    its = {CALLED.get(label, label).lower(): (label, one.field) for label, one in events.items()}

    def how(said, on, fields, _):
        name = " ".join(str(said).split())
        if not (path := found(name)):
            raise ValueError(f"there is no set of scripts {name!r}. There are: {', '.join(one.stem for one in files()) or 'none so far'}")
        has = {event.lower(): (event, code) for event, code in read(path).items()}
        if not (both := [event for event in has if event in its]):
            raise ValueError(f"nothing in this set has an event that is there: it holds {', '.join(event for event, _ in has.values()) or 'none'}")
        if left := [event for low, (event, code) in has.items() if code and low not in its]:
            on.notes.append(f"Not taken over from {path.stem}, for there is no such event here: {', '.join(left)}.")
        return together({its[event][1]: script(has[event][1], on, fields, its[event][1]) for event in both})
    how.turn = 0  # before a single event that is named beside it, so that one counts
    return how


def keep(events, together):
    """-> how(): keeps what hangs on these events. In the module nothing changes"""
    def how(said, on, fields, _):
        name = " ".join(str(said).split())
        if not name:  # the box was emptied again, and that is how the window shows it
            return together()
        if not NAME.fullmatch(name):
            raise ValueError("a set is called by letters, digits and spaces, 40 at most")
        has = {CALLED.get(label, label): str(fields.get(one.field) or "") for label, one in events.items()}
        if not any(has.values()):
            raise ValueError("no script hangs here, so there is nothing to keep")
        text = "\n".join(["[ResRefs]", *(f"{event}={code}" for event, code in has.items()), ""])
        if there := found(name):
            if read(there) != has:  # what is shown first and made afterwards comes twice
                raise ValueError(f"there is a set {there.stem} already, workspace/script_sets/{there.name}, and it was not written over. Take another name")
        else:
            folder().mkdir(parents=True, exist_ok=True)
            (folder() / f"{name}.ini").write_text(text, "cp1252")
        on.notes.append(f"Kept as the set of scripts {name}. It can be given to others, in every module.")
        return together()
    how.turn = 2  # after all that is set together with it
    return how
