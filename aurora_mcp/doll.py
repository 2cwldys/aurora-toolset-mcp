"""A whole creature as one model for the preview page, put together from its file as the game does it: the skeleton, the parts of its body or of what it wears in their
dyes, robe, cloak, helmet or head, wings, tail, and what it holds with its glow."""
import re
from typing import NamedTuple

from PIL import Image

import modelbox
import stage
import wardrobe
from gamepictures import read_picture

SKIN = {"Color_Skin": "skin", "Color_Hair": "hair", "Color_Tattoo1": "tattoo1", "Color_Tattoo2": "tattoo2"}
CLOTH = ("leather1", "leather2", "cloth1", "cloth2", "metal1", "metal2")  # in the order in which a file numbers them
PLACES = ("RFoot", "LFoot", "RShin", "LShin", "LThigh", "RThigh", "Pelvis", "Torso", "Belt", "Neck", "RFArm", "LFArm", "RBicep", "LBicep", "RShoul", "LShoul", "RHand", "LHand", "Robe")  # likewise
CHEST, HEAD, CLOAK, RIGHT, LEFT = (wardrobe.SLOTS[slot][1] for slot in ("chest", "head", "cloak", "right hand", "left hand"))
MIRROR = stage.MIRROR
VISUAL = 83  # the property of an item that glows
BOW, CROSSBOW, SHIELDED, DOUBLE, THROWN = 5, 6, 7, 8, (10, 11)  # WeaponWield in baseitems.2da
ALWAYS = ("pause1", "pause2", "walk", "run", "tlknorm", "tlkforce", "tlkplead", "tlklaugh", "greeting", "bow", "salute", "taunt", "victoryfr", "drink", "read", "lookfar", "sit", "sitcrossps", "kneel",
          "meditate", "worship", "conjure1", "castoutlp", "dodges", "damages", "kdbck", "gustandb", "kdbckdie")


class Doll(NamedTuple):
    model: object  # modeltext.Model, with everything on it
    moves: list  # as stage.exported takes them
    start: str
    look: str  # what the game calls it: Human, Troll
    mirrors: str  # what shines on it mirrors this picture: "default" is the usual one, "" none
    notes: list[str]  # what could not be shown


def number_in(fields, name):
    """Numbers over 255 stand in a field of their own"""
    return int(fields.get(f"x{name}", fields.get(name, 0)) or 0)


def large(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return 1.0


def is_whole(look):
    """One model of its own, as monsters have it, and no body of parts"""
    return str(look.get("MODELTYPE") or "").upper() != "P"


def creature(fields, on, wanted=None):
    """-> Doll. fields: of its blueprint or of a placed one; on: the scenes.Stage; wanted: names of movements, "all", or None for the usual ones"""
    number, notes, pictures = int(fields.get("Appearance_Type", 6)), [], on.pictures
    look = on.row("appearance", number)
    if not look.get("RACE"):
        raise ValueError(f"appearance.2da has no look {number}")
    worn, lost = wardrobe.worn_by(fields, on.item)
    notes += [f"The item {code} was not found" for code in lost]
    if is_whole(look):
        base, names = pictures.model(look["RACE"]), None if wanted in (None, "all") else set(wanted)
    else:
        base = dressed(fields, worn, look, on, notes)
        names = None if wanted == "all" else set(wanted) if wanted else {*ALWAYS, *fighting(worn, on.haks)}
    moves = stage.moves_of(base, pictures, names)
    there = {node.name.lower() for node in base.nodes}
    for slot, joint in ((RIGHT, "rhand"), (LEFT, "lhand")):
        if slot in worn and "S" not in str(look["MODELTYPE"]).upper():
            hold(base, worn[slot], joint, there, on, large(look.get("WEAPONSCALE")), notes)
    cloak = on.row("cloakmodel", number_in(worn[CLOAK], "ModelPart1")) if CLOAK in worn else {}
    for kind, table in (("Wings_New", "wingmodel"), ("Tail_New", "tailmodel")):
        joint, row = kind.split("_")[0].lower(), int(fields.get(kind, 0) or 0)
        name = on.row(table, row).get("MODEL") if row else None
        if not name or joint not in there or cloak.get("HIDEWING" if joint == "wings" else "HIDETAIL") == "1":
            continue
        try:
            other = pictures.model(name)
        except ValueError:
            notes.append(f"There is no model {name}")
            continue
        names = stage.joined(base, other, joint, scale=large(look.get("WING_TAIL_SCALE")))
        moves = together(moves, stage.moves_of(other, pictures, {move[0] for move in moves}), names)
    start = next((name for name in ("cpause1", "pause1", "default") if any(move[0] == name for move in moves)), moves[0][0] if moves else "")
    order = {name: n for n, name in enumerate(ALWAYS)}
    moves.sort(key=lambda move: order.get(move[0], len(order)))
    return Doll(base, moves, start, str(look.get("LABEL") or look["RACE"]).replace("_", " "), str(look.get("ENVMAP") or "").lower(), notes)


def together(moves, more, names):
    """The body's movements with those of its wings, which have the same names. names: what their nodes are called now"""
    there = {name: changes for name, _, _, changes in more}
    return [(name, seconds, events, changes | {names[node].lower(): rows for node, rows in there.get(name, {}).items() if node in names}) for name, seconds, events, changes in moves]


# ---- a body of parts ---------------------------------------------------------------------------------------------
def dressed(fields, worn, look, on, notes):
    sex, race, build = "f" if int(fields.get("Gender", 0)) == 1 else "m", str(look["RACE"]).lower(), int(fields.get("Phenotype", 0))
    pictures, usual = on.pictures, f"p{sex}{race}{on.row('phenotype', build).get('DEFAULTPHENOTYPE') or 0}"
    body = next((name for name in (f"p{sex}{race}{build}", usual) if pictures.find(f"{name}.mdl")), None)
    if not body:
        raise ValueError(f"The game has no body {usual}")
    base, armor = pictures.model(body), worn.get(CHEST) or {}
    skin = {name: int(fields.get(field, 1)) for field, name in SKIN.items()}
    dyes = skin | {name: int(armor.get(f"{name[:-1].title()}{name[-1]}Color", 0)) for name in CLOTH}

    def add(part, joint, dyes, scale=1.0):
        for name in (f"{body}_{part}", f"{usual}_{part}"):
            if pictures.find(f"{name}.mdl"):
                stage.joined(base, pictures.model(name), joint, dyes, scale=scale)
                return
        notes.append(f"There is no model {body}_{part}")

    robe = number_in(armor, "ArmorPart_Robe")
    hides = {column[4:].lower() for column, cell in on.row("parts_robe", robe).items() if column.startswith("HIDE") and cell == "1"} if robe else set()
    cloak = on.row("cloakmodel", number_in(worn[CLOAK], "ModelPart1")) if CLOAK in worn else {}
    hides |= {column[4:].lower() for column, cell in cloak.items() if column in ("HIDESHOL", "HIDESHOR") and cell == "1"}
    for part, (joint, _, field) in modelbox.BODY.items():
        own = number_in(fields, f"BodyPart_{field}") or number_in(fields, f"ArmorPart_{field}") or (0 if field in ("Belt", "LShoul", "RShoul") else 1)
        number = number_in(armor, f"ArmorPart_{field}")
        number = number if number > 1 else own  # what is bare shows the own skin, with its tattoos
        if number and part not in hides:
            add(f"{part}{number:03}", joint, dyes | own_dyes(armor, field))
    if robe:
        add(f"robe{robe:03}", None, dyes | own_dyes(armor, "Robe"))
    if cloak.get("MODEL"):
        paint, item = f"cloak_{int(cloak['TEXTURE']):03}", worn[CLOAK]
        for name in (body, usual):
            if pictures.find(f"{name}_cloak_{int(cloak['MODEL']):03}.mdl"):
                other = pictures.model(f"{name}_cloak_{int(cloak['MODEL']):03}")
                for node in other.nodes:
                    if stage.is_seen(node):
                        node.values["bitmap"] = [paint]
                stage.joined(base, other, None, skin | {name: int(item.get(f"{name[:-1].title()}{name[-1]}Color", 0)) for name in CLOTH})
                break
    if HEAD in worn and number_in(worn[HEAD], "ModelPart1"):
        item = worn[HEAD]
        name = f"helm_{number_in(item, 'ModelPart1'):03}"
        if pictures.find(f"{name}.mdl"):
            stage.joined(base, pictures.model(name), "head_g", skin | {name: int(item.get(f"{name[:-1].title()}{name[-1]}Color", 0)) for name in CLOTH},
                         scale=large(look.get(f"HELMET_SCALE_{sex.upper()}")))
        else:
            notes.append(f"There is no model {name}")
    elif "head" not in hides:
        add(f"head{number_in(fields, 'Appearance_Head') or 1:03}", "head_g", dyes)
    return base


def own_dyes(armor, field):
    """The colors of a single piece, which the Enhanced Edition can keep apart from those of the whole armor"""
    at = PLACES.index(field)
    return {name: int(armor[key]) for n, name in enumerate(CLOTH) if (key := f"APart_{at}_Col_{n}") in armor and int(armor[key]) < 255}


# ---- in the inventory -----------------------------------------------------------------------------------------------
LAID = {"Pelvis": "pelvis", "Torso": "chest", "Belt": "belt", "LShoul": "shol", "RShoul": "shor", "Robe": "robe"}  # the pieces of an armor that have a picture, one over the other


def lying(item, on, sex="m"):
    """A thing as it lies in the inventory, or None if it has no picture: an armor is put together from its pieces, a sword or a pair of boots from three parts, and all of it takes its colors"""
    base = wardrobe.base_items(on.haks).get(int(item.get("BaseItem", -1)), {})
    cls, kind = str(base.get("ItemClass") or "").lower(), int(base.get("ModelType") or 0)
    dyes = {"skin": 3, "hair": 5} | {name: number_in(item, f"{name[:-1].title()}{name[-1]}Color") for name in CLOTH}
    if kind == wardrobe.ARMOR:
        parts = [([f"ip{sex}_{part}{n:03}"], dyes | own_dyes(item, piece)) for piece, part in LAID.items() if (n := number_in(item, f"ArmorPart_{piece}"))]
    elif kind == wardrobe.THREE:
        parts = [([f"i{name}"], dyes) for name in models_of(item, on.haks)]
    else:
        number = number_in(item, "ModelPart1")
        if cls == "cloak":  # it names a row of the table, and that names the picture: 17 and 254 for the first cloak of an own shape
            icon = str(on.row("cloakmodel", number).get("ICON") or "")
            number = int(icon) if icon.isdigit() else number
        parts = [([f"i{cls}_{number:03}", f"i{cls}_m_{number:03}", f"i{cls}"], dyes)]  # only cloaks have an m
    looks = [look for names, colors in parts if (look := drawn(names, colors, on))] or [look for look in [drawn([str(base.get("DefaultIcon") or "").lower()], dyes, on)] if look]
    if not looks:
        return None
    out = Image.new("RGBA", looks[0].size)
    for look in looks:
        out.alpha_composite(look.crop((0, 0, *out.size)))
    return out.crop((0, 0, *(min(side, modelbox.SLOT * int(base.get(f"InvSlot{many}") or 99)) for side, many in zip(out.size, ("Width", "Height")))))  # the rest of the file is empty


def drawn(names, dyes, on):
    """The first of these pictures that there is, in these colors, or None"""
    for name in filter(None, names):
        for ending in ("plt", "tga", "dds"):
            if data := on.pictures.find(f"{name}.{ending}"):
                return modelbox.dyed(*modelbox.painted(name, data), dyes) if ending == "plt" else read_picture(data, f".{ending}").convert("RGBA")
    return None


# ---- what it holds --------------------------------------------------------------------------------------------------
def models_of(item, haks=()):
    """The models of a weapon, a shield or a torch, from its handle up"""
    base = wardrobe.base_items(haks).get(int(item.get("BaseItem", -1)), {})
    cls, kind = str(base.get("ItemClass") or "").lower(), int(base.get("ModelType") or 0)
    if kind == wardrobe.THREE:
        return [f"{cls}_{part[0].lower()}_{number_in(item, f'ModelPart{n}'):03}" for part, n in sorted(wardrobe.PLACE.items(), key=lambda one: one[1])]
    return [f"{cls}_{number_in(item, 'ModelPart1'):03}"] if cls else []


def glow_of(item, on):
    """The model of the light around a weapon, or "" """
    row = next((int(p["Subtype"]) for p in item.get("PropertiesList", []) if int(p["PropertyName"]) == VISUAL), None)
    suffix = on.row("iprp_visualfx", row).get("MODELSUFFIX") if row is not None else None
    return f"{str(wardrobe.base_items(on.haks)[int(item['BaseItem'])]['ItemClass']).lower()}_fx{suffix.lower()}" if suffix else ""


def hold(base, item, joint, there, on, scale, notes):
    kind = wardrobe.base_items(on.haks).get(int(item.get("BaseItem", -1)), {})
    if str(kind.get("WeaponWield")) == str(BOW):  # drawn with the right hand
        joint = "lhand"
    elif str(kind.get("ItemClass") or "").lower().startswith("ash"):
        joint = "lforearm"
    if joint not in there:
        return
    found = [name for name in [*models_of(item, on.haks), glow_of(item, on)] if name and on.pictures.find(f"{name}.mdl")]
    if not found:
        notes.append(f"The game has no model for the {kind.get('label')} in its hand")
    for name in found:
        stage.joined(base, on.pictures.model(name), joint, scale=scale)


def armed(fields, on):
    """The names of all that somebody does in a fight that is only looked at: they wait, strike, are hit, fall and lie there"""
    return ("pause1", "cpause1", "creadyr", "ca1slashl", "ca1slashr", "ca1stab", "cdamagel", "damages", "ckdbckdie", "kdbckdie", "cdead", "deadbck", *fighting(wardrobe.worn_by(fields, on.item)[0], on.haks))


def fighting(worn, haks=()):
    """The movements that go with what it holds"""
    kinds = {slot: wardrobe.base_items(haks).get(int(worn[slot].get("BaseItem", -1)), {}) for slot in (RIGHT, LEFT) if slot in worn}
    wield = {slot: int(kind["WeaponWield"]) if str(kind.get("WeaponWield")).isdigit() else 0 for slot, kind in kinds.items()}
    if wield.get(RIGHT) == BOW:
        return ["bowrdy", "bowshot"]
    if wield.get(RIGHT) == CROSSBOW:
        return ["xbowrdy", "xbowshot"]
    if wield.get(RIGHT) in THROWN:
        return ["1hreadyr", "throwr"]
    if RIGHT not in kinds:
        arms = "nw"
    elif wield[RIGHT] == 4 and re.search("spear|halberd|scythe|trident|staff", str(kinds[RIGHT].get("label")), re.I):
        arms = "pl"
    elif wield[RIGHT] == 4 or str(kinds[RIGHT].get("WeaponSize")) == "4":
        arms = "2h"
    elif wield[RIGHT] == DOUBLE or LEFT in kinds and wield[LEFT] != SHIELDED and str(kinds[LEFT].get("ItemClass")).lower()[:1] == "w":
        arms = "2w"
    else:
        arms = "1h"
    return [f"{arms}{what}" for what in ("readyr", "slashl", "slashr", "stab", "closeh", "parryl")]
