"""What of a module is there to be read: conversations as a tree with who speaks, scripts with where they hang, quests with who writes them into the journal, shops with their wares and encounters.

For the list on the preview page (switcher.py): what each of them is called there, and the page for it. Only read, nothing is changed. A page is a list of parts (see part), and the page draws them
without knowing what they are of. Engine."""
import re

import dialogs
import filenames
import gameplay
import hakbox
import palette
import windowbook
from module_check import LISTS, load_gff

ENDINGS = {"are", "git", "ifo", "dlg", "nss", "jrl", "utc", "uti", "utp", "utd", "utm", "ute", "utt", "utw", "uts", "jui"}  # what says something of others, or is read itself
MOST = 2500  # parts of one page
LONG = 80000  # characters of a script
HOLDERS = 12  # of one script in one file: a hundred goblins with the same one say no more than that
FEW = 3
PAGES = {0: "Armor and clothes", 1: "Miscellaneous", 2: "Potions and scrolls", 3: "Rings and amulets", 4: "Weapons"}  # of a shop, by the numbers in its file
KEY = {"are": "area", "utc": "person", "utp": "thing", "uti": "thing", "utd": "thing", "utm": "shop", "ute": "encounter", "dlg": "talk", "nss": "script", "jui": "window"}  # its kind in the list
NONE, NPC, PLAYER = range(3)


def part(text="", by="", side=NONE, marks=(), below=(), code="", number=0, sound="", hear="", window=None):
    """One piece of a page. by: who or what in front of it, side: of whom it is, marks: small words beside it, [words, the key of a row in the list, or ""], below: parts that hang on it,
    code: shown as it is, number: another part can lead here with a mark whose key is "#number", sound: the name of the .wav that is played with it, hear: where the page finds it, window: one of the game, to be drawn"""
    made = {"text": text, "by": by, "side": side, "marks": [list(mark) for mark in marks], "below": list(below), "code": code, "no": number, "sound": sound, "hear": hear, "window": window}
    return {key: value for key, value in made.items() if value}


def key_of(file):
    """What a file is in the list, or "" """
    return f"{kind}:{file[:-4] if kind == 'area' else file}" if (kind := KEY.get(file[-3:])) else ""


def names(value):
    """The first few, and how many more"""
    value = [*dict.fromkeys(value)]
    return ", ".join(value[:FEW]) + (f" and {len(value) - FEW} more" if len(value) > FEW else "")


# ---- what a file says of others, read once for each state of it ---------------------------------------------------------------
def facts(name, fields, title):
    """What the list has to know of a file besides its name. fields: of a file of things, or the text of a script, or a window as it stands in its file"""
    if name.endswith(".jui"):
        return {"ties": [list(tie) for tie in filenames.in_window(fields) if tie[1] == "script"]}
    if name.endswith(".nss"):
        ties = filenames.ties_of(fields, {})
        said = re.search(r"/\*[\s*:/]*(.*?)(?:\n|\*/)|//+[ \t]*([^\n]*\w[^\n]*)", fields, re.S)
        return {"ties": [list(tie) for tie in dict.fromkeys((how, kind, one.lower()) for _, how, kind, one, _ in ties if kind in ("script", "conversation"))],
                "quests": sorted({(one, "") for _, _, kind, one, _ in ties if kind == "quest"}), "does": " ".join((said[1] or said[2] or "").split())[:90] if said else ""}
    out = {}
    if name.endswith(".uti") and (tag := str(fields.get("Tag") or "").lower()):
        out["tag"] = tag
    if name.endswith(".dlg"):
        lines = [*fields.get("EntryList", ()), *fields.get("ReplyList", ())]
        first = next((palette.spoken(fields["EntryList"][int(link["Index"])].get("Text"), colors=True) for link in fields.get("StartingList", ()) if int(link["Index"]) < len(fields.get("EntryList", ()))), "")
        out |= {"lines": len(lines), "first": first[:90], "quests": sorted({(str(line["Quest"]), int(line.get("QuestEntry", 0))) for line in lines if line.get("Quest")})}
    if name.endswith(".ute"):
        out["creatures"] = len(fields.get("CreatureList", ()))
    if name.endswith(".utm"):
        out["wares"] = sum(len(page.get("ItemList", ())) for page in fields.get("StoreList", ()))
    hangs, talks = {}, {}

    def look(struct, who):
        for field, value in struct.items():
            if isinstance(value, dict):
                look(value, who)
            elif isinstance(value, list):
                for one in value:
                    if isinstance(one, dict):
                        look(one, titled(one) if name.endswith(".git") and field in LISTS else who)
            elif (code := str(value).lower()) and (kind := filenames.role(field)) in ("script", "conversation"):
                rows = (hangs if kind == "script" else talks).setdefault(code, [])
                row = [who, "" if kind == "conversation" else event(field)]
                if row not in rows and len(rows) < HOLDERS:
                    rows.append(row)
    look(fields, title or name[:-4])
    return out | {key: value for key, value in (("hangs", hangs), ("talks", talks)) if value}


def titled(entry):
    return next((said for field in ("FirstName", "LocName", "LocalizedName") if (said := palette.spoken(entry.get(field)))), "") or str(entry.get("Tag") or entry.get("TemplateResRef") or "")


def event(field):
    """"OnUsed", as the toolset calls it"""
    field = field.removeprefix("Mod_")
    return {"Active": "asked before a line", "Script": "with a line of the talk", "EndConversation": "OnEnd", "EndConverAbort": "OnBreak"}.get(field) or re.sub(r"^Script(?=[A-Z])", "On", field)


class Ties:
    """Who uses what in the module: {name: [(who, how, the file it says it in)]}"""
    def __init__(self, files, of):
        """of(name, data): what facts() said of it, with its title"""
        self.scripts, self.talks, self.quests, self.of = {}, {}, {}, of
        tags = {}
        for name in sorted(files):
            if name[-3:] not in ENDINGS or not (said := of(name, files[name])):
                continue
            title = {"module.ifo": "The module"}.get(name) or said.get("title") or name[:-4]
            for rows, into in ((said.get("hangs"), self.scripts), (said.get("talks"), self.talks)):
                for code, holders in (rows or {}).items():
                    into.setdefault(code, []).extend((title if who in (said.get("title"), name[:-4]) else who, how, name) for who, how in holders)
            for how, kind, one in said.get("ties", ()):
                (self.scripts if kind == "script" else self.talks).setdefault(one, []).append((name[:-4], {"includes": "takes it in", "runs": "runs it", "starts": "starts it"}.get(how, how), name))
            for tag, number in said.get("quests", ()):
                self.quests.setdefault(tag.lower(), []).append((name, number))
            if said.get("tag"):
                tags.setdefault(said["tag"], []).append((title, "by its tag", name))
        for rows in self.scripts.values():  # a line of a conversation is said by somebody
            rows[:] = [((self.who(name[:-4]) or [who])[0] if name.endswith(".dlg") else who, how, name) for who, how, name in rows]
        for tag, rows in tags.items():  # the game runs a script with the tag of an item when somebody uses it
            if f"{tag}.nss" in files:
                self.scripts.setdefault(tag, []).extend(rows)

    def who(self, code):
        """The names of those who say a conversation. A placed one is no other than its blueprint"""
        return [*dict.fromkeys(who for who, _, _ in self.talks.get(code, ()))]


def marks_of(rows):
    """[(who, how, file)] -> the small words for them, each once"""
    return [*{f"{who}{f': {how}' if how else ''}": (f"{who}{f': {how}' if how else ''}", key_of(file.replace(".git", ".are"))) for who, how, file in reversed(rows)}.values()][::-1]


# ---- the rows of the list -----------------------------------------------------------------------------------------------------
def rows(files, ties, places):
    """[(kind, code, title, a few words, what is other when it looks different)]"""
    for name in sorted(files):
        kind, code, data = KEY.get(name[-3:]), name[:-4], files[name]
        if kind not in ("talk", "script", "window", "shop", "encounter") or name[-4] != ".":
            continue
        said = ties.of(name, data)
        if kind == "talk":
            who = ties.who(code)
            yield kind, name, who[0] if len(who) == 1 else code, "Nobody says it yet" * (not who) + (f"{names(who)}: " if len(who) > 1 else "; " * (not who)) + (f"“{said['first']}”" if said.get("first") else f"{said.get('lines', 0)} lines"), repr((data, ties.talks.get(code)))
        elif kind == "script":
            holds = ties.scripts.get(code, [])
            yield kind, name, code, names(f"{who}: {how}" for who, how, _ in holds) or f"Nothing here names it{'. ' * bool(said.get('does'))}{said.get('does', '')}", repr((data, holds))
        else:
            yield kind, name, said.get("title") or code, few(said, kind) if kind != "window" else windowbook.listed({name: data})[0][2], data
    for name in sorted(places):
        if name not in files and (kind := KEY.get(name[-3:])) in ("shop", "encounter"):
            yield kind, name, "", "From the game", f"game {name}"
    if quests := files.get("module.jrl"):
        for tag, quest in quests_in(quests).items():
            many = len(quest.get("EntryList", ()))
            by = ties.quests.get(tag.lower(), [])
            yield "quest", tag, palette.spoken(quest.get("Name")) or tag, f"{many} {'entry' if many == 1 else 'entries'}" + ("" if by else ", nothing here writes it yet"), repr((quest, by))


def few(said, kind):
    many = said.get("wares" if kind == "shop" else "creatures", 0)
    return f"{many} ware{'s' * (many != 1)}" if kind == "shop" else f"{many} kind{'s' * (many != 1)} of creatures"


def quests_in(data):
    try:
        return {str(one.get("Tag") or f"quest {n}"): one for n, one in enumerate(load_gff(data)[0].get("Categories", ()), 1)}
    except (ValueError, KeyError, OSError):
        return {}


# ---- the pages ----------------------------------------------------------------------------------------------------------------
def talk(on, code, ties):
    """A conversation as somebody hears it. Where there is one way only, line follows on line; where there are several, each has its own below it"""
    root = on.fields(code)
    lines = {NPC: root.get("EntryList", ()), PLAYER: root.get("ReplyList", ())}
    who = ties.who(code[:-4])
    here = who[0] if len(who) == 1 else "NPC"
    made, goes, left = {}, [], [MOST]

    def one(link, side, choice):
        """-> (its part, the links behind it)"""
        at, back = int(link["Index"]), int(link.get("IsChild", 0))
        line = lines[side][at]
        text = palette.spoken(line.get("Text"), colors=True)
        asks = lambda struct, field, words, given: [(f"{words} {name}{told(struct.get(given, ()))}", f"script:{name}.nss")] if (name := str(struct.get(field) or "").lower()) else []
        marks = asks(link, "Active", "only if", "ConditionParams")
        by = ("You" if side == PLAYER else str(line.get("Speaker") or "") or here) + (f", {choice}" if choice else "")
        if back:
            goes.append((made_ := part(f"{text[:60]}{'...' if len(text) > 60 else ''}", by, side, marks), (side, at)))
            return made_, ()
        marks += asks(line, "Script", "does", "ActionParams")
        if tag := str(line.get("Quest") or ""):
            marks.append((f"quest {tag}, entry {int(line.get('QuestEntry', 0))}", f"quest:{tag}"))
        behind = line.get("RepliesList" if side == NPC else "EntriesList", ())
        sound, data = str(line.get("Sound") or "").lower(), None
        if sound and not (data := on.sound_file(sound)):
            marks.append((f"its sound {sound} is nowhere", ""))
        made[side, at] = whole = part(text or ("(says nothing and goes on)" if behind else "(the talk ends)"), by, side, marks, sound=sound, hear=data and on.sound(data) or "")
        return whole, behind

    def run(links, side, deep):
        out = []
        while links and left[0] > 0:
            links = [link for link in links if int(link["Index"]) < len(lines[side])]  # one that leads nowhere is not heard either
            other = PLAYER if side == NPC else NPC
            if len(links) == 1:
                piece, links = one(links[0], side, 0)
                out.append(piece)
                left[0] -= 1
                side = other
                continue
            for n, link in enumerate(links, 1):
                piece, behind = one(link, side, n)
                left[0] -= 1
                if below := run(behind, other, deep + 1) if deep < 60 else [part("...")] * bool(behind):
                    piece["below"] = below
                out.append(piece)
            break
        return out
    page = run(root.get("StartingList", ()), NPC, 0)
    numbers = {}
    for piece, spot in goes:
        if spot in made:
            number = numbers.setdefault(spot, len(numbers) + 1)
            made[spot]["no"] = number
            piece["marks"] = [*piece.get("marks", ()), [f"goes on at {number}", f"#{number}"]]
    ends = [(f"{words}: {name}", f"script:{name}.nss") for field, words in (("EndConversation", "at the end"), ("EndConverAbort", "if somebody walks away")) if (name := str(root.get(field) or "").lower()) not in ("", "nw_walk_wp")]  # every new one has that
    head = [part("Who says it", marks=marks_of(ties.talks.get(code[:-4], ())) or [("nobody yet", "")])] + ([part("Scripts", marks=ends)] if ends else [])
    return head + page + ([part("The rest is too long for this page")] if left[0] <= 0 else [])


def spoken(on, code, title):
    """What of a conversation the phone may play: only what was spoken by this computer and lies in the user's own hak. All other sounds may be of the game -> as Kind.clips"""
    out = {}
    for line in on.fields(code).get("EntryList", ()):
        name = str(line.get("Sound") or "").lower()
        if name not in out and dialogs.is_spoken(name, code[:-4]) and (data := on.files.get(f"{name}.wav") or hakbox.own_file(on.haks, f"{name}.wav")):
            out[name] = (name, data, "spoken by this computer")
    return [*out.values()]


def told(params):
    """ (key=value) of what a script gets"""
    given = ", ".join(f"{one.get('Key')}={one.get('Value')}" for one in params)
    return f" ({given})" if given else ""


def script(on, code, ties):
    text = filenames.code_of(on.data_of(code) or b"")
    uses = [(f"{how} {name}", f"{'script' if kind == 'script' else 'talk'}:{name}.{'nss' if kind == 'script' else 'dlg'}") for how, kind, name in ties.of(code, on.data_of(code) or b"").get("ties", ())]
    return [part("Where it hangs", marks=marks_of(ties.scripts.get(code[:-4], ())) or [("nothing here names it", "")]), *([part("What it names", marks=uses)] if uses else []),
            part(code=text[:LONG]), *([part(f"... and {len(text) - LONG} more characters")] if len(text) > LONG else [])]


def quest(on, tag, ties):
    about = quests_in(on.own["module.jrl"])[tag]
    by = ties.quests.get(tag.lower(), [])
    worth = int(about.get("XP", 0))
    out = [part(f"Tag {tag}" + (f", worth {worth} experience" if worth else ""), marks=marks_of([(file[:-4], "writes it", file) for file, number in by if number == ""]))]
    for one in sorted(about.get("EntryList", ()), key=lambda one: int(one.get("ID", 0))):
        number = int(one.get("ID", 0))
        out.append(part(palette.spoken(one.get("Text"), colors=True) or "(empty)", f"Entry {number}", PLAYER if int(one.get("End", 0)) else NPC,
                        [*([("ends the quest", "")] if int(one.get("End", 0)) else []), *marks_of([(", ".join(ties.who(file[:-4])[:2]) or file[:-4], "tells it", file) for file, at in by if at == number])]))
    return out


def shop(on, code, ties):
    root = on.fields(code)
    gold, most = int(root.get("StoreGold", -1)), int(root.get("MaxBuyPrice", -1))
    out = [part(f"Sells for {int(root.get('MarkUp', 100))} % of the price and buys for {int(root.get('MarkDown', 100))} %. " + ("Has gold without end" if gold < 0 else f"Has {gold} gold")
                + (f", pays {most} at most" if most >= 0 else "") + (". Buys stolen things" if int(root.get("BlackMarket", 0)) else "") + ".")]
    for page in sorted(root.get("StoreList", ()), key=lambda page: page.struct_id):
        wares = []
        for one in page.get("ItemList", ()):
            item = str(one.get("InventoryRes") or one.get("TemplateResRef") or "").lower()
            wares.append(part(titled(on.item(item) or {}) or titled(one) or item, marks=[*([("never runs out", "")] if int(one.get("Infinite", 0)) else []), (item, f"thing:{item}.uti")]))
        if wares:
            out.append(part(PAGES.get(page.struct_id, "More"), below=wares))
    return out if len(out) > 1 else [*out, part("It has nothing to sell yet")]


def encounter(on, code, ties):
    root = on.fields(code)
    index = int(root.get("DifficultyIndex", 2))
    hard = gameplay.DIFFICULTY[index] if 0 <= index < len(gameplay.DIFFICULTY) else f"difficulty {index}"
    again = ("all at once" if int(root.get("SpawnOption", 0)) else "one after the other") + (f", again after {int(root.get('ResetTime', 0))} seconds" if int(root.get("Reset", 0)) else ", once")
    out = [part(f"{str(hard).capitalize()}, {int(root.get('RecCreatures', 0))} to {int(root.get('MaxCreatures', 0))} creatures, {again}." + ("" if int(root.get("Active", 1)) else " Asleep until a script wakes it."))]
    for one in root.get("CreatureList", ()):
        who = str(one.get("ResRef") or "").lower()
        out.append(part(titled(on.fields(f"{who}.utc") or {}) or who, marks=[(f"challenge {float(one.get('CR', 0)):g}", ""), *([("only one of it", "")] if int(one.get("SingleSpawn", 0)) else []), (who, f"person:{who}.utc")]))
    return out if len(out) > 1 else [*out, part("No creature is in it yet")]


def window(on, code, ties):
    """A window of the module's own as the game draws it, and one can press its buttons"""
    does = [(f"{how} {name}", f"{'script' if kind == 'script' else 'window'}:{name}.{'nss' if kind == 'script' else 'jui'}") for how, kind, name in filenames.in_window(on.data_of(code)) if kind != "picture"]
    return [part(window=on.windowed(code[:-4])), *([part("What its buttons do", marks=does)] if does else []), part("Who opens it", marks=[(one, "") for one in windowbook.openers(on.own, code[:-4])] or [("nobody yet", "")])]


PAGE = {"talk": talk, "script": script, "window": window, "quest": quest, "shop": shop, "encounter": encounter}
