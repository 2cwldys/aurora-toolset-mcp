"""The variables and the scripts of somebody who reacts, in the fields of a creature. They lie over what this one has already: off() takes them away and leaves everything as it was, on() puts them there and
keeps each earlier script in a variable, which runs first. Part of the library "life": reacting.py understands the words, responding.py finds the places, scripts/au_react.nss acts in the game."""
import re

from nwn import gff

import reacting
from module_check import scripts_of, variables_of, with_variables

FIELDS = {"SEES": "ScriptOnNotice", "SPELL": "ScriptSpellAt", "ATTACKED": "ScriptAttacked", "HURT": "ScriptDamaged", "ROBBED": "ScriptDisturbed", "ROUND": "ScriptEndRound", "TALK": "ScriptDialogue", "DIES": "ScriptDeath"}  # as in main() of au_react
OWN = re.compile(r"AU_(?:REACTS|REACT_\d+|KEEP|FOOD|OPEN|CLOSED|SHOP|GO|WAIT|THERE|HOURS_\d+|(?:DO|AT|WHERE)_(?:R|H\d+)|WHERE)")
USUAL = ("", "nw_c2_default1", "x2_def_heartbeat")  # what au_life runs by itself
HARM = {"ATTACKED", "HURT", "SPELL"}


def script_of(entry, field):
    return str(entry.get(field) or "").lower()


def rows_of(values):
    """The reactions among some variables, in their order"""
    return [str(values[f"AU_REACT_{n}"]) for n in range(1, int(values.get("AU_REACTS") or 0) + 1) if f"AU_REACT_{n}" in values]


def numbered(rows):
    """The same as variables"""
    return {"AU_REACTS": len(rows), **{f"AU_REACT_{n}": row for n, row in enumerate(rows, 1)}} if rows else {}


def without_rows(values):
    return {name: value for name, value in values.items() if not re.fullmatch(r"AU_REACTS|AU_REACT_\d+", name)}


def events(values):
    """Which events of a creature these variables need: only those get another script"""
    rows, out = rows_of(values), set()
    heads = {word.removeprefix("not:") for row in rows for word in row.split(" | ")[0].split()}
    out |= {"SEES"} if heads & {"sees", "leaves"} else set()
    out |= HARM if heads & {"attacked", "attacker"} else set()
    out |= {"SPELL"} if "spell" in heads else set()
    out |= {"ROBBED"} if heads & {"robbed", "thief", "fed"} else set()
    out |= {"DIES"} if "dies" in heads else set()
    out |= {"TALK"} if "fed" in heads or "AU_OPEN" in values or "AU_SHOP" in values else set()
    if any("-> runs away" in row for row in rows):  # the game's own scripts for a fight rest then, and they stand in all of these
        out |= HARM | {"SEES", "ROUND"}
    return out


def beats(values):
    """Whether something of it happens with the heartbeat, in au_life"""
    return bool(rows_of(values)) or any(re.match(r"AU_(?:DO|HOURS)_", name) for name in values)


def off(entry):
    """Takes all of it from somebody -> the variables for on(). Each script is back where it was"""
    had = variables_of(entry)
    for name, field in FIELDS.items():
        if script_of(entry, field) == "au_react":
            entry[field] = gff.ResRef(str(had.get(f"AU_NEXT_{name}") or ""))
    held = {name: value for name, value in had.items() if OWN.fullmatch(name)}
    gone = {*held, *(f"AU_NEXT_{name}" for name in FIELDS)}
    if script_of(entry, "ScriptHeartbeat") == "au_life" and "AU_DO" not in had:  # nothing but reactions needed that one
        entry["ScriptHeartbeat"] = gff.ResRef(str(had.get("AU_NEXT") or USUAL[1]))
        gone.add("AU_NEXT")
    with_variables(entry, {}, lambda name: name in gone)
    return held


def on(entry, values):
    """Gives somebody these variables, and the scripts they need"""
    values = dict(values)
    for name in sorted(events(values)):
        field = FIELDS[name]
        if had := script_of(entry, field):
            values[f"AU_NEXT_{name}"] = had
        entry[field] = gff.ResRef("au_react")
    if beats(values) and (had := script_of(entry, "ScriptHeartbeat")) != "au_life":
        if had not in USUAL:
            values["AU_NEXT"] = had
        entry["ScriptHeartbeat"] = gff.ResRef("au_life")
    if values:
        with_variables(entry, values)


def watched(entry, tags):
    """The script and the variables of a chest that these tags watch, or none any more. The script that stood there runs first. One of another library that came in front of it later stays there"""
    those, keeps = scripts_of(entry, "OnOpen"), {}
    if tags and "au_react" not in those:
        entry["OnOpen"], keeps = gff.ResRef("au_react"), {"AU_NEXT_OPENED": those[0] if those else None}
    elif not tags and those[:1] == ["au_react"]:
        entry["OnOpen"], keeps = gff.ResRef(those[1] if len(those) > 1 else ""), {"AU_NEXT_OPENED": None}
    with_variables(entry, keeps | {f"AU_WATCH_{n}": tag for n, tag in enumerate(tags, 1)}, lambda name: re.fullmatch(r"AU_WATCH_\d+", name))


def scripts(entry):
    """Those of this library that somebody needs"""
    used = {script_of(entry, field) for field in ("ScriptHeartbeat", *FIELDS.values())}
    return {name for name in used if name in ("au_life", "au_react", "au_talk")} | ({"au_react"} if "au_life" in used and variables_of(entry).get("AU_REACTS") else set())


# ---- in words -------------------------------------------------------------------------------------------
def clock(hour):
    return f"{int(hour) % 24}:00"


def span(hours):
    first, _, last = str(hours).partition("-")
    return f"{clock(first)} to {clock(last)}"


def tells(entry):
    """scenes.TELLS, and what an answer says: [(when, what)] of the reactions of somebody"""
    had = variables_of(entry)
    out = [reacting.in_words(row) for row in rows_of(had)]
    if had.get("AU_KEEP"):
        out.append(("Remembers players", "for ever"))
    if had.get("AU_DO") in ("follow", "lead"):
        out.append(("Follows" if had["AU_DO"] == "follow" else "Leads players to", str(had.get("AU_WHERE") or had.get("AU_AT") or "")))
    said = lambda end: f"{had.get(f'AU_DO_{end}')} {had.get(f'AU_WHERE_{end}') or ''}".strip()
    if had.get("AU_DO_R"):
        out.append(("While it rains", said("R")))
    n = 1
    while had.get(f"AU_HOURS_{n}"):
        out.append((f"From {span(had[f'AU_HOURS_{n}'])}", said(f"H{n}")))
        n += 1
    if had.get("AU_OPEN"):
        out.append(("Shop open", f"from {span(had['AU_OPEN'])}"))
    return out


def seen(entry, line):
    """shelf.Life.seen: somebody who is only shown gets what tells() reads"""
    reacts, values = reacting.opened(line)[1], {}
    if not reacts:
        return
    values |= numbered(reacting.joined(rows_of(variables_of(entry)), reacts.rows, reacts.stops)) | ({"AU_KEEP": 1} if reacts.keeps == "ever" else {}) | ({"AU_OPEN": reacts.shop} if reacts.shop else {})
    if reacts.does:
        values |= {"AU_DO": reacts.does[0], "AU_WHERE": reacts.does[2]}
    n = 0
    for hours, do, how, what in reacts.times:
        n += hours != "rain"
        end = "R" if hours == "rain" else f"H{n}"
        values |= {f"AU_DO_{end}": do, f"AU_WHERE_{end}": where(how, what)} | ({} if end == "R" else {f"AU_HOURS_{n}": hours})
    with_variables(entry, values, lambda name: name == "AU_REACTS" or name.startswith("AU_REACT_"))


def where(how, what):
    return what if what in ("inside", "home") else f"in {what}" if what == reacting.SWAP else f"{how or 'at'} the {what}" if what else "where it stands"
