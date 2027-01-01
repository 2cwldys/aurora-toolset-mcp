"""A crowd from one sentence: twelve villagers are men and women, young and old, each with a voice and clothes of their own, as far as the sentence leaves that open. people.another asks here for
each copy that stands in an area, the blueprint is the first of them. What people of the plain kind wear stands in the tables: one more outfit is one more entry"""
import re

from nwn import gff

import colors
import wardrobe
from creatures import called, text
from module_check import load_gff
from terrain import found_file

PLAIN, FINE, POOR, ROYAL = "plain clothes", "fine clothes", "poor clothes", "royal clothes"  # in people.JOBS: one of these outfits, somebody else gets another one
# of a man in words that a library makes clothes from, see wardrobe.CUTS, and of a woman the colors of her skirt, her bodice and its trim
OUTFITS = {PLAIN: ("brown vest over a cream shirt and dark brown trousers", "dark green shirt and brown trousers", "dark gray coat over a white shirt and dark brown trousers", "burgundy vest over a beige shirt and dark brown trousers",
                   "gray shirt and dark gray trousers", "dark blue vest over a white shirt and gray trousers", "brown coat over a cream shirt and gray trousers", "olive vest over a tan shirt and dark gray trousers",
                   "beige shirt and brown trousers"),
           FINE: ("burgundy doublet with gold sleeves and black trousers", "dark blue doublet with silver sleeves and gray trousers", "dark green doublet with gold sleeves and dark brown trousers",
                  "purple doublet with gold sleeves and dark blue trousers", "black doublet with silver sleeves and dark red trousers"),
           POOR: ("rags", "gray rags", "brown rags", "olive rags", "dark brown rags"),  # these are for a woman, too, and so are those of a queen
           ROYAL: ("burgundy regalia with dark red lining", "dark red regalia with white lining", "purple regalia with dark purple lining", "dark blue regalia with blue lining")}
DRESSES = {PLAIN: (("brown", "beige", ""), ("dark green", "tan", ""), ("burgundy", "dark brown", ""), ("dark blue", "white", ""), ("beige", "brown", ""), ("gray", "dark blue", ""), ("dark brown", "dark green", ""), ("olive", "brown", ""),
                   ("tan", "burgundy", "")),
           FINE: (("purple", "purple", "gold"), ("burgundy", "black", "gold"), ("dark blue", "dark blue", "silver"), ("dark green", "black", "gold"), ("black", "dark red", "silver"))}
CLOSED = "nw_cloth007", 3  # the long robe of the game that is closed up to the neck, and the number of its shape
DRESS, CHEST = "nw_cloth012", 2  # the dress of the game, and where somebody wears it
# who comes in what they have. All others wear what their work asks for, so of them each wears the same
FREE = (r"people|persons?|folks?|towns(?:folk|people)|villagers?|citizens?|commoners?|locals?|inhabitants?|residents?|settlers?|refugees?|peasants?|farmers?|shepherds?|fisherfolk|pilgrims?|patrons?|customers?|travell?ers?|visitors?|"
        r"passers?[- ]?by|onlookers?|strangers?|workers?|labou?rers?|mourners?|(?:\w+ )?guests?|courtiers?|gentry|nobles?|aristocrats?|celebrants?|dignitar(?:y|ies)|merchants?|traders?|vendors?|peddlers?|dancers?|musicians?|"
        r"performers?|entertainers?|beggars?|vagabonds?|vagrants?|prisoners?|lepers?|slaves?|m[ae]n|wom[ae]n|elf|dwarf|gnome|halfling|half-elf|half-orc|human")
DRESSED = (r"\b(?:wear\w*|dressed|clad|cloth(?:es|ing|ed)|outfits?|garb|attire|robes?|gowns?|dress(?:es)?|tunics?|shirts?|vests?|coats?|aprons?|doublets?|trousers|pants|rags|uniforms?|liver(?:y|ies)|costumes?|armou?r|"
           r"in (?:\w+ )?(?:black|white|gr[ae]y|brown|beige|red|blue|green|yellow|orange|purple|pink|gold|silver|burgundy|crimson))\b")  # then somebody said what they wear
CHILDREN, KIDS = r"\b(?:child(?:ren)?|kids?|toddlers?|orphans?)\b", ("nw_malekid01", "nw_femalekid01")


def of_kind(job):
    """Which outfits somebody of that trade wears, if any"""
    return next((one for one in OUTFITS if job and job.clothes.startswith(one)), "")


def tinted(phrase, color):
    """The outfit with what one sees most of in this color: "red vest over a cream shirt" """
    if color == "black":  # "six mourners in black" had golden sleeves and blue trousers
        phrase = re.sub(r"\bover an? (?:[a-z]+ )+?(?=shirt\b)", "over a dark gray ", re.sub(r"\b(with|and) (?:[a-z]+ )+?(sleeves|trousers)\b", lambda hit: f"{hit[1]} {'dark gray' if hit[2] == 'sleeves' else 'black'} {hit[2]}", phrase))
    return re.sub(r" with [\w ]+ lining$", "", re.sub(r"^.*?(?=\b(?:vest|shirt|coat|apron|doublet|rags|regalia)\b)", f"{color} ", phrase, count=1)) if color else phrase


def child(fields, said, nth, haks=()):
    """The nth of some children: the game has a boy and a girl"""
    if not nth % 2 or not re.search(CHILDREN, said) or re.search(r"\b(?:boys?|girls?)\b", said):
        return {}
    try:
        both = [load_gff(found_file(f"{kid}.utc", haks)[0])[0] for kid in KIDS]
    except ValueError:  # this game has none
        return {}
    code = str(fields.get("Appearance_Type"))
    if code not in (looks := [str(one["Appearance_Type"]) for one in both]):
        return {}
    other = both[1 - looks.index(code)]
    return {field: other[field] for field in ("Appearance_Type", "Gender", "PortraitId", "SoundSetFile") if field in other}


def worn(fields, said, kind, female, turn, haks=(), files=None, young=False, small=False):
    """What the copy of somebody has on instead of what the blueprint has: {"Equip_ItemList": ...}, or {} if it is the same. kind: PLAIN or FINE if each comes in clothes of their own, female: this
    one, turn: which of the men or of the women it is, young: a child or a pupil, small: who has the body of a child"""
    things, files = list(fields.get("Equip_ItemList", ())), files or {}
    place = next((n for n, one in enumerate(things) if one.struct_id == CHEST), None)
    if place is None:
        return {}
    code = str(things[place].get("EquippedRes") or things[place].get("TemplateResRef") or "").lower()
    try:
        item = wardrobe.blueprint(code, files, haks)
    except ValueError:
        return {}
    names, was = [cut[1].title for phrase in OUTFITS.get(kind, ()) if (cut := wardrobe.cut_for(phrase))], bool(int(fields.get("Gender", 0)))
    first = names.index(called({"FirstName": item.get("LocalizedName")})) if called({"FirstName": item.get("LocalizedName")}) in names else 0
    if small and wardrobe.cut_for(called({"FirstName": item.get("LocalizedName")})) and "Child's" in called({"FirstName": item.get("LocalizedName")}):
        own = None if re.search(r"\b(?:robe|smock|habit|cassock|vestment|toga)s?\b", said) and "Smock" in called({"FirstName": item.get("LocalizedName")}) else childs(item, code, haks, female)  # pupils in robes all have one
    elif young and female and (female != was or kind and not re.search(DRESSED, said)):  # the dress of the game is cut low
        own = None if int(item.get("ArmorPart_Robe", 0)) == CLOSED[1] or protects(item, haks) else closed(item, haks)
    elif kind and not re.search(DRESSED, said):
        own = dress(DRESSES[kind][(first + turn) % len(DRESSES[kind])], haks) if female and kind in DRESSES else of_words(OUTFITS[kind][(first + turn) % len(OUTFITS[kind])], code, haks, female)
    elif female != was:
        own = turned(item, code, female, haks, bool(re.search(DRESSED, said)))
    else:
        own = None
    if not own:
        return {}
    things[place] = own
    return {"Equip_ItemList": gff.List(things)}


def of_words(phrase, code, haks=(), female=False):
    """Clothes that a library puts together, as somebody has them on, or None if there is no such library. code: the item whose place they take"""
    if not (hit := wardrobe.cut_for(phrase)):
        return None
    cut, wish = hit
    return named(code, load_gff(cut.item(cut.fitted(wish, {"Gender": int(female)}) if cut.fitted else wish, code, haks))[0])


def named(code, item):
    """An item as a blueprint names it, with all of it that one sees"""
    return gff.Struct(CHEST, EquippedRes=gff.ResRef(code), **{field: value for field, value in item.items() if field.startswith(("ArmorPart_", "xArmorPart_", "LocalizedName")) or re.fullmatch(r"x?(?:Cloth|Leather|Metal)[12]Color", field)})


def dress(dyes, haks=(), numbers=None):
    """The dress of the game in the colors of skirt, bodice and trim. numbers: {field: number} of colors instead"""
    try:
        item = dict(wardrobe.blueprint(DRESS, {}, haks))
    except ValueError:
        return None
    skirt, bodice, trim = dyes
    wishes = {"Cloth 1": skirt, "Cloth 2": bodice, "Leather 1": "brown", "Leather 2": "brown", "Metal 1": trim or "iron", "Metal 2": trim or "iron"}
    item |= {f"{layer.replace(' ', '')}Color": gff.Byte(colors.number(layer, color, haks)) for layer, color in wishes.items()} | (numbers or {}) | {"LocalizedName": text("Dress")}
    return named(DRESS, item)


def childs(item, code, haks, female):
    """The smock of a sister of somebody in a child's shirt, or the other way round, in the same colors, or None if it is that already"""
    if ("Smock" in called({"FirstName": item.get("LocalizedName")})) == bool(female):
        return None
    new = of_words("child's smock" if female else "child's shirt", code, haks, female)
    return named(code, {**new, **{field: item[field] for field in item if re.fullmatch(r"(?:Cloth|Leather|Metal)[12]Color", field)}})


def closed(item, haks=()):
    """The long robe that is closed up to the neck, in the color of the shirt, with the trim in that of the trousers"""
    try:
        robe = dict(wardrobe.blueprint(CLOSED[0], {}, haks))
    except ValueError:
        return None
    of = lambda field: gff.Byte(int(item.get(field, 0)))
    return named(CLOSED[0], robe | {field: of(like) for field, like in (("Cloth1Color", "Cloth2Color"), ("Leather1Color", "Cloth2Color"), ("Cloth2Color", "Cloth1Color"), ("Leather2Color", "Cloth1Color"))})  # the first is that of the trousers


def turned(item, code, female, haks=(), said=False):
    """What a man wears for a woman, or the other way round, in the same colors, or None if it is for both: a robe, armor, or what is no garment. The plain clothes of the game leave a woman half naked.
    said: it is what the user asked for, so a vest over a shirt is no dress"""
    hit = wardrobe.cut_for(called({"FirstName": item.get("LocalizedName")}))
    if hit and hit[0].fitted:
        new = load_gff(hit[0].item(hit[0].fitted(hit[1], {"Gender": int(female)}), code, haks))[0]
        if said or not female or int(new.get("ArmorPart_Robe", 0)):  # a coat, an apron and rags are for both, a shirt and trousers become a dress
            return named(code, {**item, **{field: value for field, value in new.items() if "ArmorPart_" in field}})
    if not female or int(item.get("ArmorPart_Robe", 0)) or "ArmorPart_Torso" not in item or protects(item, haks):
        return None
    of = lambda field: gff.Byte(int(item.get(field, 0)))
    return dress(("brown", "brown", ""), haks, {"Cloth1Color": of("Cloth2Color"), "Cloth2Color": of("Leather1Color"), "Metal1Color": of("Metal1Color"), "Metal2Color": of("Metal2Color")})


def protects(item, haks=()):
    """Whether it is armor"""
    import hakbox
    rows = hakbox.read_table("parts_chest", haks)[0]
    number = int(item["ArmorPart_Torso"])
    return number < len(rows.rows) and float(rows.rows[number][rows.column("ACBONUS")] or 0) > 0
