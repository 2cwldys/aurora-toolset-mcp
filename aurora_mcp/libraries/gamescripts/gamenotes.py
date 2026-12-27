"""The notes that were written by hand about the scripts builders use most: small text files in gamebook/. Each was checked against the real script, and "code" says by which words: if they aren't in the
script on this computer, it is another one there, and the note doesn't count.

= x2_plc_used_sit x0_o2_use_chair       the best first, then those that do the same. "#word" behind a name: a second note about it. "= -": the game has nothing for it
does: what it does, one plain sentence
hang: thing OnUsed {"Useable": true}    where: thing, door, trigger, creature, area, module, item, talk, encounter or store; the event as the toolset calls it; what else to set there. talk: if or do
needs: what has to be there besides
but: where it ends, or what is easier
next: for what the game has nothing for: the way to it
code: words of the script. a|b: one of them
own: story, henchman or wizard, if it was made for one place, for henchmen or for the plot wizard
say: a sentence people say who want this. As many lines as it takes

One note for many scripts: = x0_o2_{what}{how}, and under it a line for each: "how: low=poor med=medium". ~ stands for a space. "l=stupid|stupid:~Intelligence~under~9": people say the first, the second is the
whole truth. Scripts of one such note are a family: only one of them is shown, and the others behind it."""
import functools
import itertools
import json
import re
from pathlib import Path
from typing import NamedTuple

FOLDER = Path(__file__).with_name("gamebook")
FIELDS = ("does", "hang", "needs", "but", "next", "code", "own")


class Note(NamedTuple):
    names: tuple     # none: the game has nothing for it
    does: str
    where: str       # "thing"
    event: str       # "OnUsed", "OnOpen + OnDeath"; "if" or "do" in a talk
    fills: dict      # {"Useable": True}
    needs: str
    but: str
    next: str
    code: tuple
    own: str
    say: tuple
    family: str      # which note of which file
    kind: tuple      # the values of a family: ("fire", "weak")


def read(text, file=""):
    """The notes of one file"""
    out = []
    for number, block in enumerate(re.split(r"^= ", text.replace("\r\n", "\n"), flags=re.M)[1:]):
        head, *lines = block.split("\n")
        fields, say, values = dict.fromkeys(FIELDS, ""), [], {}
        for line in lines:
            if not line.strip() or line.startswith("#"):
                continue
            key, colon, said = line.partition(":")
            if key == "say":
                say.append(said.strip())
            elif key in fields:
                fields[key] = said.strip()
            elif colon and f"{{{key}}}" in head:
                values[key] = [part.partition("=")[::2] for part in said.split()]
            else:
                raise ValueError(f"{file}: {line!r} under {head!r} says nothing to me")
        for chosen in itertools.product(*values.values()):
            def filled(said, how=1):
                for key, (short, long) in zip(values, chosen):
                    said = said.replace(f"{{{key}}}", (long or short).replace("~", " ").split("|")[how - 1 and -1] if how else short)
                return re.sub(r"\b([Aa]) (?=[aeio])(?!one\b)", r"\1n ", said)  # an elf
            where, _, rest = filled(fields["hang"], 2).partition(" ")
            event, _, fills = rest.partition(" {")
            names = [] if head.strip() == "-" else [name for name in filled(head, 0).split() if not name.startswith("#")]
            out.append(Note(tuple(names), filled(fields["does"], 2), where, event.strip(), json.loads("{" + fills) if fills else {}, *(filled(fields[key], 2) for key in ("needs", "but", "next")),
                            tuple(fields["code"].split()), fields["own"], tuple(filled(one) for one in say), f"{file} {number}", tuple((long or short).replace("~", " ").split("|")[0] for short, long in chosen)))
    return out


@functools.cache
def every():
    """All notes"""
    return [note for path in sorted(FOLDER.glob("*.txt")) for note in read(path.read_text("utf-8"), path.name)]


def fits(note, text):
    """Whether the script is the one that the note is about. text: it and what it includes"""
    return all(any(one in text for one in word.split("|")) for word in note.code)
