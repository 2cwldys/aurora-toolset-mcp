"""Weapons and shields in colors of their own, and glowing ones, from words: "a black battleaxe with gold trim and a purplish red glow".
The shapes are the game's. Nearly all of them take their picture from one sheet with fields of steel, gold, wood, leather and stone, so every face tells
what it is made of, and a new sheet gives all of them a new look. A glow is a row in iprp_visualfx.2da and a small model for each kind of weapon."""
import colorsys
import functools
import io
import math
import re
from collections import Counter
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

import colors
import colortext
import footprint
import gfftree
import glb
import hakbox
import magic
import modelbox
import modeltext
import naming
import paintbox
import wardrobe
from module_check import load_gff
from nwn import gff
from terrain import found_file
from tilebook import base as game
from gamepictures import dds, glow, read_picture, shiny
from shelf import Maker, Thing, bench
from gear import FIELDS, SHEET, color_of, faces_of, opened, painted_nodes, shares, there

WOODS, GEMS, TRIMS = ("wood", "brown wood", "orange wood"), ("red", "green", "blue", "yellow"), ("gold", "gold ring", "copper", "copper ring")
SOFT = ("wrap", "braid", "marble", "black marble")
WOODEN = ("wdbqs", "wbwln", "wbwsh", "wbwxl", "wbwxh", "wblcl")  # what one sees first on these is wood: a black staff is of black wood
TWO_ENDS = ("wdbax", "wdbsw", "wdbma")  # their lower part is a blade, too
STONES = {"ruby": "ff1830", "emerald": "20e050", "sapphire": "2050ff", "topaz": "ffa020", "amethyst": "a040ff", "diamond": "e0f0ff"}
ELSEWHERE = r"\b(?:in|on|into|onto|against|from|at) (?:an?|the) (?:\w+ )?(?:stone|rock|boulder|wall|ground|floor|table|altar|rack|stand|display|case|chest|barrel|statue|tree|corner|house|shop)\b"
ROLES = {"runes": r"runes?|glyphs?|sigils?|symbols?|inscriptions?|letters", "gem": r"gem(?:stone)?s?|jewels?|rub(?:y|ies)|emeralds?|sapphires?|topaz(?:es)?|amethysts?|diamonds?|stones?|crystals?|orbs?", "blade": r"blades?|heads?|edges?|spikes?|tips?|limbs?",
         "trim": r"trims?|trimming|fittings?|feathers?|fletchings?|guards?|crossguards?|pommels?|bands?|details?|accents?|ornaments?|inlays?|hilts?|engravings?|rims?|bosses|boss",
         "grip": r"grips?|handles?|hafts?|shafts?|wraps?|wrapping"}
BASIS = {"main": "steel", "blade": "steel", "trim": "steel", "grip": "leather", "gem": "crystal", "runes": "steel"}  # if only a color is said
BEARS = {"runes": paintbox.RUNED, "gem": rf"(?:be)?jewell?ed|gemmed|(?:gem|jewel|{'|'.join(STONES)})[- ](?:studded|set|encrusted)", "trim": r"trimmed|edged", "grip": r"bound|wrapped"}  # the same before the noun, as our own names say it
# kinds of glow: the words, the letter in its name, the effect of the game it is made from
FORMS = {"flames": (r"flam(?:es?|ing)|burn(?:s|ing)|fiery|on fire|fire|ablaze|blazing", "f", "fire"), "lightning": (r"lightning|electric\w*|crackl\w*|thunder\w*|shock\w*", "l", "elect"),
         "mist": (r"frost\w*|mists?|misty|smok\w*|steam\w*|fog|cold|icy|frozen|vapou?rs?", "m", "frost"), "sparks": (r"sparks?|sparking|embers?", "s", "neg"),
         "stars": (r"stars?|starry|twinkl\w*|glitter\w*|sparkl\w*", "h", "holy"), "glow": (r"glow\w*|radian(?:t|ce)|radiat\w+|aura|shimmer\w*|luminous|shin(?:es?|ing)", "g", "acid")}
OWN = {"flames": 3, "mist": 1, "lightning": 2, "stars": 5}  # rows of the game that look like that already, if no color is said
ALSO = {r"acid(?:ic)?|dripping": 0, r"holy|blessed|divine": 5, r"unholy|evil|cursed|vampiric": 6, r"sonic|humming|hums": 4}
LIT = r"light|energy|power|magic|force"  # what such a glow is made of: "holy light"
ASIDE = r"\b(?:faint|soft|gentle|subtle|slight|weak|dim|eerie|magical|steady)(?:ly)?\b|\bbright(?:ly)?(?= (?:light|glow|shin))|\bin the (?:dark|night)\b|\b(?:around|along|from|on|over) (?:it|(?:its|the) \w+)$"  # how it glows: there is only one way
PLAIN = {"glow": (150, 190, 255), "sparks": (255, 176, 72)}
GRAY = {"fxpa_flame00": "fxpa_flamegray", "fxpa_lightning2": "fxpa_boltgray"}  # these two have a color of their own
NAMES = {"Blue": (4822, "2c4cff"), "Yellow": (4823, "ffe030"), "Purple": (4824, "a030ff"), "Red": (4825, "ff2020"), "Green": (4827, "30ff30"), "Orange": (5058, "ff8c20"), "White": (5059, "ffffff")}
MARK = "make_thing: "  # stands in the comment of an item made here, before the sentence and, after |, what was changed later
VISUAL = 83  # the row "Visual Effect" of itempropdef.2da


SHAPES = {"jagged": r"jagged|serrated|barbed|spiked|spiky|wicked|cruel|savage|thorny|toothed", "rich": r"ornate|decorated|fancy|elaborate|intricate|ornamented|royal|ceremonial",
          "plain": r"plain|simple|basic|common|ordinary", "single": r"single[- ](?:bladed|edged|headed|sided)|one[- ]sided|bearded|curved", "double": r"double[- ](?:bladed|edged|headed|sided)|twin[- ]bladed",
          "wide": r"broad|wide|huge|massive|heavy|big|large|giant|brutal|thick|mighty|dwarven|orcish", "slim": r"slim|slender|narrow|thin|fine|elegant|delicate|light|graceful|elven"}
GLOWING = {"glow": "Glowing", "flames": "Flaming", "mist": "Frosty", "lightning": "Crackling", "sparks": "Sparking", "stars": "Starlit", 0: "Acidic", 4: "Humming", 5: "Holy", 6: "Unholy"}


class Wish(NamedTuple):
    row: dict  # of the palette: the item it begins with
    looks: dict[str, str]  # main, blade, trim, grip, gem, runes: the material or color
    shape: str  # one of SHAPES, or ""
    seat: str  # the part a gem is set into, if it is said: Top, Middle, Bottom
    glow: tuple[str, tuple | None] | int | None  # around the blade: (its kind, its color or None for the game's own), or a row of the game
    shining: dict[str, tuple]  # what else gives light, and its color: gem, runes
    title: str
    unused: list[str]
    parts: tuple = ()  # the numbers of the top, middle and bottom it begins with, if they are not those of the row
    noun: str = ""  # what it was called: axe
    tone: str = ""  # the color of the glow in the words that were said
    changes: str = ""  # the file name of the item that it changes


# ---- words ---------------------------------------------------------------------------------------------------
CUT = re.compile(r"\s*[,;()]\s*|\s+(?:with|and|in(?! (?:its |the |an? )?(?:pommel|guard|crossguard|hilt|blade|head|tip|top|handle|grip)s?\b)|but|whose|that|which|has|have|having|featuring|bearing|sporting|surrounded by|wreathed in|covered in)\s+")
IDLE = r"^(?:(?:and|also|with|an?|the|some|its?|is|are|own|very|made|makes?|gives?|off|of|to|has|have|it|does|looks?|leaves?|trails?|made of|emits?|sheds?|casts?)\s+)+"


def is_forged(item, haks=()):
    """Whether an item is a weapon or a shield"""
    kind = str(wardrobe.base_items(haks).get(int(item.get("BaseItem", -1)), {}).get("ItemClass") or "").lower()
    return kind.startswith(("w", "ash"))


RARITY = r"\b(?:uncommon|rare|epic|legendary|mythic|unique)\b"
KEPT = r"(?:one|my|his|her|their|our|war|battle|combat|magic|magical|enchanted|epic|legendary|good|great|\w+'s?)"  # words that say nothing about the look


def glow_in(words, leading=False):
    """(its kind or the game's row, the color that is said or "", what else is said, whether that came after it) of "purplish red glowing", or None"""
    words = " ".join(re.sub(ASIDE, " ", words).split())
    also = next(((row, pattern) for pattern, row in ALSO.items() if re.search(rf"\b(?:{pattern})\b", words)), None)
    for form, (pattern, _, _) in FORMS.items():
        if hit := re.search(rf"\b(?:{pattern})\b", words):
            before, after = words[:hit.start()].strip(), re.sub(IDLE, "", words[hit.end():].strip() + " ").strip()
            for color, rest in ((before, after), (after, before), *([(" ".join(re.sub(rf"\b(?:{also[1]})\b", " ", before).split()), after)] if also and form == "glow" else [])):  # "an evil purple glow" is purple
                if color and colors.meant(color) and paintbox.is_look(color) and not re.search(r"\bblack\b", color) and (not paintbox.materials_in(color) or rest is after and (
                        not leading and not hit[0].endswith("ing") or not paintbox.materials_in(color.split()[-1]))):  # "ice blue", "with a golden glow", but not "steel glowing"
                    return form, color, rest, color == after
            if form == "glow" and also:  # "a holy glow": the game has one for that
                break
            return form, "", " ".join((before, after)).strip(), False
    if not leading and (hit := re.fullmatch(r"(.*?)\s*\blight", words)) and (not hit[1] or paintbox.is_look(hit[1])):  # "with a white light"
        return "glow", hit[1], "", False
    if also:
        return also[0], "", " ".join(re.sub(rf"\b(?:{also[1]}|{FORMS['glow'][0]}|{LIT})\b", " ", words).split()), False
    return None


def plain_look(words, role="main", wooden=False):
    """The words as a look, or "": "rusty old" is rusty old steel"""
    if paintbox.is_look(words):
        return words
    if words and not paintbox.left_of(words) and re.search(paintbox.AGED, words) and paintbox.is_look(more := f"{words} {'wood' if wooden else BASIS[role]}"):
        return more
    return ""


def nearest_look(words):
    """The last words that are a look: "two ancient blue" is blue"""
    words = list(dict.fromkeys(words.split()))
    return next((tail for n in range(len(words)) if paintbox.is_look(tail := " ".join(words[n:]))), "")


def borne(piece, looks, told):
    """Writes into looks what an adjective says that the whole thing has, and into told of which part somebody said it -> the other words: "runed black" -> "black", "gold trimmed" -> "", "black gold-trimmed" -> "black" """
    for role, pattern in BEARS.items():
        if not (hit := re.search(rf"\b(?:{pattern})\b", piece)):
            continue
        before, own = piece[:hit.start()].split(), []
        if role in ("trim", "grip"):
            joined = piece[:hit.start()].endswith("-")  # then only the color right before it is meant
            while before and (not joined or not own or before[-1] in colors.SHADES):
                own.insert(0, before.pop().rstrip("-"))
            if not plain_look(" ".join(own), role):
                continue
        said = " ".join(own) or next((stone for stone in STONES if hit[0].startswith(stone)), "")
        looks.setdefault(role, said or {"runes": "silver", "gem": "ruby"}.get(role))
        told |= {role} if said else set()
        piece = " ".join([*before, *piece[hit.end():].split()])
    return piece


def named_for(looks, glow, tone=""):
    """What stands before the noun in a name nobody gave: "Black", "Blue Glowing", never the name of the game's own"""
    shining = f"{tone} {GLOWING[glow if isinstance(glow, int) else glow[0]]}".strip() if glow is not None else ""
    return (looks.get("main") or looks.get("blade") or shining or ("Runed" if "runes" in looks else "Jeweled" if "gem" in looks else f"{looks['trim']} trimmed" if "trim" in looks else f"{looks['grip']} bound" if "grip" in looks else ""))


def understood(text, rows, own=None, haks=()):
    """-> Wish, or None if it is about no weapon and no shield. "Doomcleaver: a black battleaxe" gives it a name. rows: the items of the palette, own: the module's files"""
    text, name = magic.taken(text, haks)[0], ""
    if named := re.match(r"([^:]{2,40}):\s+(\S.*)$", text):
        name, text = named[1].strip(), named[2]
    low = re.sub(r"[.!?]+$", "", text.lower())
    if re.search(ELSEWHERE, low):
        return None
    low = paintbox.in_order(low)
    pieces, noun = [re.sub(IDLE, "", p + " ").strip() for p in CUT.split(low) if p and p.strip()], None
    for number, piece in enumerate(pieces):
        words = re.sub(r"\b(?:of|from) (?=\S)", "of ", piece).split()
        for size in range(len(words), 0, -1):
            for start in range(len(words) - size, -1, -1):
                said = " ".join(words[start:start + size])
                row = wardrobe.found(said, rows)
                if not row or row["tab"] == "Custom" and row["path"][-1].lower() not in (said, wardrobe.COMMON.get(said, "").lower()):  # an axe of the module whose file is called battleaxe
                    row = wardrobe.plain(wardrobe.COMMON.get(said, said).lower(), rows) or row
                if row and is_forged(wardrobe.blueprint(row["resref"], own or {}, haks), haks):
                    noun = number, row, " ".join(words[:start]), " ".join(words[start + size:]), " ".join(words[start:start + size])
                    break
            if noun:
                break
        if noun:
            break
        if not paintbox.is_look(piece) and not glow_in(piece):  # "an anvil with a hammer"
            return None
    if not noun:
        return None
    number, row, before, after, called = noun
    if called == "staff" and re.search(r"\b(?:wizard|mage|sorcerer|warlock|witch|druid|magic|arcane|crystal|orb|gem|ruby|emerald|sapphire|amethyst|topaz|diamond)", low):
        row = next(({**r, "bare": True} for r in rows if r["resref"].lower() == modelbox.plain_items().get(45)), row)  # a magic staff, not one to fight with
    looks, glow, unused, shape, seat, lit_in, tail, shining, tint, told = {}, None, [], "", "", "", "", {}, "", set()

    def look_of(role, look, words):
        """A part has one look: that which is said first. What comes second is named, not dropped"""
        if role in told and looks[role] != look:
            unused.append(f"{words} ({role} is {looks[role]} already)")
            return False
        looks[role] = look
        told.add(role)
        return True
    cls = str(wardrobe.base_items(haks)[int(wardrobe.blueprint(row["resref"], own or {}, haks)["BaseItem"])]["ItemClass"]).lower()
    wooden = of_wood(cls)
    if re.search(r"\b(?:of|for|holding|carrying|wielding|like|stuck|crossed|broken)\b", before):
        return None  # "a statue of a knight holding a sword"
    if after and not glow_in(after) and not plain_look(re.sub(IDLE, "", after + " ").strip()):
        if not after.startswith("of "):
            return None  # "sword rack", "axe handle"
        after, tail = "", f" {after}"  # "sword of doom"
    for n, piece in enumerate([*pieces[:number], before, after, *pieces[number + 1:]]):
        piece = re.sub(IDLE, "", piece.strip() + " ").strip()
        leading = n <= number  # words before the noun
        piece = borne(piece, looks, told) if leading else piece
        role = next((r for r, pattern in ROLES.items() if re.search(rf"\b(?:{pattern})\b", piece) and (r != "gem" or n > number + 1)), None)  # a stone hammer is of stone
        for kind, pattern in SHAPES.items():
            if (hit := re.search(rf"\b(?:{pattern})\b", piece)) and not (hit[0] == "light" and (piece != "light" and paintbox.is_look(piece) or not leading)):  # "light blue" is a color
                piece = " ".join((piece[:hit.start()] + piece[hit.end():]).split())
                if role in (None, "blade") or kind == "rich":
                    shape = shape or kind
                else:  # a large ruby makes no large sword
                    unused.append(hit[0])
        if not piece:
            continue
        said = piece
        if hit := glow_in(piece, leading):
            form, color, rest, after_it = hit
            if role == "runes":  # "glowing blue runes"
                color = own_color = color or nearest_look(re.sub(rf"\b(?:{ROLES['runes']})\b.*", " ", rest))
            elif role == "gem" and not color:  # "a glowing purple crystal"
                color, own_color = nearest_look(re.sub(rf"\b(?:{ROLES['gem']})\b.*", " ", rest)) or next((stone for stone in STONES if re.search(rf"\b{stone}", rest)), ""), ""
            else:
                own_color = color
            tone = colors.lab(bytes.fromhex(STONES[color])) if color in STONES else colors.meant(color) if color else None
            if role in ("gem", "runes"):
                shining[role] = colors.rgb(tone) if tone else PLAIN["glow"]
            else:
                glow, tint = (form, colors.rgb(tone) if tone else None) if isinstance(form, str) else form, color
            if leading and after_it:  # "a glowing red axe": it is red, too
                lit_in = color
            piece = rest if role not in ("gem", "runes") else f"{own_color} {rest}".strip()
            if not piece:
                continue
        look = " ".join(re.sub(rf"\b(?:{ROLES[role]})\b", " ", piece).split()) if role else piece
        if role == "runes":
            words = " ".join(dict.fromkeys(re.sub(rf"{paintbox.AGED}|\b(?:glowing|along|its|blade|head|into|over|on|carved|engraved|etched|magic|magical|arcane|ancient)\b", " ", look).split()))
            if own := words if paintbox.is_look(words) else nearest_look(re.sub(rf"\b(?:{ROLES['runes']})\b.*", " ", piece)):
                look_of(role, own, said)
            looks.setdefault(role, "silver")
            unused += [] if paintbox.is_look(words) or not words else [w for w in paintbox.left_of(words) if not re.fullmatch(KEPT, w)]
            continue
        if role == "gem":
            seat = "Bottom" if re.search(r"\bpommel\b", piece) else "Middle" if re.search(r"\b(?:cross)?guard\b|\bhilt\b", piece) else "Top" if re.search(r"\b(?:blade|head|tip|top)\b", piece) else ""
            stone = re.sub(r"\b(?:set |inlaid )?(?:in|into|on) (?:its|the)?.*$|\b(?:pommel|(?:cross)?guard|hilt|blade|head|tip|top)\b", " ", piece).strip()
            stone = " ".join(re.sub(IDLE, "", stone + " ").split())
            bare = " ".join(re.sub(r"\b(?:gem(?:stone)?s?|jewels?|stones?|crystals?|orbs?)\b", " ", stone).split())
            look = next((w for w in (bare, re.sub(r"(ie|e)?s$", lambda m: "y" if m[1] == "ie" else m[1] or "", stone), nearest_look(bare)) if w and paintbox.is_look(w)), "")
            unused += [w for w in paintbox.left_of(bare) if not re.search(rf"^(?:{ROLES['gem']}|{KEPT})$", w)]
            if not look:
                looks.setdefault(role, next((one for one in STONES if re.search(rf"\b{one[:-1]}", stone)), "ruby"))
                continue
        odd, whole = paintbox.left_of(look), piece  # "blue war" is blue, but "with red runes" says nothing about the rest
        if odd and (leading or not look.endswith(odd[-1])) and (less := " ".join(w for w in look.split() if w not in odd)) and plain_look(less, role or "main", wooden):
            look, odd = less, [w for w in odd if not re.fullmatch(KEPT, w)]
        else:
            odd = []
        if role and (look := plain_look(look, role, wooden)):
            unused += odd if look_of(role, look, whole) else []
        elif not role and (look := plain_look(look, "main", wooden)):
            if "main" not in looks:
                looks["main"] = look
                unused += odd
            elif not paintbox.materials_in(looks["main"]) and paintbox.materials_in(look) and not colors.meant(look):  # "a black staff of oak"
                looks["main"] += f" {look}"
            else:
                unused.append(whole)
        elif not re.fullmatch(rf"(?:{KEPT}\s*)+", piece):
            unused.append(piece)
    if lit_in and not looks.keys() & {"main", "blade"}:
        looks["main"] = lit_in
    if not before:  # "a tower shield in dark red": Dark Red Tower Shield
        before = named_for(looks, glow, tint)
    before = re.sub(r"^(?:my|his|her|their|our|one) ", "", before)
    return Wish(row, looks, shape, seat, glow, shining, name or wardrobe.titled(f"{before} {called}{tail}".strip()), unused, (), f"{called}{tail}", tint)


# ---- paint ---------------------------------------------------------------------------------------------------
@functools.cache
def stuff(words, role, wooden=False):
    """The material of a part. A color alone is that color on what the part is made of. ValueError if nobody knows it"""
    text = " ".join(re.sub(colors.FILLERS, " ", str(words).lower().replace("grey", "gray")).split())
    named = paintbox.materials_in(text)
    if named and not re.search(r"ish\b", text):
        return paintbox.stuff(text)
    color = colors.meant(text)
    if not color:
        raise ValueError(f"What material or color is {words!r}?")
    over = named[-1][2] if named else "wood" if wooden and role in ("main", "blade") else BASIS[role]
    return paintbox.stuff(f"{text} {over}" if text in paintbox.known().colors else f"#{bytes(colors.rgb(color)).hex()} {over}")


def of_wood(cls):
    """Whether one sees wood first on this kind of weapon"""
    return "staff" if cls in ("wmgst", "wmgrd", "wmgwn") else cls in WOODEN or cls in ("ashsw", "ashlw")


def role_of(field, wooden, shield=False, top=False):
    if shield:  # its front has a picture of its own, and the sheet is on its rim and its inside
        return "grip" if field in (*WOODS, *SOFT) else "trim" if field in FIELDS else "main"
    if field in GEMS:
        return "gem"
    if wooden == "staff":  # a wizard's: its shaft is white stone in the game
        return "main" if field in (*WOODS, *SOFT, "white") else "trim"
    if field in TRIMS:
        return "trim"
    if field in SOFT:
        return "main" if top and "marble" in field else "grip"  # a hammer's head of stone
    return "main" if (field in WOODS) == wooden else "trim" if wooden else "grip" if field in WOODS else "main"


def covered(picture, look, brighter=1.0, runs="v", scale=280, over="metal"):
    """A piece of the sheet in another material, with its light, its dark and its scratches. runs: which way the weapon is long in it. scale: dots for a meter.
    over: what the picture shows"""
    rgb, mirror = picture.convert("RGB"), picture.getchannel("A")
    color = tuple(min(244, c * brighter) for c in look.mean)
    if look.kind == "metal" and over == "metal":
        out = paintbox.tinted(rgb, color, 1.0)
        calm = 0.35 + 0.65 * max(color) / 255  # dark metal mirrors less, or the sky would make it gray
        mirror = mirror.point(lambda v: round(255 - (255 - v) * calm))
    else:
        fine = min(scale, look.picture.width / look.meters) if look.kind == "metal" else scale
        stuff_ = paintbox.tinted(paintbox.laid(look, picture.size, fine, runs, 3).convert("RGB"), color, 1.0)
        gray = rgb.convert("L").filter(ImageFilter.GaussianBlur(picture.width / (24 if over == "metal" and look.kind != "metal" and scale < 400 else 90)))
        middle = max(24.0, ImageStat.Stat(gray).mean[0])
        out = ImageChops.multiply(stuff_, Image.merge("RGB", [gray.point(lambda v: round(255 * min(1.0, 0.45 + 0.55 * v / middle)))] * 3))
        mirror = Image.new("L", picture.size, 176 if role_mirrors(look) or look.kind == "metal" else 216 if look.kind == "polished" else 255)
    for n, name in enumerate(look.over):  # rust, blood, moss, dirt
        where = paintbox.clouds(picture.size, 5, 11 + n).point(lambda v: max(0, min(235, (v - 122) * 5)))
        stain = paintbox.laid(paintbox.stuff("moss"), picture.size, scale) if name == "mossy" else ImageChops.multiply(
            Image.new("RGB", picture.size, tuple(min(255, round(c * 1.5)) for c in paintbox.known().over[name][1])), Image.merge("RGB", [paintbox.clouds(picture.size, 6, 5).point(lambda v: 110 + v * 145 // 255)] * 3))
        out, mirror = Image.composite(stain.convert("RGB"), out, where), ImageChops.lighter(mirror, where)
    if look.wear > 1.3:
        out = ImageChops.multiply(out, Image.merge("RGB", [paintbox.clouds(picture.size, 5, 23).point(lambda v: 255 - max(0, 130 - v))] * 3))
    return Image.merge("RGBA", (*out.split(), mirror))


def tone(look):
    """The color of a material from afar, with its rust"""
    color = look.mean
    for name in look.over:
        color = tuple(0.5 * a + 0.6 * b for a, b in zip(color, paintbox.known().over[name][1]))
    return tuple(min(255, c) for c in color)


def role_mirrors(look):
    return bool(re.search(r"crystal|gem|ruby|emerald|sapphire|amethyst|diamond|topaz|glass", str(look.name)))


def bright(picture):
    return max(8.0, ImageStat.Stat(picture.convert("L")).mean[0])


def sheet(looks, wooden, size=512, haks=(), runs=None, shield=False, top=False):
    """The sheet of the game with other materials. looks: {role: Stuff}. runs: {field: "h" or "v"}, which way the weapon is long there"""
    old, times = opened(SHEET, haks), size // 256
    old = old if old.size == (256, 256) else old.resize((256, 256), Image.Resampling.LANCZOS)
    page, middle = Image.new("RGBA", (size, size)), {role: bright(old.crop(FIELDS[field])) for role, field in (("main", "wood" if wooden else "steel"), ("trim", "gold"), ("grip", "wood"), ("gem", "red"))}
    for field, box in FIELDS.items():
        piece, role = old.crop(box), role_of(field, wooden, shield, top)
        if (look := looks.get(role)) and look.kind == "metal" and field in ("steel", "dark", "iron", "steel ring") and warm(look.mean):  # gold is smoother than steel
            piece = old.crop(FIELDS["gold ring" if "ring" in field else "gold"]).resize(piece.size)
        larger = piece.resize((piece.width * times, piece.height * times), Image.Resampling.LANCZOS)
        if look := looks.get(role):
            lighter = min(1.35, max(0.6, (bright(piece) / middle[role]) ** 0.5)) if role != "gem" else 1.0
            larger = covered(larger, look, 1.0 if role == "main" and "marble" in field else lighter, (runs or {}).get(field, "v"))
        page.paste(larger, (box[0] * times, box[1] * times))
    return page


def other_picture(name, looks, wooden, size=512, haks=(), runs="v"):
    """The same for a weapon or shield with a picture of its own. There every dot tells what it is: yellow and brown ones wood, gray ones fittings"""
    old = opened(name, haks)
    grow = max(1, size // max(old.size))
    small, page = old.convert("RGB"), old.resize([min(size, s * grow) for s in old.size], Image.Resampling.LANCZOS)
    hue, much, light = small.convert("HSV").split()
    wood = ImageChops.multiply(hue.point(lambda h: 255 if 5 <= h <= 46 else 0), much.point(lambda s: 255 if s > 62 else 0))
    gem = ImageChops.multiply(ImageChops.multiply(much.point(lambda s: 255 if s > 130 else 0), light.point(lambda v: 255 if v > 70 else 0)), hue.point(lambda h: 255 if h > 55 else 0))
    gem = gem.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))  # with the light on it
    if ImageStat.Stat(wood).mean[0] < 90:  # a shield of metal
        masks = {"main": ImageChops.invert(gem), "gem": gem}
    else:
        masks = {"main": wood, "gem": gem, "trim": ImageChops.invert(ImageChops.lighter(wood, gem))}
    out = page.copy()
    for role, mask in masks.items():
        if look := looks.get(role):
            mask = mask.filter(ImageFilter.MedianFilter(3)).resize(page.size, Image.Resampling.BICUBIC).point(lambda v: max(0, min(255, (v - 96) * 4)))
            out.paste(covered(page, look, runs=runs, scale=page.width * 1.6, over="wood" if role == "main" and wooden else "metal"), mask=mask)
    return out


def warm(color):
    r, g, b = color
    return r > 1.3 * b and g > 0.45 * r


# ---- shapes --------------------------------------------------------------------------------------------------


def placed(model, node):
    """[(x, y, z)] of the corners of a node as they are in the whole model. x: through the blade, y: along the weapon, z: across the blade"""
    way = model.ways()[node]
    return [way(tuple(float(v) for v in row[:3])) for row in node.tables["verts"]]


def lengths(model):
    """{field or picture: "v" if the length of the weapon runs up in it, "h" if across}"""
    up = Counter()
    for node in painted_nodes(model):
        spots, laid, picture = placed(model, node), node.tables.get("tverts"), str(node.values["bitmap"][0]).lower()
        for face, (field, size) in zip(node.tables["faces"], faces_of(node)) if laid else ():
            (y0, y1, y2), corners = (float(spots[int(n)][1]) for n in face[:3]), [[float(v) for v in laid[int(n)][:2]] for n in face[4:7]]
            (u1, v1), (u2, v2) = ((c[0] - corners[0][0], c[1] - corners[0][1]) for c in corners[1:])
            if abs(whole := u1 * v2 - u2 * v1) > 1e-9:
                by_u, by_v = ((y1 - y0) * v2 - (y2 - y0) * v1) / whole, ((y2 - y0) * u1 - (y1 - y0) * u2) / whole
                up[field if picture == SHEET else picture] += size if abs(by_v) >= abs(by_u) else -size
    return {field: "v" if much >= 0 else "h" for field, much in up.items()}


def parts_of(cls, item, haks=()):
    """{"Top": (the start of its files, its number in the item)}, for a shield {"": ...}"""
    if str(wardrobe.base_items(haks).get(int(item["BaseItem"]), {}).get("ModelType")) == "2":
        return {name: (f"{cls}_{name[0].lower()}", int(item.get(f"ModelPart{n}", 11))) for name, n in wardrobe.PLACE.items()}
    return {"": (cls, int(item.get("ModelPart1", 11)))}


@functools.cache
def measured(stem, haks=()):
    """{shape: how much one sees of it from its side, how ragged, how detailed, how one-sided, and how much of it has a picture of its own and none of the common sheet} of a blade or a head"""
    out = {}
    for shape in range(1, 26):
        file = f"{stem}_{shape:02}1"
        if not there(f"{file}.mdl", haks):
            continue
        spots, faces, seen, model = [], 0, 0.0, modeltext.read(found_file(f"{file}.mdl", haks)[0])
        for node in painted_nodes(model):
            spots += (its := [(z, y) for _, y, z in placed(model, node)])
            faces += len(node.tables["faces"])
            for face in node.tables["faces"]:
                (x0, y0), (x1, y1), (x2, y2) = (its[int(n)] for n in face[:3])
                seen += abs((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)) / 4  # from both sides
        if not spots:  # a club has a number whose file shows nothing
            continue
        low, high = min(y for _, y in spots), max(y for _, y in spots)
        steps = [[x for x, y in spots if low + (high - low) * n / 14 <= y <= low + (high - low) * (n + 1) / 14] for n in range(14)]
        edge = [max(map(abs, s)) for s in steps if s]
        turns = sum(abs(b - a) for a, b in zip(edge, edge[1:]))
        left, right = min(x for x, _ in spots), max(x for x, _ in spots)
        out[shape] = {"wide": seen, "jagged": turns / max(right - left, 0.01), "rich": faces, "single": abs(left + right) / max(right - left, 0.01),
                      "own": sum(much for what, much in shares(file, haks).items() if what not in FIELDS)}
    return out


def shaped(cls, item, shape, haks=()):
    """The item with the shape somebody asks for: the same field values with other parts"""
    size, item = measured(f"{cls}_t", haks), dict(item)
    if not size or not shape:
        return item
    order = {"slim": lambda n: -size[n]["wide"], "double": lambda n: -size[n]["single"], "plain": lambda n: -size[n]["rich"]}.get(shape) or (lambda n: size[n][shape])
    usual = [n for n in size if size[n]["own"] < 0.5] or size  # nobody who wants a heavy flail means the one with a rat on it, nor the hammer of diamond that shimmers in all colors
    best = max(usual, key=lambda n: (round(order(n), 5), -n))
    item["ModelPart3"] = best * 10 + 1
    for part, field in (("m", "ModelPart2"), ("b", "ModelPart1")):  # grips have the same number as the blade they go with
        if there(f"{cls}_{part}_{best:02}1.mdl", haks):
            item[field] = best * 10 + 1
    return item


def renamed(model, name):
    old, model.name = model.name.lower(), name
    for node in model.nodes:
        node.name = name if node.name.lower() == old else node.name
        node.parent = name if (node.parent or "").lower() == old else node.parent
    return model


@functools.cache
def gem_dots(name, haks=()):
    """Whether the picture of a shield shows a gem"""
    if not (there(f"{name}.tga", haks) or there(f"{name}.dds", haks)):
        return False
    hue, much, light = opened(name, haks).convert("RGB").convert("HSV").split()
    return ImageStat.Stat(ImageChops.multiply(ImageChops.multiply(much.point(lambda s: 255 if s > 130 else 0), light.point(lambda v: 255 if v > 70 else 0)),
                                              hue.point(lambda h: 255 if 60 < h < 135 else 0))).mean[0] > 2.5


def with_gem(cls, parts, seat, haks=()):
    """The same parts, but with a shape that has a gem, if the game has one -> (parts, the part that needs one set into it or None)"""
    def gems(stem, number):
        has = shares(f"{stem}_{number:03}", haks)
        return set(has) & set(GEMS) or "" in parts and any(gem_dots(name, haks) for name in has if name not in FIELDS)
    if any(gems(*parts[name]) for name in ([seat] if seat in parts else parts)):
        return parts, None
    if cls == "wdbqs":
        return parts, "Top"
    for name in [seat] if seat in parts else sorted(parts, key=lambda n: (n != "Middle", n != "Top")):
        stem, number = parts[name]
        if (shape := next((s for s in range(1, 26) if there(f"{stem}_{s:02}1.mdl", haks) and gems(stem, s * 10 + 1)), None)):
            return parts | {name: (stem, shape * 10 + 1)}, None
    return parts, seat if seat in parts else "Middle" if cls.startswith("wsw") and "Middle" in parts else "Top" if "Top" in parts else ""


STAVES = ("wdbqs", "wmgst", "wmgrd", "wmgwn")  # a gem sits on their end


def stone(model, spots, faces):
    """A node for a stone. Its corners lie on the red gem of the sheet"""
    node = modeltext.Node("trimesh", f"{model.name[:24]}_gem", model.name)
    node.values |= {"diffuse": [1, 1, 1], "ambient": [1, 1, 1], "specular": [0, 0, 0], "shininess": [1], "render": [1], "shadow": [0], "bitmap": [SHEET], "selfillumcolor": [0.12, 0.12, 0.12]}
    (x0, y0, x1, y1), wide = FIELDS["red"], [max(1e-6, max(s[i] for s in spots) - min(s[i] for s in spots)) for i in (1, 2)]
    low = [min(s[i] for s in spots) for i in (1, 2)]
    node.tables = {"verts": spots, "tverts": [[(x0 + (x1 - x0) * (0.1 + 0.8 * (s[2] - low[1]) / wide[1])) / 256, 1 - (y0 + (y1 - y0) * (0.9 - 0.8 * (s[1] - low[0]) / wide[0])) / 256, 0] for s in spots],
                   "faces": [[*f, 0, *f, 0] for f in faces]}
    model.nodes.append(node)


def crystal(model, y):
    """A long crystal on the end of a staff"""
    spots = [[0, round(y - 0.02, 5), 0], [0, round(y + 0.2, 5), 0]]
    for up, out in ((0.02, 0.028), (0.12, 0.034)):
        spots += [[round(out * math.cos(math.pi * n / 3), 5), round(y + up, 5), round(out * math.sin(math.pi * n / 3), 5)] for n in range(6)]
    faces = []
    for n in range(6):
        a, b = 2 + n, 2 + (n + 1) % 6
        faces += [[0, a, b], [a, a + 6, b + 6], [a, b + 6, b], [a + 6, 1, b + 6]]
    stone(model, spots, faces)


def jeweled(model, name, whole, staff=False):
    """Sets a cut stone into a part, to be seen from both sides"""
    corners = [spot for node in painted_nodes(model) for spot in placed(model, node)]
    low, high, far = min(c[1] for c in corners), max(c[1] for c in corners), max(abs(c[2]) for c in corners)
    y = low + 0.16 * (high - low)
    if name != "Bottom":  # in the middle of what is wide: the head of an axe
        broad = [c[1] for c in corners if abs(c[2]) > 0.6 * far]
        y = (min(broad) + max(broad)) / 2
    if staff:  # on its end
        return crystal(model, high)
    near = [abs(c[0]) for c in corners if abs(c[2]) < 0.035 and abs(c[1] - y) < 0.05] or [abs(c[0]) for c in corners]
    wide = max(0.011, min(0.03, whole * 0.02))
    deep, spots, faces = max(near) + wide * 0.45, [], []
    for side in (1, -1):
        first = len(spots)
        for out, x in ((1.0, 0.0), (0.92, deep - wide * 0.5), (0.52, deep)):
            spots += [[round(side * x, 5), round(y + wide * 1.2 * out * math.sin(math.pi * n / 3), 5), round(-wide * out * math.cos(math.pi * n / 3), 5)] for n in range(6)]
        for n in range(6):
            after = (n + 1) % 6
            for ring in (0, 6):
                quad = [first + ring + n, first + ring + after, first + ring + 6 + after, first + ring + 6 + n]
                faces += [quad[:3], [quad[0], quad[2], quad[3]]]
            if 0 < n < 5:
                faces.append([first + 12, first + 12 + n, first + 12 + n + 1])
        if side < 0:
            faces[len(faces) // 2:] = [f[::-1] for f in faces[len(faces) // 2:]]
    stone(model, spots, faces)


def surface(model, which, step=0.004):
    """({(step along y, step along z): how far the blade reaches there}, for each side of it) -> [front, back]. which: tells of a node which of its faces count"""
    out = []
    for side in (1, -1):
        there_, rest = {}, {}
        for node in painted_nodes(model):
            spots = placed(model, node)
            for face, counts in zip(node.tables["faces"], which(node)):
                (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (spots[int(n)] for n in face[:3])
                whole = (by - ay) * (cz - az) - (cy - ay) * (bz - az)
                if abs(whole) < 1e-9:
                    continue
                for i in range(math.ceil(min(ay, by, cy) / step), math.floor(max(ay, by, cy) / step) + 1):
                    for k in range(math.ceil(min(az, bz, cz) / step), math.floor(max(az, bz, cz) / step) + 1):
                        y, z = i * step, k * step
                        v, w = ((y - ay) * (cz - az) - (cy - ay) * (z - az)) / whole, ((by - ay) * (z - az) - (y - ay) * (bz - az)) / whole
                        if v >= -0.01 and w >= -0.01 and v + w <= 1.01:
                            up = side * (ax + v * (bx - ax) + w * (cx - ax))
                            into = there_ if counts else rest
                            into[i, k] = max(up, into.get((i, k), -9))
        out.append({at: up for at, up in there_.items() if up >= rest.get(at, -9)})
    return out


def rune_spots(cells, shield=False, step=0.004):
    """[(y, z, how tall)] for runes: a row along a long blade, a few large ones on the cheeks of an axe, a ring on a shield"""
    cells = {(i, k) for (i, k), up in cells.items() if all(abs(cells.get(at, up) - up) < 0.007 for at in ((i + 1, k), (i - 1, k), (i, k + 1), (i, k - 1)))}  # not over an edge
    if len(cells) < 30:
        return []
    (low, high), (left, right) = ((min(at[n] for at in cells), max(at[n] for at in cells)) for n in (0, 1))
    if shield:
        out, tall = [], 0.13 * min(high - low, right - left)
        for n in range(8):
            up, aside = math.cos(math.pi * n / 4), math.sin(math.pi * n / 4)
            free = [far for far in range(high - low + right - left) if (round((low + high) / 2 + far * up), round((left + right) / 2 + far * aside)) in cells]
            if free:  # between what is in the middle and the rim
                far = max(0.7 * free[-1], (free[0] + free[-1]) / 2)
                out.append((((low + high) / 2 + far * up) * step, ((left + right) / 2 + far * aside) * step, 1.5 * tall * step))
        return out
    rows = {i: [] for i in range(low, high + 1)}
    for i, k in cells:
        rows[i].append(k)
    wide = sorted(max(r) - min(r) + 1 for i, r in rows.items() if r and low + 0.1 * (high - low) <= i <= low + 0.8 * (high - low))
    if high - low > 3 * (right - left) and len(wide) > 0.4 * (high - low):
        tall = min(0.075, max(0.024, 1.1 * step * wide[len(wide) // 2]))
        many = max(1, min(9, int(0.66 * (high - low) * step / (1.3 * tall))))
        spots = [round(low + 0.08 * (high - low) + (n + 0.5) * 1.3 * tall / step) for n in range(many)]
        return [(i * step, (min(rows[i]) + max(rows[i])) / 2 * step, tall) for i in spots if rows.get(i)]
    mask = Image.new("L", (right - left + 3, high - low + 3))
    for i, k in cells:
        mask.putpixel((k - left + 1, i - low + 1), 255)
    out, first = [], None
    while len(out) < 6:
        far, layer = 0, mask
        while (box := layer.getbbox()):  # smaller and smaller, until only the middle of the widest place is left
            far, last, layer = far + 1, layer, layer.filter(ImageFilter.MinFilter(3))
        if not far or far < 0.5 * (first or far) or far * step < 0.012:
            break
        first = first or far
        x, y = next((n % last.width, n // last.width) for n, dot in enumerate(last.get_flattened_data()) if dot)
        box = last.crop((x, y, min(last.width, x + 2 * far), min(last.height, y + 2 * far))).getbbox()
        x, y = x + (box[2] - 1) / 2, y + (box[3] - 1) / 2
        out.append(((y - 1 + low) * step, (x - 1 + left) * step, min(0.13, 1.7 * far * step)))
        ImageDraw.Draw(mask).rectangle((x - far * 1.05, y - far * 1.05, x + far * 1.05, y + far * 1.05), fill=0)
    return out


RUNE_PAGE = (8, 2)  # so many runes stand on their picture


GROOVE = 24, 22, 24  # around a rune that is cut in


def rune_picture(look, light, height=128):
    """16 runes side by side that shine in this color. Of those that don't only what they are made of, and at its right how dark it is around them: see strokes"""
    if not light:
        page = Image.new("RGB", (height, height // 2), GROOVE)
        page.paste(paintbox.tinted(paintbox.laid(look, (height // 2, height // 2), 500, "h", 3).convert("RGB"), look.mean, 1.0))
        return page
    (across, down), wide = RUNE_PAGE, height // 2
    mask = Image.new("L", (across * wide * 2, down * height * 2))
    pen, unit = ImageDraw.Draw(mask), height * 2 / 5.6
    for n in range(across * down):
        x0, y0 = (n % across + 0.5) * wide * 2, (n // across + 0.5) * height * 2
        for stroke in paintbox.RUNES[n % len(paintbox.RUNES)].split():
            a, b, c, d = (int(v) for v in stroke)
            ends = [(x0 + (p - 1) * unit * 0.8, y0 - (q - 2) * unit) for p, q in ((a, b), (c, d))]
            pen.line(ends, fill=255, width=round(unit * 0.42))
            for x, y in ends:
                pen.ellipse((x - unit * 0.21, y - unit * 0.21, x + unit * 0.21, y + unit * 0.21), fill=255)
    mask = mask.resize((across * wide, down * height), Image.Resampling.LANCZOS)
    core = mask.filter(ImageFilter.GaussianBlur(height / 60))
    page = Image.composite(Image.new("RGB", mask.size, tuple(round(150 + 0.41 * c) for c in light)), Image.new("RGB", mask.size, tuple(light)), core.point(lambda v: max(0, v - 90)))
    halo, within = mask.filter(ImageFilter.GaussianBlur(height / 14)).point(lambda v: min(150, v * 2)), Image.new("L", mask.size)
    for n in range(across * down):  # it ends before the edge of its rune does, or one sees a row of squares on the blade
        x, y, rim = n % across * wide, n // across * height, height // 10
        ImageDraw.Draw(within).rectangle((x + rim, y + rim, x + wide - 1 - rim, y + height - 1 - rim), fill=255)
    halo = ImageChops.multiply(halo, within.filter(ImageFilter.BoxBlur(rim - 1)))
    return Image.merge("RGBA", (*page.split(), ImageChops.lighter(mask, halo)))


def strokes(n, tall):
    """[(where it begins, where it ends)] of the strokes of a rune, each (up, aside) in meters from its middle, as rune_picture draws them"""
    unit = tall / 5.6
    return [tuple(((q - 2) * unit, (p - 1) * 0.8 * unit) for p, q in ((a, b), (c, d))) for a, b, c, d in (map(int, stroke) for stroke in paintbox.RUNES[n % len(paintbox.RUNES)].split())]


def strips(n, tall):
    """[(its corners as (up, aside), how far above the blade, where each lies on rune_picture)] of the strips of metal that a rune is made of, two corners after each other from one end to the other. First come wider
    and dark ones: it is cut in. A picture that is clear around the runes would be black there, see gamepictures.glow"""
    out = []
    for half, above, dark in ((0.36 * tall / 5.6, 0.001, True), (0.21 * tall / 5.6, 0.0022, False)):
        for (a, b), (c, d) in strokes(n, tall):
            long = math.hypot(c - a, d - b)
            up, aside, many = (c - a) / long, (d - b) / long, max(1, round(4 * long / tall))  # in pieces, for a blade is no table
            ways = [(-half + (long + 2 * half) * k / many, way) for k in range(many + 1) for way in (-half, half)]
            out.append(([(a + up * far - aside * way, b + aside * far + up * way) for far, way in ways], above, [(0.75, 0.5) if dark else (0.03 + 0.44 * (far + half) / (long + 2 * half), 0.5 + 0.8 * way / tall) for far, way in ways]))
    return out


def runed(model, code, which, light, shield=False, first=0):
    """Puts runes onto both sides of a blade, or the outside of a shield -> how many"""
    fronts, step, (across, down) = surface(model, which), 0.004, RUNE_PAGE
    if shield:
        fronts = [{}, fronts[1]]
    spots = rune_spots(fronts[0] or fronts[1], shield)
    node = modeltext.Node("trimesh", f"{model.name[:24]}_runes", model.name)
    node.values |= {"diffuse": [1, 1, 1], "ambient": [1, 1, 1], "specular": [0, 0, 0], "shininess": [1], "render": [1], "shadow": [0], "transparencyhint": [int(bool(light))], "bitmap": [f"{code}_r"],
                    "selfillumcolor": [1, 1, 1] if light else [0, 0, 0]}
    corners, laid, faces = [], [], []
    for side, cells in zip((1, -1), fronts):
        for n, (y, z, tall) in enumerate(spots if cells else ()):
            column, row, start = (n + first) % across, (n + first) // across % down, len(corners)
            near = [up for (i, k), up in cells.items() if abs(i * step - y) < tall / 2 and abs(k * step - z) < tall / 4]
            high = lambda at: max((cells[key] for key in ((round(at[0] / step) + i, round(at[1] / step) + k) for i in (-1, 0, 1) for k in (-1, 0, 1)) if key in cells), default=min(near, default=0))
            for some, above, places in () if light else strips((n + first) % (across * down), tall):
                start = len(corners)
                for (up, aside), (u, v) in zip(some, places):
                    at = y + up, z - side * aside
                    corners.append([round(side * (high(at) + above), 5), round(at[0], 5), round(at[1], 5)])
                    laid.append([u, v, 0])
                faces += [[*face, 1, *face, 0] for p in range(start, len(corners) - 2, 2) for face in ([p, p + 1, p + 3], [p, p + 3, p + 2])]
            if not light:
                continue
            for b in range(3):
                for a in range(3):
                    at = y + (b / 2 - 0.5) * tall, z + (a / 2 - 0.5) * tall / 2
                    corners.append([round(side * (high(at) + 0.0012), 5), round(at[0], 5), round(at[1], 5)])
                    laid.append([(column + (a / 2 if side < 0 else 1 - a / 2)) / across, 1 - (row + 1 - b / 2) / down, 0])
            for b in range(2):
                for a in range(2):
                    p = start + 3 * b + a
                    for face in ([p, p + 1, p + 4], [p, p + 4, p + 3]):
                        faces.append([*(face[::-1] if side > 0 else face), 1, *(face[::-1] if side > 0 else face), 0])
    if faces:
        node.tables = {"verts": corners, "tverts": laid, "faces": faces}
        model.nodes.append(node)
        if light:
            for y, z, tall in spots[1::3] or spots[:1]:
                light_at(model, (-max(fronts[1].values()) if shield else 0, y, z), 3.4 * tall, light)
    return len(spots)


def light_at(model, spot, wide, color, over=None):
    """A soft light in one spot of a part: the game's sonic effect"""
    like = next(n for n in modeltext.read(game()["waxbt_fxsonic.mdl"]).nodes if n.kind == "emitter")
    new = modeltext.Node("emitter", f"{(over or model).name[:22]}_light{len(model.nodes)}", over.name if over and over.name != model.name else model.name)
    new.values, new.tables = {k: list(v) for k, v in like.values.items()}, {k: [list(r) for r in rows] for k, rows in like.tables.items()}
    new.values |= {"position": [round(v, 4) for v in spot], "colorstart": [round(c / 255, 3) for c in color], "colorend": [round(c / 255, 3) for c in color], "sizestart": [round(wide, 3)], "sizeend": [round(wide, 3)]}
    model.nodes.append(new)


def tinted(lights, color):
    """Lights of the game in another color, each as strong and as pale as it was"""
    for node in lights:
        for word in ("colorstart", "colorend"):
            old = node.numbers(word, (1, 1, 1))
            pale = 0.6 * min(old) / max(0.01, *old)
            node.values[word] = [round(max(old) * (pale + (1 - pale) * c / 255), 3) for c in color]


def flare(model, color):
    """A soft light around the stones of a part"""
    for node in [n for n in painted_nodes(model) if any(field in GEMS for field, _ in faces_of(n))]:
        spots = [[float(v) for v in node.tables["verts"][int(i)][:3]] for face, (field, _) in zip(node.tables["faces"], faces_of(node)) if field in GEMS for i in face[:3]]
        wide = max(max(s[i] for s in spots) - min(s[i] for s in spots) for i in range(3))
        light_at(model, [(min(s[i] for s in spots) + max(s[i] for s in spots)) / 2 for i in range(3)], min(0.2, 1.1 * wide + 0.03), color, node)


def saved(code, page, files):
    """A picture for the game. How little it mirrors is in its alpha, and the .txi says what it mirrors"""
    look = shiny(page) if page.getchannel("A").getextrema()[0] < 250 else {"dds": dds(page)}
    files |= {f"{code}.{ending}": data for ending, data in look.items()}


def forged(cls, item, looks, light, code, names, before=None, haks=(), seat="", shining=None):
    """The look of a weapon or shield in other materials -> ({file: bytes}, {part: its number}, [notes]).
    looks: {role: words}. light: (red, green, blue) in which the blade shines by itself, or None. shining: {"gem" or "runes": the same}. before: {part: number} of an earlier version, which is replaced"""
    files, numbers, notes, pictures, bare = {}, {}, [], {}, None
    parts, shield, wooden = parts_of(cls, item, haks), cls.startswith("ash"), of_wood(cls)
    what_is = lambda field: role_of(field, wooden, shield, name == "Top") if field in FIELDS else "main"
    if "gem" in looks:
        parts, bare = with_gem(cls, parts, seat, haks)
        if cls == "ashto" and bare is None and parts[""][1] % 10 == 1:  # its gold sister has the gem in its middle
            parts, looks = {"": (cls, parts[""][1] + 1)}, {"main": "steel", "trim": "steel", **looks}
    for name, (stem, number) in parts.items():
        numbers[name], shape, blade = number, number // 10, name == "Top" or name == "Bottom" and cls in TWO_ENDS or not name
        if not there(f"{stem}_{number:03}.mdl", haks):  # ammunition is only a picture: the tip, the shaft and the feathers
            words = looks.get({"Middle": "grip", "Bottom": "trim"}.get(name, "blade")) or looks.get("main")
            if words and there(f"i{stem}_{number:03}.tga", haks):
                look = stuff(words, {"Middle": "grip", "Bottom": "trim"}.get(name, "main"))
                numbers[name] = new = (before or {}).get(name) or free_number(stem, shape, names)
                names |= {f"i{stem}_{new:03}.tga"}
                files[f"i{stem}_{new:03}.tga"] = modelbox.tga(icon(f"{stem}_{number:03}", dict.fromkeys(("main", "trim", "grip", "gem"), look), "main", light if blade else None, haks))
            continue
        if "trim" in looks and not shield and there(f"{stem}_{shape:02}2.mdl", haks) and (not blade or sum(v for k, v in shares(f"{stem}_{shape:02}2", haks).items() if k in TRIMS) < 0.75):
            number = shape * 10 + 2  # in the second color of each shape gold shows what the trim is
        elif there(f"{stem}_{shape:02}1.mdl", haks) and looks.keys() & {"main", "blade", "trim"} and not (shield and (number % 10 > 3 or "gem" in looks)):
            number = shape * 10 + 1
        source, has = f"{stem}_{number:03}", shares(f"{stem}_{number:03}", haks)
        mine = {role: looks[role] for role in ("main", "trim", "grip", "gem") if role in looks}
        roles = {what_is(field) for field in has} | ({"gem"} if name == bare else set()) | ({"trim", "gem"} if shield else set())
        if blade and "blade" in looks:
            mine["main" if "main" in roles else "trim"] = looks["blade"]  # the head of many a staff and club is nothing but fittings
        mine = {role: stuff(words, role, wooden) for role, words in mine.items() if role in roles}
        written = "runes" in looks and name in ({"wdbqs": "Bottom", "wmgst": "Middle"}.get(cls, "Top"), "", "Bottom" if cls in TWO_ENDS else "")
        shines, sparkles, in_runes = light if blade or name == "Middle" and cls in WOODEN[1:] else None, "gem" in roles and (shining or {}).get("gem"), written and (shining or {}).get("runes")
        if shines and "main" not in mine and swallows(color_of(source, haks), shines):
            mine["main"] = paintbox.stuff(f"#{bytes(round(130 + c * 0.45) for c in shines).hex()} {'wood' if wooden and what_is('wood') == 'main' else 'steel'}")
        if not mine and not shines and not written and not sparkles:
            continue
        model = modeltext.read(found_file(f"{source}.mdl", haks)[0])
        if name == bare:
            jeweled(model, name, 1.0 if cls.startswith("wsw") and cls != "wswdg" else 1.3 if not name else 0.7, cls in STAVES)
        ways = lengths(model) if any(look.grain for look in mine.values()) else {}
        numbers[name] = new = (before or {}).get(name) or free_number(stem, shape, names)
        names |= {f"{stem}_{new:03}.mdl"}
        if "gem" in mine and (own := [n for n in model.nodes if n.kind == "emitter"]):  # a wizard's staff has a light of its own
            tinted(own, sparkles or full(tone(mine["gem"])))
        elif sparkles:
            flare(model, sparkles)
        if sparkles:
            lit(model, wooden, sparkles, False, shield, "gem")
        if shines:
            lit(model, wooden, shines, "main" in mine, shield)
        picture_was = {id(node): str(node.values["bitmap"][0]).lower() for node in painted_nodes(model)}
        for node in painted_nodes(model):
            picture = str(node.values["bitmap"][0]).lower()
            key = picture, tuple(sorted((role, look.name) for role, look in mine.items())), tuple(sorted(f for f, way in ways.items() if way == "h")), name == "Top"
            if mine and key not in pictures:
                pictures[key] = f"{code}_{len(pictures) + 1}"
                if picture == SHEET:
                    page = sheet(mine, wooden, 1024 if wooden and not shield else 512, haks, ways, shield, name == "Top")
                else:
                    page = other_picture(picture, mine, wooden, 512, haks, ways.get(picture, "v"))
                saved(pictures[key], page, files)
            if mine:
                node.values["bitmap"] = [pictures[key]]
        if written:
            which = [role_of(field, wooden, shield, name == "Top") == "main" for field in FIELDS]
            main = {field for field, ok in zip(FIELDS, which) if ok}
            if runed(model, code, lambda node: [picture_was.get(id(node), SHEET) != SHEET or field in main for field, _ in faces_of(node)], in_runes, shield, 8 if name == "Bottom" else 0):
                if f"{code}_r.dds" not in files:
                    page = rune_picture(stuff(looks["runes"], "runes"), in_runes)
                    files |= {f"{code}_r.{ending}": data for ending, data in (glow(page) if in_runes else {"dds": dds(page)}).items()}
        files[f"{stem}_{new:03}.mdl"] = modeltext.write(renamed(model, f"{stem}_{new:03}"))
        gray = "trim" if wooden else max((r for r in roles if r not in ("trim", "gem")), key=lambda r: sum(v for k, v in has.items() if what_is(k) == r), default="main")
        look = icon(source, mine, gray, shines, haks, wooden) if name else front(f"{stem}_{new:03}", source, files, haks)
        files[f"i{stem}_{new:03}.tga"] = modelbox.tga(marked(look, in_runes or stuff(looks["runes"], "runes").mean) if written and name and f"{code}_r.dds" in files else look)
    if "runes" in looks and f"{code}_r.dds" not in files:
        notes.append("It has no flat place for runes")
    return files, numbers, notes


def free_number(stem, shape, names):
    """A color of this shape that is not taken: the toolset then still shows which shape it is"""
    for number in [*(shape * 10 + color for color in range(5, 10)), *(s * 10 + color for s in range(25, 9, -1) for color in range(1, 10) if s < 25 or color < 6)]:
        if not any(f"{pre}{stem}_{number:03}.{end}" in names for pre, end in (("", "mdl"), ("i", "tga"), ("i", "dds"))):
            return number
    raise ValueError(f"All numbers for the look of {stem} are taken")


def swallows(color, light):
    """Whether a light looks like another color on something of this color, as purple does on brown wood"""
    hue = lambda c: colorsys.rgb_to_hsv(*(v / 255 for v in c))[0]
    if not color or max(light) - min(light) < 60:
        return False
    away = abs(hue([a * (0.4 + 0.6 * b / 255) for a, b in zip(color, light)]) - hue(light))  # by day the sun falls on it, too
    return min(away, 1 - away) > 0.07


def lit(model, wooden, color, own, shield=False, what="main"):
    """Faces of the blade or the gem shine by themselves. They become a node of their own"""
    strong, nodes = 0.3 if own else 0.62, [n for n in painted_nodes(model) if n.kind == "trimesh"]
    roles = {id(node): [what if field in GEMS or str(node.values["bitmap"][0]).lower() != SHEET and what == "main" else role_of(field, wooden, shield, True) for field, _ in faces_of(node)] for node in nodes}
    if what == "main" and wooden is True and not any("main" in found for found in roles.values()):
        what = "trim"  # the iron end of a club, the tips of a bow
    for node in nodes:
        which = [role == what for role in roles[id(node)]]
        if not any(which):
            continue
        glows = node
        if not all(which):
            glows = modeltext.Node(node.kind, f"{node.name[:28]}_lit", node.parent)
            glows.values, glows.tables = {k: list(v) for k, v in node.values.items()}, {k: [list(row) for row in rows] for k, rows in node.tables.items()}
            glows.tables["faces"] = [f for f, w in zip(node.tables["faces"], which) if w]
            node.tables["faces"] = [f for f, w in zip(node.tables["faces"], which) if not w]
            for one in (node, glows):
                tidy(one)
            model.nodes.append(glows)
        glows.values["selfillumcolor"] = [round(c / 255 * strong, 3) for c in color]


def tidy(node):
    """Takes away the corners that no face needs"""
    for table, places in (("verts", range(0, 3)), ("tverts", range(4, 7))):
        if table not in node.tables:
            continue
        used = sorted({int(f[i]) for f in node.tables["faces"] for i in places})
        new = {old: n for n, old in enumerate(used)}
        node.tables[table] = [node.tables[table][n] for n in used]
        for face in node.tables["faces"]:
            for i in places:
                face[i] = new[int(face[i])]


# ---- the icon ------------------------------------------------------------------------------------------------
UPRIGHT = lambda q: (q[2], -q[0], -q[1])  # as one holds it, from the way it lies in its file


def marked(picture, color):
    """Small runes along what an icon shows"""
    dots = [(n % picture.width, n // picture.width) for n, dot in enumerate(picture.getchannel("A").get_flattened_data()) if dot > 128]
    if len(dots) < 20:
        return picture
    x, y = (sum(d[i] for d in dots) / len(dots) for i in (0, 1))
    xx, yy, xy = (sum((d[i] - (x, y)[i]) * (d[k] - (x, y)[k]) for d in dots) / len(dots) for i, k in ((0, 0), (1, 1), (0, 1)))
    turn = math.atan2(2 * xy, xx - yy) / 2  # the way it is long
    long, picture, bright_ = 2 * math.sqrt(max(xx, yy)), picture.copy(), tuple(round(90 + 0.65 * c) for c in color[:3])
    pen, many = ImageDraw.Draw(picture), max(2, min(5, round(long / 5)))
    for n in range(many):
        far = ((n + 0.5) / many - 0.5) * 1.3 * long
        px, py = round(x + far * math.cos(turn)), round(y + far * math.sin(turn))
        if 1 < px < picture.width - 2 and 1 < py < picture.height - 3 and picture.getpixel((px, py))[3] > 128:
            pen.line((px - 1, py - 2, px - 1, py + 2), fill=(*bright_, 255))
            pen.line((px, py - 2 + 2 * (n % 2), px + 1, py - 1 + 2 * (n % 2)), fill=(*bright_, 255))
    return picture


def solid(material):
    """For our own pictures: how little something mirrors isn't how see-through it is. Of runes only what is written stays, not the soft light around it -> whether it is runes"""
    if paint := material.picture:
        runes = material.name.endswith("_r")
        paint.putalpha(paint.getchannel("A").point(lambda v: 255 if v > 165 else 0) if runes else 255)
        return runes


def front(name, source, files, haks=()):
    """The picture of a shield for the inventory: what one sees of it from the front"""
    parts = [p.moved(UPRIGHT) for p in modelbox.of_game(name, files)]
    for part in parts:
        solid(part.material)
    return modelbox.icon(parts, opened(f"i{source}", haks).size, (0, 0))


def icon(source, looks, gray, shines, haks=(), wooden=False):
    """The game's own picture for the inventory, in the new materials. gray: what its gray dots stand for"""
    old = opened(f"i{source}", haks).convert("RGBA")
    dots, sort = list(old.get_flattened_data()), []
    for r, g, b, a in dots:
        high, low = max(r, g, b), min(r, g, b)
        if a < 8 or high < 26:
            sort.append(None)
            continue
        much = (high - low) / high
        turn = 0 if high == low else ((g - b) / (high - low) % 6 if high == r else (b - r) / (high - low) + 2 if high == g else (r - g) / (high - low) + 4) * 60
        if wooden and "gem" in looks and much > 0.12 and 150 < turn < 290:  # the crystal of a staff
            sort.append("gem")
            continue
        sort.append(gray if much < 0.33 else "trim" if 30 <= turn < 70 else ("main" if wooden else "trim" if source[-1] == "3" else "grip") if 8 <= turn < 30 or wooden and turn < 45 else "gem" if much > 0.6 else gray)
    middle = {role: max(40.0, sum(max(d[:3]) for d, s in zip(dots, sort) if s == role) / max(1, sort.count(role))) for role in set(sort) - {None}}
    out = []
    for (r, g, b, a), role in zip(dots, sort):
        if look := looks.get(role):
            light = max(r, g, b)
            white = max(0.0, (light - 165) / 90) * (0.55 if look.kind in ("metal", "polished") else 0.15)
            r, g, b = (round(min(255, c * light / middle[role]) * (1 - white) + 255 * white) for c in tone(look))
        elif role == gray and shines:
            r, g, b = (round(min(255, 0.45 * v + 0.75 * c * max(r, g, b) / 255)) for v, c in zip((r, g, b), shines))
        out.append((r, g, b, a))
    new = Image.new("RGBA", old.size)
    new.putdata(out)
    if shines:
        halo = new.getchannel("A").point(lambda v: 255 if v > 100 else 0).filter(ImageFilter.GaussianBlur(max(1.5, old.width / 20))).point(lambda v: min(150, v))
        page = Image.merge("RGBA", (*Image.new("RGB", old.size, tuple(shines)).split(), halo))
        page.alpha_composite(new)
        new = page
    return new


# ---- glow ----------------------------------------------------------------------------------------------------
def full(color):
    """The color as light: as bright as it can be, and without the gray in it, unless it is a pale one"""
    pure = min(0.85, max(0.0, 1.5 * ((max(color) - min(color)) / max(1, *color) - 0.15)))
    color = [c - pure * min(color) for c in color]
    return tuple(round(255 * c / max(1, *color)) for c in color)


def effect(glow, table, haks=()):
    """(the row of iprp_visualfx.2da, {file: bytes}) of a glow. New ones get a row in the table and a model for every weapon"""
    if isinstance(glow, int):
        return glow, {}
    form, color = glow
    if color is None and form in OWN:
        return OWN[form], {}
    color = full(color or PLAIN[form])
    if form == "glow" and math.dist(color, (72, 255, 0)) < 50:
        return 0, {}  # the game's acid looks just like that
    _, letter, like = FORMS[form]
    short = tuple(round(c / 17) for c in color)
    suffix = letter + "".join(f"{c:x}" for c in short)
    at = table.column("ModelSuffix")
    row = next((n for n, r in enumerate(table.rows) if str(r[at] or "").lower() == suffix), None)
    if row is not None:
        return row, {}
    color = tuple(c * 17 for c in short)
    name = min(NAMES, key=lambda n: math.dist(colors.lab(color)[1:], colors.lab(bytes.fromhex(NAMES[n][1]))[1:]))
    row = len(table.rows)
    cells = {"Label": f"{form}_{bytes(color).hex()}", "Name": str(NAMES[name][0]), "ModelSuffix": suffix}
    table.rows.append([cells.get(column) for column in table.columns])
    files = {"iprp_visualfx.2da": table.data()}
    for file in sorted(n for n in game() if n.endswith(f"_fx{like}.mdl")):
        cls = file.split("_fx")[0]
        files[f"{cls}_fx{suffix}.mdl"] = modeltext.write(colored(modeltext.read(game()[file]), f"{cls}_fx{suffix}", form, color))
    for old, new in GRAY.items():
        if form == {"fxpa_flame00": "flames", "fxpa_lightning2": "lightning"}[old]:
            picture = opened(old).convert("RGB")
            top = Image.merge("RGB", [functools.reduce(ImageChops.lighter, picture.split())] * 3)
            files[f"{new}.tga"], files[f"{new}.txi"] = modelbox.tga(top), b"downsamplemax 0\r\ndownsamplemin 0"
    return row, files


def colored(model, name, form, color):
    """An effect of the game in another color"""
    white, dark = {"glow": (0.04, 0.6), "flames": (0.35, 0.9), "mist": (0.45, 0.8), "lightning": (0.55, 0.9), "sparks": (0.1, 0.55), "stars": (0.25, 0.8)}[form]
    start, end = [white + (1 - white) * c / 255 for c in color], [dark * c / 255 for c in color]
    model = renamed(model, name)
    if form == "glow":  # without the drops of acid
        falls = {n.name for n in model.nodes if n.kind == "emitter" and n.numbers("mass", (0,))[0] > 0.5}
        model.nodes = [n for n in model.nodes if n.name not in falls]
    for node in model.nodes:
        if node.kind != "emitter":
            continue
        node.values["colorstart"], node.values["colorend"] = [round(v, 3) for v in start], [round(v, 3) for v in end]
        picture = str((node.values.get("texture") or [""])[0]).lower()
        if picture in GRAY:
            node.values["texture"] = [GRAY[picture]]
    return model


def glows(row):
    """The effect as it stands in an item"""
    return gff.Struct(0, PropertyName=gff.Word(VISUAL), Subtype=gff.Word(row), CostTable=gff.Byte(0), CostValue=gff.Word(0), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))


# ---- all of it -----------------------------------------------------------------------------------------------
def shine_of(glow):
    """The color of the light on the blade itself"""
    if glow is None:
        return None
    if isinstance(glow, int):
        return {0: (72, 255, 0), 1: (170, 210, 255), 2: (150, 170, 255), 3: (255, 140, 40), 5: (255, 220, 150), 6: (255, 40, 40)}.get(glow)
    return full(glow[1]) if glow[1] else {"flames": (255, 140, 40), "mist": (170, 210, 255), "lightning": (150, 170, 255), "stars": (255, 220, 150)}.get(glow[0]) or PLAIN[glow[0]]


def in_the_game(item, color, haks=()):
    """{"ModelPart3": 12} if the game has this shape in that color, or None"""
    try:
        found = {} if re.search(paintbox.AGED, color) or paintbox.materials_in(color) and not re.search(r"\b(?:steel|gold|copper)\b", color) else wardrobe.weapon_fields(item, {"Color": color}, haks)
    except (ValueError, KeyError, TypeError):
        return None
    return {f"ModelPart{n}": int(item[f"ModelPart{n}"]) // 10 * 10 + found[f"cbWeapon{part}Color"] for part, n in wardrobe.PLACE.items() if f"cbWeapon{part}Color" in found} or None


def new_item(wish, code, title, hak, tables, haks=(), own=None, sentence="", names=None):
    """-> ({file: bytes}, [what to say]) of a blueprint for this wish. own: the module's files. If this item is there already, it keeps all but its look"""
    resref, own = wish.row["resref"].lower(), own or {}
    base, kind = load_gff(own.get(f"{resref}.uti") or found_file(f"{resref}.uti", haks)[0])
    cls = str(wardrobe.base_items(haks)[int(base["BaseItem"])]["ItemClass"]).lower()
    old, mine, before = load_gff(own[f"{code}.uti"])[0] if f"{code}.uti" in own else None, hakbox.hak_path(hak).stem, {}
    if old and int(old["BaseItem"]) == int(base["BaseItem"]):
        ours = hakbox.all_names(hak)
        before = {part: number for part, (stem, number) in parts_of(cls, old, (mine, *haks)).items() if f"i{stem}_{number:03}.tga" in ours}
        fields = old
        fields |= {k: v for k, v in base.items() if "ModelPart" in k}
    else:
        fields, old = base, None
    files, said, looks = {}, [], dict(wish.looks)
    light = shine_of(wish.glow) if looks or isinstance(wish.glow, tuple) and wish.glow[1] else None  # the game's own flames need nothing new
    if wish.shape and (other := shaped(cls, {k: int(v) for k, v in fields.items() if k.startswith("ModelPart")}, wish.shape, haks)):
        fields |= {k: gff.Byte(v) for k, v in other.items()}
    fields |= {f"ModelPart{n}": gff.Byte(number) for n, number in zip((3, 2, 1), wish.parts) if number}
    shining = {what: full(color) for what, color in wish.shining.items()}
    if cls == "wmgrd" and "main" in looks:  # a golden scepter is golden all over
        looks.setdefault("trim", looks["main"])
    if of_wood(cls) == "staff" and light and not isinstance(wish.glow, int) and wish.glow[0] == "glow":  # a wizard's staff shines with its stone
        looks.setdefault("gem", "#" + bytes(light).hex())
        shining.setdefault("gem", light)
    if light and not looks.keys() & {"main", "blade"} and not of_wood(cls) and not isinstance(wish.glow, int) and wish.glow[1]:
        looks["blade"] = "#" + bytes(round(0.5 * a + 0.5 * b) for a, b in zip(light, (128, 132, 140))).hex()  # the steel takes the color of its light
    if looks.keys() == {"main"} and not light and (numbers := in_the_game(fields, looks["main"], haks)):
        fields |= {field: gff.Byte(number) for field, number in numbers.items()}
    elif looks or light or shining:
        files, numbers, said = forged(cls, fields, looks, light, modelbox.short(code), modelbox.taken(hak, haks) if names is None else names, before, haks, wish.seat, shining)
        fields |= {f"ModelPart{wardrobe.PLACE.get(part, 1)}": gff.Byte(number) for part, number in numbers.items()}
    fields |= {f"xModelPart{n}": gff.Word(int(fields[f"ModelPart{n}"])) for n in (1, 2, 3) if f"xModelPart{n}" in fields}
    effects = [p for p in ([] if wish.row.get("bare") and not old else fields.get("PropertiesList", [])) if int(p["PropertyName"]) != VISUAL or not old and wish.glow is None]
    if wish.glow is not None:
        row, more = effect(wish.glow, tables("iprp_visualfx"), haks)
        files |= more
        effects.append(glows(row))
        if not any(n.startswith(f"{cls}_fx") for n in [*game(), *files]):
            said.append("The game shows no effects around this kind of weapon: only its blade shines")
    fields["PropertiesList"] = gff.List(effects)
    powers = [one for step in (sentence.split(" | ")[-1:] if old else sentence.split(" | ")) for one in magic.taken(step, haks)[1]]
    said += magic.put_on(fields, powers, haks)
    if powers and (hit := re.search(RARITY, sentence.split(" | ")[-1], re.I)):
        said.append(f"{hit[0]!r} did nothing here: make_finds knows rarities, and gives a color of the name, a story and magic that fits a level, beside what you name")
    name = gff.CExoLocString(0xFFFFFFFF, {modelbox.GenderedLanguage(modelbox.Language.ENGLISH, modelbox.Gender.MALE): title})
    fields |= {"TemplateResRef": gff.ResRef(code), "LocalizedName": name, "Comment": gff.CExoString(footprint.with_wish(old.get("Comment", "") if old else "", sentence, MARK))} | ({} if old else {"Tag": gff.CExoString(code.upper())})
    out = io.BytesIO()
    gfftree.write(out, fields, kind)
    files[f"{code}.uti"] = out.getvalue()
    return files, said


class Forged(NamedTuple):
    code: str
    title: str
    wish: Wish
    said: list[str]
    fresh: bool
    picture: Image.Image
    was: str = ""  # its title before


def those_of(own):
    """{code: (title, the sentence it was made from)} of the items made here. own: the module's files"""
    out = {}
    for file, data in (own or {}).items():
        if file.endswith(".uti") and MARK.encode() in data:
            out[file[:-4]] = title_of(data), footprint.wish_in(load_gff(data)[0].get("Comment", ""), MARK)
    return out


def title_of(data):
    """The name of an item, from its file"""
    from palette import text_of
    name = load_gff(data)[0]["LocalizedName"]
    return colortext.title(name) or text_of(name.strref)


def plain_words(text):
    return re.sub(IDLE, "", " ".join(re.sub(r"[.!?]+$", "", str(text).lower()).split()) + " ").strip()


def made_before(sentence, own):
    """The code of the item that was made from this very sentence, or None"""
    return next((code for code, (_, before) in those_of(own).items() if plain_words(before) == plain_words(sentence)), None)


def changed(old, sentence, rows, own=None, haks=()):
    """An older wish with what a sentence changes about it: "with a green glow", "red instead of black", "no glow but a ruby". None if it says nothing about its look"""
    look, powers = magic.taken(sentence, haks)
    if powers and re.match(r"an? ", look):  # "with haste and a red gem": what is left of it is still set into it
        look = f"with {look}"
    sentence, wish = re.sub(r"\s+(?:instead of|rather than|not) .*$", "", look.strip().rstrip(".!").lower()), None
    off = r"\b(?:no|no longer|without|remove|stop\w*)\b(?: \w+){0,2} ??"
    for clause in re.split(r"\s*[,;]\s*|\s+(?:but|and)\s+", sentence) if re.search(off, sentence) else [sentence]:
        old, kind = wish or old, old.row["path"][-1].lower()
        less = {role for role, pattern in ROLES.items() if re.search(rf"{off}(?:{pattern})\b", clause)}
        dark = re.search(rf"{off}(?:glow\w*|light|shin\w+|flames?|sparks?|lightning|mist|stars)\b", clause)
        if less or dark:
            wish = old._replace(looks={k: v for k, v in old.looks.items() if k not in less}, unused=[], **({"glow": None, "shining": {}, "tone": ""} if dark else {"shining": {k: v for k, v in old.shining.items() if k not in less}}))
            continue
        said = " ".join(re.sub(r"\b(?:instead|now|but|make it|please)\b", " ", clause).split())
        ways = [f"{said} {kind}", f"{kind} {said}", f"{kind} with {said}"]
        if re.match(r"(?:with|in|of|that|which|has|have)\b", said):  # "with a ruby" sets one into it, and "ruby" is what it is made of
            ways = [ways[1], ways[0]]
        new = next(filter(None, (understood(way, rows, own, haks) for way in ways)), None) if said else None
        if new and "main" in new.looks and "blade" in old.looks and not old.looks.keys() & {"main"} | new.looks.keys() & {"blade"}:  # "red instead"
            new.looks["blade"] = new.looks.pop("main")
        if new and (new.looks or new.glow is not None or new.shape):
            wish = old._replace(looks=old.looks | new.looks, shape=new.shape or old.shape, seat=new.seat or old.seat, unused=new.unused, shining=old.shining | new.shining, glow=old.glow if new.glow is None else new.glow,
                                tone=old.tone if new.glow is None else new.tone)
    return wish


def code_of(title):
    """A short file name that is no word for a weapon: "battleaxe" shall go on meaning the game's"""
    code, words = naming.code_of(title), [w for w in re.sub(r"[^a-z0-9 ]", "", title.lower()).split() if w not in ("the", "a", "an", "of", "and", "with")]
    if "_" in code or not words or len(words) == 1 and code not in wardrobe.base_names() and code not in wardrobe.COMMON:
        return code
    return ("_".join((words[0], words[-1])) if len(words) > 1 else f"my_{code}")[:13].rstrip("_")


def steps_of(history, rows, own=None, haks=()):
    """[the wish an item began with, that after the first change, ...] from all that was said about it"""
    first, *more = history.split(" | ")
    shapes = re.search(r"\s*\[(\d+) (\d+) (\d+)\]$", first)
    if not (wish := understood(first[:shapes.start()] if shapes else first, rows, own, haks)):
        return []
    out = [wish._replace(parts=tuple(int(n) for n in shapes.groups())) if shapes else wish]
    for step in more:
        out.append(changed(out[-1], step, rows, own, haks) or out[-1])
    return out


def own_title(wish):
    """The name it gets by itself"""
    return wardrobe.titled(f"{named_for(wish.looks, wish.glow, wish.tone)} {wish.noun}".strip())


def titled_so(name, rows, own=None, haks=()):
    """The code of the module's own weapon or shield with that title or file name, or None. The titles that it had before its look was changed mean it, too"""
    name = str(name or "").strip().lower()
    if not name:
        return None
    ours = those_of(own)
    if made := next((code for code, (title, _) in ours.items() if name in (title.lower(), code)), None):
        return made
    if made := next((r["resref"].lower() for r in rows if r["tab"] == "Custom" and name in (r["path"][-1].lower(), r["resref"].lower())
                     and f"{r['resref'].lower()}.uti" in (own or {}) and is_forged(load_gff(own[f"{r['resref'].lower()}.uti"])[0], haks)), None):
        return made
    others = [r for r in rows if r["resref"].lower() not in ours]
    was = [code for code, (_, said) in ours.items() if " | " in said and any(name in (wish.title.lower(), own_title(wish).lower()) for wish in steps_of(said, others, own, haks))]
    return was[0] if len(was) == 1 else None


def wish_of(name, sentence, rows, own=None, haks=()):
    """-> (Wish or None, all that was said about it, which its comment keeps): understood(), or for the name of an item of the module what shall change about it"""
    ours = those_of(own)
    others = [r for r in rows if r["resref"].lower() not in ours]
    many, one = naming.how_many(sentence)
    if many > 1:  # "two red longswords with a glow": each of them is a red longsword
        head = re.split(r"(?=[,.;]|\s(?:with|of|in|made|that|which|and|on|from)\b)", one, maxsplit=1)
        sentence = naming.each_of(head[0], many) + "".join(head[1:])
    if wish := understood(sentence, others, own, haks):
        return wish, sentence
    if not (code := titled_so(name, rows, own, haks)):
        return None, sentence
    before = ours[code][1] if code in ours else ""
    if not before:  # made by hand: its kind and its shapes
        item = load_gff(own[f"{code}.uti"])[0]
        before = f"{wardrobe.base_items(haks)[int(item['BaseItem'])]['label']} [{' '.join(str(int(item.get(f'ModelPart{n}', 0))) for n in (3, 2, 1))}]"
    steps, title = steps_of(before, others, own, haks), ours[code][0] if code in ours else title_of(own[f"{code}.uti"])
    given = code not in ours or not steps or title.lower() not in (steps[0].title.lower(), own_title(steps[-1]).lower())  # somebody named it
    if wish := steps and (changed(steps[-1], sentence, others, own, haks) or magic.taken(sentence, haks)[1] and steps[-1]._replace(unused=[])) or None:
        taken = {old.lower() for other, (old, _) in ours.items() if other != code} | {r["path"][-1].lower() for r in others}
        wish = wish._replace(changes=code, title=title if given or own_title(wish).lower() in taken else own_title(wish))
    return wish, f"{before} | {sentence}"


def item_rows(own=None, haks=()):
    from palette import rows
    return rows("item", own or {}, list(haks))


def built(wishes, hak="my_things", tables=None, own=None, haks=()):
    """-> ({file for the hak: bytes}, {blueprint for the module: bytes}, [Forged]). wishes: [(a name or "", the sentence, Wish)]. tables: gives a table by its
    name, the same one each time. own: the module's files"""
    files, blueprints, out, known, names = {}, {}, [], those_of(own), modelbox.taken(hak, haks) | set(own or {})
    for name, _, wish in wishes:
        if (code := wish.changes or titled_so(name, item_rows(own, haks), own, haks)) and code not in known:
            known[code] = title_of(own[f"{code}.uti"]), ""
    mine = hakbox.all_names(hak) | {f"{code}.uti" for code in known}
    for name, sentence, wish in wishes:
        if name.strip().lower() in known:  # its file name
            name = known[name.strip().lower()][0]
        code, title = (wish.changes, wish.title) if wish.changes else naming.named(name or wish.title, sentence, bool(name), known, names - mine, code_of)
        was = known[code][0] if code in known else title
        more, said = new_item(wish, code, title, hak, tables, haks, own, sentence, names)
        if wish.unused:
            said.append("Not used: " + ", ".join(repr(w) for w in wish.unused))
        out.append(Forged(code, title, wish, said, code not in known, shown(files | more, code, haks), was))
        blueprints[f"{code}.uti"] = more.pop(f"{code}.uti")
        files |= more
        known[code] = title, sentence
    return files, blueprints, out


def told_of(made):
    """What was understood, for the answer"""
    wish, looks = made.wish, []
    for role, words in wish.looks.items():
        looks.append(words if role == "main" else f"{'glowing ' if role in wish.shining else ''}{role} {words}")
    if wish.shape:
        looks.append(f"{wish.shape} shape")
    if wish.glow is not None:
        looks.append(GLOWING[wish.glow].lower() if isinstance(wish.glow, int) else wish.glow[0] + (f" in {wish.tone or colors.called(full(wish.glow[1]))} (#{bytes(full(wish.glow[1])).hex()})" if wish.glow[1] else ""))
    return " ".join([f"{'Made' if made.fresh else 'Changed'} {made.title!r}{f' (was {made.was!r})' if made.was not in ('', made.title) else ''}, blueprint {made.code}, from {wish.row['path'][-1]}: {', '.join(looks) or 'as it is'}.", *(f"{s}." for s in made.said)])


def picture_of(things):
    """Several next to each other"""
    page = Image.new("RGB", (sum(t.picture.width for t in things[:5]), max(t.picture.height for t in things[:5]) + 16), "#20242e")
    x = 0
    for thing in things[:5]:
        page.paste(thing.picture, (x, 0))
        ImageDraw.Draw(page).text((x + 6, page.height - 14), f"{thing.title} ({thing.code})"[:thing.picture.width // 6], fill="#ffffff")
        x += thing.picture.width
    return page


WHOLE = "color", "metal"  # what colors all of it


def asked(values):
    """The settings of an item that only a new look can give: {"Glow": "green"}, and then its color, too"""
    own = {name: value for name, value in values.items() if name.strip().lower() in ("glow", "blade", "trim", "grip", "gem", "runes", "handle", "hilt")}
    return own | {name: value for name, value in values.items() if own and name.strip().lower() in WHOLE and not str(value).strip().isdigit()}


def in_words(look, what=""):
    """ "gold longsword with a green glow and a silver trim" """
    words = [f"{'no' if str(value).strip().lower() in ('', 'no', 'none', 'false') else 'a ' + str(value).strip()} {name.strip().lower()}" for name, value in look.items() if name.strip().lower() not in WHOLE]
    color = [str(value).strip() for name, value in look.items() if name.strip().lower() in WHOLE][:1]
    return " ".join([*color, *([what] if what else []), "with " + " and ".join(re.sub(r"^a (?=[aeiou])", "an ", re.sub(r"^a true ", "a ", w, flags=re.I)) for w in words)])


class Need(NamedTuple):
    slot: str  # "left hand: " or ""
    code: str  # the item made from the same sentence before, or ""
    sentence: str
    wish: Wish | None


def needed(phrase, rows, own=None, haks=()):
    """-> Need if somebody shall hold something that the editor alone can't make, else None"""
    slot, text = "", " ".join(str(phrase or "").split())
    if (named := re.match(r"([A-Za-z][\w -]{1,24}?)\s*[:=]\s*(.*)$", text)) and wardrobe.slot_of(named[1]):
        slot, text = f"{named[1]}: ", named[2]
    if code := made_before(text, own):
        return Need(slot, code, text, None)
    try:
        wear = wardrobe.understood(text, rows)
        if not wear.row or not wear.dyes or not is_forged(item := wardrobe.blueprint(wear.row["resref"], own or {}, haks), haks):
            return None
        if wear.dyes.keys() <= {"Color", "Metal", *wardrobe.PLACE} and wardrobe.weapon_fields(item, wear.dyes, haks):
            return None
    except ValueError:
        pass
    wish, _ = wish_of("", text, rows, own, haks)
    return Need(slot, "", text, wish) if wish and (wish.looks or wish.glow is not None or wish.shape or magic.taken(text, haks)[1] or re.match(r"[^:]{2,40}:\s", text)) else None  # or only a name of its own


# ---- for the shelf -------------------------------------------------------------------------------------------
def claims(name, sentence, own):
    haks = tuple(bench.module_haks())
    return bool(wish_of(name, sentence, item_rows(own, haks), own, haks)[0])


def name_alone(name, rows, own=None, haks=()):
    """-> (the name, what was said about the thing behind it): "Winterbite with a red glow and 1d6 cold damage" is no name"""
    def looks(words):
        wish = understood(f"longsword with {words}", rows, own, haks)
        return bool(wish and not wish.unused and (wish.looks or wish.glow is not None))
    return magic.named(name, haks, looks)


def made(rows, tools):
    items, wishes = item_rows(tools.own, tools.haks), []
    for name, sentence in rows:
        name, more = name_alone(name, items, tools.own, tools.haks)
        sentence = f"{sentence}, {more}" if more else sentence
        wish, said = wish_of(name, sentence, items, tools.own, tools.haks)  # said: with all that was said about it before
        if not wish:
            raise ValueError(f"No weapon or shield is understood in {sentence!r}. Nothing was changed. Such as 'a black battleaxe with gold trim and a purplish red glow', or for the "
                             "name of a weapon of the module 'with a green glow'.")
        many = naming.how_many(sentence)[0]
        wishes.append((many, (naming.each_of(name, many), said, wish)))
    files, blueprints, out = built([wish for _, wish in wishes], tools.hak, tools.table, tools.own, tools.haks)
    return files, blueprints, [Thing(n, one.code, one.title, one.fresh, told_of(one), picture_of(out) if not n and tools.pictures else None, many, hint=f"To change it: make_thing again with name={one.title!r}.")
                               for n, (one, (many, _)) in enumerate(zip(out, wishes))]


def worn(phrase, rows, own, haks):
    return (need.slot, need.code, need.sentence) if (need := needed(phrase, rows, own, haks)) else None


def of_settings(values, what=""):
    return (look, in_words(look, what)) if (look := asked(values)) else None


MAKER = Maker(claims, made, apart=True, worn=worn, asked=of_settings)


def shown(files, code, haks=(), size=(300, 420)):
    """How the item looks from its flat side, with its glow, and its picture for the inventory"""
    item = load_gff(files[f"{code}.uti"])[0]
    cls = str(wardrobe.base_items(haks)[int(item["BaseItem"])]["ItemClass"]).lower()
    more, dull, shining, icons, light = {n: d for n, d in files.items() if n.endswith((".mdl", ".dds", ".tga", ".txi"))}, [], [], None, None
    for stem, number in parts_of(cls, item, haks).values():
        name = f"{stem}_{number:03}"
        for lit_ones in (False, True) if f"{name}.mdl" in more or there(f"{name}.mdl", haks) else ():
            model = modeltext.read(more.get(f"{name}.mdl") or found_file(f"{name}.mdl", haks)[0])
            glowing = {n.name for n in painted_nodes(model) if max(n.numbers("selfillumcolor", (0, 0, 0))) > 0.2}
            for node in painted_nodes(model):
                if (node.name in glowing) != lit_ones:
                    node.tables["faces"] = []
                elif lit_ones:
                    light = light or node.numbers("selfillumcolor")
            if lit_ones and not glowing:
                continue
            for part in modelbox.of_game(name, more | {f"{name}.mdl": modeltext.write(model)}):
                if solid(part.material) and lit_ones:
                    light = [c / 255 for c in ImageStat.Stat(part.material.picture.convert("RGB"), part.material.picture.getchannel("A")).mean]
                (shining if lit_ones else dull).append(part.moved(UPRIGHT))
        ending = next((e for e in ("tga", "dds") if f"i{name}.{e}" in files or there(f"i{name}.{e}", haks)), None)
        if ending:
            piece = read_picture(files.get(f"i{name}.{ending}") or found_file(f"i{name}.{ending}", haks)[0], f"i{name}.{ending}").convert("RGBA")
            icons = icons or Image.new("RGBA", piece.size)
            icons.alpha_composite(piece if piece.size == icons.size else piece.resize(icons.size))
    for part in shining:
        if part.material.name.endswith("_r"):
            part.material.shines = True
            continue
        rgb = part.material.picture.convert("RGB").split()
        part.material.picture = Image.merge("RGB", [c.point(lambda v, s=s: min(255, round(v * (0.7 + 1.5 * s) + 45 * s))) for c, s in zip(rgb, light)]).convert("RGBA")
        part.material.shines = True
    page, view = Image.new("RGBA", (size[0] + (icons.width + 16 if icons else 0), size[1]), "#2a2f3c"), glb.angle(18, 6)
    if shining:
        shape = glb.draw(shining, size, view, 0.1, frame=dull + shining).getchannel("A")
        color = tuple(round(255 * c / max(light)) for c in light)
        for blur, strong in ((26, 1.5), (9, 0.8)):
            page.paste(Image.new("RGB", size, color), mask=shape.filter(ImageFilter.GaussianBlur(blur)).point(lambda v, s=strong: min(200, round(v * s))))
    if dull or shining:
        page.alpha_composite(glb.draw(dull + shining, size, view, 0.1))
    elif icons:  # arrows have no model of their own
        page.alpha_composite(icons.resize([s * 3 for s in icons.size], Image.Resampling.LANCZOS), ((size[0] - icons.width * 3) // 2, 20))
    if icons:
        page.alpha_composite(icons, (size[0] + 8, 8))
    return page.convert("RGB")
