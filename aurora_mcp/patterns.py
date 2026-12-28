"""Search patterns, translated once for this computer and not at each start.

A server asks for about 4700 of them until the first village stands. Python translates each one when it is asked for the first time: two seconds, at each start of a server, and of each test. What came
of it, a list of numbers, is kept in agent_data/patterns.bin. It counts only for this very Python and this processor, and a pattern that isn't there is translated as always.

Every program reads the whole file when it starts, so it has to stay small. Some patterns carry the names of all that stands in an area: 300 KB each, and nobody asks for them again. Of those only a few are
kept, and nobody writes for a few new ones.

    patterns.keep(FILE)     from now on, once for a program"""
import atexit
import contextlib
import marshal
import os
import re
import sys
import threading
import time
from array import array
from collections import Counter
from pathlib import Path

ROOM = 40_000_000  # bytes, for the whole file. When it is full, old versions are among them, and only what the program that writes has asked for stays
LARGE = 8_000      # bytes of a translated pattern. About 160 that everybody asks for are larger
FEW = 8            # so many large ones are kept of one line of code. One that asks for more fills in names
WORTH = 500_000    # bytes of new ones, about 0.1 seconds for the next program: for less nobody writes
REST = 60          # seconds in which nobody writes again: many tests end at the same time, and all of them have the same new ones
compiler = re._compiler
engine = compiler._sre
usual = compiler.compile
FOR = "|".join((sys.version, str(engine.MAGIC), str(engine.CODESIZE), sys.byteorder, "2"))  # another Python has other numbers
NUMBERS = next(kind for kind in "IL" if array(kind).itemsize == engine.CODESIZE)


def line_of_code():
    """The line that asks for a pattern, whichever function of re it uses"""
    frame, between = sys._getframe(1), (line_of_code.__code__.co_filename, re.compile.__code__.co_filename)
    while frame.f_back and frame.f_code.co_filename in between:
        frame = frame.f_back
    return f"{'/'.join(Path(frame.f_code.co_filename).parts[-2:])}:{frame.f_lineno}"


def size(rows):
    return sum(len(row[2]) for row in rows)


class Kept:
    """What compiler.compile does, with a memory"""
    def __init__(self, file):
        self.file, self.new, self.used, self.seen = Path(file), {}, set(), threading.local()
        self.rows = self.stored()

    def stored(self):
        with contextlib.suppress(OSError, ValueError, EOFError, TypeError):
            if self.file.stat().st_size <= ROOM:  # it had up to 900 MB once
                made_for, rows = marshal.loads(self.file.read_bytes())
                if made_for == FOR:
                    return rows
        return {}

    def __getattr__(self, name):  # for the compiler of Python this stands in the place of the module _sre
        return getattr(engine, name)

    def compile(self, pattern, flags, code, *rest):
        self.seen.last = pattern, int(flags), array(NUMBERS, code).tobytes(), *rest
        return engine.compile(pattern, flags, code, *rest)

    def __call__(self, pattern, flags=0):
        key = (pattern, int(flags)) if type(pattern) in (str, bytes) and not flags & compiler.SRE_FLAG_DEBUG else None
        if key and (row := self.rows.pop(key, None)):  # Python holds what is made of it, and nobody asks a second time
            said, those, code, groups, names, order, _ = row
            self.used.add(key)
            return engine.compile(said, those, array(NUMBERS, code).tolist(), groups, names, order)
        self.seen.last = None
        made = usual(pattern, flags)
        if key and self.seen.last:
            self.new[key] = *self.seen.last, line_of_code() if len(self.seen.last[2]) > LARGE else ""
        return made

    def write(self):
        """At the end, if there is enough that is new. Several programs may end at the same moment: each writes a file of its own and puts it in its place, and what is
        lost that way is new again next time"""
        new, self.new = self.new, {}
        with contextlib.suppress(OSError, ValueError):
            if size(new.values()) < WORTH or self.file.is_file() and abs(time.time() - self.file.stat().st_mtime) < REST:
                return
            rows = self.stored()
            large, more = Counter(row[-1] for row in rows.values()), {}
            for key, row in new.items():
                if key not in rows and (not row[-1] or large[row[-1]] < FEW):
                    more[key] = row
                    large[row[-1]] += 1
            if size(more.values()) < WORTH:
                return
            if len(data := marshal.dumps((FOR, rows | more))) > ROOM:
                data = marshal.dumps((FOR, {key: row for key, row in rows.items() if key in self.used} | more))
            if len(data) <= ROOM:
                self.put(data)

    def put(self, data):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        for left in self.file.parent.glob(f"{self.file.name}.*"):  # from a program that was stopped while it wrote
            if time.time() - left.stat().st_mtime > 3600:
                left.unlink(missing_ok=True)
        part = self.file.with_name(f"{self.file.name}.{os.getpid()}")
        try:
            part.write_bytes(data)
            os.replace(part, self.file)
        finally:
            part.unlink(missing_ok=True)


def keep(file):
    """From now on the patterns of this program come from there. A second call changes nothing"""
    if not isinstance(compiler.compile, Kept):
        compiler.compile = compiler._sre = Kept(file)
        atexit.register(compiler.compile.write)
    return compiler.compile
