"""What children wear, and the body in it: a smock, or a shirt with long trousers, closed up to the neck. Only the body of a halfling is as small as a child, but all its pieces have the chest, the shoulders and the arms of
grown people. In the game a robe hides all of them, so these clothes are a robe from the collar to the ankles, with a flat chest, narrow shoulders, thin arms and a straight waist. One more cut is one more entry in CUTS"""
import io
import math
import re
from typing import NamedTuple

import colors
import gfftree
import glb
import hairforms
import hakbox
import limbs
import modelbox
import modelpack
import wardrobe
from creatures import called
from terrain import found_file

FROM = "nw_cloth022"  # clothes of the game: how heavy, how dear and how thick such clothes are
BODIES = ("pma0", "pfa0")
HIDDEN = ("SHIN", "LEG", "FORE", "BICEP", "SHO", "HAND")  # both sides of these, and what follows. Feet and head are those of the body
MIDDLE = ("HIDEPELVIS", "HIDECHEST", "HIDEBELT", "HIDENECK")


class Cut(NamedTuple):
    title: str
    words: str
    down: float  # where it ends: 0 at the hips, 1 at the ankles
    wide: float  # how much wider it is there
    dyes: dict[str, str]  # {layer of the item: which of "main", "legs", "trim" it has}


DYES = {"Cloth 1": "main", "Cloth 2": "legs", "Leather 1": "trim", "Leather 2": "boots", "Metal 1": "trim", "Metal 2": "trim"}
CUTS = {
    "smock": Cut("Child's Smock", r"smocks?|dress(?:es)?|gowns?|robes?|frocks?|skirts?|habits?|cassocks?|vestments?|togas?|kimonos?", 0.5, 0.046, DYES),
    "shirt": Cut("Child's Shirt and Trousers", r"shirts?(?: and (?:long )?trousers)?|clothes|tunics?|outfits?", 0.1, 0.02, DYES)}


# ---- the shape ------------------------------------------------------------------------------------------------------
class Skin:
    """Tubes that follow the bones of a body, and one picture for all of them"""
    def __init__(self, sheet):
        self.sheet, self.spots, self.laid, self.links, self.faces = sheet, [], [], [], []

    def tube(self, field, rings, many):
        """rings: from above, each (the middle, how far to the side, how far to the front, how far down on the picture, {bone: its share})"""
        first = len(self.spots)
        for (x, y, z), wide, deep, down, links in rings:
            for n in range(many + 1):
                a = 2 * math.pi * n / many
                self.spots.append((x - math.sin(a) * wide, y - math.cos(a) * deep, z))  # from behind, over the left side
                self.laid.append(self.sheet.at(field, n / many, 1 - down))
                self.links.append(links)
        for k in range(len(rings) - 1):
            for n in range(many):
                a, b = first + k * (many + 1) + n, first + (k + 1) * (many + 1) + n
                self.faces += [f for f in ((a, a + 1, b), (a + 1, b + 1, b)) if len({self.spots[i] for i in f}) == 3]

    def part(self):
        made = glb.Part(self.sheet.material(), self.spots, hairforms.normals(self.spots, self.faces), self.laid, self.faces)
        made.links = self.links
        return made


def blend(a, b, much):
    """{bone: its share} between two bones"""
    much = min(1.0, max(0.0, much))
    return {bone: share for bone, share in ((a, 1 - much), (b, much)) if share > 0.01}


def between(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def built(body, name):
    """The clothes of CUTS[name] around one body, in the directions of the game: the front is +y"""
    cut, at = CUTS[name], modelbox.joints(body)
    made, arm, neck, waist, hip = Skin(sheet_of(name)), at["rbicep_g"], at["neck_g"], at["torso_g"][2], at["rthigh_g"]
    tall = neck[2] - at["rfoot_g"][2]  # all that follows is in shares of it: 0.97 m on him, 0.89 m on her
    chest, line = 0.086 * tall, lambda z: between((0, hip[1] + 0.004 * tall, hip[2]), (0, neck[1] + 0.008 * tall, neck[2]), (z - hip[2]) / (neck[2] - hip[2]))
    ankle = at["rfoot_g"][2] + 0.002 * tall
    # the neck, thinner than that of the body and in the color of the skin
    top = lambda up, wide, deep, down: ((0, neck[1] + 0.004 * tall, neck[2] + up * tall), wide * tall, deep * tall, down, {"torso_g": 1.0})
    made.tube("skin", [top(0.085, 0.036, 0.036, 0.0), top(0.03, 0.036, 0.037, 0.5), top(-0.01, 0.04, 0.04, 1.0)], 10)
    # from the collar down
    hem = hip[2] + (ankle - hip[2]) * cut.down
    rings = [(neck[2] + 0.006 * tall, 0.041, 0.042, 0.0), (neck[2] + 0.012 * tall, 0.047, 0.047, 0.015), (neck[2] - 0.01 * tall, 0.052, 0.05, 0.06), (arm[2] + 0.014 * tall, 0.082, 0.052, 0.13),
             (arm[2] - 0.022 * tall, 0.093, 0.06, 0.19), (arm[2] - 0.075 * tall, 0.0, 0.0, 0.28), (waist + 0.06 * tall, 0.0, 0.0, 0.4), (waist, 0.0, 0.0, 0.52), (hip[2] + 0.03 * tall, 0.0, 0.0, 0.62)]
    body_rings = []
    for z, wide, deep, down in rings:
        x, y, _ = line(z)
        low = max(0.0, (waist + 0.02 * tall - z) / (0.1 * tall))
        body_rings.append(((x, y + (0.004 * tall if not wide else 0), z), wide * tall or chest * (1 + 0.05 * low), deep * tall or chest * (0.75 + 0.05 * low), down, blend("torso_g", "pelvis_g", low + 0.3 * (z <= waist))))
    begin, rest = hip[2] + 0.03 * tall, 4 if cut.down > 0.3 else 2
    for k in range(1, rest + 1):
        z = begin + (hem - begin) * k / rest
        x, y, _ = line(z)
        t = (hip[2] - z) / (hip[2] - ankle)
        body_rings.append(((x, max(y, hip[1] - 0.01 * tall), z), chest * 1.06 + cut.wide * tall * k / rest, chest * 0.82 + cut.wide * tall * k / rest * 0.9, 0.62 + 0.38 * k / rest, t))
    x, y, z = body_rings[-1][0]
    body_rings.append(((x, y, z + 0.012 * tall), body_rings[-1][1] - 0.012 * tall, body_rings[-1][2] - 0.012 * tall, 0.99, body_rings[-1][4]))  # what one sees of the inside
    made.tube("body", [(spot, wide, deep, down, links if isinstance(links, dict) else {"pelvis_g": 1.0}) for spot, wide, deep, down, links in body_rings], 16)
    (x, y, z), wide, deep, *_ = body_rings[-1]
    made.tube("leg", [((x, y, z + up * tall), wide * much, deep * much, 0.937, {"pelvis_g": 1.0}) for up, much in ((0.0, 1.0), (0.02, 0.6), (0.026, 0.02))], 16)  # it is closed from below, or one looks into it when they sit
    for n, (spot, links) in enumerate(zip(made.spots, made.links)):  # below the hips each side follows its leg, and the middle both
        if spot[2] < begin - 1e-6 and links == {"pelvis_g": 1.0}:
            made.links[n] = swings(spot, hip[2], ankle, at, chest)
    for side, s in (("r", 1), ("l", -1)):
        shoulder, elbow, hand = at[f"{side}bicep_g"], at[f"{side}forearm_g"], at[f"{side}hand_g"]
        a, b = (0.038 * s * tall + 0.46 * shoulder[0], line(shoulder[2])[1] - 0.002 * tall, shoulder[2] - 0.008 * tall), between(elbow, (0, elbow[1], elbow[2]), 0.05)
        upper, lower = f"{side}bicep_g", f"{side}forearm_g"
        up = lambda t, wide, down, links: (between(a, b, t), wide * tall, wide * tall * 1.08, down, links)
        low = lambda t, wide, down: (between(b, hand, t), wide * tall, wide * tall, down, blend(upper, lower, 0.5 + 3 * t))
        made.tube("arm", [((a[0] - s * 0.012 * tall, a[1], a[2] + 0.026 * tall), 0.006 * tall, 0.006 * tall, 0.0, {"torso_g": 0.6, upper: 0.4}), ((a[0] - s * 0.003 * tall, a[1], a[2] + 0.018 * tall), 0.024 * tall, 0.028 * tall, 0.05, blend("torso_g", upper, 0.55)),
                          up(0.05, 0.034, 0.14, blend("torso_g", upper, 0.75)), up(0.3, 0.034, 0.28, {upper: 1.0}), up(0.7, 0.031, 0.45, {upper: 1.0}), up(0.93, 0.03, 0.55, blend(upper, lower, 0.35)),
                          low(0.12, 0.029, 0.65), low(0.5, 0.027, 0.78), low(0.86, 0.026, 0.9), low(0.88, 0.03, 0.91), low(1.02, 0.03, 1.0), low(1.0, 0.018, 1.0)], 8)
        way = glb.unit(tuple(q - p for p, q in zip(b, hand)))
        palm = lambda far, wide, deep, down, on=0.0: (tuple(p + v * far * tall + w * on * tall for p, v, w in zip(hand, way, (0, 1, 0))), wide * tall, deep * tall, down, {lower: 1.0})  # small ones, for those of the body are large
        made.tube("skin", [palm(-0.01, 0.017, 0.018, 0.4), palm(0.012, 0.016, 0.022, 0.45), palm(0.035, 0.016, 0.026, 0.5), palm(0.06, 0.014, 0.024, 0.7), palm(0.08, 0.01, 0.018, 0.9), palm(0.084, 0.004, 0.008, 1.0)], 8)
        made.tube("skin", [palm(0.012, 0.008, 0.008, 0.5, 0.017), palm(0.032, 0.008, 0.009, 0.6, 0.029), palm(0.05, 0.007, 0.008, 0.8, 0.034), palm(0.056, 0.003, 0.003, 1.0, 0.034)], 6)
        thigh, knee, foot = at[f"{side}thigh_g"], at[f"{side}shin_g"], at[f"{side}foot_g"]
        a, c = (s * 0.044 * tall, thigh[1] + 0.004 * tall, thigh[2] + 0.035 * tall), (foot[0], foot[1] + 0.008 * tall, ankle)
        b = between(knee, (s * 0.044 * tall, knee[1], knee[2]), 0.6)
        upper, lower = f"{side}thigh_g", f"{side}shin_g"
        up = lambda t, wide, down, links: (between(a, b, t), wide * tall, wide * tall * 1.12, down, links)
        low = lambda t, wide, down: (between(b, c, t), wide * tall, wide * tall * 1.1, down, blend(upper, lower, 0.5 + 3 * t))
        first = [up(0.75, 0.034, 0.4, {upper: 1.0})] if cut.down > 0.3 else [up(0.0, 0.038, 0.0, blend("pelvis_g", upper, 0.3)), up(0.2, 0.042, 0.12, blend("pelvis_g", upper, 0.7)), up(0.5, 0.043, 0.3, {upper: 1.0})]  # below a smock nobody sees the rest, and it would come through at each step
        made.tube("leg", [*first, up(0.9, 0.039, 0.48, blend(upper, lower, 0.3)),
                          low(0.12, 0.038, 0.56), low(0.55, 0.037, 0.78), low(1.0, 0.038, 1.0), low(0.99, 0.022, 1.0)], 10)
    return made.part()


def swings(spot, hip, ankle, at, chest):
    """{bone: its share} of a place on the cloth below the hips"""
    down = min(1.0, max(0.0, (hip - spot[2]) / (hip - ankle)))
    free, right = min(1.0, 0.25 + 2.2 * down), min(1.0, max(0.0, 0.5 + spot[0] / (1.6 * chest)))
    knee = (hip - at["rshin_g"][2]) / (hip - ankle)
    shin = 0.5 * min(1.0, max(0.0, (down - knee + 0.04) / 0.12))
    out = {"pelvis_g": 1 - free}
    for side, much in (("r", right), ("l", 1 - right)):
        out |= {f"{side}thigh_g": free * much * (1 - shin), f"{side}shin_g": free * much * shin}
    out = {bone: much for bone, much in out.items() if much >= 0.03}
    return {bone: much / sum(out.values()) for bone, much in out.items()}


# ---- the picture ----------------------------------------------------------------------------------------------------
def sheet_of(name):
    """What the cloth looks like. Its v is 0 at the end and 1 at the top"""
    sheet, cut = limbs.Sheet(256, 256), CUTS[name]
    fine, soft = limbs.grain(5, 60, 120), limbs.grain(8, 9, 7)
    ends = 0.62 if cut.down > 0.3 else 1.0

    def cloth(u, v, folds, much):
        return 128 + 9 * fine(u, v) + 12 * soft(u, v) + much * math.sin(2 * math.pi * (folds * u + 0.4 * soft(u, v)))

    def body(u, v):
        down, front = 1 - v, abs(u - 0.5)
        light = cloth(u, v, 11, 5 + 20 * max(0.0, down - 0.55) if ends < 1 else 6) + 14 * (front < 0.2) * (1 - front / 0.2) * (0.13 < down < 0.5)
        if down < 0.07:  # the collar
            return light + (18 if down > 0.012 else -34) - 40 * (0.06 < down), "cloth2"
        if front < 0.012 and down < 0.3:  # where it is buttoned up
            return light - 38, "cloth1"
        if any(math.hypot((u - 0.5) * 2.2, down - at) < 0.013 for at in (0.11, 0.17, 0.23, 0.29)):
            return 168, "leather1"
        if 0.505 < down < 0.545:  # a cord around the waist
            return 118 + 34 * math.sin(2 * math.pi * (40 * u + 30 * down)) * 0.6 + 20 * (0.515 < down < 0.532), "leather1"
        if 0.545 <= down < 0.565:
            light -= 26  # its shadow
        if down > 0.955:
            return light + 10 - 34 * (down < 0.963), "cloth2"
        return light, "cloth1"

    def arm(u, v):
        down = 1 - v
        light = cloth(u, v, 4, 5) - 14 * math.exp(-((down - 0.57) / 0.05) ** 2) + 8 * math.sin(60 * down + 5 * u) * (0.48 < down < 0.68)
        return (light + 12 - 36 * (down < 0.92), "cloth2") if down > 0.905 else (light, "cloth1")

    def leg(u, v):
        down = 1 - v
        light = cloth(u, v, 5, 6) - 12 * math.exp(-((down - 0.52) / 0.05) ** 2) - 26 * (abs(u - 0.25) < 0.012)
        return light - 30 * (0.93 < down < 0.945), "cloth2"
    sheet.field("body", 128, body)
    sheet.field("arm", 48, arm)
    sheet.field("leg", 56, leg)
    sheet.field("skin", 24, lambda u, v: (132 + 14 * v - 40 * (v < 0.2) * (1 - v / 0.2), "skin"))
    return sheet


# ---- in the user's hak ------------------------------------------------------------------------------------------------
NOTE = re.compile(rb"# child's (\w+) 1\r?\n")


def numbers_of(find):
    """-> ({cut: the number of its robe}, whether they are there). find: gives the bytes of a file or None. Where they aren't yet, the numbers that they get"""
    there, free = {}, []
    for n in range(180, 100, -1):
        some = [data for body in (*BODIES, "pmh0", "pfh0") if (data := find(f"{body}_robe{n:03}.mdl"))]
        hit = NOTE.match(modelpack.beginning(some[0])) if some else None
        if hit and hit[1].decode() in CUTS:
            there.setdefault(hit[1].decode(), n)
        elif not some:
            free.append(n)
        if len(there) == len(CUTS):
            return there, True
    if len(free) < len(CUTS):
        raise ValueError("No number is free for the clothes of a child")
    return dict(zip(CUTS, free)) | there, False


def ready(shelf):
    """Puts the robes into shelf.files, a growths.Shelf, if the hak has none yet"""
    numbers, there = numbers_of(shelf.get)
    if there:
        return
    table = shelf.table("parts_robe")
    for name, number in numbers.items():
        sheet, seen = sheet_of(name), None
        for body in BODIES:
            worn, picture = built(body, name), f"{body[:2]}h0_robe{number:03}"  # each body takes the picture of the human one
            shelf.files[f"{body}_robe{number:03}.mdl"] = limbs.noted(f"child's {name} 1", modelbox.draped(f"{body}_robe{number:03}", body, worn, picture))
            shelf.files |= sheet.files(picture)
            seen = seen or worn.moved(modelbox.FACING, modelbox.FACING)
        shelf.files |= modelbox.armor_icons([("robe", seen, sheet.numbers)], {"cloth1": 20, "cloth2": 3, "leather1": 8}, number)[0]
        while number >= len(table.rows):
            hakbox.change_table(table, [{"row": "new", "set": {"COSTMODIFIER": 0}}])
        hidden = {*MIDDLE, *(f"HIDE{part}{side}" for part in HIDDEN for side in "RL")}
        hakbox.change_table(table, [{"row": number, "set": {"COSTMODIFIER": 0, "ACBONUS": "0.01", **{column: int(column in hidden) for column in table.columns if column.startswith("HIDE")}}}])
    shelf.files["parts_robe.2da"] = table.data()


# ---- as an item --------------------------------------------------------------------------------------------------------
class Wish(NamedTuple):
    cut: str
    tones: dict[str, str]  # {"main", "legs", "trim": a color}, as far as it was said
    title: str
    said: bool = True
    slot: str = "chest"
    unused: tuple = ()


def understood(phrase):
    """"blue child's smock", "child's green shirt and brown trousers with red trim" -> Wish, or None"""
    low = " ".join(str(phrase or "").lower().split())
    if not re.search(r"\bchild'?s\b", low) or not (name := next((name for name, cut in CUTS.items() if re.search(rf"\b(?:{cut.words})\b", low)), None)):
        return None
    tones = {}
    for piece in re.split(r"\b(?:with|and)\b", low):
        kind = "legs" if re.search(r"\b(?:trousers|leggings|pants|breeches)\b", piece) else "trim" if re.search(r"\b(?:trims?|buttons|collar|belt|cord)\b", piece) else "main"
        words = re.sub(rf"\b(?:child'?s|an?|long|trousers|leggings|pants|breeches|trims?|buttons|collar|belt|cord|{CUTS[name].words})\b", " ", piece).split()
        if words and wardrobe.is_color(" ".join(words)):
            tones[kind] = " ".join(words)
    return Wish(name, tones, " ".join(filter(None, (tones.get("main", "").title(), CUTS[name].title))))


def tone(wish, what):
    if what in wish.tones:
        return wish.tones[what]
    dark = re.search(r"brown|tan|beige", wish.tones.get("main", "brown"))
    return {"main": "brown", "legs": "dark brown" if not dark else "beige" if wish.cut == "smock" else "dark gray", "trim": "tan", "boots": "dark brown"}[what]


def finder(haks, files=None):
    def find(name):
        try:
            return (files or {}).get(name) or found_file(name, haks)[0]
        except ValueError:
            return None
    return find


def dyes(wish, haks=()):
    return {f"{layer.replace(' ', '')}Color": colors.number(layer, tone(wish, what), haks) for layer, what in CUTS[wish.cut].dyes.items()}


def item(wish, code, haks=(), dyed=None):
    """The file of the item, a .uti. dyed: {field: number} of its colors instead of those of the wish"""
    from nwn import gff
    fields, kind = gff.read(io.BytesIO(found_file(f"{FROM}.uti", haks)[0]))
    looks = {f"ArmorPart_{field}": number for field, number in {"Robe": numbers_of(finder(haks))[0][wish.cut], "LHand": 1, "RHand": 1, "LFoot": 63, "RFoot": 63}.items()} | (dyed or dyes(wish, haks))
    fields |= {field: gff.Byte(number) for field, number in looks.items()}
    fields |= {f"x{field}": gff.Word(number) for field, number in looks.items() if f"x{field}" in fields}
    fields |= {"TemplateResRef": gff.ResRef(code), "Tag": gff.CExoString(code.upper()), "Identified": gff.Byte(1), "Description": gff.CExoLocString(0xFFFFFFFF, {}), "DescIdentified": gff.CExoLocString(0xFFFFFFFF, {}),
               "LocalizedName": gff.CExoLocString(0xFFFFFFFF, {modelbox.GenderedLanguage(modelbox.Language.ENGLISH, modelbox.Gender.MALE): wish.title})}
    out = io.BytesIO()
    gfftree.write(out, fields, kind)
    return out.getvalue()


def is_like(fields, wish, haks=()):
    """Whether an item looks like that already"""
    return cut_of(fields, haks) == wish.cut and not fields.get("PropertiesList") and all(int(fields.get(field, -1)) == number for field, number in dyes(wish, haks).items())


def cut_of(fields, haks=(), files=None):
    """Which of CUTS an item is, or None"""
    data = finder(haks, files)(f"{BODIES[0]}_robe{int(fields.get('ArmorPart_Robe', 0)):03}.mdl")
    hit = NOTE.match(modelpack.beginning(data)) if data else None
    return hit and hit[1].decode()


CUT = wardrobe.Cut(understood, lambda name, wish, fields: None, is_like, item, "a child's clothes, closed up to the neck")


# ---- nobody small in the clothes of grown people -----------------------------------------------------------------------
CHEST = wardrobe.SLOTS["chest"][1]
OURS = re.compile(r"kid_([a-z]+)(\d{3})(\d{3})")


def is_child(fields):
    """Whether somebody has the body of a halfling and is none, such as an elf girl"""
    return int(fields.get("Race", -1)) in (0, 1, 2, 4, 5, 6) and int(fields.get("Appearance_Type", -1)) == 3


def is_needed(values, before, wears):
    """Whether somebody who is about to be made or changed gets clothes from here. values: as edit_blueprint takes them, wears: what they put on, in words"""
    before = before or {}
    small = values["Appearance"] == "Halfling" if values.get("Appearance") else int(before.get("Appearance_Type", -1)) == 3
    return small and (any(understood(one) for one in wears) or (values["Race"] != "Halfling" if values.get("Race") else is_child({**before, "Appearance_Type": 3})))


def fitted(fields, files, haks=()):
    """Whatever a child has on that isn't from here: their fields get clothes from here in its colors -> the name of what it was, "" if it was nothing, None if all is well. A library may have made them from words
    that nobody else heard, and without any the body of a grown one is naked"""
    from nwn import gff
    if not is_child(fields):
        return None
    worn = list(fields.get("Equip_ItemList", ()))
    now = next((n for n, one in enumerate(worn) if one.struct_id == CHEST), None)
    code, old = "" if now is None else str(worn[now].get("EquippedRes") or "").lower(), {}
    if code:
        try:
            old = wardrobe.blueprint(code, files, haks)
        except ValueError:
            old = {}
        if OURS.fullmatch(code) or cut_of(old, haks, files):
            return None
    main, legs = (int(old.get(f"Cloth{n}Color", usual)) for n, usual in ((1, colors.number("Cloth 1", "brown", haks)), (2, colors.number("Cloth 2", "dark brown", haks))))
    name = "smock" if int(fields.get("Gender", 0)) else "shirt"
    new = gff.Struct(CHEST, EquippedRes=gff.ResRef(f"kid_{name}{main:03}{legs:03}"))
    fields["Equip_ItemList"] = gff.List([*worn[:now], new, *worn[now + 1:]] if now is not None else [*worn, new])
    return called({"FirstName": old.get("LocalizedName")}) or code if old else ""


def needed(fields, haks=()):
    """{file: bytes} of the item that fitted() put on somebody"""
    for one in fields.get("Equip_ItemList", ()) if is_child(fields) else ():
        if hit := OURS.fullmatch(code := str(one.get("EquippedRes") or "").lower()):
            wish = Wish(hit[1], {}, CUTS[hit[1]].title)
            return {f"{code}.uti": item(wish, code, haks, dyes(wish, haks) | {"Cloth1Color": int(hit[2]), "Cloth2Color": int(hit[3])})}
    return {}
