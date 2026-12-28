"""A hak to look into. A large one holds tens of thousands of files, and for each picture and each table that somebody looked for, the list of all of them was read again. Here it is read once for as long as the
hak stays as it is. And it is open only while something is taken out of it, so the toolset and our own tools can write it at any time."""
import contextlib
import io
import os
from collections.abc import Mapping

from nwn import erf

import modfile  # noqa: F401  it mends erf.Reader

MOST = 40            # haks whose lists are kept, those that were read last
LARGE = 300 * 2**20  # bytes: so large a hak is never in memory as a whole
known = {}  # {path: (the state of the file, {file in it: (where it begins, how many bytes it has)})}


class Held(PermissionError, ValueError):
    """Another program has it open so that nobody else may read it. Both, for some catch the one and some the other"""
    def __str__(self):
        return self.args[0]


@contextlib.contextmanager
def readable(path):
    """Windows says "[Errno 13] Permission denied" with the whole path, and nobody knows what to do about that"""
    try:
        yield
    except PermissionError:
        raise Held(f"{os.path.basename(path)} is held by another program just now, so nobody else can read it: the game, a server, or a program for haks. Close it there, and try once more.") from None


def places(path, about):
    """What is where in a hak. about: its os.stat, for a hak that was written anew is another one"""
    state = about.st_mtime_ns, about.st_size, about.st_ino
    if (kept := known.get(path)) is None or kept[0] != state:
        with readable(path), open(path, "rb") as file:
            kept = state, {name: (one.offset, one.disk_size) for name, one in erf.Reader(file).filemap.items()}
        known.pop(path, None)
        known[path] = kept
        while len(known) > MOST:
            known.pop(next(iter(known)), None)
    return kept[1]


class Hak(Mapping):
    """{file: its bytes}, in small letters or not. One that isn't there holds nothing"""
    def __init__(self, path):
        self.path = os.fspath(path)

    @property
    def places(self):
        try:
            return places(self.path, os.stat(self.path))
        except FileNotFoundError:
            return {}

    @property
    def filenames(self):
        return [*self.places]

    def __contains__(self, name):
        return name.lower() in self.places

    def __getitem__(self, name):
        try:
            with readable(self.path), open(self.path, "rb") as file:
                at, many = places(self.path, os.fstat(file.fileno()))[name.lower()]
                file.seek(at)
                return file.read(many)
        except FileNotFoundError:
            raise KeyError(name) from None

    def in_memory(self):
        """The same for somebody who goes through all of its files: to open it for each of them takes longer than all the rest, for a virus scanner looks at it each time. A giant stays where it is"""
        try:
            with readable(self.path), open(self.path, "rb") as file:
                return erf.Reader(io.BytesIO(file.read())) if os.fstat(file.fileno()).st_size < LARGE else self
        except FileNotFoundError:
            return self

    def beginnings(self, ending, many=4):
        """{file: its first bytes} of all with this ending. To read each of them whole takes long in a hak of a thousand models"""
        try:
            with readable(self.path), open(self.path, "rb") as file:
                out = {}
                for name, (at, long) in sorted(places(self.path, os.fstat(file.fileno())).items(), key=lambda one: one[1]):
                    if name.endswith(ending):
                        file.seek(at)
                        out[name] = file.read(min(many, long))
                return out
        except FileNotFoundError:
            return {}

    def __iter__(self):
        return iter(self.places)

    def __len__(self):
        return len(self.places)
