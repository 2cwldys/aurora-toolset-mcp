"""Quests, the journal and several levels in a wish: for demands.HEARS and demands.CHECKS. A quest is there when the journal tells of it and somebody's talk writes it down"""
import re

import demands
import dialogs
import favors
import reading
from demands import MISSING, THERE, WRONG, Demand

QUEST = re.compile(r"\b(?:(?!(?:and|with|give|gives|has|have|make|or)\b)[\w-]+\s+)?quests?\b|\b(?:(?:an?|some)\s+)?(?:entry |entries )?(?:in (?:the|a|their) )?journal(?: (?:entry|entries))?\b", re.I)
LEVELS = re.compile(rf"(?P<many>{demands.NUMBER.pattern})\s+(?:levels|floors|storeys|stories)\b", re.I)


def hears(wish, so_far=()):
    taken = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "doing", "talk", "thing")]
    out = [] if QUEST.search(wish) else [Demand(wish[one.start:one.end], "quest", 1, start=one.start, how='In write_conversation, put "quest" and "quest_entry" into the line that gives it') for one in favors.favor(wish)]
    for said, kind in ((QUEST, "quest"), (LEVELS, "way")):
        for hit in said.finditer(wish):
            start = demands.whole(wish, hit.start()) if "journal" not in hit[0].lower() else hit.start()
            how = 'In write_conversation, put "quest" and "quest_entry" into the line that gives it' if kind == "quest" else 'new_area(name="...", inside_of="AREA > the stairs or door that lead there")'
            if all(hit.end() <= a or start >= b for a, b in taken):
                out.append(Demand(wish[start:hit.end()], kind, demands.number(wish[start:hit.end()], "quests" if hit[0].lower().endswith("quests") else "quest") if kind == "quest" else demands.number(hit["many"], "x"), start=start, how=how))
    return out


def checks(demand, files, areas):
    if demand.kind == "way" and LEVELS.search(demand.words):
        its = [area for area in areas if f"{area}.git" in files]
        if len(its) < demand.many:
            return MISSING, f"{len(its)} of {demand.many} areas"
        tags, leads = {}, {}
        for area in its:
            root = demands.opened(files[f"{area}.git"])
            for one in (*root.get("Door List", ()), *root.get("TriggerList", ()), *root.get("WaypointList", ())):
                tags.setdefault(str(one.get("Tag", "")).lower(), area)
                if to := str(one.get("LinkedTo", "")).lower():
                    leads.setdefault(area, set()).add(to)
        joined = {area for area, goals in leads.items() if any(tags.get(goal, area) != area for goal in goals)}
        return (THERE, "") if len(joined) >= demand.many else (WRONG, "no way leads from one to the other and back")
    if demand.kind != "quest":
        return None
    told = {tag.lower(): quest for tag, quest in reading.quests_in(files["module.jrl"]).items() if quest.get("EntryList")} if "module.jrl" in files else {}
    written = {str(line.get("quest", "")).lower() for name, data in files.items() if name.endswith(".dlg") for line in dialogs.every(dialogs.lines_in(data))}
    ready = told.keys() & written
    return (THERE, "") if len(ready) >= demand.many else (MISSING, "no talk writes it into the journal" if len(told) >= demand.many else f"{len(told)} of {demand.many} in the journal")
