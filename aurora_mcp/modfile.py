"""The file of a module, a hak or an .erf as a whole. Whoever writes somebody else's anew keeps all that stood in it: the words in its head, which other programs show, files of a kind that nobody here
knows, the order, and a name in capital letters.

    pack = read(file)          pack.files  {name in small letters: bytes}, in the order of the file
    write(path, files, pack)   the same with these files: a new one comes at the end

erf.Reader and erf.Writer of the package nwn know such a file, too, and are mended here for all who use them. Engine."""
import datetime
import io
import os
import struct
from pathlib import Path
from typing import NamedTuple

import find_game  # noqa: F401  (must come before nwn.environ is used)
from nwn import erf
from nwn.environ import get_codepage
from nwn.res import extension_to_restype, restype_to_extension
from nwn.types import FileMagic, GenderedLanguage

HEAD, KEY, SPOT, WORDS = struct.Struct("<4s4s9I"), struct.Struct("<16sIHH"), struct.Struct("<II"), struct.Struct("<II")
START = 160  # bytes of the head, the last 116 of them are nothing


class Pack(NamedTuple):
    files: dict = {}
    kind: bytes = b"MOD "
    words: tuple = ()   # ((number of the language, bytes), ...)
    number: int = 0xFFFFFFFF  # of the description in the game's own texts: none
    spelled: dict = {}  # {name in small letters: as it stands there}, where that is another one
    others: tuple = ()  # ((name, number of its kind, bytes), ...) that nobody sees: of kinds that nobody here knows, and the first of two files with the same name, for the last one counts


def listed(file, start=0):
    """What an open file says is in it, from start on -> (the numbers of its head, its words, [(name, number of its kind, where it begins, how many bytes)]). ValueError if it is no such file"""
    end = file.seek(0, 2) - start

    def part(form, at, many=1):
        if at + form.size * many > end:
            raise ValueError("It is cut off, or no such file at all")
        file.seek(start + at)
        return [*form.iter_unpack(file.read(form.size * many))]
    head, = part(HEAD, 0)
    kind, version, languages, _, count, words_at, keys_at, spots_at, *_ = head
    if version != b"V1.0":
        raise ValueError(f"It is of the version {version!r}, and only V1.0 is known here")
    words, at = [], words_at
    for _ in range(languages):
        (language, size), = part(WORDS, at)
        words.append((language, file.read(size)))
        at += WORDS.size + size
    return head, tuple(words), [(name.split(b"\0")[0].decode("cp1252", "replace"), number, begins, size)
                                for (name, _, number, _), (begins, size) in zip(part(KEY, keys_at, count), part(SPOT, spots_at, count))]


def called(name, number):
    """What such a file is called, in small letters, or None if nobody here knows its kind"""
    try:
        return f"{name.lower()}.{restype_to_extension(number)}"
    except (KeyError, ValueError):
        return None


def read(file):
    """An open file, or its bytes -> its Pack"""
    file = io.BytesIO(file) if isinstance(file, bytes) else file
    (kind, *_, number), words, rows = listed(file)
    files, spelled, others = {}, {}, []
    for name, form, begins, size in rows:
        file.seek(begins)
        if len(data := file.read(size)) < size:
            raise ValueError("Its end is missing")
        if its := called(name, form):
            if its in files:  # "note" and "NOTE": in a folder of Windows, too, the one that comes later takes the place of the other
                others.append((spelled.pop(its, its.rpartition(".")[0]), form, files[its]))
            files[its] = data
            if name != name.lower():
                spelled[its] = name
        else:
            others.append((name, form, data))
    return Pack(files, kind, words, number, spelled, tuple(others))


def along(files, like):
    """What goes with these files though nobody sees it, see Pack.others. The first of two with one name goes when the other one is taken out"""
    return tuple(one for one in like.others if (its := called(*one[:2])) is None or its in files)


def described(like, description):
    """The same with this text (a CExoLocString of module.ifo) in the head of the file, where other programs read it. The toolset keeps both alike"""
    return like._replace(words=tuple((language.to_id(), said.encode(get_codepage(), "replace")) for language, said in getattr(description, "entries", {}).items()))


def write(path, files, like=Pack(), surely=False, new=False):
    """Writes such a file. like: what stood in it before. surely: it is on the disk before anybody goes on, also if the power fails. new: never over one that is there"""
    rows = [(name.encode("cp1252", "replace"), number, data) for name, number, data in along(files, like)]  # in front, so that of two with one name still the same one counts
    for name, data in files.items():
        base, _, ending = name.rpartition(".")
        rows.append((like.spelled.get(name, base).encode("cp1252", "replace"), extension_to_restype(ending), data))
    if wrong := [name.decode("cp1252") for name, _, _ in rows if not 0 < len(name) <= 16]:
        raise ValueError(f"The name of a file in it has 1 to 16 letters. These don't: {', '.join(wrong[:8])}")
    words, day = b"".join(WORDS.pack(language, len(said)) + said for language, said in like.words), datetime.date.today()
    keys_at = START + len(words)
    spots_at = keys_at + KEY.size * len(rows)
    at = spots_at + SPOT.size * len(rows)
    head = HEAD.pack(like.kind, b"V1.0", len(like.words), len(words), len(rows), START, keys_at, spots_at, day.year - 1900, day.timetuple().tm_yday - 1, like.number)
    with open(path, "xb" if new else "wb") as out:
        out.write(head.ljust(START, b"\0") + words + b"".join(KEY.pack(name, n, number, 0) for n, (name, number, _) in enumerate(rows)))
        for _, _, data in rows:
            out.write(SPOT.pack(at, len(data)))
            at += len(data)
        for _, _, data in rows:
            out.write(data)
        if surely:
            out.flush()
            os.fsync(out.fileno())


def begun(self, file, max_entries=65535, max_locstr=100):
    """How erf.Reader begins. By itself it takes the numbers of all languages first and then their texts, though each text comes right after its number: a hak with a description in two languages couldn't be
    opened at all, and neither could one with a single file of a kind that it doesn't know"""
    self._owns_file = isinstance(file, (str, Path))
    self._file = open(file, "rb") if self._owns_file else file
    self._root_offset = self._file.tell()
    (kind, version, *numbers), words, rows = listed(self._file, self._root_offset)
    if len(rows) > max_entries or len(words) > max_locstr:
        raise ValueError("It says that it holds more files or words than there can be")
    self._header, self._localized_strings = self._Header(FileMagic(kind), self.Version(version.decode()), *numbers), {}
    for language, said in words:
        try:
            self._localized_strings[GenderedLanguage.from_id(language)] = said.decode(get_codepage(), "replace")
        except ValueError:  # a language that the game doesn't have
            continue
    self._files = {its: self.Entry(name, number, at, size, size) for name, number, at, size in rows if (its := called(name, number))}


def of_today(self, file, file_type=FileMagic(b"ERF "), build_date=None, begin=erf.Writer.__init__):
    """How erf.Writer begins. By itself it writes the day on which this program was started into the file, and a server runs for days"""
    begin(self, file, file_type, build_date or datetime.date.today())


erf.Reader.__init__, erf.Writer.__init__ = begun, of_today
