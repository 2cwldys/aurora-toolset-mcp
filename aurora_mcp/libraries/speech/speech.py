"""Who gets which voice, and what is spoken of their conversations. The voice stays with the person, in a variable of their blueprint; how a single line is said stays in the comment of that line.
A .wav is called by all that makes it sound as it does (dialogs.sound_name), so only what has changed is spoken again, and what was heard in the preview is what goes into the hak"""
import json
import re
from typing import NamedTuple

import casting
import colortext
import creatures
import demands
import dialogs
import hakbox
import portrait
import saying
import setlines
import speaker
import stage
import wavebox
from module_check import load_gff, packed, variables_of, with_variables
from shelf import bench

FIRST = "AU_VOICE_FIRST"  # the first line of somebody (portrait.Portrait.kept), beside HAS: with it they sound the same for whoever goes on with the module, on any computer
HAS, NOTE = "AU_VOICE", re.compile(r"\s*\[voice: ([\w ]+)\]")
EVERY = r"(?:every ?(?:body|one)|all(?: of them| (?:the )?people)?|they|them)(?: (?:here|there))?"
VERB = r"sounds?|speaks?|says?|talks?|gets?|has|have|is|are|with|shall|should|need|needs|wants?|whispers?|shouts?|mutters?|never"
SILENT = re.compile(r"\b(?:silent|no voice|without (?:a )?voice|mute|not aloud|take (?:it|the voice) away)\b", re.I)
AGAIN = re.compile(r"\b(?:instead of (?:his|her|its|their|my) own|replace\w*|over my own)\b", re.I)
SAY = re.compile(r"\s*say\s+[\"']?(.+?)[\"']?\s+(?:as|like)\s+[\"']?(.+?)[\"']?\s*\.?\s*", re.I)
KEPT = 400  # .wav files of what was only listened to, so that nothing is spoken twice


class Order(NamedTuple):
    who: list     # names, [] for everybody
    traits: list
    number: int   # which of the voices, 0: the one they have
    way: object   # a saying.Way for all of it, or None
    line: str     # only this line is meant
    silent: bool
    again: bool   # also where the user has a sound of their own
    own: str = ""  # what was said about the voice, in the user's words


class Person(NamedTuple):
    title: str
    code: str     # of the blueprint in the module, "" if there is none
    fields: dict  # of that, or as they stand in the area
    talk: str


class Line(NamedTuple):
    who: Person
    number: int
    text: str
    spoken: saying.Spoken
    name: str     # of its .wav
    note: str     # the way that the user wanted for it
    voice: casting.Voice


# ---- what is asked for -------------------------------------------------------------------------------------------------------------------
def understood(sentence):
    """"Marta and the cook: old, hoarse" -> (Order, [words that nothing here knows])"""
    quoted = re.search(dialogs.QUOTED, sentence)
    rest = sentence.replace(quoted[0], " ") if quoted else sentence
    silent, again = bool(SILENT.search(rest)), bool(AGAIN.search(rest))
    rest = AGAIN.sub(" ", SILENT.sub(" ", rest))
    head, colon, tail = rest.partition(":")
    if not colon:
        gives = (re.fullmatch(rf"\s*(?:please )?give\s+(.+)\s+({what})[ .!]*", rest, re.I) for what in (r"(?:an?|another|the (?:first|second|third|other))\s(?:.*\s)?voices?", "voices?"))
        if gift := next(filter(None, gives), None):  # "give Marta an old voice"
            head, tail = gift[1], gift[2]
        elif after := re.fullmatch(r"\s*(.*?\bvoices?(?: number)?(?: \d)?)\s+(?:for|of)\s+(.+)", rest, re.I):  # "the second voice for Marta"
            head, tail = after[2], after[1]
        elif hit := re.search(rf"\b(?:{VERB})\b", rest, re.I):
            head, tail = rest[:hit.start()], rest[hit.start():]
    head = re.sub(r"^\s*(?:please )?(?:let me|let us|i want to|i'd like to|can i) hear (?:what |how )?", "", head, flags=re.I)
    names = [re.sub(r"^(?:give|let|make|the|a|an|his|her|their|my|all|both|to)\s+", "", re.sub(r"^(?:give|let|make)\s+", "", part.strip(" .,!"), flags=re.I), flags=re.I) for part in re.split(r",|&|\band\b", head)]
    names = [name for name in names if name]
    if len(names) == 1 and re.fullmatch(EVERY, names[0], re.I) or not names and re.search(r"\w", sentence):
        names = []
    ways = saying.WAYS if quoted else saying.OF_ALL
    way = saying.way_of(tail, ways)
    traits, number, unknown = casting.heard(tail if not way else re.sub("|".join(pattern for pattern, _ in ways), " ", tail, flags=re.I))
    return Order(names, traits, number, way, next(filter(None, quoted.groups()), "") if quoted else "", silent, again, re.sub(r"^(?:to be|be|sounds?|speaks?|talks?|is|has|gets?|should|shall|needs?)\b\s*", "", " ".join(tail.replace("~", " ").split()).strip(" .,!;:"), flags=re.I)), unknown


# ---- who that is ---------------------------------------------------------------------------------------------------------------------------
def people(files, area=""):
    """[Person] of all who have a conversation of the module, those with a blueprint first"""
    out, met = [], set()
    placed = {}
    for name in sorted(files):
        if name.endswith(".git") and (not area or name[:-4] == area):
            for one in load_gff(files[name])[0].get("Creature List", ()):
                placed.setdefault((str(one.get("TemplateResRef") or "").lower(), str(one.get("Conversation") or "").lower(), creatures.called(one)), one)
    codes = {code for code, _, _ in placed}
    for name in sorted(files):
        if name.endswith(".utc") and (not area or name[:-4] in codes):
            fields = load_gff(files[name])[0]
            if f"{(talk := str(fields.get('Conversation') or '').lower())}.dlg" in files:
                out.append(Person(creatures.called(fields) or name[:-4], name[:-4], fields, talk))
                met.add((name[:-4], talk))
    for (code, talk, title), one in placed.items():
        if f"{talk}.dlg" in files and (code, talk) not in met and not any(had.talk == talk and had.title == title for had in out):
            out.append(Person(title or str(one.get("Tag")), code if f"{code}.utc" in files else "", one, talk))
    return out


def called(name, everybody, files, areas):
    """Those of them who are meant by a name, by what they are, or by whatever another library knows"""
    words = name.lower().strip()
    names = lambda one: (one.title.lower(), one.code, str(one.fields.get("Tag", "")).lower(), one.talk)
    if exact := [one for one in everybody if words in names(one)]:
        return exact
    those = {(creatures.called(entry), str(entry.get("Conversation") or "").lower()) for _, entry in demands.meant(name, files, areas)}
    if there := [one for one in everybody if (one.title, one.talk) in those]:
        return there
    single = re.sub(r"(?<=\w)s$", "", words)
    return [one for one in everybody if re.search(rf"\b{re.escape(single)}s?\b", " ".join((one.title.lower(), str(one.fields.get("Tag", "")).lower().replace("_", " "))))]


def of(one, files):
    """(what is kept of the voice of somebody, the words that they were made from)"""
    fields = load_gff(files[f"{one.code}.utc"])[0] if one.code else one.fields
    return str(variables_of(fields).get(HAS, "")), str(fields.get("Comment", ""))


# ---- what has to be said ---------------------------------------------------------------------------------------------------------------------
class Plan:
    """All that one call does, before anything is spoken"""
    def __init__(self, who, area=""):
        self.files, self.told, self.lines, self.sounds, self.notes, self.voices, self.kept, self.likes = bench.own_files(), [], [], {}, {}, {}, {}, {}
        if not self.files:
            bench.now()  # it says that no module is open
        self.names, areas = said_so(), [name[:-4] for name in self.files if name.endswith(".are")]
        if area:
            area = next((code for code in areas if area.lower() in (code, colortext.title(load_gff(self.files[f"{code}.are"])[0]["Name"]).lower())), "") or self.no_area(area, areas)
        everybody, owners = people(self.files, area), people(self.files)
        for sentence in filter(str.strip, re.split(r"[\n;]+", who)):
            if hit := SAY.fullmatch(sentence):
                self.names[hit[1]] = hit[2]
                self.told.append(f"{hit[1]} is said {hit[2]!r} from now on")
                for one in owners:  # whoever has a voice says it anew
                    if of(one, self.files)[0]:
                        self.speaks(one, Order([], [], 0, None, "", False, False), owners)
                continue
            order, unknown = understood(sentence)
            if unknown and speaker.now().acts and not order.line:  # it understands whatever is said about a voice. "Tired of life" is no mood then
                unknown, order = [], order._replace(way=None)
            else:
                order = order._replace(own="")
            if unknown:
                self.told.append(f"NOT KNOWN of a voice: {', '.join(unknown)}")
            those = everybody if not order.who else []
            for name in order.who:
                if found := called(name, everybody, self.files, areas):
                    those += [one for one in found if one not in those]
                else:
                    self.told.append(f"NOBODY with a conversation is called {name!r}. There are: {', '.join(dict.fromkeys(one.title for one in everybody)) or 'none yet, write_conversation makes one'}")
            if not everybody and not order.who:
                self.told.append("Nobody has a conversation yet: make_person(\"... who says 'Welcome!'\") or write_conversation")
            for one in those:
                self.speaks(one, order, owners)

    def no_area(self, area, areas):
        raise ValueError(f"No area is called {area!r}. There are: {', '.join(areas)}")

    def speaks(self, one, order, owners):
        """What somebody says, with their voice"""
        had, about = self.kept.get(one.code) or of(one, self.files)[0], of(one, self.files)[1]
        had = had or setlines.of_race(int(one.fields.get("Race", 6)), int(one.fields.get("Gender", 0)) == 1, bench.module_haks())  # they sound like their people, until something else is said of them
        kept = casting.merged(had, order.traits, order.number, order.own)
        voice = fitting(one, kept, about)
        self.likes[one.code] = voice.like
        if one.code and not order.silent:
            self.kept[one.code] = kept
        self.voices[one.title, one.talk] = "" if order.silent else casting.told(kept, voice)
        tag, wanted, theirs, hits = str(one.fields.get("Tag", "")).lower(), " ".join(order.line.lower().split()).strip(" .!?"), 0, 0
        for_all, own = order.way if not order.line else None, 0  # own: lines that say themselves how they are meant, which counts more than what is said of all
        others = {str(other.fields.get("Tag", "")).lower() for other in owners} - {tag}
        for line in dialogs.said_in(self.files[f"{one.talk}.dlg"]):
            if line.speaker and line.speaker.lower() != tag and line.speaker.lower() in others or wanted and wanted not in line.text.lower():
                continue
            hits += 1
            if line.sound and not dialogs.is_spoken(line.sound, one.talk) and not order.again:
                theirs += 1
                continue
            spot = (one.talk, line.number)
            if order.silent:
                self.sounds[spot] = ""
                continue
            keeps = bool(for_all and saying.of_itself(line.text))
            own += keeps
            note = "" if keeps else order.way.name if order.way else (self.notes[spot] if spot in self.notes else (NOTE.search(line.note) or ["", ""])[1])
            spoken = saying.said(line.text, self.names, saying.way_of(note) if note else None)
            if spoken.lost:
                self.told.append(f"{one.title}: {', '.join(spoken.lost)} in {line.text[:40]!r} can't be spoken, for only the game knows it. The text on the screen stays")
            if not spoken.text:
                continue
            name = dialogs.sound_name(one.talk, spoken.text, voice, spoken.way, speaker.name_for(voice))
            self.sounds[spot], self.notes[spot] = name, note
            self.lines = [had for had in self.lines if (had.who.talk, had.number) != spot] + [Line(one, line.number, line.text, spoken, name, note, voice)]
        if for_all:
            self.told.append(f"{one.title}: each line {for_all.name}" + (f", but not the {own if own > 1 else 'one'} that {'say themselves how they are' if own > 1 else 'says itself how it is'} meant" if own else ""))
        if theirs:
            self.told.append(f"{one.title}: {theirs} line{'s have a sound' if theirs > 1 else ' has a sound'} of the user's own, which stays. \"... instead of their own\" replaces it")
        if not hits:
            self.told.append(f"{one.title} says nothing like {order.line!r}" if wanted else f"{one.title} says nothing yet")

    def changed(self):
        """{file: bytes} of the conversations and people that are different now"""
        out = {}
        for talk in dict.fromkeys(talk for talk, _ in self.sounds):
            data = self.files[f"{talk}.dlg"]
            had = {line.number: line for line in dialogs.said_in(data)}
            sounds = {number: name for (its, number), name in self.sounds.items() if its == talk and had[number].sound != name}
            comments = {number: (NOTE.sub("", had[number].note) + (f" [voice: {note}]" if note else "")).strip() for (its, number), note in self.notes.items() if its == talk}
            comments = {number: note for number, note in comments.items() if note != had[number].note}
            if sounds or comments:
                out[f"{talk}.dlg"] = dialogs.sounding(data, sounds, comments)
        for code, kept in self.kept.items():
            fields, kind = load_gff(self.files[f"{code}.utc"])
            first = speaker.first_lines(self.likes[code]) if speaker.now().acts else None
            new = {HAS: kept} | ({FIRST: first.kept()} if first and first.codes else {})
            if any(variables_of(fields).get(name) != value for name, value in new.items()):
                with_variables(fields, new)
                out[f"{code}.utc"] = packed(fields, kind)
        return out


# ---- speaking ----------------------------------------------------------------------------------------------------------------------------------
def folder():
    (there := bench.data / "speech").mkdir(parents=True, exist_ok=True)
    return there


def said_so():
    """{a name: how it is said}, which the user has told once for all"""
    try:
        return json.loads((folder() / "names.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def sound_of(lines):
    """{name of a sound: its .wav} of these lines. What was spoken before isn't spoken again"""
    out, new = {}, {}
    for line in lines:
        path = folder() / f"{line.name}.wav"
        if path.is_file():
            out[line.name] = path.read_bytes()
            path.touch()
        else:
            new[line.name] = speaker.Line(line.spoken.text, line.voice, line.spoken.way)
    for name, data in zip(new, speaker.spoken([*new.values()]) if new else ()):
        stage.keep(folder() / f"{name}.wav", data)
        out[name] = data
    for old in sorted(folder().glob("*.wav"), key=lambda path: path.stat().st_mtime)[:-KEPT]:
        old.unlink(missing_ok=True)
    return out


def hard(lines, sounds, before):
    """[what to say] about voices that are hard to understand: of each person the longest line that is new is listened to"""
    longest = {}
    for line in lines:
        if line.name not in before and len(line.spoken.text) > len(longest[line.who.title].spoken.text if line.who.title in longest else ""):
            longest[line.who.title] = line
    bad = speaker.unclear([(line.spoken.text, sounds[line.name]) for line in longest.values()])
    return [f"{title} may be HARD TO UNDERSTAND: this computer listened to {line.spoken.text[:60]!r} and missed most of it. A gentler or higher voice helps" for title, line in longest.items() if line.spoken.text in bad]


def others(plan):
    """For each person two more voices with the first thing they say, to choose from -> [Line]"""
    out, met = [], set()
    for line in plan.lines:
        if (key := (line.who.title, line.who.talk)) not in met:
            met.add(key)
            about = of(line.who, plan.files)[1]
            for number in range(1, casting.MANY + 1) if not speaker.now().acts or len(met) <= 2 else ():  # each of those voices takes a while there
                if number != line.voice.number:
                    kept = casting.merged(plan.kept.get(line.who.code, ""), [], number)
                    voice = fitting(line.who, kept, about)
                    out.append(line._replace(voice=voice, name=dialogs.sound_name(line.who.talk, line.spoken.text, voice, line.spoken.way, speaker.name_for(voice))))
    return out


def given(who, area="", hak="my_things"):
    """The tool -> what to say"""
    if speaker.lacking():
        return speaker.fetched()
    if not speaker.now():
        return speaker.silence()
    plan = Plan(who, area)
    if any(name not in said_so() or said_so()[name] != sound for name, sound in plan.names.items()) and bench.trying() is None:
        stage.keep(folder() / "names.json", json.dumps(plan.names, ensure_ascii=False).encode(), same=False)
    before = {path.stem for path in folder().glob("*.wav")}
    sounds, changed = sound_of(plan.lines), plan.changed()
    there = hakbox.all_names(hak)
    new = {f"{name}.wav": data for name, data in sounds.items() if f"{name}.wav" not in there}
    if not new and not changed:
        return "\n".join([*plan.told, *(["Nothing to do: all of it is spoken already, just so"] if plan.lines else ["Nothing was changed"])])
    said = [f"{title}: {voice or 'no voice any more'}, {count} line{'s' * (count != 1)}" for (title, talk), voice in plan.voices.items()
            for count in [sum((line.who.title, line.who.talk) == (title, talk) for line in plan.lines) or sum(its == talk for its, _ in plan.sounds)]]
    if new:
        long = sum(wavebox.seconds(wavebox.read(data)) for data in new.values())
        said.append(f"{len(new)} new in {hak}, {long:.1f} seconds, {sum(map(len, new.values())) / 1e6:.1f} MB, spoken by {speaker.now().about}")
        said += [*hard(plan.lines, sounds, before), *filter(None, [speaker.livelier()])]
    return "\n".join([*said, *plan.told, *filter(None, [bench.brought_in(hak, new, changed)])])


def seen(who, area="", hak="my_things"):
    """shelf.Tool.sees: a page to listen to, with two more voices for each person"""
    return shown(who, *parts_of(who, area))


def parts_of(who, area=""):
    """-> ([part of the page], [whose voices], [what to say])"""
    plan = Plan(who, area)
    more, before = others(plan), {path.stem for path in folder().glob("*.wav")}
    sounds = sound_of([*plan.lines, *more])
    on = bench.stage_for()
    parts, titles = [], list(dict.fromkeys(line.who.title for line in plan.lines))
    for title in titles:
        its = [line for line in plan.lines if line.who.title == title]
        parts.append({"by": title, "text": plan.voices[title, its[0].who.talk]})
        parts += [{"by": f"{title}{f', {line.spoken.way.name}' if line.spoken.way.name else ''}", "side": 1, "text": line.text, "hear": on.sound(sounds[line.name])} for line in its]
        parts += [{"by": f"Voice {line.voice.number} for {title}", "text": f"Say \"voice {line.voice.number} for {title}\"", "hear": on.sound(sounds[line.name])} for line in more if line.who.title == title]
    return parts, titles, ["The user can listen to each line there, and to two other voices for each person: ask which they like", *plan.told, *hard(plan.lines, sounds, before)] if parts else plan.told


def shown(who, parts, titles, said):
    title = f"Voices of {', '.join(titles[:3])}{f' and {len(titles) - 3} more' if len(titles) > 3 else ''}" if titles else "No voices"
    return bench.stage_for().written("voices", {"title": title, "said": " ".join(who.split()), "read": parts or [{"text": line} for line in said], "state": "preview", "number": bench.next_preview()}), title, said


def aloud(code, fields, lines):
    """shelf.ALOUD: what somebody says in passing, if they have a voice"""
    kept = str(variables_of(fields).get(HAS, ""))
    if not kept or not (one := speaker.now()):
        return {}
    who, names = Person(creatures.called(fields) or code, code, fields, code), said_so()
    voice = fitting(who, kept, str(fields.get("Comment", "")))
    spoken = [Line(who, n, line, its, dialogs.sound_name(code, its.text, voice, its.way, speaker.name_for(voice)), "", voice) for n, line in enumerate(lines) if (its := saying.said(line, names)).text]
    sounds = sound_of(spoken)
    return {line.text: (line.name, sounds[line.name]) for line in spoken}


def fitting(who, kept, about):
    """The casting.Voice of a Person. Who has said their first line keeps that voice, whatever else changes, until the user wants another one"""
    voice = casting.voice(who.title, kept, about, int(who.fields.get("Race", 6)), int(who.fields["Gender"]) if "Gender" in who.fields else None)
    if (had := portrait.read(str(variables_of(who.fields).get(FIRST, "")))) and had.of == voice.like.of:
        return voice._replace(like=had)
    return voice._replace(like=speaker.first_lines(voice.like))


def loose(files):
    """shelf.LOOSE: people with a voice who say something new that nobody has spoken yet"""
    out = {}
    for name in sorted(files):
        if name.endswith(".utc") and HAS.encode() in files[name]:
            fields = load_gff(files[name])[0]
            talk = str(fields.get("Conversation") or "").lower()
            if f"{talk}.dlg" in files and variables_of(fields).get(HAS):
                if many := sum(not line.sound and bool(saying.said(line.text).text) for line in dialogs.said_in(files[f"{talk}.dlg"])):
                    out[creatures.called(fields) or name[:-4]] = many
    return [f"new lines that nobody has spoken yet: {', '.join(f'{many} of {who}' for who, many in out.items())}: give_voice(\"{', '.join(out)}\")"] if out else []
