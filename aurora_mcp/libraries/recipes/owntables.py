"""The tables as the open module has them, with the changes of the user's own hak in them, and how they were without it. Somebody else's hak is only read: what changes goes into the user's own, which holds the
whole table then and has to lie above the others"""
import copy
import functools

import hakbox
import rulebook
import terrain
from hakbox import Table, table_name
from hakfile import Hak
from tilebook import base


@functools.lru_cache(32)
def read(data):
    """A table to look at: the same bytes give the same one, so nobody may change it. The largest has 15,000 rows, and takes a tenth of a second"""
    return Table(data)


def to_change(data):
    """The same as one's own, to write into"""
    table = copy.copy(read(data))
    table.rows = [[*row] for row in table.rows]
    return table


class Tables:
    """hak: the user's own, haks: those of the module, the first one counts. Whatever changes, changes in here and nowhere else. shown: {file: bytes} of what is only shown so far, if nobody is on the stage"""
    def __init__(self, hak="my_things", haks=(), shown=None):
        path = hakbox.hak_path(hak)
        self.hak, self.haks = path.stem, [one.lower().removesuffix(".hak") for one in haks]
        self.mine = [name.lower() for name in hakbox.files_of(path, missing=()) if name.lower().endswith(".2da")] if path.is_file() and hakbox.ours(path) else []
        self.tables, self.starts, self.notes, self.lifted, self.over = {}, {}, [], [], terrain.over if shown is None else shown

    @functools.cached_property
    def stamp(self):
        """Another one as soon as any of these tables could be another"""
        about = [(hak, path.stat().st_mtime_ns, path.stat().st_size) for hak in dict.fromkeys((self.hak, *self.haks)) if (path := hakbox.hak_path(hak)).is_file()]
        return self.hak, tuple(about), tuple((name, hash(data)) for name, data in sorted(self.over.items()) if name.endswith(".2da"))

    @functools.cached_property
    def others(self):
        """[(hak, its files)] of the module besides the user's own, as far as they have tables"""
        out = []
        for hak in self.haks:
            if hak != self.hak and (path := hakbox.hak_path(hak)).is_file():
                if files := {name.lower() for name in hakbox.files_of(path, missing=()) if name.lower().endswith(".2da")}:
                    out.append((hak, files))
        return out

    def holders(self, name):
        return [hak for hak, files in self.others if table_name(name) in files]

    def before(self, name):
        """The bytes of a table without the user's own hak: what the module would have, else the game. b"" if there is none"""
        name = table_name(name)
        if holders := self.holders(name):
            return Hak(hakbox.hak_path(holders[0]))[name]
        return base()[name] if name in base() else b""

    def has(self, name):
        """Whether the user's own hak has this table"""
        return table_name(name) in self.mine

    @property
    def shown(self):
        """The tables that are only shown so far, as somebody will find them in the user's hak after the yes"""
        return [name for name in self.over if name.endswith(".2da")]

    def changed_already(self):
        """{table: its bytes} of the user's own hak, with what is only shown so far"""
        return {name: self.over.get(name) or self.own[name] for name in dict.fromkeys([*self.mine, *self.shown])}

    @functools.cached_property
    def own(self):
        return Hak(hakbox.hak_path(self.hak))

    @functools.lru_cache(200)  # noqa: B019  it lives as long as one call
    def data(self, name):
        """The bytes of a table as it counts now, with what is only shown so far"""
        name = table_name(name)
        if name in self.over:
            return self.over[name]
        holders = self.holders(name)
        if not self.has(name):
            return self.before(name)
        if not holders or self.hak in self.haks and self.haks.index(self.hak) < self.haks.index(holders[0]):
            return self.own[name]
        table, said, _ = rulebook.merged(rulebook.Shelf([self.hak, *holders]), name, [self.hak, *holders])  # both have rows of their own
        self.notes += [f"{', '.join(f'{one}.hak' for one in holders)} {'has' if len(holders) == 1 else 'have'} {name}, too: its rows and yours are together now.", *(one for one in said if one.startswith("CLASH"))]
        return table.data()

    def now(self, name):
        """The Table to be changed"""
        name = table_name(name)
        if name not in self.tables:
            data = self.data(name)
            if not data:
                raise ValueError(f"Neither the game nor the module's haks have {name}")
            self.tables[name], self.starts[name] = to_change(data), data
        return self.tables[name]

    def start(self, name):
        """The same as it was before this call"""
        self.now(name)
        return read(self.starts[table_name(name)])

    def changed(self):
        """{file: bytes} of the tables that are another now"""
        return {name: table.data() for name, table in self.tables.items() if table.rows != read(self.starts[name]).rows}

    def below(self, names):
        """The haks above the user's own that have one of these tables, too: theirs would count"""
        if self.hak not in self.haks:
            return []
        above = self.haks[:self.haks.index(self.hak)]
        return [hak for hak, files in self.others if hak in above and files & {table_name(name) for name in names}]
