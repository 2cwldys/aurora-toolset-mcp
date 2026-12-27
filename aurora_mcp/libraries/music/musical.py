"""How people speak of music, and which of their words ask for a tune of one's own. All others choose one of the game's, or mean somebody who plays"""
import re

import dayparts
import styles

SOUNDS = r"(?:music|tunes?|songs?|melod(?:y|ies)|theme|waltz(?:es)?|minuets?|lullab(?:y|ies)|shant(?:y|ies)|hymns?|ballads?|serenades?|chip ?tunes?|dungeon ?synth|dark ambient)"
DANCES = r"(?:danc(?:e|es)|jigs?|reels?|polkas?|march|laments?|fanfares?)"  # have other meanings, too
PLAYERS = "|".join(pattern for pattern, *_ in styles.PLAYERS)
MACHINES = "|".join(pattern for pattern, _ in styles.MACHINES)  # the game has no chiptune, so whoever says one wants a tune of their own
PEOPLE = r"(?:bards?|minstrels?|fiddlers?|pipers?|drummers?|singers?|monks?)\b"  # who come and play themselves
TIME = rf"(?:{'|'.join(words for _, words in styles.WHEN.values())})(?![\w'’-])"
WORDS = r"(?:(?!(?:and|with|to|of|in|the|a|an|plays?|for|some|is|or|who|that|sings?|by|at)\b)[\w'-]+\s+)"  # what stands before a noun
WHO = rf"(?:(?:an?|the|some|two|three)\s+)?(?:[\w-]+\s+)?(?:{PLAYERS})(?![\w-])"
BY = rf"(?:\s+of (?:its|their|my|our) own\b|(?:,?\s+(?:played\s+|made\s+)?(?:with|by|on|for)|:)\s+{WHO}(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+){WHO}(?!\s+{TIME}))*)*"
OWN = re.compile(rf"\b{SOUNDS}\b.*\b(?:of (?:its|their|my|our) own|composed)\b|\b(?:own|new|composed)\s+(?:[\w'-]+\s+){{0,3}}{SOUNDS}\b", re.I)


def timed(nouns):
    """"by night a quiet harp", "a quiet harp by night": only the time makes music of it, or it would be a thing to be built"""
    named = rf"(?:(?:an?|some|the)\s+)?{WORDS}{{0,3}}(?!{PEOPLE})(?:{nouns})(?![\w-]){BY}"
    return rf"(?:{TIME}\s*[:,]?\s*{named}|{named}\s+{TIME})"


ALONE = re.compile(rf"\s*(?:played|performed) by\b.*\b(?:{PLAYERS})\b|.*\b(?:{PLAYERS})\s+of its own\b", re.I)  # what stands behind a comma: "merry music of its own, played by a fiddle"
ITS_TIME = re.compile(rf"\s*(?:(?:and|with|but)\s+)*{timed(f'{SOUNDS}|{DANCES}|{PLAYERS}')}\s*", re.I)
ONE_DANCE = re.compile(rf"\ban?\s+{WORDS}{{0,3}}(?:dance|jig|reel|polka|march|lament|fanfare)\b", re.I)  # "the villagers dance by night" is no music


def is_own(words):
    """Whether music must be made for that: it is wished as an own one, names who plays, or is a file of the user's"""
    if re.search(r"\bno music\b", words, re.I):
        return False
    who = re.search(rf"\b(?:{PLAYERS})\b", words, re.I)
    return bool(dayparts.FILE.search(words) or ALONE.match(words) or ITS_TIME.fullmatch(words) and (who or ONE_DANCE.search(words)) or re.search(rf"\b{SOUNDS}\b", words, re.I) and (who or OWN.search(words) or re.search(rf"\b(?:{MACHINES})(?![\w-])", words, re.I)))
