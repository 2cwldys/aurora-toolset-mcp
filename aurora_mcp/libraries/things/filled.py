"""What is in a bucket, a bowl, a pot or a basket: "a bucket of water" was a bucket made of water, and of "a bowl of soup" the soup was left over. The words for it, and how it looks from above: a surface, or a
heap that rises over the rim. Of a closed barrel or sack only the name tells it, see maker.HOLDS"""
import math
import random
import re

import furniture

FLUIDS = {"water": (r"(?:holy |fresh |cold |hot |clean |clear )?water", "water"), "dirty": (r"(?:dirty|muddy|soapy) water|mud", "dark brown goo"), "milk": (r"milk|cream", "white wax"), "blood": (r"blood", "dark red goo"),
          "wine": (r"(?:red )?wine|punch|mead", "dark red water"), "beer": (r"beer|ale|cider", "white wax"), "oil": (r"oil|honey", "dark yellow wax"), "tea": (r"tea|coffee|potion", "dark brown water"),
          "soup": (r"(?:[a-z]+ )?(?:soup|broth)", "dark orange goo"), "stew": (r"(?:[a-z]+ )?(?:stew|goulash|gravy)", "brown goo"), "porridge": (r"porridge|gruel|oatmeal|dough", "beige wax"), "slime": (r"slime|goo|poison|acid", "green goo"),
          "paint": (r"paint|tar|pitch|ink", "black wax")}
# {what: (words, how large each is in meters, its looks, how high for its width)}. What has no size is one heap
PIECES = {"apples": (r"apples?", 0.038, ("red wax", "dark red wax", "yellow wax"), 0.95), "pears": (r"pears?", 0.038, ("light green wax", "yellow wax"), 1.25), "oranges": (r"oranges?|peaches|apricots", 0.038, ("orange wax",), 1.0),
          "lemons": (r"lemons?", 0.032, ("yellow wax",), 1.2), "plums": (r"plums?|figs?|olives?", 0.024, ("purple wax", "dark purple wax"), 1.1), "berries": (r"(?:[a-z]*berries|cherries|grapes)", 0.014, ("dark red wax", "purple wax"), 1.0),
          "fruit": (r"(?:fresh |ripe )?fruits?", 0.038, ("red wax", "yellow wax", "orange wax", "light green wax"), 1.0), "eggs": (r"eggs?", 0.027, ("white wax", "beige wax"), 1.3), "nuts": (r"(?:[a-z]*nuts|acorns)", 0.016, ("brown wood", "light brown wood"), 1.0),
          "potatoes": (r"potatoes|turnips|onions|beets|radishes", 0.035, ("light brown wax", "beige wax"), 0.8), "vegetables": (r"vegetables?|cabbages?|pumpkins?|tomatoes|carrots?", 0.045, ("green leaves", "orange wax", "red wax"), 0.9),
          "mushrooms": (r"mushrooms?|toadstools?", 0.026, ("beige wax", "brown wax"), 0.7), "bread": (r"(?:fresh )?(?:breads?|loaves|rolls|buns|cakes?|pastries|cookies)", 0.06, ("light brown leather", "brown leather"), 0.7), "cheese": (r"cheeses?", 0.07, ("yellow wax", "red wax"), 0.6),
          "fish": (r"(?:fresh )?(?:fish(?:es)?|herrings?|trout|eels?)", 0, ("white wax", "light gray wax"), 0), "flowers": (r"(?:wild ?|fresh )?(?:flowers|roses|lilies|tulips|daisies)", 0, ("red wax", "yellow wax", "purple wax", "white wax"), 0),
          "gems": (r"gems|jewels|pearls|crystals", 0.017, ("ruby", "sapphire", "emerald"), 0.9), "coins": (r"(?:gold |silver |copper )?coins|gold", 0.018, ("gold",), 0.25), "bones": (r"bones|skulls|teeth", 0.03, ("bone",), 0.8),
          "meat": (r"meat|sausages?|ham|chicken", 0.05, ("dark red leather", "brown leather"), 0.6), "food": (r"food", 0.045, ("light brown leather", "red wax", "yellow wax", "green leaves"), 0.8), "coal": (r"coals?|charcoal|ore|stones|rocks|pebbles", 0.032, ("dark gray stone", "black stone"), 0.7),
          "laundry": (r"(?:dirty |clean |fresh )?(?:laundry|linen|washing|clothes|rags|towels|cloth)", 0, ("white cloth",), 0), "herbs": (r"(?:dried |fresh |healing )?(?:herbs|leaves|hay|moss)", 0, ("green leaves",), 0), "wool": (r"wool|yarn|feathers|cotton", 0.05, ("white linen", "beige linen"), 0.9),
          "grain": (r"grain|wheat|corn|oats|barley|rice|beans|seeds|sand|sawdust|spices?", 0, ("dark yellow wax",), 0), "flour": (r"flour|salt|sugar|snow|ash(?:es)?", 0, ("white linen",), 0)}
WITHIN = r"(?:(?:that (?:is|are) )?(?:(?:half |brim-?)?full of|filled with|full with|holding|containing)|of|with)"
CONTENT = "|".join((*(said for said, _ in FLUIDS.values()), *(row[0] for row in PIECES.values())))
SAID = re.compile(rf"(?<![\w'’-])(?P<vessel>{furniture.VESSEL})\s+(?P<how>{WITHIN})\s+(?:(?:some|a few|many)\s+)?(?P<its>(?:(?:red|green|white|yellow|golden|steaming|hot|cold|sweet|ripe|fresh|thick|thin|old) )*(?:{CONTENT})(?:(?:,| and|, and) (?:{CONTENT}))*)(?![\w'’-])", re.I)
NO_FLUID = re.compile(r"baskets?|hampers?", re.I)


def kinds(its):
    """["apples", "pears"] of "apples and pears" """
    out = []
    for one in re.split(r"\s*(?:,|\band\b)\s*", its.lower()):
        out += [name for name, (said, *_) in (*FLUIDS.items(), *PIECES.items()) if one and re.fullmatch(rf"(?:(?:red|green|white|yellow|golden|steaming|hot|cold|sweet|ripe|fresh|thick|thin|old) )*(?:{said})", one)][:1]
    return out


def said_in(text):
    """The place in a text where a vessel with something in it is named, or None: a basket holds no water"""
    hit = SAID.search(str(text))
    return hit if hit and (them := kinds(hit["its"])) and not (NO_FLUID.fullmatch(hit["vessel"]) and them[0] in FLUIDS) else None


def into(b, r, z, h):
    """Fills a vessel. r: how wide it is inside at the height z where its contents end; h: how much higher they may rise in the middle"""
    them = [one for one in getattr(b, "goods", ()) if one in FLUIDS or one in PIECES]
    if not them:
        return False
    if them[0] in FLUIDS:
        look = b.look(FLUIDS[them[0]][1])
        if them[0] == "beer":  # with its foam
            b.turned([(r, z), (0.7 * r, z + 0.12 * r), (0, z + 0.16 * r)], look, sides=b.round(r))
        else:
            b.turned([(r, z - 0.01), (r, z)], look, high=look, sides=b.round(r))  # its top in one piece: around the middle its picture would be cut like a cake
        if them[0] in ("soup", "stew"):  # something swims in it
            chance = random.Random(4)
            for n in range(7):
                a, far = 2.4 * n, r * math.sqrt((n + 0.4) / 8)
                b.ball(chance.uniform(0.1, 0.17) * r, b.look(("orange wax", "light green wax", "beige wax", "brown leather")[n % 4]), (far * math.cos(a), far * math.sin(a), z), sides=6, tall=0.5)
        return True
    chance = random.Random(7)
    if them[0] == "flowers":
        green = b.look("green leaves")
        b.turned([(r, z), (0.6 * r, z + 0.3 * r), (0, z + 0.4 * r)], green, sides=b.round(r))
        for n in range(19):
            a, far = 2.4 * n, r * math.sqrt((n + 0.5) / 19)
            low, top = (0.6 * far * math.cos(a), 0.6 * far * math.sin(a), z), (1.05 * far * math.cos(a), 1.05 * far * math.sin(a), z + 1.05 * r * (1 - 0.45 * (far / r) ** 2) + chance.uniform(-0.1, 0.1) * r)
            b.rod([low, top], 0.05 * r, green, sides=3)
            b.turned([(0.05 * r, -0.08 * r), (0.21 * r, 0.05 * r), (0.12 * r, 0.09 * r), (0, 0.11 * r)], b.look(PIECES["flowers"][2][n % 4]), top, (chance.uniform(-25, 25), chance.uniform(-25, 25), 0), sides=8)
        return True
    if them[0] == "fish":
        b.turned([(r, z), (0.5 * r, z + 0.3 * r), (0, z + 0.36 * r)], b.look("light gray wax"), sides=b.round(r))
        for n in range(9):
            with b.put(((n % 3 - 1) * 0.5 * r, chance.uniform(-0.12, 0.12) * r, z + (0.12 + 0.2 * (n // 3)) * r + 0.12 * r * (n % 3 == 1)), (0, 0, chance.uniform(-28, 28) + 180 * (n % 2))):
                skin, long = b.look(PIECES["fish"][2][n % 2]), 0.85 * r
                b.turned([(0.02 * long, -0.95 * long), (0.2 * long, -0.6 * long), (0.27 * long, -0.1 * long), (0.08 * long, 0.75 * long)], skin, (0, 0, 0), (-90, 0, 0), sides=8, squash=0.7)
                b.plate([(-0.05 * long, 0), (0.05 * long, 0), (0.24 * long, 0.36 * long), (-0.24 * long, 0.36 * long)], 0.05 * long, skin, (0, 0.68 * long, 0), (-90, 0, 0))
                for s in (-1, 1):
                    b.ball(0.035 * long, b.look("jet"), (s * 0.12 * long, -0.72 * long, 0.07 * long), sides=5)
        return True
    rows = [PIECES[one] for one in them if one in PIECES]
    size = min(row[1] for row in rows)
    first = b.look(rows[0][2][0])
    if not size:  # one soft heap
        with b.rough(0.16 * r, 0.7 * r, 5):
            b.turned([(1.0 * r, z - 0.02 * h), (0.86 * r, z + 0.4 * h), (0.5 * r, z + 0.85 * h), (0, z + h)], first, sides=16)
        return True
    q = min(size, 0.34 * r)
    high = min(h, 0.6 * r)
    b.turned([(r, z - 0.3 * q), (0.7 * r, z + 0.5 * high - 0.4 * q), (0.35 * r, z + 0.85 * high - 0.4 * q), (0, z + high - 0.4 * q)], first, sides=b.round(r))  # below them, so that nobody looks between them
    many = min(64, max(5, round(0.95 * (r / q) ** 2)))
    for n in range(many):
        _, _, looks, tall = rows[n % len(rows)]
        a, far = 2.39996 * n, (r - 0.55 * q) * math.sqrt((n + 0.5) / many)
        at = far * math.cos(a), far * math.sin(a), z + high * (1 - (far / r) ** 2) + chance.uniform(-0.12, 0.12) * q
        with b.put(at, (chance.uniform(-24, 24), chance.uniform(-24, 24), chance.uniform(0, 90))):
            b.ball(q * chance.uniform(0.92, 1.05), b.look(looks[(n // len(rows) + n // 5) % len(looks)]), sides=8 if q > 0.02 else 6, tall=tall)
    return True
