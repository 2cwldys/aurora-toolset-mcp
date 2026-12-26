"""Every place of this game where somebody wears or carries something, a line for each: what people call the things that go in, what one sees of them, which pieces of the armor are seen in their place, where it lies
in the window of the game, and on which bone it hangs. What another hak can change is asked and not written down: which things go in, what they look like and in which files, and how many squares their picture takes.
The numbers of the places are those of the engine, wardrobe.SLOTS. A word more, or a piece more, is one more entry here"""
import functools
import re
from typing import NamedTuple

import hakbox
import modelbox
import tilebook
import wardrobe

BODY, HAND, FLIGHT, PICTURE = "on the body", "in the hand", "only in flight", "only its picture in the inventory"  # what one sees of a thing that somebody has there
WINDOW = 11, 6  # squares of the game's own window of equipment, wide and high


class Slot(NamedTuple):
    title: str         # as people read it
    things: str        # a pattern of what people call the things that go in
    seen: str          # BODY, HAND, FLIGHT or PICTURE. The game decides that, no table: a model for boots would stay unseen
    spot: tuple = ()   # (x, y, wide, high) in WINDOW, from its upper left corner. () for what only creatures have: no player sees that
    bones: dict = {}   # {bone: what hangs on it}
    pieces: tuple = ()  # of PIECES: what of the armor one sees in its place
    files: tuple = ()  # (model, picture), if the game looks for others than its Form says
    note: str = ""     # what surprises people


SLOTS = {  # "the second ring" and "right claws" are asked before those that are any ring and any claws
    "head": Slot("Head", r"helm(?:et)?s?|sallets?|hats?|hoods?|masks?|headgear", BODY, (7, 0, 2, 2.4), {"head_g": "a helmet"},
                 note="It takes the place of the whole head with hair and beard, so it is closed on all sides. There is one model for everybody, which the game makes smaller or larger for each race. A crown, or an open face, is another head and no helmet"),
    "chest": Slot("Body", r"armou?rs?|suits?|(?:full |half |field )?plate(?: ?mail)?|(?:chain|scale|splint|banded)(?: ?mail)?|leathers?|robes?|gowns?|dress(?:es)?|cloth(?:es|ing)|outfits?|tunics?|coats?|vests?", BODY, (2, 0, 3, 4),
                  note="19 pieces with a number each: neck, torso, belt, hips, a robe over them, and shoulder, upper arm, forearm, hand, thigh, shin and foot of both sides. The torso decides the armor class"),
    "boots": Slot("Feet", r"boots?|shoes?|sandals?|slippers?|footwear|sabatons?", PICTURE, (9, 4, 2, 2), pieces=("shins", "feet")),
    "arms": Slot("Hands", r"gloves?|gauntlets?|mittens?|bracers?|vambraces?|wristbands?|bracelets?", PICTURE, (7, 2.4, 2, 1.6), pieces=("hands", "forearms")),
    "right hand": Slot("Right hand", r"weapons?|maces?|hammers?|sta(?:ffs?|ves)|spears?|daggers?|knives|knife|slings?|flails?|\w*(?:swords?|axes?|bows?)", HAND, (0, 0, 2, 6), {"rhand": "what one holds", "lhand": "a bow"},
                       note="A bow lies here, but is held in the left hand. What needs both hands leaves no room for a shield"),
    "left hand": Slot("Left hand", r"shields?|bucklers?|torch(?:es)?|lanterns?|off[- ]?hand", HAND, (5, 0, 2, 4), {"lforearm": "a shield", "lhand": "a torch, a second weapon"}),
    "cloak": Slot("Back", r"cloaks?|capes?|mantles?", BODY, (9, 0, 2, 4), {"cloak_g": "a cloak, as a skin on all bones below it"}, files=("{body}_cloak_{n}", "icloak_m_{n}"),
                  note="It swings with its own bones, and needs a row in cloakmodel.2da, which also says whether it hides wings. The toolset draws none on people, the game and the preview do"),
    "right ring": Slot("Right ring", r"(?:second|other) rings?", PICTURE, (7, 4, 1, 1)),
    "left ring": Slot("Left ring", r"rings?|signets?", PICTURE, (7, 5, 1, 1)),
    "neck": Slot("Neck", r"amulets?|necklaces?|pendants?|medallions?|talismans?|torcs?|(?:holy )?symbols?|scarabs?|periapts?|brooch(?:es)?", PICTURE, (8, 4, 1, 2), note="A gorget or a collar is a piece of the armor"),
    "belt": Slot("Waist", r"belts?|girdles?|sash(?:es)?", PICTURE, (5, 4, 2, 2), pieces=("belt",)),
    "arrows": Slot("Arrows", r"arrows?|quivers?", FLIGHT, (3, 4, 1, 2), files=("{cls}_001", ""),
                   note="Nobody sees a quiver. In flight all arrows look the same, whatever their picture: ammunitiontypes.2da has one model for them, and others for acid, cold, electricity, fire and sound"),
    "bullets": Slot("Bullets", r"(?:sling ?)?(?:bullets?|stones?)", FLIGHT, (4, 4, 1, 2), files=("{cls}_001", ""), note="In flight all look the same, as with arrows"),
    "bolts": Slot("Bolts", r"bolts?|quarrels?", FLIGHT, (2, 4, 1, 2), files=("{cls}_001", ""), note="In flight all look the same, as with arrows"),
    "creature weapon right": Slot("Right claw", r"right (?:claws?|talons?)", PICTURE, note="As the claws of the other side"),
    "creature weapon left": Slot("Left claw", r"(?:left )?(?:claws?|talons?)", PICTURE, note="Only creatures have it, and no player sees its picture: what one sees is their own body"),
    "creature bite": Slot("Bite", r"bites?|fangs?|stings?|slams?", PICTURE, note="As the claws, for mouth, tail or horns"),
    "creature hide": Slot("Hide", r"hides?|creature skins?", PICTURE, note="As the claws. It holds what a creature resists, and other gifts of its skin"),
}


class Form(NamedTuple):
    """How the game puts together what a thing looks like. In its names {cls} is ItemClass of baseitems.2da, {part} b, m or t from the handle up, {body} such as pmh0: sex, race and build, {sex} m or f,
    {piece} of an armor, and {n} a number of three digits"""
    model: str
    picture: str
    colors: str


FIELDS = "six fields of the toolset: metal, cloth and leather, two of each"
FORMS = {0: Form("{cls}_{n}", "i{cls}_{n}", "as it is painted"), 1: Form("{cls}_{n}", "i{cls}_{n}", FIELDS), 2: Form("{cls}_{part}_{n}", "i{cls}_{part}_{n}", "three parts, each with ready-made colors"),
         3: Form("{body}_{piece}{n}", "ip{sex}_{piece}{n}", f"{FIELDS}, for all of it or one piece")}  # by ModelType of baseitems.2da


class Piece(NamedTuple):
    parts: tuple  # of modelbox.BODY, which knows the bone and the field of each
    things: str   # a pattern of what people call it


PIECES = {  # of what lies in "chest", from top to bottom
    "neck": Piece(("neck",), r"gorgets?|bevors?|collars?|necks?|neck ?guards?"),
    "shoulders": Piece(("shol", "shor"), r"shoulders?(?: ?(?:pads?|plates?|guards?|pieces?))?|pauldrons?|spaulders?|epaulett?es?"),
    "torso": Piece(("chest",), r"cuirass(?:es)?|breast ?plates?|chest ?plates?|torsos?|chests?|hauberks?"),
    "upper arms": Piece(("bicepl", "bicepr"), r"biceps?|upper arms?|rerebraces?|sleeves?"),
    "forearms": Piece(("forel", "forer"), r"fore ?arms?|lower arms?|vambraces?|bracers?|arm ?guards?|cuffs?|gauntlets?"),
    "hands": Piece(("handl", "handr"), r"gauntlets?|gloves?|mittens?|hands?"),
    "belt": Piece(("belt",), r"belts?|girdles?|sash(?:es)?|buckles?|waists?"),
    "hips": Piece(("pelvis",), r"faulds?|tassets?|hips?|pelvis|skirts?|kilts?|loincloths?"),
    "thighs": Piece(("legl", "legr"), r"thighs?|cuiss(?:es)?|upper legs?|trousers|pants|breeches|leggings|legs?"),
    "shins": Piece(("shinl", "shinr"), r"shins?|greaves?|shin ?guards?|lower legs?|knees?|poleyns?|boots?"),
    "feet": Piece(("footl", "footr"), r"feet|foot|sabatons?|shoes?|boots?|sandals?|slippers?"),
}
ROBE = "robe"  # the 19th piece hangs on no bone of its own: a skin over most of the others, which it hides
REST = r"(?<=\w) (?:with|of|like|that|which|in|on|for|from|made|shaped|bearing|showing|and)\b.*|(?<=\w)[,:(].*"  # behind the thing: "boots with spurs", "a ring of protection +1"


def meant(words):
    """What people speak of -> (the place that such a thing goes into or "", (the pieces of the armor that show it)). "Gauntlets" are a thing for the hands, and hands and forearms of the armor;
    "pauldrons" are only a piece of the armor"""
    low = " ".join(re.sub(r"^\W*(?:an? |the |some )?(?:pair|set|suit)s? of ", "", str(words).lower()).split())
    low = re.sub(REST, "", low).strip(" .!?'\"")
    said = lambda things: re.fullmatch(rf"(?:[\w'+-]+ )*?(?:{things})", low)
    place, parts = next((name for name, slot in SLOTS.items() if said(slot.things)), ""), tuple(name for name, piece in PIECES.items() if said(piece.things))
    return place or ("chest" if parts else ""), parts


def kinds(slot, haks=()):
    """{number: {column: cell}} of the things that go into this place, from the baseitems.2da that the module uses: those that a hak adds count, too"""
    table, bit = hakbox.read_table("baseitems", haks)[0], wardrobe.SLOTS[slot][1]
    at = table.column("EquipableSlots")
    return {n: dict(zip(table.columns, row)) for n, row in enumerate(table.rows) if row[at] and int(row[at], 16) & bit}


def form(slot, row):
    """The Form of such a thing in that place"""
    usual = FORMS.get(int(row.get("ModelType") or 0), FORMS[0])
    model, picture = SLOTS[slot].files or ("", "")
    return usual._replace(model=model or usual.model, picture=picture or usual.picture)


def squares(row):
    """(wide, high) of its picture in the inventory"""
    return tuple(int(row.get(f"InvSlot{side}") or 1) for side in ("Width", "Height"))


@functools.lru_cache(4)
def names(haks=()):
    """The names of all files of the game and of these haks, in one text"""
    return "\n".join(sorted({name.lower() for name in {*tilebook.base(), *hakbox.all_names(*haks)}}))


def looks(slot, row, haks=(), picture=False):
    """The names of all models, or of all pictures, that the game and these haks have for such a thing"""
    text = form(slot, row).picture if picture else form(slot, row).model
    for word, means in (("{cls}", re.escape(str(row.get("ItemClass") or "").lower())), ("{body}", r"p[mf][a-z]\d"), ("{sex}", "[mf]"), ("{part}", "[bmt]"), ("{piece}", "[a-z]+"), ("{n}", r"\d{3}")):
        text = text.replace(word, means)
    return sorted({*re.findall(rf"^({text})\.(?:{'tga|dds|plt' if picture else 'mdl'})$", names(haks), re.M)})


def told(slot):
    """What one sees of a thing there, in words: "only its picture in the inventory, and on the body the shins and feet of the armor" """
    one = SLOTS[slot]
    return one.seen + (f", and on the body the {' and '.join(one.pieces)} of the armor" if one.pieces else "")
