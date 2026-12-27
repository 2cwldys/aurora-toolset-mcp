"""Music of one's own in the module: a tune from words or a file of the user's, its row of ambientmusic.2da, and which areas play it by day, by night or in a fight. The row is called like the words that the
tune was made from, so one hears later what plays there, and "slower" or "another one" goes on from them"""
import hashlib
import re
from pathlib import Path
from typing import NamedTuple

from nwn import gff

import allowed
import composer
import dayparts
import hakbox
import modelbox
import moods
import musical
import recorded
import recordings
import sheet
import stage
import styles
import tracks
from module_check import load_gff
from shelf import bench

FIELDS = {"day": "MusicDay", "night": "MusicNight", "battle": "MusicBattle"}
SHOWN = {("day", "night"): "by day and by night", ("day",): "by day", ("night",): "by night", ("battle",): "while somebody fights"}
SHORTEST, LONGEST = 10, 300  # seconds of a tune from words. A minute and a half takes some ten seconds to play here
KEPT = 24  # tunes that stay on this computer, so that none is played twice: each has one or two megabytes
GAMES = re.compile(r"(?:back to )?(?:the )?game'?s(?: own)?(?: (?:music|tunes?|songs?))?(?: again)?\s*,?\s*(.*)", re.I)
ANOTHER = re.compile(r"\b(?:(?:an)?other|a different|a new)(?:\s+(?:one|tune|melody|song|version))?\b|\bsomething else\b|\bplay it differently\b", re.I)
NUMBER = r"\b(?:tune|variation|version|number)\s+(\d{1,4})\b"
TUNE = re.compile(rf",?\s*{NUMBER}", re.I)
GOES_ON = re.compile(r",?\s*\b(?:without (?:an? |any )?(?:pauses?|breaks?|gaps?)|endless(?:ly)?|non-?stop|on and on|in a loop|looped|all the time)\b", re.I)
PAUSE = re.compile(r",?\s*\b(?:and |with )*(?:an? )?(?:pause|silence|break) of (\d+) (seconds?|minutes?)\b", re.I)
CHANGE = re.compile(r"(?:(?:and|but|now|then|please|make it|play it|it (?:is|shall be|should be)|a bit|a little|much|even|more|less|the same(?: one)?|again)\s+)*"
                    rf"(?:slower|faster|quicker|livelier|sadder|merrier|happier|gloomier|darker|shorter|longer|calmer|slow|fast|sad|merry|(?:with|without)\s+.+|{recordings.WITHOUT}|{recordings.WITH}|\d+\s*(?:seconds?|minutes?)(?: long)?|{ANOTHER.pattern}|{NUMBER})", re.I)
SAME = re.compile(r"(?:just |exactly )?(?:the |that )?same(?: (?:one|tune|song|music|melody|again))*\b\s*(?:,?\s*(?:but|and|only|just)\b)*", re.I)
BARE = re.compile(r"(?:(?:and|but|a bit|a little|much)\s+)*(?:slow|fast|sad|merry|\d+\s*(?:seconds?|minutes?)(?: long)?)", re.I)  # says something about a tune of its own as well, "slower" doesn't


class Order(NamedTuple):
    """One line of what is wished. file: the user's own. rows: one of the game's, by day, by night, in a fight. pause: seconds before it begins again, None if nobody said it.
    place: where it plays, for words that say no kind of music. before: (words, tune) of the one that it goes on from, as "slower" does"""
    words: str
    tune: int = 1
    when: tuple = ("day", "night")
    file: Path | None = None
    rows: tuple | None = None
    pause: int | None = None
    place: str = ""
    before: tuple = ()


class Track(NamedTuple):
    """What an order becomes"""
    code: str
    title: str
    about: str
    data: bytes
    tune: composer.Tune | None = None  # its notes, for a tune from words


# ---- what is wished -------------------------------------------------------------------------------------------------------
def own_ones(table):
    """{the number of a row: what its music was made from}: those that aren't the game's"""
    first, code, title = len(moods.table("ambientmusic")), table.column("Resource"), table.column("DisplayName")
    return {n: str(row[title]) for n, row in enumerate(table.rows) if n >= first and row[code] and row[title]}


def read(what, playing=None, place=""):
    """-> [Order]. playing: {"day": what the own music there was made from, ..}, for "slower". place: how the area is called, for "the game's own" """
    out, lines = [], filter(None, (one.strip(" \t,;") for one in re.split(r"[\n;]+", recordings.short(what))))
    for when, line in (part for one in lines for part in dayparts.apart(one)):
        pause, line = (0, GOES_ON.sub("", line).strip(" ,")) if GOES_ON.search(line) else (None, line)
        if hit := PAUSE.search(line):
            pause, line = int(hit[1]) * (60 if hit[2].lower().startswith("min") else 1), (line[:hit.start()] + line[hit.end():]).strip(" ,")
        if hit := dayparts.FILE.search(line):
            path = file_in(line, hit)
            out.append(Order(" ".join(re.sub(r"[_\W]+", " ", path.stem).split()) or "music", 1, when or styles.understood(line[:hit.start()] + " " + line[hit.end():]).when, path, None, pause))
            continue
        if hit := GAMES.fullmatch(line):
            rows = next((row[1:] for text in (hit[1], place) for row in moods.MUSIC if text and re.search(rf"\b(?:{row[0]})\b", text, re.I)), None)
            if rows is None:
                raise ValueError(f"Which of the game's? Say what kind of place it is, such as \"the game's own, a tavern\". Nothing was changed.")
            out.append(Order(line, 1, when or styles.understood(hit[1]).when, None, rows, pause))
            continue
        same, had = SAME.match(line), {name: (playing or {}).get(name) for name in when or FIELDS}
        line = line[same.end():].strip(" ,") if same else line
        if same and out and not line:  # "and in a fight the same"
            out.append(out[-1]._replace(when=when, pause=pause))
            continue
        parts = [one for one in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+(?=with|make|slower|faster|sad|merri|longer|shorter)", line) if one]
        first = next((order for order in reversed(out) if not order.file and not order.rows), None)
        if first and (same or not any(had.values()) and not all(BARE.fullmatch(part) for part in parts)):  # "by day a merry dance, by night slower"
            had = dict.fromkeys(when or ("day", "night"), titled(first))
        if any(had.values()) and parts and all(CHANGE.fullmatch(part) for part in parts):  # "slower, with a flute"
            for words in dict.fromkeys(filter(None, had.values())):
                before, tune = numbered(words)
                more = ", ".join(part for part in parts if not ANOTHER.search(part) and not TUNE.fullmatch(f" {part}"))
                tune = int(hit[1]) if (hit := TUNE.search(f" {line}")) else tune + 1 if ANOTHER.search(line) else tune
                out.append(Order(f"{before}, {more}" if more else before, tune, tuple(name for name, said in had.items() if said == words), None, None, pause, "", numbered(words)))
            continue
        words, tune = numbered(re.sub(r"\s+of (?:its|their|my|our) own\b", "", line, flags=re.I))
        if ANOTHER.search(words) and re.match(rf"\s*(?:{ANOTHER.pattern})", words, re.I):  # "another merry dance", where none is known
            words, tune = ANOTHER.sub("", words, count=1).strip(" ,"), tune + 1
        if not words:
            raise ValueError("Say what kind of music it shall be, such as \"a merry tavern dance with a fiddle and a drum\". Nothing was changed.")
        out.append(Order(words[:120], tune, when or styles.understood(words).when, None, None, pause))
    if not out:
        raise ValueError("Say what kind of music it shall be, such as \"a merry tavern dance with a fiddle and a drum\". Nothing was changed.")
    named = {name for order in out for name in order.when}  # "a merry dance, and by night a lute": the dance is for the day then
    rest = lambda names: tuple(name for name in names if name not in named) or names
    out = [order if order.when else order._replace(when=rest(tuple(FIELDS) if order.rows else ("day", "night"))) for order in out]
    apart = lambda order: [order] if order.rows or len(order.when) == 1 else [order._replace(when=when) for when in (tuple(name for name in order.when if name != "battle"), ("battle",) * ("battle" in order.when)) if when]
    return [one for order in out for one in apart(order)]  # what is for fights has a name of its own, see known_as


def file_in(line, hit):
    """The file that is meant. A name alone means the folder workspace, and if that has an "Old Inn.mp3", its name begins where it does there. hit: of dayparts.FILE"""
    name = hit["said"] or hit["path"]
    if hit["name"]:
        words = line[:hit.end()].split(" ")
        name = next((longer for n in range(len(words)) if allowed.file(longer := " ".join(words[n:]))), name)
    return Path(name).expanduser()


def titled(order):
    """What its row is called: what it was made from"""
    return f"{order.words}, tune {order.tune}" if order.tune > 1 else order.words


def numbered(words):
    """"a merry dance, tune 3" -> ("a merry dance", 3)"""
    hit = TUNE.search(words)
    return (" ".join((words[:hit.start()] + words[hit.end():]).split()).strip(" ,"), int(hit[1])) if hit else (" ".join(words.split()), 1)


def heard(pieces, where):
    """shelf.Tool.takes: "with merry lute music of its own" in the words for a new area"""
    if where.get("area") and all(musical.is_own(piece) for piece in pieces):
        return {"what": ", ".join(re.sub(r"^\s*(?:(?:with|and|has|have|it has|give it)\s+)+", "", piece, flags=re.I).strip() for piece in pieces), "area": where["area"]}


# ---- the music itself -----------------------------------------------------------------------------------------------------
def folder():
    (there := bench.data / "music").mkdir(parents=True, exist_ok=True)
    return there


def known_as(order, sound=None):
    """-> (what is understood, the name of its file): the same words in the same kind of place are the same tune, and it is made only once for each sound. sound: what recordings.of says, None for a computed one"""
    battle = order.when == ("battle",)  # the toolset lists music for fights only under such a name
    words = sound.words if sound else recordings.apart(order.words)[0]
    wish = styles.understood(words, "a battle" if battle else order.place)
    band = (sound.mark,) if sound and sound.mark and not wish.machine else ()  # a computed tune is called as it was before there were any
    mark = hashlib.sha1(repr((composer.MADE, words.lower(), order.tune, wish.style.called, *band)).encode()).hexdigest()
    return wish, f"mus_bat_{mark[:8]}" if battle else f"mus_{re.sub(r'[^a-z]', '', wish.style.called.split()[-1])[:6]}_{mark[:5]}"


def names_of(order):
    """All the names that the file of this tune can have in a hak: with the recordings of now, and computed"""
    try:
        return {known_as(order)[1], known_as(order, recordings.of(order.words))[1]}
    except ValueError:  # it was played from a file that isn't here any more
        return {known_as(order)[1]}


def placed(order, place, there):
    """The order in its place, which says something where the words don't. A tune that was made without an area stays the one that was heard, and so does what goes on from it. there: the names of the hak's tunes"""
    (words, tune), late = order.before or (order.words, order.tune), styles.BY_NIGHT if order.when == ("night",) else ""
    heard = ["", *[late] * bool(late), *((place, place + styles.BY_NIGHT) if order.before else ())]
    return order if order.file else order._replace(place=next((one for one in heard if names_of(order._replace(words=words, tune=tune, place=one)) & there), place + late))


def played(order):
    """-> (Track, [what to say])"""
    battle = order.when == ("battle",)
    if order.file:
        path = allowed.opened(order.file)
        if not path.is_file():
            raise ValueError(f"There is no file {path}. Put it into {allowed.WORKSPACE} and give its name, or give its whole path. Nothing was changed.")
        data, seconds, how = tracks.bmu(path.read_bytes())
        mark = hashlib.sha1(data).hexdigest()
        code = f"mus_bat_{mark[:8]}" if battle else f"mus_{re.sub(r'[^a-z0-9]', '', order.words.lower())[:7]}{mark[:5]}"
        return Track(code, order.words[:60], f"your file {order.file.name}, {clock(seconds)}, {how}", data), []
    sound = recordings.of(order.words)
    wish, code = known_as(order, sound)
    font = None if wish.machine else sound.font  # an old game and an old synthesizer have no recordings, they are computed always
    seconds = None if wish.seconds is None else max(SHORTEST, min(LONGEST, wish.seconds))
    told = [f"A tune has {SHORTEST} seconds to {LONGEST // 60} minutes, so this one has {clock(seconds)}."] if seconds != wish.seconds else []
    told += [f"Not used: {', '.join(wish.unused)}."] if wish.unused else []
    told += ["The words say no kind of music, so it is a quiet song of the country. \"a tavern\", \"sad\", \"with a harp\" would say more."] if not wish.known else []
    tune = composer.composed(sound.words, order.tune, seconds, "a battle" if battle else order.place)[0]
    path = folder() / f"{code}.mp3"
    if path.is_file():
        data = path.read_bytes()
        path.touch()
    else:
        rate, lanes = (recorded.RATE, recorded.played(tune, font)) if font else (composer.RATE, composer.played(tune))
        data = tracks.mp3(rate, lanes)
        stage.keep(path, data)
        for old in sorted(folder().glob("*.mp3"), key=lambda one: one.stat().st_mtime)[:-KEPT]:
            old.unlink(missing_ok=True)
    band = [name for name in (wish.style.lead, wish.style.second, wish.style.chords, wish.style.bass, wish.style.pad, wish.style.drums) if name]
    who = ", ".join(dict.fromkeys(composer.CALLED.get(name, name) for name in band))
    told += recorded.told(font, band, sound.said) if font else [sound.said] if sound.said and not wish.machine else []
    return Track(code, titled(order), f"{wish.style.called} in {tune.key}, {clock(tune.seconds)}, {who}", tracks.MARK + data, tune), told


def clock(seconds):
    return f"{int(seconds + 0.5) // 60}:{int(seconds + 0.5) % 60:02}"


# ---- into the module ------------------------------------------------------------------------------------------------------
def planned(what, area, hak):
    """-> ([(an Order, its Track or None)], [area], the table, [what to say])"""
    work, table = bench.jobs() if area else None, bench.table_for(hak, "ambientmusic")
    codes = work.several(area) if area else []
    if area and not codes:
        raise ValueError("The module has no area yet. Nothing was changed.")
    own, playing = own_ones(table), {}
    if codes and (data := bench.own_files().get(f"{codes[0]}.git")):
        has = load_gff(data)[0].get("AreaProperties") or {}
        playing = {name: own.get(int(has.get(field) or 0)) for name, field in FIELDS.items()}
    orders = read(what, playing, work.shown(codes[0]) if codes else "")
    for name in FIELDS if codes else ():
        if len(both := [titled(order) for order in orders if name in order.when]) > 1:
            raise ValueError(f"{both[0]!r} and {both[1]!r} would both play {SHOWN[(name,)]}. Say when each one plays, such as \"by day: {both[0]}\\nby night: {both[1]}\". Nothing was changed.")
    if not codes and any(order.rows for order in orders):
        raise ValueError("For which area? Say it in area. Nothing was changed.")
    said, out, place = [], [], work.shown(codes[0]) if len(codes) == 1 else ""
    there = {str(row[table.column("Resource")] or "").lower() for row in table.rows}
    for order in orders:
        track, told = (None, []) if order.rows else played(placed(order, place, there))
        out.append((order, track))
        said += told
    return out, codes, table, list(dict.fromkeys(said))


def given(what, area="", hak="my_things"):
    """The tool -> what to say"""
    if recordings.lacking() and (text := recordings.coming()):
        return text
    made, codes, table, said = planned(what, area, hak)
    there, files, rows, new = hakbox.all_names(hak), {}, {}, False
    for order, track in made:
        if track:
            known = any(str(row[table.column("Resource")] or "").lower() == track.code for row in table.rows)
            rows[track.code] = modelbox.put_row(table, "Resource", track.code, {"Resource": track.code, "DisplayName": track.title.replace('"', "'")})
            new = new or not known
            if f"{track.code}.bmu" not in there:
                files[f"{track.code}.bmu"] = track.data
    text = bench.brought_in(hak, files | {"ambientmusic.2da": table.data()}) if files or new else ""
    told = [f"{track.title}: {track.about}{f', {len(track.data) / 1e6:.1f} MB' if track.data else ''}. In {hak} as {track.code}" for _, track in made if track]
    if codes:
        work = bench.jobs()
        plan, own, gone, plays = work.plan(), own_ones(table), set(), set()
        for code in codes:
            git, form = load_gff(plan.drv.check.kept[f"{code}.git"])
            has = git["AreaProperties"] = git.get("AreaProperties") or gff.Struct(100)  # an area that is only shown so far has none yet
            for order, track in made:
                for name in order.when:
                    row = rows[track.code] if track else order.rows[("day", "night", "battle").index(name)]
                    if row is not None:
                        gone.add(own.get(int(has.get(FIELDS[name]) or 0)))
                        has[FIELDS[name]] = gff.Int(row)
                if order.pause is not None:
                    has["MusicDelay"] = gff.Int(1000 * order.pause)
            plays |= {own.get(int(has.get(field) or 0)) for field in FIELDS.values()}
            plan.kept(f"{code}.git", git, form)
        work.brought(plan)
        names = ", ".join(work.shown(code) for code in codes)
        told += [f"{names} play{'s' * (len(codes) == 1)} {f'"{track.title}"' if track else 'music of the game'} {when_of(order.when)}." for order, track in made]
        if gone := sorted(gone - plays - {None}):
            told.append(f"No longer played there: {', '.join(map(repr, gone))}. {'It stays' if len(gone) == 1 else 'They stay'} in {hak}, for another area or module may play {'it' if len(gone) == 1 else 'them'}.")
        if bench.trying() is not None and any(track for _, track in made):  # it joins a wish that is only shown so far, and an area makes no sound there
            bench.open_now().pages.append(page(made, codes, what)[::-1])
            told.append(LISTEN)
    else:
        told.append("No area plays it yet: the same call with area, or \"everywhere\", does it.")
    return "\n".join([*told, *said, *([text] if text else [])])


def when_of(when):
    return SHOWN.get(tuple(when)) or " and ".join(SHOWN[(name,)] for name in when)


def page(made, codes, what):
    """-> (its scene, its title): every tune to listen to"""
    on = bench.stage_for()
    names = ", ".join(bench.jobs().shown(code) for code in codes) if codes else ""
    parts = [{"by": f"{names or 'Music'}, {when_of(order.when)}", "text": f"{track.title}: {track.about}", "hear": on.sound(track.data)} | ({"picture": on.flat(sheet.drawn(track.tune))} if track.tune else {}) if track else {"by": f"{names}, {when_of(order.when)}", "text": "Music of the game"}
             for order, track in made]
    title = f"Music{f' of {names}' if names and len(names) < 60 else ''}"
    return on.written("make_music", {"title": title, "said": " ".join(str(what).split()), "read": parts, "state": "preview", "number": bench.next_preview()}), title


LISTEN = "The user can listen to it on the page. \"another one\" gives another tune from the same words, and \"slower\" or \"with a flute\" changes it."


def seen(what, area="", hak="my_things"):
    """shelf.Tool.sees: a page to listen to"""
    made, codes, _, said = planned(what, area, hak)
    return *page(made, codes, what), [LISTEN, *said]


def plays_own(git):
    """Whether an area plays music that isn't the game's. git: its file, read"""
    has, first = git.get("AreaProperties") or {}, len(moods.table("ambientmusic"))
    return any(int(has.get(field) or 0) >= first for field in FIELDS.values())
