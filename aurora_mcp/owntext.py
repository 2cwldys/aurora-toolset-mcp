"""Texts of our own: the .tlk of a module, for names and descriptions in tables, which only take the number of a text. A module has one .tlk at most. Ours has the name of the hak
it was made for. If the module uses one of somebody else, such as the CEP's, that one stays as it is, and ours begins as a copy of all its texts, so that none is lost.
Engine."""
import functools
import io
import re
import shutil
import time

from nwn import tlk
from nwn.types import Language

import colortext
import content
import gfftree
import hakbox

FIRST = 0x1000000  # the texts of a module's own .tlk are counted from here
MARK = hakbox.MARK  # one of the texts of our own files says so: only those are changed
over = {}  # {"name.tlk": bytes} that counts more than the file while a wish is only shown, as in terrain.py


def path_of(name):
    name = str(name).lower().removesuffix(".tlk")
    if not hakbox.NAME.fullmatch(name):
        raise ValueError(f"{name!r} can't be the name of a .tlk: up to 16 letters, digits and _")
    return content.destination(f"{name}.tlk") / f"{name}.tlk"


@functools.lru_cache(4)
def _read(path, _):
    with path.open("rb") as file:
        data = file.read()
    return () if len(data) < 60 else tuple(tlk.read(io.BytesIO(data))[0])


@functools.lru_cache(4)
def _taken(data):
    return tuple(tlk.read(io.BytesIO(data))[0])


def is_there(name):
    return f"{name}.tlk" in over or path_of(name).is_file()


def read(name):
    """All texts of a .tlk, () if there is none"""
    if name and (data := over.get(f"{str(name).lower()}.tlk")):
        return _taken(data)
    path = path_of(name) if name else None
    return _read(path, path.stat().st_mtime_ns) if path and path.is_file() else ()


def text(name, number):
    """The text with this number, as tables have it, or "" """
    try:
        texts = read(name) if name else ()
    except (OSError, ValueError):
        return ""
    return str(texts[number - FIRST]).strip() if FIRST <= number < FIRST + len(texts) else ""


def is_ours(name):
    return any(str(text) == MARK for text in read(name))


def speechless(files, texts):
    """The rows whose words nobody finds: -> {table: [rows]}. files: name -> contents, the tables of a hak. texts: all of the .tlk that the module uses, or its name.
    A module has one .tlk, so a hak that was made for another one gives numbers without a text here, and the toolset stops at the first of them, such as for a class"""
    texts, out = [*map(str, read(texts) if isinstance(texts, str) else texts)], {}
    for name, data in files.items():
        if not name.lower().endswith(".2da"):
            continue
        try:
            rows = hakbox.Table(data).rows
        except ValueError:
            continue
        lost = [n for n, row in enumerate(rows) if any(re.fullmatch(r"\d{8}", cell or "") and FIRST <= int(cell) < 2 * FIRST and not "".join(texts[int(cell) - FIRST:][:1]).strip() for cell in row)]
        if lost:
            out[name.lower()[:-4]] = lost
    return out


def where(lost):
    return " and ".join(f"{table} (row {', '.join(map(str, rows[:3]))}{' and more' if len(rows) > 3 else ''})" for table, rows in lost.items())


class Talk:
    """The .tlk to write into. used: the one the module uses, if any. hak: whose name a new one gets"""
    def __init__(self, used, hak):
        used, hak = str(used or "").lower().removesuffix(".tlk"), hakbox.own_name(hak)
        if used and not is_there(used):
            raise ValueError(f"The module uses {used}.tlk, which isn't in the game's tlk folder. Put it there first: without it nobody knows its texts. Nothing was changed.")
        self.copy_of = ""
        if used and is_ours(used):
            self.name = used
        else:
            self.name, self.copy_of = hak if hak != used else f"{hak[:12]}_own", used
        if not self.copy_of and is_there(self.name) and not is_ours(self.name):
            self.name = f"{hak[:12]}_own"
        there = [*read(self.name)] if is_there(self.name) else []
        self.new_to_module = self.name != used
        if self.copy_of:
            theirs = [*read(self.copy_of)]
            if there and [*map(str, there[:len(theirs)])] != [*map(str, theirs)]:  # numbers of both would mean two texts
                raise ValueError(f"The module uses {self.copy_of}.tlk, and {self.name}.tlk with your own texts is there already without those. Give another name in hak, such as {self.name[:12]}_2. Nothing was changed.")
            there = there or theirs
        self.texts, self.before = there, len(there)
        if MARK not in map(str, self.texts):
            self.texts.append(tlk.Entry(MARK))
        self.changed = False

    def add(self, words, instead=None):
        """-> the number of this text for a table. instead: the number of a text of ours that it takes the place of"""
        words = plain(words)
        if instead is not None and FIRST <= int(instead) < FIRST + len(self.texts) and str(self.texts[int(instead) - FIRST]) != MARK:
            if str(self.texts[int(instead) - FIRST]) != words:
                self.texts[int(instead) - FIRST], self.changed = tlk.Entry(words), True
            return int(instead)
        self.texts.append(tlk.Entry(words))
        self.changed = True
        return FIRST + len(self.texts) - 1

    def data(self):
        """The whole file as it is to be"""
        out = io.BytesIO()
        tlk.write(out, [one if isinstance(one, tlk.Entry) else tlk.Entry(one) for one in self.texts], Language.ENGLISH)
        return out.getvalue()

    def save(self, backups=None):
        """Writes it -> its path. An older version goes to the backups"""
        path, data = path_of(self.name), self.data()
        if [str(one) for one in tlk.read(io.BytesIO(data))[0]] != [str(one) for one in self.texts]:
            raise RuntimeError(f"{path.name} did not read back as it was written. Nothing was changed.")
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file() and backups:
            if not is_ours(self.name):
                raise ValueError(f"{path.name} was made by someone else, so it stays as it is. Give another name in hak. Nothing was changed.")
            backups.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backups / f"{path.stem}_{time.strftime('%Y%m%d_%H%M%S')}.tlk")
            for old in sorted(p for p in backups.iterdir() if re.fullmatch(re.escape(path.stem) + r"_\d{8}_\d{6}\.tlk", p.name))[:-hakbox.KEEP]:
                old.unlink(missing_ok=True)
        partial = path.with_name(path.name + ".partial")
        try:
            partial.write_bytes(data)
            partial.replace(path)
        except PermissionError:
            raise ValueError(f"{path.name} is in use by the toolset or the game. close_toolset, then call this again.") from None
        finally:
            partial.unlink(missing_ok=True)
        return path


def plain(words):
    """Only letters that the game can show"""
    words = str(words).replace("\r\n", "\n").replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u2013", "-").replace("\u2014", "-")
    return colortext.written(words).encode(gfftree.letters(), "replace").decode(gfftree.letters())
