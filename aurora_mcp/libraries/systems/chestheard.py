"""Chests that keep what players put in, in a sentence for make_system and in the middle of a whole wish, and whether a module has them: for shared.SYSTEMS, demands.WHOLE, demands.CHECKS and shelf.LOOSE. "A chest with 50 gold" is
no matter of this"""
import math
import re

import chests
import chestwords
import questing
import whereto
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of
from pitheard import SENTENCE, WHERE, Files
from shared import brought
from shelf import bench

ONWARD = re.compile(rf"\s*(?:(?:it|the\s+{chestwords.BOX}|each\s+{chestwords.BOX})\s+(?:holds?|keeps?|has\s+room|belongs?|is\s+(?:shared|for)|stands?)\b|(?:everybody|everyone|all\s+(?:the\s+)?(?:players|characters)|each\s+player|every\s+player)\s+[^.;]{{0,40}}\b(?:it|them|things|same|own|shares?)\b)", re.I)
LEAD = re.compile(r"\b(?:beside|next\s+to|near|behind|by|opposite|in\s+front\s+of|at|against|in)\s+(?:(?:the|an?|our)\s+|(?=(?-i:[A-Z])))[\w' -]{1,30}?\s+(?:stands?|is|there\s+is)\s+$", re.I)
EXAMPLE = "a chest beside the innkeeper in which each player finds their own things again"
HIS = re.compile(r"^(?:beside|next\s+to|near|by|behind)\s+(?!the\s+(?:bar|counter)\b)(.+)$", re.I)
SERVES = 2.2  # meters: so near to a bar stands who serves there
NEW = re.compile(rf"^\s*(?:In\s+[^:]{{1,60}}:\s*)?(?:(?:please|make|build|add|create|put|i\s+want|we\s+need|there\s+is)\s+)*(?:an?|one|another)\s+[^.,;]*?\b{chestwords.BOX}\b", re.I)


def about(module, what):
    """Whether these words mean such a chest. Where one is already, "the chest holds 60 things" is enough"""
    if chestwords.ABOUT.search(what) or chestwords.AWAY.search(what):
        return True
    return bool(chestwords.MORE.search(what) and (chestwords.SAYS.search(what) or questing.ASKS.search(what)) and chests.those(module))


def title_for(rule, words):
    """What players read above a new one"""
    box = re.search(rf"\b{chestwords.BOX}\b", words, re.I)[0].lower()
    box = {"strongboxes": "strongbox", "boxes": "box"}.get(box, box.removesuffix("s"))
    return f"{'Shared' if rule.whose == 'all' else 'Personal'} {box.title()}"


def guests_side(module, area, spot):
    """(where it shall stand, what to say about it). "Beside the innkeeper" is behind the bar, between the kegs, where no player goes: then at a free wall of the room"""
    hit, git = HIS.search(spot or ""), module.git(area)
    people = git.get("Creature List") or ()
    meant = whereto.meant_by(hit[1], [[questing.name_of(one)] for one in people]) if hit else []
    bars = [one for one in git.get("Placeable List") or () if re.search(r"\b(?:bar|counter)\b", questing.name_of(one), re.I)]
    at = lambda one: (float(one.get("XPosition", one.get("X", 0))), float(one.get("YPosition", one.get("Y", 0))))
    behind = [n for n in meant if any(math.dist(at(people[n]), at(bar)) <= SERVES for bar in bars)]
    return ("", f"{questing.name_of(people[behind[0]])} stands behind the bar, where no player goes, so the chest stands at a wall of the room.") if behind else (spot, "")


def make(work, haks, module, what):
    """make_system, for a chest that keeps what players put in"""
    there = chests.those(module)
    if questing.ASKS.search(what):
        return "\n".join(chests.told(module)) if there else f'No chest keeps what players put in yet. make_system("{EXAMPLE}") puts one down.'
    code_of = {code: code for code in module.titles} | {title: code for code, title in module.titles.items()}
    first = there[0][1] if there else None
    rule, order = chestwords.read(what, None, module.titles.values())
    if order.where and order.where not in code_of:
        raise ValueError(f"No area is called {order.where}. There are: {', '.join(module.titles.values()) or 'none yet'}. {chests.STANDS}")
    area = code_of.get(order.where, "")
    meant = [(code, one) for code, one in there if area in ("", code)]
    if chestwords.AWAY.search(what):
        if not meant:
            raise ValueError(f"No chest keeps what players put in{f' in {order.where}' if order.where else ''}. {chests.STANDS}")
        for code, one in meant:
            chests.off(module, code, one)
        return "\n".join([f"{len(meant)} {'chest is a plain chest' if len(meant) == 1 else 'chests are plain chests'} again. What players had put in stays in the database au_chest: if such a chest stands there again, they find it.", *brought(work, module, {})])
    lines, new = [], bool(NEW.search(what))
    if meant and not order.more and (area or not new or len(meant) == 1):
        if order.lost and all(chestwords.read(what, chests.rule_of(one), module.titles.values())[0] == chests.rule_of(one) for _, one in meant):
            raise ValueError(f"This says nothing about the chest that can be made: {'; '.join(order.lost)}. What can be said: \"it holds 60 things\", \"everybody shares it\", \"each chest keeps its own things\", \"another personal chest in AREA\". {chests.STANDS}")
        for code, one in meant:
            old = chests.rule_of(one)
            rule = chestwords.read(what, old, module.titles.values())[0]
            if (old.whose, old.alone) != (rule.whose, rule.alone):
                lines.append(f"NOTE for a server that runs already: what players had put into {questing.name_of(one)} was kept under another name, and they don't see it now. Said the other way round once more, it is there again.")
            chests.laid(module, code, one, rule)
    else:
        area = area or (next(iter(module.titles)) if len(module.titles) == 1 else "")
        if not area:
            raise ValueError(f"In which area shall it stand? There are: {', '.join(module.titles.values()) or 'none yet'}. Say \"a personal chest in AREA\". {chests.STANDS}")
        if first is not None and not re.search(rf"{chestwords.ROOM}", what, re.I):
            rule = rule._replace(most=chests.rule_of(first).most)
        one = next(iter(chests.plain(module, area)), None) if re.search(rf"\bthe\s+(?:\w+\s+)?{chestwords.BOX}\b[^.;]*\b(?:becomes?|is|keeps?|shall|should|turns?)\b", what, re.I) else None
        called = "" if one else title_for(rule, what)
        if one is None:
            before = len(module.git(area).get("Placeable List") or ())
            spot, why = guests_side(module, area, order.spot)
            lines += [bench.first("furnish", area=module.titles[area], what="a chest", where=spot), *([why] if why else [])]
            module = questing.opened(work, haks)
            new = (module.git(area).get("Placeable List") or ())[before:]
            one = next((one for one in new if int(one.get("HasInventory", 0) or 0)), new[0] if len(new) else None)  # one for the looks gets room inside
            if one is None:
                raise ValueError(f"No chest could be put there: {lines[0]}")
        chests.laid(module, area, one, rule, called)
    return "\n".join([*lines, *chests.told(module), *(f"NOT DONE, not understood: {one}." for one in order.lost), *brought(work, module, chests.script_files())])


# ---- in a whole wish -------------------------------------------------------------------------------------------------------------
def hears(wish, so_far=()):
    """demands.WHOLE"""
    out, at = [], 0
    while hit := chestwords.ABOUT.search(wish, at):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        at = max(hit.end(), hit.start() + 1)
        while (more := SENTENCE.match(wish, end + len(re.match(r"[.!?;]*", wish[end:])[0]))) and ONWARD.match(wish, more.end()):
            end = next((one.start() for one in SENTENCE.finditer(wish, more.end())), len(wish))
        begins = lead.start() if (lead := LEAD.search(wish[:hit.start()])) else hit.start()
        words = wish[begins:end].rstrip(" ,.;!\n")
        said = " ".join(words.replace('"', "'").split())
        if chestwords.read(said)[1].lost:
            continue  # "a chest which holds the key that each player needs"
        out.append(Demand(words, "rule", 1, "", begins, how=f'make_system(what="In AREA: {said}")'))
        at = end
    return out


def takes(pieces, where):
    """shelf.Tool.takes: words about it among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    return {"what": f"In {where['area']}: {said}" if where.get("area") else said} if those and not WHERE.sub("", said[:those[0].start]).strip() else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("make_system(") and chestwords.ABOUT.search(demand.how)):
        return None
    there = any(int(variables_of(one).get("AU_CHEST", 0)) for name, data in files.items() if name.endswith(".git") and b"AU_CHEST" in data for one in load_gff(data)[0].get("Placeable List") or ())
    return (THERE, "") if there else (MISSING, "no chest keeps what players put in")


def loose(files):
    """shelf.LOOSE"""
    return [what for _, what in chests.looked_over(Files(files))] if any(b"AU_CHEST" in data for name, data in files.items() if name.endswith(".git")) else []
