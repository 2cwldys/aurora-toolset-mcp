"""Plain clothes for plain people: a shirt and trousers, a vest over a shirt, a coat, an apron, in any colors, a doublet for those who can afford it, regalia for a king and a queen, and rags for those who
have nothing. The palette has little of that, and most of it leaves the legs bare. They are put together from the game's own pieces, so nobody needs a hak for them. This module understands the words and writes the item. One more garment is one
more entry in GARBS"""
import io
import re
from typing import NamedTuple

import colors
import gfftree
import modelbox
import tilebook
import wardrobe
from terrain import found_file

FROM = "nw_cloth022"  # clothes of the game: how heavy, how dear and how thick such clothes are
# what is named in a sentence, the outermost first: (its words, its color if nobody says one)
PIECES = {"regalia": (r"regalia|royal (?:clothes|clothing|attire|garb|garments?)", "burgundy"), "lining": (r"linings?", "regalia"), "coat": (r"(?:over)?coats?|jackets?", "brown"), "apron": (r"aprons?", "brown"), "doublet": (r"doublets?", "burgundy"), "vest": (r"vests?|waistcoats?|jerkins?", "brown"),
          "rags": (r"rags|tatters|sackcloth|tattered clothes", "10"), "shirt": (r"shirts?|tunics?|blouses?|smocks?|sweaters?|jerseys?", "cream"), "trousers": (r"trousers|pants|breeches|leggings|hose|slacks", "dark brown"), "boots": (r"boots?|shoes?", "brown"),
          "gown": (r"dress(?:es)?|gowns?|robes?", ""), "sleeves": (r"sleeves", ""), "trim": (r"trims?|trimming|buttons|laces?|edges?", "iron")}  # buttons and laces: what shines is for the rich
OF = {"leather": "brown", "linen": "cream", "wool": "gray", "woolen": "gray", "woollen": "gray", "cotton": "white", "fur": "brown", "hide": "brown"}  # the color of what it is made of
PLAIN = r"\b(?:an?|the|some|his|her|its|their|plain|simple|long|short|loose|very|rather|old|new|worn|warm|thick|thin|good|clean|neat|work|working|own|pair of|made|dyed|colou?red|of)\b"
UNSEEN = r"\b(?:torn|ragged|tattered|dirty|filthy|patched|faded|stained|shabby|muddy|bloody|threadbare)\b(?! clothes)"  # the game's pieces are whole and clean, so this is told

def pieces(torso, pelvis, thigh, shin, bicep, forearm, robe=0, hand=2, foot=6):
    """{the name of a field: the number of a piece of the game}. 1 is bare skin, but for the hand of a man, which is half a glove in the color of his trousers. 2 ends his sleeve"""
    both = {"Thigh": thigh, "Shin": shin, "Foot": foot, "Bicep": bicep, "FArm": forearm, "Hand": hand, "Shoul": 0}
    return {"Torso": torso, "Pelvis": pelvis, "Neck": 1, "Belt": 0, "Robe": robe} | {f"{side}{name}": number for name, number in both.items() for side in "LR"}


class Garb(NamedTuple):
    his: dict[str, int]
    hers: dict[str, int]  # with the trousers of a man her hips would be bare
    dyes: dict[str, str]  # {the layers of the toolset's color chart: whose color they have}
    trim: str = ""  # its color if nobody says one, where that isn't iron


METALS = {"Metal 1": "trim", "Metal 2": "trim"}
GARBS = {
    "regalia": Garb(pieces(50, 26, 4, 3, 4, 4, 4), pieces(50, 63, 63, 63, 4, 4, 6, 1), {"Cloth 1": "regalia", "Cloth 2": "lining", "Leather 1": "trim", "Leather 2": "trim", **METALS}, "gold"),
    "coat": Garb(pieces(50, 26, 4, 9, 4, 4, 20), pieces(50, 63, 63, 9, 4, 4, 20, 1), {"Leather 1": "coat", "Leather 2": "shirt", "Cloth 1": "trousers", "Cloth 2": "boots", **METALS}),
    "apron": Garb(pieces(50, 26, 4, 16, 1, 1, 38), pieces(50, 63, 63, 63, 3, 3, 38, 1), {"Leather 1": "apron", "Cloth 2": "shirt", "Cloth 1": "trousers", "Leather 2": "boots", **METALS}),
    "doublet": Garb(pieces(50, 26, 8, 3, 8, 8), pieces(50, 63, 63, 63, 8, 8, hand=1), {"Cloth 2": "doublet", "Cloth 1": "trousers", "Leather 1": "doublet", "Leather 2": "trousers", "Metal 1": "sleeves", "Metal 2": "trim"}),
    "vest": Garb(pieces(50, 2, 4, 16, 4, 4), pieces(50, 63, 63, 63, 4, 4, hand=1), {"Cloth 2": "vest", "Leather 1": "shirt", "Cloth 1": "trousers", "Leather 2": "boots", **METALS}),
    "rags": Garb(pieces(9, 26, 4, 1, 1, 1, hand=1, foot=1), pieces(39, 63, 63, 1, 1, 1, 3, 1, 1), {"Cloth 1": "rags", "Cloth 2": "rags", "Leather 1": "boots", "Leather 2": "boots", **METALS}),
    "shirt": Garb(pieces(50, 2, 4, 16, 4, 4), pieces(50, 63, 63, 63, 4, 4, hand=1), {"Cloth 2": "shirt", "Leather 1": "shirt", "Cloth 1": "trousers", "Leather 2": "boots", **METALS})}


class Plain(NamedTuple):
    garb: str  # one of GARBS
    tones: dict[str, str]  # {one of PIECES: its color}, as far as it was said
    title: str
    female: bool = False
    said: bool = True  # its shape is always named
    slot: str = "chest"
    unused: tuple = ()


def understood(phrase):
    """-> Plain, or None if the phrase is about something else, also in part: "a brown vest over a cream shirt", "dark green shirt and gray trousers", "leather apron" """
    text = " ".join(str(phrase or "").lower().replace("grey", "gray").split())
    text = re.sub(rf"^(?:({'|'.join(words for words, _ in PIECES.values())})|\w+)\s*[:=]\s*(.*)$", lambda hit: f"{hit[2]} {hit[1] or ''}".strip(), text)  # "coat: dark red", "clothes: a red shirt"
    odd, text, tones, names = re.findall(UNSEEN, text), re.sub(UNSEEN, " ", text), {}, {}
    for piece in filter(None, (" ".join(re.sub(PLAIN, " ", one).split()) for one in re.split(r"[,;()]|\b(?:with|and|over|under|beneath|above|in|on top of|wearing)\b", text))):
        kind, hit = next(((kind, hit) for kind, (words, _) in PIECES.items() if (hit := re.search(rf"(?:^|\s)({words})$", piece))), (None, None))
        look = piece[:hit.start()].strip() if hit else ""
        if not kind or look and look not in OF and not wardrobe.is_color(look):
            return None  # "noble's tunic" and "chainmail with a red vest" are for others. What is said twice counts as it was said last
        tones[kind], names[kind] = OF.get(look, look), piece
    if not {*tones} - {"lining", "sleeves", "trim"}:  # "blue trim" is about what somebody wears already
        return None
    garb = next((kind for kind in PIECES if kind in tones and kind in GARBS), "shirt")
    if "gown" in tones:  # "a white apron over a blue dress": all that one sees below the apron is blue. A dress alone is for others
        if garb not in ("apron", "coat", "vest"):
            return None
        below = tones.pop("gown")
        tones = {"shirt": below, "trousers": below, **tones}
    if not known(garb):
        return None
    return Plain(garb, {kind: color for kind, color in tones.items() if color}, wardrobe.titled(" and ".join([names[kind] for kind in PIECES if kind in names and kind != "lining"][:2])), unused=tuple(odd))


def known(garb):
    """Whether this game has all the pieces: an older one lacks a few, and so does the one of the tests"""
    there, parts = tilebook.base(), {field: part for part, (_, _, field) in modelbox.BODY.items()} | {"Robe": "robe"}
    return all(f"p{sex}h0_{parts[field]}{number:03}.mdl" in there for sex, those in (("m", GARBS[garb].his), ("f", GARBS[garb].hers)) for field, number in those.items() if number and field in parts)


def tone(plain, piece):
    """The color of one of PIECES: what was said, or what it mostly has, or that of the piece that it goes with"""
    usual = piece == "trim" and GARBS[plain.garb].trim or PIECES[piece][1]
    return plain.tones.get(piece) or (tone(plain, usual) if usual in PIECES else usual) or plain.tones.get("trim") or "silver"


def numbers(plain, haks=()):
    """{field of the item: number} of all that one sees of it"""
    garb = GARBS[plain.garb]
    dyes = {layer: tone(plain, piece) for layer, piece in garb.dyes.items()}
    return {f"ArmorPart_{field}": number for field, number in (garb.hers if plain.female else garb.his).items()} | {f"{layer.replace(' ', '')}Color": colors.number(layer, color, haks) for layer, color in dyes.items()}


def item(plain, code, haks=()):
    """The file of the item, a .uti"""
    from nwn import gff
    fields, kind = gff.read(io.BytesIO(found_file(f"{FROM}.uti", haks)[0]))
    fields |= {field: gff.Byte(number) for field, number in numbers(plain, haks).items()}
    fields |= {f"x{field}": gff.Word(number) for field, number in numbers(plain, haks).items() if f"x{field}" in fields}
    fields |= {"TemplateResRef": gff.ResRef(code), "Tag": gff.CExoString(code.upper()), "Identified": gff.Byte(1), "Description": gff.CExoLocString(0xFFFFFFFF, {}), "DescIdentified": gff.CExoLocString(0xFFFFFFFF, {}),
               "LocalizedName": gff.CExoLocString(0xFFFFFFFF, {modelbox.GenderedLanguage(modelbox.Language.ENGLISH, modelbox.Gender.MALE): plain.title})}
    out = io.BytesIO()
    gfftree.write(out, fields, kind)
    return out.getvalue()


def is_like(fields, plain, haks=()):
    """Whether an item looks like that already"""
    return not fields.get("PropertiesList") and all(int(fields.get(field, -1)) == number for field, number in numbers(plain, haks).items())


CUT = wardrobe.Cut(understood, lambda name, wish, fields: None, is_like, item, "put together from pieces of the game", fitted=lambda plain, who: plain._replace(female=bool(int(who.get("Gender", 0)))))
