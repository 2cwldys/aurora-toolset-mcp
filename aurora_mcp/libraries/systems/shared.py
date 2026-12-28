"""What several systems need: a question that players can ask somebody beside all they say already, and an area in which players can hurt each other"""
from nwn import gff

import dialogs
import meant
import module_check
import questing
import questtalk
from module_check import variables_of, with_variables

GREETS = "Good day."
FULL_PVP, WAS, WHY = 2, "AU_PVP_WAS", "AU_PVP_FOR"  # what an area had before, and for which systems it is different now


# ---- a part of a talk ------------------------------------------------------------------------------------------------------------
def says(text, *replies, **more):
    return {"text": text, "replies": [*replies], **more}


def is_ours(link, mark):
    """mark: the script that decides about each line of this system, and about no other"""
    return str(link.get("Active", "")).lower() == mark


def talk_of(module, entry):
    """-> (the file name of their conversation or "", its content or None)"""
    name = str(entry.get("Conversation") or "").lower()
    had = module.files.get(f"{name}.dlg") if name else None
    if name and had is None:
        try:
            had = questing.found_file(f"{name}.dlg", module.haks)[0]
        except ValueError:
            pass  # nobody can say what it was, and in the game it is silence
    return name, had


def root_line(data, mark):
    """The numbers of the lines that lead to this system: what players ask has no condition of its own, so it goes by what follows on it"""
    root = module_check.load_gff(data)[0]
    return {n for n, one in enumerate(root.get("ReplyList") or ()) if any(is_ours(link, mark) for link in one.get("EntriesList") or ())}


def silent(data, mark):
    """The conversation without this system, or None if there was nothing of it"""
    ours = root_line(data, mark)
    if not ours:
        return None
    root, kind = module_check.load_gff(data)
    for one in root["EntryList"]:
        one["RepliesList"] = questtalk.numbered(link for link in one.get("RepliesList") or () if int(link["Index"]) not in ours)
    left = module_check.packed(root, kind)
    return questtalk.without(left, lambda link, lines: is_ours(link, mark)) or left


def speaks(module, at, talk, mark, keeps, topic):
    """Players can ask them this from now on, in place of what they could ask about it before. keeps: the variable with the conversation they had at first. topic: a word for the name of a new file"""
    module.git(at[0], changes=True)
    entry = module.those(at[0])[at[1]]
    name, had = talk_of(module, entry)
    before = str(variables_of(entry).get(keeps, name))
    data = had and (silent(had, mark) or had) or dialogs.written([{"text": GREETS, "replies": []}])
    others = had and sum(str(one.get("Conversation") or "").lower() == name for area in module.titles for one in module.those(area)) > 1
    file = name if had and not others and f"{name}.dlg" in module.files else meant.file_name(f"{questing.name_of(entry)} {topic}", {one[:-4] for one in module.files if one.endswith(".dlg")})
    module.new[f"{file}.dlg"] = questtalk.answered(data, [dialogs.line_of(talk, 1)])
    questing.speaks(module, entry, file)
    with_variables(entry, {keeps: before})


def speaks_no_more(module, entry, mark, keeps):
    name, data = talk_of(module, entry)
    old = str(variables_of(entry).get(keeps, ""))
    if data and (left := silent(data, mark)):
        if old != name and dialogs.lines_in(left) == dialogs.lines_in(module.files.get(f"{old}.dlg") or dialogs.written([{"text": GREETS, "replies": []}])):
            questing.speaks(module, entry, old)
        else:
            module.new[f"{name}.dlg"] = left
    with_variables(entry, {keeps: None})


# ---- an area in which players can hurt each other --------------------------------------------------------------------------------
def players_fight(module, area, why, fight=True):
    """Player vs. Player is Full in this area as long as one system needs it, and then what it was before"""
    root, git = module.root(f"{area}.are"), module.git(area, changes=True)
    had = variables_of(git)
    those = {*str(had.get(WHY, "")).split()} - {why} | ({why} if fight else set())
    was = int(had.get(WAS, root.get("PlayerVsPlayer", 3)))
    module.changed.add(f"{area}.are")
    root["PlayerVsPlayer"] = gff.Byte(FULL_PVP if those else was)
    with_variables(git, {WAS: was if those else None, WHY: " ".join(sorted(those)) or None})
