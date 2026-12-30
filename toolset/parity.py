"""Counts how much of the Aurora toolset and of Moonglow our own toolset has: docs/TOOLSET_PARITY.md, a line for each thing.

    runtime/python.exe toolset/parity.py          says the numbers
    runtime/python.exe toolset/parity.py write    writes them into the page, and puts what is missing first in each table

toolset/test_parity.py holds the page to the code, and fails when its numbers are old."""
import re
import sys
from pathlib import Path
from typing import NamedTuple

PAGE = Path(__file__).resolve().parent.parent / "docs" / "TOOLSET_PARITY.md"
WORDS = ("yes", "partly", "not yet")  # and "-", where there is nothing to do: that isn't counted
MARKS = ("<!-- counted by toolset/parity.py -->\n", "<!-- /counted -->")


class Row(NamedTuple):
    part: str
    what: str
    where: str
    aurora: str
    moonglow: str
    hand: str
    agent: str
    by: str


class Share(NamedTuple):
    yes: int
    partly: int
    missing: int

    @property
    def percent(self):
        return int(100 * (self.yes + self.partly / 2) / sum(self)) if sum(self) else None  # rounded down: never more than it is

    def __str__(self):
        return "-" if self.percent is None else f"{self.percent} %"


def rows(text):
    part, out = "", []
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            part = line[3:].strip()
        elif part and line.startswith("|") and not re.match(r"\|(?: What \||[\s|:-]+$)", line):
            cells = [cell.strip() for cell in line.strip().removeprefix("|").removesuffix("|").split("|")]
            if len(cells) != 7 or not {*cells[4:6]} <= {*WORDS, "-"}:
                raise ValueError(f"Line {number} needs seven cells, and yes, partly, not yet or - in the fifth and sixth: {line}")
            out.append(Row(part, *cells))
    return out


def share(those, column):
    said = [getattr(row, column) for row in those]
    return Share(*(said.count(word) for word in WORDS))


def counted(those):
    hand, agent = share(those, "hand"), share(those, "agent")
    of = {place: share([row for row in those if getattr(row, place) != "-"], "hand") for place in ("aurora", "moonglow")}
    lines = [f"**By hand: {hand}.** {hand.yes} of {sum(hand)} things, {hand.partly} partly, {hand.missing} not yet. Of what the Aurora toolset has it is {of['aurora']}, and of what Moonglow has {of['moonglow']}.", "",
             f"**By an agent: {agent}.** {agent.yes} of {sum(agent)} things, {agent.partly} partly, {agent.missing} not yet.", "", "| | Things | By hand | By an agent |", "|---|---|---|---|"]
    for part in dict.fromkeys(row.part for row in those):
        here = [row for row in those if row.part == part]
        lines.append(f"| {part} | {len(here)} | {share(here, 'hand')} | {share(here, 'agent')} |")
    return "\n".join(lines) + "\n"


def missing_first(text):
    """In each table: what nobody can do by hand yet, then what goes partly, then the rest. Beside each other they stay as they were"""
    out, table = [], []
    for line in [*text.split("\n"), ""]:
        if line.startswith("|"):
            table.append(line)
            continue
        if table:
            said = [row.hand for row in rows("## one\n" + "\n".join(table))]
            out += table[:2] + [line for _, line in sorted(zip(said, table[2:]), key=lambda one: ("not yet", "partly", "yes", "-").index(one[0]))]
            table = []
        out.append(line)
    return "\n".join(out[:-1])


def written(text):
    """The page with the numbers of today"""
    head, _, rest = text.partition(MARKS[0])
    _, end, tail = rest.partition(MARKS[1])
    if not end:
        raise ValueError(f"{PAGE.name} needs the lines {MARKS[0].strip()} and {MARKS[1]}")
    return head + MARKS[0] + counted(rows(text)) + end + missing_first(tail)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    page = PAGE.read_text("utf-8")
    if sys.argv[1:] == ["write"]:
        PAGE.write_text(written(page), "utf-8", newline="\n")
    print(counted(rows(page)), end="")
