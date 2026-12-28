"""What lies in a chest by chance, or what somebody leaves behind who dies: a list of items with how often each comes, how many are drawn, in how many of a hundred cases, gold, and after how many minutes a chest
that was emptied is filled again. Aurora has a window for such a list, the Item Generator Editor, and the game never did anything with it. Here a script draws (scripts/au_bychance), and all that it goes by are
variables of the thing itself, which anybody can read and change in every toolset. What stood in the event before still runs. Engine"""
import re
from pathlib import Path

import fieldbook
import module_check
from module_check import in_front, scripts_of, taken_out, variables_of, with_variables
from nwn import gff

CALLED = ("bychance", "itemsbychance", "randomitems", "itemgenerator")
SCRIPTS, SCRIPT = Path(__file__).with_name("scripts"), "au_bychance"
KEEPS = {"OnOpen": "AU_CHANCE_OPEN", "OnDeath": "AU_CHANCE_DEATH", "ScriptDeath": "AU_CHANCE_DEATH"}
EVENTS = {"placeable": ("OnOpen", "OnDeath"), "creature": ("ScriptDeath",)}
ITEMS, MANY, IN, GOLD, AGAIN = (f"AU_CHANCE_{name}" for name in ("ITEMS", "MANY", "IN", "GOLD", "AGAIN"))
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
MOST = {"many": 10, "in": 100, "gold": 100000, "again": 1440, "often": 20, "items": 60}
SAYS = {  # what stands beside the items, and in which words
    "many": re.compile(rf"(?:^|[;,])\s*(?P<n>\d+|{'|'.join(NUMBERS)})\s+(?:items?\s+)?(?:of|from)\b(?:\s+(?:them|these))?\s*:?", re.I),
    "in": re.compile(r"[;,]?\s*\b(?:in|at|with)\s+(?P<n>\d+)\s*(?:%|percent)(?:\s+of (?:the|all) cases)?", re.I),
    "gold": re.compile(r"[;,]?\s*(?:and\s+)?\b(?:up to|at most)\s+(?P<n>\d+)\s+gold(?: pieces| coins)?\b", re.I),
    "again": re.compile(r"[;,]?\s*(?:(?:filled|full)\s+)?\bagain\s+(?:after|every)\s+(?P<n>\d+)\s*min(?:ute)?s?\b", re.I)}
module_check.CHAINS.append({SCRIPT: KEEPS})
module_check.NAMES[ITEMS] = "uti"


def understood(said, on):
    """"2 of: Ruby x3, Healing Potion; in 50 %; up to 100 gold; again after 20 minutes" -> {"items": [(file name, how often)], "many", "in", "gold", "again"}, or None for "none" """
    text = str(said or "").strip()
    if text.lower() in fieldbook.NOTHING:
        return None
    out = {"many": 1, "in": 100, "gold": 0, "again": 0}
    for name, form in SAYS.items():
        if hit := form.search(text):
            out[name], text = int(NUMBERS.get(hit["n"].lower(), hit["n"]) if name == "many" else hit["n"]), f"{text[:hit.start()]};{text[hit.end():]}"
            if not (0 if name in ("gold", "again") else 1) <= out[name] <= MOST[name]:
                raise ValueError(f"{hit[0].strip(' ;,')}: at most {MOST[name]}, and at least 1")
    often = {}
    for code, _, many, _ in fieldbook.things_in(text, on):
        often[code] = often.get(code, 0) + many
    if many := next((many for many in often.values() if many > MOST["often"]), 0):
        raise ValueError(f"x{many} says how often it comes beside the others: at most {MOST['often']}")
    if len(often) > MOST["items"]:
        raise ValueError(f"{len(often)} different items: at most {MOST['items']}")
    if not often and not out["gold"]:
        raise ValueError('it needs items, such as "2 of: Ruby x3, Healing Potion; up to 100 gold". "none" takes it all off')
    return out | {"items": [*often.items()]}


def now(fields, on):
    """What a window shows -> {"items": [[file name, its name, how often]], "many", "in", "gold", "again": minutes}, or None"""
    has = {name: value for name, value in variables_of(fields).items() if isinstance(value, str if name == ITEMS else int)}  # as the script reads them: where a text or 2.5 stands it finds no whole number
    codes = has.get(ITEMS, "").lower().split()
    if not codes and not has.get(GOLD):
        return None
    names = fieldbook.by_name({*codes}, "item", on)
    return {"items": [[code, names[code], codes.count(code)] for code in dict.fromkeys(codes)], "many": max(1, has.get(MANY, 1)), "in": has.get(IN) or 100, "gold": has.get(GOLD, 0), "again": round(has.get(AGAIN, 0) / 60)}


def told(its):
    """The same in words, as understood() takes them"""
    if not its:
        return "none"
    things = ", ".join(f"{name}{f' x{often}' if often > 1 else ''}" for _, name, often in its["items"])
    return "; ".join(filter(None, (f"{its['many']} of: {things}" if things else "", f"in {its['in']} %" if things and its["in"] < 100 else "", f"up to {its['gold']} gold" if its["gold"] else "", f"again after {its['again']} minutes" if its["again"] else "")))


def put(kind, entry, title, said, on):
    """Hangs it on somebody or something in an area -> ({file: its bytes} that the module needs for it, [what to say])"""
    if kind not in EVENTS:
        raise ValueError(f"Items by chance lie in chests and with people, not in a {kind}. Nothing was changed.")
    try:
        wish = understood(said, on)
    except ValueError as err:
        raise ValueError(f"By Chance = {said!r}: {str(err).removesuffix('.').removesuffix('. Nothing was changed')}. Nothing was changed.") from None
    if not wish:
        was = [event for event in EVENTS[kind] if taken_out(entry, event, SCRIPT)]
        with_variables(entry, dict.fromkeys((ITEMS, MANY, IN, GOLD, AGAIN)))
        return {}, [f"Nothing lies in {title} by chance any more" if was else f"Nothing lies in {title} by chance"]
    notes = []
    if wish["again"] and kind == "creature":
        raise ValueError(f"{title} dies only once, so nothing comes again. Leave out \"again after\". Nothing was changed.")
    if kind == "placeable" and (not entry.get("HasInventory") or entry.get("Static") or not entry.get("Useable")):
        entry |= {"HasInventory": gff.Byte(1), "Useable": gff.Byte(1), "Static": gff.Byte(0)}
        notes.append(f"{title} can be opened now")
    for event in EVENTS[kind]:
        in_front(entry, event, SCRIPT)
        if (others := [one for one in scripts_of(entry, event) if one != SCRIPT and not one.startswith(("nw_c2_", "x2_def_", "nw_ch_"))]) and event != "OnDeath":
            notes.append(f"LOOK: its script {others[0]} still runs, too. If that one fills it as well, there is more in it")
    with_variables(entry, {ITEMS: " ".join(code for code, often in wish["items"] for _ in range(often)) or None, MANY: wish["many"], IN: wish["in"] if wish["in"] < 100 else None, GOLD: wish["gold"] or None, AGAIN: wish["again"] * 60 or None})
    return {f"{SCRIPT}.{end}": (SCRIPTS / f"{SCRIPT}.{end}").read_bytes() for end in ("nss", "ncs")}, [f"{'With' if kind == 'creature' else 'In'} {title} by chance: {told(now(entry, on))}", *notes]
