"""Voice sets of one's own: what somebody calls, answers and cries out in the game, beside their conversations. A set that players can choose when they make a character, one that all people of a race have
by themselves, and one for a single person in the voice they talk with. What is said in it: setlines.py. The noises (grunts, pain, a laugh) come from a set of the game that fits, by their names only"""
import hashlib
import json
import re
from pathlib import Path
from typing import NamedTuple

from nwn import gff

import allof
import casting
import content
import creatures
import dialogs
import gamesounds
import hakbox
import levels
import modelbox
import module_check
import owntext
import palette
import saying
import setlines
import speaker
import speech
import wavebox
from copies import back_up
from module_check import load_gff, packed, variables_of, with_variables
from shelf import bench

SCRIPTS, SCRIPT, TABLE = Path(__file__).with_name("scripts"), "au_racevoice", "race_voices"  # the table says which race has which set: no table of the game has a place for that
module_check.CHAINS.append({SCRIPT: {"Mod_OnClientEntr": "AU_NEXT_VOICE"}})
CALLED = r"\b(?:voice|sound|speech) ?sets?\b"
FOR_PLAYERS = r"\bfor (?:the |all |my |our )?players?\b|\bplayers? (?:can|may|could|to|shall|should|will) (?:choose|pick|select|take|use|have)\b|\bplayer'?s? voices?\b"
OF_RACE = r"^\W*(?:(?:an?|the|own|new) )*(?:voices? (?:for|of) )?(?:(?:the|a|an|my|our) )?race\b|\brace of\b|\b(?:voices?|sets?) (?:for|of) (?:the|my|our) race\b"
BY_THEMSELVES = r"\bplayers? (?:(?:who are )?(?:of|from) (?:it|them|that race|this race|the race) )?(?:too|as well|also|get (?:it|them)|have (?:it|them))\b(?: by themselves| too| as well)?|\balso (?:for )?(?:the )?players\b"
FILLING = r"\b(?:(?:an?|the|new|own|my|our|of|its|their|his|her|for|with|that|which|and|also|can|may|get|voices?|make|give|please|one|all|by themselves|called|named)\b\s*)+"
SHOWN, LISTED = 0, 2  # soundset.2da TYPE: what stands in the list when a player makes a character, and a whole set for everybody else
MALE, FEMALE = casting.MAN, casting.WOMAN


class Order(NamedTuple):
    name: str      # "" for one that is called after its words
    who: str       # all that is said about it, without its name
    cries: tuple   # ((the setlines.Cry, what it shall be), ...)
    lost: tuple    # lines below it that are no place in a set


class Voiced(NamedTuple):
    """A set as it will be"""
    code: str
    title: str     # as it stands in the list
    sex: str
    race: int      # -1 for none
    kind: int      # soundset.2da TYPE
    kept: str      # casting.merged
    own: dict      # {number: line} of the user's own words
    voice: casting.Voice
    lines: list    # [speech.Line], number: the place in the set
    sounds: dict   # {number: the name of a noise or of the user's own sound}
    files: dict    # {file: bytes} of the user's own sounds
    texts: dict    # {number: what players read}
    told: list


# ---- what is asked for -------------------------------------------------------------------------------------------------------------------
def pieces(text):
    """The sentences of a call: one in each line, and what a ; parts, unless it stands in a line that somebody says"""
    out = []
    for line in str(text).splitlines():
        said = [hit.span() for hit in re.finditer(dialogs.QUOTED, line)]  # in the quotes of any keyboard: a phone writes round ones
        ends = [hit.start() for hit in re.finditer(";", line) if not any(first < hit.start() < last for first, last in said)]
        out += [line[a + 1:b].strip() for a, b in zip([-1, *ends], [*ends, len(line)])]
    return [one for one in out if one]


def begins(sentence):
    """Whether it asks for a set, and not for somebody's conversations to be spoken"""
    bare = re.sub(dialogs.QUOTED, " ", sentence)
    return bool(re.search(rf"{CALLED}|{FOR_PLAYERS}|{OF_RACE}", bare, re.I))


def parted(who):
    """-> ([Order], what is left: the sentences about conversations)"""
    orders, rest = [], []
    for one in pieces(who):
        head, colon, value = one.partition(":")
        if colon and orders and not rest and value.strip() and (cry := setlines.cry_of(head)):
            orders[-1] = orders[-1]._replace(cries=(*orders[-1].cries, (cry, value.strip())))
        elif begins(one):
            name = re.search(rf"(?:\b(?:called|named)\s+)?(?:{dialogs.QUOTED})", one)
            title = next(filter(None, name.groups()), "") if name else ""
            if not name and (name := re.search(r"\b(?:called|named)\s+([^\W\d_][\w'-]*(?:\s+(?:the\s+)?[A-Z][\w'-]*)*)", one)):
                title = name[1]
            orders.append(Order(title.strip(), " ".join((one.replace(name[0], " ") if name else one).split()), (), ()))
        elif colon and orders and not rest and re.fullmatch(r"\s*[\"“„«'‘].*[\"”“»'’]\s*", value):
            orders[-1] = orders[-1]._replace(lost=(*orders[-1].lost, head.strip()))  # a line in quotes for a place that no set has
        else:
            rest.append(one)
    return orders, "\n".join(rest)


def without(words, name):
    """These words without a name in them, also where it stands for several: a dwarf, dwarves"""
    its = [allof.stem(word) for word in name.lower().split()]
    found = [*re.finditer(r"[\w'-]+", words)]
    for n in range(len(found) - len(its) + 1):
        if [allof.stem(hit[0].lower()) for hit in found[n:n + len(its)]] == its:
            return f"{words[:found[n].start()]} {words[found[n + len(its) - 1].end():]}"
    return words


def race_in(words, haks):
    """(its number, its name) of the race that is named in these words"""
    rules, found = levels.Rules(haks), []
    for n, row in enumerate(rules.rows("racialtypes")):
        if row.get("Label"):
            names = {levels.race_name(n, rules), str(row["Label"]).replace("_", " "), palette.text_of(int(row["NamePlural"])) if str(row.get("NamePlural") or "").isdigit() else ""} - {""}
            found += [(len(name), n, levels.race_name(n, rules)) for name in names if without(words, name) != words]
    return max(found, default=(0, -1, ""))[1:]


# ---- what it becomes -------------------------------------------------------------------------------------------------------------------------
def code_of(name, sex):
    """The file name of a set: the same name is the same set again"""
    return f"vs_{re.sub(r'[^a-z0-9]', '', name.lower())[:5]}{hashlib.sha1(name.lower().encode()).hexdigest()[:4]}_{'f' if sex == FEMALE else 'm'}"


def donor(sex, traits, seed, haks=()):
    """({number: file} of the noises, its name) of a set of the game that fits: nobody who speaks here can grunt. Only the names are taken, and the game plays its own sounds"""
    table, found = hakbox.read_table("soundset", haks)[0], []
    cell = lambda row, name: str(row[table.column(name)] or "")
    kinds = {"dwarf", "elf", "gnome", "halfling", "half-orc", "goblin", "child", "dragon", "lich", "giant", "human", "ogre"}
    alike = {"old": "older mature", "halfling": "gnome", "ghost": "lich", "giant": "ogre large brutish", "gruff": "violent brutish", "gentle": "pleasant healer", "young": "playful maiden"}
    for n, row in enumerate(table.rows):
        name = palette.text_of(int(cell(row, "STRREF"))) if cell(row, "STRREF").isdigit() and int(cell(row, "STRREF")) < owntext.FIRST else ""
        words = {*re.findall(r"[\w-]+", name.lower())}
        its = "female" in words or "male" not in words and cell(row, "GENDER") == "1"
        if cell(row, "RESREF") and cell(row, "TYPE") in ("0", "1", "2", "3") and "," in name and its == (sex == FEMALE):
            wanted = {*traits} | {word for one in traits for word in alike.get(one, "").split()}
            marks = 9 * len(words & wanted & kinds) - 6 * len(words & kinds - wanted - {"human"}) + 2 * len(words & wanted - kinds) + (cell(row, "TYPE") == "0")
            found.append((-marks, hashlib.sha1(f"{seed} {n}".encode()).hexdigest(), cell(row, "RESREF"), name))
    silent = [number for cry in setlines.CRIES if not cry.lines for number in cry.numbers]
    for _, _, name, title in sorted(found)[:12]:
        had = gamesounds.set_of(name, haks)
        if all(had.get(cry.numbers[0], ("",))[0] for cry in setlines.CRIES if not cry.lines):
            return {number: had[number][0] for number in silent if had.get(number, ("",))[0]}, title
    return {}, ""


def own_ones(order, code, haks):
    """What the user says for single places -> ({number: line}, {number: name of a sound}, {file: bytes}, [what to say])"""
    lines, sounds, files, told = {}, {}, {}, []
    for cry, value in order.cries:
        if not re.search(r"\w", value):
            raise ValueError(f"{cry.name}: {value} says nothing. Give what they say in quotes, or a sound: {cry.name}: \"Well met!\". Without that line they say one of ours. Nothing was made.")
        said = [next(filter(None, one)) for one in re.findall(dialogs.QUOTED, value)] if re.match(r"\s*[\"“„«'‘]", value) else []
        those = said or ([value] if re.search(r"[.!?]$", value) and not re.search(r"[\\/]", value) else [part.strip() for part in value.split(",") if part.strip()])
        if len(those) > len(cry.numbers):
            told.append(f"{cry.name} has {len(cry.numbers)} place{'s' * (len(cry.numbers) > 1)}, so {', '.join(map(repr, those[len(cry.numbers):]))} didn't come in")
        for n, number in enumerate(cry.numbers):
            what = those[n % len(those)]
            if said or what.endswith((".", "!", "?")):
                lines[number] = what
                continue
            name = f"{code[:9]}_{number:02}{hashlib.sha1(what.encode()).hexdigest()[:4]}"[:16]
            one = gamesounds.taken(what, name, haks=haks, most=8.0)
            sounds[number] = one.name or name
            if one.data:
                files[f"{name}.wav"] = one.data
                files |= gamesounds.credited([f"{name}.wav | {one.credit}"] if one.credit else [])
    return lines, sounds, files, told + [f"NO PLACE in a set is called {', '.join(map(repr, order.lost))}. There are: {', '.join(cry.name for cry in setlines.CRIES)}"] * bool(order.lost)


def planned(order, files, haks, own_book, names):
    """The sets that an Order becomes: one, or one for men and one for women -> [Voiced]"""
    person, race, race_name = None, -1, ""
    if re.search(OF_RACE, order.who, re.I):
        race, race_name = race_in(f"{order.name} {order.who}", haks)
        if race < 0:
            rules = levels.Rules(haks)
            those = [levels.race_name(n, rules) for n, row in enumerate(rules.rows("racialtypes")) if row.get("Label") and str(row.get("PlayerRace")) == "1"]
            raise ValueError(f"No race of this module is named in {order.who!r}. There are: {', '.join(those) or 'only those of the game'}. make_rule(\"a race of ...\") makes one. Nothing was made.")
    head = re.sub(rf"{BY_THEMSELVES}|{FOR_PLAYERS}|{CALLED}|\brace(?: of)?\b", " ", order.who, flags=re.I)
    if race < 0:
        everybody = speech.people(files)
        subject = re.sub(FILLING, " ", head.partition(":")[0], flags=re.I).strip(" ,.:")
        person = next((one for one in everybody if one.code and subject and subject.lower() in (one.title.lower(), one.code, str(one.fields.get("Tag", "")).lower())), None)
        if person:
            head = head.partition(":")[2]
    traits, number, unknown = casting.heard(without(head, race_name) if race_name else head)
    unknown = [word for word in unknown if not re.fullmatch(FILLING, f"{word} ", re.I)]
    said_sex = next((trait.name for trait in traits if trait.group == "sex"), "")
    name = order.name or race_name or (person.title if person else "") or " ".join(trait.name.title() for trait in traits if trait.group not in ("sex",) and not trait.step)
    if not name:
        raise ValueError(f"How shall that voice be, or what is it called? Such as: voice set \"Brunhild\" for players: a gruff dwarf woman. {order.who!r} says neither. Nothing was made.")
    had = [one["sex"] for one in own_book.values() if one.get("name", "").lower() == name.lower()]
    if person:
        sexes = [FEMALE if int(person.fields.get("Gender", 0)) == 1 else MALE]
    else:
        sexes = [said_sex] if said_sex else had or [MALE, FEMALE]
    own_words = re.sub(r"\s*[,:]\s*(?=[,:]|$)", "", " ".join(re.sub(FOR_PLAYERS, " ", head, flags=re.I).replace("~", " ").split())).strip(" ,.:;") if unknown and speaker.now().acts else ""
    return [one_of(order, name, sex, race, person, traits, number, own_words, [] if own_words else unknown, haks, own_book, names) for sex in sexes]


def one_of(order, name, sex, race, person, traits, number, own_words, unknown, haks, own_book, names):
    code = code_of(name, sex)
    old = own_book.get(code, {})
    if person:
        who, had, about = person, old.get("kept") or speech.of(person, bench.own_files())[0], speech.of(person, bench.own_files())[1]
    else:
        look = str(levels.Rules(haks).rows("racialtypes")[race].get("Appearance") or "") if race >= 0 else ""
        fields = {"Race": gff.Byte(int(look) if look.isdigit() and int(look) < 6 else 6), "Gender": gff.Byte(int(sex == FEMALE))}
        with_variables(fields, {speech.FIRST: str(old["first"])} if old.get("first") else {})
        who, had, about = speech.Person(f"{name} {sex}", "", fields, code), str(old.get("kept", "")), name
    kept = casting.merged(had, traits, number, own_words)
    voice = speech.fitting(who, kept, about)
    of_it = [trait.name for trait in casting.heard(f"{name} {about} {' '.join(kept.split())}")[0]] + [kin for number, kin in casting.RACES.items() if number == int(who.fields.get("Race", 6))]
    own, sounds, files, told = own_ones(order, code, haks)
    own = {int(n): line for n, line in old.get("own", {}).items() if int(n) not in sounds} | own
    mine = {int(n): sound for n, sound in old.get("sounds", {}).items() if int(n) not in own} | sounds
    noises, whose = donor(sex, of_it, f"{name} {sex}", haks)
    lines, texts = [], {}
    for n, text in sorted((setlines.lines_for(name, of_it) | own).items()):
        if n in mine:
            continue
        cry = next(cry for cry in setlines.CRIES if n in cry.numbers)
        way = None if saying.of_itself(text) or not cry.way else next(way for _, way in saying.WAYS if way.name == cry.way)
        spoken = saying.said(text, names, way)
        if spoken.lost:
            told.append(f"{', '.join(spoken.lost)} in {text[:40]!r} is nothing that a voice set can say")
        texts[n] = " ".join(saying.ASIDE.sub(" ", saying.bare(text)).split())
        if spoken.text:
            lines.append(speech.Line(who, n, texts[n], spoken, dialogs.sound_name(code, spoken.text, voice, spoken.way, speaker.name_for(voice)), cry.name, voice))
    if unknown:
        told.append(f"NOT KNOWN of a voice: {', '.join(unknown)}")
    if missing := [cry.name for cry in setlines.CRIES if not cry.lines and cry.numbers[0] not in noises | mine | own]:
        told.append(f"No set of the game fits, so there is no sound for: {', '.join(missing)}. A line below the set gives one: \"laugh: C:/my/laugh.wav\"")
    elif whose:
        told.append(f"Grunts, pain and laughter are those of the game's {whose!r}")
    title = name if person else f"{'Female' if sex == FEMALE else 'Male'}, {name}"
    return Voiced(code, title, sex, race, LISTED if person and not re.search(FOR_PLAYERS, order.who, re.I) else SHOWN, kept, own, voice, lines, noises | mine, files, texts, told)


class Plan:
    """All sets of a call, before anything is spoken"""
    def __init__(self, orders):
        self.files = bench.own_files()
        if not self.files:
            bench.now()  # it says that no module is open
        self.haks = bench.module_haks()
        self.book, names = setlines.book(*self.haks), speech.said_so()
        self.sets = [one for order in orders for one in planned(order, self.files, self.haks, self.book, names)]
        self.players_too = any(re.search(BY_THEMSELVES, order.who, re.I) for order in orders)


# ---- made ------------------------------------------------------------------------------------------------------------------------------------
def rows_for(races, table):
    """race_voices.2da with these: {race: {"Man": row, "Woman": row, "Label", "Players"}}"""
    columns = ["Label", "Man", "Woman", "Players"]
    table = table or hakbox.Table(b"2DA V2.0\r\n\r\n   " + " ".join(columns).encode() + b"\r\n0 " + b" ".join([b"****"] * len(columns)) + b"\r\n")
    for race, cells in races.items():
        while len(table.rows) <= race:
            table.rows.append([None] * len(table.columns))
        for column, value in cells.items():
            table.rows[race][table.column(column)] = str(value)
    return table


def of_people(haks):
    """race_voices.2da of the module, or None"""
    try:
        return hakbox.read_table(TABLE, haks)[0]
    except ValueError:
        return None


def voice_for(race, female, table):
    """The row of soundset.2da that this race has, or None"""
    if table is None or not 0 <= race < len(table.rows):
        return None
    row = str(table.rows[race][table.column("Woman" if female else "Man")] or "")
    return int(row) if row.isdigit() else None


def given(orders, hak):
    """The tool -> what to say"""
    plan, trying = Plan(orders), bench.trying()
    path, haks = hakbox.hak_path(hak), plan.haks
    talk, table, files, told, races, rows = owntext.Talk(bench.module_tlk(), hak), bench.table_for(hak, "soundset"), {}, [], {}, {}
    before = {path.stem for path in speech.folder().glob("*.wav")}
    for one in plan.sets:
        had = gamesounds.set_of(one.code, [path.stem, *haks])
        spoken = speech.sound_of(one.lines)
        entries = {n: (name, 0xFFFFFFFF) for n, name in one.sounds.items()}
        by = {line.number: line.name for line in one.lines}
        for n, text in one.texts.items():
            old = had.get(n, ("", 0))[1]
            entries[n] = by.get(n, one.sounds.get(n, "")), int(talk.add(text, old if old >= owntext.FIRST else None))
        files |= one.files | {f"{name}.wav": data for name, data in spoken.items()} | {f"{one.code}.ssf": gamesounds.write_set(entries, setlines.MANY)}
        was = next((row for row in table.rows if str(row[table.column("RESREF")] or "").lower() == one.code), None)
        name = str(was[table.column("STRREF")] or "") if was else ""
        row = modelbox.put_row(table, "RESREF", one.code, {"LABEL": re.sub(r"\W+", "_", one.title), "RESREF": one.code, "STRREF": talk.add(one.title, int(name) if name.isdigit() else None), "GENDER": int(one.sex == FEMALE), "TYPE": one.kind})
        rows[one.code] = row
        first = speaker.first_lines(one.voice.like) if speaker.now().acts else None
        plan.book[one.code] = {"name": re.sub(r"^(?:Fem|M)ale, ", "", one.title), "sex": one.sex, "race": one.race, "kept": one.kept, "first": first.kept() if first and first.codes else "", "own": one.own,
                               "sounds": {n: name for n, name in one.sounds.items() if f"{name}.wav" in one.files or name in map(str, dict(plan.book.get(one.code, {}).get("sounds", {})).values())}}
        if one.race >= 0:
            races.setdefault(one.race, {"Label": levels.race_name(one.race, levels.Rules(haks)).replace(" ", "_")})["Woman" if one.sex == FEMALE else "Man"] = row
            races[one.race] |= {"Players": 1} if plan.players_too else {}
        long = sum(wavebox.seconds(wavebox.read(data)) for data in spoken.values())
        told += [f"{one.title}: {casting.told(one.kept, one.voice)}, {len(one.lines)} lines, {long:.0f} seconds. soundset.2da row {row}" + (", in the list when a player makes a character" if one.kind == SHOWN else ""), *one.told,
                 *speech.hard([line for line in one.lines if line.name not in before], spoken, before)]
    files |= {"soundset.2da": table.data(), setlines.BOOK: json.dumps(plan.book, ensure_ascii=False).encode()}
    people, info = {}, plan.players_too and any(one.race >= 0 for one in plan.sets)
    if races:
        files[f"{TABLE}.2da"] = rows_for(races, of_people([path.stem, *haks] if path.is_file() else haks)).data()
        own = {code for code, one in plan.book.items() if int(one.get("race", -1)) < 0}
        theirs = {n for n, row in enumerate(table.rows) if str(row[table.column("RESREF")] or "").lower() in own}
        people, said = born_with(races, plan.files, theirs, {one.lines[0].who.code for one in plan.sets if one.race < 0 and one.kind == LISTED})
        told += said
    for one in plan.sets:
        if one.race < 0 and one.kind == LISTED:  # the set of a person
            code = one.lines[0].who.code
            fields, kind = load_gff(people.get(f"{code}.utc") or plan.files[f"{code}.utc"])
            fields["SoundSetFile"] = gff.Word(rows[one.code])
            people[f"{code}.utc"] = packed(fields, kind)
    if info:
        files |= {f"{SCRIPT}.ncs": (SCRIPTS / f"{SCRIPT}.ncs").read_bytes(), f"{SCRIPT}.nss": (SCRIPTS / f"{SCRIPT}.nss").read_bytes().replace(b"\r\n", b"\n")}
        told.append("Players of that race get it when they enter, whatever they chose before. Without \"players too\" it is only one more in their list")
    if trying is not None:
        trying.update(files | people | {f"{talk.name}.tlk": talk.data()})
        return "\n".join(told)
    if lost := owntext.speechless(hakbox.all_files(hak) | files, talk.texts):
        raise ValueError(f"{path.stem}.hak was made for a module with another .tlk: nobody finds the names in {owntext.where(lost)} here. Give another name in hak, such as {path.stem[:12]}_2. Nothing was made.")

    def meanwhile(module):
        back_up(module, bench.data / "backups")
        talk.save(bench.data / "backups")
        if talk.new_to_module:
            content.use_tlk(module, talk.name)
        if info:
            content.info_written(module, lambda fields: module_check.in_front(fields, "Mod_OnClientEntr", SCRIPT))
    megabytes = sum(len(data) for name, data in files.items() if name.endswith(".wav")) / 1e6
    told.append(f"{sum(name.endswith('.wav') for name in files)} sounds in {hak}, {megabytes:.1f} MB, spoken by {speaker.now().about}")
    told.append(bench.brought_in(hak, files, people, meanwhile=meanwhile))
    if talk.new_to_module:
        told.append(f"What players read of it is in {talk.name}.tlk, which the module uses now. Players need it besides the hak: make_release packs both.")
    return "\n".join(filter(None, told))


def born_with(races, files, own=(), apart=()):
    """Those of the module who belong to these races sound like their people now -> ({blueprint: bytes}, [what to say]). own: rows of sets that were made for somebody, and whoever has one keeps it;
    apart: the names of those who get one of their own in the same call"""
    out, names, keep = {}, [], []
    for name in sorted(files):
        if name.endswith(".utc"):
            fields, kind = load_gff(files[name])
            row = races.get(int(fields.get("Race", 6)), {}).get("Woman" if int(fields.get("Gender", 0)) == 1 else "Man")
            if row is None or name[:-4] in apart:
                continue
            if int(fields.get("SoundSetFile", 0xFFFF)) in own:
                keep.append(f"{creatures.called(fields) or name[:-4]} keeps the voice set that was made for them. If they shall sound like their people, too: edit_blueprint(\"{name[:-4]}\", \"creature\", {{\"Sound Set\": {row}}})")
            elif int(fields.get("SoundSetFile", 0xFFFF)) != row:
                fields["SoundSetFile"] = gff.Word(row)
                out[name] = packed(fields, kind)
                names.append(creatures.called(fields) or name[:-4])
    return out, [f"{len(names)} of the module {'have' if len(names) > 1 else 'has'} that voice now: {', '.join(names[:6])}{' and more' if len(names) > 6 else ''}"] * bool(names) + keep[:6] + [f"{len(keep) - 6} more keep theirs"] * (len(keep) > 6)


fresh = set()  # the file names of those who are being made: whoever was there before keeps the voice that the user gave them


def before(one, gift, old, tools):
    """shelf.Giver.before: sees who is new"""
    (fresh.discard if old else fresh.add)(one.code)
    return one, {}, {}, []


def give(fields, gift, files, haks, title):
    """shelf.Giver.give: whoever is made of a race with a voice of its own has it"""
    if (code := str(fields.get("TemplateResRef", "")).lower()) not in fresh:
        return []
    fresh.discard(code)
    return voiced(fields, haks, title)


def seen(fields, gift, on):
    """shelf.Giver.seen: the preview of somebody new has it, too"""
    if str(fields.get("TemplateResRef", "")).lower() in fresh:
        voiced(fields, on.haks)


def voiced(fields, haks, title=""):
    row = voice_for(int(fields.get("Race", 6)), int(fields.get("Gender", 0)) == 1, of_people(haks))
    if row is None or int(fields.get("SoundSetFile", 0xFFFF)) == row:
        return []
    fields["SoundSetFile"] = gff.Word(row)
    return [f"{title} has the voice of their people."]


# ---- heard before it is made -------------------------------------------------------------------------------------------------------------------
def parts_of(orders):
    """The page to listen to -> ([its parts], [the names of the sets], [what to say])"""
    plan, on, parts = Plan(orders), bench.stage_for(), []
    for n, one in enumerate(plan.sets):
        first = [next(line for line in one.lines if line.note == name) for name in setlines.FIRST if any(line.note == name for line in one.lines)] + [line for line in one.lines if line.number in one.own]
        first = list(dict.fromkeys(line.name for line in first))
        first = [next(line for line in one.lines if line.name == name) for name in first]
        others = []
        for number in range(1, casting.MANY + 1) if n < 2 and first else ():
            if number != one.voice.number:
                kept = casting.merged(one.kept, [], number)
                line, voice = first[0], speech.fitting(first[0].who, kept, first[0].who.title)
                others.append(line._replace(voice=voice, name=dialogs.sound_name(one.code, line.spoken.text, voice, line.spoken.way, speaker.name_for(voice))))
        sounds = speech.sound_of([*first, *others])
        parts.append({"by": f"In the list for players: {one.title}" if one.kind == SHOWN else one.title, "text": casting.told(one.kept, one.voice)})
        parts += [{"by": line.note, "side": 1, "text": line.text, "hear": on.sound(sounds[line.name])} for line in first]
        noise = {"attack": 11, "pain": 14, "death": 18, "laugh": 42}
        for name, number in noise.items():
            data = one.files.get(f"{one.sounds.get(number, '')}.wav") or gamesounds.data_of(one.sounds.get(number, ""), plan.haks) if one.sounds.get(number) else None
            if data and (heard := on.sound(data)):
                parts.append({"by": name, "side": 1, "text": "*a noise*", "hear": heard})
        parts += [{"by": f"Voice {line.voice.number} for {one.title}", "text": f"Say \"voice {line.voice.number}\"", "hear": on.sound(sounds[line.name])} for line in others]
        shown = {line.number for line in first}
        parts.append({"by": f"{len(one.lines) - len(first)} more lines, spoken after your yes in the same voice", "text": " / ".join(f"{line.note}: {line.text}" for line in one.lines if line.number not in shown)})
    return parts, list(dict.fromkeys(one.title.partition(", ")[2] or one.title for one in plan.sets)), ["The user can listen to some of its lines there: ask whether they like the voice and the words. The others are spoken after the yes, in the same voice", *(told for one in plan.sets for told in one.told)]
