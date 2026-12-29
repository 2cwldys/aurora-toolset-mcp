"""Own armor from a sentence: "spiked black plate with a red skull on the chest", "only new shoulders: layered bronze, a lion's head on the left", and whole sets: "the Frostguard set:
heavy ice blue plate with runes, for a paladin". Understands the words, takes the forms of armorforms.py, and makes the items. Uses shells.py and relief.py here, and of the engine modelbox, dyelayers, hakbox and colors. library.py hangs it up in make_thing and make_person."""
import copy
import math
import re
from typing import Callable, NamedTuple

from nwn import gff
from PIL import Image

import armorforms as forms
import colors
import colortext
import dyelayers
import footprint
import glb
import hakbox
import modelbox
import paintbox
import robes
import shells
import slots
import wardrobe
from module_check import load_gff
from shelf import Thing

SHADES = "|".join(sorted({*colors.NAMED, *colors.ISH, *("dark light deep pale bright vivid dull shiny polished grey steel iron gold golden silver silvery bronze copper brass mithral adamantine gunmetal ivory bone charcoal ebony"
                                                         " crimson scarlet ice icy blood midnight forest royal sky sea emerald ruby sapphire jade obsidian ash ashen snow sand rust rusty").split()}, key=lambda one: (len(one), one), reverse=True))
TINTS = {"ice blue": "#a9c8dc", "icy blue": "#a9c8dc", "ice": "#8fb4cc", "icy": "#8fb4cc", "frost blue": "#8fb4cc", "midnight blue": "#1c2440", "midnight": "#1c2440", "forest green": "dark green", "ebony": "black", "obsidian": "black",
         "mithral": "silver", "blood": "dark red", "bone": "#cfc3a4", "ash": "gray", "charcoal": "dark gray"}
METALS = ("steel", "iron", "gold", "golden", "silver", "silvery", "bronze", "copper", "brass", "mithral", "adamantine", "gunmetal")
NEAR = 0.2, 0.03  # colors that can share a field, in light and in hue: steel and silver. Their light is painted
BLACK = 2  # the row of the chart that is black and still shows light and shadow: 3, which the game calls black, is 0 in every shade
ORNAMENTS = {
    "spikes": r"spik(?:es?|ed|y)|thorn(?:s|ed|y)?|barbed|cruel|menacing|evil|wicked", "studs": r"studs?|studded|riveted|rivets", "scrolls": r"engrav\w+|scroll\w*|filigree|ornate|etch\w+|decorated|embossed|royal|ceremonial|vines?|knotwork",
    "runes": rf"{paintbox.RUNED}|runes?|glyphs?|sigils?", "fur": r"furs?|furry|fur[- ]lined|fur[- ]trimmed|pelts?", "chains": r"chains", "straps": r"straps?|bandoleers?|baldrics?|harness", "pouches": r"pouch(?:es)?|bags?", "ridges": r"ridge[sd]?|fluted",
}
CHEST = {name: words for name, (words, _) in forms.SIGNS.items()}
OWN = r"\b(?:own|custom|unique|new shape|hand[- ]?made|one of a kind|special)\b"
SAID = {  # words of a piece that has a form of its own: (words, {piece: form}, {zone: covering}, the field of its color on metal, leather, cloth)
    "trousers": (r"trousers|pants|breeches|leggings", {"leg": "trousers"}, {"legs": "cloth"}, ("Cloth 1", "Cloth 1", "Cloth 2")), "boots": (r"boots?|shoes?", {"shin": "boot", "foot": "boot"}, {}, ("Leather 2",) * 3),
    "bracers": (r"bracers?|cuffs?", {"fore": "bracer"}, {}, ("Leather 2",) * 3), "sleeves": (r"(?<!wide )(?<!flared )(?<!bell )(?<!trailing )(?<!flowing )sleeves?", {"bicep": "sleeve", "fore": "sleeve"}, {"arms": "cloth"}, ("Cloth 1", "Cloth 1", "Cloth 1")),
    "wide sleeves": (r"(?:wide|flared|bell|trailing|flowing|long wide) sleeves?", {"fore": "wide"}, {}, ("Cloth 1", "Cloth 1", "Cloth 1")),
    "gorget": (r"gorget", {"neck": "gorget"}, {}, ("", "", "")), "collar": (r"collar", {"neck": "collar"}, {}, ("", "", "")), "sash": (r"sash(?:es)?", {"belt": "sash"}, {}, ("Cloth 2",) * 3),
}
SLOTS = {"sho": r"shoulders?(?: ?(?:pads?|plates?|guards?|pieces?))?|pauldrons?|spaulders?|shoulderpads?|epaulett?es", "chest": r"chest(?: ?plate)?|torso|breast|front|body|cuirass", "fore": r"forearms?|bracers?|vambraces?|cuffs?|sleeves?",
         "bicep": r"biceps?|upper arms?", "hand": r"gloves?|gauntlets?|hands?", "belt": r"belt|girdle|sash|buckle|waist", "pelvis": r"skirt|kilt|fauld|tassets?|hips?|loincloth", "leg": r"thighs?|legs?|trousers|pants|breeches|leggings|cuisses?",
         "shin": r"shins?|greaves?|boots?|knees?", "foot": r"feet|foot|shoes?|sabatons?", "neck": r"collar|gorget|neck", "trim": r"trims?|edges?|edging|trimmings?|borders?|details?|accents?|rims?|ornaments?|rivets"}
FILL = r"\b(?:an?|the|with|and|of|in|on|its|his|her|their|has|having|made|make|me|for|some|very|own|set|suit|armou?rs?|armou?red|matching|pair|two|both|all|over|by|to|at|that|which|is|are|look|looks|looking|like|style|styled|new|only|just|swap|change|turn|big|large|huge|massive|piece|pieces|full|heavy|light|medium|from|-)\b"
TRADES = {"paladin": ("longsword", "large shield"), "knight": ("longsword", "large shield"), "cleric": ("morningstar", "large shield"), "priest": ("light mace", "small shield"), "fighter": ("longsword", "large shield"), "guard": ("halberd", ""), "warrior": ("battleaxe", "large shield"),
          "barbarian": ("greataxe", ""), "blackguard": ("greatsword", ""), "ranger": ("longbow", ""), "archer": ("longbow", ""), "hunter": ("longbow", ""), "scout": ("shortbow", ""), "rogue": ("rapier", ""), "thief": ("dagger", ""), "assassin": ("dagger", ""), "druid": ("scimitar", "small shield"),
          "monk": ("kama", ""), "wizard": ("quarterstaff", ""), "sorcerer": ("quarterstaff", ""), "mage": ("quarterstaff", ""), "bard": ("rapier", ""), "samurai": ("katana", ""), "dwarf": ("dwarven waraxe", "large shield")}


class Order(NamedTuple):
    look: forms.Look
    colors: dict[str, str]  # {"Metal 1": "black"}: as the chart takes them
    ac: int
    only: tuple = ()  # pieces, if not all of it
    trade: str = ""
    helm: str = "knight"
    helm_more: tuple = ()
    main: str = ""  # its color in words
    glow: str = ""  # of the runes, in words
    unused: tuple = ()
    name: str = ""
    whole: bool = False  # a set
    dyes: dict = {}  # {layer: color} that were said for only some of it
    kind: str = ""  # what it is, if that was said
    inks: tuple = ()  # layers that were dyed only for a sign
    things: tuple = ()  # of outfits.Want: helmet, boots, a ring, that go with it
    bare: bool = False  # nothing was said of an armor: only things


LAYER = r"\b(metal|armou?r|cloth|leather)s? ?([12])\b"  # as the toolset calls them
STUFF = {"Cloth": r"cloth|fabric|lining|padding|breeches|under(?:clothes|padding)", "Leather": r"leather|straps?"}


def rgb_of(words):
    """(red, green, blue) of a color in words"""
    wish = TINTS.get(words, words)
    return tuple(bytes.fromhex(wish[1:])) if re.fullmatch(r"#[0-9a-f]{6}", wish) else colors.rgb(colors.meant(wish))


def shade_of(words):
    """(light, a, b) of a color in words, None for one that only the game's own chart knows"""
    wish = TINTS.get(words, words)
    return colors.lab(rgb_of(words)) if wish.startswith("#") or colors.meant(wish) else None


def color_in(text):
    """The words of a color in a piece of the sentence, or "" """
    found = [hit[0] for hit in re.finditer(rf"(?<![\w-])(?:{SHADES})(?:[ -](?:{SHADES}))*(?![\w-])", text)]
    for words in found:
        words = words.replace("-", " ").replace("grey", "gray")
        for wish in (words, words.split()[-1]):
            try:
                if wish in TINTS or colors.meant(wish):
                    return wish
            except (ValueError, KeyError, TypeError):
                continue
    return ""


def is_about(text):
    """Whether a sentence asks for armor of an own shape: the game's armor in other colors is tailor.py's"""
    low = text.lower()
    if not re.search(OWN, low) and wardrobe.cut_for(low):
        return False  # "a long green coat": pieces of the game that need no hak do all of it
    pieces = re.split(ENDS, low)
    others = ", ".join(piece for n, piece in enumerate(pieces) if n % 2 == 0 and not (sign_in(piece) and is_on_it("".join(pieces[:n]), piece)))  # "plate with a golden sword on the chest" is about no sword
    if re.search(r"\b(?:stand|rack|statue|dummy|display|chest of|crate|barrel|sign|painting|table|sword|axe|mace|bow|dagger|hammer|staff|spear|helmet|helm|shield|cloak)\b", re.sub(r"\bset\b.*", "", others)) and not is_set(low):
        return False
    kind = kind_in(low) or re.search(rf"\b(?:{SLOTS['sho']})\b", low) or re.search(r"\barmou?r\b", low)
    more = re.search(OWN, low) or any(re.search(rf"\b(?:{words})\b", low) for words in (SAID["sash"][0], *(one.words for one in forms.HANGS.values()))) or sign_in(low) or (robe := robes.heard(low)) and (robe.cut != "robe" or robe.edge != "straight") or re.search(SAID["wide sleeves"][0], low) or any(re.search(rf"\b(?:{words})\b", low) for name, words in ORNAMENTS.items() if name not in ("studs", "fur")) or re.search(
        rf"\b(?:{SLOTS['sho']})\b", low) or re.search(r"\b(?:lea(?:f|ves)|layer\w*|feather\w*|robe-like|fur[- ]\w+)\b", low)
    return bool(is_set(low) or kind and more)


def is_set(low):
    return bool(re.search(r"\b(?:full |complete |whole |matching )?set\b(?! of (?!armou?r))", low) and (kind_in(low) or re.search(r"\barmou?r\b", low)))


def hard_of(kind):
    """The layer that most of this kind takes: metal1, leather1 or cloth1"""
    return forms.COVERS[forms.KINDS[kind].main].dye


def sort_of(kind):
    return hard_of(kind)[:-1]


def kind_in(low):
    best, first = None, re.split(r",| with | and ", low)[0]  # "black plate with brown leather straps" is a plate
    for name, kind in forms.KINDS.items():
        for hit in re.finditer(rf"(?<![\w-])(?:{kind.words})(?![\w])", low):
            rank = hit.end() <= len(first), len(hit[0]), -hit.start()
            if hit[0] in ("heavy", "scaled", "robes", "robe", "savage", "tribal") or low[hit.end():].startswith(("-like", " like")):
                rank = False, 0, 0
            if best is None or rank > best[0]:
                best = rank, name, hit
    return best and best[1:]


def sign_in(text):
    """(its name, the words, whether its head was said) of a sign in the sentence"""
    for name, words in CHEST.items():
        if hit := re.search(rf"(?<![\w-])(?:{words})(?:'s)?(?: heads?)?(?: (?:emblem|crest|sign|symbol|device|motif))?(?![\w-])", text):
            if name == "leaf" and re.search(r"lea(?:f|ves) (?:shoulder|pauldron|spaulder)", text) or name in ("flame", "crown", "eye", "cross") and re.search(r"\b(?:royal|kings?|fires?)\b", hit[0]) or name == "dragon" and re.match(r"dragon ?(?:scale|hide)", text[hit.start():]):
                continue
            return name, hit[0], "head" in hit[0]
    return None


def inked(sign, color, palette, taken, main):
    """The layer that a sign of this color takes, or "". A dot of the picture can only take one of the toolset's fields, so what is near to a color that is there already shares it, and nothing that was asked for
    changes. palette: all six; taken: those of them that were asked for; main: the layer that most of it is made of"""
    first = "Metal 2" if not color or color.endswith(METALS) else "Cloth 2"
    if not color or taken.get(first, color) == color:
        return first
    metal = color.endswith(METALS)
    for layer, other in palette.items():
        if layer.startswith("Metal") == metal and (seen := shade_of(other)) and (wish := shade_of(color)) and abs(seen[0] - wish[0]) < NEAR[0] and math.dist(seen[1:], wish[1:]) < NEAR[1]:
            return layer
    return next((layer for layer in ("Metal 2", "Cloth 2", "Leather 1", "Leather 2") if layer not in taken and layer != main), "")


def understood(sentence, name="", like="", piece="", taken=None):
    """-> Order. "Name: ..." gives it a name. like: the kind of armor, if the sentence says none; piece: what all of it is about, such as helmet; taken: {layer: color} that a sign leaves alone, said before"""
    import forge  # which needs this file
    text, models = forge.models_in(" ".join(str(sentence).split()))
    whole, only = is_set(text.lower()) or piece == "helmet", ()
    if (named := re.match(r"([^:]{2,60}):\s*(\S.*)$", text)):
        head, rest = named[1].strip(), named[2]
        if hit := re.match(r"(?:only |just )?(?:(?:a |an |the |some )?new |own |the )?(?:(?:pair|set) of )?(\w[\w ]*)$", head.lower()):
            only = tuple(slot for slot, words in SLOTS.items() if slot != "trim" and re.fullmatch(rf"(?:{words})(?: and .*)?|.* and (?:{words})", re.sub(r"^(?:only|new|own) ", "", hit[1])))
        if only:
            text = f"{head}, {rest}"
        else:
            name, text = name or re.sub(r"^the |\s+set$", "", head, flags=re.I).strip(), rest
    low = paintbox.in_order(re.sub(r"[.!?]+$", "", text.lower().replace("’", "'")))
    if {"shield", "weapon"} & {*models}:  # what it is stands before "from", and only what comes behind it is said of its look
        head, _, rest = re.sub(r"\s*[,;]\s*|\s+with\s+", "|", low, count=1).partition("|")
        low = f"{color_in(head) or ''} {rest}".strip()
    if not only and re.match(r"\s*(?:only|just)\b", low):
        only = tuple(slot for slot, words in SLOTS.items() if slot != "trim" and re.search(rf"\b(?:{words})\b", low.split(",")[0]))
    trade = next((t for t in TRADES if re.search(rf"\b(?:for|of) (?:an? |the |my )?(?:\w+ ){{0,2}}?{t}s?\b", low)), "")
    low = re.sub(r"\b(?:for|of) (?:an? |the |my )?(?:\w+ ){0,2}?(?:" + "|".join(TRADES) + r")s?\b", " ", low) if trade else low
    found = kind_in(low)
    if like and found and found[1][0] in ("cloth", "leather"):  # "brown cloth" said later about a suit of plate is a color of it
        found = None
    if models and "helmet" not in models and not (found or like or only or trade or whole or re.search(r"\b(?:armou?r|suit)\b", low)):  # "shoulders from NAME.glb": all else stays as the game has it
        only = tuple(models)
    kind = found[0] if found else like or {"ranger": "leather", "rogue": "leather", "thief": "leather", "assassin": "leather", "druid": "hide", "barbarian": "hide", "monk": "cloth", "wizard": "cloth", "sorcerer": "cloth", "mage": "cloth", "bard": "studded"}.get(trade, "plate")
    # one piece of the sentence after the other: what it is about, and its color
    low = re.sub(rf"\b(?:{'|'.join(TRADES)})'s\b", " ", low)  # "a knight's plate"
    dyes, covers, shapes, extras, signs, shoulder, unused, main, glow = {}, {}, {}, set(), {}, ["", ""], [], "", ""
    robe = robes.heard(low) if not only and piece != "helmet" else None
    marks = []  # signs wait for the end: (places, sign, its words, whether as a head, color)

    def dye(layer, color, what=""):
        """A field takes one color. What comes second is named, not dropped"""
        if (had := dyes.get(layer) or (main if layer.replace(" ", "").lower() == hard_of(kind) else "")) and had != color:
            unused.append(f"{color}{what and ' ' + what} ({layer} is {had} already)")
        else:
            dyes[layer] = color
    helm, helm_more, on_helm = "", set(), piece == "helmet"  # on_helm: the words before were about the helmet: "a great helm with horns"
    for part in re.split(r"\s*[,;.]\s*|\s+(?:covered (?:in|with)|with|and|but|also|bearing)\s+", low):
        if not part.strip():
            continue
        color, left = color_in(part), part
        on_helm = piece == "helmet" or bool(re.search(r"\bhelm(?:et)?\b", part)) or on_helm and any(re.fullmatch(rf"(?:an? |the |two |\w+ )*?(?:{words})", part) for words in forms.HELM_EXTRAS.values())
        side = re.search(r"\b(?:on |at )?(?:the |his |her |its )?(left|right)(?: (?:one|side|shoulder\w*|pauldron|arm))?\b", part)
        slot = next((s for s, words in SLOTS.items() if s != "chest" and re.search(rf"\b(?:{words})\b", part)), "")
        eat = lambda words: re.sub(rf"(?<![\w-])(?:{words})(?:'s)?(?![\w-])", " ", left)
        if side:
            left = left.replace(side[0], " ")
        if (what := sign_in(part)) and not (what[0] == "wings" and whole and on_helm):  # those of the helmet
            sign_name, said, headed = what
            left = re.sub(rf"{re.escape(said)}(?:'s)?", " ", left)
            left = re.sub(r"\b(?:head|emblem|crest|sign|symbol|on|chest|breast|front|torso|shoulders?|pauldrons?|belt|buckle)\b", " ", left)
            place = ("shol" if side[1] == "left" else "shor",) if side else ("shol", "shor") if slot == "sho" else ("belt",) if slot == "belt" else ("chest",)
            marks.append((place, sign_name, said, headed, color))
            left = re.sub(rf"\b(?:{SHADES})\b", " ", left)
            unused += [w for w in re.sub(FILL, " ", left).split() if len(w) > 1]
            continue
        for extra, words in ORNAMENTS.items():
            if re.search(rf"(?<![\w-])(?:{words})(?![\w-])", part) and not (extra == "fur" and slot == "sho") and not (extra == "studs" and kind == "studded"):
                extras.add(extra)
                left = eat(words)
        if "runes" in extras and (runes := re.search(rf"\b(?:{ORNAMENTS['runes']})\b", part)):
            lit, theirs = re.search(r"\b(?:glow\w*|shin\w*|burning|lit)\b", part), not re.fullmatch(paintbox.RUNED, runes[0])  # "runed black plate": the plate is black
            glow = glow or (re.sub(r"^dark ", "", color) if theirs and color and not color.endswith(METALS) and runes.start() <= 40 else "white" if lit else "")
            if theirs and color and re.search(rf"{re.escape(color)}[\w ]* (?:{ORNAMENTS['runes']})\b", part):
                left = re.sub(rf"\b(?:{SHADES}|glow\w*|shin\w*|burning|lit)\b", " ", left)
                if color.endswith(METALS):
                    dye("Metal 2", color, "runes")
                color = ""
        left = re.sub(r"\b(?:glow\w*|shin(?:y|ing)|burning)\b", " ", left)
        for style, words in forms.SHOULDERS.items():
            if slot == "sho" and (hit := re.search(rf"(?<![\w-])(?:{words})(?![\w-])", part)) and style != "head":
                shoulder = [style if not side or side[1] == here else had for here, had in zip(("right", "left"), shoulder)]
                left = eat(words)
                if style == "leaf":
                    covers["shoulder"] = "leaves" if kind not in ("plate", "half plate") else "plate"
                elif style == "fur":
                    covers["shoulder"] = "fur"
                break
        if "sho" in only and not shoulder[0]:
            for style, words in forms.SHOULDERS.items():
                if style not in ("none", "head") and re.search(rf"(?<![\w-])(?:{words})(?![\w-])", part):
                    shoulder, left = [style] * 2, eat(words)
                    break
        for form, one in forms.HELMS.items() if whole else ():
            if re.search(rf"\b(?:{one.words})\b", part) and re.search(r"\bhelm(?:et)?\b|\bmask\b|\bhood\b", part):
                helm, left = form, eat(one.words + "|helm(?:et)?")
        for more, words in forms.HELM_EXTRAS.items():
            if whole and re.search(rf"\b(?:{words})\b", part) and (on_helm or "plume" in part):
                helm_more.add(more)
                if color and more in ("plume", "crest") and not re.search(r"\bhelm", part):
                    dyes["Cloth 2"], color = color, ""
                    left = re.sub(rf"(?<![\w-])(?:{SHADES})(?![\w-])", " ", left)
                left = eat(words + "|helm(?:et)?")
        left = robes.left_of(left) if robe else left
        if re.search(r"\b(?:bare|naked|sleeveless|open)\b.*\barms?\b|\bsleeveless\b", part):
            shapes["bicep"], left = "bare", eat(r"bare|naked|sleeveless|open|arms?")
        stuff = ""
        sort = ("metal", "leather", "cloth").index(sort_of(kind))
        for hang, one in forms.HANGS.items():
            if re.search(rf"(?<![\w-])(?:{one.words})(?![\w-])", part):
                left, slot = eat(one.words + "|" + STUFF["Cloth"]), ""
                if hang != "skirt" or color or sort == 0:
                    shapes["hang"], stuff = hang, color and f"Cloth {1 if (one.dye == 'cloth1') == (sort < 2) else 2}"
        for words, more, cloths, fields in SAID.values():
            if re.search(rf"(?<![\w-])(?:{words})(?![\w-])", part) and not only and not color.endswith(METALS if words == SAID["bracers"][0] or words == SAID["boots"][0] else ("?",)):
                left, slot = eat(words), ""
                shapes |= more
                covers = {**({"legs": "other cloth"} if "legs" in cloths and sort == 2 else cloths), **covers}
                if color and fields[sort]:
                    stuff = fields[sort]
                elif color:
                    unused.append(f"{color} {re.search(words, part)[0]}")
                    left, color = re.sub(rf"(?<![\w-])(?:{SHADES})(?![\w-])", " ", left), ""
        if stuff:
            pass
        elif color and (hit := re.search(LAYER, part)):  # "cloth 2 dark red"
            stuff = f"{'Metal' if hit[1].startswith(('metal', 'arm')) else hit[1].title()} {hit[2]}"
            left = left.replace(hit[0], " ")
        elif color and found and found[1][0] not in part or color and like and (not kind_in(part) or kind_in(part)[1][0] in ("cloth", "leather")):
            stuff = next((f"{name} {2 if hard_of(kind).startswith(name.lower()) else 1}" for name, words in STUFF.items() if re.search(rf"\b(?:{words})\b", part)), "")
            left = eat("|".join(STUFF.values())) if stuff else left
        if slot:
            left = eat(SLOTS[slot])
            if slot == "sho" and color and main and sort == 0:
                covers["shoulder"], stuff = "other plate", "Metal 2"
        for cover, one in forms.COVERS.items():  # "leather trousers", "scaled sleeves"
            if slot in ("leg", "belt", "sho", "hand") and re.search(rf"\b(?:{one.words})\b", part):
                covers[{"leg": "legs", "sho": "shoulder"}.get(slot, slot)] = cover if slot != "hand" else "glove"
                left = eat(one.words)
        hard = forms.COVERS[forms.KINDS[kind].main].dye
        if color:
            left = re.sub(rf"(?<![\w-])(?:{SHADES})(?![\w-])", " ", left)
            where = {"trim": ("Metal 2",) if hard.startswith("metal") else ("Leather 2",) if hard.startswith("leather") and not color.endswith(METALS) else ("Metal 2",) if color.endswith(METALS) else ("Cloth 2",), "belt": ("Leather 1",) if hard.startswith("metal") else ("Leather 2",),
                     "hand": ("Leather 1",) if hard.startswith("leather") else ("Leather 2",), "shin": ("Leather 2",), "foot": ("Leather 2",), "fore": ("Leather 2",), "leg": ("Cloth 1",)}.get(slot)
            if slot == "belt" and kind == "cloth":  # it was of the cloth itself
                covers["belt"], where = "leather", ("Leather 1",)
            thing = re.search(rf"\b(?:{SLOTS[slot]})\b", part)[0] if slot else ""
            if stuff:  # "black boots and brown gloves" of one field
                dye(stuff, color, thing)
            elif where and (not hard.startswith("metal") or slot in ("trim", "belt", "hand")) or slot == "trim":
                dye(where[0], color, thing)
            elif not main:
                main = color
            elif color != main:
                dye("Metal 2" if color.endswith(METALS) or hard.startswith("metal") else "Leather 2", color, thing)
        if found and found[1][0] in part:
            left = left.replace(found[1][0], " ")
        left = re.sub(rf"\b(?:{forms.KINDS[kind].words}{'|leather' if kind == 'studded' else ''})\b(?:'s)?", " ", left)  # "studded black leather"
        unused += [w for w in re.sub(FILL, " ", re.sub(r"[^\w' -]|(?<!\w)'s\b", " ", left)).split() if len(w) > 1 and w not in ("own", "custom", "unique", "special")]
    if whole and not name and (hit := re.search(r"\bthe ((?:[A-Z][\w'-]+ ?)+)set\b", text)):
        name = hit[1].strip()
        unused = [w for w in unused if w not in name.lower().split()]
    if models:  # "a torso from NAME.glb": the word was needed to know what the model is
        unused = [w for w in unused if not slots.meant(w)[1]]
    hang, layer, inks = shapes.get("hang", ""), hard_of(kind).title().replace("1", " 1"), []
    body = main or (taken or {}).get(layer, "")
    for place, sign_name, said, headed, color in marks:
        there = (taken or {}) | dyes
        ink = inked(sign_name, color, palette(kind, body, there, hang), there | ({layer: body} if body else {}), layer)
        if not ink:
            unused.append(f"{color} for the {sign_name} (all fields have a color already, so it takes that of the trim)")
        elif color and ink not in there and not (color.endswith(METALS) and ink == layer):
            dyes[ink] = color
            inks.append(ink)
        for spot in place:
            signs[spot] = (sign_name, (ink or "Metal 2").replace(" ", "").lower(), *(["head"] if spot not in ("chest", "belt") and (headed or sign_name in ("lion", "wolf", "dragon", "skull")) else []))
    if robe:
        covers.setdefault("robe", "cloth" if sort_of(kind) == "metal" else forms.KINDS[kind].main)
        covers.setdefault("legs", "leather" if sort_of(kind) == "cloth" else "cloth")  # what one sees of them under an open coat
        shapes["pelvis"] = "trousers"
        if shapes.pop("hang", ""):
            unused.append(f"{hang} (there is a {robes.CUTS[robe.cut].title.lower()} already)")
    look = forms.Look(kind, covers, shapes, tuple(shoulder), signs, frozenset(extras), tuple(round(v) for v in rgb_of(glow)) if glow else None, robe=robe, models=models)
    return Order(look, dressed(look, main, dyes, only), forms.KINDS[kind].ac, only, trade, helm or ("knight" if forms.KINDS[kind].ac > 3 else "mask"), tuple(sorted(helm_more)), main, glow, tuple(dict.fromkeys(unused)), name, whole, dyes, kind if found else "", tuple(inks))


def palette(kind, main, said, hang=""):
    """{layer: color} of all six, from the main color and what else was said. hang: a tabard and the like, whose border shines as the metal does"""
    hard = forms.COVERS[forms.KINDS[kind].main].dye
    dark = main in ("black", "ebony", "obsidian", "dark gray", "charcoal")
    out = {"Metal 1": "steel", "Metal 2": "gold", "Cloth 1": "dark gray", "Cloth 2": "dark red", "Leather 1": "dark brown", "Leather 2": "brown"}
    if hard.startswith("metal"):
        out |= {"Metal 1": main or "steel", "Metal 2": "silver" if dark or main in TINTS else "steel" if main in ("gold", "golden", "bronze", "copper", "brass") else "gold"} | ({"Leather 1": "black", "Leather 2": "dark gray"} if dark else {})
    elif hard.startswith("leather"):
        out |= {"Leather 1": main or "brown", "Leather 2": "dark brown" if main not in ("brown", "dark brown", "") else "very dark brown" if main == "dark brown" else "dark brown", "Metal 1": "steel", "Metal 2": "silver" if dark else "bronze", "Cloth 1": "black" if dark else "dark brown"}
    else:
        out |= {"Cloth 1": main or "dark blue", "Cloth 2": "silver" if dark else "gold", "Leather 1": "dark brown"}
    if hang and hard != "cloth1":
        trim = said.get("Metal 2") or out["Metal 2"]
        out["Cloth 2"] = trim if trim in ("gold", "silver") else "gold"
        out["Cloth 1"] = "dark red" if out["Cloth 2"] == "gold" else "dark blue"
    return out | said


def dressed(look, main, said, only=()):
    """The same for a whole suit. If all of it was modeled in Blender, it keeps the colors from there that no word changes"""
    if look.models and (only or "chest" in look.models):
        import forge  # which needs this file
        return forge.in_colors(next(iter(look.models.values())), palette(look.kind, "", {}, look.forms.get("hang", "")), said, main)
    return palette(look.kind, main, said, look.forms.get("hang", ""))


def numbers_of(order):
    return chart(order.colors)


def chart(wanted):
    """{"Metal 1": color in words} -> {metal1: its number in the chart of the toolset}"""
    out = {}
    for layer, wish in wanted.items():
        if known := re.match(r"(\d{1,3}) \(", wish):  # "34 (dark blue)": a color that a model had in Blender
            out[layer.replace(" ", "").lower()] = int(known[1])
            continue
        wish = TINTS.get(wish, wish)
        out[layer.replace(" ", "").lower()] = BLACK if layer.startswith("Metal") and wish in ("black", "blackened") else colors.number(layer, wish)
    return out


# ---- making -------------------------------------------------------------------------------------------------------------------
class Made(NamedTuple):
    code: str
    title: str
    said: str
    files: dict  # for the hak
    blueprint: dict  # {file: bytes}
    slot: str
    look: Callable | None = None  # look() -> a picture for the answer. It is only drawn if somebody sees it


def shown(parts, icon, size=(230, 400)):
    """A picture from the front and from behind, with the icon"""
    page = Image.new("RGB", (size[0] * 2 + icon.width + 20, size[1]), "#343a48")
    for n, turn in enumerate((-25, 155)):
        page.paste(glb.draw(parts, size, glb.angle(turn, 6), back="#343a48").convert("RGB"), (n * size[0], 0))
    page.paste(icon.convert("RGB"), (size[0] * 2 + 10, 10), icon if icon.mode == "RGBA" else None)
    return page


def enlarged(icon):
    """The picture of a thing as it lies in the inventory, twice as large"""
    page = Image.new("RGB", (icon.width * 2 + 8, icon.height * 2 + 8), "#343a48")
    page.paste(icon.convert("RGB").resize((icon.width * 2, icon.height * 2), Image.Resampling.LANCZOS), (4, 4), icon.getchannel("A").resize((icon.width * 2, icon.height * 2), Image.Resampling.LANCZOS) if icon.mode == "RGBA" else None)
    return page


def all_on_one(pictures, wide=1010):
    """One page with the pictures of all things of a set or an outfit: the largest, that of the suit, on the left, the others in rows beside it"""
    first = max(pictures, key=lambda one: one.height)
    others = [one for one in pictures if one is not first]
    for one in others:
        one.thumbnail((424, 230))
    left = first.width if first.width < wide * 0.7 and others else 0
    spots, x, y, high = [], left, 0, 0
    for one in others if left else pictures:
        if x > left and x + one.width > wide:
            x, y, high = left, y + high, 0
        spots.append((one, (x, y)))
        x, high = x + one.width, max(high, one.height)
    page = Image.new("RGB", (max([left, *(at[0] + one.width for one, at in spots)]), max([first.height, *(at[1] + one.height for one, at in spots)])), "#343a48")
    for one, at in ([(first, (0, 0))] if left else []) + spots:
        page.paste(one, at)
    return page


FIGURES = {"man": "pmh0", "woman": "pfh0"}  # the bodies the pieces are built around; modelbox.armor fits them to all others


def armor(order, code, title, hak, haks=(), tables=None, over=None, was=None, also=(), about=None):
    """-> Made of the suit, or of only some pieces on the armor `over`"""
    import outfits  # which needs this file
    parts, look_of = order.only or None, outfits.on_body(order) if order.things else order.look
    suits = {who: forms.suit(shells.Body(name), look_of, parts) for who, name in FIGURES.items()}
    layers = {}
    robe = robes.worn(order.look) if order.look.robe and not parts else None
    for part, (whole, _) in (*suits["man"].items(), *([("robe", (robe[0][FIGURES["man"]], None))] if robe else [])):
        if robe and f"HIDE{part.upper()}" in robe[1]:
            continue
        for layer, much in dyelayers.on_model(whole).items():
            layers[layer] = layers.get(layer, 0) + much
    base = over or ("nw_aarcl004" if order.ac > 3 else "nw_cloth022")
    files, said, seen, icon = modelbox.armor(code, title, suits["man"], hak, haks, 0 if parts and "chest" not in parts else order.ac, suits["woman"], numbers_of(order), base, about, tables, False, was, also, robe)
    blueprint = {name: files.pop(name) for name in [n for n in files if n.endswith(".uti")]}
    own = outfits.own_numbers(order)

    def look():
        names = [part for part in suits["man"] if not (robe and f"HIDE{part.upper()}" in robe[1])]
        return shown([worn_so(suits["man"][name][0], name, numbers_of(order) | own[name]) if name in own else one for name, one in zip([*names, "robe"], seen)], icon)
    return Made(code, title, told(order, layers) + (f", on the pieces of {base}" if parts else "") + from_blender(look_of), files, blueprint, "chest", look)


def worn_so(whole, part, numbers):
    """A piece of the armor in its place on the man, in colors of its own"""
    joint = modelbox.joints(FIGURES["man"])[modelbox.BODY[part][0]]
    return modelbox.in_colors(whole, whole.material.numbers, numbers).moved(lambda q: modelbox.FACING(tuple(a + b for a, b in zip(q, joint))), modelbox.FACING)


def told(order, layers=None):
    """What was chosen, in words. layers: {metal1: how much of it there is}, the colors that show on it"""
    look, kind = order.look, forms.KINDS[order.look.kind]
    shows = lambda layer: layers.get(layer.replace(" ", "").lower(), 0) > 0.03
    hidden = [f"{color} ({layer.lower()})" for layer, color in order.dyes.items() if layers is not None and not shows(layer)]
    hidden = f"hardly to be seen on these pieces: {', '.join(hidden)}" if hidden else ""
    signs = [f"{'an' if name[0] in 'aeiou' else 'a'} {name}{' head' if 'head' in more else ''} on the {({'chest': 'chest', 'shol': 'left shoulder', 'shor': 'right shoulder', 'belt': 'buckle'})[spot]}" for spot, (name, _, *more) in look.signs.items() if spot in ("chest", "shol", "shor", "belt")]
    gown = f"a {robes.CUTS[look.robe.cut].title.lower()} that moves with the legs{', its hem ' + look.robe.edge if look.robe.edge != 'straight' else ''}" if look.robe else ""
    shoulder = " and ".join(dict.fromkeys(style or kind.shoulder for style in look.shoulder))
    extras = [e for e in sorted(look.extras) if e != "runes"] + ([f"runes that glow {order.glow}" if look.glow else "runes"] if "runes" in look.extras else [])
    pieces = f"only {', '.join({'sho': 'shoulders', 'fore': 'forearms', 'leg': 'thighs', 'foot': 'feet'}.get(p, p) for p in order.only)}" if order.only else f"{look.kind}, armor class {order.ac}"
    return "; ".join(filter(None, (pieces, f"shoulders {shoulder}" if not order.only or "sho" in order.only else "", gown, *(f"a {name}" for name in (look.forms.get("hang"), "sash" * (look.forms.get("belt") == "sash")) if name), ", ".join(signs), ", ".join(extras), "colors " + ", ".join(f"{layer.lower()} {in_words(wish)}" for layer, wish in order.colors.items() if layers is None or shows(layer)), hidden)))


def in_words(wish):
    """A color of armory.Order for people: "34 (dark blue)", which came from Blender, is dark blue"""
    return re.sub(r"^\d{1,3} \((.+)\)$", r"\1", wish)


def from_blender(look):
    """What to say of the pieces that a model from Blender has made, "" without one"""
    import forge  # which needs this file
    return "".join(map(forge.told_of, dict.fromkeys(look.models.values())))


def as_item(layers, dyes, order):
    """[Part] of a thing in the colors of the set, in Blender's directions"""
    whole, _ = shells.packed(layers)
    whole = whole.moved(modelbox.FACING, modelbox.FACING)
    return [modelbox.in_colors(whole, whole.material.numbers, dyes)]


def helmet(order, code, title, hak, haks=(), table=None, was=None, also=(), about=None):
    import forge  # which needs this file
    ours = "helmet" in order.look.models
    whole, _ = shells.packed(forge.thing(order.look, "helmet") if ours else forms.helmet(order.look, order.helm, order.helm_more))
    files, said, seen, icon = modelbox.item(code, title, [whole.moved(modelbox.FACING, modelbox.FACING)], "helmet", hak, haks, None, None, about, numbers_of(order), table, False, was, also)
    blueprint = {name: files.pop(name) for name in [n for n in files if n.endswith(".uti")]}
    return Made(code, title, f"a helmet of your own shape{from_blender(order.look)}" if ours else f"a closed helmet, {order.helm}{''.join(' with ' + m for m in order.helm_more)}", files, blueprint, "head", lambda: shown(seen, icon, (170, 200)))


VIEWS = {"boots": (-60, 15), "gloves": (0, 12), "bracers": (0, 12), "belt": (0, 18), "ring": (-14, 0), "amulet": (0, 4)}  # from where their picture is taken
PLACED = {"boots": "boots", "gloves": "arms", "bracers": "arms", "belt": "belt", "ring": "left ring", "amulet": "neck"}
BASES = {"bracers": "bracer"}  # what baseitems.2da calls otherwise


def small(order, what, code, title, hak, haks=(), table=None, was=None, also=(), about=None):
    """Boots, gloves, belt, ring or amulet: what one sees of them in the game is their icon"""
    import ornaments  # which needs the forms
    body, dyes, stones = shells.Body(FIGURES["man"]), numbers_of(order), []
    ours = what in order.look.models
    if ours or what not in PLACED:
        import forge  # which needs this file, too
        layers = forge.thing(order.look, what) if ours else []
    elif what in ("ring", "amulet"):
        layers, stones = (ornaments.ring if what == "ring" else ornaments.amulet)(order.look)
    else:
        layers = ornaments.gauntlets(order.look) if what == "gloves" else ornaments.bracer(body, order.look) if what == "bracers" else forms.small_things(body, order.look)[what]
    parts = forge.for_good(next(iter(order.look.models.values())), dyes, order.main) if what not in PLACED else [*as_item(layers, dyes, order), *(stone.moved(modelbox.FACING, modelbox.FACING) for stone in stones)]
    if what == "boots" or ours and what in ("gloves", "bracers"):  # a pair
        low, high = modelbox.glb.box(parts)
        far = (high[0] - low[0]) * 0.62
        parts = [p.moved(lambda q, s=s: (s * (q[0] - (low[0] + high[0]) / 2) + s * far * 0.5, q[1] + 0.09 * s, q[2]), lambda n, s=s: (s * n[0], n[1], n[2])) for p in parts for s in (1, -1)]
        for p in parts[1::2]:
            p.faces = [(a, c, b) for a, b, c in p.faces]
    files, said, seen, icon = modelbox.item(code, title, parts, BASES.get(what, what), hak, haks, None, VIEWS.get(what), about, None, table, False, was, also)
    blueprint = {name: files.pop(name) for name in [n for n in files if n.endswith(".uti")]}
    return Made(code, title, f"{what} of your own shape{from_blender(order.look)}" if order.look.models else what, files, blueprint, PLACED.get(what, "left hand" if what in slots.SHIELDS else "right hand"), lambda: enlarged(icon))


def held(order):
    """The sentences for smithy.py and tailor.py: weapon, shield and cloak of a set -> [(what, sentence)]"""
    weapon, shield = TRADES.get(order.trade, ("longsword", "large shield") if order.ac > 3 else ("shortsword", ""))
    metal = order.main if forms.COVERS[forms.KINDS[order.look.kind].main].dye.startswith("metal") and order.main else "steel"
    trim = order.colors["Metal 2"]
    more = [f"{trim} trim"] + ([f"glowing {order.glow} runes" if order.glow else f"{trim} runes"] if "runes" in order.look.extras else [])
    cloak = order.main if order.main and order.main not in METALS else order.colors["Cloth 2"]
    extras = order.look.extras
    lining = " and ".join([*(["a fur collar"] if "fur" in extras else []), *([f"{trim} runes"] if "runes" in extras else []), f"{trim} trim"])
    said = " and ".join(more)
    return [(what, sentence) for what, sentence in (("weapon", f"{metal} {weapon} with {said}"), ("shield", shield and f"{metal} {shield} with {said}"), ("cloak", f"own {'ragged ' if 'spikes' in extras else ''}{cloak} cloak with {lining}")) if sentence]


# ---- from sentences to items, and later changes ---------------------------------------------------------------------------------------
MARK = "make_armor: "  # stands in the comment of an item made here: MARK, piece | its set or - | sentence | what was changed later | ...
WORN = {"armor": "", "helmet": "Helmet", "boots": "Boots", "gloves": "Gauntlets", "belt": "Belt", "ring": "Ring"}  # what a set has
SUITS = {"plate": "Plate", "half plate": "Half Plate", "banded": "Banded Mail", "breastplate": "Breastplate", "chain": "Chainmail", "scale": "Scale Mail", "hide": "Hide Armor", "studded": "Studded Leather", "leather": "Leather", "padded": "Padded Armor", "cloth": "Robe"}
ALONE = rf"^(?:only |just )?(?:an? |the |some |new |own |custom |\w+ ){{0,6}}?(?:helm(?:et)?|great ?helm|sallet)\b"
GONE = r"\b(?:no(?: more)?|without(?: any)?|remove|take off|not)\b (?:the |its |any )?([\w ]+?)(?=$|[,;.]| and | but | with )"


class Known(NamedTuple):
    code: str
    title: str
    piece: str
    group: str
    said: tuple  # the sentence and all changes
    fields: dict


def those_of(own, opened):
    """[Known] of what was made here. own: the files of the module, opened: reads a blueprint"""
    return [one for file, data in (own or {}).items() if file.endswith(".uti") and MARK.encode() in data and (one := known_as(file[:-4], opened(data)))]


def known_as(code, fields):
    """Known, or None if this item was not made here, or somebody wrote something else into its comment"""
    piece, group, *said = noted if len(noted := footprint.wish_in(fields.get("Comment", ""), MARK).split(" | ")) > 2 else ("", "")
    return Known(code, colortext.title(fields["LocalizedName"], code), piece, "" if group == "-" else group, tuple(said), fields) if said else None


def again(title):
    return f"To change it: make_thing again with name={title!r}."


def in_one(name, sentence):
    """What lines_of has taken apart, "the Frostguard set" and "heavy plate", or "only new shoulders" and "layered bronze", is one sentence again -> (name, sentence)"""
    whole = f"{name}: {sentence}"
    return ("", whole) if name and (re.search(r"\bset$", name, re.I) or understood(whole).only) else (name, sentence)


def short(title):
    """A title whose file name still says whose it is: "Frostguard Plate" alone would become "plate", a word that means the game's plate"""
    words = [re.sub(r"[^a-z0-9]", "", w) for w in title.lower().split()]
    words = [w for w in words if w and w not in ("with", "and", "of", "the", "in", "a", "an", "like", "on", "from")]  # "boots_spurs" of boots with spurs
    if len(words) < 2 or len("_".join(words)) <= 13:
        return wardrobe.unmistakable(title if len(words) == len(title.split()) else " ".join(words))
    last = words[-1][:6]
    return f"{''.join(words[:-1])[:12 - len(last)]} {last}"


def called(name, known):
    """Those of [Known] that go by this name: one item, or all of a set"""
    low = re.sub(r"^the |\s+(?:set|outfit)$", "", " ".join(name.lower().split()))
    return low and ([one for one in known if one.group.lower() == low] or [one for one in known if low in (one.title.lower(), one.code)]) or []


def claims(name, sentence, own):
    """Whether a sentence is for this library: own armor in words, or a change of what was made here"""
    if name and called(name, those_of(own, lambda data: load_gff(data)[0])):
        return True
    import forge  # which needs this file, as that one does
    import outfits
    if forge.is_about(sentence) or outfits.claims(sentence):
        return True
    low = in_one(name, sentence)[1].lower()
    alone = re.search(ALONE, low) and (re.search(OWN, low) or any(re.search(rf"\b(?:{words})\b", low) for words in forms.HELM_EXTRAS.values()) or re.search(rf"\b(?:{ORNAMENTS['runes']})\b", low))
    return bool(alone or is_about(low))


def changed(order, sentence, piece=""):
    """The Order with what a later sentence changes about it: "red instead", "no spikes", "a red plume" """
    low = re.sub(r"\s+(?:instead of|rather than) .*$", "", sentence.lower())
    look, off = order.look, []
    for hit in re.finditer(GONE, low):
        off.append(hit[1])
    rest = re.sub(r"\b(?:instead|now|make it|please|also)\b", " ", re.sub(GONE, " ", low))
    new = understood(rest, order.name, look.kind, piece, ({hard_of(look.kind).title().replace("1", " 1"): order.main} if order.main else {}) | {k: v for k, v in order.dyes.items() if k not in order.inks}) if rest.strip(" ,.;") else None
    less = lambda words: any(re.search(rf"\b(?:{words})\b", one) for one in off)
    extras = {e for e in look.extras if not less(ORNAMENTS[e])}
    signs = {spot: one for spot, one in look.signs.items() if not less(CHEST[one[0]] + "|emblem|crest|sign")}
    helm_more = {m for m in order.helm_more if not less(forms.HELM_EXTRAS[m])}
    unused = tuple(one for one in off if not any(re.search(rf"\b(?:{words})\b", one) for words in (*ORNAMENTS.values(), *CHEST.values(), *forms.HELM_EXTRAS.values(), *(h.words for h in forms.HANGS.values()), *(c.words for c in robes.CUTS.values()), "coat", SAID["sash"][0], "emblem|crest|sign|glow")))
    if look.forms.get("hang") and less(forms.HANGS[look.forms["hang"]].words):
        look = look._replace(forms={k: v for k, v in look.forms.items() if k != "hang"})
    if look.robe and less(robes.CUTS[look.robe.cut].words + "|coat|robe"):
        look = look._replace(robe=None, forms={k: v for k, v in look.forms.items() if k != "pelvis"}, covers={k: v for k, v in look.covers.items() if k not in ("robe", "legs")})
    if less(SAID["sash"][0]):
        look = look._replace(forms={k: v for k, v in look.forms.items() if k != "belt"})
    glow = "" if less("glow|" + ORNAMENTS["runes"]) else order.glow
    if new:
        more = new.look
        covers, shapes = (more.covers, more.forms) if new.kind and new.kind != look.kind else (look.covers | more.covers, look.forms | more.forms)
        look = forms.Look(more.kind, covers, shapes, tuple(b or a for a, b in zip(look.shoulder, more.shoulder)), signs | more.signs, frozenset(extras | more.extras), None, look.seed, more.robe or look.robe,
                          models={piece: name for piece, name in look.models.items() if not (piece in more.forms or piece == "sho" and any(more.shoulder))} | more.models)  # what is said of its form now counts more than the model from before
        same = [w for w in new.dyes if w in order.dyes]
        dyes, main = order.dyes | new.dyes, new.main or order.main
        glow, helm_more, unused = new.glow or glow, helm_more | set(new.helm_more), (*unused, *new.unused)
        form = new.helm if any(re.search(rf"\b(?:{one.words})\b", low) for one in forms.HELMS.values()) else order.helm
    else:
        look, dyes, main, form = look._replace(signs=signs, extras=frozenset(extras)), order.dyes, order.main, order.helm
    look = look._replace(glow=tuple(round(v) for v in rgb_of(glow)) if glow and "runes" in look.extras else None)
    kind = forms.KINDS[look.kind]
    return order._replace(look=look, colors=dressed(look, main, dyes, order.only), ac=kind.ac, helm=form, helm_more=tuple(sorted(helm_more)), main=main, glow=glow, dyes=dyes, unused=unused, inks=tuple({*order.inks, *(new.inks if new else ())} - {k for k in (new.dyes if new else ()) if k not in new.inks}))


def order_of(said, piece=""):
    """The Order after a sentence and all changes"""
    import outfits  # which needs this file
    if said[0].startswith(outfits.OUTFIT):
        order = outfits.order_of(said[0])
        for more in said[1:]:
            order = outfits.changed(order, more)
        return order
    order = understood(said[0], "", "", piece)
    for more in said[1:]:
        order = outfits.changed(order, more) if outfits.speaks(more) else changed(order, more, piece)
    return order


def named(order, piece):
    """A title for what got no name"""
    if piece != "armor":
        return " ".join(filter(None, (order.name or order.main.title(), WORN[piece])))
    if order.name and order.name.endswith(f" {SUITS[order.look.kind]}"):  # a set that is called "Ice Blue Plate" by its look
        return order.name
    if order.only:
        return f"{(order.name or order.main or 'Own').title()} {'Shoulders' if 'sho' in order.only else 'Armor'}"
    first = next((e for e, word in (("spikes", "Spiked"), ("runes", "Runed"), ("fur", "Fur-Trimmed")) if e in order.look.extras), "")
    return " ".join(filter(None, (order.name, *((dict(spikes="Spiked", runes="Runed", fur="Fur-Trimmed").get(first, ""), order.main.title()) if not order.name else ()), robes.CUTS[order.look.robe.cut].title if order.look.robe and sort_of(order.look.kind) != "metal" else SUITS[order.look.kind])))


class Work:
    """What one step makes: files for the hak, blueprints for the module, and what is said about each thing. tools: as bench.made_for lends them"""
    def __init__(self, tools):
        self.tools, self.files, self.blueprints, self.things, self.known, self.base = tools, {}, {}, [], those_of(tools.own, tools.opened), tools.table("baseitems")

    def one(self, line, order, piece, title, history, group, old=None, worn=None):
        """Makes one piece, or makes it anew. worn: the fields of the clothes that this one is laid over, see outfits.OVER"""
        import forge  # which needs this file, as the next one does
        import outfits
        tools, want, over = self.tools, outfits.want_of(order, piece), piece == outfits.OVER
        code, unused = old.code if old else tools.code(short(title), {*self.blueprints, *self.files}), f" Not used: {', '.join(map(repr, order.unused))}." if order.unused and line >= 0 else ""
        unused += f" Only in its name: {', '.join(map(repr, want.odd))}." if want and want.odd else ""
        note, dyed, before = gff.CExoString(footprint.with_wish(old.fields.get("Comment", "") if old else "", f"{piece} | {group or '-'} | {' | '.join(history)}", MARK)), {}, order_of(old.said, piece) if old else None
        whose = lambda one: outfits.alone(one, theirs) if (theirs := outfits.want_of(one, piece)) else one
        mine = whose(order)
        if old and (over or piece in ("armor", "helmet")):
            now, then = modelbox.color_fields(numbers_of(mine)), modelbox.color_fields(numbers_of(whose(before)))
            dyed = {} if over else {k: v if v != then[k] else old.fields.get(k, v) for k, v in now.items()}  # what the user chose in the toolset's own color window stays
            same = outfits.same_forms(order, before) if piece != "helmet" else (mine.look, mine.helm, mine.helm_more, mine.only) == ((other := whose(before)).look, other.helm, other.helm_more, other.only)
            if same and history[:-1] == old.said:
                fields = copy.deepcopy(old.fields) if piece == "helmet" else outfits.redyed(copy.deepcopy(old.fields), order, before)
                fields.update(dyed, Comment=note, LocalizedName=outfits.named_so(title) if title != old.title else old.fields["LocalizedName"])
                self.blueprints[f"{code}.uti"] = tools.packed(fields, b"UTI ")
                words = [] if over else [f"{layer.lower()} {in_words(wish)}" for layer, wish in mine.colors.items() if wish != whose(before).colors[layer]]
                self.things.append(Thing(line, code, title, False, f"Changed {title!r}, blueprint {code}: {'only its colors, ' + ', '.join(words) if words else 'only colors of its pieces' if order != before else 'nothing'}.{unused}", hint=again(title)))
                return
        how = dict(was=old and old.fields, also={*self.files, *getattr(tools, "also", ())}, about=f"{title}.")
        if over or piece == "armor":
            done = armor(order._replace(only=outfits.parts_of(order)) if over else order, code, title, tools.hak, tools.haks, tools.table, **how)
        elif piece == "helmet":
            done = helmet(mine, code, title, tools.hak, tools.haks, self.base, **how)
        else:
            done = small(mine, want.what if want else forge.kind_said(history, mine.look.models[piece], piece) if piece in ("shield", "weapon") else piece, code, title, tools.hak, tools.haks, self.base, **how)
        self.files.update(done.files)
        for name, data in done.blueprint.items():
            fields = tools.opened(data)
            if over:
                fields = outfits.laid_over(copy.deepcopy(old.fields if worn is None else worn), fields, order, before if worn is None else None, code, title)
            elif old:  # its magic, its price and what was written about it stay
                look = {k: v for k, v in fields.items() if re.match(r"ModelPart|ArmorPart|\w+Color$|xModel|xArmor", k)}
                if piece == "armor" and not order.only:
                    look.setdefault("ArmorPart_Robe", gff.Byte(0))  # "no coat"
                fields = copy.deepcopy(old.fields)
                fields.update(look | dyed | ({"LocalizedName": outfits.named_so(title)} if title != old.title else {}))
            elif want and want.magic:
                fields.update({k: v for k, v in wardrobe.blueprint(want.magic, tools.own, tools.haks).items() if k in outfits.MAGIC})
            fields = outfits.redyed(fields, order, before) if piece == "armor" else fields
            fields["Comment"] = note
            self.blueprints[name] = tools.packed(fields, b"UTI ")
        if want and piece != "helmet" and (now := outfits.in_words(want)):  # "Changed 'Boots with Spurs': boots" left open whether they are white now
            done = done._replace(said=f"{done.said}, {now}")
        if old and (then := outfits.want_of(before, piece)) and piece != "helmet" and (last := outfits.OF_ONE.match(history[-1])) and (lost := outfits.heard(then, last[2])[1]):
            unused += f" Not used: {', '.join(map(repr, lost))}."
        said = "the clothes from before, on which one sees these things" if over else f"{done.said}, with the magic of {want.magic}" if want and want.magic and not old else forge.said_before(done.said, history)
        self.things.append(Thing(line, code, title, not old, f"{'Changed' if old else 'Made'} {title!r}, blueprint {code}: {said}.{unused}", done.look() if done.look and getattr(tools, "pictures", True) else None, hint=again(title)))


    def on_one_page(self, begin):
        """The pictures of all that was made since then come together: one look shows whether it belongs together"""
        some = self.things[begin:]
        if len(seen := [one.picture for one in some if one.picture]) > 1:
            self.things[begin:] = [one._replace(picture=None if k else all_on_one(seen)) for k, one in enumerate(some)]


def made(rows, tools):
    """shelf.Maker.made: [(name or "", sentence)] -> ({file: bytes} for the hak, {blueprint: bytes} for the module, [Thing]). tools: as bench.made_for lends them"""
    import forge  # which needs this file, as the next two do
    import mantles
    import outfits
    work = Work(tools)
    files, blueprints, things, known, one = work.files, work.blueprints, work.things, work.known, work.one
    for n, (name, sentence) in enumerate(rows):
        name, clean = " ".join(name.split()), " ".join(sentence.split()).replace(" | ", ", ")
        older = called(name, known)
        clean = forge.kept_in(clean, forge.job_of(older[0].piece) if older else "")
        older = older or [one for one in known if one.said == (clean,)]
        if outfits.row(work, n, name, clean, older):
            continue
        if older:
            anew = older[0].piece == "armor" and claims("", clean, {}) and kind_in(clean.lower())
            if anew and older[0].group:
                clean = in_one(f"the {older[0].group} set", clean)[1]
            for k, was in enumerate(older):
                history = (clean,) if anew or was.said == (clean,) else (*was.said, clean)
                one(-1 if k else n, order_of(history, was.piece)._replace(name=was.group), was.piece, was.title, history, was.group, was)
            continue
        if held_ := {"shield", "weapon"} & {*forge.models_in(clean)[1]}:
            what = re.sub(r"^(?:an?|the|some) ", "", clean, flags=re.I)
            one(n, understood(clean), min(held_), name or forge.named(what, forge.without(what)[0].strip()).title(), (clean,), "")
            continue
        name, clean = in_one(name, clean)
        order = understood(clean, name)
        if order.whole:
            group, begin = order.name or name or " ".join(filter(None, (order.main.title(), SUITS[order.look.kind]))), len(things)
            order = order._replace(name=group)
            for piece in WORN:
                one(n if piece == "armor" else -1, order, piece, named(order, piece), (clean,), group)
            more = [(f"{group} {what.title()}" if what != "weapon" else f"{group} {text.split(' with ')[0].removeprefix(order.main or 'steel').removeprefix('steel').strip().title()}", text) for what, text in held(order)]
            other_files, other_prints, other_things = tools.others([row for row in more if not mantles.is_about(row[1])])
            for row in (row for row in more if mantles.is_about(row[1])):
                further = copy.copy(tools)
                further.also = {**(getattr(tools, "also", None) or {}), **files, **other_files}
                new = mantles.made([row], further)
                other_files, other_prints, other_things = other_files | new[0], other_prints | new[1], [*other_things, *new[2]]
            files.update(other_files)
            blueprints.update(other_prints)
            things += [thing._replace(line=-1) for thing in other_things]
            work.on_one_page(begin)
            things[-1] = things[-1]._replace(told=f"{things[-1].told}\nAll of the set go by the name {group}: 'a {order.trade or 'knight'} in the full {group} set' wears it. One piece alone is changed with its name, "
                                             f"suit, helmet and the small pieces together with name={group!r}.")
            continue
        piece = "helmet" if re.search(ALONE, clean.lower()) and not kind_in(re.sub(r"\bhelm.*", "", clean.lower())) else "armor"
        if piece == "helmet":
            order = understood(clean, name, "", piece)._replace(only=())
        one(n, order, piece, name or order.name or piece == "helmet" and outfits.title_in(clean) or named(order, piece), (clean,), "")
    return files, blueprints, things


def group_in(text, known):
    """(the words, its name) of a set made here that somebody shall wear: "in the full Frostguard set" """
    for group in sorted({one.group for one in known if one.group}, key=lambda one: (len(one), one), reverse=True):
        if hit := re.search(rf"\s*,?\s*(?:in|with|wearing|and|has|wears)?\s*(?:the |a |all of the )?(?:full |whole |complete |matching )?{re.escape(group)}(?:'s)? (?:set|armou?r|outfit|gear|suit)\b", text, re.I):
            return hit[0], group
    return None


def codes_of(group, own, opened):
    """The blueprints of all that belongs to a set, with its weapon, shield and cloak, which other parts of the program made"""
    out = [one.code for one in those_of(own, opened) if one.group == group]
    for file, data in own.items():
        if file.endswith(".uti") and file[:-4] not in out and group.encode() in data and colortext.title(opened(data)["LocalizedName"]).startswith(f"{group} "):
            out.append(file[:-4])
    return out


ENDS = r"(\s*[,;.]\s*|\s+(?:with|and)\s+)"


BESIDE = r"\b(?:crown(?:s|ed)?|circlets?|tiaras?|diadems?|coronets?|swords?|blades?|hammers?|eyes|wings)\b"  # signs of ours that somebody can also wear on the head, hold or have
SPOT = r"\b(?:emblem|crest|sign|symbol|chest|breast|front|back|tabard|surcoat|shoulders?|pauldrons?|belt|buckle)\b"
CARRIED = r"\b(?:over|across|at|beside|in) (?:his|her|their|its|the|one|an?)\b|\b(?:his|her|their|its) (?:back|belt|shoulders?|sides?|hips?)\b"  # "a sword at his belt"


def is_on_it(before, piece):
    """Whether the words say that a sign is on what somebody wears: "a sword on the chest", and "a sword" after "a tabard with". before: what stands before the piece"""
    return bool(re.search(SPOT, piece) and not re.search(CARRIED, piece) or re.search(r"\b(?:tabard|surcoat|belt|cloaks?|capes?|mantles?)\W+(?:with|bearing|showing)\W*$", before))


def is_theirs(before, piece):
    """Whether a piece of a sentence about somebody speaks of a crown to wear, a sword to hold, or of eyes, and of no emblem"""
    return bool(re.search(BESIDE, piece)) and not is_on_it(before, piece)


def worn_in(text, any_kind=False):
    """(the words, only what they wear) of own armor in a sentence about somebody: "a knight in spiked black plate with a red skull on the chest and a longsword". It ends where a piece is no longer
    about armor. any_kind: also a suit that the game has by itself, "silver plate", but no clothes"""
    for hit in re.finditer(r"\s*,?\s*\b(?:in|wearing|wears|clad in|dressed in)\s+(?=[a-z])", text, re.I):
        out, end, start = "", hit.end(), hit.end()
        pieces = re.split(ENDS, text[start:], flags=re.I)
        for n in range(0, len(pieces), 2):
            more = out + (pieces[n - 1] if n else "") + pieces[n]
            if is_theirs(more[:len(more) - len(pieces[n])].lower(), pieces[n].lower()):
                break
            if understood(more).unused or is_set(more.lower()):
                break
            out, end = more, start + len(more)
        if out and (claims("", out, {}) or any_kind and (kind := kind_in(out.lower())) and forms.KINDS[kind[0]].ac and not wardrobe.cut_for(out)):
            return text[hit.start():end], out.strip()
    return None
