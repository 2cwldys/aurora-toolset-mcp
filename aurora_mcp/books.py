"""The two books of a module: its journal with the quests (module.jrl), and its factions with what each thinks of the others (repute.fac). The toolset has a window for each, which knows no names that a program
could set. Here both are changed as files, by the names that people see, whoever has the module open. Where the toolset has it, they go in while it is closed (jobs.Jobs.while_closed).

    changed("journal", "ratcellar", {"Name": "Rats in the cellar", "10": "Kill the rats.", "20 end": "The rats are dead."}, files)   -> ({"module.jrl": bytes}, [what was set])
    changed("journal", "ratcellar", {"20 move to": "THE_MILL > 35"}, files)      also "20 copy to". Without a number it gets a free one, without a quest it stays in its own. {"Copy To": "Rats again"} copies all of it
    changed("faction", "Orcs", {"Parent": "Hostile", "Commoner": "neutral", "Orcs > Merchant": 60}, files)
    entry_of("Rats in the cellar", 10, files)   -> ("ratcellar", 10), as a line of a conversation names an entry of the journal

Engine."""
import re

from nwn import gff
from nwn.types import FileMagic

import creatures
import filenames
import newmodule
import palette
import tongues
from module_check import load_gff, packed

NOBODY = 0xFFFFFFFF
PRIORITIES = ("highest", "high", "medium", "low", "lowest")
VIEWS = {"hostile": 0, "enemy": 0, "enemies": 0, "neutral": 50, "friendly": 100, "friend": 100, "friends": 100, "ally": 100, "allies": 100}
MISSING = 100  # what the toolset takes for a pair that isn't written down
OWN = 5        # from this number on it is a faction that somebody made
GONE = ("", "none", "nothing", "null", "remove", "delete")
YES, NO = ("true", "yes", "1", "on"), ("false", "no", "0", "off")
ENTRY = re.compile(r"\s*(?:entry\s*|id\s*)?(\d+)\s*[-,:(]?\s*(end|ends|finish|finishes|finished|last|done|goes on|open)?\s*\)?\s*", re.I)
LIKE = ("copyto", "copy")
ELSEWHERE = re.compile(r"\s*(?:entry\s*)?(\d+)\s*(copy|move)\s*(?:to|as|into)?\s*", re.I)
WRITES = re.compile(r'AddJournalQuestEntry\s*\(\s*"([^"]*)"')
plain = lambda text: re.sub(r"[\W_]", "", str(text)).lower()


def whole(said, least, most, what):
    if not re.fullmatch(r"\s*\d+\s*", str(said)) or not least <= int(said) <= most:
        raise ValueError(f"{what} is a whole number from {least} to {most}, not {said!r}. Nothing was changed.")
    return int(said)


def numbered(rows):
    return gff.List([gff.Struct(n, **one) for n, one in enumerate(rows)])


def changed(book, name, values, files):
    """book: "journal" or "faction", name: of the quest or the faction. One that isn't there is made -> ({its file: bytes}, [what was set]). A ValueError changes nothing"""
    if not name.strip():
        raise ValueError(f"Which {'quest' if book == 'journal' else 'faction'}? {there(files, book)}. \"{book} > NAME\" changes one, and makes it if there is none of this name. Nothing was changed.")
    return (quest if book == "journal" else faction)(name.strip(), dict(values), files)


def there(files, book):
    if book == "journal":
        return "The journal has: " + (", ".join(f"{one.get('Tag')} ({palette.spoken(one.get('Name'))})" for one in quests(files)) or "no quest yet")
    return "There are: " + ", ".join(creatures.factions(files))


def quests(files):
    return load_gff(files["module.jrl"])[0].get("Categories", ()) if "module.jrl" in files else ()


# ---- the journal ----------------------------------------------------------------------------------
def quest(name, values, files):
    """A quest by its tag, or by the name that players read. "10": the text of entry 10, "20 end": of one that ends it, "20 goes on": of one that doesn't any more"""
    root, kind = load_gff(files["module.jrl"]) if "module.jrl" in files else (gff.Struct(NOBODY), FileMagic(b"JRL "))
    rows, told, removes = list(root.get("Categories", ())), [], next((key for key in values if plain(key) in ("remove", "delete")), None)
    hits = [one for one in rows if str(one.get("Tag", "")).lower() == name.lower()] or [one for one in rows if palette.spoken(one.get("Name")).lower() == name.lower()]
    if removes and str(values[removes]).strip().lower() in YES:
        if len(hits) != 1:
            raise ValueError(f"{len(hits)} quests are called {name!r}. {there(files, 'journal')}. Nothing was changed.")
        root["Categories"] = numbered(one for one in rows if one is not hits[0])
        return {"module.jrl": packed(root, kind)}, [f"the quest {hits[0]['Tag']} is gone"]
    if len(hits) > 1:
        raise ValueError(f"{len(hits)} quests are called {name!r}: say which by its tag. {there(files, 'journal')}. Nothing was changed.")
    if hits and (key := next((key for key in values if plain(key) in LIKE), None)):
        if len(values) > 1:
            raise ValueError(f'{{"{key}": "its name"}} stands alone. Nothing was changed.')
        rows.append(copied(hits[0], str(values[key]).strip(), rows, files))
        root["Categories"] = numbered(rows)
        return {"module.jrl": packed(root, kind)}, [f"new quest {rows[-1]['Tag']}, like {hits[0]['Tag']}"]
    if hits:
        one = hits[0]
    else:
        one = gff.Struct(len(rows), Name=creatures.text(name), XP=gff.Dword(0), Priority=gff.Dword(2), Picture=gff.Word(0xFFFF), Comment=gff.CExoString(""), Tag=gff.CExoString(tag_of(name)), EntryList=gff.List())
        rows.append(one)
        told.append(f"new quest {one['Tag']}")
    entries = {int(entry["ID"]): entry for entry in one.get("EntryList", ())}
    in_order = [*entries] == sorted(entries)
    gone, was = {}, str(one["Tag"])  # entries that stand elsewhere now, and the tag that lines and scripts know
    for key, value in sorted(values.items(), key=lambda pair: tongues.asked(pair[0])[1] is not None):  # "Name in German" comes after "Name"
        whole_key, (key, tongue) = key, tongues.asked(key)
        short, said = plain(key), str(value).strip()
        if tongue is not None and short not in ("name", "title") and not ENTRY.fullmatch(str(key)):
            raise ValueError(f"{whole_key!r}: only the name of a quest and its entries are in several languages. Nothing was changed.")
        if way := ELSEWHERE.fullmatch(str(key)):
            n, moves = int(way[1]), way[2].lower() == "move"
            if n not in entries:
                raise ValueError(f"The quest {one['Tag']} has no entry {n}. It has: {', '.join(map(str, sorted(entries))) or 'none'}. Nothing was changed.")
            one["EntryList"] = numbered(entries.values())  # as it is by now
            to, new = place_of(said, n, one, rows, files)
            entry = gff.Struct(0, **{**entries[n], "ID": gff.Dword(new)})
            if moves:
                del entries[n]
                gone[was.lower(), n] = str(to["Tag"]), new
            if to is one:
                entries[new] = entry
            else:
                has = [*to.get("EntryList", ())]
                to["EntryList"] = numbered(sorted([*has, entry], key=lambda other: int(other["ID"])) if has == sorted(has, key=lambda other: int(other["ID"])) else [*has, entry])
            told.append(f"entry {n} {'is' if moves else 'once more as'} entry {new}{'' if to is one else ' of ' + str(to['Tag'])}{' now' if moves else ''}")
        elif number := ENTRY.fullmatch(str(key)):
            n = whole(number[1], 0, 0x7FFFFFFF, "The number of an entry")
            if tongue is not None and n not in entries:
                raise ValueError(f"The quest {one['Tag']} has no entry {n} that could be told in {tongues.called(tongue)}. It has: {', '.join(map(str, sorted(entries))) or 'none'}. Nothing was changed.")
            if tongue is None and said.lower() in GONE:
                if n not in entries:
                    raise ValueError(f"The quest {one['Tag']} has no entry {n}. It has: {', '.join(map(str, sorted(entries))) or 'none'}. Nothing was changed.")
                del entries[n]
                told.append(f"entry {n} is gone")
                continue
            entries[n] = gff.Struct(0, ID=gff.Dword(n), End=gff.Word(number[2].lower() not in ("goes on", "open") if number[2] else int(entries[n]["End"]) if n in entries else 0), Text=tongues.say(entries[n].get("Text") if n in entries else None, "" if said.lower() in GONE else said, tongue))
            told.append(f"entry {n}{'' if tongue is None else ' in ' + tongues.called(tongue)}{', which ends it' if entries[n]['End'] else ''}")
        elif short in ("name", "title"):
            one["Name"] = tongues.say(one.get("Name"), said, tongue)
            told.append(f"{whole_key} = {said}")
        elif short == "tag":
            if any(plain(other.get("Tag", "")) == plain(tag_of(said)) for other in rows if other is not one):
                raise ValueError(f"Another quest has the tag {tag_of(said)} already. {there(files, 'journal')}. Nothing was changed.")
            one["Tag"] = gff.CExoString(tag_of(said))
            told.append(f"{key} = {one['Tag']}")
        elif short == "priority":
            if said.lower() not in PRIORITIES and said not in "01234":
                raise ValueError(f"The priority of a quest is one of {', '.join(PRIORITIES)}, not {value!r}. Nothing was changed.")
            one["Priority"] = gff.Dword(PRIORITIES.index(said.lower()) if said.lower() in PRIORITIES else int(said))
            told.append(f"{key} = {said}")
        elif short in ("xp", "xpvalue", "experience"):
            one["XP"] = gff.Dword(whole(value, 0, 1000000, key))
            told.append(f"{key} = {said}")
        elif short in ("comment", "comments"):
            one["Comment"] = gff.CExoString("\r\n".join(said.splitlines()))
            told.append(f"{key} = {said}")
        elif key != removes:
            raise ValueError(f"A quest has no {key!r}. Nothing was changed. There are: Name, Tag, Priority ({', '.join(PRIORITIES)}), XP, Comments, Remove, and its entries by their numbers: "
                             "{\"10\": \"Kill the rats.\", \"20 end\": \"The rats are dead.\"}, {\"10\": \"none\"} takes one away, {\"10 move to\": \"30\"} or {\"10 copy to\": \"OTHER_QUEST\"} puts it elsewhere, "
                             "and {\"Copy To\": \"its name\"} makes another quest like it.")
    one["EntryList"] = numbered(entries[n] for n in (sorted(entries) if in_order else entries))
    root["Categories"] = numbered(rows)
    now = str(one["Tag"])
    if now.lower() != was.lower():
        gone = {spot: (now if tag == was else tag, n) for spot, (tag, n) in gone.items()}
    lines, many = followed(gone, files, {was.lower(): now} if now != was else {})
    if many:
        told.append(f"{many} line{'s of conversations write' if many > 1 else ' of a conversation writes'} it there now")
    if now.lower() != was.lower() and (scripts := sorted(name for name, data in files.items() if name.endswith(".nss") and re.search(rf'"(?:NW_JOURNAL_ENTRY)?{re.escape(was)}"', data.decode("cp1252", "replace"), re.I))):
        told.append(f"LOOK: {', '.join(scripts)} still {'say' if len(scripts) > 1 else 'says'} {was}, and no script was changed. Put {now} there, or the quest stays where it is.")
    if gone and (scripts := sorted(name for name, data in files.items() if name.endswith(".nss") and any(tag.lower() == was.lower() for tag in WRITES.findall(data.decode("cp1252", "replace"))))):
        told.append(f"LOOK: {', '.join(scripts)} {'write' if len(scripts) > 1 else 'writes'} into {was}, too, and no script was changed. See whether the number in it is still right.")
    return {"module.jrl": packed(root, kind), **lines}, told


def copied(one, name, rows, files):
    """Another quest with the same entries, in all their languages. By its tag scripts and lines find it, so it needs one of its own"""
    tag = tag_of(name)
    if taken := next((other for other in rows if plain(other.get("Tag", "")) == plain(tag) or palette.spoken(other.get("Name")).lower() == name.lower()), None):
        raise ValueError(f"There is a quest {taken.get('Tag')} already, so another one needs another name. {there(files, 'journal')}. Nothing was changed.")
    return gff.Struct(len(rows), **{**one, "Name": creatures.text(name), "Tag": gff.CExoString(tag), "EntryList": numbered(one.get("EntryList", ()))})


def free(has, n):
    """The number that an entry gets where it comes to: its own, or the next full ten after all others"""
    return n if n not in has else max(has) // 10 * 10 + 10


def place_of(said, n, one, rows, files):
    """Where an entry goes: "35", "THE_MILL", "THE_MILL > 35" -> (its quest, the number there)"""
    quest, _, number = said.rpartition(">") if ">" in said else ("", "", said) if said.isdigit() else (said, "", "")
    quest, number, to = quest.strip().lower(), number.strip(), one
    if quest:
        hits = [other for other in rows if str(other.get("Tag", "")).lower() == quest] or [other for other in rows if palette.spoken(other.get("Name")).lower() == quest]
        if len(hits) != 1:
            raise ValueError(f"{len(hits) or 'No'} quest{'s are' if len(hits) > 1 else ' is'} called {quest!r}. {there(files, 'journal')}. Nothing was changed.")
        to = hits[0]
    has = [int(entry["ID"]) for entry in to.get("EntryList", ())]
    to_number = whole(number, 0, 0x7FFFFFFF, "The number of an entry") if number else free(has, n)
    if to_number in has:
        raise ValueError(f"The quest {to['Tag']} has an entry {to_number} already. It has: {', '.join(map(str, sorted(has)))}. Nothing was changed.")
    return to, to_number


def followed(gone, files, tags={}):
    """The lines of conversations that write an entry which stands elsewhere now: they go along. gone: {(tag in small letters, number): (tag, number)} -> ({file: bytes}, how many lines)
    tags: {tag in small letters: its new one}, for a quest that is called otherwise now"""
    new, many = {}, 0
    for name in sorted(name for name in files if name.endswith(".dlg") and any(tag.encode() in files[name].lower() for tag in [*tags, *(tag for tag, _ in gone)])):
        root, kind = load_gff(files[name])
        its = [(line, *to) for part in ("EntryList", "ReplyList") for line in root.get(part, ()) for tag, n in [(str(line.get("Quest", "")).lower(), int(line.get("QuestEntry", 0)))]
               if (to := gone.get((tag, n)) or tag in tags and (tags[tag], n))]
        for line, tag, number in its:
            line["Quest"], line["QuestEntry"] = gff.CExoString(tag), gff.Dword(number)
        if its:
            new[name], many = packed(root, kind), many + len(its)
    return new, many


def entry_of(name, number, files):
    """Which entry of the journal somebody means: a quest by its tag or its name, and the number of the entry -> (its tag, that number)"""
    said = str(name).strip().lower()
    hits = [one for one in quests(files) if str(one.get("Tag", "")).lower() == said] or [one for one in quests(files) if palette.spoken(one.get("Name")).lower() == said]
    if len(hits) != 1:
        raise ValueError(f"{len(hits) or 'No'} quest{'s are' if len(hits) > 1 else ' is'} called {name!r}. {there(files, 'journal')}. set_properties(\"journal > {tag_like(name)}\", {{\"Name\": \"...\", \"10\": \"what the player "
                         "reads\"}) makes one. Nothing was changed.")
    has = [int(entry["ID"]) for entry in hits[0].get("EntryList", ())]
    if not str(number if number is not None else "").strip().isdigit() or int(number) not in has:
        raise ValueError(f"Say with \"quest_entry\" which entry of the quest {hits[0]['Tag']} it is, not {number!r}. It has: {', '.join(map(str, sorted(has))) or 'none yet'}. set_properties(\"journal > {hits[0]['Tag']}\", "
                         "{\"10\": \"what the player reads\"}) makes one. Nothing was changed.")
    return str(hits[0]["Tag"]), int(number)


def tag_like(name):
    return re.sub(r"\W", "", str(name), flags=re.ASCII)[:32] or "TAG"


def tag_of(name):
    """By which scripts and lines of a conversation find a quest"""
    tag = re.sub(r"\W", "", str(name), flags=re.ASCII)
    if not 1 <= len(tag) <= 32:
        raise ValueError(f"The tag of a quest has 1 to 32 letters, digits and _, and {name!r} makes {tag!r}. \"journal > SHORT_TAG\" with {{\"Name\": {name!r}}} makes it. Nothing was changed.")
    return tag


# ---- the factions ---------------------------------------------------------------------------------
def view(said):
    text = str(said).strip().lower()
    if text in VIEWS:
        return VIEWS[text]
    if re.fullmatch(r"\d+(?:\.0)?", text) and float(text) <= 100:
        return int(float(text))
    raise ValueError(f"What a faction thinks of another is hostile (0 to 10), neutral (11 to 89) or friendly (90 to 100), not {said!r}. Nothing was changed.")


def moved(files, to):
    """Who belongs to a faction by its number belongs to that of to(number) then -> ({file: bytes}, {number: how many people and things in areas had it})"""
    out, many = {}, {}
    for name, data in files.items():
        if name.rpartition(".")[2] not in ("git", "utc", "utp", "utd", "utt", "ute"):
            continue
        fields, kind = load_gff(data)
        touched = False

        def change(key, value, placed=name.endswith(".git")):
            nonlocal touched
            if key not in ("FactionID", "Faction") or not isinstance(value, int) or value == NOBODY:
                return value
            many[int(value)] = many.get(int(value), 0) + placed
            if (new := to(int(value))) == value:
                return value
            touched = True
            return type(value)(new)
        filenames.changed(fields, change)
        if touched:
            out[name] = packed(fields, kind)
    return out, many


def without(me, rows, thinks, root, kind, files, heir):
    """The faction with the number me goes, and heir gets all who are in it. The later ones move up, and everybody keeps their own"""
    if me < OWN:
        raise ValueError(f"{rows[me]['FactionName']} is one of the game's own factions, and stays. Nothing was changed.")
    up = int(rows[me].get("FactionParentID", NOBODY))
    heir = heir if heir is not None else up if 0 < up < len(rows) and up != me else 2
    if heir in (0, me):
        raise ValueError(f"Who is in {rows[me]['FactionName']} can't belong to {rows[heir]['FactionName']} then. Nothing was changed.")
    down = lambda n: n - (n > me)  # noqa: E731
    to = lambda n: down(heir if n == me else n)  # noqa: E731
    new, many = moved(files, to)
    name, takes, many = rows[me]["FactionName"], rows[heir]["FactionName"], many.get(me, 0)
    left = [one for n, one in enumerate(rows) if n != me]
    for one in left:
        if 0 < (parent := int(one.get("FactionParentID", NOBODY))) < len(rows):
            one["FactionParentID"] = gff.Dword(to(parent))
    pairs = {}
    for (who, whom), one in thinks.items():
        if me not in (who, whom):
            pairs[down(who), down(whom)] = one
            one["FactionID1"], one["FactionID2"] = gff.Dword(down(whom)), gff.Dword(down(who))
    root["FactionList"], root["RepList"] = numbered(left), numbered(pairs[pair] for pair in sorted(pairs, key=lambda pair: pair[::-1]))
    return new | {"repute.fac": packed(root, kind)}, [f"the faction {name} is gone"] + ([f"LOOK: {many} of it in the areas {'belongs' if many == 1 else 'belong'} to {takes} now"] if many else [])


def faction(name, values, files):
    """A faction by its name. {"Commoner": "hostile"}: both think so of each other, "Orcs > Commoner": only what the orcs think. {"Remove": True} takes one of your own away: who is in it belongs to the one it
    came from then, or to another one, {"Remove": "Merchant"}"""
    root, kind = load_gff(files["repute.fac"] if "repute.fac" in files else newmodule.files("x")["repute.fac"])
    rows, told = list(root["FactionList"]), []
    known = {plain(one["FactionName"]): n for n, one in enumerate(rows)}
    thinks = {(int(one["FactionID2"]), int(one["FactionID1"])): one for one in root.get("RepList", ())}  # {(who, of whom): its entry}

    def number(said):
        if plain(said) not in known:
            raise ValueError(f"There is no faction {said!r}. {there(files, 'faction')}. Nothing was changed.")
        return known[plain(said)]

    def feels(who, whom, value):
        if (who, whom) in thinks:
            thinks[who, whom]["FactionRep"] = gff.Dword(value)
        else:
            thinks[who, whom] = gff.Struct(0, FactionID1=gff.Dword(whom), FactionID2=gff.Dword(who), FactionRep=gff.Dword(value))
    setting = {plain(key): key for key in values}
    if (gone := next((setting[key] for key in ("remove", "delete") if key in setting), None)) and str(values[gone]).strip().lower() not in NO:
        if len(values) > 1:
            raise ValueError(f'{{"{gone}": true}} stands alone for a faction. Nothing was changed.')
        return without(number(name), rows, thinks, root, kind, files, None if str(values[gone]).strip().lower() in YES else number(values[gone]))
    parent = next((values[setting[key]] for key in ("parent", "parentfaction") if key in setting), None)
    if (me := known.get(plain(name))) is None:
        if parent is None:
            raise ValueError(f"There is no faction {name!r} yet. A new one begins with all that another one thinks and is thought of: say which with {{\"Parent\": \"Hostile\"}}. {there(files, 'faction')}. Nothing was changed.")
        if len(name) > 32 or not plain(name):
            raise ValueError(f"The name of a faction has 1 to 32 letters, not {name!r}. Nothing was changed.")
        me, like = len(rows), number(parent)
        if not like:
            raise ValueError("PC is the faction of the players, and no other comes from it. Nothing was changed.")
        before = {pair: int(one["FactionRep"]) for pair, one in thinks.items()}
        rows.append(gff.Struct(me, FactionParentID=gff.Dword(like), FactionName=gff.CExoString(name), FactionGlobal=gff.Word(1)))
        known[plain(name)] = me
        for other in range(me):  # it thinks like the one it comes from, and is thought of like that one
            for who, whom, old in ((me, other, (like, other)), (other, me, (other, like))):
                if who:  # what the players think isn't written down
                    feels(who, whom, before.get(old, MISSING))
        feels(me, me, before.get((like, like), MISSING))
        told.append(f"new faction {name}, which thinks like {rows[like]['FactionName']}")
    elif parent is not None:
        raise ValueError(f"{rows[me]['FactionName']} is there already, and the toolset asks only once which faction another one comes from. Say what it thinks of each: {{\"Commoner\": \"hostile\"}}. Nothing was changed.")
    for key, value in values.items():
        short = plain(key)
        if short in ("parent", "parentfaction"):
            continue
        if short == "name":
            if me < OWN:
                raise ValueError(f"{rows[me]['FactionName']} is one of the game's own factions, which keep their names. Nothing was changed.")
            if known.get(plain(value), me) != me or not plain(value) or len(str(value)) > 32:
                raise ValueError(f"A faction can't be called {value!r}: its name has 1 to 32 letters, and no other has it. {there(files, 'faction')}. Nothing was changed.")
            rows[me]["FactionName"] = gff.CExoString(str(value))
        elif short in ("global", "globaleffect"):
            if str(value).strip().lower() not in YES + NO:
                raise ValueError(f"{key} is yes or no, not {value!r}. Nothing was changed.")
            rows[me]["FactionGlobal"] = gff.Word(str(value).strip().lower() in YES)
        elif short in ("remove", "delete"):
            continue  # no
        else:
            who, _, whom = (part.strip() for part in key.partition(">"))
            pairs = [(number(who), number(whom))] if whom else [(me, number(who)), (number(who), me)]
            for one, other in pairs:
                if one:
                    feels(one, other, view(value))
                elif whom:
                    raise ValueError("What the players think of others is up to them. Nothing was changed.")
        told.append(f"{key} = {value}")
    root["FactionList"], root["RepList"] = numbered(rows), numbered(thinks[pair] for pair in sorted(thinks, key=lambda pair: pair[::-1]))  # in the order in which the toolset writes them
    return {"repute.fac": packed(root, kind)}, told
