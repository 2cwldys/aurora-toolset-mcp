"""A sound in an area, from a sentence: "crows now and then by day", "a waterfall, heard 30 m far". What plays, how it goes on, when, how far and how loud"""
import re
from typing import NamedTuple

from nwn import gff

import footprint
import gamesounds
import modelbox
import naming
import soundbook
import wavebox
from module_check import load_gff, plain

ON, NOW, ONCE = "on and on", "now and then", "once"
FAR, AROUND = 15, 10  # meters: how far one hears it, and how far from its spot it may come, if it comes from all around
LIKE = "animalcriesday"  # the game's own blueprint that all others are made from
FOLDERS = {"an": 6, "pl": 5, "na": 7, "wt": 8, "mg": 12, "hr": 12}  # what the names of the game's sounds begin with (al_wt_rainhard1) -> a folder of the palette. All others: Civilization, 13
DAY, NIGHT, ALWAYS = 1, 2, 3  # Times of a sound. 0: only at the hours in the bits of Hours
HOURS = {"dawn": (5, 7), "sunrise": (5, 7), "daybreak": (5, 7), "morning": (6, 10), "noon": (12, 13), "midday": (12, 13), "afternoon": (13, 18), "dusk": (18, 20), "sunset": (18, 20), "evening": (18, 22), "midnight": (0, 1)}
UNIT = {"s": 1, "sec": 1, "second": 1, "min": 60, "minute": 60}
# what is said about how often it plays -> seconds from, to
OFTEN = ((r"\bevery few seconds\b|\boften\b|\bfrequent(?:ly)?\b", (5, 12)), (r"\bevery (?:half a|half) minute\b", (25, 35)), (r"\bevery minute\b", (50, 70)), (r"\bevery few minutes\b|\brare(?:ly)?\b|\bseldom\b", (90, 200)),
         (r"\b(?:every )?now and (?:then|again)\b|\bfrom time to time\b|\bat times\b|\bsometimes\b|\boccasional(?:ly)?\b|\bonce in a while\b|\brandom(?:ly)?\b|\bhere and there\b|\brepeated(?:ly)?\b|\bagain and again\b", ()))
ALL_THE_TIME = r"\bon and on\b|\ball the time\b|\bconstant(?:ly)?\b|\bstead(?:y|ily)\b|\bnon-?stop\b|\bcontinuous(?:ly)?\b|\bendless(?:ly)?\b|\bwithout (?:an? )?(?:end|pause|stop|stopping|break)\b|\b(?:in a |as a )?loop(?:s|ing|ed)?\b|\balways\b"
BY_SCRIPT = r"\b(?:only |just )?once\b|\b(?:only )?(?:for|by|from) (?:an? |the |my |your )?(?:scripts?|conversations?|dialogs?)\b|\bone time\b|\bwhen (?:an? |the |my )script (?:plays|calls|says)(?: it| so)?\b"
BY_DAY = r"\b(?:only )?(?:(?:by|at|during|in) (?:the )?day(?:time|light)?|in daytime|when it is light)\b"
BY_NIGHT = r"\b(?:only )?(?:(?:by|at|during|in) (?:the )?night(?:time)?|nightly|after dark|when it is dark)\b"
AT_HOURS = rf"\b(?:only )?(?:at|in|during|around)(?: the)?(?: early| late)? ({'|'.join(HOURS)})\b"
FROM_TO = r"\b(?:only )?(?:from|between) (\d{1,2})(?::00)?\s*(?:to|and|until|till|-|–)\s*(\d{1,2})(?::00)?\s*(?:o'?clock|h\b|hours)"
EVERYWHERE = r"\b(?:to be |can be )?(?:heard )?(?:everywhere|all over(?: the (?:place|area|map))?|(?:in|over|through|throughout) the (?:whole|entire) (?:area|map)|throughout(?: the (?:area|map))?|area-?wide)\b"
HOW_FAR = r"\b(?:(?:and|is|to be|can be|one|you|people)\s+)*(?:hears? it |heard |hearable |audible )?(?:from |up to |within |for |as far as |over |in a radius of |radius )*(\d+(?:\.\d+)?)\s*m(?:eters?|etres?)?\b(?:\s*(?:far|away|around|wide|radius))*"
LOUDNESS = ((r"\bvery (?:quiet|soft|faint)(?:ly)?\b|\b(?:barely|hardly) (?:audible|heard|to be heard)\b", 45), (r"\bquiet(?:ly)?\b|\bsoft(?:ly)?\b|\bfaint(?:ly)?\b|\bmuffled\b|\bhushed\b|\bquieter\b|\bsofter\b", 75), (r"\bvery loud(?:ly)?\b|\bloud(?:ly|er)?\b|\bfull volume\b", 127))
LARGE = ((r"\b(?:huge|giant|gigantic|enormous|mighty)\b", 2.2), (r"\b(?:big|large|great|heavy|deep)\b", 1.5), (r"\b(?:small|little|high)\b", 0.7), (r"\b(?:tiny)\b", 0.5))
AT = r"(?:(?:right|just|somewhere|coming|heard) )*(?:next to|close to|near(?: to| by)?|beside|by|at|in(?:side)?|on|around|behind|under|below|over|above|along|among|between|opposite|outside|in front of|from|across)\b"
STILL = r"bell|gong|music|horn|flute|harp|drum|song|sing|voice|whisper|chant|speak|talk"  # these sound wrong if each time is a little higher or lower
FILLERS = set("heard hear hears audible play plays playing please make makes making add put place want need should shall be are was that which who there here only just also sounds sounding noise few each all time "
              "can get goes go going comes come coming give gives something someone somebody around near by at as but not so sounds loudness volume area map me us i we you".split())


class Wish(NamedTuple):
    """What a sentence says. What it doesn't say is empty"""
    title: str
    sentence: str
    words: str  # what shall be heard
    goes: str
    every: tuple  # seconds from, to
    when: tuple  # (Times, Hours)
    far: float
    everywhere: bool
    loud: int
    large: float
    unused: tuple


class Made(NamedTuple):
    code: str
    title: str
    goes: str
    plays: list  # the names of its sounds
    said: str  # all about it
    fresh: bool
    unused: tuple


def understood(sentence, title=""):
    """-> Wish"""
    left = " ".join(str(sentence).lower().replace("’", "'").split())

    def take(pattern):
        nonlocal left
        if hit := re.search(pattern, left):
            left = f"{left[:hit.start()]} , {left[hit.end():]}"
        return hit
    goes, every, when = "", (), ()
    if hit := take(r"\bevery (\d+(?:\.\d+)?)(?:\s*(?:-|–|to|or)\s*(\d+(?:\.\d+)?))?\s*(s|sec|second|min|minute)s?\b"):
        first, last = float(hit[1]), float(hit[2] or 0)
        goes, every = NOW, tuple(v * UNIT[hit[3]] for v in ((first, last) if last > first else (first * 0.85, first * 1.15)))
    for pattern, seconds in OFTEN:
        if take(pattern):
            goes, every = NOW, every or seconds
    if take(BY_SCRIPT):
        goes = goes or ONCE
    if take(ALL_THE_TIME):
        goes = goes or ON
    if hit := take(FROM_TO):
        first, last = int(hit[1]) % 24, int(hit[2]) % 24
        when = 0, sum(1 << (first + n) % 24 for n in range((last - first) % 24 or 24))
    elif hit := take(AT_HOURS):
        when = 0, sum(1 << n for n in range(*HOURS[hit[1]]))
    elif take(BY_DAY):
        when = DAY, 0
    elif take(BY_NIGHT):
        when = NIGHT, 0
    everywhere, far = bool(take(EVERYWHERE)), 0
    if hit := take(HOW_FAR):
        far = min(200.0, max(2.0, float(hit[1])))
    loud = next((much for pattern, much in LOUDNESS if take(pattern)), 0)
    large = next((much for pattern, much in LARGE if re.search(pattern, left)), 1.0)
    words, unused = soundbook.sorted_out(left, FILLERS)
    return Wish(title.strip() or title_of(words), str(sentence).strip(), " ".join(words), goes, every, when, far, everywhere, loud, large, tuple(unused))


def only_where(part):
    """Whether it says where a sound comes from, "next to the mill", and names none of its own as "in the yard a hammer" and "at the gate guards talking" do"""
    hit = re.match(AT, part, re.I)
    return bool(hit) and not re.search(r"\w\s+(?:an?|some)\s|\b(?!(?:building|clearing|landing|railing|wing|spring|crossing|ceiling|lodging|mooring|opening|dwelling|king|ring)\b)\w+ing\b", part[hit.end():], re.I)


def several(sentence):
    """"Seagulls calling, waves on the shore, a distant horn" are three sounds, but "a bell, quietly, every 20 seconds" is one -> [sentence]. As one, a beggar called out for all three"""
    parts = [part.strip() for part in re.split(r",(?:\s*and\b)?", str(sentence)) if part.strip()]
    if len(parts) < 2 or any(re.match(r"(?:\w+(?:ing|ly|ed)(?:$|\s+(?:in|at|on|by|from|through|over|and|the|an?|\w+ly)\b)|or|but|which|that|then|every)", part, re.I) for part in parts):
        return [sentence]
    out, heard, waits, first = [], set(), "", only_where(parts[0])
    for part in parts:
        if first and only_where(part):  # "in the tower, a bell": who begins like that says each place before what is heard there
            waits += f"{part}, "
            continue
        some = soundbook.chosen(wish.words)[0] if not only_where(part) and (wish := understood(part)).words else []
        if some and some[0] not in heard:
            out.append(waits + part)
            heard.add(some[0])
        else:  # how the one before goes, where it comes from, or something that nobody has: built() tells of it
            out = [*out[:-1], f"{out[-1]}, {waits}{part}"] if out else [waits + part]
        waits = ""
    return [*out[:-1], f"{out[-1]}, {waits[:-2]}"] if waits and out else out or [sentence]


def title_of(words):
    return " ".join(word.capitalize() for word in words[:4]) or "Sound"


def those_in(files):
    """{code: (title, the sentence it was made from)} of the sounds of a module"""
    rows = {name[:-4]: load_gff(data)[0] for name, data in files.items() if name.endswith(".uts")}
    return {code: (plain(fields.get("LocName", "")), footprint.wish_in(fields.get("Comment", ""))) for code, fields in rows.items()}


def from_a_spot(wish, old, spot):
    """Whether it comes from one spot. Else it is heard everywhere in the area"""
    return not (wish.everywhere or spot == "area" and not wish.far) if not old or wish.everywhere or wish.far else bool(int(old.get("Positional", 0)))


def one_channel(kept, code, loop, files, haks):
    """Only a sound with one channel comes from a spot: of 27048 that the game's own makers have placed so, a single one has two. Whichever has two gets a copy with one -> (what is played now, what is said
    about it). files: where the copies go"""
    wide = {name: data for name in kept if f"{name}.wav" not in files and wavebox.channels(data := gamesounds.data_of(name, haks) or b"") > 1}
    names = {name: code if len(kept) == 1 else f"{code}_{n}" for n, name in enumerate(kept, 1) if name in wide}
    names = {name: its if its != name.lower() else f"{code[:12]}_{n}m" for n, (name, its) in enumerate(names.items(), 1)}  # the user's own one stays as it is
    files |= {f"{names[name]}.wav": wavebox.written(wavebox.fitted(wavebox.read(data), 30.0, loop, None)) for name, data in wide.items()}
    return [names.get(name, name) for name in kept], f"; {', '.join(wide)} has two channels, and only a sound with one comes from a spot, so a copy with one is played" if wide else ""


def built(wishes, sounds=(), own=None, haks=(), hak="my_things", spots=()):
    """-> ({file: bytes} for the hak, {file: bytes} for the module, [Made]). sounds: what the only one of them shall play, as find_sounds gives it. spots: for each what is known about
    its place: "area" (somewhere in it), "around" (from all sides of a spot), "spot" or "" """
    files, blueprints, credits, out, own = {}, {}, [], [], own or {}
    there, names = those_in(own), modelbox.taken(hak, haks)
    for number, wish in enumerate(wishes):
        spot = spots[number] if number < len(spots) else ""
        code, title = naming.named(wish.title, wish.sentence, wish.title != title_of(wish.words.split()), there, names)
        old = load_gff(own[f"{code}.uts"])[0] if f"{code}.uts" in own else {}
        some, endless, missed = (list(sounds), None, []) if sounds else soundbook.chosen(wish.words, wish.goes == ON if wish.goes else None) if wish.words else ([], None, [])
        if not some and not sounds:  # "creaking floorboards and wind howling through the cracks": what is there of it, the first part first
            parts = [part for part in re.split(r"\band\b|\bwith\b|\bthrough\b|[,;]", wish.sentence.lower()) if part.strip()]
            heard = [(part, *soundbook.chosen(understood(part).words, wish.goes == ON if wish.goes else None)) for part in parts if len(parts) > 1 and understood(part).words]
            if found := next((one for one in heard if one[1]), None):
                some, endless = found[1:3]
                missed = [*found[3], *(part.strip() for part, *_ in heard if part != found[0])]
        unused = () if sounds else tuple(word for word in (*wish.unused, *missed) if not (some and str(some[0]) in soundbook.HERE and any(re.search(pattern, word) for pattern, _ in LARGE)))
        if not some and not old:
            raise ValueError(f"What shall be heard? No sound of the game and none made here fits {wish.sentence!r}. find_sounds({wish.words or wish.sentence!r}, where='online') finds free ones on the "
                             "internet; give what the user takes in sounds.")
        if some and endless is None:
            endless = soundbook.endless(some[0])
        goes = wish.goes or (ON if old.get("Looping") else NOW if old.get("Continuous") else ONCE) if old and not some else wish.goes or (ON if endless else NOW)
        kept, told = [str(one["Sound"]) for one in old.get("Sounds", ())], []
        if some:
            if goes == ON:
                some = some[:1]
            elif goes == NOW and len(some) == 1 and str(some[0]).lower() in soundbook.HERE and not endless:
                some = [some[0]] * 3  # each time a little other
            kept = []
            for n, what in enumerate(some, 1):
                name = code if len(some) == 1 else f"{code}_{n}"
                one = gamesounds.taken(what, name, wish.large, goes == ON, haks, 30.0 if goes == ON else 15.0)
                data = one.data
                if data and not one.credit:  # not one of the game that becomes a loop below: that stays the game's
                    here = str(what).lower().removesuffix(".wav") in soundbook.HERE
                    if here or not gamesounds.of_the_game(what):
                        soundbook.remember(data, "Made here" if here else "Your own file")
                if not data and goes == ON and not soundbook.endless(one.name):  # one of the game that ends: its end is joined to its beginning
                    data = wavebox.written(wavebox.fitted(wavebox.read(gamesounds.data_of(one.name, haks)), 30.0, True, None))
                if data:
                    files[f"{name}.wav"] = data
                    credits += [f"{name}.wav | {one.credit}"] if one.credit else []
                kept.append(name if data else one.name)
                told += [one.said] if one.said not in told else []
        beside = ""
        if from_a_spot(wish, old, spot):
            try:
                kept, beside = one_channel(kept, code, goes == ON, files, haks)
            except wavebox.NoSound as err:
                wish, beside = wish._replace(everywhere=True), f"; not from its spot, for only a sound with one channel comes from there, and nobody here could make one of its two: {err}"
        fields = settled(wish, old, goes, kept, spot)
        blueprints[f"{code}.uts"] = modelbox.blueprint("uts", code, title, fields, LIKE, "LocName")
        out.append(Made(code, title, goes, kept, told_of(fields, goes, told or kept, spot) + beside, not old, unused))  # how large it is changes only what is made here
        there[code] = title, wish.sentence
    return files | gamesounds.credited(credits), blueprints, out


def settled(wish, old, goes, sounds, spot):
    """The settings of the blueprint. What the sentence doesn't say stays as it was, or is what the game's own ones have"""
    fields = {key: value for key, value in old.items() if key not in ("TemplateResRef", "LocName")}
    fields |= {"Sounds": gff.List([gff.Struct(0, Sound=gff.ResRef(name)) for name in sounds]), "Comment": footprint.with_wish(old.get("Comment", ""), wish.sentence) if not old or wish.words else str(old.get("Comment", ""))}
    if not old or wish.goes:
        fields |= {"Active": goes != ONCE, "Continuous": goes == NOW, "Looping": goes == ON, "Interval": 25000 if goes != ON else 0, "IntervalVrtn": 5000 if goes != ON else 0,
                   "PitchVariation": 0.15 if goes == NOW and not re.search(STILL, " ".join([wish.words, *sounds])) else 0.0}
    fields["Random"] = len(sounds) > 1 and not fields["Looping"]
    if wish.every and fields["Continuous"]:
        first, last = wish.every
        fields |= {"Interval": round((first + last) * 500), "IntervalVrtn": round((last - first) * 500)}
    if not old or wish.when:
        fields |= dict(zip(("Times", "Hours"), wish.when or (ALWAYS, 0)))
    if not old or wish.everywhere or wish.far:
        placed = from_a_spot(wish, old, spot)
        around = AROUND if spot == "around" and placed and not fields["Looping"] else 0
        fields |= {"Positional": placed, "RandomPosition": around > 0, "RandomRangeX": float(around), "RandomRangeY": float(around)}
    if not old or wish.far or wish.loud:
        far = wish.far or (float(old["MaxDistance"]) if old else FAR * (1.7 if wish.loud > 120 else 0.7 if 0 < wish.loud < 60 else 1))
        fields |= {"MaxDistance": float(far), "MinDistance": far / 10, "Volume": wish.loud or (int(old["Volume"]) if old else 127)}
    if not old:
        fields["PaletteID"] = next((FOLDERS.get(hit[1], 13) for name in (*sounds, *soundbook.chosen(wish.words)[0]) if (hit := re.match(r"a[ls]_([a-z]{2})_", name))), 13)
    placed = bool(fields["Positional"])
    fields["Priority"] = (2, 3)[placed] if fields["Looping"] else (19, 20)[placed]  # rows of prioritygroups.2da, as the toolset sets them
    return {key: int(value) if isinstance(value, bool) else value for key, value in fields.items()}


def told_of(fields, goes, sounds, spot=""):
    """All about a sound, in words"""
    first, last = (int(fields["Interval"]) + sign * int(fields["IntervalVrtn"]) for sign in (-1, 1))
    how = {ON: "on and on without a gap", ONCE: "once each time a script starts it"}.get(goes) or f"every {first / 1000:g} to {last / 1000:g} s" + (", each time another one" if fields["Random"] else "")
    hours = [n for n in range(24) if int(fields["Hours"]) >> n & 1]
    when = {DAY: "by day", NIGHT: "by night", ALWAYS: "at any time"}.get(int(fields["Times"])) or f"at the hours {', '.join(map(str, hours))}"
    where = f"heard up to {fields['MaxDistance']:g} m from its spot" + (f", and it comes from up to {fields['RandomRangeX']:g} m around it" if fields["RandomPosition"] else "") if fields["Positional"] else "heard everywhere in the area"
    return f"{', '.join(sounds)}; {how}; {when}; {where}; volume {int(fields['Volume'])} of 127"


def line_of(made):
    text = f"{'Made' if made.fresh else 'Changed'} {made.title!r}, sound {made.code}: {made.said}."
    if made.goes == ONCE:
        text += f' In a script: PlaySound("{made.plays[0]}") by whoever makes it, or SoundObjectPlay(GetObjectByTag("{made.code.upper()}")) for the one that was placed.'
    return text + (f" NOT USED: {', '.join(made.unused)}. If that is the point of it, let the user listen: find_sounds, where='online' for free ones." if made.unused else "")
