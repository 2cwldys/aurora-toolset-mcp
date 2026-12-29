"""The one file from which every race that players can be borrows movements of its own: a_ba_custom.mdl. The game keeps places in it, custom1 to custom70, and a script plays them by number. What is
made here goes into the free ones, beside what the file has already, and a line before each says what it is, for whoever reads the file later and for this library itself"""
import re
from typing import NamedTuple

import hakbox
import hakfile
import moves
import terrain

FILE = "a_ba_custom.mdl"
FIRST, LAST = 41, 70  # CEP and others begin with the low ones, so these come first
NOTE = re.compile(r"(?m)^# movement (\d+): ([^|\n]+?) \| ([\d.]+) s \| (again and again|once)(?: \| ([^\n]*))?$")
PLACE = re.compile(r"(?mi)^\s*newanim\s+custom(\d+)(?:start|lp|end)\b")


class Own(NamedTuple):
    """A movement in the file. place: 41 for custom41"""
    place: int
    name: str
    long: float
    loops: bool
    holds: str = ""

    @property
    def number(self):
        """What a script calls it: ANIMATION_LOOPING_CUSTOM41 is 63. The game has two others between the first twenty and the rest"""
        return self.place + (20 if self.place <= 20 else 22)

    @property
    def node(self):
        return f"custom{self.place}lp"

    @property
    def does(self):
        """The variable AU_DO of somebody who does it, see au_life.nss"""
        return f"move{self.number} {self.name}" if self.loops else f"move{self.number} {self.long:g} {self.name}"


def text(haks):
    """The file as the module has it, or as the game has it. haks: the highest first"""
    data, where = terrain.found_file(FILE, haks)
    if data[:4] == b"\0\0\0\0":
        raise ValueError(f"{FILE} is in {where} already, as a file for the game alone, so nothing can be written beside what it has. Ask whoever made it for the text of it. Nothing was changed.")
    return data.decode("latin-1").replace("\r\n", "\n")


def of_hak(hak):
    """The same of a hak, and {} if it has none"""
    path = hakbox.hak_path(hak)
    return own_ones(hakfile.Hak(path)[FILE].decode("latin-1").replace("\r\n", "\n")) if path.is_file() and FILE in hakbox.files_of(path) else {}


def own_ones(text_):
    """{name: Own} of those that were made here"""
    return {hit[2]: Own(int(hit[1]), hit[2], float(hit[3]), hit[4] != "once", hit[5] or "") for hit in NOTE.finditer(text_)}


def free(text_, name):
    """Where this one goes: to its old place, or to the first that nobody has"""
    if had := own_ones(text_).get(name):
        return had.place
    taken = {int(n) for n in PLACE.findall(text_)}
    if place := next((n for n in (*range(FIRST, LAST + 1), *range(1, FIRST)) if n not in taken), 0):
        return place
    raise ValueError(f"All 70 places of {FILE} are taken. Take one away first. Nothing was changed.")


def without(text_, own):
    out = re.sub(rf"(?ms)^# movement {own.place}: [^\n]*\n", "", text_)
    return re.sub(rf"(?msi)^\s*newanim\s+custom{own.place}(?:start|lp|end)\s.*?^\s*doneanim[^\n]*\n", "", out)


def joined(text_, own, move):
    """The file with this movement in it"""
    text_ = without(text_, own)
    at = [hit.start() for hit in re.finditer(r"(?mi)^\s*donemodel\b", text_)]
    if not at:
        raise ValueError(f"{FILE} has no end, so it is broken, and the game could read nothing of it. Nothing was changed.")
    note = f"# movement {own.place}: {own.name} | {own.long:g} s | {'again and again' if own.loops else 'once'}{f' | {own.holds}' if own.holds else ''}\n"
    return text_[:at[-1]].rstrip("\n") + "\n" + note + written(move, text_) + "\n" + text_[at[-1]:].lstrip("\n")


def written(move, text_):
    """The movement in the words of the file, for the joints that the file has. Each stands there, also those that keep still"""
    root = re.search(r"(?mi)^\s*newmodel\s+(\S+)", text_)[1]
    joints = re.findall(r"(?mi)^\s*node\s+\S+\s+(\S+)\s*\n\s*parent\s+(\S+)", text_.split("beginmodelgeom", 1)[1].split("endmodelgeom", 1)[0])
    if lost := {*move.turns, *move.places} - {name.lower() for name, _ in joints}:
        raise ValueError(f"{FILE} has no {', '.join(sorted(lost))}, so it isn't the one for people. Nothing was changed.")
    out = [f"newanim {move.name} {root}", f"  length {move.long:.4f}", f"  transtime {move.blend:.2f}", "  animroot rootdummy"]
    for name, above in joints:
        out += [f"  node dummy {name}", f"    parent {above}"]
        if keys := move.places.get(name.lower()):
            out += ["    positionkey", *("      {:.4f} {:.5f} {:.5f} {:.5f}".format(time, *spot) for time, spot in keys), "    endlist"]
        if keys := move.turns.get(name.lower()):
            out += ["    orientationkey", *("      {:.4f} {:.5f} {:.5f} {:.5f} {:.5f}".format(time, *moves.axis(turn)) for time, turn in keys), "    endlist"]
        out.append("  endnode")
    return "\n".join([*out, f"doneanim {move.name} {root}", ""])
