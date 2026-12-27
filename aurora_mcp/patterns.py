"""Search patterns, translated once for this computer and not at each start.

A server asks for about 4700 of them until the first village stands. Python translates each one when it is asked for the first time: two seconds, at each start of a server, and of each test. What came
of it, a list of numbers, is kept in agent_data/patterns.bin. It counts only for this very Python and this processor, and a pattern that isn't there is translated as always.

    patterns.keep(FILE)     from now on, once for a program"""
import atexit
import contextlib
import marshal
import os
import re
import sys
import threading
from array import array
from pathlib import Path

MOST = 30000  # patterns, about 40 MB: when there are more, those of old versions are among them, and it begins anew
compiler = re._compiler
engine = compiler._sre
usual = compiler.compile
FOR = "|".join((sys.version, str(engine.MAGIC), str(engine.CODESIZE), sys.byteorder, "1"))  # another Python has other numbers
NUMBERS = next(kind for kind in "IL" if array(kind).itemsize == engine.CODESIZE)


class Kept:
    """What compiler.compile does, with a memory"""
    def __init__(self, file):
        self.file, self.new, self.seen = Path(file), {}, threading.local()
        self.rows = self.stored()

    def stored(self):
        with contextlib.suppress(OSError, ValueError, EOFError, TypeError):
            made_for, rows = marshal.loads(self.file.read_bytes())
            if made_for == FOR and len(rows) < MOST:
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
            said, those, code, groups, names, order = row
            return engine.compile(said, those, array(NUMBERS, code).tolist(), groups, names, order)
        self.seen.last = None
        made = usual(pattern, flags)
        if key and self.seen.last:
            self.new[key] = self.seen.last
        return made

    def write(self):
        """At the end, if there is something new. Several programs may end at the same moment: each writes a file of its own and puts it in its place, and what is
        lost that way is new again next time"""
        if not self.new:
            return
        rows, part = self.stored() | self.new, self.file.with_name(f"{self.file.name}.{os.getpid()}")
        with contextlib.suppress(OSError, ValueError):
            self.file.parent.mkdir(parents=True, exist_ok=True)
            try:
                part.write_bytes(marshal.dumps((FOR, rows)))
                os.replace(part, self.file)
            finally:
                part.unlink(missing_ok=True)
        self.new = {}


def keep(file):
    """From now on the patterns of this program come from there. A second call changes nothing"""
    if not isinstance(compiler.compile, Kept):
        compiler.compile = compiler._sre = Kept(file)
        atexit.register(compiler.compile.write)
    return compiler.compile
