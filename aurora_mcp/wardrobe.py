"""What people wear and hold, in words: "black full plate with gold trim", "left hand: Torch", "armor: dark red", "no helmet".
This module only understands and looks things up. Jobs does the steps in the toolset."""
import functools
import io
import re
from typing import Callable, NamedTuple

from PIL import Image

import colors
import gear
import gfftree
import hakbox
import modelbox
from module_check import load_gff
from palette import text_of
from shelf import Hook
from terrain import found_file

# as verify_creature calls it: (its picture in the toolset's inventory window, its number in the saved file)
SLOTS = {"right hand": ("imPrimary", 16), "left hand": ("imSecondary", 32), "head": ("imHelmet", 1), "chest": ("imArmor", 2), "boots": ("imBoots", 4), "arms": ("imGauntlets", 8),
         "cloak": ("imCloak", 64), "left ring": ("imRing2", 128), "right ring": ("imRing1", 256), "neck": ("imAmulet", 512), "belt": ("imBelt", 1024), "arrows": ("imArrows", 2048),
         "bullets": ("imBullets", 4096), "bolts": ("imBolts", 8192), "creature weapon left": ("imCWeapon1", 16384), "creature weapon right": ("imCWeapon2", 32768),
         "creature bite": ("imCWeapon3", 65536), "creature hide": ("imCArmor", 131072)}
ALSO = {"head": "helmet helm hat mask crown circlet hood", "chest": "armor armour body torso clothes clothing robe robes suit outfit dress tunic", "boots": "feet foot shoes",
        "arms": "gloves gauntlets bracers hands gauntlet", "right hand": "weapon main_hand mainhand primary primary_weapon right hand", "left hand": "shield off_hand offhand off-hand secondary left",
        "cloak": "cape back mantle", "left ring": "ring ring_1 first_ring", "right ring": "ring_2 second_ring", "neck": "amulet necklace", "belt": "waist girdle", "arrows": "quiver arrow",
        "bullets": "bullet", "bolts": "bolt", "creature weapon left": "claw claw_1 left_claw", "creature weapon right": "claw_2 right_claw", "creature bite": "bite fangs special_attack",
        "creature hide": "hide creature_skin"}
NAMES = {word.replace("_", " "): slot for slot, words in ALSO.items() for word in [slot, *words.split()]}
NATURAL = tuple(slot for slot in SLOTS if slot.startswith("creature"))
CLOTHES = ("chest", "head", "cloak")  # only seen on a body that is made of parts
OFF = ("", "none", "nothing", "no", "empty", "off", "remove", "null", "take off", "bare")
# plain words for what the palette calls by another name
COMMON = {"plate": "Full Plate", "plate armor": "Full Plate", "plate mail": "Full Plate", "platemail": "Full Plate", "fullplate": "Full Plate", "full plate armor": "Full Plate",
          "full plate mail": "Full Plate", "heavy armor": "Full Plate", "halfplate": "Half Plate", "chain mail": "Chainmail", "chain": "Chainmail", "medium armor": "Chainmail",
          "chainmail armor": "Chainmail", "chain shirt": "Chain Shirt", "scalemail": "Scale Mail", "scale armor": "Scale Mail", "splintmail": "Splint Mail", "leather": "Leather Armor",
          "leathers": "Leather Armor", "light armor": "Leather Armor", "studded leather": "Studded Leather Armor", "padded": "Padded Armor", "robe": "Conjurer's Robe", "robes": "Conjurer's Robe",
          "mage robe": "Conjurer's Robe", "wizard robe": "Conjurer's Robe", "priest robe": "Cleric's Robe", "clothes": "Commoner's Outfit", "clothing": "Commoner's Outfit",
          "outfit": "Commoner's Outfit", "tunic": "Commoner's Tunic", "helmet": "Pot Helmet", "helm": "Pot Helmet", "closed helmet": "Pot Helmet", "sword": "Longsword", "long sword": "Longsword",
          "great sword": "Greatsword", "two-handed sword": "Greatsword", "two handed sword": "Greatsword", "shortsword": "Short Sword", "axe": "Battleaxe", "battle axe": "Battleaxe",
          "great axe": "Greataxe", "two-handed axe": "Greataxe", "two handed axe": "Greataxe", "hand axe": "Handaxe", "double axe": "Double Axe", "hammer": "Warhammer", "war hammer": "Warhammer", "morning star": "Morningstar",
          "flail": "Light Flail", "bow": "Longbow", "long bow": "Longbow", "short bow": "Shortbow", "crossbow": "Heavy Crossbow", "staff": "Quarterstaff", "cane": "Quarterstaff", "walking stick": "Quarterstaff", "crook": "Quarterstaff", "shepherd's crook": "Quarterstaff", "stick": "Quarterstaff", "knife": "Dagger", "arrows": "Arrow",
          "bolts": "Bolt", "bullets": "Bullet", "shield": "Large Shield", "buckler": "Small Shield", "kite shield": "Large Shield", "spears": "Spear"}
COMMON |= {word: name for name, words in {  # clothes that the palette has under no such name: the nearest in shape
    "Conjurer's Robe": "dress dresses gown gowns frock toga kimono", "Priest's Robe": "vestment vestments habit cassock", "Soldier's Tunic": "uniform uniforms livery",
    "Commoner's Tunic": "shirt vest blouse jerkin doublet coat jacket waistcoat apron smock", "Noble Outfit": "finery regalia"}.items() for word in words.split()}
CUT = re.compile(r"\s*[,;()]\s*|\s+(?:with|and|in|dyed|colou?red|painted|but|whose)\s+")
ARTICLES = r"^(?:(?:an?|the|some|one|his|her|their|its|of|all|made)\s+)+"
# which colors of an armor a word means: the main ones or the second of each pair
PARTS = ((r"trims?|trimming|edges?|edging|details?|accents?|ornaments?|highlights?|borders?|inlays?|embroidery|decorations?|patterns?", "trim"),
         (r"cloth|cape|tabard|lining|sash|skirt|fabric|tunic|shirt|undershirt|padding|sleeves?|robe", "Cloth"), (r"leathers?|straps?|belts?|boots|gloves?", "Leather"),
         (r"metals?|plates?|chains?|mail|buckles?|studs?|armou?r", "Metal"))
HAFT = {"Top": r"blades?|heads?|tops?|tips?|edges?|limbs?", "Middle": r"hafts?|shafts?|guards?|crossguards?|middle", "Bottom": r"grips?|handles?|pommels?|hilts?|ends?|bottoms?"}
PLACE = {"Top": 3, "Middle": 2, "Bottom": 1}  # ModelPart3 of the saved item is its top
METALS = r"\b(silver|silvery|steel|iron|gold|golden|gilded|bronze|copper|brass|mithral|mithril|adamantine|rusty|rusted|polished|gunmetal)\b"
NEAR = 0.122  # how far a ready-made color may be from the one that is wanted
LAYERED, THREE, ARMOR = 1, 2, 3  # ModelType of baseitems.2da: six dyes; three parts with a color each; armor, six dyes


FINE = Hook("wardrobe.FINE")  # what libraries take fine words for: (a compiled pattern, what stands there instead). "royal robes" may be purple ones with gold trim
TELLS = Hook("wardrobe.TELLS")  # of libraries that know more of a thing that somebody wears than its name and its magic: tells(place, its fields, haks) -> words, or ""
CUTS = Hook("wardrobe.CUTS")  # of libraries that make clothes which the palette has none of: see Cut


class Cut(NamedTuple):
    """Clothes that aren't in the palette and are made anew from a sentence, such as a cloak without magic. What it understands is a wish of its own, with slot, title, said: whether its
    shape was named or only a color, and unused: the words it had no use for"""
    understood: Callable  # understood(phrase) -> its wish, or None if that is about something else
    changed: Callable     # changed(name, wish, the fields of what is worn there) -> that wish with all that the old one keeps, or None if the old one is none of this kind
    same: Callable        # same(fields, wish, haks) -> whether an item of the module looks like that
    item: Callable        # item(wish, code, haks) -> the file of the item
    about: str            # what is told of a new one, behind its name
    after: str = ""       # and at the end
    fitted: Callable | None = None  # fitted(its wish, the fields of whoever wears it) -> its wish for them: the trousers of a man are other pieces than those of a woman


def cut_for(phrase):
    """(the Cut, its wish) for clothes that a library makes, or None"""
    return next(((cut, wish) for cut in CUTS if (wish := cut.understood(phrase))), None)


class Wear(NamedTuple):
    slot: str | None  # None: the item itself tells
    row: dict | None  # of the palette. None with dyes: what is worn now gets them; without: the slot becomes empty
    dyes: dict[str, str]
    title: str  # of the dyed copy. Without a row {} stands for the name of what is worn
    lost: tuple = ()  # what was said and can't be: the clothes of the game have no gems


# "with two blue gems" says nothing about the color of the armor. "In emerald" and "sapphire trim" do
GEMMED = re.compile(r"\s*(?:,|\b(?:and|with))\s+((?:(?:an? )?(?:[\w-]+ ){0,4}?(?:gem(?:stone)?s?|jewels?|rubies|emeralds|sapphires|amethysts|diamonds|topazes|pearls)\b"
                    r"|an? (?:[\w-]+ ){0,3}?(?:ruby|emerald|sapphire|amethyst|diamond|topaz|pearl)(?=\s*(?:$|[,;.]|(?:and|in|on|into|around)\b)))(?: (?:in|on|into|around) (?:its|the|his|her|their) \w+)?(?! trim))")


def fine(text):
    """The sentence with plain colors in place of words that a library knows a look for"""
    for pattern, colors in FINE:
        text = pattern.sub(colors, text)
    return text


def slot_of(words):
    words = " ".join(re.sub(ARTICLES, "", str(words).strip().lower().replace("_", " ")).split())
    return NAMES.get(words)


def found(words, rows):
    """The palette's row for a blueprint name or a name in the palette, the module's own first, and what a henchman of the game looks for last. One of the module with exactly this
    name comes before what the word means elsewhere: a "Robe" of its own is no Conjurer's Robe"""
    if own := next((r for r in rows if r["tab"] == "Custom" and r["path"][-1].lower() == words), None):
        return own
    words = COMMON.get(words, words).lower()
    hits = [r for r in rows if r["resref"].lower() == words] or [r for r in rows if r["path"][-1].lower() == words]
    return min(hits, key=lambda r: (r["tab"] != "Custom", r["resref"].lower().startswith("nw_hen_")), default=None)


def spaced(text, rows):
    """"crimson_robe" is read as two words, unless an item has exactly this file name"""
    return " ".join(word if "_" not in word or found(word.strip(",.;:()"), rows) else word.replace("_", " ") for word in text.split())


def understood(phrase, rows):
    """-> Wear. rows: the items of the palette. ValueError says what was not understood"""
    text, slot = fine(" ".join(str(phrase if phrase is not None else "").split())), None
    if (named := re.match(r"([A-Za-z][\w -]{1,24}?)\s*[:=]\s*(.*)$", text)) and slot_of(named[1]):
        slot, text = slot_of(named[1]), named[2]
    lost = tuple(GEMMED.findall(text.lower()))
    text = GEMMED.sub("", text.lower()) if lost else text
    low = re.sub(ARTICLES, "", text.lower())
    off = re.match(r"(?:no|without|take off|remove)\s+(.+)$", low)
    if low in OFF and slot or off and slot_of(off[1]):
        return Wear(slot or slot_of(off[1]), None, {}, "")
    if row := found(low, rows) or found(low := spaced(low, rows), rows):
        return Wear(slot, row, {}, row["path"][-1], lost)
    first, *others = [p for p in CUT.split(low) if p] or [""]
    words, row, left = first.split(), None, []
    runs = [(size, start) for size in range(len(words), 0, -1) for start in range(len(words) - size, -1, -1)]
    for size, start in runs:  # the longest run of words that is an item, if the others are its color: "dark red leather armor"
        rest = words[:start] + words[start + size:]
        if (row := found(" ".join(words[start:start + size]), rows)) and (not rest or is_color(part_in(" ".join(rest), row)[1])):
            left = rest
            break
    else:
        row = None
        for size, start in runs:  # "black armor": what is worn there now
            if meant := slot_of(" ".join(words[start:start + size])):
                slot, left = slot or meant, words[:start] + words[start + size:]
                break
        else:
            left = words
    if not row and (not slot or not (left or others)):
        near = [r for r in rows if any(len(w) > 3 and w in r["path"][-1].lower() for w in words)]
        raise ValueError(f"{phrase!r}: which item is that? " + (f"Similar: {', '.join(sorted({r['path'][-1] for r in near})[:16])}. " if near else "")
                         + "Give its name in the palette (find_blueprints), with a color before it if you like: 'black full plate with gold trim'. 'armor: dark red' dyes what is worn.")
    dyes = {}
    for n, piece in enumerate([" ".join(left), *others]):
        piece = re.sub(ARTICLES, "", piece.strip())
        if not piece:
            continue
        part, color = part_in(piece, row)
        if not is_color(color):
            raise ValueError(f"{phrase!r}: {piece!r} is no color I know, and no item. Colors go before the item or after 'with': 'dark red leather armor with black trim'. "
                             "Names of items: find_blueprints. Effects: edit_blueprint.")
        if part == "trim":
            dyes |= {"Metal 2": color, **({} if re.search(METALS, color) and not robe(row) else {"Cloth 2": color, "Leather 2": color})}
        elif part:
            dyes[part] = color
        else:
            dyes |= {"Metal" if re.search(METALS, color) and not robe(row) else "Color": color}
    if not row:  # "dark red {} with black trim", "{} with gold trim"
        color, whole = " ".join(left), not part_in(" ".join(left), None)[0]
        extras = " and ".join(piece for piece in [*([] if whole else [color]), *others] if piece)
        low = (f"{color} {{}}" if whole and color else "{}") + (f" with {extras}" if extras else "")
    return Wear(slot, row, dyes, titled(low), lost)


def titled(words):
    return " ".join(w if w in ("with", "and", "of", "in", "the", "a", "an") else w[:1].upper() + w[1:] for w in words.split())


def plain_name(name, rows):
    """"Full Plate" of "Black Full Plate with Gold Trim", if that is one of our dyed copies, and "Doom Armor" of "Red Doom Armor", a name of its own"""
    try:
        wish = understood(name, [r for r in rows if r["tab"] != "Custom"])
        if wish.row:
            return wish.row["path"][-1] if wish.dyes else name
    except ValueError:
        pass
    before, _, extras = name.partition(" with ")
    words = (before if is_color(part_in(extras.split(" and ")[0].lower(), None)[1]) else name).split()
    front = next((n for n in range(len(words) - 1, 0, -1) if is_color(words[n - 1].lower()) and is_color(" ".join(words[:n]).lower())), 0)
    return " ".join(words[front:])


def renamed(now, title, rows):
    """The name of a dyed copy: "Dark Red Full Plate with Black Trim" and "{} with Blue Trim" become "Dark Red Full Plate with Blue Trim" """
    plain = plain_name(now, rows)
    if not title.startswith("{}"):
        return title.replace("{}", plain)
    new = title.partition(" with ")[2].split(" and ")
    kept, _, extras = now.partition(" with ") if plain != now else (now, "", "")
    parts = [part_in(piece.lower(), None)[0] for piece in new]
    return f"{kept} with {' and '.join([*(e for e in extras.split(' and ') if e and part_in(e.lower(), None)[0] not in parts), *new])}"


def is_color(words):
    try:
        return bool(words) and colors.number("Cloth 1", words) >= 0
    except ValueError:
        try:
            return colors.number("Metal 1", words) >= 0
        except ValueError:
            return False


def robe(row):
    return bool(row) and any(word in " ".join(row["path"]).lower() for word in ("clothing", "cloak"))


def part_in(piece, row):
    """("trim", "gold") of "gold trim", ("Cloth 2", "red") of "red cloth 2", ("", "dark red") of "dark red" """
    for name, words in HAFT.items() if row and row["path"][0] == "Weapons" else ():
        if hit := re.search(rf"\b(?:{words})\b", piece):
            return name, " ".join((piece[:hit.start()] + piece[hit.end():]).split())
    for words, name in PARTS:
        if hit := re.search(rf"\b(?:{words})\b ?([12])?", piece):
            color = " ".join((piece[:hit.start()] + piece[hit.end():]).split())
            if color:  # "leather" alone is a color
                return f"{name} {hit[1]}" if hit[1] and name != "trim" else name, color
    return "", piece


def unmistakable(title):
    """What a thing of our own is called in its file name. "Robe" alone means the game's robe wherever somebody is dressed, so nobody could ever wear ours: it is "My Robe" there"""
    return f"My {title}" if title.strip().lower() in {*COMMON, *NAMES, *map(str.lower, COMMON.values())} else title


def code_of(title, taken, most=16):
    """A blueprint's file name for a title: black_full_plate"""
    words = [re.sub(r"[^a-z0-9]", "", w) for w in title.lower().split()]
    words = [w for w in words if w and w not in ("with", "and", "of", "the", "in", "a", "an", "dyed")] or ["thing"]
    while len(words) > 1 and len("_".join(words)) > most:
        words.pop()
    code = "_".join(words)[:most]
    if code[0].isdigit():
        code = f"i{code}"[:most]
    for n in range(2, 100):
        if code not in taken:
            break
        code = f"{code.rstrip('0123456789')[:most - len(str(n))]}{n}"
    return code


# ---- what an item is ---------------------------------------------------------------------------
@functools.cache
def base_names(haks=()):
    """{name or label of a kind of weapon or shield: its number}"""
    table, out = hakbox.read_table("baseitems", haks)[0], {}
    for n, row in enumerate(table.rows):
        cell = lambda name: row[table.column(name)]
        if str(cell("ItemClass") or "").lower().startswith(("w", "ash")):
            for name in (cell("label"), text_of(int(cell("Name"))) if str(cell("Name")).isdigit() else ""):
                if name and name != "DELETED":
                    out.setdefault(str(name).lower(), n)
    return out


def plain(words, rows):
    """The palette's row for the plainest item of a kind of weapon: "tower shield". bare: without the magic it may have"""
    try:
        number = base_names().get({"wand": "magic wand", "scepter": "magic rod", "sceptre": "magic rod"}.get(words, words)) if len(words) > 2 else None
    except ValueError:  # no table of items: then it is none that could be found
        return None
    file = modelbox.plain_items().get(number) if number is not None else None
    return next(({**r, "bare": True} for r in rows if r["resref"].lower() == file), {"path": [titled(words)], "resref": file, "tab": "Standard", "bare": True} if file else None)


@functools.cache
def base_items(haks=()):
    table = hakbox.read_table("baseitems", haks)[0]
    names = ["label", "ItemClass", "ModelType", "EquipableSlots", "WeaponWield", "WeaponSize"]
    names += [name for name in ("InvSlotWidth", "InvSlotHeight", "DefaultIcon") if name.lower() in map(str.lower, table.columns)]  # for its picture alone
    at = [table.column(name) for name in names]
    return {n: dict(zip(names, (r[i] for i in at))) for n, r in enumerate(table.rows)}


def blueprint(resref, files, haks=()):
    """The fields of an item's blueprint, of the module or the game"""
    return load_gff(files.get(f"{resref.lower()}.uti") or found_file(f"{resref.lower()}.uti", haks)[0])[0]


def worn_by(fields, item):
    """What somebody wears and holds -> ({number of the place: the fields of the thing}, [codes that were not found]). item(code) -> the fields of a blueprint, or None"""
    worn, lost = {}, []
    for entry in fields.get("Equip_ItemList", []):
        code = str(entry.get("EquippedRes") or entry.get("TemplateResRef") or "").lower()
        if found := entry if "BaseItem" in entry else item(code):
            worn[entry.struct_id] = found if found is entry else {**found, **{name: value for name, value in entry.items() if name != "EquippedRes"}}  # one of a crowd has it in a color of their own
        elif code:
            lost.append(code)
    return worn, lost


def magic_of(item, haks=()):
    """What its properties do, in the words of the game: ["Armor Bonus: +1", "Damage Bonus: Sonic 2d6 Damage"]"""
    def cell(table, row, column):
        try:
            rows = hakbox.read_table(table.lower(), haks)[0]
            return rows.rows[int(row)][rows.column(column)] or ""
        except (ValueError, IndexError):  # a small game has no such table
            return ""
    said = lambda table, row, column="Name": " ".join(text_of(int(number)).split()) if table and (number := cell(table, row, column)).isdigit() else ""
    out = []
    for one in item.get("PropertiesList", []):
        row, extra = int(one["PropertyName"]), int(one.get("Param1", 255))
        out.append(" ".join(filter(None, (said("itempropdef", row, "GameStrRef") or said("itempropdef", row), said(cell("itempropdef", row, "SubTypeResRef"), one["Subtype"]),
                                          said(cell("iprp_costtable", one["CostTable"], "Name"), one["CostValue"]) if cell("itempropdef", row, "CostTableResRef") else "",
                                          said(cell("iprp_paramtable", extra, "TableResRef"), one["Param1Value"]) if extra != 255 else ""))))
    return [one for one in out if one]


def kind_of(item, haks=()):
    """-> (its label such as battleaxe, ModelType, [slots it goes into])"""
    base = base_items(haks).get(int(item.get("BaseItem", -1)), {})
    mask = int(str(base.get("EquipableSlots") or "0"), 16)
    return base.get("label") or "thing", int(base.get("ModelType") or 0), [slot for slot, (_, bit) in SLOTS.items() if mask & bit]


DEEPER = ("red", "green", "blue", "purple", "orange", "yellow", "brown", "gray", "grey", "pink")


def spread(dyes, item, haks=()):
    """One color for a whole armor: the second of each pair gets a darker shade, or it looks like plastic, and cloth and leather keep the color of their studs and buckles"""
    whole = next((name for name in dyes if colors.layers_of(name) == list(colors.WORN)), None)
    if not whole or str(dyes[whole]).strip().isdigit():
        return dyes
    others = {name: wish for name, wish in dyes.items() if name != whole}
    said, wish = {layer for name in others for layer in colors.layers_of(name)}, " ".join(str(dyes[whole]).lower().split())
    chest = hakbox.read_table("parts_chest", haks)[0].rows if "ArmorPart_Torso" in item else []
    armor = float(chest[int(item["ArmorPart_Torso"])][1] or 0) if chest and int(item["ArmorPart_Torso"]) < len(chest) else 9
    out = {}
    for layer in colors.WORN:
        if layer in said or layer.startswith("Metal") and armor < 4 and not re.search(METALS, wish):  # from 4 on it is chain or plate
            continue
        out[layer] = f"dark {wish}" if layer.endswith("2") and wish in DEEPER and f"dark {wish}" in colors.WORDS.get(layer, colors.CLOTH) else wish
    return {**out, **others}


def both_hands(item, size, haks=()):
    """Does it take both hands of a creature of this size (2 small, 3 medium)? Bows, polearms and double weapons do, and whatever is larger than the creature"""
    base = base_items(haks).get(int(item.get("BaseItem", -1)), {})
    number = lambda name: int(base[name]) if str(base.get(name)).isdigit() else 0
    return number("WeaponWield") in (4, 5, 6, 8) or number("WeaponWield") in (0, 1) and number("WeaponSize") > size


def body(creature, values, haks=()):
    """-> (name of its look, is it made of parts, its size: 2 small, 3 medium) of a creature, or of the look that it is about to get"""
    table = hakbox.read_table("appearance", haks)[0]
    size, label, text, kind = (table.column(name) for name in ("SIZECATEGORY", "LABEL", "STRING_REF", "MODELTYPE"))
    called = lambda r: text_of(int(r[text])) if str(r[text]).isdigit() else ""
    look = next((str(v).strip().lower() for k, v in values.items() if k.strip().lower() == "appearance"), None)
    row = next((r for r in table.rows if look and look in (str(r[label]).lower(), called(r).lower())), None)
    row = row or next(iter(table.rows[int(creature.get("Appearance_Type", 6)):]), table.rows[0])
    return called(row) or str(row[label]), str(row[kind]).upper() == "P", int(row[size]) if str(row[size]).isdigit() else 3


# ---- the ready-made colors of weapons ---------------------------------------------------------------
def look_of(picture):
    """The color of an icon: that of its lighter dots, for all have dark edges"""
    dots = sorted((p[:3] for p in picture.convert("RGBA").resize((32, 48)).get_flattened_data() if p[3] > 128 and sum(p[:3]) > 40), key=sum)
    dots = dots[len(dots) // 3:]
    return tuple(sum(p[i] for p in dots) // len(dots) for i in range(3)) if dots else None


@functools.cache
def variants(item_class, part, shape, haks=()):
    """{color number: (red, green, blue)} in which the game has this shape of a weapon's top, middle or bottom: as one sees it in the hand, for some
    icons show another metal than the model has"""
    out = {}
    for number in range(1, 10):
        name = f"{item_class}_{part[0]}_{shape:02}{number}".lower()
        if color := gear.color_of(name, haks):
            out[number] = color
            continue
        try:
            data = found_file(f"i{name}.tga", haks)[0]
        except ValueError:
            continue
        if color := look_of(Image.open(io.BytesIO(data))):
            out[number] = color
    return out


def copied(resref, code, title, changes, files=None, haks=(), instead=None):
    """The file of an item, a .uti, as a copy of another with some fields changed. instead: {(property, subtype): (property, subtype, value)} for its magic"""
    from nwn import gff
    from nwn.types import Gender, GenderedLanguage, Language
    fields, kind = load_gff((files or {}).get(f"{resref}.uti") or found_file(f"{resref}.uti", haks)[0])
    for name, value in changes.items():
        fields[name] = gff.Byte(value)
        if f"x{name}" in fields:  # the same once more, for numbers over 255
            fields[f"x{name}"] = gff.Word(value)
    for entry in fields.get("PropertiesList", []) if instead else ():
        if new := instead.get((int(entry["PropertyName"]), int(entry["Subtype"]))):
            entry |= {"PropertyName": gff.Word(new[0]), "Subtype": gff.Word(new[1]), "CostValue": gff.Word(new[2])}
    fields |= {"TemplateResRef": gff.ResRef(code), "Tag": gff.CExoString(code.upper()), "LocalizedName": gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.ENGLISH, Gender.MALE): title})}
    out = io.BytesIO()
    gfftree.write(out, fields, kind)
    return out.getvalue()


def weapon_fields(item, dyes, haks=()):
    """{"cbWeaponTopColor": 2} for {"Color": "gold"} or {"Top": "gold"}. ValueError if the game has no such color for this weapon"""
    base = base_items(haks)[int(item["BaseItem"])]
    out = {}
    for part, number in PLACE.items():
        if not (wish := dyes.get(part) or dyes.get("Color") or dyes.get("Metal")):
            continue
        shape = int(item.get(f"ModelPart{number}", 11)) // 10
        there = variants(base["ItemClass"], part.lower(), shape, haks)
        if str(wish).strip().isdigit():
            out[f"cbWeapon{part}Color"] = int(wish)
            continue
        if not there:
            continue
        plain = " ".join(re.sub(colors.FILLERS, " ", str(wish).lower()).split())
        known = colors.METAL.get(plain)
        want = colors.meant(plain) or colors.lab(colors.seen("Metal 1", haks)[known])
        gray = want[1] ** 2 + want[2] ** 2 < 0.06 ** 2
        away = lambda color: sum(f * (a - b) ** 2 for f, a, b in zip((0.25, 2, 2) if gray else (0.4, 1, 1), colors.lab(color), want)) ** 0.5  # silver may be darker, but never gold
        best = min(there, key=lambda n: away(there[n]))
        near = NEAR if gray else NEAR * 0.7  # brown is no red
        if away(there[best]) > near and (dyes.get(part) or part == "Top"):
            others = [(s, n) for s in range(1, 26) if s != shape for n, c in variants(base["ItemClass"], part.lower(), s, haks).items() if away(c) <= near]
            raise ValueError(f"The game has no {base['label']} of this shape with a {wish} {part.lower()}: it comes in " + ", ".join(f"{colors.called(c)} ({n})" for n, c in there.items())
                             + ". Nothing was changed. " + ("Another shape has it, for edit_blueprint: " + ", ".join(f'{{"cbWeapon{part}": {s}, "cbWeapon{part}Color": {n}}}' for s, n in others[:4])
                                                            if others else f"No other shape has it either. make_thing makes one of its own: 'a {wish} {base['label']}'."))
        out[f"cbWeapon{part}Color"] = best
    return out
