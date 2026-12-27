"""The sounds of the game by their names, the files that list those of a creature (.ssf), and what a creature or a placeable of the module sounds like. What is in a sound: wavebox.py. Libraries know more
sounds than the game has: see SOURCES"""
import difflib
import functools
import io
import re
import struct
import zlib
from collections import namedtuple
from pathlib import Path

import allowed  # finds the game before nwn.environ
import gfftree
from nwn import environ, gff

import hakbox
import modelbox
import wavebox
from module_check import load_gff, plain
from shelf import Hook
from terrain import found_file

KINDS = {"battlecry": (1, 2, 3), "taunt": (8,), "attack": (11, 12, 13), "hurt": (14, 15, 16), "near death": (17,), "death": (18,), "select": (33,), "hello": (34,)}
SHORT = {"battlecry": "bat", "taunt": "tnt", "attack": "atk", "hurt": "hit", "near death": "ndt", "death": "ded", "select": "slc", "hello": "hel"}


@functools.lru_cache(1)
def lying():
    """{name: path} of the long sounds and the music, which lie in folders of their own"""
    try:
        root = Path(environ.get_install_directory()) / "data"
        return {path.stem.lower(): path for folder in ("amb", "mus") for path in sorted((root / folder).glob("*")) if path.suffix.lower() in (".wav", ".bmu")}
    except (OSError, ValueError):
        return {}


def of_the_game(path):
    """Whether a file lies in the game's own folder"""
    try:
        return Path(path).resolve().is_relative_to(Path(environ.get_install_directory()).resolve())
    except (OSError, ValueError):
        return False


def data_of(name, haks=()):
    """The file of a sound with this name, from the haks or the game, or None"""
    name = str(name).lower().removesuffix(".wav")
    if name in lying():
        return lying()[name].read_bytes()
    try:
        return found_file(f"{name}.wav", haks)[0] if re.fullmatch(r"[\w.]{1,16}", name) else None
    except ValueError:
        return None


# ---- what somebody means ----------------------------------------------------------
Taken = namedtuple("Taken", "data name said credit")  # data: None if the game has it under this name. credit: who has to be named, or ""
# what libraries add: Source(take(text, seed, large, loop, most) -> a Taken, or None if it doesn't know it; then what nobody knew is called: "no number of ...", "nothing that is made here")
Source = namedtuple("Source", "take first last")
SOURCES = Hook("gamesounds.SOURCES")


def taken(what, seed="", large=1.0, loop=False, haks=(), most=20.0):
    """The sound that is meant: what a library knows by this name, one of the game, or a file"""
    text = str(what).strip()
    for source in SOURCES:
        if one := source.take(text, seed, large, loop, most):
            return one
    name = text.lower().removesuffix(".wav")
    if data_of(name, haks) is not None:
        return Taken(None, name, name, "")
    if path := allowed.file(text):
        return Taken(from_file(path, most, loop), "", path.name, "")
    *first, last = [*(source.first for source in SOURCES), "no sound of the game", "no file", *(source.last for source in SOURCES)]
    raise ValueError(f"{text!r} is {', '.join(first)} and {last}")


def from_file(path, most=20.0, loop=False):
    """A sound of the user as the game wants it, as loud as it is"""
    path = allowed.opened(path)
    data = path.read_bytes()
    try:
        return wavebox.written(wavebox.fitted(wavebox.read(data), most, loop, None))
    except wavebox.NoSound as error:
        if path.suffix.lower() == ".mp3" or data[:8] == wavebox.MARK:  # the game reads these by itself
            return wavebox.MARK + data.removeprefix(wavebox.MARK)
        raise ValueError(f"{path.name}: {error}") from None


def credited(lines):
    """The list of authors for a hak, or nothing"""
    return {hakbox.CREDITS: hakbox.credits(lines)} if lines else {}


# ---- sets of sounds ----------------------------------------------------------
def read_set(data):
    """{number of the entry: (file, text number)}"""
    many, table = struct.unpack_from("<2I", data, 8)
    out = {}
    for n in range(many):
        at, = struct.unpack_from("<I", data, table + 4 * n)
        out[n] = data[at:at + 16].split(b"\0")[0].decode("latin1").lower(), struct.unpack_from("<I", data, at + 16)[0]
    return out


def write_set(entries, many=49):
    many = max(many, *entries, 0) if entries else many
    start = 40 + 4 * many
    out = struct.pack("<8s2I24x", b"SSF V1.0", many, 40) + b"".join(struct.pack("<I", start + 20 * n) for n in range(many))
    for n in range(many):
        name, text = entries.get(n, ("", 0xFFFFFFFF))
        out += name.encode("latin1").ljust(16, b"\0") + struct.pack("<I", text)
    return out


def set_of(name, haks=()):
    """The entries of a sound set, see read_set"""
    try:
        return read_set(found_file(f"{name.lower()}.ssf", haks)[0]) if name else {}
    except ValueError:
        return {}


def sound_set(code, wanted, donor=None, large=1.0, haks=()):
    """wanted {"attack": [14, "growl"], "death": "C:/a.wav"}; donor: the entries of another set for all others -> ({file: bytes}, [what was made])"""
    entries, files, said, credits = dict(donor or {}), {}, [], []
    for kind, given in wanted.items():
        if kind not in KINDS:
            raise ValueError(f"No sound {kind!r}. There are: {', '.join(KINDS)}; and like: another creature for all others")
        given = list(given) if isinstance(given, (list, tuple)) else [given]
        if not given or len(given) > len(KINDS[kind]):
            raise ValueError(f"{kind} takes 1 to {len(KINDS[kind])} sounds")
        names = []
        for n, what in enumerate(given, 1):
            name = f"{code[:16 - len(SHORT[kind]) - 2]}_{SHORT[kind]}{n}"
            one = taken(what, name, large, haks=haks, most=6.0)
            if one.data:
                files[f"{name}.wav"] = one.data
                credits += [f"{name}.wav | {one.credit}"] if one.credit else []
            names.append(one.name or name)
            said.append(f"{kind}: {one.said}")
        for n, entry in enumerate(KINDS[kind]):
            entries[entry] = names[n % len(names)], 0xFFFFFFFF
    files[f"{code}.ssf"] = write_set(entries)
    return files | credited(credits), said


def of_creature(code, title, plain, wanted, size, table, haks=()):
    """Its sound set: a row of soundset.2da and the files -> ({file: bytes}, the row, what to say)"""
    like = wanted.pop("like", None)
    name, label = table.column("RESREF"), table.column("LABEL")
    if like:
        hits = [n for n, row in enumerate(table.rows) if row[name] and str(like).lower() in (str(n), row[name].lower(), (row[label] or "").lower())]
        if not hits:
            near = [row[label] for row in table.rows if row[name] and str(like).lower() in (row[label] or "").lower()] or \
                difflib.get_close_matches(str(like), [row[label] or "" for row in table.rows], 8, 0.5)
            raise ValueError(f"No sound set {like!r}." + (f" Similar: {', '.join(near[:12])}" if near else ""))
        old = hits[0]
    else:
        old = modelbox.field(modelbox.original_blueprint(f"{plain}.utc"), "SoundSetFile")[0]
    given = table.rows[old][name] if old is not None and old < len(table.rows) else None
    if not wanted:
        return {}, old, f"It sounds like {table.rows[old][label]}."
    files, told = sound_set(code, wanted, before := set_of(given, haks), size, haks)
    row = modelbox.put_row(table, "RESREF", code, {"LABEL": title.replace(" ", "_"), "RESREF": code, "STRREF": None, "GENDER": 0, "TYPE": 4})
    files["soundset.2da"] = table.data()
    return files, row, f"Its own sounds, soundset.2da row {row}: {'; '.join(told)}." + (f" All others from {table.rows[old][label]}." if before else "")


def of_thing(code, title, wanted, table, like, haks=()):
    """The row of placeableobjsnds.2da for it -> ({file: bytes}, row, what to say)"""
    wanted = {"like": wanted} if isinstance(wanted, str) else dict(wanted)
    label = table.column("Label")
    kind = wanted.pop("like", None) or like
    hits = [n for n, row in enumerate(table.rows) if str(kind).lower() in (str(n), (row[label] or "").lower())]
    if not hits:
        raise ValueError(f"No sounds {kind!r}. There are: {', '.join(row[label] for row in table.rows if row[label])}")
    if not wanted:
        return {}, hits[0], f"It sounds like {table.rows[hits[0]][label]}."
    columns, files, cells = {"open": "Opened", "close": "Closed", "break": "Destroyed", "use": "Used", "locked": "Locked"}, {}, dict(zip(table.columns, table.rows[hits[0]]))
    credits, said = [], []
    if strange := set(wanted) - set(columns):
        raise ValueError(f"No sound for {', '.join(sorted(strange))}. A placeable has: {', '.join(columns)}, and like")
    for word, what in wanted.items():
        name = f"{code[:14]}_{word[0]}"
        one = taken(what, f"{code} {word}", haks=haks, most=8.0)
        if one.data:
            files[f"{name}.wav"] = one.data
            credits += [f"{name}.wav | {one.credit}"] if one.credit else []
        cells[columns[word]] = one.name or name
        said.append(f"{word}: {one.said}")
    row = modelbox.put_row(table, "Label", code, {**cells, "Label": code})
    files["placeableobjsnds.2da"] = table.data()
    return files | credited(credits), row, f"Its own sounds, placeableobjsnds.2da row {row}: {'; '.join(said)}. The others from {table.rows[hits[0]][label]}."


# ---- what a creature or a placeable of the module sounds like ----------------------------------------------------------
WHEN = {"creature": tuple(KINDS), "placeable": ("open", "close", "break", "use", "locked")}


def wanted_in(text, kind):
    """{"attack": ["14", "growl"], "like": ["wolf"]} of "attack: 14, growl; like: wolf", or of the name of a kind alone. kind: of the blueprint"""
    if kind not in WHEN:
        raise ValueError(f"A {kind} gets no sounds of its own, but creatures and placeables do")
    out = {}
    for piece in filter(None, map(str.strip, re.split(r"[;\n]+", str(text)))):
        when, colon, rest = piece.partition(":")
        when = when.strip().lower()
        if not colon or len(when) < 2:  # C:\sounds\a.wav alone doesn't say when it plays
            when, rest = "like", piece
        when = {"opens": "open", "closes": "close", "breaks": "break", "used": "use", "uses": "use", "dies": "death", "dead": "death", "hit": "hurt", "hits": "hurt", "attacks": "attack", "battle cry": "battlecry", "selected": "select"}.get(when, when)
        if when not in (*WHEN[kind], "like"):
            raise ValueError(f"A {kind} has no sound {when!r}. It has: {', '.join(WHEN[kind])}; and like: another one for all others. Nothing was changed.")
        if some := [one.strip().strip("\"'") for one in rest.split(",") if one.strip()]:
            out[when] = some
    if not out:
        raise ValueError('Sounds: say when and what, such as "attack: 14, growl; death: 15" or "open: 14; close: creak"')
    return out


def short_of(name):
    """A code of at most 10 letters for the names of its files, another one for each name"""
    return name if len(name) <= 10 else name[:7].rstrip("_") + f"{zlib.crc32(name.encode()):08x}"[:3]


def given_to(kind, name, fields, wanted, tables, haks=()):
    """Gives a creature or a placeable of the module other sounds -> ({file: bytes} for the hak, {its field: value}, what to say). tables: gives a table by its name"""
    title, code = plain(fields.get("FirstName") or fields.get("LocName", "")) or name, short_of(name)
    like = (wanted.pop("like", None) or [None])[0]
    if kind == "creature":
        now = int(fields.get("SoundSetFile", 0xFFFF))
        files, row, told = of_creature(code, title, "", {**wanted, "like": like or str(now)} if like or now != 0xFFFF else wanted, 1.0, tables("soundset"), haks)
        return files, {"SoundSetFile": typed(fields, "SoundSetFile", row)}, told
    table = tables("placeables")
    look = int(fields["Appearance"])
    cells = dict(zip(table.columns, table.rows[look]))
    column = next(c for c in table.columns if c.lower() == "soundapptype")
    if strange := [word for word, some in wanted.items() if len(some) > 1]:
        raise ValueError(f"A placeable has one sound for {strange[0]}")
    files, sound, told = of_thing(code, title, {**{word: some[0] for word, some in wanted.items()}, **({"like": like} if like else {})}, tables("placeableobjsnds"), cells[column] or "0", haks)
    label = f"{title} ({code})".replace('"', "'")
    row = modelbox.put_row(table, "Label", label.lower(), {**cells, "Label": label, "StrRef": None, column: sound})
    if int(fields.get("Static", 0)) or not int(fields.get("Useable", 0)) and set(wanted) - {"break"}:
        told += " It is only scenery now: nobody can open or use it, so set Static to false and Usable to true."
    return files | {"placeables.2da": table.data()}, {"Appearance": typed(fields, "Appearance", row)}, told


def typed(fields, key, value):
    """A number as the file of a blueprint holds it there. A plain one can't be written into it"""
    return type(fields[key])(value) if key in fields else gff.Word(value)


def with_fields(data, values):
    """A blueprint with other values, as bytes"""
    (fields, kind), out = load_gff(data), io.BytesIO()
    for key, value in values.items():
        fields[key] = typed(fields, key, value)
    gfftree.write(out, fields, kind)
    return out.getvalue()
