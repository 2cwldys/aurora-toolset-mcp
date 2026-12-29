"""Rows of the game's tables that other makers of content have reserved: CEP, PRC, tileset makers. Whoever adds a hak of theirs later would find two things in one row, and only one of them would be in the
game. A new row of ours keeps clear of them if there is any other near. The list is claims.txt"""
import functools
import re
from pathlib import Path

LIST = Path(__file__).with_name("claims.txt")
FAR = 120  # so many empty rows a table may get at most, so that a new one lies behind a range of others


@functools.lru_cache(1)
def ranges():
    """{table: [(first, last, whose)]}"""
    out = {}
    for line in LIST.read_text("utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        table, _, rows = line.partition(":")
        out[table.strip()] = [(int(hit[1]), int(hit[2] or hit[1]), hit[3]) for one in rows.split(",") if (hit := re.fullmatch(r"\s*(\d+)(?:-(\d+))?\s+(\S.*?)\s*", one))]
    return out


def whose(table, row):
    """Who has reserved this row, or nothing. table: with or without its ending, or None"""
    return next((name for first, last, name in ranges().get(str(table or "").lower().removesuffix(".2da"), ()) if first <= row <= last), "")


def clear(table, rows):
    """The first of these rows that nobody has reserved, or None"""
    return next((row for row in rows if not whose(table, row)), None)


def told(table):
    """All that others have reserved in a table, in words, or nothing"""
    some = ranges().get(str(table or "").lower().removesuffix(".2da"), ())
    return ", ".join(f"{first}-{last} {name}" if first != last else f"{first} {name}" for first, last, name in some)
