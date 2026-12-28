"""Tools for persistent worlds that a module brings along itself: homes for rent, shops of players, chests that keep what is in them. ownparts.py reads from the scripts of the module what each of its blueprints is good for,
readyparts.py knows what such things are, partwords.py reads the sentence, partsetup.py sets them up, and partcheck.py finds what is set up wrong. A library that knows one such world better adds to readyparts.KITS.
Settlements that players run are ours, with scripts of our own: townwords.py reads the sentence, towns.py puts one into the module and changes it, townasked.py hears it in a whole wish. How such a town works was learned from Mithreas, see
CREDITS_SETTLEMENTS.txt"""
import re

import demands
import module_check
import partcheck
import partsetup
import partwords
import questing
import shelf
import tilesense
import townasked
import towns
import townwords
from shelf import Library, bench

here = Library(__file__, "1.1", "persistent worlds: settlements that players run, with votes, taxes, store fronts and homes, and the ready parts of the module's own scripts",
               words=r"\b(?:persistent\s+worlds?|PWs?|(?:home|house|room|quarter|apartment|shop|stall)s?\s+(?:for\s+rent|that\s+players?\s+(?:can\s+)?rent)|(?:storage|persistent)\s+chests?|ready\s+parts?|settlements?|store\s*fronts?|player[- ]run\s+(?:towns?|cit(?:y|ies)|villages?))\b",
               parts=[["a settlement that players run", r"\b(?:player[- ]run|starting\s+settlement|settlement\s+(?:with|that))\b", "use_ready_part(the user's words about it)"], ["homes, shops and storage for players", r"\b(?:for\s+rent|players?\s+(?:can\s+)?rent|(?:storage|persistent)\s+chests?|ready\s+parts?)\b", "use_ready_part(the user's words about it), if the module has such parts"]],
               needs=("campaigns", "doors", "gamescripts", "life", "shops"),
               tries=[("Millbrook is a settlement that players run, with a mayor, 5 % tax and two store fronts", {
                   "the script is there": lambda old, new: "au_town.ncs" in new.files,
                   "store fronts": lambda old, new: any(b"au_t_stall" in data for name, data in new.files.items() if name.endswith(".git"))})])
READY = re.compile(r"^\s*(?:please\s+)?(?:make|get|set\s+up|prepare)\s+(?:the\s+)?(?:area\s+)?(?P<area>.+?)\s+(?:ready|up)\b|^\s*(?:please\s+)?prepare\s+(?:the\s+)?(?:area\s+)?(?P<other>.+?)\s*$", re.I)
LOOK = re.compile(r"\b(?:look\s+(?:it\s+|them\s+|everything\s+)?over|look\s+over|check|what(?:'s|\s+is)\s+(?:wrong|missing|open)|is\s+(?:everything|anything|all)\b.*\b(?:right|wrong|set))\b", re.I)


def asks(given):
    what = given.get("what") or ""
    return bool(LOOK.search(what) or questing.ASKS.search(what) or townasked.ABOUT.search(what) and only_asks(what))


@here.tool(whole=True, takes=townasked.takes, doing="Sets up what a persistent world needs", looks=asks)
def use_ready_part(what: str) -> str:
    """Towns, homes.

    Towns that players run: "Millbrook becomes a settlement: a mayor, 10 % tax, two store fronts", then "the tax is 15 %", "how is it?", "take the settlement off". Ready parts that the module brings along, such as Gigaschatten's: "the door of the mill
    becomes a home for rent, 500 gold, 7 days", "what does this module have?", "look over what is set up"."""
    work, haks = bench.jobs(), tuple(bench.module_haks())
    module = partsetup.opened(questing.opened(work, haks))
    there = towns.keys(module)
    if LOOK.search(what):
        found = partcheck.looked_over(module) + [(partcheck.MUST, where, said) for where, said in towns.looked_over(module)]
        return "\n".join(f"{('Maybe', 'Maybe', 'Question', 'WRONG')[weight]}: {said}." for weight, _, said in found) or "Everything that is set up leads somewhere, gives something and has a number of its own. Whether it works in the game only a visit there shows."
    if is_about_a_town(module, there, what):
        return settle(work, haks, there, what)
    if questing.ASKS.search(what):
        return "\n".join([*partsetup.told(module, what), *(line for key in there for line in towns.told(module, key))])
    if (hit := READY.search(what)) and (code := partsetup.area_called(module, hit["area"] or hit["other"])):
        lines = partsetup.area_ready(module, code)
    else:
        names = {one.name for part in partsetup.ready(module.files).parts.values() for one in part.settings}
        lines = partsetup.laid(module, partwords.read(what, partsetup.area_names(module), tuple(names)))
    module.plan.drv.check.kept |= module.done()
    return "\n".join([*lines, *work.brought(module.plan, "")])


def remarks(files, haks, area, wish):
    """tilesense.REMARKS: what is set up wrong in this area"""
    return [(weight, what) for weight, where, what in partcheck.looked_over(partcheck.of_files(files, haks)) if where == area]


def loose(files):
    """shelf.LOOSE: what is set up wrong in the module"""
    return [what for weight, _, what in partcheck.looked_over(partcheck.of_files(files)) if weight == partcheck.MUST]


tilesense.REMARKS.append(remarks)
shelf.LOOSE.append(loose)


# ---- settlements that players run --------------------------------------------------------------------------------------------------
EXAMPLE = '"Millbrook becomes a settlement: a mayor, 10 % tax, two store fronts for 50 gold a week"'
FRONTS = (("stalls", "stall"), ("vaults", "vault"), ("boards", "board"), ("markets", "market"))
USUAL = {"stalls": 2, "vaults": 1, "boards": 1, "markets": 0}
GONE = {"stall": " Tell the user: if a player had rented it on a server that runs already, what lies there goes into their storage as soon as the week is over for which they paid.",
        "vault": " Tell the user: what players had put there is still theirs. Any other storage of any settlement gives it back."}
GO_THERE = re.compile(r"\bbanished\b[^.;]*\b(?:go|sent|land|find\s+themselves|wake\s+up)\b", re.I)


ELSEWHERE = re.compile(r"\b(?:in|of|for)\s+(?:the\s+)?([A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)*)")
LEADING = {"Mayor", "Council", "Councilor", "Bluff", "Perform"}


def only_asks(what):
    return bool(townwords.ASKS.search(what)) and not townwords.AWAY.search(what)


def is_about_a_town(module, there, what):
    """Whether a sentence means a settlement that players run, and not a ready part of the module: both know homes for rent"""
    if townasked.ABOUT.search(what) or townwords.AWAY.search(what) or townwords.founded(what)[0]:
        return True
    if any(re.search(rf"(?<!\w){re.escape(towns.name_of(module, key))}(?!\w)", what, re.I) for key in there):
        return True
    return bool(there) and not partsetup.ready(module.files).parts


def settle(work, haks, there, what):
    """A settlement is made, changed, told of or taken off -> what was done"""
    module = questing.opened(work, haks)
    hit = townasked.WHERE.match(what)  # "In Millbrook: a settlement with a mayor"
    area, what = (hit["area"], what[hit.end():]) if hit else ("", what)
    order = townwords.read(what)
    if only_asks(what):
        return "\n".join(line for key in there for line in towns.told(module, key)) or f"No settlement is run by players here yet. Say {EXAMPLE}. guide('towns') has all that can be said."
    key = town_meant(module, there, order, what, area)
    if townwords.AWAY.search(what):
        if not key:
            raise ValueError(f"Which one? {names(module, there)}. Nothing was changed.")
        name = towns.name_of(module, key)
        towns.off(module, key)
        return "\n".join([f"{name} is a place like any other again. What players had there stays in the database au_town of the server. Its people stay, too.", *brought_town(work, module)])
    said = bool(order.rules or order.homes or order.rent or order.clerk or order.more or any(getattr(order, kind) >= 0 for kind, _ in FRONTS))
    if not key and not order.found:
        if order.keeps >= 0 and not said:
            return "\n".join([towns.keeps(module, order.keeps), *brought_town(work, module)])
        raise ValueError(f"It isn't clear which settlement is meant. {names(module, there)}. Say it like this: {EXAMPLE}. Nothing was changed.")
    if not said and not order.found and order.keeps < 0 and not GO_THERE.search(what):
        raise ValueError(f"This says nothing about a settlement that can be made: {'; '.join(order.lost) or what}. guide('towns') has all that can be said. Nothing was changed.")
    lines, new = [], not key
    at = place_of(module, order, area) if new else (towns.areas_of(module, key) or [""])[0]
    clerk = clerk_meant(module, order, at, new)
    if isinstance(clerk, dict):
        lines.append(bench.first("make_person", **clerk))
        module = questing.opened(work, haks)
        clerk = questing.those_called(module, clerk["who"], at) or [(at, len(module.those(at)) - 1)]
    if new:
        name = order.name if order.name and not questing.area_called(module, order.name) else module.titles[at]
        key = towns.key_for(name, there)
        those, told = towns.begins(module, key, name, at)
        lines += [f"{name} is a settlement now: {', '.join(module.titles[one] for one in those)}.", *told]
        towns.written(module, key, townwords.Rules()._replace(**dict(order.rules)))
    elif order.rules:
        old = towns.rules_of(module, key)
        towns.written(module, key, old._replace(**dict(order.rules)), old)
    if clerk:
        if not new:
            for where, _, one in towns.those_of(module, key, "clerk"):
                towns.no_clerk(module, where, one)
        lines.append(towns.is_clerk(module, key, *clerk[0]))
    lines += fronts(module, key, at, order, new)
    if order.keeps >= 0:
        lines.append(towns.keeps(module, order.keeps))
    if GO_THERE.search(what) or new is False and order.found:
        lines += towns.sent_away(module, key)
    lines += [f"NOT DONE, not understood: {one}." for one in order.lost] + towns.told(module, key)
    if new:
        lines += [f"Tell the user: nobody said {', '.join(nobody_said(order))}. A sentence changes each of them." if nobody_said(order) else "",
                  "Tell the user: nobody has tried it in the game yet. Join, rent and buy once with a character before others do."]
    return "\n".join([*filter(None, lines), *brought_town(work, module)])


def names(module, there):
    return f"The settlements are: {', '.join(towns.name_of(module, key) for key in there)}" if there else "There is none yet"


def town_meant(module, there, order, what, area):
    """The key of the settlement that is spoken of, "" if it is a new one"""
    titled = {key: towns.name_of(module, key) for key in there}
    said = [key for key, name in sorted(titled.items(), key=lambda row: -len(row[1])) if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", what, re.I)]
    if said:
        return said[0]
    code = questing.area_called(module, order.name or area) if order.name or area else ""
    if of := towns.variables_of(module.git(code)).get("AU_TOWN") if code else "":
        return str(of)
    if order.found and (order.name or area) and not townwords.AWAY.search(what):
        return ""
    if there and not order.found and (other := next((hit[1] for hit in ELSEWHERE.finditer(what) if hit[1] not in LEADING and not questing.area_called(module, hit[1])), "")):
        raise ValueError(f"No settlement is called {other}. {names(module, there)}. Nothing was changed.")
    if len(there) > 1:
        raise ValueError(f"Which one? {names(module, there)}. Nothing was changed.")
    return there[0] if there else ""


def place_of(module, order, area):
    """The area that becomes the settlement"""
    if not module.titles:
        raise ValueError("This module has no area yet. First: new_area(name=\"Millbrook\", ...) with the village itself, then this again. Nothing was changed.")
    for words in filter(None, (order.name, area)):
        if code := questing.area_called(module, words):
            return code
    outside = [code for code in sorted(module.titles) if not towns.is_inside(module, code)]
    if len(outside) == 1 or len(module.titles) == 1:
        return (outside or [*module.titles])[0]
    raise ValueError(f"Which area becomes the settlement? There are: {', '.join(module.titles.values())}. Say it like this: {EXAMPLE}. Nothing was changed.")


def clerk_meant(module, order, at, new):
    """[(area, number)] of whoever runs the office, what make_person has to be called with to make somebody, or None if nothing changes"""
    if order.clerk:
        if found := questing.those_called(module, order.clerk, at) or questing.those_called(module, order.clerk):
            return found
        named = questing.is_name(order.clerk)
        return {"who": f"{order.clerk}: a town clerk in plain good clothes" if named else order.clerk, "area": module.titles[at]}
    if not new:
        return None
    return questing.those_called(module, "clerk", at) or {"who": "a town clerk in plain good clothes", "area": module.titles[at]}


def fronts(module, key, at, order, new):
    """Store fronts, storage, board, market and homes -> [what was done]"""
    out, rent, name = [], {**towns.RENT, **{kind: int(towns.variables_of(one).get("AU_RENT", 0)) for kind in towns.RENT for _, _, one in towns.those_of(module, key, kind)[:1]}, **dict(order.rent)}, towns.name_of(module, key)
    for field, kind in FRONTS:
        has, said = len(towns.those_of(module, key, kind)), getattr(order, field)
        wanted = USUAL[field] if new and said < 0 else has if said < 0 else has + said if field in order.more else said
        if kind != "stall":
            wanted = min(wanted, 5)
        for _ in range(max(0, wanted - has)):
            number, spot = towns.put_front(module, at, key, name, kind, rent=rent.get(kind, 0))
            out.append(f"{towns.LOOKS[kind][1]} at {spot[0]:.0f}, {spot[1]:.0f} m in {module.titles[at]}.")
        if wanted < has:
            out.append(f"{towns.gone(module, key, kind, has - wanted)} of {has} taken away: {towns.LOOKS[kind][1].lower()}.{GONE.get(kind, '')}")
    out += homes(module, key, order, rent["home"])
    for kind, price in order.rent:
        for where, _, one in towns.those_of(module, key, kind):
            module.git(where, changes=True)
            towns.with_variables(one, {"AU_RENT": price})
    return out


def homes(module, key, order, rent):
    out, those = [], towns.areas_of(module, key)
    if order.homes == (None,):
        return [f"{towns.gone(module, key, 'home')} homes are for rent no more."]
    free = towns.home_doors(module, key, those)
    for words in order.homes:
        if words:
            where, spot, said = partsetup.door_meant(module, words, those)
            entry = towns.doorways.at_spot(module.git(where, changes=True), spot)
            out += said
        elif free:
            where, entry, _ = free.pop(0)
        else:
            out.append("STILL OPEN: no more house is left that nobody lives in and whose door leads inside. Say which door it is: \"the door of the mill is a home for rent\", or make a house first.")
            break
        out.append(towns.is_home(module, key, towns.name_of(module, key), where, entry, rent))
    return out


def nobody_said(order):
    said = dict(order.rules)
    out = [towns.TOLD[field].format(value) for field, value in townwords.Rules()._asdict().items() if field not in said and towns.TOLD.get(field) and not (field in ("days", "term") and said.get("votes") == 0)]
    return out + (["a store front costs 50 gold a week"] if "stall" not in dict(order.rent) and order.stalls else [])


def brought_town(work, module):
    done = module.done()
    ifo = done.pop(towns.FILE, None)
    uses = towns.keys(module) or towns.info(module).get("AU_TOWN_KEEPS")
    module.plan.drv.check.kept |= done | (towns.script_files() | towns.blueprints() | {f"{towns.TALK}.dlg": towns.talk_file()} if uses else {})
    told = work.brought(module.plan, "")
    if ifo and ifo != work.drv.check.files().get(towns.FILE):
        work.while_closed({towns.FILE: ifo})
    return told


def town_remarks(files, haks, area, wish):
    return [(partcheck.MUST, what) for where, what in towns.looked_over(partcheck.of_files(files, haks)) if where == area] if towns.FILE in files else []  # a plan may only have the area itself


def town_loose(files):
    return [what for _, what in towns.looked_over(partcheck.of_files(files))] if towns.FILE in files else []


tilesense.REMARKS.append(town_remarks)
shelf.LOOSE.append(town_loose)
demands.WHOLE.append(townasked.hears)
demands.CHECKS.append(townasked.checks)
module_check.CHAINS.append({towns.SCRIPT: towns.NEXT})
