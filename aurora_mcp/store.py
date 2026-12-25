"""The store: what other modules, haks, .erf, .2da and .tlk hold, found by words and followed from a door to its script and to the variable that it sets. Only an index is kept,
in workspace/store, and where the file is; the file itself is only read. Scripts in there are read, never run. Engine."""
import bisect
import contextlib
import io
import re
import shutil
import sqlite3
import time
from pathlib import Path

import find_game  # noqa: F401  before nwn.environ
from nwn import environ, erf, gff, tlk

import allowed
import content
import palette
from hakbox import Table
from module_check import LISTS, load_gff
from shelf import Hook

ABOUT = Hook("store.ABOUT")  # of libraries that know what a piece is about: about(file, kind, its fields, table or text) -> words by which it is found, such as "a shop", or ""
KINDS = (".mod", ".nwm", ".hak", ".erf", ".tlk", ".2da")
BLUEPRINTS = {"utc": "creature", "uti": "item", "utp": "placeable", "utd": "door", "uts": "sound", "ute": "encounter", "utm": "store", "utt": "trigger", "utw": "waypoint", "dlg": "conversation", "jrl": "journal"}
FILES_OF = {"mdl": "model", "tga": "picture", "dds": "picture", "plt": "picture", "wav": "sound", "bmu": "music", "set": "tileset"} | dict.fromkeys(("itp", "gic", "fac", "ndb", "gui", "git", "ifo"), "")  # only their names, or nothing
NAME = re.compile(r"[\w~$ .()+'&#!-]{1,40}\.\w{2,3}")  # others could lead out of a folder
MOST, LONG, FILES = 2_000_000_000, 90, 300  # bytes of one file, seconds of one call, files of one folder
SMALL = frozenset("a an and are as at be by can could did do does for from give gives has have how i in into is it its me my of on one or our show somebody someone that the their them there they this to was we were what when where which "
                  "who whose why will with you your module modules find look".split())
# what a call in a script does with a name: (which of its arguments, how, what kind of name)
CALLS = {"GetObjectByTag": (0, "looks for", "tag"), "GetWaypointByTag": (0, "looks for", "tag"), "GetNearestObjectByTag": (0, "looks for", "tag"), "GetItemPossessedBy": (1, "looks for", "tag"),
         "CreateItemOnObject": (0, "gives", "blueprint"), "CreateObject": (1, "makes", "blueprint"), "ExecuteScript": (0, "runs", "script"), "ActionStartConversation": (1, "starts", "conversation"),
         "BeginConversation": (0, "starts", "conversation"), "SpeakOneLinerConversation": (0, "starts", "conversation"), "SetEventScript": (2, "runs", "script"), "AddJournalQuestEntry": (0, "writes", "quest")}
CALLS |= {f"{do}{of}{kind}": (1, {"Set": "sets", "Get": "reads", "Delete": "clears"}[do], "variable") for do in ("Set", "Get", "Delete") for of in ("Local", "Campaign") for kind in ("Int", "Float", "String", "Object", "Location", "Vector", "Variable", "Json")}
CALLED = re.compile(r"\b(" + "|".join(CALLS) + r")\s*\(")
TEXT = re.compile(r'\b(const\s+)?string\s+(\w+)\s*=\s*"([^"\n]*)"\s*;')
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
        except Exception as err:  # whatever a broken file brings about
            self.handle.close()
            raise ValueError(f"{path.name} is broken, or something else than its name says ({err})") from None

    def __getitem__(self, name):
        return self.path.read_bytes() if self.single else self.archive[name]

    def close(self):
        if not self.single:
            self.handle.close()


def code_of(data):
    return data.decode("cp1252", "replace").replace("\r\n", "\n").replace("\r", "\n")


def bare(code):
    """Without its comments, and each line where it was"""
    return re.sub(r'"[^"\n]*"|/\*.*?\*/|//[^\n]*', lambda m: m[0] if m[0][0] == '"' else re.sub(r"[^\n]", " ", m[0]), code, flags=re.S)


def argument(code, at, number):
    """The text of one argument of the call whose bracket opens before at"""
    depth, began, quoted = 0, at, False
    for n in range(at, min(len(code), at + 600)):
        c = code[n]
        if c == '"':
            quoted = not quoted
        elif quoted:
            continue
        elif depth and c in ")]}":
            depth -= 1
        elif c in "([{":
            depth += 1
        elif not depth and c in ",);":
            if not number:
                return code[began:n].strip()
            if c != ",":
                return ""
            number, began = number - 1, n + 1
    return ""


def ties_of(code, known):
    """[(line, how, kind, name, value)] of what a script does with names. known: {constant: text}"""
    plain = bare(code)
    known, out = known | {m[2]: m[3] for m in TEXT.finditer(plain)}, []
    starts = [0, *(m.end() for m in re.finditer("\n", plain))]
    for m in re.finditer(r'#include\s+"([^"]+)"', plain):
        out.append((bisect.bisect_right(starts, m.start()), "includes", "script", m[1], ""))
    for m in CALLED.finditer(plain):
        number, how, kind = CALLS[m[1]]
        said = argument(plain, m.end(), number)
        part = re.match(r'"([^"]{3,})"\s*\+', said)
        if name := said[1:-1] if re.fullmatch(r'"[^"]*"', said) else known.get(said) or (f"{part[1]}..." if part else ""):
            out.append((bisect.bisect_right(starts, m.start()), how, kind, name, " ".join(argument(plain, m.end(), 2).split())[:40] if how == "sets" else ""))
            if kind == "quest":
                out.append((out[-1][0], "writes", "variable", f"NW_JOURNAL_ENTRY{name}", ""))  # where the game keeps how far a quest is
    return out


def spoken(value):
    """A text of the toolset as somebody reads it, also one that only is a number of the game's own list"""
    if not isinstance(value, gff.CExoLocString):
        return ""
    return " ".join((next(iter(value.entries.values()), "") or (palette.game_text(value.strref) if 0 <= value.strref < 0x1000000 else "")).split())


def told(fields, texts, ties):
    """Goes through an object, a conversation or an area: collects its texts, and [(line, how, kind, name, value)] of the names in it"""
    for key, value in fields.items():
        if isinstance(value, gff.CExoLocString):
            texts.append(spoken(value))
        elif isinstance(value, gff.ResRef):
            name = str(value)
            if not name:
                continue
            if key == "Conversation":
                ties.append((0, "talks with", "conversation", name, ""))
            elif key in ("Active", "Script"):
                ties.append((0, "asks" if key == "Active" else "runs", "script", name, ""))
            elif re.match(r"(Mod_)?On[A-Z]|Script|EndConv", key):
                ties.append((0, key.removeprefix("Mod_").removeprefix("Script"), "script", name, ""))
            elif re.search(r"Res(Ref)?$", key):
                ties.append((0, "is made from" if key == "TemplateResRef" else "has", "blueprint", name, ""))
        elif isinstance(value, dict):
            told(value, texts, ties)
        elif isinstance(value, list):
            for one in value:
                if key == "VarTable":
                    ties.append((0, "begins with", "variable", str(one.get("Name")), str(one.get("Value"))[:60]))
                elif isinstance(one, dict):
                    told(one, texts, ties)
        elif key in ("LinkedTo", "KeyName") and str(value):
            ties.append((0, "leads to" if key == "LinkedTo" else "opens with", "tag", str(value), ""))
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
    names, known = set(held.names), {}
    for name in held.names:
        if name.endswith(".nss"):
            known |= {m[2]: m[3] for m in TEXT.finditer(code_of(held[name])) if m[1]}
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
    elif kind == "are":
        fields, texts, ties = load_gff(held[name])[0], [], []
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
                    about=", ".join([f"{fields.get('Width')}x{fields.get('Height')} tiles of {fields.get('Tileset')}", *(f"{n} {what}{'s' * (n > 1)}" for what, n in many.items())]))
    elif kind in BLUEPRINTS:
        yield thing(name, BLUEPRINTS[kind], load_gff(held[name])[0], "", "")
    elif name == "module.ifo":
        fields, texts, ties = load_gff(held[name])[0], [], []
        told(fields, texts, ties)
        haks = [str(one.get("Mod_Hak")) for one in fields.get("Mod_HakList") or ()]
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
                 text=split(" ".join([*texts, *(name for *_, name, _ in ties)])), ties=ties, about=facts(fields), raw=fields)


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
    return (f"{'Read again' if old else 'In the store'}: {name}, {weight(about.st_size)}{f', in {took:.0f} s' if (took := time.time() - began) > 2 else ''}: {count or 'nothing that can be found'}." + (f" It says of itself: {held.about}" if held.about and alone else "")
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
        rows = db.execute("select id, name from source").fetchall() if db else []
        if not rows:
            return "The store is empty already."
        everything = re.fullmatch(r"\s*(everything|all|(the )?(whole )?store)\s*", what, re.I)
        some = [row for row in rows if everything or row[1].lower() == what.strip().lower()]
        if not some:
            raise ValueError(f"{what!r} isn't in the store. There: {', '.join(name for _, name in rows[:20])}. \"everything\" clears it all. Nothing was cleared.")
        for source, _ in some if not everything else ():
            forget(db, source)
    if everything:
        for path in [*folder().glob("store.db*"), *(folder() / "copies").glob("*")]:
            path.unlink()
    else:
        with contextlib.closing(sqlite3.connect(folder() / "store.db")) as db:
            db.execute("vacuum")
    return f"Cleared: {', '.join(name for _, name in some[:20])}{' ...' if len(some) > 20 else ''}. That frees {weight(max(0, before - room()))}. The files themselves were not touched."


# ---- looking -----------------------------------------------------------------------------------------------------------
COLUMNS = "p.id, p.source, p.file, p.at, p.kind, p.name, p.tag, p.title, p.place, p.about, s.name"
WORDY = ("script", "table", "texts", "conversation", "journal")  # worth a line of theirs
FROM = "piece p join source s on s.id = p.source"


def words_in(text):
    return list(dict.fromkeys(w for w in re.findall(r"\w+", re.sub(r"(?<=[a-z])(?=[A-Z])|_", " ", text).lower()) if w not in SMALL and len(w) > 1))


def place_of(db, source):
    """-> (the path of a file that is in the store, or of its copy, or None; what is wrong with it)"""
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
    return there, note


def data_of(db, source, file):
    """-> (bytes or None, what is wrong with the file)"""
    there, note = place_of(db, source)
    if not there:
        return None, note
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
