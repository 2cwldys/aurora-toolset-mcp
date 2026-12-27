"""What areas, blueprints, dialogs and all other files of that kind (GFF) say, as nwn.gff.read tells it. Nearly every question about a module goes through many of its files again, and most of them are the same as
before. So what was read is put away by the contents of the file, in tuples that nobody can change, and whoever asks gets a tree of their own. Other contents are another file, so nothing in here gets old."""
import contextlib
import functools
import gc
import hashlib
import io
import threading
import time
from collections import OrderedDict
from itertools import islice
from typing import NamedTuple

import nwn.gff._reader
import nwn.gff._writer
import nwn.tlk
from nwn import gff
from nwn.environ import get_codepage

import colortext

MOST = 32 * 2**20  # so many bytes of files may be put away. Their trees take a little more memory than that, and it is all that a server ever holds of the modules it has seen
REST = 60.0        # seconds. Nobody has asked for it that long, so it makes room for another one

same = functools.lru_cache(2**14, typed=True)(lambda one: one)  # one object for all equal ones: a hundred chairs have the same names and nearly the same numbers


class Tree(NamedTuple):
    what: tuple  # see frozen
    kind: bytes  # b"GIT "
    size: int    # of the file


class Form(NamedTuple):
    """What all structs with the same fields have in common. at: the place in the tree of such a struct"""
    names: tuple
    numbers: tuple  # ((at, name, gff.Float or gff.Double), ...)
    below: tuple    # ((at, name), ...): what has a tree of its own


@functools.lru_cache(2**10)
def form_of(names, kinds):
    fields = [*zip(range(2, len(names) + 2), names, kinds)]
    return Form(names, tuple(one for one in fields if issubclass(one[2], float)), tuple(one[:2] for one in fields if one[2] in (gff.Struct, gff.List, gff.CExoLocString)))


def frozen(value):
    """A tree in tuples: (its Form, its number, the value of each field or the tree below it ...), (gff.List, its trees ...) or (gff.CExoLocString, its number, ((language, text), ...)). As few and as flat as
    can be, for Python's collector goes through all of them now and then"""
    kind = type(value)
    if kind is gff.List:
        return gff.List, *map(frozen, value)
    if kind is gff.CExoLocString:
        return same((gff.CExoLocString, value.strref, tuple(value.entries.items())))
    values = [*value.values()]
    form = form_of(tuple(value), tuple(map(type, values)))
    apart = [(at, float(values[at - 2])) for at, _, _ in form.numbers]  # 0.0 is equal to -0.0: one object for both would be another file
    apart += [(at, frozen(values[at - 2])) for at, _ in form.below]
    for at, _ in apart:
        values[at - 2] = None
    tree = [form, value.struct_id, *map(same, values)]
    for at, one in apart:
        tree[at] = one
    return tuple(tree)


def fresh(tree):
    """The same once more, for somebody who may change it. Numbers and texts can't be changed, so all have the same ones"""
    form = tree[0]
    if form is gff.List:
        return gff.List(map(fresh, islice(tree, 1, None)))
    if form is gff.CExoLocString:
        return gff.CExoLocString(tree[1], dict(tree[2]))
    out = gff.Struct(tree[1])
    out.update(zip(form.names, islice(tree, 2, None)))
    for at, name, kind in form.numbers:
        out[name] = kind(tree[at])
    for at, name in form.below:
        out[name] = fresh(tree[at])
    return out


@contextlib.contextmanager
def at_rest():
    """While a file is read, Python's collector rests. Else it comes by a hundred times during one large area, all that was read so far counts as old then, and what the reader leaves behind is found only when
    everything is searched: with all areas of a large module put away, that took as long as the reading. The next thing that is made sets it off again"""
    on = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if on:
            gc.enable()


class Trees:
    def __init__(self, most=MOST):
        self.most, self.size, self.held, self.asked, self.lock = most, 0, OrderedDict(), {}, threading.Lock()  # held: {a file, by a digest: its Tree}, the one that has rested longest first. asked: {the same: when}

    def read(self, data):
        """-> (its fields, what kind of file it is), as if it had just been read"""
        name = get_codepage(), hashlib.blake2b(data, digest_size=16).digest()  # the same bytes are another text in another language
        with self.lock:
            if tree := self.held.get(name):
                self.held.move_to_end(name)
                self.asked[name] = time.monotonic()
        if tree:
            return fresh(tree.what), tree.kind
        with at_rest():
            fields, kind = gff.read(io.BytesIO(data))
            tree = Tree(frozen(fields), kind, len(data)) if self.has_room(len(data)) else None
        with self.lock:
            if tree and name not in self.held:  # another thread may have been quicker
                self.held[name], self.asked[name], self.size = tree, time.monotonic(), self.size + tree.size
        return fields, kind

    def has_room(self, many):
        """Whether so many bytes more fit in. What nobody has asked for since a while goes for it. The rest stays even if all is full of it: whoever goes through all areas of a very large module again and
        again would else find none of them here, each time"""
        with self.lock:
            while self.size + many > self.most and self.held and time.monotonic() - self.asked[next(iter(self.held))] > REST:
                name, tree = self.held.popitem(last=False)
                del self.asked[name]
                self.size -= tree.size
            return self.size + many <= self.most


def letters():
    """The letters of this game's language. Of the Western ones Python lacks five, which do occur in colors: a module with such a name couldn't be read at all"""
    page = get_codepage()
    return colortext.WHOLE if page == "cp1252" else page


nwn.gff._reader.get_codepage = nwn.gff._writer.get_codepage = nwn.tlk.get_codepage = letters  # the package asks for them by this name


def write(out, fields, kind):
    """Writes such a file. Every file of the engine and of all libraries goes this way, so whatever is said in color, <red>Beware!</red>, is in the game's own signs in it, see colortext.py"""
    colortext.in_tree(fields)
    gff.write(out, fields, kind)


read = Trees().read
