"""Writs: jobs that somebody hands out again and again, for recurring gain. What this library brings along. writwords.py reads the words, writing.py puts all of it into the module, writtalk.py has the talk. What happens in the game do
two scripts for all writs, scripts/au_writ.nss and au_writ_if.nss. A quest that is told once is the work of the library "campaigns"."""
import re

import demands
import goods
import jobs
import module_check
import questing
import writasked
import writbook
import writing
import writtalk
import writwords
from shelf import Library, bench

EXAMPLE = '"Captain Rolf hands out writs: 10 goblins, 5 wolf pelts, for levels 1 to 5"'
JOB = r"(?:writs?|bount(?:y|ies)|contracts?|jobs?)"
OF_IT = re.compile(r"^\s*(?:(?:now|also|should|shall|will|only)\s+)*(?:be|is|are|asks?\s+for|needs?|takes?|wants?)\s+(?:now\s+|only\s+)*", re.I)  # "the writ Goblins is for levels 3 to 6"
ALL_GONE = re.compile(rf"\b(?:no|all|every)\s+(?:the\s+)?(?:more\s+)?{JOB}\b", re.I)

here = Library(__file__, "1.0", "writs and bounties that can be done again and again, with ranks and pay by the level",
               words=r"\b(?:writs?|bount(?:y|ies)|contracts?|repeatable|recurring|odd jobs)\b",
               parts=[["writs", r"\bwrits?\b|\bbount(?:y|ies)\b|\b(?:repeatable|recurring|daily)\s+(?:quests?|jobs?|tasks?)\b", "make_writs(the user's words about them)"]],
               needs=("campaigns", "levels", "shops", "encounters", "rarities"),
               tries=[("a small village with a guard captain who hands out writs: 10 goblins, for 100 gold each", {
                   "a writ in the journal": lambda old, new: writing.OURS.encode() in new.files.get("module.jrl", b""),
                   "somebody hands them out": lambda old, new: any(b"au_writ_if" in data for name, data in new.files.items() if name.endswith(".dlg"))})])


def asks(given):
    return bool(questing.ASKS.search(given.get("what") or ""))


@here.tool(whole=True, takes=writasked.takes, doing="Makes writs", looks=asks)
def make_writs(what: str, area: str = "") -> str:
    """Repeatable jobs (make_quest: once): "Captain Rolf hands out writs: 10 goblins in the Old Crypt for 200 gold, 5 wolf pelts, for levels 1 to 5, three a day. For Scout: 4 trolls, with a rare ring. Ranks:
    Recruit, Scout". Then "the writ Goblins pays 300 gold", "which writs are there?"."""
    work, haks = bench.jobs(), tuple(bench.module_haks())
    module = questing.opened(work, haks)
    if asks({"what": what}):
        return "\n".join(writing.listed(module))
    every, there = writing.writers(module), writing.known(module)
    what, bare = writbook.said_of(what)
    old, what = spoken_of(what, there)
    if questing.AWAY.search(what) or ALL_GONE.search(what):
        gone = [old[0]] if old else [tag for tag, _, by in there if by == (whose(module, what, every) or ONLY).key] if ALL_GONE.search(what) else []
        if not gone:
            raise ValueError(f"Which one? {names(there)}. Nothing was changed.")
        writer = every[next(by for tag, _, by in there if tag == gone[0])]
        return "\n".join(brought(work, module, writing.stands(module, writer)[0], writing.made(module, writwords.Order(writer.name), writer, wares_of(module), [], gone)))
    writer = every.get(old[2]) if old else None
    order = writwords.read(what if not old else f"{writer.name} hands out writs: {OF_IT.sub('', what)}", tuple(module.titles.values()), tuple(name for name, _ in writer.ranks) if writer else ())
    writer = writer or (writing.who_is(module, order.who, every) if order.who else whose(module, what, every))
    if old:
        said = order.writs[0] if order.writs else writwords.Writ()
        order = order._replace(writs=(writing.changed_by(old[1], said),), noun="writs")
    elif any(not writ.parts for writ in order.writs):
        order = order._replace(writs=(), lost=order.lost or (what,))
    if not writer and not order.who:
        raise ValueError(f"It isn't clear who hands them out. Say it like this: {EXAMPLE}. Nothing was changed.")
    if not order.writs and not (writer and (order.limit or order.ranks or order.greets or bare is not None)):
        raise ValueError(f"It isn't clear what has to be done{f': {order.lost[0]!r} says nothing of it' if order.lost else ''}. Say it like this: {EXAMPLE}. Nothing was changed.")
    order = order._replace(who=order.who or writer.name)
    ranks, wares = writing.with_ranks(order, writer), wares_of(module)
    new = [filled(module, writ, ranks, wares, there, old, writer) for writ in order.writs]
    if not new:  # another number a day, or other names of the ranks: all of them are written once more
        number = lambda writ: str(min(writing.rank_of(writ, writer.ranks), len(ranks) - 1) + 1) if writ.rank else ""
        new = [filled(module, writ._replace(rank=number(writ)), ranks, wares, there, (tag, writ, by), writer) for tag, writ, by in there if by == writer.key]
    quiet = not order.writs
    writing.looked_through(module, [writ for _, writ, _, _ in new], wares)
    calls = writing.needs(module, order, writer, [(writ, where) for _, writ, where, _ in new], questing_area(module, area), wares)
    told = [bench.first(tool, **given) for tool, given in calls]
    if calls:
        module = questing.opened(work, haks)
        wares = wares_of(module)
    lines = writing.made(module, order, writer, wares, new, quiet=quiet, bare=bare)
    lines += [f"Not understood: {one}. Say it once more in other words." for one in order.lost]
    now = writing.writers(module)
    talk = talk_of(module, writing.stands(module, writing.who_is(module, order.who, now) or writer or next(one for key, one in now.items() if key not in every)))
    lines = brought(work, module, "", lines)
    return "\n".join([*told, *lines, *(line for other in jobs.TALKS if other is not talk_came for line in other(work, talk))])


ONLY = writing.Writer("", "")


def names(there):
    return f"The writs of this module: {', '.join(dict.fromkeys(writ.title for _, writ, _ in there))}" if there else "This module has no writs yet"


def spoken_of(what, there):
    """-> ((tag, Writ, by) of a writ that is there and is spoken of by its name, or None, the sentence without that name)"""
    for row in sorted(there, key=lambda row: -len(row[1].title)):
        its = rf"[\"'“”‘’]?(?<!\w)(?:{re.escape(row[1].title)}|{re.escape(row[0])})(?!\w)[\"'“”‘’]?"
        if hit := re.search(rf"\b(?:the\s+)?{JOB}\s+{its}|{its}\s+{JOB}\b|^\s*(?:(?:please|now|and)\s+)*(?:remove\s+|delete\s+|the\s+)?{its}(?=\s*(?:pays?|gives?|is|needs?|asks?|takes?|costs?|$))", what, re.I):
            verb = re.match(r"\s*(?:remove|delete)\b", hit[0], re.I)
            return row, f"{what[:hit.start()]}{verb[0] if verb else ''} {what[hit.end():]}".strip()
    # "the writ Goblins" is Goblins of the Old Crypt, if no other one begins like that
    begun = {id(row): (row, hit) for row in there if len(first := re.split(r"\s+(?:of|in|from|at|for)\s", row[1].title, maxsplit=1)[0]) > 2
             and (hit := re.search(rf"\bthe\s+{JOB}\s+[\"'“”‘’]?{re.escape(first)}(?!\w)[\"'“”‘’]?(?=\s*(?:pays?|gives?|is|needs?|asks?|takes?|costs?|$))", what, re.I))}
    if len(begun) == 1:
        (row, hit), = begun.values()
        return row, f"{what[:hit.start()]} {what[hit.end():]}".strip()
    if begun:
        raise ValueError(f"Which one? {' and '.join(row[1].title for row, _ in begun.values())} begin like that. Say the whole name. Nothing was changed.")
    return None, what


def whose(module, what, every):
    """Whoever is spoken of, or the only one who hands out anything"""
    said = [one for one in every.values() if re.search(rf"(?<!\w){re.escape(one.name)}(?!\w)", what, re.I) or any(len(word) > 3 and re.search(rf"\b{re.escape(word)}\b", what, re.I) for word in one.name.split())]
    return said[0] if len(said) == 1 else next(iter(every.values())) if len(every) == 1 and not said else None


def filled(module, writ, ranks, wares, there, old, writer):
    """-> (tag of the writ that this one takes the place of or "", the whole Writ, the areas of its parts, what to tell)"""
    writ, where, told = writing.whole(module, writ, ranks, wares)
    same = lambda other: [(part.goal, part.what.lower(), part.places) for part in other.parts] == [(part.goal, part.what.lower(), part.places) for part in writ.parts] and other.title == writ.title
    tag = old[0] if old else next((tag for tag, other, by in there if writer and by == writer.key and same(other)), "")
    return tag, writ, where, told


def questing_area(module, area):
    if area and not (code := questing.area_called(module, area)):
        raise ValueError(f"No area is called {area!r}. There are: {', '.join(module.titles.values())}. Nothing was changed.")
    return code if area else ""


def wares_of(module):
    """All that has a name of its own, but not what was made for a writ: "5 wolf pelts" stays what wolves carry, though there is a Wolf Pelt since the first time"""
    return goods.of_the_game(module.haks) + tuple(ware for ware in goods.of_the_module(module.files) if writing.OURS.encode() not in module.files.get(f"{ware.code}.uti", b""))


def talk_of(module, at):
    return str(module.git(at[0])["Creature List"][at[1]].get("Conversation") or "").lower() if at else ""


def brought(work, module, show, lines):
    """All that was made goes into the module. The journal and the variables of the module go in while the toolset has it closed"""
    done = module.done()
    books = {name: done.pop(name) for name in ("module.ifo", "module.jrl") if name in done}
    module.plan.drv.check.kept |= done
    told = work.brought(module.plan, show)
    if new := {name: data for name, data in books.items() if data != work.drv.check.files().get(name)}:
        work.while_closed(new)
    return [*lines, *told]


def talk_came(work, name):
    """jobs.TALKS: whoever hands out writs has another conversation now, or one that begins in one way more, and players can ask for the writs in it, too"""
    module, told = questing.opened(work, tuple(bench.module_haks())), []
    for writer in writing.writers(module).values():
        at = writing.stands(module, writer)
        if at and talk_of(module, at) == name.lower() and not writtalk.everywhere(module.files.get(f"{name.lower()}.dlg") or module.new.get(f"{name.lower()}.dlg"), writer.key):
            told.append(f"{writer.name} still hands out {writer.noun} in it. {writing.speaks(module, at, writer, writing.with_pay(module, writer))}")
    return brought(work, module, "", told) if told else []


demands.WHOLE.append(writasked.hears)
demands.CHECKS.append(writasked.checks)
jobs.TALKS.append(talk_came)
module_check.CHAINS.append({writing.SCRIPT: writing.KEEPS})
