"""What the game puts into a text by itself: <FirstName>, <sir/madam>, <quarterday>. They all stand in stringtokens.2da, a hak can bring more of them, and what has no row there is read as
<UNRECOGNIZED TOKEN>. So nobody has to know them by heart: the toolset lists them, and a misspelled one is told before a player reads it. Engine."""
import difflib
import functools
import re

import colortext
import hakbox
import palette

NAME = re.compile(r"<(/?[A-Za-z][^<>\n]{0,40})>")
OWN = re.compile(r"CUSTOM\d+|/?Start\w*", re.I)  # SetCustomToken fills the first ones, and the others begin and end a color of the game's own
WHO, WHEN = "The player", "The time"
SAYS = {  # what the game does for a row of its table: (where it stands in the list, what it becomes, an example)
    2: (WHO, "their whole name", "Mira Dunmore"), 3: (WHO, "their first name", "Mira"), 4: (WHO, "their last name", "Dunmore"), 5: (WHO, "their race", "Elven"), 6: (WHO, "their race, for the middle of a sentence", "elven"),
    7: (WHO, "their subrace", "Moon elf"), 8: (WHO, "their class", "Ranger"), 9: (WHO, "their class, for the middle of a sentence", "ranger"), 10: (WHO, "their level", "5"), 11: (WHO, "their alignment", "Neutral Good"),
    12: (WHO, "their alignment, for the middle of a sentence", "neutral good"), 13: (WHO, "", ""), 14: (WHO, "", ""), 15: (WHEN, "the year", "1372"), 16: (WHEN, "the hour", "13:00"), 17: (WHEN, "the month", "6"), 18: (WHEN, "", ""),
    23: (WHO, "what the person who plays is called", "Mira's player"), 24: (WHO, "their god", "Tymora")}
SEX = "He or she"


@functools.lru_cache(maxsize=8)
def table(haks=()):
    """((name, where in the list, what it becomes, an example), ...) of all there are. () without the game's table"""
    try:
        rows = hakbox.read_table("stringtokens", haks)[0]
    except ValueError:
        return ()
    said = [(row[rows.column("Token")], int(row[rows.column("ActionCode")]), [int(row[rows.column(f"StrRef{n}")] or -1) for n in (1, 2, 3, 4)]) for row in rows.rows if row[rows.column("Token")]]
    out = []
    for name, does, refs in said:
        words = [word for word in dict.fromkeys(palette.game_text(ref) for ref in refs if ref >= 0) if word]
        group, becomes, example = (SEX, "", "") if does == 1 else SAYS.get(does, ("", "", ""))
        out.append((name, group, becomes or " or ".join(words), example or (words[1] if does == 1 and len(words) > 1 else words[-1] if words else "")))
    return tuple(out)


def wrong(text, haks=()):
    """[(what stands there in brackets and is no name, the one that is meant or "")]"""
    known = {name for name, *_ in table(tuple(haks))}
    if not known or "<" not in text:
        return []
    lost = dict.fromkeys(name for name in NAME.findall(colortext.plain(text)) if name not in known and not OWN.fullmatch(name))
    near = {name.lower(): name for name in sorted(known, key=str.islower)}  # with a small letter, where there are both
    return [(name, near.get(next(iter(difflib.get_close_matches(name.lower(), near, 1, 0.6)), ""), "")) for name in lost]


def told(text, haks=()):
    """[one sentence for each that players would read as <UNRECOGNIZED TOKEN>]"""
    return [f"LOOK: the game knows no <{name}>, so players read <UNRECOGNIZED TOKEN> there" + (f". <{meant}> is one" if meant else ". What isn't one of the game's names stands in ( ) or * *") for name, meant in wrong(text, haks)]
