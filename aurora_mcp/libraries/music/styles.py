"""What a tune is like, from words: "a merry tavern dance with a fiddle and a drum", "slow sad harp music for the ruined chapel", "battle music with horns". One more kind of tune is one more row"""
import re
from typing import NamedTuple

MODES = {"major": (0, 2, 4, 5, 7, 9, 11), "mixolydian": (0, 2, 4, 5, 7, 9, 10), "dorian": (0, 2, 3, 5, 7, 9, 10), "minor": (0, 2, 3, 5, 7, 8, 10), "phrygian": (0, 1, 3, 5, 7, 8, 10), "eastern": (0, 1, 4, 5, 7, 8, 10), "lydian": (0, 2, 4, 6, 7, 9, 11)}
SAD = {"major": "minor", "mixolydian": "dorian", "lydian": "minor", "dorian": "minor"}
GLAD = {"minor": "major", "phrygian": "dorian", "dorian": "mixolydian"}


class Style(NamedTuple):
    """mode: its scale. beats: a minute (of 6/8 the two large ones). meter: "4/4", "3/4" or "6/8". lead, second: who has the tune. chords, bass, pad, drums: who goes along, "" for nobody.
    how: the way of the chords, beat: the way of the drums, walk: how lively the tune is, 0 to 2. room: how much it echoes, 0 to 1"""
    called: str
    mode: str
    beats: int
    meter: str
    lead: str
    second: str
    chords: str
    how: str
    bass: str
    pad: str
    drums: str
    beat: str
    walk: int
    room: float


BATTLE = Style("battle music", "minor", 138, "4/4", "horns", "strings", "low strings", "driving", "low strings", "strings", "war", "battle", 1, 0.35)
# These two are sounds of machines, so they are computed always. In front of a kind of music they are its other dress: "a chiptune for the tavern" is the tavern's dance, played by an old game
CHIPTUNE = Style("a chiptune", "major", 138, "4/4", "square wave", "pulse wave", "pulse wave", "arpeggio", "triangle wave", "", "chip drums", "reel", 2, 0.05)
SYNTH = Style("dungeon synth", "minor", 58, "4/4", "synth lead", "soft keys", "soft keys", "broken", "synth bass", "warm pad", "", "", 0, 0.95)
MACHINES = ((r"chip ?tunes?|chip ?music|(?:8|16|eight|sixteen)[ -]?bits?|retro(?: (?:(?:video|computer) )?games?)?|(?:old|classic) (?:video|computer) ?games?|video ?games?|game ?boy|arcade|square waves?|chip ?sounds?", CHIPTUNE),
            (r"dungeon ?synths?|synth(?:esi[sz]er)?s?|synth ?wave|dark ambient|analog(?:ue)? pads?|warm pads?", SYNTH))
COURT = Style("a dance of the court", "dorian", 80, "4/4", "recorder", "strings", "harpsichord", "broken", "bass lute", "", "tabor", "stately", 1, 0.4)
# the first that fits counts, so what is special stands first
STYLES = (
    (r"battles?|fights?|fighting|combat|wars?(?! drums?)|attack\w*|boss|duels?|ambush\w*|skirmish\w*|siege", BATTLE),
    (r"chases?|hunts?|escape|hurry|pursuit", Style("a chase", "dorian", 150, "4/4", "fiddle", "horn", "low strings", "driving", "low strings", "", "tabor", "reel", 2, 0.25)),
    (r"funerals?|mourn\w*|laments?|grief|griev\w*|requiem|weep\w*|tragic|farewell", Style("a lament", "minor", 54, "4/4", "fiddle", "low choir", "harp", "broken", "low strings", "strings", "", "", 0, 0.65)),
    (r"crypts?|tombs?|undead|graves?|graveyards?|cemeter\w*|haunted|ghost\w*|evil|sinister|cursed|necromanc\w*|creepy|spooky|eerie|vampires?|demon\w*|horror|scary|dread\w*|torture", Style("something dark", "phrygian", 50, "4/4", "low choir", "bell", "organ", "sparse", "drone", "strings", "", "", 0, 0.85)),
    (r"temples?|church\w*|holy|chapels?|monaster\w*|abbeys?|sacred|prayers?|cathedrals?|shrines?|monks?|hymns?|divine|angel\w*", Style("a hymn", "dorian", 60, "4/4", "choir", "organ", "organ", "held", "", "low choir", "", "", 0, 0.9)),
    (r"underdark|drow|illithids?|duergar|caves?|caverns?|grotto\w*|mines?|sewers?|dungeons?|prisons?|abyss\w*", Style("music of the deep", "phrygian", 52, "4/4", "ney", "chimes", "harp", "sparse", "drone", "low choir", "", "", 0, 0.9)),
    (r"desert\w*|oas[ei]s|sand\w*|dunes?|arab\w*|bazaars?|sultans?|eastern|orient\w*|nomads?", Style("music of the desert", "eastern", 92, "4/4", "ney", "oud", "oud", "broken", "bass lute", "", "dum", "desert", 1, 0.3)),
    (r"pirates?|sailors?|shant\w*|ships?|sea|harbou?rs?|ports?|docks?|ocean", Style("a shanty", "dorian", 96, "6/8", "squeezebox", "fiddle", "lute", "strummed", "bass lute", "", "dum", "jig", 1, 0.2)),
    (r"(?:court|courtly|royal|noble|stately|palace|castle|ballroom|king|queen) (?:[\w-]+ )?dances?|pavanes?|galliards?", COURT),
    (r"taverns?|inns?|pubs?|taprooms?|drinking|jigs?|drunk\w*|ale|beer|feasts?|feasting|festivals?|fairs?|carnivals?|circus|weddings?|celebrat\w*|dances?|dancing|party|folk", Style("a dance", "mixolydian", 116, "6/8", "fiddle", "recorder", "lute", "strummed", "bass lute", "", "dum", "jig", 2, 0.2)),
    (r"waltz(?:es)?|waltzing|minuets?", Style("a waltz", "major", 132, "3/4", "fiddle", "flute", "lute", "strummed", "bass lute", "", "dum", "waltz", 1, 0.3)),
    (r"reels?|polkas?", Style("a reel", "major", 112, "4/4", "fiddle", "recorder", "lute", "strummed", "bass lute", "", "tabor", "reel", 2, 0.2)),
    (r"march\w*|army|armies|soldiers?|troops|parades?|military|victor\w*|triumph\w*|hero\w*|heroic|knights?|glor\w*|epic|brave|adventur\w*", Style("a march", "major", 104, "4/4", "horns", "strings", "low strings", "strummed", "low strings", "strings", "snare", "march", 1, 0.45)),
    (r"dwar(?:f|ves|ven)|forges?|smith\w*|mountains?|halls? of stone|giants?", Style("a song of the mountains", "dorian", 76, "4/4", "low choir", "horn", "low strings", "strummed", "low strings", "low choir", "war", "slow", 0, 0.7)),
    (r"orcs?|orcish|goblins?|trib\w*|barbarians?|jungles?|ogres?|trolls?|savages?|shamans?|swamps?", Style("drums of the wild", "minor", 104, "4/4", "ney", "low choir", "low strings", "driving", "drone", "", "war", "wild", 0, 0.35)),
    (r"el(?:f|ves|ven)|fair(?:y|ies)|fey|magic\w*|enchant\w*|moon\w*|stars?|starry|mystic\w*|dreams?|dreamy|wizards?|arcane|wonder\w*|ethereal|crystals?", Style("something enchanted", "lydian", 66, "3/4", "flute", "choir", "harp", "broken", "", "choir", "chimes", "sparks", 0, 0.75)),
    (r"castles?|kings?|queens?|courts?|courtly|royal\w*|thrones?|nobles?|palaces?|manors?|mansions?|noble|princess\w*|prince|banquets?|ballrooms?|majestic|stately|knightly|dukes?|duchess|lords?", COURT),
    (r"winter\w*|snow\w*|ic[ey]|frozen|frost\w*|cold|north\w*", Style("a song of winter", "minor", 68, "3/4", "chimes", "flute", "harp", "broken", "", "strings", "", "", 0, 0.7)),
    (r"love|romantic|romance|lovers?|tender|serenades?|ballads?", Style("a love song", "major", 72, "3/4", "fiddle", "flute", "lute", "broken", "bass lute", "strings", "", "", 0, 0.4)),
    (r"myster\w*|secrets?|sneak\w*|stealth\w*|thie(?:f|ves|ving)|tense|tension|suspens\w*|danger\w*|spy|spies|assassins?|intrigue", Style("something secret", "minor", 92, "4/4", "pizzicato", "flute", "pizzicato", "broken", "low strings", "", "ka", "secret", 1, 0.35)),
    (r"markets?|cit(?:y|ies)|towns?|streets?|merchants?|shops?|stores?|busy|traders?", Style("music of the market", "mixolydian", 104, "4/4", "recorder", "dulcimer", "lute", "strummed", "bass lute", "", "jingle", "reel", 1, 0.2)),
    (r"villages?|farms?|meadows?|fields?|countryside|rural|hills?|shepherds?|spring|summer|garden\w*|morning|sunny|forests?|woods?|woodland|druids?|glades?|nature|rivers?|lakes?|travel\w*|roads?|journeys?|wander\w*", Style("a song of the country", "major", 84, "3/4", "flute", "fiddle", "lute", "broken", "bass lute", "", "", "", 1, 0.3)),
    (r"night|evening|lullab\w*|sleep\w*|quiet|peaceful|calm\w*|gentle|rest\w*|home|cozy|cosy|fireplace|hearth|relax\w*|soft", Style("a quiet song", "major", 66, "3/4", "lute", "flute", "harp", "broken", "", "strings", "", "", 0, 0.4)),
    (r"war drums?", BATTLE),  # last: "a dwarven song with war drums" is a song of dwarves
)
PLAIN, QUIET = STYLES[-3][1], STYLES[-2][1]
WALTZ = next(row for _, row in STYLES if row.beat == "waltz")
# when an area plays it. The second pattern is what only says when, and not also what: "battle music" says both
WHEN = {"battle": (r"battle music|fight music|combat music|battle(?= theme)", r"(?:in|during|for) (?:an? |the )?(?:battles?|fights?|combat)|(?:when|while|if|once|as soon as) (?:(?:they|the players?|somebody|someone|anybody) fights?|fighting|(?:there is |it comes to )?(?:an? |the )?(?:fight|battle|combat)(?: (?:starts|begins|breaks out))?)"),
        "night": (r"nightly", r"(?:by|at|in the|during the) nights?(?: ?time)?|for the night(?= *(?:$|[,.;:]| and\b| but\b))|when it is dark|after dark|night ?time"),
        "day": (r"(?!)", r"by day(?: ?time)?|(?:in|during) the day(?: ?time)?|for the day(?= *(?:$|[,.;:]| and\b| but\b))|day ?time|when it is light")}
BY_NIGHT = " by night"  # behind the name of a place
MUSIC = r"music|songs?|tunes?|melod(?:y|ies)|themes?|tracks?|pieces?|ballads?|sounds?|background|ambience|play(?:s|ed|ing)?|plays?|instrumentals?|solos?|score|soundtracks?|compose|composed|something"
# what plays: (words, its name here, what it can do: "tune", "chords", "bass", "drums")
PLAYERS = ((r"bass lutes?|theorbos?", "bass lute", "bass"), (r"lutes?|guitars?|mandolins?|citterns?|bards?|minstrels?", "lute", "tune chords"), (r"harps?|lyres?", "harp", "tune chords"), (r"ouds?|saz", "oud", "tune chords"),
           (r"harpsichords?|spinets?|virginals?|pianos?", "harpsichord", "tune chords"), (r"dulcimers?|zithers?|psalter\w*", "dulcimer", "tune chords"), (r"recorders?|whistles?|pipes(?! organ)|pan ?pipes?", "recorder", "tune"),
           (r"neys?|bone flutes?|shakuhachis?", "ney", "tune"), (r"flutes?|piccolos?", "flute", "tune"), (r"fiddles?|violins?|fiddlers?|viols?", "fiddle", "tune"), (r"cellos?|low strings|double ?bass(?:es)?", "low strings", "bass chords"),
           (r"strings?|orchestras?|violas?", "strings", "tune pad"), (r"horns?|trumpets?|brass|trombones?|fanfares?|bugles?", "horns", "tune"), (r"bag ?pipes?|pipers?", "bagpipe", "tune"), (r"hurdy.?gurd(?:y|ies)", "hurdy-gurdy", "tune"),
           (r"accordions?|squeeze ?box(?:es)?|concertinas?", "squeezebox", "tune chords"), (r"organs?", "organ", "tune chords"), (r"deep choirs?|low choirs?|male choirs?|monks?(?: singing| chant\w*)?|chant\w*|throat sing\w*", "low choir", "tune pad"),
           (r"choirs?|voices?|singing|singers?|vocals?|choral", "choir", "tune pad"), (r"chimes?|music box(?:es)?|glockenspiels?|bells?(?= (?:tune|melody))", "chimes", "tune"), (r"bells?", "bell", "tune"), (r"gongs?", "gong", "tune"),
           (r"war drums?|big drums?|taikos?|timpanis?|deep drums?", "war", "drums"), (r"tambourines?|jingles?", "jingle", "drums"), (r"snares?|snare drums?|military drums?", "snare", "drums"), (r"drums?|drummers?|percussion|bodhrans?|frame drums?|bongos?|darbukas?", "dum", "drums"),
           (r"drones?", "drone", "bass"))
BEATS = {"4/4": "stately", "3/4": "waltz", "6/8": "jig"}  # what a drum does where nobody had one
QUICK, SLOW = r"fast\w*|quick\w*|lively|energetic|upbeat|rapid|swift|wild|hectic|furious", r"slow\w*|solemn|languid|heavy|dragging"
SADLY, GLADLY = r"sad\w*|melanchol\w*|sorrow\w*|lonely|bitter|wistful|gloomy|dark\w*|bleak|minor|somber|sombre", r"merr(?:y|ier)|happ(?:y|ier)|cheerful|joy\w*|jolly|glad|bright|funny|playful|major|light-?hearted|uplifting|hopeful"
END, HERE = r"(?![\w'’-])", r"(?<![\w'’-])"
COUNT = {"one": 1, "a": 1, "two": 2, "three": 3, "four": 4, "five": 5, "half a": 0.5, "one and a half": 1.5}


class Wish(NamedTuple):
    """What the words ask for. alone: only those instruments that were named. when: "day", "night", "battle" of an area. seconds: how long, None if nobody said it. unused: words that say nothing here"""
    style: Style
    seconds: float | None
    when: tuple
    unused: list
    known: bool  # whether the words say what kind of tune it is
    machine: bool = False  # an old game or an old synthesizer plays it: that is computed, also where recordings are


def understood(words, place=""):
    """-> Wish. place: where it plays, such as "Deep Crypt", "Old Inn by night" or "a battle", for words that say no kind of music themselves"""
    text = re.sub(r"(?<=\w)['’]s\b|(?<=s)['’](?!\w)", "", " ".join(str(words).lower().replace("_", " ").split()))
    left, used = list(text), []

    def hit(pattern):
        out = [found for found in re.finditer(rf"{HERE}(?:{pattern}){END}", text)]
        used.extend(found.span() for found in out)
        return out
    machine = next((row for pattern, row in MACHINES if hit(pattern)), None)  # its words come first: the "dungeon" in "dungeon synth" is no place
    text = "".join("," if any(a <= n < b for a, b in used) else letter for n, letter in enumerate(text)) if machine else text
    long = re.search(rf"{HERE}(?:about |around |for )?(\d+(?:\.\d+)?|{'|'.join(sorted(COUNT, key=len, reverse=True))})[ -](minutes?|min|seconds?|secs?)(?: long)?{END}", text)
    seconds = None
    if long:
        used.append(long.span())
        seconds = (COUNT.get(long[1]) or float(long[1])) * (60 if long[2].startswith("min") else 1)
    elif hit("short(?:er)?|brief(?:er)?"):
        seconds = 45.0
    elif hit("long(?:er)?"):
        seconds = 180.0
    when = tuple(name for name, patterns in WHEN.items() if hit("|".join(patterns)))
    rows = [(row, found) for pattern, row in STYLES if (found := hit(pattern))]
    there = next((row for pattern, row in STYLES if re.search(rf"{HERE}(?:{pattern}){END}", place.removesuffix(BY_NIGHT), re.I)), None) if place and not rows else None
    quick, slow, sad, glad = map(bool, map(hit, (QUICK, SLOW, SADLY, GLADLY)))
    if place.endswith(BY_NIGHT) and not (rows or quick or glad) and (there is None or there.walk):  # by night a tavern is no dance hall, and a crypt stays a crypt
        there = QUIET
    style = rows[0][0] if rows else there or PLAIN
    if len(rows) > 1 and any(row is WALTZ for row, _ in rows):  # in a haunted manor a waltz goes like a waltz, and sounds like the manor
        its = next(row for row, _ in rows if row is not WALTZ)
        style = WALTZ._replace(mode=its.mode, lead=its.lead, second=its.second, room=its.room)
    if machine:
        style = dressed(machine, style if rows or there else None)
    if "battle" not in when and rows and rows[0][0] is BATTLE:
        when = ("battle",)
    without = [span.span() for span in re.finditer(rf"{HERE}(?:without|no)\s+(?:an?\s+|any\s+)?[\w -]+?(?=$|[,.;]| with | and with | but )", text)]
    who, never = [], []
    taken = []
    for pattern, name, can in PLAYERS:
        for found in re.finditer(rf"{HERE}(?:{pattern}){END}", text):
            if any(a < found.end() and found.start() < b for a, b in taken) or name in ("bell", "chimes", "horns") and re.search(r"\b(?:the|under|of the)\s+$", text[:found.start()]):
                continue
            taken.append(found.span())
            (never if any(a <= found.start() < b for a, b in without) else who).append((name, can, found.start()))
    used += taken + without
    own = {name for pattern, name, can in PLAYERS if "chords" in can and re.search(rf"{HERE}(?:{pattern})\s+(?:music|songs?|tunes?|melod(?:y|ies)|pieces?|solos?|ballads?){END}", text)}  # "harp music" is a harp alone
    style = named(style, sorted(who, key=lambda one: one[2]), {name for name, *_ in never}, bool(hit(r"only|solo|alone|just|single|lone") or own and len({name for name, *_ in who}) == 1))
    if machine is CHIPTUNE and style.drums:  # it has one kind of drum, whatever it is called
        style = style._replace(drums=CHIPTUNE.drums)
    if sad and not glad:
        style = style._replace(mode=SAD.get(style.mode, style.mode), beats=round(style.beats * 0.86) if style.beats > 80 and not quick else style.beats)
    if glad and not sad:
        style = style._replace(mode=GLAD.get(style.mode, style.mode), beats=round(style.beats * 1.12) if style.beats < 100 and not slow else style.beats)
    if quick or slow:
        style = style._replace(beats=round(style.beats * (1.28 if quick else 0.74)), walk=max(0, min(2, style.walk + (1 if quick else -1))))
    hit(MUSIC)
    for a, b in used:
        left[a:b] = "," * (b - a)
    small = "about with and the for that some this very from into over have has want its own new area areas room rooms place under little old great huge through while where near inside when they their there make made give like kind type style stylish more bit some want would should could please"
    unused = [word for word in re.findall(r"[^\W\d_][\w'’-]{2,}", "".join(left)) if word not in small.split()]
    return Wish(style, seconds, when, unused, bool(machine or rows or there or who or sad or glad or quick or slow), bool(machine))


def dressed(machine, its):
    """The chiptune or the dungeon synth of a kind of music: its scale, its beat and its place, with voices of the machine. its: None if the words name none"""
    if its is None:
        return machine
    if machine is CHIPTUNE:
        return machine._replace(called=f"{its.called} as a chiptune", mode=its.mode, beats=round(its.beats * 1.5) if its.beats < 80 else its.beats, meter=its.meter, drums=machine.drums if its.beat not in ("", "sparks") else "",
                                beat=its.beat, walk=max(1, its.walk), room=min(0.3, its.room / 4))
    calm = {"major": "minor", "lydian": "minor", "mixolydian": "dorian"}
    return machine._replace(called=f"{its.called} as dungeon synth", mode=calm.get(its.mode, its.mode), beats=max(46, min(72, its.beats * 5 // 8)), meter=its.meter, bass="drone" if its.bass == "drone" else machine.bass,
                            **({"drums": "war", "beat": "slow"} if its.drums in ("war", "snare") else {}))


def named(style, who, never, alone):
    """The style with those who were named: "with a flute and a drum" has these two, and who carries the chords goes on if nobody of them can"""
    if never:
        style = style._replace(**{part: "" for part in ("lead", "second", "chords", "bass", "pad", "drums") if getattr(style, part) in never or part == "drums" and never & {"dum", "war", "snare", "jingle"}})
    if not who:
        return style if style.lead else style._replace(lead=style.second or style.chords or "lute")
    tunes = [name for name, can, _ in who if "tune" in can]
    chords = [name for name, can, _ in who if "chords" in can]
    drums, bass, pad = ([name for name, can, _ in who if part in can.split()] for part in ("drums", "bass", "pad"))
    if drums == ["dum"] and style.drums not in ("", "chimes"):  # "with drums": those that belong to it, a march has a snare
        drums = [style.drums]
    only = alone and not drums
    lead = next((name for name in tunes if name not in chords), tunes[0] if tunes else style.lead)
    second = next((name for name in tunes if name != lead), "")
    keep = next((name for name in chords if name != lead or alone), "")
    return style._replace(lead=lead, second="" if only else second, chords=keep or ("" if only else style.chords), how=style.how if style.how != "driving" or keep in ("", "low strings") else "broken", bass=bass[0] if bass else "" if only else style.bass,
                          pad="" if only else next((name for name in pad if name not in (lead, second)), "") or (style.pad if style.pad not in (lead, second) else ""), drums=drums[0] if drums else "" if only else style.drums,
                          beat=style.beat or BEATS[style.meter] if drums else style.beat)
