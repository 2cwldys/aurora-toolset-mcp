"""Somebody wrote a new script, and the game has one that does the same: that is worth a line, for a script of the game is tried, and nothing has to be kept in the module. A line that is wrong only annoys, so
it takes a lot to be told: the rules (gamerules.py) say in words what the new one does, the search finds a script that was described by hand with those words, at the same event, and it does all of these deeds."""
import re

import gameanswers
import gamerules
import gamesearch
import nssreader
import tilebook
from gameindex import Reading, index

SAME = 0.95  # so well the words have to fit. Tried with 130 scripts, see study/game_scripts.md
DEED = re.compile(r"\b[a-z]{3,}s\b")  # "opens", "sits", "gives"
NO_DEED = {"this", "has", "his", "its", "was", "does", "others", "always", "hers"}


def deeds(text):
    return set(DEED.findall(text.lower())) - NO_DEED


def twin(code):
    """(the Record, its name) of a script of the game that does what this one does, or None"""
    whole, game = index.open(True), Reading(tilebook.shipped())
    walk = gamerules.walked(nssreader.Source(code), game.find)
    said = walk and gamerules.told(*walk)
    if not said or not said.does or not said.where:  # where it hangs, only some scripts tell
        return None
    for fit, key in gamesearch.best(said.does, whole.known, 12):
        record = whole.records[key]
        if fit < SAME:
            break
        if not record.hand or record.own or record.where != said.where or said.event not in record.event.split(" + "):
            continue
        for name in [name for name in record.names if name in whole.fits][:1]:
            theirs = gamerules.walked(game.find(name), game.find)
            if deeds(said.does) <= deeds(record.does) | deeds(gamerules.told(*theirs).does if theirs else ""):
                return record, name
    return None


def written(script, good, code, before, errors, data):
    """For compiler.AFTER"""
    if not good or before.strip() or not tilebook.shipped() or f"{script}.nss" in tilebook.shipped():
        return []
    try:
        found = twin(code)
    except (RecursionError, ValueError, IndexError, KeyError, TypeError):  # what the rules can't read is no reason to spoil a compile
        return []
    if not found:
        return []
    record, name = found
    return [f"The game has one for this: {name}. {gameanswers.told(record, [name], index.open(True), gameanswers.ROOM)} {gameanswers.hung(record, name)} hangs it up, and nothing has to be kept in the module. Yours is right if it does more, or something else."]
