"""Puts a quest into a module: finds who asks for it and what it is about, makes what is missing, writes its three entries into the journal, the lines into the conversations, and hangs the script au_quest on whatever has
to happen. The course is the same for each of them: 10 somebody asked, 20 it is done, 30 they were thanked and paid. questwords.py reads the sentence, questlines.py has the words, questtalk.py the lines. Library "campaigns"."""
import json
import math
import re
from pathlib import Path
from typing import NamedTuple

from nwn import gff

import books
import dialogs
import fieldbook
import goods
import hoard
import homemade
import jobs
import living
import meant
import module_check
import naming
import questlines
import questtalk
import questwords
import whole
import yardstick
from creatures import text
from jobs import full_names, spot_of
from module_check import load_gff, packed, variables_of, with_variables
from terrain import found_file

SCRIPTS = Path(__file__).with_name("scripts")
OURS = "make_quest: "  # so begins the comment of a quest of ours in the journal, and behind it stands what was said
TAKEN, DONE, OVER = 10, 20, 30
EVENTS = {"creature": "ScriptDeath", "area": "OnEnter", "got": "Mod_OnAcquirItem", "in": "Mod_OnClientEntr"}
NEXT = {"ScriptDeath": "AU_NEXT_QUEST", "OnDeath": "AU_NEXT_QUEST", "OnUsed": "AU_NEXT_QUEST", "ScriptOnEnter": "AU_NEXT_QUEST", "OnEnter": "AU_NEXT_QUEST", "Mod_OnAcquirItem": "AU_NEXT_QUEST_GOT", "Mod_OnClientEntr": "AU_NEXT_QUEST_IN"}
AGO = "make_quest, begun in the module "  # so begins the comment of a quest whose place is another module of the same campaign
LONGEST = 24  # letters of a tag: the thing has it too, and the campaign database allows 32 for a name
# Which plain thing of the game looks like what somebody has lost
LIKE = ((r"rings?", "nw_it_mring021"), (r"amulets?|necklaces?|pendants?|lockets?|medallions?|talismans?|symbols?|medals?", "nw_it_mneck020"), (r"books?|tomes?|diary|diaries|journals?|ledgers?|recipes?|bible", "nw_it_book001"),
        (r"letters?|notes?|maps?|deeds?|contracts?|messages?|papers?|parchments?|plans?|wills?|orders?|passes|permits?", "nw_it_mmidmisc07"), (r"meat|hearts?|livers?|hams?|sausages?|steaks?", "nw_it_mmidmisc05"),
        (r"powder|flour|dust|salt|spices?|sugar|ash(?:es)?|sand", "nw_it_msmlmisc19"), (r"pelts?|hides?|furs?|skins?|leather|cloth|silk|wool|cloaks?|rags?|banners?|flags?|webs?", "nw_it_msmlmisc07"), (r"skulls?|heads?|idols?|statues?|statuettes?|figurines?", "nw_it_msmlmisc14"),
        (r"bones?|knuckles?|claws?|horns?|antlers?", "nw_it_msmlmisc13"), (r"teeth|tooth|fangs?|tusks?", "nw_it_msmlmisc06"), (r"eyes?|eggs?", "nw_it_msmlmisc09"), (r"tongues?|tails?|ears?|fingers?|hands?|paws?", "nw_it_msmlmisc10"), (r"feathers?|quills?", "nw_it_creitem201"),
        (r"blood|poisons?|vials?|waters?|oils?|elixirs?|medicines?|cures?|antidotes?|remed(?:y|ies)", "nw_it_msmlmisc17"), (r"ingots?|ores?|bars?|metal|iron|steel|tools?|gears?|nails?|coins?|purses?|horseshoes?", "nw_it_msmlmisc16"), (r"woods?|logs?|branch(?:es)?|planks?|sticks?|bark", "nw_it_msmlmisc18"),
        (r"herbs?|flowers?|plants?|roots?|leaves|leaf|berr(?:y|ies)|garlic", "nw_it_msmlmisc24"), (r"mushrooms?|belladonna|seeds?|moss", "nw_it_msmlmisc23"), (r"bottles?|jugs?|flasks?", "nw_it_thnmisc001"), (r"cups?|goblets?|steins?|mugs?|chalices?|grails?", "nw_it_thnmisc002"),
        (r"gems?|jewels?|rub(?:y|ies)|emeralds?|sapphires?|diamonds?|pearls?|stones?|gemstones?", "nw_it_gem001"), (r"fish(?:es)?", "nw_it_msmlmisc20"), (r"crystals?|shards?|orbs?|glass", "nw_it_msmlmisc11"))
OTHER, THING = "nw_it_msmlmisc11", "THE THING"


class Course(NamedTuple):
    """All that make() needs to know of a quest"""
    quest: questwords.Quest
    tag: str
    giver: tuple  # (area, number in its Creature List)
    level: int


class Module:
    """The files of a plan, each opened once, and which of them have changed"""
    def __init__(self, plan, haks):
        self.plan, self.haks, self.open, self.changed, self.new = plan, tuple(haks), {}, set(), {}
        self.titles = {name[:-4]: "" for name in self.plan.drv.check.files() if name.endswith(".git")}

    @property
    def files(self):
        return self.plan.drv.check.files() | self.new

    def root(self, name):
        if name not in self.open:
            self.open[name] = load_gff(self.files[name])
        return self.open[name][0]

    def git(self, area, changes=False):
        self.changed |= {f"{area}.git"} if changes else set()
        return self.root(f"{area}.git")

    def those(self, area):
        return self.git(area).get("Creature List") or ()

    def done(self):
        """{name: bytes} of all that is new or was changed"""
        return self.new | {name: packed(*self.open[name]) for name in self.changed}

    def on(self):
        return fieldbook.On(self.files, self.haks)


# ---- who and where ------------------------------------------------------------------------------------------------------------
def name_of(entry):
    return next(iter(full_names(entry)), "") or str(entry.get("Tag", "")) or "Somebody"


def those_called(module, words, area=""):
    """[(area, number)] of all in one area whom these words can mean: in this one, or in the first where there is somebody"""
    said = questwords.bare(words.split(":")[0].split(",")[0])
    for code in (area,) if area else sorted(module.titles):
        for name in dict.fromkeys((said, naming.singular(said))) if said else ():
            if hits := living.those_called(module.git(code), name, module.files):
                return [(code, n) for n in hits]
    return []


def area_called(module, words):
    """An area by its title or its file name, "" if there is none"""
    said = re.sub(r"^the\s+", "", words.strip().lower())
    return next((code for code, title in module.titles.items() if said and said in (code.lower(), re.sub(r"^the\s+", "", title.lower()))), "")


NEAR = 9  # meters from the middle of what is named: a well is a piece of the ground, 10 m wide


def exactly(module, quest, area=""):
    """Where in an area something is -> ("by", area, (x, y)) for "at the well", ("has", area, [(area, number)]) for "from the bandits", or ("", "", None). area: where one looks first"""
    if not quest.spot:
        return "", "", None
    said = area_called(module, quest.where)
    if quest.goal in ("fetch", "gather") and (those := those_called(module, quest.spot, said or area) or not said and those_called(module, quest.spot)):
        return "has", those[0][0], those
    at = next((code for code in dict.fromkeys([said] if said else filter(None, (area, *sorted(module.titles)))) if module.plan.finds(code, quest.spot)), "")  # a well can be a thing, or a piece of the ground
    return ("by", at, jobs.middle_of(module.plan.meant(at, quest.spot, spread=True))) if at else ("", "", None)


def near_it(boxes, spot):
    """The boxes near a spot, the nearest first. It may be one itself: "in the old chest" """
    far = lambda one: math.dist(spot_of(one)[:2], spot)
    return sorted((one for one in boxes if far(one) <= NEAR), key=far)


def in_words(quest, how):
    """What is said about such a place, before the name of the area -> (where it is, where it was lost)"""
    said = quest.spot if re.match(r"(?:the|an?|his|her|their|my|our)\s", quest.spot, re.I) or is_name(quest.spot) else f"the {quest.spot}"
    return {"by": (f" by {said}",) * 2, "has": (f" with {said}", f" to {said}")}.get(how, ("", ""))


def lived_in(module, besides):
    """Where somebody new belongs who asks for something: among most other people, and not where it shall be done. If nobody lives anywhere yet, where players begin"""
    first = str(load_gff(module.files["module.ifo"])[0].get("Mod_Entry_Area", "")).lower() if "module.ifo" in module.files else ""
    calm = lambda code: sum(int(one.get("FactionID", 0)) in (2, 3, 4) for one in module.those(code))
    return max(module.titles, key=lambda code: (code not in besides, calm(code), code.lower() == first), default="")


def some_place(module, giver):
    """Where something may be if nobody said it: the area with most enemies in it, rather not the one where they ask for it"""
    foes = lambda code: len(module.git(code).get("Encounter List") or ()) + sum(int(one.get("FactionID", 0)) == 1 for one in module.those(code))
    return max(module.titles, key=lambda code: (code != giver, foes(code), code))


def level_in(module, area):
    if own := hoard.variable(module.git(area), yardstick.OURS):
        return int(own)
    return yardstick.level_there(module.git(area), module.files, yard=yardstick.Yard(module.haks)) or 1


# ---- what is asked for ----------------------------------------------------------------------------------------------------------
def looks_like(name, wares):
    """The code of a plain thing of the game with the look of this one, and what that is called if it only comes near"""
    head = re.split(r"\s+(?:of|from|for|with)\s", name.lower())[0]
    last = next((code for words, code in LIKE if re.search(rf"\b(?:{words})$", head)), "")
    if last and any(ware.code == last for ware in wares):
        return last, ""
    if plain := next((one for said in (name, head, head.split()[-1]) for one in homemade.THINGS if one.said and re.fullmatch(one.said, said, re.I)), None):  # honey cakes had the look of a crystal
        return plain.code, ""
    if exact := goods.called(head, wares):
        return exact[0], ""
    kind = goods.good(head.split()[-1], wares)
    if some := sorted((ware for ware in goods.those_of(kind, wares) if not ware.own), key=lambda ware: (ware.magic, ware.price)) if kind and kind.title else []:
        return some[0].code, ""
    ware = next((ware for ware in wares if ware.code == OTHER), None) or min((ware for ware in wares if not ware.magic), key=lambda ware: ware.price)
    return ware.code, ware.name


def thing(module, course, wares):
    """The blueprint of what this quest is about: a plain thing of the game with its own name, and nobody can sell or lose it -> (its code, what it looks like if there is nothing better)"""
    quest, title = course.quest, questwords.capital(naming.singular(course.quest.what) if course.quest.many != 1 else course.quest.what)
    code = next((name[:-4] for name in sorted(module.files) if name.endswith(".uti") and str(load_gff(module.files[name])[0].get("Tag", "")) == course.tag), "") or meant.file_name(f"q {title}", {name[:-4] for name in module.files})
    like, near = looks_like(quest.what, wares)
    plain = next((homemade.blueprint(one) for one in homemade.THINGS if one.code == like), None)
    root, kind = load_gff(module.files.get(f"{like}.uti") or plain or found_file(f"{like}.uti", module.haks)[0])
    root |= {"LocalizedName": text(title), "Tag": gff.CExoString(course.tag), "TemplateResRef": gff.ResRef(code), "Plot": gff.Byte(1), "Identified": gff.Byte(1), "StackSize": gff.Word(1), "Comment": gff.CExoString(f"{OURS}{quest.title}"),
             "Description": text(""), "DescIdentified": text(f"{title}.")}
    if quest.goal in ("fetch", "gather"):
        waits_for(root, course)
    module.new[f"{code}.uti"] = packed(root, kind)
    return code, near


def waits_for(entry, course, many=0, beside=""):
    """The variables with which au_quest knows what it means that this is found, dead or reached"""
    had, n = variables_of(entry), 1
    while had.get(f"AU_QUEST_{n}") not in (None, course.tag):
        n += 1
    with_variables(entry, {f"AU_QUEST_{n}": course.tag, f"AU_QUEST_{n}_FROM": TAKEN, f"AU_QUEST_{n}_TO": DONE, f"AU_QUEST_{n}_MANY": many or max(1, course.quest.many), f"AU_QUEST_{n}_WITH": beside or None})


def hung(entry, event):
    """au_quest comes into an event, and what ran there still runs before it"""
    if "au_quest" not in (those := module_check.scripts_of(entry, event)):
        module_check.fits(those, event, "au_quest")
        before = next((name for name in those if not module_check.keeps_in(name, event)), "")
        module_check.set_script(entry, event, "au_quest")
        with_variables(entry, {NEXT[event]: before or None})


def put_into(module, area, code, many, boxes):
    """So many of a thing into the best hiding places of an area -> where it lies, in words"""
    root = module.git(area, changes=True)
    ways = module.plan.ways(area)
    if not boxes:  # the chest that was put there for it. One of a hak may be only something to look at
        boxes = [*root["Placeable List"]][-1:]
        boxes[0] |= {"HasInventory": gff.Byte(1), "Useable": gff.Byte(1), "Static": gff.Byte(0)}
    order = hoard.ranked(boxes, ways)
    some = order[:1] if many == 1 else [one for one in order if id(one) in hoard.spread(boxes, min(many, len(order)), ways)]
    for n, box in enumerate(some):
        share = many // len(some) + (n < many % len(some))
        fieldbook.set_in("placeable", box, {"Add Items": f"{code} x{share}" if share > 1 else code}, module.on())
    said = [f"in {re.sub(r'^(?=[^A-Z])', 'the ', name_of(one))} at {spot_of(one)[0]:.0f}, {spot_of(one)[1]:.0f}" for one in some]
    return " and ".join(filter(None, (", ".join(said[:-1]), said[-1]))) if len(said) < 5 else f"in {len(said)} chests and other containers"


def boxes_in(module, area):
    """What players can open and look into"""
    return [one for one in module.git(area).get("Placeable List") or () if int(one.get("HasInventory", 0)) and int(one.get("Useable", 0)) and not int(one.get("Static", 0))]


def carried(module, those, code, many):
    """What has to be gathered is carried by whoever it comes from: ten pelts by six wolves are two each. Only dead they give it"""
    share = -(-many // len(those))
    for area, n in those:
        fieldbook.set_in("creature", module.git(area, changes=True)["Creature List"][n], {"Add Items": f"{code}{f' x{share}' * (share > 1)} (drops)"}, module.on())
    return share


def callers(module, area, words):
    """[(encounter, [its entries for this kind])] of those in an area that call somebody of this name"""
    out, said = [], questwords.bare(naming.singular(words)).lower()
    for one in module.git(area).get("Encounter List") or ():
        hits = []
        for row in one.get("CreatureList") or ():
            code = str(row.get("ResRef", "")).lower()
            try:
                fields, magic = load_gff(module.files.get(f"{code}.utc") or found_file(f"{code}.utc", module.haks)[0])
            except ValueError:
                continue
            if re.search(rf"\b{re.escape(said)}\b", " ".join((*full_names(fields), str(fields.get("Tag", "")).replace("_", " "))).lower()):
                hits.append((row, code, fields, magic))
        if hits:
            out.append((one, hits))
    return out


def by_encounter(module, area, calls, change):
    """Those whom an encounter calls come from their blueprint, so a copy of that gets what the quest needs, and the encounter calls the copy. A copy that only these encounters call stays the one it is"""
    module.git(area, changes=True)
    made, here = {}, {id(row) for _, hits in calls for row, *_ in hits}
    for _, hits in calls:
        for row, code, fields, magic in hits:
            if code not in made:
                own = code.startswith("q_") and f"{code}.utc" in module.files and not called_elsewhere(module, code, here)
                made[code] = new = code if own else meant.file_name(f"q {code}", {name[:-4] for name in module.files})
                change(fields)
                fields["TemplateResRef"] = gff.ResRef(new)
                module.new[f"{new}.utc"] = packed(fields, magic)
            row["ResRef"] = gff.ResRef(made[code])


def called_elsewhere(module, code, here):
    """Whether somebody of this blueprint stands in the module, or another encounter than these calls them"""
    is_it = lambda one, name: str(one.get(name) or "").lower() == code
    return any(is_it(one, "TemplateResRef") for area in module.titles for one in module.those(area)) or any(
        is_it(row, "ResRef") and id(row) not in here for area in module.titles for one in module.git(area).get("Encounter List") or () for row in one.get("CreatureList") or ())


# ---- the lines ------------------------------------------------------------------------------------------------------------------
def when(course, line, first=0, last=0, **more):
    return {"if": questtalk.IF, "if_values": {"quest": course.tag, "line": line} | ({"from": first} if first else {}) | ({"to": last} if last else {}) | more}


def does(course, to, **more):
    return {"do": questtalk.DO, "do_values": {"quest": course.tag, "to": to} | {name: value for name, value in more.items() if value}, "quest": course.tag, "quest_entry": to}


def lines_for(course, said, gives, after, who=""):
    """-> (the lines with which whoever asks begins, the answers of a player in a conversation of the user), by how far the quest is. who: the tag of whoever has to come home"""
    quest, tag = course.quest, course.tag
    many = {"many": quest.many} if quest.many > 1 else {}
    ready = {"fetch": (TAKEN, {"has": tag}), "gather": (TAKEN, {"has": tag} | many), "home": (DONE, {"near": who})}.get(quest.goal, (DONE, {}))
    pays = does(course, OVER, takes=tag if quest.goal in ("fetch", "gather") else "", many=many.get("many"), gives=gives, gold=quest.gold, xp=quest.xp, stays=who if quest.goal == "home" and not quest.to else "")
    thanks = {"text": said["thanks"], **pays, "replies": [{"text": questlines.BYE}]}
    early = when(course, "thanks", 0, 0, has=tag, **many) if quest.goal in ("fetch", "gather") else when(course, "thanks", did=1, times=max(1, quest.many)) if quest.goal in ("kill", "reach") else None
    goes = {"text": said["goes"], **does(course, TAKEN, gives=THING if quest.goal == "bring" else "", gives_many=many.get("many") if quest.goal == "bring" else ""), "replies": []}
    takes = {"text": questlines.YES, "replies": [*([{**thanks, **early}] if early else []), goes]}
    asks = {"text": said["asks"], "replies": [takes, {"text": questlines.NO}]}
    waits = {"text": said["waits"], "replies": [{"text": questlines.WHAT, "replies": [{"text": said["asks"].rsplit(". ", 1)[0].rstrip("?") + "." if ". " in said["asks"] else said["asks"], "replies": []}]}, {"text": "Not yet."}]}
    may = {name: value for name, value in (("after", f"{after}:{OVER}" if after else ""), ("level", quest.level)) if value}
    conditions = {"thanks": when(course, "thanks", ready[0], OVER - 1, **ready[1]), "asks": when(course, "asks", 0, TAKEN - 1, **may), "waits": when(course, "waits", TAKEN, OVER - 1), "later": when(course, "later", OVER)}
    first = [{**line, **conditions[name]} for name, line in (("thanks", thanks), ("asks", asks), ("waits", waits), ("later", {"text": said["later"], "replies": []}))]
    words = {"thanks": said["ready"], "asks": questlines.HELP, "waits": questlines.WHAT}
    answers = [{"text": words[name], **conditions[name], "replies": [{**line, "if": "", "if_values": {}}]} for name, line in (("thanks", thanks), ("asks", asks), ("waits", {"text": waits["replies"][0]["replies"][0]["text"], "replies": []}))]
    return first, answers


def with_code(lines, code, depth=0):
    """The blueprint of the thing has a name only when it is made, and these lines are written before that. depth: 1 for what a player says"""
    lines = [dialogs.line_of(line, depth) for line in lines]
    for line in dialogs.every(lines):
        if values := line.get("do_values"):
            line["do_values"] = {name: code if value == THING else value for name, value in values.items()}
    return lines


def speaks(module, entry, file):
    """Somebody has this conversation from now on, and their blueprint with them if it had the same one: else a new conversation for that blueprint would pass them by"""
    code, before = f"{str(entry.get('TemplateResRef') or '').lower()}.utc", str(entry.get("Conversation") or "").lower()
    entry["Conversation"] = gff.ResRef(file)
    alike = [one for area in module.titles for one in module.those(area) if f"{str(one.get('TemplateResRef') or '').lower()}.utc" == code]
    if code in module.files and len(alike) == 1 and str((fields := module.root(code)).get("Conversation") or "").lower() == before:
        fields["Conversation"] = gff.ResRef(file)
        module.changed.add(code)


def says(module, area, n, first, answers, title):
    """Somebody gets these lines -> how players come to them"""
    entry, files = module.git(area, changes=True)["Creature List"][n], module.files
    talk, name = str(entry.get("Conversation") or "").lower(), name_of(entry)
    had = files.get(f"{talk}.dlg") if talk else None
    if talk and had is None:
        try:
            had = found_file(f"{talk}.dlg", module.haks)[0]
        except ValueError:
            pass
    others = sum(str(one.get("Conversation") or "").lower() == talk for code in module.titles for one in module.those(code)) > 1 if had else False
    data = had or dialogs.written([{"text": questtalk.USUAL, "replies": []}])
    is_whole = bool(had) and questtalk.is_whole(had)
    new = questtalk.answered(data, answers) if is_whole and answers else questtalk.first_said(data, first)
    file = talk if had and not others and f"{talk}.dlg" in files else meant.file_name(f"{name} {title}" if had else name, {one[:-4] for one in files if one.endswith(".dlg") and not questtalk.is_empty(files[one])})
    speaks(module, entry, file)
    module.new[f"{file}.dlg"] = new
    copied = f" That conversation belongs to others as well, so {name} has a copy of it now: {file}." if had and others else ""
    return (f"In the conversation with {name} players can say \"{answers[1]['text'] if len(answers) > 1 else answers[0]['text']}\"" if is_whole and answers else f"A click on {name} is enough") + f".{copied}"


# ---- all of it ------------------------------------------------------------------------------------------------------------------
def title_for(quest, giver, goal_at):
    to, what = questwords.capital(questwords.bare(questlines.named(quest.to))), questwords.capital(quest.what)
    return quest.title or {"fetch": what if "'s " in quest.what else f"The {what}", "gather": what, "kill": f"The {what}", "bring": f"{'A ' if quest.many == 1 else ''}{what} for {to}", "talk": f"A Word with {'the ' * quest.to.lower().startswith(('the ', 'a ', 'an '))}{to}",
                           "reach": f"The Way to {questlines.goal_place(goal_at)}", "home": f"The Way to {questlines.goal_place(goal_at)}" if quest.to else f"{questwords.capital(questlines.named(giver))}'s {what}" if re.search(questlines.KIN, quest.what, re.I) else what if quest.what[:1].isupper() else f"The {what}"}[quest.goal]


def only(title, giver, taken):
    """A name that no other quest has: in the journal nobody could tell two of the same name apart, and "remove the quest The Goblins" would mean both"""
    those = {one.lower() for one in taken}
    return next(name for n in range(99) if (name := title if not n else f"{title}, for {questlines.named(giver)}{f' ({n})' * (n > 1)}").lower() not in those)


def tag_for(title, files):
    """A tag that no quest and nothing else in the module has"""
    stem = re.sub(r"[^A-Z0-9]+", "_", re.sub(r"^(?:THE|AN?) ", "", title.upper()).replace("'S ", "S ")).strip("_") or "QUEST"
    while len(stem) > LONGEST - 3:
        stem = stem.rpartition("_")[0] if "_" in stem else stem[:LONGEST - 3]
    those = [data.upper() for name, data in files.items() if name.endswith((".git", ".uti", ".jrl")) and not (name.endswith(".uti") and OURS.encode() in data)]  # the thing of a quest that is gone gives its name back
    return next(tag for n in range(1, 99) if (as_field := len(tag := stem if n == 1 else f"{stem}_{n}").to_bytes(4, "little") + tag.encode()) and not any(as_field in data for data in those))


def known(files):
    """[(tag, name, Quest or None if somebody wrote it by hand)] of the journal"""
    out = []
    for one in books.quests(files):
        comment = str(one.get("Comment", ""))
        ours = None
        if comment.startswith(OURS):
            try:
                ours = questwords.Quest(**json.loads(comment.removeprefix(OURS)))
            except (ValueError, TypeError):
                pass
        out.append((str(one.get("Tag", "")), goods.yardstick.store.spoken(one.get("Name")) or str(one.get("Tag", "")), ours))
    return out


def in_journal(quest, tag, said, files):
    values = {"Name": quest.title, "10": said["10"], "20": said["20"], "30 end": said["30"], "XP": 0, "Comment": OURS + json.dumps({name: value for name, value in quest._asdict().items() if value != quest._field_defaults[name]}, ensure_ascii=False)}
    return books.changed("journal", tag, values, files)[0]


def in_module(files):
    """module.ifo, in which somebody who gets a thing is asked for quests, too, or {} if it does so already"""
    root, kind = load_gff(files["module.ifo"])
    if "au_quest" in module_check.scripts_of(root, EVENTS["got"]):
        return {}
    hung(root, EVENTS["got"])
    return {"module.ifo": packed(root, kind)}


def script_files():
    return {f"{name}{end}": (SCRIPTS / f"{name}{end}").read_bytes().replace(b"\r\n", b"\n") if end == ".nss" else (SCRIPTS / f"{name}{end}").read_bytes() for name in ("au_quest", "au_quest_if") for end in (".nss", ".ncs")}


def taken_out(module, tag):
    """Takes a quest out of all files but the journal: its lines, what hangs on creatures and areas, and its thing wherever it lies"""
    for name in [name for name in module.files if name.endswith(".dlg")]:
        if tag.encode() in module.files[name] and (data := questtalk.without(module.files[name], tag)) is not None:
            module.new[name] = data
            for area in module.titles if questtalk.is_empty(data) else ():  # they had nothing to say before
                for one in module.those(area):
                    if str(one.get("Conversation") or "").lower() == name[:-4]:
                        speaks(module, one, "")
                        module.changed.add(f"{area}.git")
    for area in module.titles:
        had = module.git(area)
        if tag.encode() not in module.files[f"{area}.git"] and not any(tag_of(module.files, it) == tag for one in had.get("Placeable List") or () for it in one.get("ItemList") or ()):
            continue
        root = module.git(area, changes=True)
        for one in (*(root.get("Creature List") or ()), *(root.get("Placeable List") or ()), root):
            forget(one, tag)
            if one is not root and (lies := one.get("ItemList")):
                left = [it for it in lies if tag_of(module.files, it) != tag]
                one["ItemList"] = lies if len(left) == len(lies) else gff.List(left)


def tag_of(files, item):
    """The tag of a thing in a chest or on a creature. What was put there in a preview only names its blueprint"""
    if tag := str(item.get("Tag", "")):
        return tag
    name = f"{str(item.get('InventoryRes') or '').lower()}.uti"
    return str(load_gff(files[name])[0].get("Tag", "")) if name in files else ""


def forget(entry, tag):
    had = variables_of(entry)
    ends = ("", "_FROM", "_TO", "_MANY", "_WITH")
    rows = [tuple(had.get(f"AU_QUEST_{n}{end}") for end in ends) for n in range(1, 99) if f"AU_QUEST_{n}" in had]
    if not any(row[0] == tag for row in rows):
        return
    left = [row for row in rows if row[0] != tag]
    with_variables(entry, {f"AU_QUEST_{n}{end}": value for n, row in enumerate(left, 1) for end, value in zip(ends, row)}, lambda name: re.fullmatch(r"AU_QUEST_\d+(?:_(?:FROM|TO|MANY|WITH))?", name))
    if not left:
        module_check.taken_out(entry, "ScriptDeath", "au_quest")


# ---- what is still missing -------------------------------------------------------------------------------------------------------
def opened(work, haks):
    module = Module(work.plan(), haks)
    module.titles = {code: work.shown_name(code) or code for code in module.titles}
    return module


def somebody(module):
    """Whether words name somebody who is there, for questwords.read"""
    return lambda words: bool(those_called(module, words))


def everybody(module, area=""):
    names = [f"{name_of(one)}{'' if area else f' in {module.titles[code]}'}" for code in ([area] if area else sorted(module.titles)) for one in module.those(code)]
    return ", ".join(dict.fromkeys(names[:30])) or "nobody"


def deepest(module, area):
    """The free spot that is farthest from where players come in"""
    ways, ground = module.plan.ways(area), module.plan.ground(area)
    for far, cell in sorted(((far, cell) for cell, far in ways.far.items()), reverse=True):
        if ground.free(*ways.spot(cell), 1.0):
            return tuple(round(one, 1) for one in ways.spot(cell))
    return None


def new_one(words, many=1):
    """How make_person hears of somebody who isn't there: "the goblin chief" -> "a goblin chief", "wolves" -> "three wolves" """
    said = questwords.bare(words)
    if many != 1:
        return f"{many} {said}"
    return f"a{'n' * (said[:1].lower() in 'aeiou')} {said}"


def is_name(words):
    """Marta and Captain Rolf are somebody of whom only the user knows more, a goblin chief is described well enough"""
    said = questwords.bare(words.split(",")[0])
    return ":" not in words and said[:1].isupper() and "," not in words


class Needs(NamedTuple):
    """Where a quest takes place"""
    giver_at: str  # the area
    goal_at: str
    many: int      # so many have to die
    enemies: bool = False  # they were only made for it, so they are enemies, whatever they look like


def needs(module, quest, area):
    """-> (Needs, [(tool of the engine, what it is called with, in which words that is told)] of what has to be made before)"""
    calls = []
    at = [(code, n) for code, n in those_called(module, quest.giver, area)] or ([] if area else those_called(module, quest.giver))
    giver_at = at[0][0] if at else area or lived_in(module, {area_called(module, quest.where), area_called(module, quest.to)})
    if not giver_at:
        raise ValueError("This module has no area yet, so nobody can ask for anything. First: new_area(...). Nothing was changed.")
    if not at:
        calls.append(person(module, quest.giver, giver_at))
    goal_at = area_called(module, quest.where) or (area_called(module, quest.to) if quest.goal == "home" else "")
    how, there_at, what = exactly(module, quest, area or giver_at)
    if theirs := quest.held and not how:  # "back from the bandits", and there are none yet
        how, goal_at = "has", goal_at or some_place(module, giver_at)
        calls.append(person(module, quest.spot, goal_at, 3 if naming.singular(questwords.bare(quest.spot)) != questwords.bare(quest.spot) else 1, deepest(module, goal_at)))
    goal_at = goal_at or there_at
    if (quest.where or quest.spot) and not goal_at:
        raise ValueError(f"No area is called {quest.where or quest.spot!r}, and nothing and nobody in one is. The areas are: {', '.join(module.titles.values())}. Say one of them, or a thing that stands there, or new_area makes it first. "
                         "Nothing was changed.")
    walks = quest.goal == "home" and quest.to  # to another area, and it begins beside who asks
    who = quest.what if quest.goal in ("home", "kill") else quest.to if quest.goal in ("bring", "talk") else ""
    stands = giver_at if walks else goal_at
    there = [one for one in those_called(module, who, stands) if one not in at or walks] if who else []
    many = quest.many
    if quest.goal == "kill":
        calling = [] if there else [code for code in ([goal_at] if goal_at else sorted(module.titles)) if callers(module, code, who)]
        goal_at = goal_at or (there[0][0] if there else calling[0] if calling else some_place(module, giver_at))
        comes = sum(int(one.get("MaxCreatures", 1)) for one, _ in callers(module, goal_at, who)) if calling else 0
        many = quest.many or len(there) or comes or 3
        if many > len(there) and not comes:
            calls.append(person(module, who, goal_at, many - len(there), deepest(module, goal_at)))
    elif who:
        goal_at = goal_at or (there[0][0] if there else some_place(module, giver_at) if quest.goal == "home" else giver_at)
        if not there and not questwords.same(who, quest.giver):  # who asks to be taken along is made once
            calls.append(person(module, who, giver_at if walks else goal_at, 1, deepest(module, goal_at) if quest.goal == "home" and not walks else None))
    goal_at = goal_at or some_place(module, giver_at)
    if how == "by" and quest.goal in ("fetch", "gather") and not near_it(boxes_in(module, goal_at), what):
        calls.append(("place", {"area": goal_at, "things": [{"kind": "placeable", "what": "Chest", "next_to": quest.spot}]}))
    elif not how and (quest.goal == "fetch" and not boxes_in(module, goal_at) or quest.goal == "gather" and not boxes_in(module, goal_at) and not carriers(module, quest, goal_at)):
        spot = deepest(module, goal_at)
        if spot:
            calls.append(("place", {"area": goal_at, "things": [{"kind": "placeable", "what": "Chest", "x": spot[0], "y": spot[1]}]}))
    if (quest.goal == "reach" or walks) and goal_at == giver_at:
        raise ValueError(f"{quest.giver} stands in {module.titles[giver_at]} already. Name another area: {', '.join(title for code, title in module.titles.items() if code != giver_at) or 'there is only this one, so new_area first'}. Nothing was changed.")
    return Needs(giver_at, goal_at, many, theirs or quest.goal == "kill" and not there and bool(calls)), calls


def person(module, words, area, many=1, spot=None):
    if is_name(words):
        raise ValueError(f"Nobody is called {questwords.bare(words)!r}. There are: {everybody(module)}. Somebody new needs a few words, and then this quest again: make_person(who=\"{questwords.bare(words)}: a guard in chainmail\", area=\"{area}\"). "
                         "Nothing was changed.")
    return "make_person", {"who": words if ":" in words or "," in words else new_one(words, many), "area": area} | ({"x": spot[0], "y": spot[1]} if spot else {})


def carriers(module, quest, area):
    """Those from whom comes what has to be gathered: wolves have wolf pelts"""
    words = naming.singular(quest.what).split()
    return next((those for n in range(len(words) - 1, 0, -1) if (those := those_called(module, " ".join(words[:n]), area))), [])


# ---- made ------------------------------------------------------------------------------------------------------------------------
def made(module, quest, there, wares, tag=""):
    """Writes the quest into the files of the module -> (what is told, {module.jrl and module.ifo: bytes}, the names of the conversations that somebody got)"""
    files, told = module.files, []
    giver = those_called(module, quest.giver, there.giver_at)[0]
    asker = module.git(giver[0])["Creature List"][giver[1]]
    name, goal_title = name_of(asker) if is_name(quest.giver) else quest.giver.split(":")[0].split(",")[0].strip(), module.titles[there.goal_at]  # "an old hermit" is the old hermit for all, and no Hermit
    level = quest.level or level_in(module, there.goal_at)
    quest = quest._replace(many=there.many if quest.goal == "kill" else quest.many)
    if not (quest.gold or quest.xp or quest.gives or quest.free):
        quest = quest._replace(gold=50 * level, xp=100 * level)
        told.append(f"Tell the user: nothing was said about a reward, so it is {quest.gold} gold and {quest.xp} XP, as fits for level {level}. \"the quest pays 200 gold and 300 xp\" changes it.")
    quest = quest._replace(title=quest.title or only(title_for(quest, name, goal_title), name, [title for other, title, _ in known(files) if other != tag]))
    course = Course(quest, tag or tag_for(quest.title, files), giver, level)
    after = before_it(files, quest)
    gives = ""
    if quest.gives:
        gives, what = reward(quest.gives, wares, level)
        quest = quest._replace(gives=what)
    how, _, spot = exactly(module, quest, there.goal_at)
    if quest.spot and not how:
        told.append(f"Nothing in {goal_title} is called {quest.spot!r}, so it is somewhere else there. Put such a thing there first, then say the quest again.")
    said = questlines.words_of(quest, module.titles[there.giver_at], goal_title if quest.where or quest.spot or quest.to or quest.goal in ("fetch", "kill", "reach", "home") else "", name, in_words(quest, how))
    walks, other, code, where = quest.goal == "home" and bool(quest.to), None, "", ""
    if quest.goal in ("bring", "talk", "home"):
        words, at = (quest.what, there.giver_at if walks else there.goal_at) if quest.goal == "home" else (quest.to, there.goal_at)
        other = next(iter(one for one in those_called(module, words, at) if one != giver or walks), None)
        if other is None:
            raise ValueError(f"Nobody in {module.titles[at]} is called {words!r}. There are: {everybody(module, at)}. Nothing was changed.")
    who = str(module.git(other[0])["Creature List"][other[1]].get("Tag", "")) if other else ""
    if quest.goal in ("fetch", "gather", "bring"):
        code, near = thing(module, course, wares)
        if near:
            told.append(f"Tell the user: the game has nothing that looks like {quest.what}, so it looks like a {near}. make_thing gives it a look of its own.")
    if quest.goal in ("fetch", "gather"):
        those = spot[:quest.many or 1] if how == "has" else carriers(module, quest, there.goal_at) if quest.goal == "gather" and not how else []
        if those:
            share = carried(module, those, code, quest.many)
            for area, n in spot if there.enemies and how == "has" else ():
                hostile(module, module.git(area, changes=True)["Creature List"][n])
            told += calm(module, those) if how == "has" else []
            where = f"{len(those)} x {name_of(module.git(those[0][0])['Creature List'][those[0][1]])} in {goal_title} carr{'y' if len(those) > 1 else 'ies'} {share} each"
        else:
            where = f"{'It lies' if quest.many == 1 else 'They lie'} {put_into(module, there.goal_at, code, quest.many, near_it(boxes_in(module, there.goal_at), spot)[:quest.many or 1] if how == 'by' else boxes_in(module, there.goal_at))} in {goal_title}{in_words(quest, how)[0]}"
            if not how and module.plan.ways(there.goal_at).guessed:
                told.append(f"No way leads into {goal_title} yet, so nobody knows which end of it is the far one. After link_areas say the same quest once more: then it lies far from where players come in.")
            if not how and quest.goal == "gather" and len(quest.what.split()) > 1 and not looks_like(quest.what, wares)[0].startswith(homemade.MARK):  # nobody is called honey
                told.append(f"Nobody in {goal_title} is called {' '.join(quest.what.split()[:-1])}. If some come there, say the same once more, and then they carry it.")
    elif quest.goal == "kill":
        where = condemned(module, course, there, giver)
        told += calm(module, [one for one in those_called(module, quest.what, there.goal_at) if one != giver])
    elif quest.goal == "reach" or walks:
        arrives(module, there.goal_at, course, who if walks else "")
        where = f"It is done as soon as they come into {goal_title}{f' together with {quest.what}' * walks}"
    first, answers = lines_for(course, said, gives, after, who)
    first, answers = with_code(first, code), with_code(answers, code, 1)
    beside = []
    if other:
        line = {"bring": {"text": said["given"], **does(course, DONE, takes=course.tag, many=quest.many if quest.many > 1 else ""), **when(course, "gives", TAKEN, DONE - 1, has=course.tag, **({"many": quest.many} if quest.many > 1 else {})), "replies": []},
                "talk": {"text": said["given"], **does(course, DONE), **when(course, "gives", TAKEN, DONE - 1), "replies": []},
                "home": {"text": said["joins"], **when(course, "gives", TAKEN, OVER - 1 if not walks else DONE - 1), "replies": [{"text": questlines.COME, **does(course, TAKEN if walks else DONE, joins=1), "replies": []}, {"text": questlines.NO}]}}[quest.goal]
        beside = [line]
        if walks:  # whoever arrives there thanks and pays, and whoever asked for it only knows of it
            thanks = first[0]
            beside.insert(0, {**thanks, **when(course, "thanks", DONE, OVER - 1)})
        beside = with_code(beside, code)
        if walks:
            if other != giver:
                first, answers = first[1:], answers[1:]
            else:
                paid = {"text": questlines.THERE, **when(course, "thanks", DONE, OVER - 1), "replies": [{**beside[0], "if": "", "if_values": {}}]}
                goes = {"text": questlines.COME, **when(course, "gives", TAKEN, DONE - 1), **does(course, TAKEN, joins=1), "replies": []}
                first, answers = [beside[0], first[1], beside[1], first[3]], [*with_code([paid], code, 1), answers[1], *with_code([goes], code, 1)]
    how, names = [says(module, *giver, first, answers, quest.title)], []
    if other and other != giver:
        how.append(says(module, *other, beside, [], quest.title))
    names = [str(module.git(area)["Creature List"][n]["Conversation"]) for area, n in dict.fromkeys(filter(None, (giver, other)))]
    each = " and ".join(filter(None, (f"{quest.gold:,} gold" * bool(quest.gold), f"{quest.xp:,} XP" * bool(quest.xp))))
    pays = " and ".join(filter(None, (f"{each} for each player of the party" * bool(each), quest.gives))) or "nothing"
    lines = [f"Quest {quest.title} ({course.tag}): {questlines.named(name)} in {module.titles[there.giver_at]} asks for it, for {pays}.", *([f"{where}."] if where else []),
             f"Journal: 10 \"{said['10']}\" 20 \"{said['20']}\" 30 \"{said['30']}\"", f"They say: \"{said['asks']}\" and at the end \"{said['thanks']}\" Other words: \"the quest {quest.title} asks: '...' thanks: '...'\".", *how, *told]
    return lines, in_journal(quest, course.tag, said, files) | in_module(files), names


def before_it(files, quest):
    """The tag of the quest that has to be over first, "" if none has to"""
    after = next((one for one, title, _ in known(files) if quest.after.lower() in (one.lower(), title.lower())), "") if quest.after else ""
    if quest.after and not after:
        raise ValueError(f"No quest is called {quest.after!r}, so none can come after it. {books.there(files, 'journal')}. Nothing was changed.")
    return after


def looked_through(module, quest, wares, goal_at=""):
    """Raises for all that made() would refuse. It comes before the first person and the first chest are made for the quest: "Nothing was changed" has to be true"""
    before_it(module.files, quest)
    if quest.gives:
        reward(quest.gives, wares, 1)
    if goal_at and (ground := module.plan.ground(goal_at)).bare():
        raise ValueError(f"{module.plan.no_room(goal_at, ground)} Then the same quest once more. Nothing was changed.")


def reward(words, wares, level):
    """-> (the code of what somebody gives, what it is called): the thing of this name, else the one of this kind that fits for the level"""
    if codes := goods.called(words, wares):
        ware = next(ware for ware in wares if ware.code == codes[0])
        return ware.code, ware.name
    kind = goods.good(words, wares, tuple(ware for ware in wares if ware.own))
    some = sorted(goods.those_of(kind, wares), key=lambda ware: ware.price) if kind and (kind.title or kind.codes) else []
    if not some:
        raise ValueError(f"The game has no {words!r}, so nobody can give it. make_thing or edit_blueprint makes one of this name first, or name another reward. Nothing was changed.")
    used_up = all(re.search(r"\b(?:Potions|Scrolls)\b", ware.path) for ware in some)  # drunk or read once: no more than the quest would pay in gold
    fits = [ware for ware in some if ware.price <= (50 * level if used_up else 500 * level * level)] or some[:1]
    return fits[-1].code, fits[-1].name


def calm(module, those):
    """What the user has to know if somebody whom players must kill is no enemy of theirs"""
    peaceful = [module.git(area)["Creature List"][n] for area, n in those if module.git(area)["Creature List"][n].get("FactionID") in (2, 3, 4)]
    return [f"Tell the user: {name_of(peaceful[0])} is no enemy of players, so they have to strike first. set_properties with {{\"Faction\": \"Hostile\"}} makes one of them."] if peaceful else []


def hostile(module, entry):
    """An enemy from now on, and so is each one that somebody places later"""
    entry["FactionID"] = gff.Word(1)
    if (code := f"{str(entry.get('TemplateResRef') or '').lower()}.utc") in module.files:
        module.root(code)["FactionID"] = gff.Word(1)
        module.changed.add(code)


def condemned(module, course, there, giver):
    """Whoever has to die counts for the quest when they do -> who that is, in words"""
    said, goal_at = course.quest.what, there.goal_at
    if those := [one for one in those_called(module, said, goal_at) if one != giver]:
        for area, n in those:
            entry = module.git(area, changes=True)["Creature List"][n]
            waits_for(entry, course)
            hung(entry, EVENTS["creature"])
            entry["Plot"] = gff.Byte(0)
            if there.enemies:
                hostile(module, entry)
        return f"It counts when {f'{course.quest.many} of {len(those)} x ' if len(those) > 1 else ''}{name_of(module.git(*those[0][:1])['Creature List'][those[0][1]])} in {module.titles[goal_at]} die{'s' * (len(those) == 1)}"
    calls = callers(module, goal_at, said)

    def marked(fields):
        waits_for(fields, course)
        hung(fields, EVENTS["creature"])
    by_encounter(module, goal_at, calls, marked)
    return f"It counts when {course.quest.many} of those die whom the encounter{'s' * (len(calls) > 1)} in {module.titles[goal_at]} call{'s' * (len(calls) == 1)}"


def arrives(module, area, course, beside):
    """It is done as soon as players come into this area. Its events stand in the .are, its variables in the .git"""
    name, root = f"{area}.are", module.git(area, changes=True)
    fields = module.root(name)
    waits_for(root, course, 1, beside)
    if module_check.in_front(fields, "OnEnter", "au_quest", root):
        module.changed.add(name)


# ---- changed and told --------------------------------------------------------------------------------------------------------------
ASKS = re.compile(r"^\s*(?:(?:and|please)\s+)*(?:what|which|list|show|tell|look|check|why|how|is|are|does|do)\b|\?\s*$", re.I)
AWAY = re.compile(r"^\s*(?:please\s+)?(?:remove|delete|take away|take out|cancel|drop|get rid of)\b|\b(?:is|shall be|should be)\s+(?:gone|removed|deleted|cancell?ed)\s*\.?\s*$", re.I)


def about(files, what):
    """(tag, name, Quest) of a quest that is there and is spoken of by its name or tag, else None. One that only shall come before counts for nothing"""
    said = questwords.AFTER.sub(" ", what)
    return next((row for row in sorted(known(files), key=lambda row: -len(row[1])) if re.search(rf"(?<!\w)(?:{re.escape(row[1])}|{re.escape(row[0])})(?!\w)", said, re.I)), None)


def by_name(row, what):
    """Whether this sentence says the name as a name: "the quest The Goblins", in quotes, or its tag. "Anna wants three goblins dead" is about goblins, though a quest is called The Goblins"""
    name, tag = re.escape(row[1]), re.escape(row[0])
    return bool(re.search(rf"\bquests?\s+[\"'“”‘’]?(?:{name}|{tag})(?!\w)|[\"“”‘]{name}[\"“”’]|(?<!\w){name}[\"'“”‘’]?\s+quest\b", what, re.I) or re.search(rf"(?<!\w){tag}(?!\w)", what))


def without_name(row, what):
    """What a sentence says about a quest that is there, without its name"""
    return re.sub(rf"[\"'“”‘’]?(?<!\w)(?:{re.escape(row[1])}|{re.escape(row[0])})(?!\w)[\"'“”‘’]?", " ", what, count=1, flags=re.I)


def changed_by(old, new):
    """An old quest with all that a new sentence says about it"""
    if new.free or new.gold or new.xp or new.gives:
        old = old._replace(free=new.free, **({"gold": 0, "xp": 0, "gives": ""} if new.free else {}))
    return old._replace(**{name: ({**old.says, **new.says} if name == "says" else value) for name, value in new._asdict().items() if name in ("gold", "xp", "gives", "after", "level", "says", "where") and value != new._field_defaults[name]})


def lost_words(module, talk):
    """[(tag, Quest)] of those whose lines somebody had until this conversation came in place of the old one"""
    out, data = [], module.files.get(f"{talk}.dlg", b"")
    for tag, _, quest in known(module.files):
        its = quest and those_called(module, quest.giver)
        if its and tag.encode() not in data and str(module.git(its[0][0])["Creature List"][its[0][1]].get("Conversation") or "").lower() == talk.lower():
            out.append((tag, quest))
    return out


def listed(module):
    """Each quest of the module: who asks for it, what it takes, and what is missing in it -> [lines]"""
    out, files = [], module.files
    talks = {name[:-4]: files[name] for name in files if name.endswith(".dlg")}
    ago = {str(one.get("Tag", "")): comment.removeprefix(AGO) for one in books.quests(files) if (comment := str(one.get("Comment", ""))).startswith(AGO)}
    out += [f"{title} ({tag}): begun in the module {ago[tag]}." for tag, title, _ in known(files) if tag in ago]
    for tag, title, quest in (row for row in known(files) if row[0] not in ago):
        speaks = {talk for talk, data in talks.items() if any(str(line.get("quest")) == tag or line["do_values"].get("quest") == tag for line in dialogs.every(dialogs.lines_in(data)))} if any(tag.encode() in data for data in talks.values()) else set()
        who = [f"{name_of(one)} in {module.titles[code]}" for code in module.titles for one in module.those(code) if str(one.get("Conversation") or "").lower() in speaks]
        lies = [f"{name_of(one)} in {module.titles[code]}" for code in module.titles for one in (*module.those(code), *(module.git(code).get("Placeable List") or ()))
                if any(tag_of(files, it) == tag for it in one.get("ItemList") or ())]
        dies = [f"{name_of(one)} in {module.titles[code]}" for code in module.titles for one in module.those(code) if tag in variables_of(one).values()]
        wrong = [] if who else ["NOBODY IN THE MODULE SPEAKS OF IT, so it never begins"]
        if quest and quest.goal in ("fetch", "gather") and not lies:
            wrong.append(f"{quest.what.upper()} LIES NOWHERE, so it never ends")
        if quest and quest.goal == "kill" and not dies and not any(tag.encode() in data for name, data in files.items() if name.endswith(".utc")):
            wrong.append(f"NOBODY COUNTS AS {quest.what.upper()}, so it never ends")
        pays = " and ".join(filter(None, (f"{quest.gold:,} gold" * bool(quest.gold), f"{quest.xp:,} XP" * bool(quest.xp), quest.gives))) if quest else ""
        out.append(f"{title} ({tag}): " + "; ".join(filter(None, (", ".join(dict.fromkeys(who)) and f"spoken of by {', '.join(dict.fromkeys(who))}", f"it lies in: {', '.join(dict.fromkeys(lies))}" * bool(lies), f"it counts when these die: {', '.join(dict.fromkeys(dies))}" * bool(dies), f"for {pays}" * bool(pays), *wrong))) + ".")
    return out or ["This module has no quest yet. make_quest(\"Marta has lost her ring in the Old Crypt, for 200 gold\") makes one."]
