"""Statues on a pedestal, in the way of recipes.py: a knight with a closed helmet, a king, a queen, a woman, one with a jug, an angel and a lion. The figures have one way of building a body: sleeves
around a line, each with its own width and depth, bent into folds"""
import math
import re

import furniture
from recipes import shape

OF = re.compile(r"\b(?P<word>statue|sculpture|monument)(?P<many>s?) (?:of|to|showing|depicting) (?P<whom>(?:(?:an?|the|two|three|four|some|our|their) )?(?:(?!(?:of|with|in|on|at|and|by|from|to|for|near|next|beside|behind|before|between|around|who|that|which|is|are|stands?|standing|holding|carrying|bearing|facing|made|about)\b)[^\W\d][\w'’-]* ?){1,6})", re.I)
JUG = re.compile(r"\s*,?\s*(?:with|who (?:holds|carries)|holding|carrying|bearing|and) (?:an? |the |her )?(?:(?!and\b)[a-z]+ )?(?:jugs?|pitchers?|amphoras?|ewers?|urns?|vases?|jars?)\b", re.I)
WHO = {"knight": "knights?|warriors?|soldiers?|guards?|guardians?|paladins?|crusaders?|templars?", "king": "kings?|emperors?|monarchs?", "queen": "queens?|empress(?:es)?",
       "woman": "women|woman|maidens?|girls?|goddess(?:es)?|lad(?:y|ies)|priestess(?:es)?|nymphs?|muses?|heroines?|princess(?:es)?", "angel": "angels?|seraphs?", "lion": "lions?", "horse": "horses?|stallions?|mares?|steeds?",
       "unicorn": "unicorns?", "dolphin": "dolphins?", "dragon": "dragons?|wyverns?|drakes?"}  # the last four: beasts.py and relics.py
BEASTS = ("horse", "unicorn", "dolphin")
OF_WHAT = "(?:(?<=stone )|(?<=marble )|(?<=bronze )|(?<=granite ))"  # "a bronze horse" is one without the word statue


def of_each(whom):
    """What one of several is called: "old king statue" for "statues of two old kings" """
    said = re.sub(r"^(?:an?|the|two|three|four|some|our|their) ", "", whom.strip(), flags=re.I).lower()
    return f"{furniture.one_of(said)} statue"


def plain(text):
    """(the words with "king statue" for "statue of the old king Harald", what it is called) for whoever cuts them at each "of" and "with" """
    if not (hit := OF.search(text)):
        return text, ""
    who = next((name for name, said in WHO.items() if re.search(rf"\b(?:{said})\b", hit["whom"], re.I)), None)
    if not who or re.search(rf"\b(?:{WHO[who]})['’]", hit["whom"], re.I) or re.search(rf"\b(?:head|bust|skull|sword|{'' if who == 'horse' else 'horse|'}{'' if who == 'dragon' else 'dragon|'}hand)s?\b", hit["whom"], re.I) or who in BEASTS and (
            re.search(rf"['’]|\b(?:{WHO[who]})\s+\w", hit["whom"], re.I) or RIDDEN.match(text, hit.end() - (hit[0][-1] == " "))):
        return text, ""
    end, jug = hit.end(), JUG.match(text, hit.end() - (hit[0][-1] == " ")) if who == "woman" else None
    if jug:
        who, end = "jug bearer", jug.end()
    return f"{text[:hit.start()]}{who}{'' if jug else ' statue'}{hit['many']} {text[end:]}", of_each(hit["whom"]) if hit["many"] else " ".join(text[hit.start():end].split()).lower()


OTHERS = re.compile(r"\b(?:dwar(?:f|ves|ven)|dwarfs|el(?:f|ves|ven|fin)|half-?\w+|halflings?|gnom\w+|orc\w*|goblins?|hobgoblins?|kobolds?|trolls?|ogres?|giants?|demons?|devils?|skeletons?|skeletal|undead|lich|vampires?|drow|centaurs?|mer\w+|lizard\w*|cats?|snakes?|child|two|three|four)\b", re.I)
RIDDEN = re.compile(r"\s*(?:and|with|under|carrying|bearing) (?:an? |the |its |his |her )?(?:[\w-]+ )?(?:riders?|knights?|kings?|queens?|warriors?|m[ae]n|wom[ae]n|girls?|boys?|child|children)\b", re.I)  # that is a horse with somebody on it
NOT_SO = re.compile(r"\s*(?:(?:on|riding|who rides) (?:an? |the |his |her )?(?:[\w-]+ )?(?:horse|horseback|steed|pony|dragon|throne|griffin|chair|wolf|boar)|and (?:his|her)|(?:with|holding|carrying|who (?:holds|carries)) (?P<what>.+))", re.I)


def ours(text):
    """Whether this statue is one of ours: "a statue of the old king Harald", "a knight statue". That of a dwarf king, of the king's dog, or of a knight on a horse is another one"""
    if hit := OF.search(text):
        who = next((name for name, said in WHO.items() if re.search(rf"\b(?i:{said})\b(?!['’])(?! [a-z])", hit["whom"])), None)
        shape, rest = plain(text)[0], text[hit.end() - (hit[0][-1] == " "):]
        if not who or OTHERS.search(hit["whom"]) or shape == text:
            return False
        no = NOT_SO.match(rest)
        return not no or who == "woman" and bool(JUG.match(rest)) or bool(no["what"] and re.search(rf"\b(?:{HAS[f'{who} statue']})\b", no["what"], re.I))
    return any(re.search(rf"\b(?:{said(who)})$", text.strip(), re.I) for who in WHO) and not OTHERS.search(text)


def named(words, behind=""):
    """demands.STATUES: "a statue of a woman" is one of ours, and of " with a jug and a chest" behind it the jug belongs to her"""
    jug = JUG.match(behind)
    return jug.end() if jug and ours(words + jug[0]) else 0 if ours(words) else None


HAS = {"knight statue": "swords?|helmets?|helm|visor|cloak|cape|armou?r|plate|closed", "king statue": "crowns?|crowned|scept(?:er|re)|orb|beard(?:ed)?|cloak|robes?", "queen statue": "crowns?|crowned|scept(?:er|re)|orb|gown|robes?|cloak",
       "woman statue": "gown|dress|robes?", "jug bearer": "shoulder|gown|dress|water", "angel statue": "wings?|winged|praying|prays|hands|robes?", "lion statue": "mane|sits|sitting|seated", "horse statue": "mane|tail|hoo(?:f|ves)|walks|walking|trots|trotting|prancing",
       "unicorn statue": "horns?|horned|mane|tail|beard|hoo(?:f|ves)|walks|walking|prancing", "dolphin statue": "leaps|leaping|jumps|jumping|waves?|fins?",
       "dragon statue": "wings?|winged|horns?|horned|tail|claws?|spread|open|crouching|scales|teeth|thorns"}  # what each has anyway


def said(who):
    """The words for a statue of somebody, as plain() leaves them"""
    return rf"(?:{WHO[who]}) (?:statues?|sculptures?|monuments?)"


def between(rows, z):
    """What a table [(z, ...)] says at a height, softly from row to row"""
    if z <= rows[0][0]:
        return rows[0][1:]
    for n, (a, b) in enumerate(zip(rows, rows[1:])):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            before, after = rows[max(0, n - 1)], rows[min(len(rows) - 1, n + 2)]
            out = []
            for k in range(1, len(a)):
                one = (b[k] - before[k]) / (b[0] - before[0]) * (b[0] - a[0])
                two = (after[k] - a[k]) / (after[0] - a[0]) * (b[0] - a[0])
                out.append(a[k] * (2 * t ** 3 - 3 * t * t + 1) + one * (t ** 3 - 2 * t * t + t) + b[k] * (3 * t * t - 2 * t ** 3) + two * (t ** 3 - t * t))
            return out
    return rows[-1][1:]


def sleeve(b, rows, look=None, sides=16, many=10, folds=None, low=True, high=True):
    """A body around a line. rows: (z, x, y, half its width, half its depth); folds: (angle, z) -> how much wider it is there"""
    look = look or b.main
    first, last = rows[0][0], rows[-1][0]
    most = max((r[3] + r[4]) / 2 for r in rows)

    def to(x, y, z):
        cx, cy, rx, ry = between(rows, z)
        far = math.hypot(x, y)
        if far < 1e-7:
            return cx, cy, z
        c, s = x / far, y / far
        much = far / most * (1 + (folds(math.atan2(s, c), z) if folds else 0))
        return cx + c * rx * much, cy + s * ry * much, z
    with b.bent(to):
        b.turned([(most, first + (last - first) * n / many) for n in range(many + 1)], look, sides=sides, low=look if low else None, high=look if high else None)


def limb(b, path, look=None, sides=10, steps=2, ends=(0.6, 1.0)):
    """An arm or a leg in one piece along spots [(spot, how thick)], round at both ends"""
    spots, long = [p for p, _ in path], [0.0]
    for p, q in zip(spots, spots[1:]):
        long.append(long[-1] + math.dist(p, q))
    rows = [(z, *p, r) for z, (p, r) in zip(long, path)]
    most, end = max(r for _, r in path), long[-1]
    heights = [-path[0][1] * v for v in ends[::-1]] + [a + (c - a) * n / steps for a, c in zip(long, long[1:]) for n in range(steps)] + [end] + [end + path[-1][1] * v for v in ends]

    def at(z):
        """(the spot of the line there, which way it goes)"""
        inside, step = min(end, max(0.0, z)), 0.05 * end
        ahead, behind = between(rows, min(end, inside + step))[:3], between(rows, max(0.0, inside - step))[:3]
        x, y, h, r = between(rows, inside)
        way = [(p - q) for p, q in zip(ahead, behind)]
        size = math.hypot(*way)
        way = [v / size for v in way]
        over = z - inside
        return [v + over * w for v, w in zip((x, y, h), way)], way, math.sqrt(max(0.0, r * r - over * over)) if over else r

    sides_of = {}  # where its x points at each height. Past the vertical "towards" turns it half around, and the neck of the dragon was pinched there as a sausage is
    for z, before in zip(heights, [None, *heights]):
        side, two, way = b.towards(at(z)[1])
        if before is not None:
            last = sides_of[before]
            over = sum(p * q for p, q in zip(last, way))
            kept = [p - over * q for p, q in zip(last, way)]
            size = math.hypot(*kept)
            if size > 0.05 and sum(p * q for p, q in zip(side, kept)) < 0.95 * size:
                side = tuple(v / size for v in kept)
        sides_of[z] = side

    def to(x, y, z):
        spot, way, r = at(z)
        one, (wx, wy, wz) = sides_of[z if z in sides_of else min(sides_of, key=lambda known: abs(known - z))], way
        two = wy * one[2] - wz * one[1], wz * one[0] - wx * one[2], wx * one[1] - wy * one[0]
        far = math.hypot(x, y)
        c, s = (x / far, y / far) if far > 1e-7 else (0.0, 0.0)
        return tuple(v + r * (c * one[k] + s * two[k]) for k, v in enumerate(spot))
    with b.bent(to):
        b.turned([(most, z) for z in heights], look or b.main, sides=sides)


def pleats(many, much, low, high, more=0.0):
    """Folds that begin at one height and are deepest at the other"""
    def folds(a, z):
        t = min(1.0, max(0.0, (high - z) / (high - low)))
        return much * t ** 1.3 * (math.sin(many * a + 1.6 * math.sin(2 * a)) + 0.4 * math.sin((many // 2 + 1) * a + 2.0)) + more * t
    return folds


def pedestal(b, w, d, h):
    z = 0.0
    for wide, high, look in ((1.0, 0.16, b.main), (0.9, 0.08, b.trim), (0.82, 0.56, b.main), (0.9, 0.08, b.trim), (0.96, 0.12, b.main)):
        b.block(wide * w, wide * d, high * h, look, (0, 0, z), edge=0.012)
        z += high * h
    b.block(0.5 * w, 0.012, 0.26 * h, b.trim, (0, -0.41 * d - 0.004, 0.38 * h), edge=0.004)  # for its name
    return z


def head(b, at, high, look=None, beard=False, turn=(0, 0, 0)):
    """A face with a nose, a brow and lips. at: its middle"""
    near = lambda v, middle, wide: math.exp(-((v - middle) / wide) ** 2)
    rows = [(-0.5, 0, -0.1, 0.05, 0.06), (-0.46, 0, -0.1, 0.15, 0.17), (-0.36, 0, -0.06, 0.225, 0.29), (-0.2, 0, -0.02, 0.29, 0.36), (0.0, 0, 0.0, 0.335, 0.41), (0.2, 0, 0.02, 0.35, 0.44), (0.36, 0, 0.03, 0.29, 0.37), (0.46, 0, 0.03, 0.17, 0.22), (0.5, 0, 0.03, 0.04, 0.05)]

    def to(x, y, z):
        far = math.hypot(x, y)
        cx, cy, rx, ry = between(rows, z)
        if far < 1e-7:
            return 0, cy * high, z * high
        a = math.atan2(x, -y)
        a -= 0.42 * math.sin(a) + 0.1 * math.sin(2 * a)  # more corners where the face is
        px, py = math.sin(a) * rx, -math.cos(a) * ry
        if math.cos(a) > 0:
            u = px
            out = 0.13 * near(u, 0, 0.055) * max(0.0, min(1.0, (0.13 - z) / 0.24)) * (1 if z > -0.13 else near(z, -0.13, 0.035))
            out += 0.035 * near(z, 0.12, 0.045) * near(u, 0, 0.26) - 0.075 * (near(u, 0.14, 0.075) + near(u, -0.14, 0.075)) * near(z, 0.035, 0.055)
            out += 0.028 * (near(u, 0.135, 0.05) + near(u, -0.135, 0.05)) * near(z, 0.03, 0.03)
            out += 0.035 * near(u, 0, 0.1) * (near(z, -0.225, 0.022) + near(z, -0.285, 0.025)) + 0.04 * near(u, 0, 0.1) * near(z, -0.4, 0.05)
            py -= out
        return px * high, (cy + py) * high, z * high
    levels = (-0.5, -0.47, -0.41, -0.35, -0.31, -0.285, -0.255, -0.225, -0.19, -0.16, -0.13, -0.07, 0.0, 0.035, 0.075, 0.12, 0.17, 0.27, 0.38, 0.46, 0.5)
    with b.put(at, turn):
        with b.bent(to):
            b.turned([(0.4, z) for z in levels], look or b.main, sides=24)
        for s in (-1, 1):
            b.ball(0.075 * high, look or b.main, (s * 0.345 * high, 0.05 * high, -0.03 * high), sides=7, tall=1.35)
        if beard:
            with b.put((0, -0.24 * high, -0.2 * high), (8, 0, 0)):
                wave = lambda a, z: 0.09 * math.sin(9 * a + 14 * z / high)
                sleeve(b, [(-0.62 * high, 0, 0.02 * high, 0.03 * high, 0.03 * high), (-0.4 * high, 0, 0, 0.17 * high, 0.12 * high), (-0.15 * high, 0, 0.02 * high, 0.27 * high, 0.2 * high), (0.0, 0, 0.1 * high, 0.29 * high, 0.2 * high),
                           (0.08 * high, 0, 0.18 * high, 0.31 * high, 0.14 * high)], sides=24, folds=wave)
            for s in (-1, 1):
                limb(b, [((0.0, -0.43 * high, -0.19 * high), 0.035 * high), ((s * 0.13 * high, -0.41 * high, -0.23 * high), 0.03 * high), ((s * 0.19 * high, -0.36 * high, -0.32 * high), 0.012 * high)], sides=6)


def hair(b, at, high, long=0.0, bun=False, turn=(0, 0, 0)):
    """Around the head and down the back. long: how far below the chin"""
    strands = lambda a, z: 0.05 * math.sin(15 * a + 5 * z / high)
    with b.put(at, turn):
        cap = [(-0.02, 0.0, 0.17, 0.37, 0.33), (0.14, 0, 0.1, 0.4, 0.41), (0.3, 0, 0.05, 0.38, 0.45), (0.44, 0, 0.05, 0.26, 0.32), (0.545, 0, 0.05, 0.05, 0.06)]
        sleeve(b, [tuple(v * high for v in row) for row in cap], sides=22, many=6, folds=strands)
        if long:
            low = -0.5 - long
            back = [(low, 0, 0.36, 0.12, 0.06), (low + 0.2, 0, 0.35, 0.34, 0.14), (-0.45, 0, 0.27, 0.4, 0.2), (-0.1, 0, 0.21, 0.41, 0.3), (0.2, 0, 0.13, 0.38, 0.36)]
            sleeve(b, [tuple(v * high for v in row) for row in back], sides=22, many=7, folds=lambda a, z: 0.06 * math.sin(11 * a + 7 * z / high))
        if bun:
            b.ball(0.2 * high, b.main, (0, 0.52 * high, 0.12 * high), sides=12)
            sleeve(b, [tuple(v * high for v in row) for row in ((-0.42, 0, 0.2, 0.2, 0.14), (-0.2, 0, 0.22, 0.33, 0.24), (0.05, 0, 0.16, 0.37, 0.33))], sides=24, many=5, folds=strands)


def crown(b, at, r, high, look):
    b.turned([(r, 0), (1.06 * r, 0.02 * high), (1.04 * r, 0.42 * high), (0.97 * r, 0.42 * high), (0.95 * r, 0)], look, at, sides=20, squash=1.12)
    for n in range(8):
        a = 2 * math.pi * n / 8 - math.pi / 2
        spot = at[0] + 1.02 * r * math.cos(a), at[1] + 1.02 * 1.12 * r * math.sin(a), at[2] + 0.36 * high
        with b.put(spot, (0, 0, math.degrees(a) + 90)):
            b.plate([(-0.24 * r, 0), (0.24 * r, 0), (0.1 * r, 0.36 * high), (0, 0.64 * high), (-0.1 * r, 0.36 * high)], 0.09 * r, look, rim=look)
        b.ball(0.075 * r, look, (spot[0], spot[1], spot[2] + 0.66 * high), sides=6)


def cloak(b, H, top, low, wide, back=0.075, look=None):
    """It lies on the shoulders and falls behind: a thin body, bent around the back"""
    rows = [(low, 0, 0, wide, 0.012 * H), (low + 0.5 * (top - low), 0, 0, 0.86 * wide, 0.012 * H), (top - 0.05 * H, 0, 0, 0.8 * wide, 0.014 * H), (top, 0, 0, 0.5 * wide, 0.012 * H)]
    first = lambda x, y, z: (x, y + back * H * (1 + 0.5 * (top - z) / (top - low)) - 0.62 * x * x / wide * (1.0 if z > low + 0.6 * (top - low) else 0.75) + 0.016 * H * min(1.0, 1.5 * (top - z) / (top - low)) * math.sin(34 * x / wide / 2.6), z)
    with b.bent(first):
        sleeve(b, rows, look, sides=32, many=6)


def robe(b, H, low=0.0, hip=0.115, waist=0.078, chest=0.105, bust=0.0, hem=0.17, folds=11, high=0.84):
    """A gown from the ground to the shoulders"""
    rows = [(low, 0, 0.01, hem, 0.85 * hem), (0.12, 0, 0.005, 0.9 * hem, 0.78 * hem), (0.3, 0, 0.0, 0.8 * hem, 0.67 * hem), (0.5, 0, 0.0, hip, 0.8 * hip), (0.62, 0, 0.0, waist, 0.8 * waist), (0.72, 0, -0.006 - bust, chest, 0.72 * chest + bust),
            (0.79, 0, 0.0, 1.05 * chest, 0.62 * chest), (high, 0, 0.004, 0.55 * chest, 0.42 * chest), (high + 0.012, 0, 0.004, 0.035, 0.035)]
    below = pleats(folds, 0.085, 0.0, 0.6 * H)
    above = lambda a, z: 0.022 * math.sin(13 * a) * max(0.0, 1 - abs(z / H - 0.68) / 0.08)
    sleeve(b, [tuple(v * H for v in row) for row in rows], sides=36, many=15, folds=lambda a, z: below(a, z) + above(a, z))


def belt(b, H, z, wide, look, high=0.018):
    b.turned([(wide * H, (z - high / 2) * H), (1.05 * wide * H, z * H), (wide * H, (z + high / 2) * H)], look, sides=24, squash=0.84)


def neck(b, H, y=0.0):
    limb(b, [((0, 0.006 * H, 0.82 * H), 0.034 * H), ((0, y * H, 0.89 * H), 0.03 * H)], sides=12)


def shoulders(b, H, wide, thick):
    """From arm to arm, or they look put on"""
    limb(b, [((-wide * H, 0.004 * H, 0.778 * H), thick * H), ((-0.5 * wide * H, 0.004 * H, 0.806 * H), 0.9 * thick * H), ((0, 0.004 * H, 0.818 * H), 0.9 * thick * H), ((0.5 * wide * H, 0.004 * H, 0.806 * H), 0.9 * thick * H),
             ((wide * H, 0.004 * H, 0.778 * H), thick * H)], sides=16)


def hand(b, at, to, size, look=None):
    """A closed one: fingers around what it holds. to: where its fingers point"""
    b.ball(0.85 * size, look, at, sides=7, tall=1.1)
    with b.put(at, axes=b.towards(to)):
        for n in range(4):
            b.ball(0.36 * size, look, (0.62 * size * (n - 1.5) / 1.5, 0, 0.72 * size), sides=5)


SIZE = (0.95, 0.95, 2.6)
MORE = {"group": "structures", "top": None}


@shape("knight statue", said("knight") + r"|(?:(?<=stone )|(?<=marble )|(?<=bronze )|(?<=granite ))knights?", SIZE, "limestone", "", "", **MORE)
def knight(b, w, d, h):
    """In plate, with a closed helmet, his hands on the pommel of the sword that stands before him"""
    z = pedestal(b, w, d, 0.2 * h)
    in_plate(b, h - z, (0, 0.02 * w, z))


def in_plate(b, H, at, cape=True):
    """The knight alone, H high"""
    m = lambda *p: tuple(v * H for v in p)
    r = lambda path: [(m(*p), t * H) for p, t in path]
    with b.put(at):
        for s in (-1, 1):
            limb(b, r([((s * 0.058, 0.005, 0.5), 0.062), ((s * 0.072, -0.004, 0.29), 0.043)]), sides=14)
            limb(b, r([((s * 0.072, -0.002, 0.27), 0.04), ((s * 0.077, 0.012, 0.2), 0.045), ((s * 0.08, 0.012, 0.06), 0.028)]), sides=14)
            b.ball(0.05 * H, b.trim, m(s * 0.072, -0.012, 0.285), sides=12, tall=1.05)  # his knees
            with b.put(m(s * 0.072, -0.012, 0.285), (90, 0, 0)):
                b.turned([(0.052 * H, -0.004 * H), (0.056 * H, 0.0), (0.052 * H, 0.004 * H)], b.trim, sides=14)
            with b.put(m(s * 0.083, 0.02, 0.0), (0, 0, s * 14)):  # shoes of plates
                with b.bent(lambda x, y, q: (x * (1 - 0.35 * max(0.0, -y / (0.13 * H)) ** 2), y, q * (1 - 0.55 * max(0.0, -y / (0.13 * H))))):
                    for n in range(5):
                        b.block((0.072 - 0.002 * n) * H, 0.036 * H, (0.056 - 0.003 * n) * H, b.main, m(0, 0.022 - 0.031 * n, 0), edge=0.012 * H)
        for n in range(3):  # a skirt of hoops, and a plate on each thigh
            a, c = 0.108 + 0.006 * n, 0.545 - 0.03 * n
            b.turned([(a * H, (c - 0.034) * H), ((a + 0.004) * H, (c - 0.03) * H), ((a - 0.006) * H, c * H)], b.main, sides=26, squash=0.82, low=b.main)
        for s in (-1, 1):
            with b.put(m(s * 0.066, -0.082, 0.5), (-7, 0, 0)):
                b.plate([(-0.042 * H, 0), (-0.034 * H, -0.09 * H), (0, -0.115 * H), (0.034 * H, -0.09 * H), (0.042 * H, 0)], 0.016 * H, b.trim, rim=b.main)
        body = [(0.53, 0, 0.0, 0.1, 0.082), (0.58, 0, 0.0, 0.088, 0.074), (0.61, 0, 0.0, 0.086, 0.073), (0.68, 0, -0.008, 0.108, 0.092), (0.75, 0, -0.008, 0.122, 0.096), (0.8, 0, 0.0, 0.112, 0.078), (0.835, 0, 0.004, 0.062, 0.05), (0.85, 0, 0.004, 0.045, 0.042)]
        ridge = lambda a, q: 0.06 * math.exp(-((a + math.pi / 2) / 0.16) ** 2) * (1 if q > 0.6 * H else 0.3)  # the edge down the middle of the breast
        sleeve(b, [m(*row) for row in body], sides=26, many=12, folds=ridge)
        belt(b, H, 0.595, 0.09, b.trim, 0.016)
        for s in (-1, 1):  # his arms meet before him
            top, elbow, wrist = (s * 0.142, 0.005, 0.785), (s * 0.168, -0.035, 0.635), (s * 0.05, -0.148, 0.575)
            limb(b, r([(top, 0.043), (elbow, 0.036)]), sides=12)
            limb(b, r([(elbow, 0.036), (wrist, 0.026)]), sides=12)
            b.ball(0.044 * H, b.trim, m(*elbow), sides=12)
            for n in range(4):  # plates on the shoulder
                with b.put(m(s * (0.134 + 0.005 * n), 0.002, 0.8 - 0.024 * n), (0, s * (16 + 3 * n), 0)):
                    b.ball((0.066 - 0.0045 * n) * H, b.main if n % 2 == 0 else b.trim, sides=12, tall=0.8, part=(0.0, 0.5))
            cuff = tuple(0.62 * a + 0.38 * c for a, c in zip(wrist, elbow))
            with b.put(m(*wrist), axes=b.towards(tuple(a - c for a, c in zip(cuff, wrist)))):
                b.turned([(0.027 * H, 0), (0.044 * H, 0.055 * H), (0.04 * H, 0.055 * H)], b.trim, sides=12)
        hand(b, m(0.018, -0.165, 0.56), (-1, -0.3, 0), 0.034 * H, b.main)
        hand(b, m(-0.016, -0.17, 0.585), (1, -0.3, 0), 0.034 * H, b.main)
        with b.put(m(0, -0.165, 0)):  # the sword, its point on the ground
            b.ball(0.024 * H, b.trim, m(0, 0, 0.61), sides=12)
            b.rod([m(0, 0, 0.47), m(0, 0, 0.6)], 0.026 * H, b.trim, sides=8)
            b.block(0.19 * H, 0.026 * H, 0.022 * H, b.trim, m(0, 0, 0.455), edge=0.006 * H)
            for s in (-1, 1):
                b.ball(0.017 * H, b.trim, m(s * 0.095, 0, 0.466), sides=9)
            half = 0.028 * H
            for s in (0, 180):
                with b.put((0, 0, 0), (0, 0, s)):  # a blade with an edge on both sides
                    for t in (-1, 1):
                        b.quad(b.field(half, 0.46 * H, b.main), [((0, -0.009 * H, 0.03 * H), (t * 0.3, -1, 0), (0, 0)), ((t * 0.8 * half, 0, 0.03 * H), (t * 0.3, -1, 0), (half, 0)), ((t * half, 0, 0.455 * H), (t * 0.3, -1, 0), (half, 0.43 * H)),
                                                                        ((0, -0.009 * H, 0.455 * H), (t * 0.3, -1, 0), (0, 0.43 * H))])
                        b.face(b.field(half, 0.05 * H, b.main), [((0, -0.009 * H, 0.03 * H), (t * 0.3, -1, 0), (0, 0.03 * H)), ((t * 0.8 * half, 0, 0.03 * H), (t * 0.3, -1, 0), (half, 0.03 * H)), ((0, 0, -0.004 * H), (t * 0.3, -1, 0), (0, 0))])
        # the helmet: closed, with a slit to see through, holes to breathe, and a ridge
        with b.put(m(0, -0.006, 0.0)):
            b.turned([(0.062 * H, 0.826 * H), (0.06 * H, 0.845 * H), (0.048 * H, 0.868 * H)], b.trim, sides=20, squash=1.05)
            bowl = [(0.862, 0, -0.004, 0.044, 0.05), (0.885, 0, -0.008, 0.054, 0.066), (0.915, 0, -0.008, 0.058, 0.073), (0.945, 0, 0.0, 0.059, 0.069), (0.975, 0, 0.004, 0.05, 0.057), (0.992, 0, 0.006, 0.03, 0.036), (1.0, 0, 0.006, 0.008, 0.01)]
            beak = lambda a, q: 0.2 * math.exp(-((a + math.pi / 2) / 0.3) ** 2) * math.exp(-((q / H - 0.905) / 0.03) ** 2)
            sleeve(b, [m(*row) for row in bowl], sides=24, many=11, folds=beak)
            crest = [(0.075 * math.cos(math.radians(a)), 0.95 + 0.062 * math.sin(math.radians(a))) for a in range(15, 171, 15)]
            b.rod([m(0, -y, q) for y, q in crest], 0.013 * H, b.trim, sides=6)
            for s in (-1, 1):
                dark = b.look("jet")
                with b.put(m(s * 0.031, -0.0635, 0.9365), (0, 0, s * 26)):
                    b.block(0.044 * H, 0.012 * H, 0.0075 * H, dark, edge=0)
                b.ball(0.014 * H, b.trim, m(s * 0.0595, 0.0, 0.925), sides=9)
                for n in range(6):
                    with b.put(m(s * (0.017 + 0.013 * (n % 3)), -0.0865 + 0.0115 * (n % 3), 0.905 - 0.015 * (n // 3)), (0, 0, s * 38)):
                        b.block(0.005 * H, 0.012 * H, 0.006 * H, dark, edge=0)
            b.block(0.012 * H, 0.012 * H, 0.05 * H, b.trim, m(0, -0.071, 0.925), edge=0)
        if cape:
            cloak(b, H, 0.83 * H, 0.03 * H, 0.17 * H, 0.085)


def lord(b, w, d, h, wife=False):
    z = pedestal(b, w, d, 0.2 * h)
    H = h - z
    m = lambda *p: tuple(v * H for v in p)
    r = lambda path: [(m(*p), t * H) for p, t in path]
    with b.put((0, 0.02 * w, z)):
        if wife:
            robe(b, H, hem=0.175, waist=0.066, chest=0.09, bust=0.012, folds=12)
        else:
            robe(b, H, hem=0.155, waist=0.092, chest=0.122, folds=9)
        belt(b, H, 0.605, 0.074 if wife else 0.1, b.trim, 0.024)
        b.rod([m(0.0, -0.078 if wife else -0.095, 0.6), m(0.006, -0.105, 0.5), m(0.01, -0.125, 0.36)], 0.02 * H, b.trim, sides=8)
        neck(b, H, -0.004)
        wide = 0.1 if wife else 0.128
        shoulders(b, H, wide, 0.034 if wife else 0.043)
        for s, elbow, wrist in ((-1, (-wide - 0.05, -0.03, 0.645), (-0.135, -0.14, 0.66)), (1, (wide + 0.045, -0.02, 0.635), (0.1, -0.135, 0.625))):
            top = (s * wide, 0.004, 0.782)
            limb(b, r([(top, 0.038 if wife else 0.047), (elbow, 0.034 if wife else 0.04), (wrist, 0.03)]), sides=12)
            hand(b, m(*(a + 0.22 * (a - c) for a, c in zip(wrist, elbow))), (-s, -0.4, 0.2), (0.026 if wife else 0.03) * H)
        tip = (-0.127, -0.166, 0.0)
        b.rod([m(tip[0], tip[1], 0.5), m(tip[0], tip[1], 0.9)], 0.02 * H, b.trim, sides=8)  # the scepter
        b.turned([(0.012 * H, 0.88 * H), (0.03 * H, 0.9 * H), (0.012 * H, 0.915 * H), (0.034 * H, 0.945 * H), (0.012 * H, 0.98 * H), (0, 0.985 * H)], b.trim, m(tip[0], tip[1], 0), sides=10)
        b.ball(0.016 * H, b.trim, m(tip[0], tip[1], 0.5), sides=9)
        orb = (0.088, -0.17, 0.665)
        b.ball(0.036 * H, b.trim, m(*orb), sides=14)
        b.ring(0.037 * H, 0.008 * H, b.main, m(*orb), many=16, sides=5)
        b.block(0.009 * H, 0.009 * H, 0.05 * H, b.trim, m(orb[0], orb[1], orb[2] + 0.034), edge=0)
        b.block(0.032 * H, 0.009 * H, 0.009 * H, b.trim, m(orb[0], orb[1], orb[2] + 0.058), edge=0)
        middle, high = m(0, -0.012, 0.922), 0.13 * H
        head(b, middle, high, beard=not wife)
        hair(b, middle, high, 1.0 if wife else 0.35)
        crown(b, (0, middle[1] + 0.045 * high, middle[2] + 0.25 * high), 0.4 * high, 0.075 * H if not wife else 0.06 * H, b.trim)
        cloak(b, H, 0.845 * H, 0.0, (0.165 if wife else 0.19) * H, 0.08)
        if not wife:  # fur on his shoulders
            around = [math.radians(a) for a in range(-62, 243, 38)]
            with b.rough(0.006 * H, 0.03 * H, 4):
                limb(b, [(m(0.098 * math.cos(a), 0.004 + 0.068 * math.sin(a), 0.828 - 0.028 * abs(math.cos(a)) - (0.05 if math.sin(a) < -0.7 else 0.0)), (0.03 if math.sin(a) > -0.7 else 0.022) * H) for a in around], sides=12)


@shape("king statue", said("king"), SIZE, "limestone", "", "", **MORE)
def king(b, w, d, h):
    """Crowned, with a beard, his scepter and the orb"""
    lord(b, w, d, h)


@shape("queen statue", said("queen"), SIZE, "white marble", "", "", **MORE)
def queen(b, w, d, h):
    lord(b, w, d, h, wife=True)


def lady(b, w, d, h, jug):
    z = pedestal(b, w, d, 0.2 * h)
    H = h - z
    m = lambda *p: tuple(v * H for v in p)
    r = lambda path: [(m(*p), t * H) for p, t in path]
    with b.put((0, 0, z)):
        robe(b, H, hem=0.155, waist=0.066, chest=0.09, bust=0.012, folds=12)
        belt(b, H, 0.625, 0.071, b.trim)
        neck(b, H, -0.004)
        shoulder = lambda s: (s * 0.098, 0.004, 0.775)
        shoulders(b, H, 0.098, 0.032)
        if jug:  # it stands on her shoulder, one hand under it and one beside it
            limb(b, r([(shoulder(1), 0.032), ((0.185, -0.045, 0.715), 0.028), ((0.2, -0.05, 0.83), 0.02)]), sides=12)
            hand(b, m(0.192, -0.045, 0.862), (-0.7, 0.4, 0.6), 0.024 * H)
            limb(b, r([(shoulder(-1), 0.034), ((-0.165, -0.02, 0.65), 0.029), ((-0.09, -0.085, 0.585), 0.021)]), sides=12)
            hand(b, m(-0.075, -0.092, 0.575), (1, -0.1, -0.3), 0.024 * H)
            with b.put(m(0.112, 0.012, 0.802), (0, 14, 0)), b.put(axes=((0.9, 0, 0), (0, 0.9, 0), (0, 0, 0.9))):
                b.turned([(q * H, p * H) for q, p in ((0, 0), (0.034, 0), (0.038, 0.01), (0.062, 0.05), (0.068, 0.085), (0.056, 0.125), (0.03, 0.15), (0.026, 0.168), (0.04, 0.188), (0.033, 0.188), (0.02, 0.168), (0, 0.16))], b.trim, sides=18)
                b.rod([m(0.028, 0, 0.17), m(0.075, 0, 0.165), m(0.088, 0, 0.13), m(0.062, 0, 0.098)], 0.013 * H, b.trim, sides=7)
        else:  # her hands lie in one another before her
            for s in (-1, 1):
                limb(b, r([(shoulder(s), 0.034), ((s * 0.15, -0.015, 0.645), 0.029), ((s * 0.03, -0.1, 0.59), 0.021)]), sides=12)
                hand(b, m(s * 0.012, -0.108, 0.587 + 0.008 * s), (-s, -0.2, -0.1), 0.024 * H)
        turn = (0, -5, 0) if jug else (6, 0, 0)
        middle, high = m(-0.012 if jug else 0, -0.012, 0.922), 0.125 * H
        head(b, middle, high, turn=turn)
        hair(b, middle, high, bun=True, turn=turn)


@shape("jug bearer", r"(?:jug|water|pitcher|amphora) (?:bearer|carrier)s?(?: statues?)?",
       SIZE, "white marble", "", "", **MORE)
def jug_bearer(b, w, d, h):
    """She carries it on her shoulder"""
    lady(b, w, d, h, True)


@shape("woman statue", said("woman"), SIZE, "white marble", "", "", **MORE)
def woman(b, w, d, h):
    """In a gown, her hands before her"""
    lady(b, w, d, h, False)


@shape("angel statue", said("angel") + r"|(?:(?<=stone )|(?<=marble )|(?<=bronze )|(?<=granite ))angels?|weeping angels?", (1.35, 0.95, 2.75), "white marble", "", "", **MORE)
def angel(b, w, d, h):
    """It prays with bowed head, and its wings stand behind it"""
    side = 0.95 / 1.35 * w
    z = pedestal(b, side, d, 0.19 * h)
    H = (h - z) / 1.06  # the wings are higher than the head
    m = lambda *p: tuple(v * H for v in p)
    r = lambda path: [(m(*p), t * H) for p, t in path]
    with b.put((0, -0.05 * d, z)):
        robe(b, H, hem=0.16, waist=0.072, chest=0.096, bust=0.006, folds=12)
        belt(b, H, 0.625, 0.078, b.trim)
        neck(b, H, -0.012)
        shoulders(b, H, 0.104, 0.034)
        for s in (-1, 1):
            limb(b, r([((s * 0.104, 0.004, 0.775), 0.034), ((s * 0.14, -0.05, 0.64), 0.033), ((s * 0.02, -0.135, 0.71), 0.022)]), sides=12)
            with b.put(m(s * 0.0115, -0.145, 0.715), (14, s * 3, 0)):  # hands laid together
                sleeve(b, [m(*row) for row in ((0.0, 0, 0, 0.011, 0.02), (0.035, 0, 0, 0.012, 0.025), (0.06, 0, 0, 0.01, 0.022), (0.09, 0, 0, 0.007, 0.013), (0.098, 0, 0, 0.003, 0.005))], sides=10, many=7)
        turn = (14, 0, 0)
        middle, high = m(0, -0.03, 0.918), 0.125 * H
        head(b, middle, high, turn=turn)
        hair(b, middle, high, 0.75, turn=turn)
        reach = 0.5 * w / H
        for s in (-1, 1):  # each wing: three rows of feathers on an arched bone
            bone = [(0.03, 0.7), (0.07, 0.82), (0.13, 0.94), (0.2, 1.02), (0.265, 1.02), (reach - 0.03, 0.93)]
            along = lambda t: between([(n / (len(bone) - 1), *p) for n, p in enumerate(bone)], t)
            for row, (many, long, wide, back) in enumerate(((10, 0.78, 0.05, 0.118), (9, 0.44, 0.048, 0.104), (8, 0.22, 0.046, 0.09))):
                for n in range(many):
                    t = (n + 0.5) / many
                    x, q = along(t)
                    far = long * (0.55 + 0.45 * math.sin(math.pi * (0.1 + 0.62 * t)))
                    lean = -2 + 7 * t + 2 * row
                    with b.put(m(s * x, back + 0.05 * math.sin(math.pi * t) + 0.0025 * (n % 2), q), (0, -s * lean, s * 14)):
                        half = wide / 2 * (1.35 if row == 0 else 1.2)
                        b.plate([(a * H, c * H) for a, c in ((-0.6 * half, 0.0), (-half, -0.3 * far), (-half, -0.8 * far), (-0.5 * half, -0.96 * far), (0, -far), (0.5 * half, -0.96 * far), (half, -0.8 * far), (half, -0.3 * far), (0.6 * half, 0.0))], 0.009 * H, b.main, rim=b.main)
                        b.block(0.007 * H, 0.006 * H, 0.85 * far * H, b.main, m(0, -0.005, -0.9 * far), edge=0, without=("back", "bottom", "top"))
            limb(b, [(m(s * x, 0.085 + 0.05 * math.sin(math.pi * n / (len(bone) - 1)), q), (0.032 - 0.0035 * n) * H) for n, (x, q) in enumerate(bone)], sides=10)


@shape("lion statue", said("lion") + r"|(?:(?<=stone )|(?<=marble )|(?<=bronze )|(?<=granite ))lions?", (0.8, 1.35, 1.75), "limestone", "", "", **MORE)
def lion(b, w, d, h):
    """It sits upright and looks ahead"""
    z = pedestal(b, w, d, 0.24 * h)
    H = h - z
    m = lambda *p: tuple(v * H for v in p)
    r = lambda path: [(m(*p), t * H) for p, t in path]
    long = d / H  # about 1
    with b.put((0, 0, z)):
        back = [((0, 0.3 * long, 0.19), 0.17), ((0, 0.2 * long, 0.33), 0.175), ((0, 0.05 * long, 0.5), 0.165), ((0, -0.07 * long, 0.64), 0.16)]
        limb(b, r(back), sides=20)
        for s in (-1, 1):
            b.ball(0.17 * H, b.main, m(s * 0.12, 0.2 * long, 0.18), sides=16, tall=1.05)  # its haunches
            limb(b, r([((s * 0.16, 0.13 * long, 0.06), 0.06), ((s * 0.17, 0.0, 0.045), 0.05)]), sides=12)
            limb(b, r([((s * 0.11, -0.1 * long, 0.55), 0.09), ((s * 0.115, -0.2 * long, 0.33), 0.064), ((s * 0.115, -0.22 * long, 0.07), 0.048)]), sides=14)
            for y, x in ((-0.26 * long, 0.115), (-0.05 * long, 0.175)):  # paws with toes
                with b.bent(lambda p, q, t: (p, q, max(0.0, t))):
                    b.ball(0.068 * H, b.main, m(s * x, y, 0.035), sides=12, tall=0.75)
                    for n in range(4):
                        b.ball(0.026 * H, b.main, m(s * x + (n - 1.5) * 0.032, y - 0.052, 0.024), sides=6)
        tail = [(0.05, 0.43 * long, 0.05), (0.17, 0.46 * long, 0.035), (0.27, 0.36 * long, 0.035), (0.3, 0.2 * long, 0.035), (0.29, 0.08 * long, 0.04)]
        limb(b, r([(p, 0.027) for p in tail]), sides=8)
        b.ball(0.05 * H, b.main, m(0.285, 0.05 * long, 0.045), sides=10, tall=0.8)
        front = -0.17 * long
        with b.put(m(0, front + 0.05, 0.8)):  # its head, and around it the mane in three rows of locks
            for row, (far, thick, y, many) in enumerate(((0.25, 0.058, 0.12, 15), (0.215, 0.054, 0.04, 14), (0.17, 0.046, -0.035, 12))):
                for n in range(many):
                    a = 2 * math.pi * (n + 0.5 * (row % 2)) / many + math.pi / 2
                    low, c, q = max(0.0, -math.sin(a)), 0.92 * math.cos(a), math.sin(a)
                    curl = 0.03 * (1 if n % 2 else -1)
                    limb(b, r([((0.45 * far * c, y - 0.015, 0.45 * far * q), 1.15 * thick), ((0.85 * far * c, y - 0.012, 0.85 * far * q * (1 + 0.2 * low)), thick),
                               ((1.06 * far * c + curl * q, y + 0.02, far * q * (1.0 + 0.6 * low) - 0.055), 0.2 * thick)]), sides=6, steps=1, ends=(1.0,))
            b.ball(0.15 * H, b.main, m(0, 0.05, 0.01), sides=14)
            for row, (q, many) in enumerate(((0.13, 5), (0.03, 6), (-0.07, 7))):  # and falls down behind
                for n in range(many):
                    a = math.radians(-72 + 144 * (n + 0.5) / many)
                    c, y = math.sin(a), math.cos(a)
                    limb(b, r([((0.11 * c, 0.05 + 0.1 * y, q), 0.055), ((0.17 * c, 0.06 + 0.16 * y, q - 0.07), 0.05), ((0.18 * c + 0.02 * (-1) ** n, 0.07 + 0.17 * y, q - 0.19), 0.01)]), sides=6, steps=1, ends=(1.0,))
            b.ball(0.12 * H, b.main, m(0, -0.045, 0.02), sides=20, tall=1.05)
            with b.put(m(0, -0.09, -0.012), (90, 0, 0)):  # its snout, broad and square
                sleeve(b, [m(*row) for row in ((-0.02, 0, 0, 0.09, 0.075), (0.06, 0, -0.004, 0.072, 0.062), (0.13, 0, -0.006, 0.064, 0.054), (0.155, 0, -0.006, 0.045, 0.04), (0.162, 0, -0.006, 0.015, 0.015))], sides=20, many=9)
            for s in (-1, 1):
                b.ball(0.04 * H, b.main, m(s * 0.031, -0.218, -0.034), sides=12, tall=0.85)  # where its whiskers grow
            limb(b, r([((0, -0.12, -0.085), 0.045), ((0, -0.205, -0.082), 0.032)]), sides=12)  # its chin
            b.block(0.1 * H, 0.05 * H, 0.006 * H, b.look("jet"), m(0, -0.215, -0.0665), edge=0)
            limb(b, r([((0, -0.13, 0.075), 0.045), ((0, -0.185, 0.048), 0.036), ((0, -0.235, 0.024), 0.03)]), sides=12)  # the back of its nose
            b.plate([(p * H, q * H) for p, q in ((0, -0.026), (0.036, 0.008), (0.028, 0.022), (-0.028, 0.022), (-0.036, 0.008))], 0.02 * H, b.trim, m(0, -0.26, 0.012), (-12, 0, 0), rim=b.trim)
            for s in (-1, 1):
                limb(b, r([((s * 0.028, -0.158, 0.085), 0.022), ((s * 0.062, -0.15, 0.1), 0.02), ((s * 0.095, -0.115, 0.082), 0.014)]), sides=8)  # its brows
                b.ball(0.02 * H, b.main, m(s * 0.058, -0.148, 0.062), sides=10)
                b.ball(0.0085 * H, b.look("jet"), m(s * 0.058, -0.1645, 0.062), sides=7)
                with b.put(m(s * 0.112, -0.03, 0.135), (0, s * 30, 0)):
                    b.ball(0.046 * H, b.main, sides=10, tall=1.15)
                    b.ball(0.029 * H, b.trim, m(0, -0.026, 0.004), sides=8)


import beasts  # noqa: E402,F401  a horse, a unicorn and a dolphin. Here and not in recipes.py: whoever opens this file first would find them without what they need of it
