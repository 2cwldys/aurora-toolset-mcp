"""Cloaks without magic in any color. The palette of the game has only magic ones, so "a red hooded cloak" becomes an item of its own: one of the game's
sixteen cloaks, dyed. This module understands the words, writes the item and draws it, for the toolset shows no cloaks on people."""
import functools
import io
import re
from typing import NamedTuple

from PIL import Image

import colors
import gfftree
import glb
import hakbox
import modelbox
import paintbox
import wardrobe
from terrain import found_file

NOUN = r"cloaks?|capes?|mantles?"
FROM = "nw_maarcl055"  # a cloak of the game, without its magic
# number in cloakmodel.2da: (words for it, the dyes of its cloth, those of its edges, collar and emblem)
LOOKS = {5: (r"hood(?:ed)?|cowl(?:ed)?|travell?er'?s?|travell?ing|ranger'?s?|rogue'?s?|thief'?s?|hunter'?s?", "Cloth 2", "Cloth 1|Metal 1|Metal 2"),
         14: (r"dragons?|draconic", "Cloth 1|Cloth 2", "Leather 1|Leather 2"), 11: (r"skulls?|cyric|evil|blackguard'?s?", "Cloth 1|Cloth 2", "Leather 1|Leather 2"),
         12: (r"helm|fists?|paladin'?s?|gauntlets?", "Cloth 1|Cloth 2", "Leather 1|Leather 2"), 13: (r"torm|(?:a )?hand|crusader'?s?", "Cloth 1|Cloth 2", "Leather 1|Leather 2"),
         15: (r"stars?|starry|starred|night sky|astral", "Cloth 2", "Cloth 1|Leather 1|Leather 2|Metal 1|Metal 2"), 9: (r"wizard'?s?|mage'?s?|magic(?:al)?|mystic(?:al)?|sorcerer'?s?|archmage'?s?", "Cloth 2", "Cloth 1|Leather 1|Leather 2"),
         2: (rf"runes?|{paintbox.RUNED}|arcane|letters|script|inscribed|writing", "Cloth 1|Cloth 2", "Metal 1|Metal 2"), 4: (r"ornate|embroider(?:ed|y)|decorated|patterned|fine|rich", "Cloth 1", "Leather 1|Leather 2|Metal 2"),
         3: (r"great|heavy|thick|winter|warm|big|large|wool(?:len)?", "Cloth 1", "Leather 1|Leather 2"), 8: (r"el(?:f|ven|vish)", "Cloth 2", "Cloth 1|Metal 1"),
         7: (r"elegant|royal|king'?s?|queen'?s?|vines?|flowers?|silk(?:en)?|velvet", "Cloth 2", "Cloth 1|Leather 2"), 6: (r"fancy|noble|noblem[ae]n'?s?|lord'?s?|lady'?s?|collar(?:ed)?|trimmed", "Cloth 2", "Cloth 1|Leather 2"),
         10: (r"jewel(?:l?ed|s)?|gems?|scal(?:y|ed|es)|fur(?:red|ry)?|feather(?:ed|s|y)?|beaded", "Cloth 1|Cloth 2", "Metal 1|Metal 2|Leather 1|Leather 2"), 16: (r"wide collar|scholar'?s?", "Cloth 2", "Cloth 1|Leather 1|Leather 2"),
         1: (r"plain|simple|short|half|asymmetric(?:al)?|ragged|old|worn|dirty|long|flowing|billowing|own", "Cloth 1|Cloth 2", "Metal 1|Metal 2")}
USUAL = "dark brown"
METAL = {"gold": "gold", "golden": "gold", "silver": "silver", "copper": "copper", "bronze": "bronze", "brass": "bronze"}


class Cloak(NamedTuple):
    look: int  # the row of cloakmodel.2da
    said: bool  # was the look said, or only a color?
    dyes: dict[str, str]  # {layer: color}
    title: str
    unused: list[str]
    main: str = ""  # its colors as they were said
    trim: str = ""
    slot: str = "cloak"


def understood(phrase):
    """-> Cloak, or None if the phrase is about something else: "a black hooded cloak with gold trim", "red cape with a dragon on it", "cloak: dark blue" """
    text = " ".join(str(phrase or "").lower().replace("grey", "gray").split())
    text = re.sub(rf"^((?:[\w' -]+ )?(?:{NOUN}))\s*[:=]\s*(?:(?!.*\b(?:{NOUN})\b)(.+)|(.+))$", lambda m: re.sub(r"^(.*?)(?=\s+with\b|\s*[,;]|$)", lambda first: f"{first[1]} {m[1]}", m[2], count=1) if m[2] else m[3], text)
    if not (hit := re.fullmatch(rf"(.*?)\b({NOUN})\b(.*)", text)):
        return None
    if named := re.match(r"\s*of (?:the )?(.+)$", hit[3]):  # "cloak of protection" is a thing of the game, "cloak of dark red velvet" none
        if not wardrobe.is_color(named[1]) and not any(re.search(rf"\b(?:{pattern})\b", named[1]) for number, (pattern, _, _) in LOOKS.items() if number != 1):
            return None
    noun = re.sub(r"s$", "", hit[2])
    parts = re.split(r"\s*[,;()]\s*|\s+(with|and|in|of|that|which|has|on)\s+", f" {hit[3]} ")
    pieces = [("", hit[1]), *((joint if joint == "of" else "with", piece) for joint, piece in zip([None, *parts[1::2]], parts[::2]))]
    look, main, trim, unused, named = 0, "", "", [], []
    for joint, piece in pieces:
        piece = whole = " ".join(re.sub(r"\b(?:an?|the|some|his|her|its|it|back|made|colou?red|dyed|all|is|are|has|have|very)\b", " ", piece).split())
        if not piece:
            continue
        named.append(whole if not joint else f"{joint} {whole}")
        for number, (pattern, _, _) in LOOKS.items():
            if found := re.search(rf"\b(?:{pattern})(?![\w'])", piece):
                look = look or number
                piece = " ".join((piece[:found.start()] + " " + piece[found.end():]).split())
                break
        part, color = wardrobe.part_in(piece, None) if piece else (None, "")
        if not color:
            continue
        if not wardrobe.is_color(color):
            unused.append(piece)
            named.pop()
        elif joint == "with" and main or part == "trim" or re.search(r"\b(?:lining|inside|emblem|symbol|clasp|collar|hem)\b", piece):
            trim = trim or color_of(color)
        else:
            main = main or color_of(color)
    said = bool(look)
    number = look or (6 if trim else 1)  # the plain one has no edge that could have a color
    after = [n for n in named if n.startswith("with ")]
    title = wardrobe.titled(" ".join([*(n for n in named if not re.match(r"with |of ", n)), noun, *(n for n in named if n.startswith("of ")), *after[:1], *(f"and {n[5:]}" for n in after[1:2])]))
    return Cloak(number, said, dyes_of(number, main, trim), title, unused, main, trim)


def color_of(words):
    """"dark green" of "dark green watch" and of "festive dark green": the other words are a name. What is one color for the game stays whole, "jet black" """
    words = words.split()
    part = lambda word: wardrobe.is_color(word) or word in colors.SHADES or re.fullmatch(colors.GLEAMS, word)
    runs = (words[n:m] for n in range(len(words)) for m in range(n + 1, len(words) + 1))
    return " ".join(max((run for run in runs if " ".join(run) in colors.CLOTH or all(map(part, run)) and wardrobe.is_color(run[-1])), key=len, default=words))


def dyes_of(look, main, trim):
    """{layer: color} for a cut, whose edges may be of other layers than those of the next one"""
    edge, main, dyes = LOOKS[look][2].split("|"), main or USUAL, {}
    for layer in colors.WORN:
        color = trim or (main if not layer.startswith("Metal") else next((METAL[w] for w in main.split() if w in METAL), "silver")) if layer in edge else main
        dyes[layer] = color if not layer.startswith("Metal") or layer in edge else "silver"
    return dyes


def recolored(look, wish, has):
    """{layer: color} of a cloak that gets another color: what wish says, and the numbers it has for all else. An edge of the color of the cloth is no trim, and goes along with it"""
    edge = LOOKS[look][2].split("|")
    cloth = next(has[layer] for layer in colors.WORN if layer not in edge and not layer.startswith("Metal"))
    follows = lambda layer: not layer.startswith("Metal") and (layer not in edge or has[layer] == cloth)
    return {layer: wish.trim if wish.trim and layer in edge else wish.main if wish.main and follows(layer) else str(has[layer]) for layer in colors.WORN}


def changed(name, wish, look=0, has=None):
    """A cloak of this name in the colors of wish, with the trim it has, or None if it is one of the game's things, "cloak of protection". look: the cut it has, which stays unless it is the plain
    one, on which no trim can be seen. has: {layer: number} of its colors, for a name such as "Watch Cloak" doesn't tell them"""
    text = " ".join(str(name).lower().split())
    if not (old := understood(text) or understood(text := f"{text} cloak")):
        return None
    if wish.main:
        text = re.sub(rf"\b{re.escape(old.main)}\b", wish.main, text, count=1) if old.main else f"{wish.main} {text}"
    if wish.trim:
        text = re.sub(rf"\bwith ((?:\S+ )*?){re.escape(old.trim)}\b", rf"with \1{wish.trim}", text) if old.trim else f"{text} with {wish.trim} trim"
    new = understood(text)
    look = look if look in LOOKS and look != 1 else new.look
    return new._replace(look=look, dyes=recolored(look, wish, has) if has else dyes_of(look, new.main, new.trim), title=wardrobe.titled(text), unused=wish.unused)


def numbers(cloak, haks=()):
    """{layer: number in the toolset's chart}"""
    return {layer: colors.number(layer, color, haks) for layer, color in cloak.dyes.items()}


def item(cloak, code, haks=()):
    """The file of the item, a .uti"""
    from nwn import gff
    fields, kind = gff.read(io.BytesIO(found_file(f"{FROM}.uti", haks)[0]))
    fields |= {f"{layer.replace(' ', '')}Color": gff.Byte(n) for layer, n in numbers(cloak, haks).items()}
    fields |= {"ModelPart1": gff.Byte(cloak.look), "PropertiesList": gff.List([]), "Cost": gff.Dword(0), "AddCost": gff.Dword(0), "Identified": gff.Byte(1), "Description": gff.CExoLocString(0xFFFFFFFF, {}),
               "DescIdentified": gff.CExoLocString(0xFFFFFFFF, {}), "TemplateResRef": gff.ResRef(code), "Tag": gff.CExoString(code.upper()),
               "LocalizedName": gff.CExoLocString(0xFFFFFFFF, {modelbox.GenderedLanguage(modelbox.Language.ENGLISH, modelbox.Gender.MALE): cloak.title})}
    if "xModelPart1" in fields:
        fields["xModelPart1"] = gff.Word(cloak.look)
    out = io.BytesIO()
    gfftree.write(out, fields, kind)
    return out.getvalue()


def is_like(fields, cloak, haks=()):
    """Whether an item is this cloak already"""
    return fields.get("ModelPart1") == cloak.look and not fields.get("PropertiesList") and all(int(fields.get(f"{layer.replace(' ', '')}Color", -1)) == n for layer, n in numbers(cloak, haks).items())


def again(name, wish, fields):
    """wardrobe.Cut.changed. One of the game with its magic isn't changed, only copied and dyed"""
    return None if fields.get("PropertiesList") else changed(name, wish, int(fields.get("ModelPart1", 0)), {layer: int(fields[f"{layer.replace(' ', '')}Color"]) for layer in colors.WORN})


CUT = wardrobe.Cut(understood, again, is_like, item, "a cloak without magic", ". The toolset draws no cloaks on people, the game does")


@functools.lru_cache(maxsize=8)
def shape(look, body="pmh0", haks=()):
    """The cloak in gray as [Part], around that body"""
    table = hakbox.read_table("cloakmodel", haks)[0]
    model, paint = (int(table.rows[look][table.column(name)]) for name in ("MODEL", "TEXTURE"))
    parts = modelbox.of_game(f"{body}_cloak_{model:03}")
    for part in parts:
        part.material.name = f"cloak_{paint:03}"
        part.material.picture, part.material.numbers = modelbox.painted(f"cloak_{paint:03}.plt")
    return parts


def picture(item_fields, size=(220, 420), haks=()):
    """How it looks from behind"""
    dyes = {name.replace(" ", "").lower(): int(item_fields[f"{name.replace(' ', '')}Color"]) for name in colors.WORN}
    parts = []
    for part in shape(int(item_fields["ModelPart1"]), haks=haks):
        parts.append(part.moved(lambda p: p))
        parts[-1].material = glb.Material(part.material.name, part.material.color, modelbox.dyed(part.material.picture, part.material.numbers, dyes), False)
    page = Image.new("RGBA", size, "#2a2f3c")
    page.alpha_composite(glb.draw(parts, size, glb.angle(200, 6)))
    return page.convert("RGB")
