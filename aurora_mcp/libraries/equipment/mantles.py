"""Cloaks of an own cut from a sentence: understands the words, makes the item with the models for all bodies, and changes it later. The forms and their words stand in capes.py; a cloak that
is only dyed, "a red cloak with gold trim", is one of the game's and none of this"""
import copy
import re
from typing import NamedTuple

from nwn import gff

import armorforms as forms
import armory
import capes
import colortext
import footprint
import forge
import glb
import modelbox
from module_check import load_gff
from shelf import Thing

NOUN = r"(?:cloaks?|capes?|mantles?|capelets?|pelisses?)"
MARK = "make_cloak: "  # in the comment of an item made here: MARK, the sentence | what was changed later | ...
LIKE = "nw_maarcl055"  # a cloak of the game, for the kinds of its fields
USUAL = {"Cloth 1": "dark red", "Cloth 2": "black", "Leather 1": "dark brown", "Leather 2": "gray", "Metal 1": "steel", "Metal 2": "gold"}
PARTS = (  # words of a part and the field of its color; the first that fits counts
    (r"fur\w*|pelts?|\w+ ?skin", "Leather 2"), (r"feather\w*|plumage|raven", "Leather 1"), (r"lining|lined|inside", "Cloth 2"), (r"clasps?|brooch(?:es)?|buckles?", "Metal 1"), (r"chains?|runes?|runic", "Metal 2"),
    (r"collar(?:ed)?", "Cloth 2"), (r"border\w*|trim\w*|edg\w+|hem\w*|embroider\w+|scrolls?", "Cloth 2"), (r"hood(?:ed)?|cowl(?:ed)?", "Cloth 1"))
FILL = r"\b(?:an?|the|with|and|of|in|on|its|his|her|their|has|having|made|make|me|for|some|very|own|custom|big|large|huge|small|back|over|one|left|right|shoulders?|at|that|which|is|are|down|from|laid|behind|new|colou?r(?:ed)?|emblem|crest|sign|symbol|mantle|to|it|no|made)\b"


class Order(NamedTuple):
    cape: capes.Cape
    dyes: dict  # {layer: color} that were said
    unused: tuple = ()

    def colors(self):
        out, main = dict(USUAL), self.dyes.get("Cloth 1", "")
        if self.cape.model:  # it keeps the colors from Blender that no word changes. "A black cloak" means what most of it is made of
            first = forge.dyelayers.spoken(forge.main_layers(self.cape.model)[0])
            return out | forge.colors_in(self.cape.model) | {first if layer == "Cloth 1" else layer: color for layer, color in self.dyes.items()}
        if main:
            dark = main in ("black", "ebony", "obsidian", "dark gray", "charcoal")
            out |= {"Cloth 2": "dark gray" if dark else "black"} | ({"Metal 2": "silver"} if dark or main in armory.TINTS else {})
        if "border" in self.cape.extras and "Cloth 2" not in self.dyes:
            out["Cloth 2"] = "gold" if out["Metal 2"] == "gold" else "silver"
        return out | self.dyes


def words_in(table, low):
    """{name: the words} of what of a table is said"""
    return {name: hit[0] for name, words in table.items() if (hit := re.search(rf"(?<![\w-])(?:{words})(?![\w-])", low))}


def understood(sentence, before=None):
    """-> Order. before: the Order that this changes"""
    low, model = forge.without(" ".join(str(sentence).lower().replace("grey", "gray").split()))
    low = re.sub(r"\s+lined (?:in|with) (?:the |an? )?((?:[\w-]+ )*?[\w-]+)(?=$|[,;.]| and | with | on )", r", \1 lining", low)
    was, dyes, unused = before.cape if before else capes.Cape(), dict(before.dyes) if before else {}, []
    gone = [hit[1] for hit in re.finditer(armory.GONE, low)]
    low = re.sub(armory.GONE, " ", low) if before else low
    cuts, edges = words_in({k: c.words for k, c in capes.CUTS.items()}, low), words_in({k: words for k, (words, _) in capes.EDGES.items()}, low)
    extras = words_in(capes.EXTRAS, low)
    if "fur" in extras and "collar" in extras and re.search(r"\bfur\w*[ -]?(?:\w+ )?collar", low):
        extras.pop("collar")
    if "feathers" in extras and "collar" in extras and not re.search(r"high|stand|tall|stiff", extras["collar"]):
        extras.pop("collar")
    order_ = ("half", "split", "short", "knee", "wide", "long")
    cut = next((c for c in order_ if c in cuts), was.cut)
    long = capes.CUTS[next(c for c in ("short", "knee", "long") if c in cuts)].long if cut in ("half", "split") and {"short", "knee", "long"} & {*cuts} else was.long if cut == was.cut else 0.0
    sign, found = was.sign, armory.sign_in(low)
    if found and found[0] == "feather" or found and "feathers" in extras and found[1] in extras["feathers"]:
        found = None
    for layer, number, color in ((hit[1].title().replace("Armor", "Metal").replace("Armour", "Metal"), hit[2], armory.color_in(low[hit.end():])) for hit in re.finditer(armory.LAYER, low)):
        if color:
            dyes[f"{layer} {number}"] = color
    rest = re.sub(armory.LAYER + r"(?: (?:in|is|to|as))? ?[\w ]*", " ", low)
    for n, piece in enumerate(re.split(r"\s*[,;.]\s*|\s+(?:with|and|has|having)\s+", rest)):
        color = armory.color_in(piece)
        mine = armory.sign_in(piece) if found else None
        if mine and mine[0] == found[0]:
            metal = not color or any(color.endswith(m) for m in armory.METALS)
            dye = "metal2" if metal else "leather1" if "feathers" not in extras else "leather2"
            sign = found[0], dye
            if color:
                dyes[f"{dye[:-1].title()} {dye[-1]}"] = color
        elif color:
            part = next((field for words, field in PARTS if re.search(rf"(?<![\w-])(?:{words})(?![\w-])", piece) and (n or not re.search(rf"\b{NOUN}\b", piece) or field == "Cloth 1")), "")
            if part == "Cloth 2" and any(color.endswith(m) for m in armory.METALS) and re.search(r"trim|border|edg|hem|embroid|scroll", piece):
                dyes["Metal 2"] = color
            only = not re.sub(rf"{FILL}|\b(?:instead|now|please)\b|\s", "", piece.replace(color, ""))
            if part or re.search(rf"\b{NOUN}\b", piece) or only and (before or "Cloth 1" not in dyes):
                dyes[part or "Cloth 1"] = color
                if not n and not part and "feathers" in extras and extras["feathers"] in piece:  # "a black mantle of raven feathers"
                    dyes["Leather 1"] = color
            else:
                unused.append(piece.strip())
                continue
        left = piece
        for words in (color, mine and mine[1], *cuts.values(), *edges.values(), *(hit[0] for name, words in capes.EXTRAS.items() for hit in re.finditer(rf"(?<![\w-])(?:{words})(?![\w-])", piece)), *(w for w, _ in PARTS)):
            if words:
                left = re.sub(rf"(?<![\w-])(?:{words if words in [w for w, _ in PARTS] else re.escape(words)})(?![\w-])", " ", left)
        left = " ".join(re.sub(rf"{FILL}|\b{NOUN}\b|\b(?:cloth|wool(?:len)?|silk(?:en)?|velvet|linen|metal|leather|now|instead|please|also|cut|shape|look|glowing)\b|(?<![\w])-|-(?![\w])", " ", left).split())
        if len(left) > 2:
            unused.append(left)
    keep = {e for e in was.extras if not any(re.search(rf"\b(?:{capes.EXTRAS[e]})\b", one) for one in gone)}
    if sign and gone and any(re.search(rf"\b(?:{armory.CHEST[sign[0]]}|emblem|crest|sign)\b", one) for one in gone) and not found:
        sign = None
    edge = next((e for e in edges if e != "straight"), "straight" if edges else was.edge if not any(re.search(rf"\b(?:{capes.EDGES[was.edge][0]})\b", one) for one in gone) else "straight")
    cape = capes.Cape(cut, edge, frozenset(keep | {*extras} - {"clasp"}), sign, bool(re.search(r"\bright (?:shoulder|side|arm)", low)) or was.right and "left" not in low, long, was.seed, model or was.model * (not cuts and not edges))
    return Order(cape, dyes, tuple(dict.fromkeys(unused)))


def is_about(sentence):
    """Whether it asks for a cloak that the game has no cut for"""
    if forge.is_about(sentence, ("cloak",)):
        return True
    low = " ".join(sentence.lower().split())
    first = re.split(r",| with | and | that | which | of ", low)[0]
    if not (noun := re.search(rf"\b{NOUN}\b", first)) or re.search(r"\b(?:in|wearing|wears)\b", first[:noun.start()]) or re.search(r"\b(?:stand|rack|statue|painting|potion|bag)\b", low):
        return False
    cape = understood(low).cape
    usual = capes.Cape()
    return bool(re.search(armory.OWN, low) or cape.cut in ("half", "split") or cape.edge in ("ragged", "pointed", "tail") or cape.sign or cape.extras & {"fur", "feathers"} or cape.cut == "short" and cape != usual)


def worn_in(text):
    """(the words, only the cloak) of an own cloak in a sentence about somebody: "a knight in plate, with a ragged black cloak with a silver skull on the back and a sword" """
    for hit in re.finditer(rf"^(?=(?:an?|the|his|her|their|my) (?:(?!in |with |and |wearing )[\w'-]+ ){{0,5}}{NOUN}(?:$|,| (?:with|from|in|of|and)\b))|\s*,?\s*\b(?:in|wearing|wears|with|and|has)\s+(?=(?:an? |the |his |her |their )?(?:(?!in |with |and |wearing )[\w'-]+ ){{0,5}}{NOUN}\b)|,\s*(?=(?:an? |the )?(?:(?!in |with |and )[\w'-]+ ){{0,5}}{NOUN}\b)", text, re.I):
        pieces, out, end = re.split(armory.ENDS, text[hit.end():], flags=re.I), "", hit.end()
        for n in range(0, len(pieces), 2):
            more = out + (pieces[n - 1] if n else "") + pieces[n]
            if len(understood(more).unused) > len(understood(out).unused if out else ()) + (n == 0) or n and (re.search(rf"\b{NOUN}\b", pieces[n], re.I) or armory.is_theirs(more[:len(more) - len(pieces[n])].lower(), pieces[n].lower())):
                break
            out, end = more, hit.end() + len(more)
        if out and is_about(out):
            return text[hit.start():end], out.strip()
    return None


# ---- making -------------------------------------------------------------------------------------------------------------------
def told(order):
    cape = order.cape
    if cape.model:
        return f"a cloak of your own shape that moves with the body{forge.told_of(cape.model)}. Under it the game hides wings, but not a tail"
    more = [{"fur": "a fur collar", "feathers": "a mantle of feathers", "collar": "a high collar", "hood": "the hood laid back", "border": "a border", "runes": "runes along the hem"}[e] for e in sorted(cape.extras)]
    text = f"a cloak that moves with the body, cut {cape.cut}, {cape.edge} hem" + "".join(f", {one}" for one in more) + (f", a {cape.sign[0]} on the back" if cape.sign else "")
    return text + ". Under it the game hides wings, but not a tail"


def sides_hidden(cape):
    """Which shoulders of the armor go under the cloth"""
    if cape.model:
        return forge.shoulders_under(cape.model)
    half = capes.CUTS[cape.cut].sides != (-1.0, 1.0)
    return {"HIDESHOL": int(not half or not cape.right), "HIDESHOR": int(not half or cape.right)}


def numbers_of(order):
    return armory.chart(order.colors())


def cloak(order, code, title, tools, taken=()):
    """-> ({file: bytes} for the hak, the fields of its look, a picture)"""
    table = tools.table("cloakmodel")
    at, names = table.column("LABEL"), {*modelbox.taken(tools.hak, tools.haks), *taken}
    row = next((n for n, cells in enumerate(table.rows) if (cells[at] or "").lower() == code), None)
    number = int(table.rows[row][table.column("MODEL")]) if row is not None else next((n for n in range(254, 20, -1) if not {f"pmh0_cloak_{n:03}.mdl", f"cloak_{n:03}.plt", f"icloak_m_{n:03}.plt"} & names), None)
    if not number:
        raise ValueError("All numbers for cloaks are taken")
    row = modelbox.put_row(table, "LABEL", code, {"LABEL": code, "MODEL": number, "TEXTURE": number, "ICON": number, "HIDEWING": 1, "HIDETAIL": 0, **sides_hidden(order.cape), "ENVMAP": "default"})
    if row > 255:
        raise ValueError("The table of cloaks is full: an item can only name 255 of them")
    files, sheet, dyes = {"cloakmodel.2da": table.data()}, f"cloak_{number:03}", numbers_of(order)
    for body in modelbox.BODIES:
        whole = capes.built(body, order.cape)
        files[f"{body}_cloak_{number:03}.mdl"] = capes.as_model(body, number, whole, sheet)
        if body == "pmh0":
            seen = whole.moved(modelbox.FACING, modelbox.FACING)
    files = modelbox.with_own_bodies(files, tools.table)
    files[f"{sheet}.plt"] = modelbox.plt(seen.material.picture.convert("L"), seen.material.numbers)
    files[f"icloak_m_{number:03}.plt"] = modelbox.color_icon(seen, seen.material.numbers, (64, 96), (180, 6))
    shown = [*modelbox.figure(), modelbox.in_colors(seen, seen.material.numbers, dyes)]
    icon = glb.draw(shown[-1:], (64, 96), glb.angle(180, 6))
    fields = {"ModelPart1": gff.Byte(row), **modelbox.color_fields(dyes)}
    return files, fields, lambda: armory.shown(shown, icon)


def those_of(own, opened):
    """[Known] of the cloaks made here"""
    out = []
    for file, data in (own or {}).items():
        if file.endswith(".uti") and MARK.encode() in data:
            fields = opened(data)
            out.append(armory.Known(file[:-4], colortext.title(fields["LocalizedName"], file[:-4]), "cloak", "", tuple(footprint.wish_in(fields.get("Comment", ""), MARK).split(" | ")), fields))
    return out


def order_of(said):
    order = understood(said[0])
    for more in said[1:]:
        order = understood(more, order)
    return order


def title_of(sentence):
    """What a cloak is called that gets no name"""
    words = re.sub(r"^(?:an?|the|some) ", "", sentence, flags=re.I)
    return (forge.named(words, "cloak") if forge.without(words)[1] else re.split(r",| with | and ", words, flags=re.I)[0]).title()


def has_name(one):
    """Whether the title of an armory.Known says more than its words, or it came from Blender: then "the Cloak of the Raven" is this one, and no other with feathers"""
    return bool(forge.without(one.said[0])[1]) or one.title.lower() != title_of(one.said[0]).lower()


def claims(name, sentence, own):
    known = those_of(own, lambda data: load_gff(data)[0])
    return bool(name and armory.called(name, known) or is_about(sentence))


def made(rows, tools):
    """shelf.Maker.made"""
    files, blueprints, things, known = {}, {}, [], those_of(tools.own, tools.opened)
    for n, (name, sentence) in enumerate(rows):
        name, clean = " ".join(name.split()), forge.kept_in(" ".join(sentence.split()).replace(" | ", ", "), "cloak")
        old = next(iter(armory.called(name, known)), None) or next((one for one in known if one.said == (clean,)), None)
        history = (clean,) if not old or old.said == (clean,) or is_about(clean) else (*old.said, clean)
        order = order_of(history)
        title = old.title if old else name or title_of(clean)
        code = old.code if old else tools.code(armory.short(title), {*blueprints, *files})
        fields = copy.deepcopy(old.fields) if old else tools.opened(modelbox.original_blueprint(f"{LIKE}.uti"))
        look = None
        if old and order_of(old.said).cape == order.cape and old.said != (clean,):
            now, then = modelbox.color_fields(numbers_of(order)), modelbox.color_fields(numbers_of(order_of(old.said)))
            fields.update(new := {k: v for k, v in now.items() if v != then[k]})  # what the user chose in the toolset's own color window stays
            what = f"only its colors, as you said: {clean!r}" if new else "nothing"
        else:
            more, looks, look = cloak(order, code, title, tools, {*files, *getattr(tools, "also", ())})
            files |= more
            if old:
                then = modelbox.color_fields(numbers_of(order_of(old.said)))
                looks = {k: v if k not in then or v != then[k] else fields.get(k, v) for k, v in looks.items()}
            fields.update(looks)
            what = forge.said_before(told(order), history)
        if not old:
            said = lambda text: gff.CExoLocString(0xFFFFFFFF, {modelbox.GenderedLanguage(modelbox.Language.ENGLISH, modelbox.Gender.MALE): text} if text else {})
            fields.update({"PropertiesList": gff.List([]), "Cost": gff.Dword(0), "AddCost": gff.Dword(0), "Identified": gff.Byte(1), "Description": said(""), "DescIdentified": said(""), "TemplateResRef": gff.ResRef(code),
                       "Tag": gff.CExoString(code.upper()), "LocalizedName": said(title)})
        if "xModelPart1" in fields:
            fields["xModelPart1"] = gff.Word(int(fields["ModelPart1"]))
        fields["Comment"] = gff.CExoString(footprint.with_wish(fields.get("Comment", "") if old else "", " | ".join(history), MARK))
        blueprints[f"{code}.uti"] = tools.packed(fields, b"UTI ")
        unused = f" Not used: {', '.join(map(repr, order.unused))}." if order.unused else ""
        things.append(Thing(n, code, title, not old, f"{'Changed' if old else 'Made'} {title!r}, blueprint {code}: {what}.{unused}", look() if look and getattr(tools, "pictures", True) else None, hint=armory.again(title)))
    return files, blueprints, things
