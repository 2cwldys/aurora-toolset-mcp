"""The store: what other modules, haks, .erf, .2da and .tlk hold, found by words and followed from a door to its script and to the variable that it sets. Only an index is kept,
in workspace/store, and where the file is; the file itself is only read. Scripts in there are read, never run. Engine."""
import contextlib
import io
import re
import shutil
import sqlite3
import time
from pathlib import Path
from typing import NamedTuple

import find_game  # noqa: F401  before nwn.environ
from nwn import environ, erf, gff, tlk

import allowed
import content
import filenames
import footprint
import guests
import hakbox
import palette
import parcel
import takeover
import terrain
from filenames import code_of, ties_of
from hakbox import Table
from module_check import LISTS, load_gff, read_module, variables_of
from palette import spoken
from shelf import Hook

ABOUT = Hook("store.ABOUT")  # of libraries that know what a piece is about: about(file, kind, its fields, table or text) -> words by which it is found, such as "a shop", or ""
KINDS = (".mod", ".nwm", ".hak", ".erf", ".tlk", ".2da")
BLUEPRINTS = {"utc": "creature", "uti": "item", "utp": "placeable", "utd": "door", "uts": "sound", "ute": "encounter", "utm": "store", "utt": "trigger", "utw": "waypoint", "dlg": "conversation", "jrl": "journal"}
FILES_OF = {"mdl": "model", "tga": "picture", "dds": "picture", "plt": "picture", "wav": "sound", "bmu": "music", "set": "tileset"} | dict.fromkeys(("itp", "gic", "fac", "ndb", "gui", "git", "ifo"), "")  # only their names, or nothing
NAME = re.compile(r"[\w~$ .()+'&#!-]{1,40}\.\w{2,3}")  # others could lead out of a folder
MOST, LONG, FILES = 2_000_000_000, 90, 300  # bytes of one file, seconds of one call, files of one folder
SMALL = frozenset("a an and are as at be by can could did do does for from give gives has have how i in into is it its me my of on one or our show somebody someone that the their them there they this to was we were what when where which "
                  "need needs who whose why will with you your module modules find look".split())
FACTS = {"Locked": "locked", "OpenLockDC": "lock DC", "TrapFlag": "trapped", "TrapDetectDC": "trap found with", "DisarmDC": "trap disarmed with", "HasInventory": "holds things", "Plot": "can't be destroyed",
         "ChallengeRating": "challenge", "Cost": "costs", "MaxCreatures": "at most"}
YES = ("locked", "trapped", "holds things", "can't be destroyed")


# ---- where it lies -----------------------------------------------------------------------------------------------------
def folder():
    return allowed.WORKSPACE / "store"


@contextlib.contextmanager
def opened(write=False):
    """The index, or None if there is none and nothing is to be written"""
    path = folder() / "store.db"
    if not write and not path.exists():
        yield None
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=20)
    try:
        db.executescript("""create table if not exists source(id integer primary key, name text collate nocase unique, path text, size int, time real, about text, copy int, pieces int);
            create table if not exists piece(id integer primary key, source int, file text, at text, kind text, name text collate nocase, tag text collate nocase, title text collate nocase, place text, about text);
            create table if not exists rights(path text primary key, about text, said text, at text);
            create table if not exists tie(piece int, line int, how text, kind text, name text collate nocase, value text);
            create index if not exists of_source on piece(source); create index if not exists by_name on piece(name); create index if not exists by_tag on piece(tag); create index if not exists by_title on piece(title);
            create index if not exists of_piece on tie(piece); create index if not exists by_tie on tie(name);
            create virtual table if not exists words using fts5(title, text, content='', contentless_delete=1, tokenize='porter unicode61');""")
        with db:
            yield db
    finally:
        db.close()


def places():
    """Where a name alone is looked for: the user's folders, then the game's, which are only read"""
    out = [content.destination(f"x{kind}") for kind in (".hak", ".erf", ".tlk")]
    with contextlib.suppress(ValueError, OSError):
        out.insert(0, environ.resolve_alias(environ.Alias.MODULES))
        out += [environ.get_install_directory() / "data" / one for one in ("nwm", "mod", "hk")]
    return [Path(one) for one in [allowed.WORKSPACE, *out] if one]


def meant(what):
    """The files that somebody names: a file, a folder, or a name alone, such as "Chapter1" """
    what = what.strip().strip("\"'")
    if not what:
        raise ValueError("Which one? Give a module's name, or a file or folder. Nothing was put in.")
    if allowed.FULL.fullmatch(what) or allowed.place(what).exists():
        path = allowed.opened(what)
        if path.is_dir():
            some = sorted(p for p in path.rglob("*") if p.suffix.lower() in KINDS and p.is_file() and folder() not in p.parents)
            if not some:
                raise ValueError(f"There is no {', '.join(KINDS)} in {path}. Nothing was put in.")
            return some
        if not path.is_file():
            raise ValueError(f"There is no {path}. Nothing was put in.")
        if path.suffix.lower() not in KINDS:
            raise ValueError(f"The store reads {', '.join(KINDS)}, not {path.name}. An archive has to be unpacked first. Nothing was put in.")
        return [path]
    there = [p for one in places() if one.is_dir() for p in sorted(one.iterdir()) if p.suffix.lower() in KINDS]
    for same in (lambda p: p.name.lower() == what.lower(), lambda p: p.stem.lower() == what.lower()):
        if hits := [p for p in there if same(p)]:
            return hits[:1]
    near = [p.name for p in there if any(word in p.stem.lower() for word in what.lower().split())][:8]
    raise ValueError(f"No module, hak, .erf, .tlk or .2da is called {what!r}." + (f" There is: {', '.join(near)}." if near else "") + " Nothing was put in.")


# ---- reading -----------------------------------------------------------------------------------------------------------
class Holder:
    """The files in one of them. Each is read when it is asked for, so a hak of a gigabyte is no matter"""
    def __init__(self, path):
        self.path, self.single, self.about, self.bad = path, path.suffix.lower() in (".tlk", ".2da"), "", 0
        self.elsewhere = {}
        if self.single:
            self.names = [path.name.lower()]
            return
        self.handle = path.open("rb")
        try:
            self.archive, size = erf.Reader(self.handle), path.stat().st_size
            self.about = " ".join(" ".join(self.archive.localized_strings.values()).split())[:200]
            entries = self.archive.filemap
            self.names = [n for n, one in entries.items() if NAME.fullmatch(n) and ".." not in n and one.offset + one.disk_size <= size]
            self.bad = len(entries) - len(self.names)
            self.elsewhere = self.in_haks()
            self.names += self.elsewhere
        except Exception as err:  # whatever a broken file brings about
            self.handle.close()
            raise ValueError(f"{path.name} is broken, or something else than its name says ({err})") from None

    def in_haks(self):
        """{file: bytes} of the areas whose tiles lie in a hak of the module and not in itself, as in the modules that the game's makers sold"""
        lost, out = {f"{n[:-4]}.are" for n in self.names if n.endswith(".git")} - set(self.names), {}
        if not lost or "module.ifo" not in self.names:
            return out
        for hak in self.haks():
            with contextlib.suppress(ValueError, OSError), hakbox.hak_path(hak).open("rb") as handle:
                archive = erf.Reader(handle)
                out |= {name: archive[name] for name in lost & set(archive.filenames) if name not in out}
        return out

    def haks(self):
        """The names of the haks that the module needs"""
        info = load_gff(self["module.ifo"])[0] if "module.ifo" in self.names else {}
        return [str(one.get("Mod_Hak")) for one in info.get("Mod_HakList") or ()] or [one for one in str(info.get("Mod_Hak", "")).split(";") if one]

    def __getitem__(self, name):
        return self.path.read_bytes() if self.single else self.elsewhere[name] if name in self.elsewhere else self.archive[name]

    def close(self):
        if not self.single:
            self.handle.close()


def told(fields, texts, ties):
    """Goes through an object, a conversation or an area: collects its texts, and [(line, how, kind, name, value)] of the names in it"""
    for key, value in fields.items():
        if isinstance(value, gff.CExoLocString):
            texts.append(spoken(value))
        elif isinstance(value, gff.ResRef):
            name = str(value)
            if not name:
                continue
            if kind := filenames.role(key):
                how = {"Conversation": "talks with", "Active": "asks", "Script": "runs", "TemplateResRef": "is made from"}.get(key) or ("has" if kind == "blueprint" else key.removeprefix("Mod_").removeprefix("Script"))
                ties.append((0, how, kind, name, ""))
        elif isinstance(value, dict):
            told(value, texts, ties)
        elif isinstance(value, list):
            for one in value:
                if key == "VarTable":
                    ties.append((0, "begins with", "variable", str(one.get("Name")), str(one.get("Value"))[:60]))
                elif isinstance(one, dict):
                    told(one, texts, ties)
        elif key in ("LinkedTo", "KeyName") and str(value):
            ties.append((0, "leads to" if key == "LinkedTo" else "needs the key", "tag", str(value), ""))
        elif key in ("Comment", "Comments", "Quest") and str(value):
            texts.append(str(value)[:400])


def facts(fields):
    out = []
    for key, word in FACTS.items():
        value = fields.get(key)
        if not isinstance(value, (int, float)) or not value or key == "OpenLockDC" and not fields.get("Locked") or key in ("TrapDetectDC", "DisarmDC") and not fields.get("TrapFlag"):
            continue
        out.append(word if word in YES else f"{word} {value:g}")
    return ", ".join(out)


def title_of(fields):
    return " ".join(filter(None, (spoken(fields[key]) for key in ("Name", "LocalizedName", "LocName", "FirstName", "LastName", "Mod_Name") if key in fields)))[:120]


def split(text):
    """SecretDoor and secret_door are found as "secret door", too"""
    return text + " " + " ".join(re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Za-z])(?=\d)|_", " ", word) for word in set(re.findall(r"\b\w*(?:[a-z][A-Z]|[A-Za-z]\d)\w*\b", text)))


class Piece:
    """One thing that can be found: a script, somebody who stands in an area, a table"""
    def __init__(self, file, kind, name, *, at="", tag="", title="", place="", about="", text="", ties=(), raw=None):
        self.file, self.kind, self.name, self.at, self.tag, self.title, self.place, self.text, self.ties = file, kind, name, at, tag, title, place, text, list(ties)
        more = []
        for call in ABOUT:
            with contextlib.suppress(Exception):  # a library with a fault costs its own words, not the store
                more.append(call(file, kind, raw))
        self.about = "; ".join(filter(None, [about, *more]))


def pieces(held, wrong):
    """All pieces of one file. wrong: a list for those that can't be read"""
    names, known = set(held.names), filenames.constants(code_of(held[name]) for name in held.names if name.endswith(".nss"))
    for name in held.names:
        try:
            yield from read_one(held, name, names, known)
        except Exception as err:  # a file may be broken in any way, and the others go on
            wrong.append(f"{name} ({str(err)[:60]})")


def read_one(held, name, names, known):
    stem, _, kind = name.rpartition(".")
    if kind == "nss":
        code = code_of(held[name])
        yield Piece(name, "script", stem, text=split(code), ties=ties_of(code, known), about=f"{code.rstrip().count(chr(10)) + 1} lines", raw=code)
    elif kind == "ncs":
        if f"{stem}.nss" not in names:
            yield Piece(name, "script", stem, about="only compiled, without its text", raw="")
    elif kind == "are" or kind == "git" and f"{stem}.are" not in names:  # some modules keep what an area is in a hak, and only what stands in it here
        fields, texts, ties = load_gff(held[name])[0] if kind == "are" else {}, [], []
        told({k: v for k, v in fields.items() if k != "Tile_List"}, texts, ties)
        area, many, inside = title_of(fields) or stem, {}, []
        lists = load_gff(held[f"{stem}.git"])[0] if f"{stem}.git" in names else {}
        for list_, what in LISTS.items():
            for n, one in enumerate(lists.get(list_) or ()):
                many[what] = many.get(what, 0) + 1
                piece = thing(f"{stem}.git", what, one, f"{list_}/{n}", area)
                inside.append(piece.title or piece.tag)
                yield piece
        yield Piece(name, "area", stem, tag=str(fields.get("Tag") or ""), title=title_of(fields), text=split(" ".join(texts + inside)), ties=ties, raw=fields,
                    about=", ".join([f"{fields.get('Width')}x{fields.get('Height')} tiles of {fields.get('Tileset')}" if fields else "without its tiles", *(f"{n} {what}{'s' * (n > 1)}" for what, n in many.items())]))
    elif kind in BLUEPRINTS:
        yield thing(name, BLUEPRINTS[kind], load_gff(held[name])[0], "", "")
    elif name == "module.ifo":
        fields, texts, ties = load_gff(held[name])[0], [], []
        told(fields, texts, ties)
        haks = held.haks()
        yield Piece(name, "module", held.path.stem, tag=str(fields.get("Mod_Tag") or ""), title=title_of(fields), text=split(" ".join(texts)), ties=ties, raw=fields, about=f"needs the haks {', '.join(haks)}" if haks else "no haks")
    elif kind == "2da":
        table = Table(held[name])
        yield Piece(name, "table", stem, text=split(code_of(held[name])), about=f"{len(table.rows)} rows: {', '.join(table.columns[:8])}{' ...' if len(table.columns) > 8 else ''}", raw=table)
    elif kind == "tlk":
        said = texts_in(held[name])
        for n in range(0, len(said), 100):
            if some := " ".join(filter(None, said[n:n + 100])):
                yield Piece(name, "texts", stem, at=str(n), about=f"numbers {n} to {min(len(said), n + 100) - 1}", text=some, raw=some)
    elif what := FILES_OF.get(kind, "file"):
        yield Piece(name, what, stem)


def texts_in(data):
    return [str(one) for one in tlk.read(io.BytesIO(data))[0]]


def thing(file, kind, fields, at, area):
    texts, ties = [], []
    told(fields, texts, ties)
    x, y = (fields.get(k) for k in (("XPosition", "YPosition") if "XPosition" in fields else ("X", "Y")))
    tag = str(fields.get("Tag") or "")
    return Piece(file, kind, str(fields.get("TemplateResRef") or "") if at else file.rpartition(".")[0], at=at, tag=tag, title=title_of(fields), place=f"{area} at {x:.0f}, {y:.0f}" if area and None not in (x, y) else area,
                 text=split(" ".join([*texts, *(f"{how} {name}" for _, how, _, name, _ in ties)])), ties=ties, about=facts(fields), raw=fields)


# ---- putting in, and clearing --------------------------------------------------------------------------------------------
def weight(size):
    return f"{size / 1e6:.1f} MB" if size >= 1e5 else f"{max(1, round(size / 1e3)) if size else 0} KB"


def add(what, keep=False):
    """Reads what is named into the index -> what to say. keep: a copy of the file, too, for one that will go away"""
    files, began, said = meant(what), time.time(), []
    if len(files) > FILES:
        raise ValueError(f"{what} holds {len(files)} files, and {FILES} are the most at a time. Name one of its folders. Nothing was put in.")
    with opened(write=True) as db:
        for number, path in enumerate(files):
            if time.time() - began > LONG:
                said.append(f"NOT yet, for it takes long: {len(files) - number} more. Call it again for them.")
                break
            said.append(put(db, path, keep, len(files) == 1))
            db.commit()
    return "\n".join(said)


def put(db, path, keep, alone=True):
    about = path.stat()
    old = db.execute("select id, name, size, time, copy from source where path = ?", (str(path),)).fetchone()
    if old and (old[2], old[3]) == (about.st_size, about.st_mtime) and not (keep and not old[4]):
        return f"{old[1]} is in the store already, and the file is the same."
    if about.st_size > MOST:
        return f"NOT put in: {path.name} has {weight(about.st_size)}, and {weight(MOST)} is the most."
    began, wrong = time.time(), []
    try:
        held = Holder(path)
    except ValueError as err:
        return f"NOT put in: {err}."
    try:
        if old:
            forget(db, old[0])
            keep = keep or old[4]
        taken = {name.lower() for name, in db.execute("select name from source")}
        name = old[1] if old else next(one for one in (path.stem, path.name, *(f"{path.stem} {n}" for n in range(2, 9999))) if one.lower() not in taken)  # a hak is often called as its module
        source = db.execute("insert into source(name, path, size, time, about, copy, pieces) values(?, ?, ?, ?, ?, 0, 0)", (name, str(path), about.st_size, about.st_mtime, held.about)).lastrowid
        first, many, rows, ties, words = (db.execute("select max(id) from piece").fetchone()[0] or 0) + 1, {}, [], [], []
        for n, one in enumerate(pieces(held, wrong), first):
            many[one.kind] = many.get(one.kind, 0) + 1
            rows.append((n, source, one.file, one.at, one.kind, one.name, one.tag, one.title, one.place, one.about))
            ties += [(n, *tie) for tie in one.ties]
            words.append((n, split(" ".join([one.kind, one.name, one.tag, one.title])), f"{one.text} {one.about}"))
        db.executemany("insert into piece values(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
        db.executemany("insert into tie values(?, ?, ?, ?, ?, ?)", ties)
        db.executemany("insert into words(rowid, title, text) values(?, ?, ?)", words)
        if keep:
            (folder() / "copies").mkdir(exist_ok=True)
            shutil.copy2(path, folder() / "copies" / f"{source}{path.suffix.lower()}")
        db.execute("update source set pieces = ?, copy = ? where id = ?", (len(rows), bool(keep), source))
    finally:
        held.close()
    count = ", ".join(f"{n} {kind}{'' if n == 1 or kind == 'texts' else 's'}" for kind, n in sorted(many.items(), key=lambda one: -one[1])[:7 if alone else 3])
    return (f"{'Read again' if old else 'In the store'}: {name}, {weight(about.st_size)}{f', in {took:.0f} s' if (took := time.time() - began) >= 1 else ''}: {count or 'nothing that can be found'}." + (f" It says of itself: {held.about}" if held.about and alone else "")
            + (" A copy is kept." if keep else "") + (f" {held.bad} files with names or sizes that can't be were left out." if held.bad else "")
            + (f" Could not be read: {'; '.join(wrong[:4])}{f' and {len(wrong) - 4} more' if len(wrong) > 4 else ''}." if wrong else ""))


def forget(db, source):
    ids = "select id from piece where source = ?"
    db.execute(f"delete from words where rowid in ({ids})", (source,))
    db.execute(f"delete from tie where piece in ({ids})", (source,))
    db.execute("delete from piece where source = ?", (source,))
    db.execute("delete from source where id = ?", (source,))
    for copy in (folder() / "copies").glob(f"{source}.*"):
        copy.unlink()


def of_ours(path):
    """Whether it is what was given into the store, and lies nowhere else"""
    return Path(path).parent == folder() / "own"


def room():
    return sum(p.stat().st_size for p in folder().rglob("*") if p.is_file()) if folder().is_dir() else 0


def listed():
    with opened() as db:
        rows = db.execute("select name, path, size, pieces, copy from source order by name").fetchall() if db else []
    if not rows:
        return "The store is empty. store(\"add\", \"Chapter1\") puts a module, hak, .erf, .tlk or .2da in, by its name, file or folder."
    return (f"In the store, {weight(room())}: " + "; ".join(f"{name} ({Path(path).suffix.lower()}, {weight(size)}, {n} pieces{', with a copy' if copy else ''})" for name, path, size, n, copy in rows[:40])
            + (f" and {len(rows) - 40} more" if len(rows) > 40 else "") + ".")


def clear(what):
    """Takes one out, or "everything". Only the store's own index and copies go"""
    before = room()
    with opened() as db:
        rows = db.execute("select id, name, path from source").fetchall() if db else []
        if not rows:
            return "The store is empty already."
        everything = re.fullmatch(r"\s*(everything|all|(the )?(whole )?store)\s*", what, re.I)
        some = [row for row in rows if everything or row[1].lower() == what.strip().lower()]
        if not some:
            raise ValueError(f"{what!r} isn't in the store. There: {', '.join(row[1] for row in rows[:20])}. \"everything\" clears it all. Nothing was cleared.")
        for source, _, path in some if not everything else ():
            forget(db, source)
            db.execute("delete from rights where path = ?", (path,))
    if everything:
        for path in [*folder().glob("store.db*"), *(folder() / "copies").glob("*"), *(folder() / "own").glob("*.erf")]:
            path.unlink()
    else:
        for *_, path in some:
            if of_ours(path):
                Path(path).unlink(missing_ok=True)
        with contextlib.closing(sqlite3.connect(folder() / "store.db")) as db:
            db.execute("vacuum")
    return f"Cleared: {', '.join(row[1] for row in some[:20])}{' ...' if len(some) > 20 else ''}. That frees {weight(max(0, before - room()))}. The files themselves were not touched{', and what was only given into the store is gone' if any(of_ours(row[2]) for row in some) else ''}."


# ---- looking -----------------------------------------------------------------------------------------------------------
COLUMNS = "p.id, p.source, p.file, p.at, p.kind, p.name, p.tag, p.title, p.place, p.about, s.name"
WORDY = ("script", "table", "texts", "conversation", "journal")  # worth a line of theirs
FROM = "piece p join source s on s.id = p.source"


def words_in(text):
    return list(dict.fromkeys(w for w in re.findall(r"\w+", re.sub(r"(?<=[a-z])(?=[A-Z])|_", " ", text).lower()) if w not in SMALL and len(w) > 1))


def data_of(db, source, file):
    """-> (bytes or None, what is wrong with the file)"""
    path, copy, when = db.execute("select path, copy, time from source where id = ?", (source,)).fetchone()
    there, note = Path(path), ""
    if not there.is_file():
        there = next(iter((folder() / "copies").glob(f"{source}.*")), None) if copy else None
        if there is None:
            return None, f"{path} is gone. Only what the index holds is left."
    elif not allowed.may(there):
        return None, f"{path} is outside of what the agent may open now."
    elif there.stat().st_mtime != when:
        note = f"{there.name} was changed since it was put in: store(\"add\", ...) reads it anew."
    try:
        held = Holder(there)
        try:
            return held[file], note
        finally:
            held.close()
    except (ValueError, KeyError, OSError):
        return None, note or f"{there.name} can't be read any more."


def readable(row, data):
    if row[4] == "texts":
        first = int(row[3])
        return "\n".join(f"{first + n} {one}" for n, one in enumerate(texts_in(data)[first:first + 100]))
    if row[4] in ("conversation", "journal"):
        texts = []
        told(load_gff(data)[0], texts, [])
        return "\n".join(filter(None, texts))
    return code_of(data) if not row[2].endswith(".ncs") else ""


def lines_with(text, words, most=2):
    """The lines in which most of the words stand -> [(number, line)]"""
    stems, hits = [w[:max(4, len(w) - 3)] for w in words], []
    for number, line in enumerate(text.split("\n"), 1):
        if n := sum(stem in line.lower() for stem in stems):
            hits.append((-n, line.lstrip().startswith("//"), number, line))
    return [(number, " ".join(line.split())[:160]) for *_, number, line in sorted(sorted(hits)[:most], key=lambda hit: hit[2])]


def called(row):
    return row[7] or row[5] or row[6]


def head(row, short=False):
    n, _, _, _, kind, name, tag, title, place, _, source = row
    also = [one for one in dict.fromkeys((name, tag)) if one and one.lower() != called(row).lower()]
    return f"[{n}] {kind} {called(row)}" + (f" ({', '.join(also)})" if also else "") + (f", {place}" if place else "") + ("" if short else f", {source}")


def some_of(said, most=4):
    said = list(dict.fromkeys(said))
    return "; ".join(said[:most]) + (f"; {len(said) - most} more" if len(said) > most else "")


def look(what, where="", most=6):
    """What is found by these words, or one piece by its number or its name, with all that hangs on it"""
    with opened() as db:
        sources = {name.lower(): n for n, name in db.execute("select id, name from source")} if db else {}
        if not sources or not what.strip():
            return listed()
        if ">" in what:
            where, what = (part.strip() for part in what.split(">", 1))
        if where and where.lower() not in sources:
            raise ValueError(f"{where!r} isn't in the store. There: {', '.join(sources)}. store(\"add\", {where!r}) puts it in.")
        if m := re.fullmatch(r"\s*\[?(\d+)\]?(?::(\d+))?\s*", what):
            row = db.execute(f"select {COLUMNS} from {FROM} where p.id = ?", (int(m[1]),)).fetchone()
            if not row:
                raise ValueError(f"The store has no piece {m[1]}: the numbers change when something is put in again. Look by words.")
            return shown(db, row, int(m[2] or 1))
        only = f"and p.source = {sources[where.lower()]}" if where else ""
        name, _, line = what.strip().partition(":")
        name = re.sub(r"\.(nss|2da|are|ut\w|dlg)$", "", name.strip(), flags=re.I)
        same = db.execute(f"select {COLUMNS} from {FROM} where (p.name = ?1 or p.tag = ?1 or p.title = ?1) {only} order by p.at != '', p.id limit 40", (name,)).fetchall()
        if len(same) == 1 or same and re.fullmatch(r"\w*[_\d]\w*", name):  # the name of a file, not a word
            return shown(db, same[0], int(line) if line.strip().isdigit() else 1, same[1:])
        return found(db, what, only, most)


def found(db, what, only, most):
    began, words = time.time(), words_in(what)
    if not words:
        raise ValueError("Look for a word of it: what it does, what it is called, or a name in a script.")
    ask = f"select {COLUMNS} from words join piece p on p.id = words.rowid join source s on s.id = p.source where words match ? {only} order by bm25(words, 6, 1) limit 150"
    whole, rows = True, db.execute(ask, (" ".join(f'"{w}"*' for w in words),)).fetchall()
    if not rows and len(words) > 1:
        whole, rows = False, db.execute(ask, (" OR ".join(f'"{w}"*' for w in words),)).fetchall()
    if not rows:
        return f"The store has nothing about {' '.join(words)}. {listed()}"
    asked = {w.rstrip("s") for w in words}
    rows.sort(key=lambda row: row[4] not in asked)  # who asks for a door gets doors before those that talk of one
    same = {}  # forty guards of one kind are one answer
    for row in rows:
        same.setdefault((row[1], row[4], row[5] or row[6], row[7]), []).append(row)
    out = [f"{len(same)}{' or more' if len(rows) == 150 else ''} hit{'s' * (len(same) != 1)}{'' if whole else ', none with all of the words'}, in {(time.time() - began) * 1000:.0f} ms. store(\"look\", \"NUMBER\") opens one:"]
    for some in list(same.values())[:most]:
        row = some[0]
        out.append(head(row) + (f", {len(some)} of them" if len(some) > 1 else "") + (f": {row[9]}" if row[9] else ""))
        if row[4] in WORDY and (data := data_of(db, row[1], row[2])[0]):
            out += [f"    {n}: {line}" for n, line in lines_with(readable(row, data), words)]
    if len(same) > most:
        out.append(f"{len(same) - most} more: use closer words, or \"NAME > words\" for one of the files.")
    return "\n".join(out)


def pieces_named(db, source, kind, name):
    """The pieces of the same file that a name means"""
    limit = {"script": "p.name = ? and p.kind = 'script'", "conversation": "p.name = ? and p.kind = 'conversation'", "blueprint": "p.name = ? and p.at = ''", "tag": "p.tag = ?"}.get(kind)
    return db.execute(f"select {COLUMNS} from {FROM} where p.source = ? and {limit} order by p.at != '' limit 6", (source, name)).fetchall() if limit else []


def users(db, source, kind, name, but=0):
    """Who speaks of a name -> [(the row of the piece, line, how, value)]"""
    rows = db.execute(f"select {COLUMNS}, t.line, t.how, t.value from {FROM} join tie t on t.piece = p.id where p.source = ? and t.kind = ? and t.name = ? and p.id != ? order by p.kind != 'script', p.id limit 60", (source, kind, name, but))
    return [(row[:11], *row[11:]) for row in rows]


def deeds(db, piece):
    """What a script does -> ([in words], [the variables in it])"""
    rows = [row for row in db.execute("select line, how, kind, name, value from tie where piece = ? order by line", (piece,)) if row[1] != "includes"]
    return [f"{how} {name}{f' = {value}' if value else ''} (line {line})" for line, how, kind, name, value in rows if (how, kind) != ("writes", "variable")], list(dict.fromkeys(name for _, _, kind, name, _ in rows if kind == "variable"))


def thread(db, source, variables, but):
    """Where each variable is set and read elsewhere"""
    out = []
    for name in list(dict.fromkeys(variables))[:5]:
        if others := users(db, source, "variable", name, but):
            out.append(f"  {name}: " + some_of([f"[{row[0]}] {row[4]} {called(row)} {how} it{f', {value}' if value else ''}{f', line {line}' if line else ''}" for row, line, how, value in others]))
    return out


def shown(db, row, line=1, others=()):
    """One piece, and the thread that hangs on it"""
    n, source, file, kind, name, about = row[0], row[1], row[2], row[4], row[5], row[9]
    data, note = data_of(db, source, file)
    out = [head(row) + (f": {about}" if about else "")]
    ties = db.execute("select line, how, kind, name, value from tie where piece = ? order by rowid", (n,)).fetchall()
    if kind == "script":
        by = [one for one in users(db, source, "script", name, n) if one[2] != "includes"]
        out.append("Started by " + some_of([f"[{r[0]}] {r[4]} {called(r)}{', ' + r[8] if r[8] else ''} ({how})" for r, _, how, _ in by]) + "." if by else "Nothing in this file starts it by its name.")
        said, variables = deeds(db, n)
        if said:
            out.append(f"It {some_of(said, 10)}.")
        if known := thread(db, source, variables, n):
            out += ["Its variables elsewhere:", *known]
        if parts := [t[3] for t in ties if t[1] == "includes"]:
            out.append("Includes " + ", ".join(f"[{hit[0][0]}] {one}" if (hit := pieces_named(db, source, "script", one)) else f"{one} (not in here: read_script, if it is the game's)" for one in parts) + ".")
        if data and file.endswith(".nss"):
            out += numbered(code_of(data), line, n)
    elif kind in ("table", "texts") and data:
        out += numbered(readable(row, data), line, n, 40)
    else:
        out += hanging_on(db, row, ties)
        if kind in WORDY and data:
            out += ["What is said:", *numbered(readable(row, data), line, n, 12)]
    if others:
        out.append(f"The same name: {some_of([head(one) for one in others])}")
    return "\n".join(filter(None, [*out, note]))


def hanging_on(db, row, ties):
    """The scripts of a door, what they do, and where the variables come from"""
    n, source, tag, out, done = row[0], row[1], row[6], [], set()
    most = 6 if row[4] == "conversation" else 14
    variables = [t[3] for t in ties if t[2] == "variable"]
    if variables:
        out.append("Variables: " + some_of([f"{t[3]} = {t[4]}" for t in ties if t[2] == "variable"], 8) + ".")
    for _, how, kind, name, _ in ties:
        if kind == "variable" or how == "is made from" or (how, name.lower()) in done:
            continue
        if len(done) == most:
            out.append("... and more of them")
            break
        done.add((how, name.lower()))
        hits = pieces_named(db, source, kind, name)
        if kind != "script":
            out.append(f"{how} {head(hits[0], True) if hits else name}")
        elif hits:
            said, some = deeds(db, hits[0][0])
            variables += some
            out.append(f"{how}: [{hits[0][0]}] {name}" + (f": {some_of(said, 5)}" if said else ""))
        else:
            out.append(f"{how}: {name}, not in here: the game's own (read_script), or of a hak")
    if known := thread(db, source, variables, n):
        out += ["Where its variables are used:", *known]
    if tag and (by := users(db, source, "tag", tag, n)):
        out.append(f"By its tag {tag}: " + some_of([f"[{r[0]}] {r[4]} {called(r)} {how} it{f', line {line}' if line else ''}" for r, line, how, _ in by]) + ".")
    return out


def numbered(text, line, n, most=60):
    lines, out, size, last = text.rstrip().split("\n"), [], 0, line - 1
    for number, one in enumerate(lines[line - 1:line - 1 + most], line):
        size += len(one)
        if size > 3000 and out:
            break
        out.append(f"{number}: {one.rstrip()[:300]}")
        last = number
    return out + ([f"... {len(lines)} lines in all: store(\"look\", \"{n}:{last + 1}\") goes on"] if last < len(lines) else [])


# ---- taking over, and giving out -------------------------------------------------------------------------------------------
def source_of(db, what):
    """What somebody asks for: "Chapter1 > Old Mill, Bob", or the number of a piece -> (the row of the source, [the files or names in it])"""
    if m := re.fullmatch(r"\s*\[?(\d+)\]?\s*", what):
        row = db.execute(f"select {COLUMNS} from {FROM} where p.id = ?", (int(m[1]),)).fetchone() if db else None
        if not row:
            raise ValueError(f"The store has no piece {m[1]}: the numbers change when something is put in again. Look by words first. Nothing was taken.")
        source, name = db.execute("select id, name, path, copy, about from source where id = ?", (row[1],)).fetchone(), row[2]
        if row[3]:  # it stands in an area: what comes is its blueprint
            kind = next((end for end, kind in BLUEPRINTS.items() if kind == row[4]), "")
            if not db.execute("select 1 from piece where source = ? and file = ? and at = ''", (row[1], name := f"{row[5].lower()}.{kind}")).fetchone():
                raise ValueError(f"{called(row)} has no blueprint of its own in {source[1]}: it only stands in {row[8]}. Take that area, or edit_blueprint makes one like it. Nothing was taken.")
        return source, [name]
    where, _, rest = (part.strip() for part in what.partition(">"))
    source = db.execute("select id, name, path, copy, about from source where name = ?", (where,)).fetchone() if db and rest else None
    if not source:
        raise ValueError(f"Say from where: store(\"take\", \"MODULE > Old Mill\"), or a number from look. {listed()} Nothing was taken.")

    def file_of(name):
        if db.execute("select 1 from piece where source = ? and file = ? and at = ''", (source[0], name.lower())).fetchone():
            return name.lower()
        rows = db.execute(f"select {COLUMNS} from {FROM} where p.source = ? and p.at = '' and (p.name = ? or p.tag = ? or p.title = ?) order by p.kind != 'area', p.id limit 30", (source[0], name, name, name)).fetchall()
        rows = [row for row in rows if row[4] == rows[0][4]]  # an area before a waypoint of that name
        if len(rows) > 1 and not any(row[5].lower() == name.lower() for row in rows):
            raise ValueError(f"{source[1]} has {len(rows)} of that name. Take one by its number: {some_of([head(row, True) for row in rows], 12)}. Nothing was taken.")
        return next((row[2] for row in rows if row[5].lower() == name.lower()), rows[0][2] if rows else None)
    if one := file_of(rest):  # a name may hold a comma itself
        return source, [one]
    names = [part.strip() for part in re.split(r"[,;]", rest) if part.strip()]
    return source, [file_of(name) or name for name in names] if len(names) > 1 else names


def lent(what):
    """What somebody asks for of a hak that was made here, "my_things > Small Tower": blueprints that live in other modules, while all that belongs to them is in this hak, see guests.elsewhere. It needs no
    index -> (the hak, all of these as guests.elsewhere has them, [those that are meant]), or None if it isn't about such a hak"""
    hak, _, rest = (part.strip() for part in str(what).partition(">"))
    hak, there = hak.lower().removesuffix(".hak"), {}
    if rest and NAME.fullmatch(f"{hak}.hak"):
        with contextlib.suppress(ValueError):  # no hak can have such a name
            there = guests.elsewhere(hak)
    if not there:
        return None
    known = {name.lower(): files for name, files in guests.called(there).items()} | {file[:-4]: [file] for file in there}
    names = [rest] if rest.lower() in (*known, "everything") else [part.strip() for part in re.split(r"[,;]", rest) if part.strip()]
    if lost := [name for name in names if name.lower() not in (*known, "everything")]:
        with opened() as db:
            if db and db.execute("select 1 from source where name = ?", (hak,)).fetchone():  # a module of that name, which has more in it
                return None
        raise ValueError(f"{hak}.hak has nothing called {', '.join(map(repr, lost))} that lives in another module. It has: {takeover.few(guests.called(there), 40)}. Nothing was taken.")
    return hak, there, [*dict.fromkeys(file for name in names for file in known.get(name.lower(), there))]


def changed_at_home(there, names):
    """{the name of a module: [files]} of those of guests.elsewhere whom somebody changed in there since they were made, such as a sword that got magic. The copy that is worked on is often newer than the module"""
    out = {}
    for home in dict.fromkeys(there[name][1] for name in names if there[name][1]):
        with contextlib.suppress(ValueError, OSError):  # it is gone, or in use: then they are as they were made
            folder = Path(environ.resolve_alias(environ.Alias.MODULES))
            held = Holder(max((path for end in ("", "_agent") if (path := folder / f"{home}{end}.mod").is_file()), key=lambda path: path.stat().st_mtime))
            try:
                if others := [name for name in names if there[name][1] == home and name in held.names and not footprint.same(held[name], there[name][0])]:
                    out[held.path.stem] = others
            finally:
                held.close()
    return out


def whole(source):
    """The file of a source, open: itself, or the store's copy"""
    n, _, path, copy, _ = source
    there = Path(path) if Path(path).is_file() else next(iter((folder() / "copies").glob(f"{n}.*")), None) if copy else None
    if not there:
        raise ValueError(f"{path} is gone, and the store has no copy. Nothing was taken.")
    return Holder(allowed.opened(there) if there == Path(path) else there)


class Rights(NamedTuple):
    """What is known of the right to take something from a source. asks: the question for the user, "" if nobody has to be asked"""
    path: str
    about: str  # what it says of itself. Does it say something else one day, the yes to this one no longer counts
    told: str   # a line for the answer
    asks: str = ""


def rights(source, info):
    """Whose work a source is -> Rights. info: the fields of its module.ifo. What the user made needs no yes: what they gave into the store, and a module that was begun with this program. For that of
    somebody else one yes is enough, and stays with the source"""
    _, name, path, _, about = source
    if of_ours(path) or str(variables_of(info).get("aurora_mcp", "")).startswith(footprint.SIGN.decode()):
        return Rights(path, "", f"{name} is the user's own work.")
    known = takeover.whose(name, about or "", spoken(info.get("Mod_Description")), of_the_game(path))
    with opened() as db:
        had = db.execute("select said, at from rights where path = ? and about = ?", (path, known)).fetchone()
    if had:
        return Rights(path, known, f"On {had[1]} the user said yes to taking things from {name}: {had[0]!r}.")
    return Rights(path, known, f"Tell the user: {known}", f"May I take something over from {name}, which isn't marked as your own work ({known.rstrip('.')})?")


def rights_of(what):
    """The same for what take is called with"""
    if mine := lent(what):
        return Rights("", "", f"{mine[0]}.hak is the user's own work.")
    with opened() as db:
        source, _ = source_of(db, what)
    held = whole(source)
    try:
        return rights(source, load_gff(held["module.ifo"])[0] if "module.ifo" in held.names else {})
    finally:
        held.close()


def agree(one, words):
    """The user said yes to taking things from this source"""
    with opened(write=True) as db:
        db.execute("insert or replace into rights values(?, ?, ?, ?)", (one.path, one.about, words, time.strftime("%Y-%m-%d")))


def take(what, own, haks, again=False):
    """What areas, people, things or scripts of another module bring -> (the takeover.Plan, what to say). The user sees it before it is made, see first_in_any_case in aurora_mcp.py. again: once more, as a
    second one, though it is there"""
    if mine := lent(what):
        hak, there, names = mine
        if hak not in map(str.lower, haks):
            raise ValueError(f"All that belongs to it is in {hak}.hak, which this module doesn't have: add_haks([\"{hak}\"], on_top=True), then this once more. Nothing was taken.")
        changed = changed_at_home(there, names)
        told = "\n".join(f"{takeover.few(guests.called({name: there[name] for name in some}))} {'was' if len(some) == 1 else 'were'} changed in {home} since, so {'it comes' if len(some) == 1 else 'they come'} from there: "
                         f"store(\"add\", \"{home}\"), then store(\"take\", \"{home} > {', '.join(some)}\")." for home, some in changed.items())
        if not (names := [name for name in names if not any(name in some for some in changed.values())]):
            raise ValueError(f"{told} Nothing was taken.")
        plan, about = fitted(names, {file: data for file, (data, _) in there.items()}, own, haks, hak, [hak], {}, again, True)
        return plan, "\n".join(filter(None, [about, told]))
    with opened() as db:
        source, names = source_of(db, what)
    held = whole(source)
    try:
        if held.single or held.path.suffix.lower() == ".hak":
            raise ValueError(f"{source[1]} is no module: make_hak(files=[\"{Path(source[2]).stem} > FILE\"]) takes a file out of a hak, change_2da rows of a table. Nothing was taken.")
        files, needs, tiles_in_hak = {file.lower(): held[file] for file in held.names}, held.haks(), {*held.elsewhere}
    finally:
        held.close()
    fields = load_gff(files["module.ifo"])[0] if "module.ifo" in files else {}
    whose = rights(source, fields)
    plan, about = fitted(names, files, own, haks, source[1], needs, fields, again, not whose.about)
    if tiles_in_hak & {f"{one}.are" for one in (*plan.areas, *plan.renamed)}:
        about += "\nThe game's makers keep the tiles of these areas in a hak of their own."
    return plan, f"{whose.told}\n{about}"


def unpacked(path, own, haks):
    """All that an .erf holds, the same way"""
    files = {name.lower(): data for name, data in read_module(path).items()}
    names = [name for name in files if name not in parcel.BOUND and name.rpartition(".")[2] in (*parcel.PARTS, *parcel.CODE, "are")]
    if not names:
        raise ValueError(f"{path.name} holds no areas, people, things or scripts. Nothing was taken.")
    plan, about = fitted(names, files, own, haks, path.stem, (), {})
    return plan, f"{about}\nIf {path.stem} isn't the user's own work: whoever publishes the module asks its maker first."


def fitted(names, files, own, haks, module, needs, info, again=False, own_work=False):
    """-> (the takeover.Plan, what to say). needs: the haks of the other module, info: the fields of its module.ifo"""
    plan = takeover.planned(names, files, own, module, tlk_of(str(info.get("Mod_CustomTlk") or "")), game_has, again, own_work)
    lines = takeover.in_haks(plan.files, needs, haks) if plan.files else []
    return plan, "\n".join([takeover.report(plan), *lines])


def game_has(file):
    """What the game itself has under this name, or None"""
    with contextlib.suppress(ValueError, OSError):
        return terrain.found_file(file)[0]
    return None


def of_the_game(path):
    with contextlib.suppress(ValueError, OSError):
        return environ.get_install_directory() in Path(path).parents
    return False


def tlk_of(name):
    """number -> a text of the .tlk that a module names, "" if it isn't here"""
    path = Path(content.destination("x.tlk")) / f"{name}.tlk" if NAME.fullmatch(f"{name}.tlk") else None
    said = texts_in(path.read_bytes()) if path and path.is_file() else []
    return lambda n: said[n - 0x1000000] if 0 <= n - 0x1000000 < len(said) else ""


def give(what, own, haks):
    """An area, people or things of the open module into the store, at hand for the next one"""
    home = folder() / "own"
    stem = re.sub(r"\W+", "_", what.strip().lower()).strip("_")[:30] or "part"
    name = next(one for one in (stem, *(f"{stem}_{n}" for n in range(2, 9999))) if not (home / f"{one}.erf").exists())
    names = [one.strip() for one in re.split(r"[,;]", what) if one.strip()]
    if not names:
        raise ValueError("Which area, person, thing or script of this module? Nothing was given.")
    said = parcel.write(name, names, own, haks, home).split(" There: install")[0]
    return f"{said}\n{add(str(home / f'{name}.erf'))}\nIn another module: store(\"take\", \"{name} > {names[0]}\")."
