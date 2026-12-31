"""Modules that follow each other: "the story goes on in the module Storm Coast, after The Dragon", and in Storm Coast "this module goes on after the module Dragon Keep". How far everybody is in each quest goes along in a campaign
database of the game, so a quest of the second module can wait for one of the first. Library "campaigns"."""
import contextlib
import json
import re
from typing import NamedTuple

from nwn import gff

import questing
import questtalk
import questwords
import store
from module_check import load_gff, packed, variables_of, with_variables

NAME = rf"(?:{questwords.Q}|(?P<bare>[A-Z0-9][\w'’-]*(?:\s+(?:(?:of|the|and|in|to)\s+){{0,2}}[A-Z0-9][\w'’-]*)*))"
MODULE = re.compile(rf"\b(?:[Mm]odule|[Cc]hapter),?\s+(?:(?:is|will be|shall be|called|named|the module)\s+)*{NAME}(?:\.mod\b)?")
CAMPAIGN = re.compile(rf"\b[Cc]ampaign\s+(?:(?:is|called|named)\s+)*{NAME}")
BEFORE = re.compile(r"\b(?:this(?: module| chapter| one)?|it)\s+(?:goes on|continues|comes|follows|begins|starts|is)\b[^.]*?\b(?:after|from|behind|where)\b|\b(?:this(?: module| chapter| one)?|it)\s+follows\s+(?:on\s+)?(?:the\s+)?(?:module|chapter)\b|\b(?:module|chapter) before (?:this|it)\b", re.I)
ON = re.compile(r"\b(?:goes on|go on|continues?|next|leads?|sends?|takes?|brings?|travels?|sails?|rides?|moves? on|follows?)\b", re.I)
STILL = r"(?:(?:not|never)\s+(?:be\s+|get\s+|been\s+)?|n['’]t\s+(?:be\s+|get\s+)?)lost"  # "are not lost" keeps them. "has lost her ring" is what a quest begins with
KEEP = re.compile(rf"^(?!.*\b(?:wants?|needs?|asks?)\b).*\b(?:remembers?|keeps?|saves?|stays?|kept|persists?|{STILL})\b.*\b(?:quests?|progress|how far)\b|\b(?:quests?|progress|how far)\b.*\b(?:stays?|kept|remembered|saved|persists?|persistent|{STILL})\b", re.I)
ENDS = re.compile(r"\b(?:story|campaign)\b[^.]*\b(?:ends? here|no longer goes on|does(?:n['’]t| not) go on)\b|\bno next (?:module|chapter)\b|\b(?:remove|delete|forget|take away)\b[^.]*\bnext (?:module|chapter)\b", re.I)
WHO = re.compile(r"(?:^|[,;.]\s*|\bthen\s+)(?P<who>[^,;.:]+?)\s+(?:sends?|takes?|brings?|leads?|guides?|ships?|sails?)\s+(?:the\s+|all\s+)?(?:players?|them|party|heroe?s|adventurers|you|everybody|everyone)\b", re.I)
STORY = "AU_STORY"  # a variable of the module with the Story that goes on, and the name that its lines have instead of a quest


class Story(NamedTuple):
    kind: str = ""  # on: to that module, before: from that one, keep: only remembered, ends: no longer on
    module: str = ""
    campaign: str = ""
    after: str = ""
    who: str = ""
    says: str = ""


def named(hit):
    return next((one for one in (*hit.groups()[:3], hit["bare"]) if one), "").strip()


def read(what, titles=()):
    """-> Story, or None if it is about no module. titles: the names of all quests"""
    text, says = " ".join(what.split()), ""
    if hit := questwords.LABEL.search(text):
        says, text = questwords.said(hit), text[:hit.start()] + text[hit.end():]
    campaign = named(hit) if (hit := CAMPAIGN.search(text)) else ""
    if ENDS.search(text):
        return Story("ends")
    module = next((name for hit in MODULE.finditer(text) if not (name := named(hit)).isdigit()), "").removesuffix(".mod")
    if not module:
        return Story("keep", campaign=campaign) if KEEP.search(text) else None
    if BEFORE.search(text):
        return Story("before", module, campaign)
    if not ON.search(text):
        return None
    after = next((title for title in sorted(titles, key=len, reverse=True) if re.search(rf"\b(?:after|once|when|as soon as)\s+(?:the quest\s+)?[\"'“‘]?{re.escape(title)}(?!\w)", text, re.I)), "")
    if not after and (hit := questwords.AFTER.search(text)) and not re.search(r"\bmodule\b", hit[0], re.I):
        after = hit["bare"] or next(one for one in hit.groups()[:3] if one)
    who = hit["who"].strip() if (hit := WHO.search(text)) and not re.search(r"\b(?:story|campaign|module|chapter|road|way|it)\b", hit["who"], re.I) else ""
    return Story("on", module, campaign, after, who, says)


def of(files):
    """The Story that goes on from this module, or None"""
    with contextlib.suppress(ValueError, TypeError, KeyError):
        return Story(**json.loads(variables_of(load_gff(files["module.ifo"])[0])[STORY]))


def file_of(module):
    """What its file is called without the agent's ending: that is the name which the game takes, whatever title the module has. A module on paper has no file, only a title"""
    path = module.plan.drv.module
    return path.stem.removesuffix("_agent") if path else store.spoken(load_gff(module.files["module.ifo"])[0].get("Mod_Name")) or "this module"


def base(words):
    """The name of a campaign database: the game takes 32 letters and digits, and nothing else"""
    return re.sub(r"[^A-Za-z0-9]+", "", words)[:32] or "CAMPAIGN"


def remembered(files, journal, campaign="", story=False):
    """{module.ifo} in which the module says in which database it is remembered how far everybody is, and which quests there are. {} if nothing is to be remembered. story: a Story that goes on, None: none any more"""
    root, kind = load_gff(files["module.ifo"])
    had = variables_of(root)
    if not (campaign := campaign or str(had.get("AU_CAMPAIGN") or "")):
        return {}
    own, ago = [], []
    for one in load_gff(journal)[0].get("Categories") or () if journal else ():
        (ago if str(one.get("Comment", "")).startswith(questing.AGO) else own).append(str(one.get("Tag", "")))
    with_variables(root, {"AU_CAMPAIGN": campaign, "AU_QUESTS": " ".join(own) or None, "AU_QUESTS_AGO": " ".join(ago) or None} | ({} if story is False else {STORY: json.dumps({name: value for name, value in story._asdict().items() if value}, ensure_ascii=False) if story else None}))
    for event in ("in", "got"):
        questing.hung(root, questing.EVENTS[event])
    new = packed(root, kind)
    return {"module.ifo": new} if new != files["module.ifo"] else {}


def made(module, story):
    """-> (what is told, {module.ifo, module.jrl}, the area to be looked at)"""
    files, here = module.files, file_of(module)
    journal = files.get("module.jrl", b"")
    had = str(variables_of(load_gff(files["module.ifo"])[0]).get("AU_CAMPAIGN") or "")
    campaign = base(story.campaign) if story.campaign else had or base(here)
    stays = f"How far everybody is in each quest is kept in the campaign database {campaign}, also when the game is closed."
    if story.kind == "keep":
        return [stays], remembered(files, journal, campaign), ""
    if story.kind == "ends":
        questing.taken_out(module, STORY)
        return ["The story ends in this module now. How far everybody is, is still kept."], remembered(files, journal, had, None) if had else {}, ""
    if story.kind == "before":
        return came_from(module, story, here, journal, had)
    known = [(tag, title, quest) for tag, title, quest in questing.known(files) if quest]
    after = next((row for row in known if story.after.lower() in (row[0].lower(), row[1].lower())), None) if story.after else known[-1] if known else None
    if story.after and not after:
        questing.before_it(files, questwords.Quest(after=story.after))  # says which there are
    who = story.who or (after[2].giver if after else "")
    if not who:
        raise ValueError(f"It isn't clear who sends the players there. \"Captain Rolf sends the players to the module {story.module}\", or name the quest after which it goes on. Nothing was changed.")
    those = questing.those_called(module, who)
    if not those:
        raise ValueError(f"Nobody is called {who!r}. There are: {questing.everybody(module)}. Nothing was changed.")
    questing.taken_out(module, STORY)
    area, n = those[0]
    name = questing.name_of(module.git(area)["Creature List"][n])
    says = story.says or f"The way to {story.module} is open. Are you ready to go?"
    when = {"if": questtalk.IF, "if_values": {"quest": STORY, "line": "next"} | ({"after": f"{after[0]}:{questing.OVER}"} if after else {})}
    line = {"text": says, "replies": [{"text": "Let us go.", "do": questtalk.DO, "do_values": {"next": story.module}, "replies": []}, {"text": "Not now."}]}
    how = questing.says(module, area, n, questing.with_code([{**line, **when}], ""), questing.with_code([{"text": "Where do we go from here?", **when, "replies": [line]}], "", 1), story.module)
    return ([f"The story goes on in the module {story.module}: {name} in {module.titles[area]} sends all players there{f' once {after[1]} is over' if after else ''}.", f"They say: \"{says}\" Other words: asks: \"...\" in the same sentence.", how, stays,
             f"In the module {story.module} say once: make_quest(what=\"this module goes on after the module {here}\"). Then the quests of here stand in the journal there, and new ones can come after them.",
             f"Tell the user: the game looks for {story.module}.mod in its folder modules, with exactly this name. It never takes the copy {story.module}_agent.mod, so update_original() comes before they try the way there."],
            remembered(files, journal, campaign, story._replace(who=who, after=after[1] if after else "")), area)


def came_from(module, story, here, journal, had):
    """The quests of the module before come into the journal of this one: the game writes only down what stands in there"""
    path = found(story.module, here)
    holder = store.Holder(path)
    try:
        theirs = holder["module.jrl"] if "module.jrl" in holder.names else b""
        said = variables_of(load_gff(holder["module.ifo"])[0])
    finally:
        holder.close()
    campaign = base(story.campaign) if story.campaign else str(said.get("AU_CAMPAIGN") or "") or had or base(story.module)
    root, kind = load_gff(journal or theirs) if journal or theirs else (None, None)
    old = [*(root.get("Categories") or ())] if journal else []
    tags = {str(one.get("Tag", "")): one for one in old}
    new, same = [], []
    for one in (load_gff(theirs)[0].get("Categories") or ()) if theirs else ():
        mine = tags.get(tag := str(one.get("Tag", "")))
        if mine is None or str(mine.get("Comment", "")).startswith(questing.AGO):
            new.append({**one, "Comment": gff.CExoString(f"{questing.AGO}{story.module}")})
        else:
            same.append(tag)
    if not new and not same:
        raise ValueError(f"{path.name} has no quest, so nothing goes on from there. Nothing was changed.")
    fresh = {str(one["Tag"]) for one in new}
    root["Categories"] = gff.List([gff.Struct(n, **one) for n, one in enumerate([*new, *(one for one in old if str(one.get("Tag", "")) not in fresh)])])
    journal = packed(root, kind)
    names = [store.spoken(one.get("Name")) or str(one["Tag"]) for one in new]
    told = [f"This module goes on after {story.module}: how far everybody was there stands in their journal as soon as they come in, from the campaign database {campaign}.",
            f"Quests from there: {', '.join(names) or 'none'}. A new one can wait for them: \"..., only after {names[-1] if names else 'NAME'}\"."]
    if same:
        told.append(f"Tell the user: both modules have a quest {', '.join(same)}, so it stays as it is here, and counts as the same one. Another name keeps them apart.")
    if not said.get("AU_CAMPAIGN"):
        told.append(f"{path.stem} remembers nothing yet. Open it and say: make_quest(what=\"the story goes on in the module {here}, campaign {campaign}\").")
    elif story.campaign and campaign != said["AU_CAMPAIGN"]:
        told.append(f"Tell the user: {path.stem} calls its campaign {said['AU_CAMPAIGN']}, so nothing of it is found under {campaign}. Both have to have one name.")
    return told, {"module.jrl": journal} | remembered(module.files, journal, campaign), ""


def found(name, here):
    """The file of the module before. The agent's copy comes first, for there the newest quests are"""
    for one in (f"{name}_agent.mod", f"{name}.mod", name):
        with contextlib.suppress(ValueError):
            if path := next((path for path in store.meant(one) if path.suffix.lower() in (".mod", ".nwm")), None):
                return path
    raise ValueError(f"No module is called {name!r}. Its file has to be in the folder modules of the game: say its name, or the whole path. Nothing was changed." if name.lower() != here.lower() else f"{name} is this module. Name the one before it. Nothing was changed.")


def listed(files):
    """What is to be told of the campaign when somebody asks for the quests -> [lines]"""
    said, story = variables_of(load_gff(files["module.ifo"])[0]), of(files)
    out = [f"How far everybody is in each quest is kept in the campaign database {said['AU_CAMPAIGN']}."] if said.get("AU_CAMPAIGN") else []
    if story:
        out.append(f"The story goes on in the module {story.module}: {story.who} sends all players there{f' once {story.after} is over' if story.after else ''}.")
        if not any(STORY.encode() in data for name, data in files.items() if name.endswith(".dlg")):
            out[-1] += " BUT NOBODY SAYS SO ANY MORE: say it once more."
    return out
