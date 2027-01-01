"""What hangs in the air of a magician's house by itself, in the way of recipes.py: books that rise and sink over a desk, and candles over a table. The game moves a placeable that waits ("idle"), so they never stand still.
"Books float above the desk" were two books that lay there"""
import math
import re

import demands
from demands import Demand
from recipes import candle, shape

LOOSE = r"(?:floating|hovering|levitating|flying|drifting)"
WORDS = {"floating books": r"(?:books?|tomes?|grimoires?|spell ?books?)", "floating candles": r"candles?",
         "dancing fireflies": r"(?:fire[- ]?fl(?:y|ies)|glow[- ]?(?:worms?|bugs?)|lightning bugs?)"}
ALWAYS = "dancing fireflies"  # never lie anywhere
SWAY = ((0.0, 3.2, 20), (1.0, 4.0, -14), (0.4, 3.6, 26), (1.4, 4.4, -22), (0.8, 3.0, 16), (0.2, 4.2, -18), (1.2, 3.4, 12))  # when it is highest, how long a turn takes, how far it turns meanwhile
ROUND = 8.0  # seconds until all begin again


def swaying(many, high, turn=1.0):
    """The movement of many parts: each rises and sinks by high meters twice in a round, each at its own time"""
    def moves(w, d, h):
        slide, parts = {}, {}
        for n in range(many):
            late, _, far = SWAY[n % len(SWAY)]
            wave = lambda t, often: math.sin(2 * math.pi * (often * t / ROUND + late / 4)) - math.sin(2 * math.pi * late / 4)
            times = [ROUND * k / 16 for k in range(17)]
            slide[f"loose_{n + 1}"] = [[t, 0, 0, round(high * wave(t, 1 + n % 2), 4)] for t in times]
            parts[f"loose_{n + 1}"] = [[t, round(0.25 * turn * far * wave(t, 1), 2), 0, round(turn * far * wave(t, 1), 2)] for t in times]
        return {"idle": {"seconds": ROUND, "slide": slide, "parts": parts}}
    return moves


def open_book(b, w, d, leather, pages):
    """An open book that lies on its back: its two halves rise to the sides"""
    for side in (-1, 1):
        with b.put(turn=(0, -side * 16, 0)):
            b.block(w, d, 0.018, leather, (side * w * 0.5, 0, 0), edge=0.004)
            b.block(w * 0.92, d * 0.93, 0.035, pages, (side * w * 0.48, 0, 0.018), edge=0.006)


@shape("floating books", rf"{LOOSE} (?:[\w-]+ )?{WORDS['floating books']}|{WORDS['floating books']} (?:that |which )?(?:floats?|hovers?|levitates?|drifts?)(?: in the air)?", (1.7, 0.9, 2.0), "dark red leather", "gold", "frame", "magic", top=None, solid=False,
       moves=swaying(5, 0.055), unit=0.6)
def floating_books(b, w, d, h):
    """Five of them, the lowest as high as a hand over a desk: two lie open"""
    pages, own = b.look("parchment"), b.main
    spots = ((-0.34, 0.1, 0.45, 20, 34, True, None), (0.33, -0.1, 0.55, -28, 28, True, "dark blue leather"), (0.0, 0.2, 0.66, 160, -62, False, "dark green leather"), (-0.32, -0.1, 0.76, 30, 48, False, "brown leather"),
             (0.28, 0.15, 0.85, -36, 66, False, None))  # across and up, how it is turned, how far it leans to whoever looks
    for n, (x, y, z, turn, leans, lies_open, other) in enumerate(spots):
        leather = b.look(other) if other else own
        with b.put((x * w, y * d, z * h), (leans, 6 * (-1) ** n, turn), name=f"loose_{n + 1}"):
            if lies_open:
                open_book(b, 0.3, 0.43, leather, pages)
            else:
                b.block(0.3, 0.42, 0.065, pages, (0.007, 0, 0.014), edge=0, without=("bottom", "top", "left"))
                for low in (0, 0.078):
                    b.block(0.325, 0.455, 0.015, leather, (0, 0, low), edge=0.004)
                b.block(0.019, 0.46, 0.096, leather, (-0.16, 0, -0.001), edge=0.005)
                b.block(0.019, 0.06, 0.05, b.trim, (0.162, 0, 0.022), edge=0.002)


@shape("floating candles", rf"{LOOSE} (?:[\w-]+ )?{WORDS['floating candles']}|{WORDS['floating candles']} (?:that |which )?(?:floats?|hovers?|levitates?|drifts?)(?: in the air)?", (1.7, 1.0, 2.6), "wax", "brass", "", "light", fire=True, top=None, solid=False,
       moves=swaying(7, 0.05, 0.0))
def floating_candles(b, w, d, h):
    """Seven burning candles, each at its own height"""
    for n, (x, y, z) in enumerate(((-0.44, 0.1, 0.55), (-0.2, -0.36, 0.66), (0.02, 0.3, 0.52), (0.2, -0.1, 0.76), (0.42, 0.24, 0.62), (-0.3, 0.38, 0.8), (0.44, -0.34, 0.53))):
        with b.put((x * w, y * d, z * h), name=f"loose_{n + 1}"):
            candle(b, 0.13, 0.13, 0.3 - 0.02 * (n % 4), plate=False)


FAR = ((-0.44, 0.1, 0.5), (-0.3, -0.4, 0.72), (-0.16, 0.34, 0.9), (-0.05, -0.12, 0.42), (0.1, 0.42, 0.6), (0.18, -0.36, 0.95), (0.3, 0.05, 0.7), (0.44, -0.2, 0.5), (0.4, 0.36, 0.84), (-0.42, -0.2, 0.96), (-0.24, 0.02, 0.62), (0.02, 0.14, 0.78), (0.24, 0.24, 0.4), (0.06, -0.46, 0.55))


def flying(w, d, h):
    """Each goes around in a loop of its own, and never the whole swarm as one"""
    slide = {}
    for n in range(len(FAR)):
        late, _, far = SWAY[n % len(SWAY)]
        a, side, often = math.pi * late / 2 + 0.7 * n, 1 if far > 0 else -1, 1 + n % 2
        at = lambda t: (0.055 * w * math.cos(side * often * 2 * math.pi * t / ROUND + a), 0.07 * d * math.sin(often * 2 * math.pi * t / ROUND + 2 * a), 0.09 * h * math.sin(2 * math.pi * t / ROUND + 3 * a))
        slide[f"loose_{n + 1}"] = [[ROUND * k / 16, *(round(p - q, 4) for p, q in zip(at(ROUND * k / 16), at(0)))] for k in range(17)]
    return {"idle": {"seconds": ROUND, "slide": slide}}


@shape("dancing fireflies", rf"(?:(?:{LOOSE}|dancing|glowing|(?:a )?(?:swarms?|clouds?) of) )*{WORDS['dancing fireflies']}(?: (?:that |which )?(?:danc|glow|hover|fl(?:y|ie)|swarm)(?:e?s|e|ing)?(?: in the air)?)?", (3.4, 3.0, 2.1), "glowing yellow light", "", "", "nature", top=None, solid=False,
       moves=flying)
def dancing_fireflies(b, w, d, h):
    """Fourteen specks of light"""
    for n, (x, y, z) in enumerate(FAR):
        with b.put((x * w, y * d, z * h), name=f"loose_{n + 1}"):
            b.ball(0.026 + 0.006 * (n % 3), b.main, sides=6)


SAID = "|".join(f"(?P<{name.split()[1]}>{words})" for name, words in WORDS.items())
OVER = r"(?:over|among|amid|through|above|around|beside|near|next\s+to|before|behind|between|along|at|by)\s+(?:the|a|an|his|her|its|their|every|each)\s+(?:[\w'’-]+\s+)?[\w'’-]+"
IN_AIR = re.compile(rf"(?<![\w'’-])(?:(?:{demands.FIRST}|magic(?:al)?|old|burning|lit|enchanted|open|countless|dozens\s+of|hundreds\s+of|(?:a\s+)?(?:swarms?|clouds?)\s+of)\s+)*(?:(?P<loose>{LOOSE})\s+(?:(?:magic(?:al)?|old|burning|lit|enchanted|open)\s+)?)?(?:{SAID})(?![\w'’-])"
                    rf"(?P<does>\s+(?:(?:that|which)\s+)?(?:(?:is|are)\s+)?(?:(?:slowly|gently|silently|quietly)\s+)?(?:float|hover|levitat|drift|circl|fl(?:y|ie)|(?:(?<=fireflies )|(?<=glowworms )|(?<=worms ))(?:danc|glow|shin|blink|twinkl|swarm|flicker|sparkl))(?:e?s|ing|e)?(?:\s+(?:slowly|gently|silently|quietly|freely))?(?:\s+(?:in\s+the\s+air|in\s+mid-?air|about|around(?!\s+(?:the|a|an|his|her|its)\b)))?)?(?P<at>\s+{OVER})?", re.I)


def hears(wish, so_far=()):
    """demands.WHOLE: "books float above the desk", "floating candles light the hall" """
    out = []
    for hit in IN_AIR.finditer(wish):
        name = next(name for name in WORDS if hit[name.split()[1]])
        if not hit["loose"] and not hit["does"] and name != ALWAYS:
            continue
        there = re.sub(r"\s+", " ", hit["at"] or "").strip()
        its = re.sub(r"^.*?\s(?:the|a|an|his|her|its|their|every|each)\s+", "", there, flags=re.I)
        where = "" if not there else f" {'on' if re.match(r'(?:over|above)', there, re.I) else 'next to'} the {its}"
        out.append(Demand(hit[0], "thing", 1, start=hit.start(), how=f'make_thing(what="{name}{where}", area="AREA")\nmake_thing(what="{name}", area="AREA")' if where else f'make_thing(what="{name}", area="AREA")'))
    return out


def checks(demand, files, areas):
    """demands.CHECKS: whether one of ours hangs in the air there"""
    if demand.kind != "thing" or demand.about or not (hit := IN_AIR.fullmatch(demand.words)) or not (hit["loose"] or hit["does"] or hit[ALWAYS.split()[1]]):
        return None
    import wished
    name = next(name for name in WORDS if hit[name.split()[1]])
    have = name in wished.shapes_made(files, [area for area in areas if f"{area}.git" in files])
    return (demands.THERE, "") if have else (demands.MISSING, f"no {name} there", True)
