"""Chests that keep what players put in: makes one of a chest that stands in an area, reads it back, and makes it a plain chest again. chestwords.py understands the sentence, scripts/au_chest.nss does it in the game. All of it are
a few variables of the chest and the script at three of its events"""
import re
from pathlib import Path

from nwn import gff

import chestwords
import questing
import whole
from chestwords import Rule
from dying import people_and_things
from module_check import variables_of, with_variables

SCRIPT = "au_chest"
SCRIPTS = Path(__file__).with_name("scripts")
EVENTS = ("OnOpen", "OnClosed", "OnInvDisturbed")
MARKS = {"HasInventory": 1, "Useable": 1, "Static": 0, "Plot": 1, "Locked": 0, "TrapFlag": 0}  # plot: whoever breaks it open would find nothing, and nobody would find a chest there any more
STANDS = "Nothing was changed."
SAID = {"": "What you put in here waits for you. Nobody else sees it.", "player": "What you put in here waits for you and for all of your other characters.", "all": "What lies in here belongs to everybody."}


def those(module, area=""):
    """[(area, its fields)] of all such chests"""
    return [(code, one) for code, kind, one in people_and_things(module) if kind == "thing" and int(variables_of(one).get("AU_CHEST", 0)) and area in ("", code)]


def plain(module, area):
    """The fields of all chests of an area that keep nothing yet"""
    return [one for one in module.git(area).get("Placeable List") or () if int(one.get("HasInventory", 0) or 0) and not int(variables_of(one).get("AU_CHEST", 0)) and re.search(rf"\b{chestwords.BOX}\b", questing.name_of(one), re.I)]


def rule_of(one):
    had = variables_of(one)
    return Rule(str(had.get("AU_CHEST_FOR", "")), int(had.get("AU_CHEST_MOST", Rule().most)), int(bool(had.get("AU_CHEST_NAME"))))


def script_files():
    return {f"{SCRIPT}.nss": (SCRIPTS / f"{SCRIPT}.nss").read_bytes().replace(b"\r\n", b"\n"), f"{SCRIPT}.ncs": (SCRIPTS / f"{SCRIPT}.ncs").read_bytes()}


def named(module, area):
    """A name under which no other chest keeps its things. It goes into the database, so a chest that has one keeps it"""
    taken = {str(variables_of(one).get("AU_CHEST_NAME", "")) for _, one in those(module)}
    return next(name for n in range(1, 1000) if (name := f"{area}_{n}") not in taken)


def laid(module, area, one, rule, called=""):
    """This chest keeps what is put in from now on. called: what players read above it"""
    module.git(area, changes=True)
    had = variables_of(one)
    if not int(had.get("AU_CHEST", 0)):  # what was there comes back when it is a plain chest again. A treasure that a script puts in would come anew each time and be kept
        was = [f"{field}={one.get(field, '')}" for field in EVENTS] + [f"{field}={int(one.get(field, 0) or 0)}" for field in MARKS]
        with_variables(one, {"AU_CHEST_WAS": " ".join(was)})
        for field in EVENTS:
            one[field] = gff.ResRef(SCRIPT)
        for field, value in MARKS.items():
            one[field] = gff.Byte(value)
    name = str(had.get("AU_CHEST_NAME", "")) or named(module, area) if rule.alone else None
    with_variables(one, {"AU_CHEST": 1, "AU_CHEST_FOR": rule.whose or None, "AU_CHEST_MOST": rule.most, "AU_CHEST_NAME": name})
    if called:
        one["LocName"], one["Description"] = whole.words(called), whole.words(SAID[rule.whose])


def off(module, area, one):
    module.git(area, changes=True)
    was = dict(part.split("=", 1) for part in str(variables_of(one).get("AU_CHEST_WAS", "")).split())
    for field in EVENTS:
        one[field] = gff.ResRef(was.get(field, ""))
    for field in MARKS:
        one[field] = gff.Byte(int(was.get(field, one.get(field, 0)) or 0))
    with_variables(one, {}, lambda name: name == "AU_CHEST" or re.fullmatch(r"AU_CHEST_\w+", name) is not None)


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def whose(rule):
    return {"": "each character finds only their own things in it", "player": "all characters of a player find the same things in it, and nobody else does", "all": "everybody finds the same things in it"}[rule.whose]


def told(module):
    lines, one_for_all = [], [one for _, one in those(module) if not rule_of(one).alone]
    for area, one in those(module):
        rule = rule_of(one)
        x, y = (float(one.get(axis, 0)) for axis in "XY")
        lines.append(f"- {questing.name_of(one)} in {module.titles[area]} at {x:.1f}, {y:.1f}: {whose(rule)}, up to {rule.most}.{' What lies there lies in no other chest.' if rule.alone else ''}")
        if lies := len(one.get("ItemList") or ()):
            lines.append(f"  STILL OPEN: {lies} {'thing lies' if lies == 1 else 'things lie'} in it from before. Whoever opens it first gets that.")
    if len(one_for_all) > 1:
        lines.append(f"- {'Both' if len(one_for_all) == 2 else f'These {len(one_for_all)}'} show the same things, so players find theirs at each of them. \"Each chest keeps its own things\" changes that.")
    return [f"{len(lines) and 'Chests that keep what players put in' or 'No chest keeps what players put in'}{', also after a restart:' if lines else '.'}", *lines, *([
        "- One player at a time: until they close it or walk away, it is locked for others. No bags, nothing cursed, and nothing that belongs to the plot: that goes back into the player's hands.",
        "- It is kept at each change and not only when somebody closes the chest, so nothing is lost if the server falls."] if lines else [])]


def looked_over(module):
    """[(area, what is wrong)]"""
    out = []
    for area, one in those(module):
        for event, what in zip(EVENTS, ("nobody finds their things in it", "what lies there stays for the next one", "what is put in is not kept at once"), strict=True):
            if str(one.get(event, "")).lower() != SCRIPT:
                out.append((area, f"{questing.name_of(one)} shall keep what players put in, but the script {SCRIPT} doesn't run at {event}: {what}"))
        if not int(one.get("HasInventory", 0) or 0) or not int(one.get("Useable", 0) or 0) or int(one.get("Static", 0) or 0):
            out.append((area, f"{questing.name_of(one)} shall keep what players put in, and nobody can open it: it has to be Useable and to have an inventory, and must not be Static"))
    return out
