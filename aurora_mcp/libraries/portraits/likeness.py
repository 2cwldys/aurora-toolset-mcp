"""A portrait of somebody as they really look, painted from their own file: their face, hair, clothes and armor. Or a picture of the user's own, cut to the shape that the game takes.

The game has each portrait in five sizes, twice as high as wide, and shows the upper 25 of 32 parts of it. In the two smallest only the face is left, or nobody would know them."""
import hashlib
import random
import re
from typing import NamedTuple

from PIL import Image, ImageChops, ImageColor, ImageOps, ImageStat

import allowed
import doll
import easel
import glb
import modelbox
import wardrobe

SIZES = {"h": 256, "l": 128, "m": 64, "s": 32, "t": 16}  # the letter at the end of the file, and how many dots wide it is
SMALL = "st"
HEAD = r"head|skull|jaw|snout"  # what the nodes and bones of a head are called, also those of animals
TONES = ((78, 60, 46), (48, 62, 82), (56, 68, 46), (88, 42, 46), (98, 80, 46), (68, 50, 78), (66, 70, 76))  # what may be behind them: umber, slate, moss, wine, ochre, plum, steel
COLORS = {"wine": "#5a1f2b", "cream": "#e8dcc0", "rust": "#8a4326", "ochre": "#9a7a35", "umber": "#5e4630", "moss": "#4c5c34", "slate": "#3f4c5f", "charcoal": "#2c2e33", "amber": "#b07a24", "emerald": "#1f6b46",
          "sapphire": "#274b8f", "ruby": "#8a1f33", "scarlet": "#a5231f", "sand": "#b79f73", "bronze": "#8c6a3a", "copper": "#9a5a35", "blood red": "#6b1414", "rose": "#b5707c"}
SLOTS = {"helmets?|helms?|hats?|hoods?|headdress|crown|mask": ("head",), "cloaks?|capes?|mantles?": ("cloak",), "weapons?|swords?|axes?|bows?|staff|staffs|spears?": ("right hand", "left hand"),
         "shields?|torch|torches|lantern": ("left hand",)}

THEIRS = r"(?:their|his|her|its)\s+(?:(?:own|real|true|actual)\b\s*)+(?:face|look)?"  # "his own real face"
OWN = re.compile(r"[,;]?\s*(?:\b(?:and|who|each|all|both|with|has|have|having|gets?|got|also|give (?:him|her|them|it)|paint(?: me)?|make)\s+)*(?:\ban?\s+|\bthe\s+|\btheir\s+|\bhis\s+|\bher\s+|\bits\s+)?"
                 rf"(?:\b(?:own|painted|real|matching|fitting|custom|new)\s+portraits?\b(?:\s+of\s+{THEIRS})?"
                 rf"|\bportraits?\s+(?:of\s+{THEIRS}|that\s+(?:shows|looks|fits|matches)\b(?:\s+(?:like\s+)?(?:{THEIRS}|him|her|them|it))?))", re.I)
BEHIND = re.compile(r"\s*((?:on|before|against|in front of)\s+(?:an?\s+|the\s+)?((?:(?:very dark|dark|deep|light|pale|bright)\s+)?(?:blood red|[a-z]+))(?:\s+(?:background|backdrop|wall|curtain))?)(?=\s*(?:[,.;]|$|\band\b))", re.I)


class How(NamedTuple):
    """How it shall be painted"""
    near: str = ""       # "face", "" for head and shoulders, "half", "whole"
    side: float = 24.0   # degrees that they look to the side: to the left of the picture, as most of the game's own do
    back: tuple = ()     # the color behind them, or () for one that fits
    bare: tuple = ()     # the slots of what they don't wear for it


# ---- what was said ------------------------------------------------------------------------------------
def color_in(words):
    """(red, green, blue) of "dark red", or ()"""
    strong, word = re.match(r"(?:(very dark|dark|deep|light|pale|bright)\s+)?(.+)$", words.strip().lower()).groups()
    try:
        color = ImageColor.getrgb(COLORS.get(word) or word.replace(" ", ""))[:3]
    except ValueError:
        return ()
    times, more = {"very dark": (0.3, 0), "dark": (0.5, 0), "deep": (0.65, 0), "light": (0.7, 90), "pale": (0.6, 110), "bright": (1.1, 10)}.get(strong, (1, 0))
    return tuple(min(255, round(v * times + more)) for v in color)


def how_of(words):
    """"closer, without helmet, on dark red" -> (How, [words that say nothing here])"""
    text, how = f" {' '.join(str(words).lower().split())} ", How()

    def take(pattern):
        nonlocal text
        hit = re.search(pattern, text)
        if hit:
            text = f"{text[:hit.start()]} {text[hit.end():]}"
        return hit
    while hit := take(rf"\b(?:without|no|takes? off)\s+(?:an?\s+|the\s+|his\s+|her\s+|their\s+|its\s+|any\s+)?({'|'.join(SLOTS)})\b(?:\s*(?:,|and|or)\s*(?:an?\s+|the\s+|his\s+|her\s+|their\s+)?(?=(?:{'|'.join(SLOTS)})\b))?"):
        how = how._replace(bare=(*how.bare, *next(slots for words, slots in SLOTS.items() if re.fullmatch(words, hit[1]))))
        if hit[0].rstrip().endswith(("and", "or", ",")):  # "without helmet and cloak"
            text = f"{text[:hit.start()]} without {text[hit.start():].lstrip()}"
    for hit in re.finditer(r"\b(?:(?:on|before|against|in front of|with|background|behind (?:him|her|them|it))\b:?\s*)?(?:an?\s+|the\s+)?((?:(?:very dark|dark|deep|light|pale|bright)\s+)?(?:blood red|[a-z]+))(?=\s+(?:background|backdrop|wall|curtain|ground|behind)\b|\s*[,.;]|\s*$)(?:\s+(?:background|backdrop|wall|curtain|ground)(?!\w))?(?:\s+behind(?: (?:him|her|them|it))?)?", text):
        if color := color_in(hit[1]):
            how, text = how._replace(back=color), text[:hit.start()] + " " + text[hit.end():]
            break
    for near, pattern in (("", r"\bhead and shoulders\b"), ("whole", r"\b(?:(?:the |his |her |their )?(?:whole|entire|full)[- ]?(?:body|figure|length|person)|(?:from )?head to (?:toe|foot))\b"),
                          ("half", r"\b(?:(?:down |only )?to the (?:waist|belt)|half[- ](?:length|figure|body)|upper body|(?:further|farther) (?:away|off)|with (?:his|her|their) (?:arms|hands))\b"),
                          ("face", r"\b(?:closer|close[- ]?up|very close|near(?:er)?|(?:only |just )?(?:the |his |her |their )?(?:face|head)(?: only| alone)?)\b")):
        if take(pattern):
            how = how._replace(near=near)
            break
    if take(r"\b(?:from the front|from in front|straight(?: ahead| on)?|frontal|(?:looks?|looking|facing)(?: straight)? (?:at (?:me|us|you|the (?:player|viewer|one who looks))|forward))\b"):
        how = how._replace(side=0.0)
    elif take(r"\b(?:in profile|from the side|side view)\b"):
        how = how._replace(side=72.0)
    if hit := take(r"\b(?:(?:looks?|looking|facing|turned|to|towards)\s+)+(?:the\s+|his\s+|her\s+|their\s+)?(left|right)\b"):
        how = how._replace(side=abs(how.side or 24.0) * (1 if hit[1] == "left" else -1))
    idle = {"a", "an", "the", "and", "with", "portrait", "picture", "of", "him", "her", "them", "his", "their", "please", "own", "as", "is", "it", "in", "on", "painted", "real", "look", "looks"}
    return how, [word for word in re.findall(r"[a-z][\w'-]+", text) if word not in idle]


def heard(line, haks=()):
    """"an old smith with a portrait of his own on dark red" -> ("an old smith", "on dark red"), a line without a portrait -> (the line, None)"""
    if not (hit := OWN.search(line)):
        return line, None
    how, rest = "", line[hit.end():]
    if (behind := BEHIND.match(rest)) and color_in(behind[2]):
        how, rest = behind[1].lower(), rest[behind.end():]
    if re.search(r"\b(?:with|has|have|having)\b", hit[0], re.I):  # "with his own portrait and a red cloak"
        rest = re.sub(r"^\s+and\s+", " with ", rest)
    return re.sub(r"\s+", " ", f"{line[:hit.start()]} {rest}").replace(" ,", ",").strip(" ,"), how


def given_to(sentence, names):
    """"give the king a portrait of his own" -> ("King Aldric", "a portrait of his own"), or None. names: of the people who are there"""
    if not (hit := re.match(r"\s*(?:please\s+)?(?:give|paint|make|let)\s+(?:the\s+)?(.+)$", sentence, re.I)):
        return None
    whole = lambda name, said: name.lower() == said or name.lower().startswith(f"{said} ") or name.lower().endswith(f" {said}")
    for words in range(min(5, len(hit[1].split()) - 1), 0, -1):
        who, left = " ".join(hit[1].split()[:words]).lower(), " ".join(hit[1].split()[words:])
        if (name := next((name for name in names if whole(name, who)), "")) and heard(left)[1] is not None:
            return name, re.sub(r"^(?:have|get|got)\s+", "", left, flags=re.I)
    return None


# ---- the painting --------------------------------------------------------------------------------------
def tone(sitter, seed):
    """A dark color behind them that is not one of theirs"""
    red, green, blue = ImageStat.Stat(sitter.convert("RGB"), sitter.getchannel("A")).mean
    gray = (red + green + blue) / 3
    away = lambda color: sum((a - gray) * (b - sum(color) / 3) for a, b in zip((red, green, blue), color))
    if max(red, green, blue) - min(red, green, blue) < 12:  # all in black, white or steel
        return random.Random(f"{seed} behind").choice(TONES[:6])
    return min(TONES, key=away)


def backdrop(size, color, seed):
    """A wall in a dark room: light where they stand, clouds of paint, and darker to its edges"""
    wide, high = size
    dice = random.Random(f"{seed} wall")
    clouds = [Image.frombytes("L", some, bytes(dice.randrange(256) for _ in range(some[0] * some[1]))).resize(size, Image.Resampling.BICUBIC) for some in ((5, 8), (13, 20))]
    paint = Image.blend(*clouds, 0.35).point(lambda v: 108 + v * 40 // 255)  # 128 is as it was
    glow = Image.radial_gradient("L").resize((wide * 2, high * 2), Image.Resampling.BICUBIC).crop((round(wide * 0.55), round(high * 0.62), round(wide * 1.55), round(high * 1.62)))
    page = Image.composite(Image.new("RGB", size, tuple(round(v * 0.2) for v in color)), Image.new("RGB", size, tuple(min(255, round(v * 1.15)) for v in color)), glow.point(lambda v: min(255, v * 5 // 4)))
    return ImageChops.overlay(page, Image.merge("RGB", [paint] * 3))


def framed(some, view, near):
    """(left, right, low, high) of what is seen of them"""
    whole = easel.box([spot for one in some for spot in one.spots], view)
    spots = easel.spots_on(some, HEAD) if near != "whole" else []
    if len(spots) < 12:  # nobody knows where its head is, or all of it is wanted
        left, right, low, high = whole
        tall = max(high - low, (right - left) * 1.6) * 1.12
        return (left + right) / 2 - tall * 0.3125, (left + right) / 2 + tall * 0.3125, (low + high) / 2 - tall / 2, (low + high) / 2 + tall / 2
    left, right, low, high = easel.box(spots, view)
    neck = min([view(one.stood)[1] for one in some if one.stood and any(re.search(HEAD, name) for name in (one.node, *one.under))] + [high - 0.12])  # hair may hang far below it
    tall = max(high - max(low, neck - 0.25 * (high - neck)), (right - left) * 1.1)
    above, all_of_it = {"face": (0.12, 1.45), "half": (0.32, 4.2)}.get(near, (0.28, 2.4))
    top, middle = high + tall * above, (left + right) / 2
    return middle - tall * all_of_it * 0.3125, middle + tall * all_of_it * 0.3125, top - tall * all_of_it, top


def painted(fields, on, how=How(), seed=""):
    """{letter: picture of the part that the game shows} of a creature. fields: of its blueprint or of a placed one, on: the scenes.Stage"""
    bare = {wardrobe.SLOTS[slot][1] for slot in how.bare}
    made = doll.creature({**fields, "Equip_ItemList": [item for item in fields.get("Equip_ItemList", []) if item.struct_id not in bare]}, on)
    pose = next((changes for name, _, _, changes in made.moves if name == made.start), None)
    some = easel.surfaces(made.model, on.pictures, doll.MIRROR if made.mirrors == "default" else made.mirrors, pose)
    if not some:
        raise ValueError(f"The look {made.look} has nothing that can be seen")
    view, out = glb.angle(180 - how.side, 4), {}
    for letters, near, wide in (("hlm", how.near, SIZES["h"]), (SMALL, "face" if how.near != "whole" else "", SIZES["m"])):
        size = wide, wide * 25 // 16
        sitter = easel.painted(some, size, view, framed(some, view, near), deep=0.55)
        color = how.back or tone(sitter, seed) if letters[0] == "h" else color
        page = backdrop(size, color, seed)
        page.paste(sitter, (0, 0), sitter)
        out |= {letter: page.resize((SIZES[letter], SIZES[letter] * 25 // 16), Image.Resampling.LANCZOS) for letter in letters}
    return out


def cut(path):
    """The same from a picture of the user's: as much of it as fits, of a high one rather its upper part"""
    with Image.open(allowed.opened(path)) as file:
        page = ImageOps.exif_transpose(file).convert("RGB")
    return {letter: ImageOps.fit(page, (wide, wide * 25 // 16), Image.Resampling.LANCZOS, centering=(0.5, 0.15)) for letter, wide in SIZES.items()}


# ---- its files --------------------------------------------------------------------------------------------
def code_of(name, more=""):
    """The name of its files: at most 11 letters, for the game puts "po_" before it and "_h" behind it. more: what tells one of several with the same name from the others"""
    name = re.sub(r"\W", "_", name.lower())
    return name if len(name) < 12 and not more else name[:7].rstrip("_") + hashlib.sha1(f"{name}{more}".encode()).hexdigest()[:4]


def files_of(code, pages):
    """{file: bytes} for a hak"""
    out = {}
    for letter, page in pages.items():
        wide = SIZES[letter]
        whole = Image.new("RGB", (wide, wide * 2), tuple(round(v / 2) for v in ImageStat.Stat(page.crop((0, page.height - 2, wide, page.height))).mean))  # what the game never shows
        whole.paste(page, (0, 0))
        out[f"po_{code}_{letter}.tga"] = modelbox.tga(whole)
    return out


def row_of(table, code, fields):
    """Enters it into portraits.2da, or finds it there -> its number. The toolset offers it for others of this sex and race, too"""
    return modelbox.put_row(table, "BaseResRef", f"{code}_", {"BaseResRef": f"{code}_", "Sex": int(fields.get("Gender", 4)), "Race": int(fields.get("Race", 6)), "Plot": 0})
