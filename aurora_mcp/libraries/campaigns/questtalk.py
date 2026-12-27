"""The lines of a quest in the conversation of somebody who is in the module already. Whoever says one line or none says ours first, by how far the quest is. In a whole conversation of the user players get an answer more, and all
that stands there stays. Lines are written as dialogs.py writes them, and grafted into the file. Library "campaigns"."""
from nwn import gff

import dialogs
from module_check import load_gff, packed

IF, DO = "au_quest_if", "au_quest"
ORDER = ("thanks", "gives", "asks", "next", "waits", "later")  # the first line that fits is said: a finished quest before a new one, a new one before the way to the next module, and that before "Have you found it yet?" of another


def asked(link):
    return {str(one["Key"]): str(one["Value"]) for one in link.get("ConditionParams") or ()}


USUAL = "Good day to you."  # who said nothing until now says this to whoever may not know yet that they need something


def is_empty(data):
    """Whether this is a conversation of ours in which nothing is left"""
    lines = dialogs.lines_in(data)
    return len(lines) == 1 and lines[0]["text"] == USUAL and not lines[0]["replies"] and not lines[0]["do"]


def rank(link):
    if str(link.get("Active", "")).lower() != IF:
        return len(ORDER)
    return ORDER.index(line) if (line := asked(link).get("line")) in ORDER else len(ORDER) - 1


def quest_of(link, lines=()):
    """The quest of a link by its condition, or by what its line does"""
    has = asked(link).get("quest", "") if str(link.get("Active", "")).lower() == IF else ""
    return has or next((str(one["Value"]) for one in (lines[int(link["Index"])].get("ActionParams") or ()) if str(one["Key"]) == "quest"), "") if lines else has


def grafted(root, lines, wrapped=False):
    """Puts these lines of an NPC at the end of the file -> the links to them. wrapped: they are answers of the player, and the links belong into the RepliesList of somebody's line"""
    new = load_gff(dialogs.written([{"text": "", "replies": lines}] if wrapped else lines))[0]
    said, answers = root.setdefault("EntryList", gff.List()), root.setdefault("ReplyList", gff.List())
    first, links = len(said) - wrapped, new["EntryList"][0]["RepliesList"] if wrapped else new["StartingList"]
    begin = len(answers)

    def moved(some, by):
        return gff.List([gff.Struct(n, **{**one, "Index": gff.Dword(int(one["Index"]) + by)}) for n, one in enumerate(some)])
    for one in [*new["EntryList"]][wrapped:]:
        said.append(gff.Struct(len(said), **{**one, "RepliesList": moved(one["RepliesList"], begin)}))
    for one in new["ReplyList"]:
        answers.append(gff.Struct(len(answers), **{**one, "EntriesList": moved(one["EntriesList"], first)}))
    return moved(links, begin if wrapped else first)


def numbered(links):
    return gff.List([gff.Struct(n, **one) for n, one in enumerate(links)])


def is_whole(data):
    """Whether somebody has a conversation of the user, and not only a line or one of ours"""
    root = load_gff(data)[0]
    if any(str(one.get("Active", "")).lower() == IF for one in root.get("StartingList") or ()):
        return False
    lines = dialogs.lines_in(data)
    return len(lines) > 1 or bool(lines and lines[0]["replies"])


def first_said(data, lines):
    """The conversation, and before what is said there now the lines of a quest, each with its condition"""
    root, kind = load_gff(data)
    links = [*(root.get("StartingList") or ()), *grafted(root, lines)]
    root["StartingList"] = numbered(sorted(links, key=rank))
    return packed(root, kind)


def answered(data, answers):
    """The conversation of the user, in which players can say these answers, too, whatever it begins with"""
    root, kind = load_gff(data)
    links = grafted(root, answers, wrapped=True)
    for n in dict.fromkeys(int(one["Index"]) for one in root.get("StartingList") or ()):
        root["EntryList"][n]["RepliesList"] = numbered([*(gff.Struct(0, **{**one, "IsChild": gff.Byte(0)}) for one in links), *(root["EntryList"][n].get("RepliesList") or ())])
    return packed(root, kind)


def without(data, tag):
    """The same without the lines of this quest, or None if there were none. What nobody can say any more goes with them. tag may be a question, too: ours(link, the lines it leads into) -> whether this one goes"""
    root, kind = load_gff(data)
    said, answers = root.get("EntryList") or gff.List(), root.get("ReplyList") or gff.List()
    ours, before = tag if callable(tag) else lambda link, lines: quest_of(link, lines) == tag, len(said) + len(answers)
    root["StartingList"] = numbered(one for one in root.get("StartingList") or () if not ours(one, said))
    for one in said:
        one["RepliesList"] = numbered(link for link in one.get("RepliesList") or () if not ours(link, answers))
    kept, todo = {True: [], False: []}, [(True, int(one["Index"])) for one in root["StartingList"]]
    while todo:
        npc, n = todo.pop(0)
        if n not in kept[npc]:
            kept[npc].append(n)
            todo += [(not npc, int(link["Index"])) for link in ((said if npc else answers)[n].get("RepliesList" if npc else "EntriesList") or ())]
    if len(kept[True]) + len(kept[False]) == before:
        return None
    new = {npc: {old: n for n, old in enumerate(sorted(some))} for npc, some in kept.items()}
    for npc, lines, name in ((True, said, "RepliesList"), (False, answers, "EntriesList")):
        for one in (lines[n] for n in kept[npc]):
            one[name] = gff.List([gff.Struct(n, **{**link, "Index": gff.Dword(new[not npc][int(link["Index"])])}) for n, link in enumerate(one.get(name) or ())])
    for link in root["StartingList"]:
        link["Index"] = gff.Dword(new[True][int(link["Index"])])
    root["EntryList"], root["ReplyList"] = numbered(said[n] for n in sorted(kept[True])), numbered(answers[n] for n in sorted(kept[False]))
    return packed(root, kind)
