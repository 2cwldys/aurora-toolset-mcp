"""Dresses somebody in all that a sentence says of them: a set or a suit of our own, a cloak, and helmet, boots, gloves, belt, rings and amulet, each in its place. What others see of such a thing on the body is
made there, too: as the feet and hands of their own armor, or laid over the clothes of the game that they have on. outfits.py understands the words and makes the things, library.py hangs this up as shelf.Givers"""
import contextlib
import re

from nwn import gff

import armory
import colortext
import doll
import forge
import footprint
import hakbox
import mantles
import modelbox
import outfits
import palette
import plans
import robes
import shelf
import slots
import wardrobe
from gamepictures import read_picture
from module_check import load_gff
from outfits import THINGS
from terrain import found_file

AMMO = r"arrows?|bolts?|quarrels?|(?:sling )?bullets?|sling stones?"
PLAINEST = {"boots": 43, "gloves": 7, "bracers": 1, "belt": 1, "ring": 1, "amulet": 21}  # the picture of the game for a thing of which nobody says a color
BONY = range(31, 35)  # boots with bones on them, which nobody means who says "gray boots"
PIECES = {"boots": ({"Shin": 4, "Foot": 16}, {"Shin": 6, "Foot": 2}), "gloves": ({"Hand": 3}, {"Hand": 4}), "bracers": ({"FArm": 11}, {"FArm": 6}), "belt": ({"Belt": 5}, {"Belt": 5}),
          "sash": ({"Belt": 4}, {"Belt": 4})}  # what of the
# game's own armor shows such a thing on the body, for men and women: (of leather or cloth, of metal)
FAR = 0.16  # so far away from what was said a color of the game may be. Then the thing gets a picture of its own


def opened(data):
    return load_gff(data)[0]


def own_files():
    return shelf.bench.own_files() if hasattr(shelf.bench, "own_files") else {}


# ---- what a sentence says -----------------------------------------------------------------------------------------------------------------------
def heard(line, haks=()):
    """"in the full Frostguard set", "in spiked black plate with a red skull on the chest", "with boots with spurs and a gold ring" -> (the line without it, ("set", its name, that line), ("own", the words, that line)
    or ("outfit", as an item keeps it, that line, (the things that get no look of their own), the arrows))"""
    own, line = own_files(), forge.kept_in(line)
    if hit := armory.group_in(line, armory.those_of(own, opened)):
        rest = " ".join(line.replace(hit[0], " ", 1).split())
        return rest, ("set", hit[1], rest)
    rows = outfits.rows_here()
    line = by_name(by_code(line, own), rows, own, haks)
    if hit := all_of_it(line, rows, own):
        return hit
    if hit := armory.worn_in(line):
        rest = " ".join(line.replace(hit[0], " ", 1).split())
        return rest, ("own", hit[1], rest)
    return line, None


def cloaked(line, haks=()):
    """"with a ragged black cloak with a silver skull on the back" -> (the line without it, ("cloak", those words, that line))"""
    line = by_code(forge.kept_in(line), own_files())
    if hit := mantles.worn_in(line):
        rest = " ".join(line.replace(hit[0], " ", 1).split())
        return rest, ("cloak", hit[1], rest)
    return line, None


def shielded(line, haks=()):
    """"with a large shield from sun-1a2b3c4d.glb", "a war hammer from ..." -> (the line without it, ("own", those words, that line)). Only what comes from Blender: a shield with a lion on it is made by the library weapons"""
    line = forge.kept_in(line)
    for hit in re.finditer(rf"(?:^|,\s*|\s*,?\s*\b(?:{outfits.JOINT}|gets?|puts? on)\s+)(?P<what>(?:(?:an?|the|his|her|their|its)\s+)?(?P<noun>(?:(?!{outfits.JOINT}\b)[\w'-]+\s+){{0,4}}?(?!{outfits.JOINT}\b)[\w'-]+){forge.KEPT.pattern})", line, re.I):
        if forge.noun_of(hit["noun"]) in ("shield", "weapon"):
            rest = " ".join(line.replace(hit[0], " ", 1).split())
            return rest, ("own", hit["what"], rest)
    return line, None


def by_code(line, own):
    """"With boots_night" of "with the Boots of the Night", if something that was made here got this name from the user, or came from Blender: read as words they would be other boots"""
    every = [*(one for one in armory.those_of(own, opened) if has_name(one)), *(one for one in mantles.those_of(own, opened) if mantles.has_name(one))] if own else []
    for one in sorted(every, key=lambda one: -len(one.title)):
        if one.title.lower() in line.lower():
            line = re.sub(rf"(^|[,:]\s*|\b(?:{outfits.JOINT}|gets?|puts? on)\s+)(?:(?:the|his|her|their|its)\s+)?{re.escape(one.title)}(?=\s*(?:$|[,.;!]|{outfits.JOINT}\b))", rf"\g<1>{one.code}", line, flags=re.I)
    return line


def has_name(one):
    """Whether the title of an armory.Known says more than what it was made from: "Plate of Thorns" of "black plate with spikes" """
    if one.piece == outfits.OVER:
        return False
    if outfits.is_small(one):
        want = outfits.want_of(outfits.order_of(one.said[0]), one.piece)
        return bool(want and (want.model or one.title != want.title))
    order = armory.order_of(one.said, one.piece)
    return bool(order.look.models) or not one.group and one.title.lower() not in (armory.named(order, one.piece).lower(), outfits.title_in(one.said[0]).lower())


def by_name(line, rows, own, haks):
    """"In spikyguard" of "in the spikyguard armor", if an armor of the module is called so: the word behind its name only says what it is, and nothing is called "spikyguard armor" """
    low = line.lower()
    for row in sorted((row for row in rows if row["tab"] == "Custom"), key=lambda row: -len(row["path"][-1])):
        for name in dict.fromkeys((row["path"][-1].lower(), row["resref"].lower(), row["resref"].lower().replace("_", " "))):
            if name not in low or len(name) < 4 or name in wardrobe.COMMON or name in wardrobe.NAMES or armory.color_in(name) == name:
                continue
            for hit in re.finditer(rf"(?<![\w'-]){re.escape(name)}(?:'s)?( (?:suit of |full )?[a-z]+)(?![\w'-])", low):
                if (place := slots.meant(hit[1])[0]) and not wardrobe.found(hit[0], rows) and place in wardrobe.kind_of(wardrobe.blueprint(row["resref"], own, haks), haks)[2]:
                    return line[:hit.start(1)] + line[hit.end(1):]
    return line


def all_of_it(line, rows, own):
    """-> (the line without the things that are made for them here, ("outfit", ...) as heard gives it), or None if it speaks of none"""
    if not re.search("|".join([AMMO, *(sort.words for sort in THINGS.values())]), line, re.I):
        return None
    pieces, wants = outfits.apart(line, rows)
    pieces, ammo = shot(pieces, own)
    robed = armory.worn_in(line)
    with_it = robed and re.search(outfits.SASH, robed[0])  # "a blue robe with a red sash" of an own shape: there the sash has long ends and belongs to the robe
    every = {n for n, want in enumerate(wants) if not (with_it and re.fullmatch(outfits.SASH, want.noun))}
    if not every and not ammo:
        return None
    bare = outfits.without(pieces, every)
    suit = armory.worn_in(bare, any(want.own and THINGS[want.what].parts for want in wants))
    # the game has a ring of protection +1, and helmets in all colors. With armor of an own shape all of it belongs together, so nothing is left to others then
    left = set() if suit else {n for n in every if not (want := wants[n]).own and (want.magic and not want.color or want.what == "helmet")}
    plain = set() if suit else {n for n in every - left if not wants[n].own and not wants[n].magic}
    rest = outfits.without(pieces, every - left)
    if suit:
        rest = " ".join(rest.replace(suit[0], " ", 1).split())
    ours = [wants[n].said for n in sorted(every - left - plain)]
    if not (suit or ours or plain or ammo):
        return None
    return rest, ("outfit", outfits.OUTFIT + "; ".join([suit[1] if suit else "", *ours]) if suit or ours else "", rest, tuple(wants[n].said for n in sorted(plain)), ammo)


def shot(pieces, own):
    """(the pieces with only "arrows" in them, the words for arrows that another library makes: "blue arrows", "arrows with red feathers", or "")"""
    makes = lambda words: any(one.claims("", words, own) for one in shelf.MAKERS if not one.last)
    for n, (joint, words, of) in enumerate(pieces):
        low = re.sub(outfits.LEAD, "", words.lower().strip(" .!?"))
        if of >= 0 or not (hit := re.fullmatch(rf"(?P<look>.+? )?(?P<what>{AMMO})", low)):
            continue
        after = pieces[n + 1] if n + 1 < len(pieces) else None
        if after and after.of < 0 and after.joint.strip(" ,;") == "with" and makes(more := f"{low} with {after.words}"):
            return [*pieces[:n], pieces[n]._replace(words=hit["what"]), *pieces[n + 2:]], more
        if hit["look"] and makes(low):
            return [*pieces[:n], pieces[n]._replace(words=hit["what"]), *pieces[n + 1:]], low
    return pieces, ""


# ---- what they get ------------------------------------------------------------------------------------------------------------------------------
def before(person, gift, old, tools):
    """shelf.Giver.before of `heard`, which is asked for everybody"""
    return put_on(person, gift, old, tools) if gift else once_more(person, old, tools)


def put_on(person, gift, old, tools):
    """Makes what they shall wear, and puts it on instead of the usual clothes"""
    if not gift:
        return person, {}, {}, []
    kind, what, rest, *more = gift
    if kind == "outfit":
        person, files, prints, codes, told = outfitted(person, what, *more, old, tools)
    else:
        files, prints, things = ({}, {}, []) if kind == "set" else (mantles if kind == "cloak" else armory).made([("", what)], tools)
        codes, told = armory.codes_of(what, tools.own, tools.opened) if kind == "set" else [things[0].code], [thing.told.rstrip(".") for thing in things]
    own = tools.own | prints
    rows = palette.rows("item", own, tools.haks)
    said = [phrase for phrase in person.wears if f"{phrase}.uti" in own or kind == "set" and was_said(phrase, rest)]  # "in the full Frostguard set, with a flaming axe": the axe counts, and so does a cloak just made
    wanted = {place for phrase in said for place in places(phrase, rows, own, tools.haks)}
    codes, taken = [code for code in codes if not wanted & {*places(code, rows, own, tools.haks)}], [*wanted]
    full = lambda phrase: any(taken.count(place) >= (2 if place == "left ring" else 1) for place in places(phrase, rows, own, tools.haks))  # two hands wear two rings
    for code in [*codes]:
        if full(code):  # "gloves and bracers", or three rings
            codes.remove(code)
            told.append(f"{colortext.title(tools.opened(own[f'{code}.uti'])['LocalizedName'], code)} ({code}) is only in the palette: the place for it is taken")
        taken += places(code, rows, own, tools.haks)
    usual = [phrase for phrase in person.wears if phrase not in said and not full(phrase)]
    return person._replace(wears=[*codes, *said, *usual], ready=False, named=False), files, prints, told


def once_more(person, old, tools):
    """Somebody in boots of our own gets another shirt, or such boots by their name: what others see of them is on what they wear on the body, too"""
    nothing, own, haks = (person, {}, {}, []), tools.own, tools.haks
    ours = {one.code: one for one in armory.those_of(own, tools.opened)} if person.wears else {}
    seen = lambda codes: {one.piece: one for code in codes if (one := ours.get(code)) and (sort := THINGS.get(one.piece)) and sort.parts and outfits.want_of(armory.order_of(one.said, one.piece), one.piece)}
    if not seen(ours):
        return nothing
    rows = palette.rows("item", own, haks)
    has = [code_of(entry) for entry in (old or {}).get("Equip_ItemList", ())]
    gets = {phrase: code for phrase in person.wears if (code := meant(phrase, rows, own)) is not None}
    new = {place for phrase in gets for place in places(phrase, rows, own, haks)}
    named = seen(gets.values())
    kept = ({piece: one for piece, one in seen(has).items() if THINGS[piece].place not in new} if "chest" in new else {}) | named  # on what they have on already one sees the other things
    if not kept:
        return nothing
    person, worn, _, title = clothes(person, old, tools, rows)
    if worn is None:
        return nothing
    wants, there = {piece: outfits.want_of(armory.order_of(one.said, piece), piece) for piece, one in kept.items()}, [ours[code] for code in has if code in ours]
    own_look, title = [piece for piece, want in wants.items() if want.own or kept[piece].group and piece not in named], title.removeprefix(f"{person.title}'s ")
    for piece, want in wants.items():
        if piece not in own_look:
            worn = in_its_color(worn, want)
    work, group = armory.Work(tools), next((kept[piece].group for piece in own_look), "")
    if own_look:
        if {*own_look} & {*named} or any(kept[piece].group != group for piece in own_look):
            said, group = outfits.together([kept[piece] for piece in own_look]), ""
        else:
            said = max((one.said for one in there if one.group == group), key=len)  # what the clothes from before had on them, with all that was changed later
            order = armory.order_of(said, "armor")
            said += tuple(f"no {want.noun}" for want in order.things if THINGS[want.what].parts and want.what not in own_look)
        order, title = armory.order_of(said, "armor"), f"{group or person.title + chr(39) + 's'} {title}"
        if again := next((one for one in work.known if one.group == group and one.said == said and (group or one.title == title) and outfits.is_over(one.fields, worn, order)), None):
            code = again.code
        elif body := next((one for one in there if group and one.group == group and one.piece in ("armor", outfits.OVER)), None):  # it has these feet already, so no model is made again
            code = tools.code(armory.short(title), {*work.blueprints, *work.files})
            worn = outfits.laid_over(worn, body.fields, order, None, code, title)
            worn["Comment"] = gff.CExoString(footprint.with_wish("", f"{outfits.OVER} | {group} | {' | '.join(said)}", armory.MARK))
            work.blueprints[f"{code}.uti"] = tools.packed(worn, b"UTI ")
        else:
            work.one(-1, order, outfits.OVER, title, said, group, None, worn)
            code = work.things[-1].code
    else:
        code = as_worn(worn, f"{person.title}'s {title}", work)
    parts = " and ".join(filter(None, (outfits.seen(wants[piece] or piece, hidden_by(worn, haks)) for piece in kept)))
    return person._replace(wears=[code, *person.wears]), work.files, work.blueprints, [f"they {'' if named else 'still '}wear {listed([one.title for one in kept.values()])}, so I gave {title_of(code, work)} the same {parts}"] if parts else []


def meant(phrase, rows, own):
    """The code of the blueprint that these words name, "" for what isn't made yet, and None if they only dye what is there"""
    if f"{phrase}.uti" in own:
        return phrase
    with contextlib.suppress(ValueError):  # a weapon with a look of its own
        wear = wardrobe.understood(phrase, rows)
        return wear.row["resref"].lower() if wear.row else None if wear.dyes else ""
    return ""


def protects(fields, haks):
    """Whether what somebody wears on the body is armor: its torso says so"""
    table, number = hakbox.read_table("parts_chest", haks)[0], doll.number_in(fields, "ArmorPart_Torso")
    return number < len(table.rows) and float(table.rows[number][table.column("ACBONUS")] or 0) >= 1


def hidden_by(fields, haks):
    """The pieces of modelbox.BODY that nobody sees under the robe of these clothes"""
    if not (number := doll.number_in(fields, "ArmorPart_Robe")):
        return set()
    table = hakbox.read_table("parts_robe", haks)[0]
    return {column[4:].lower() for column, cell in zip(table.columns, table.rows[number] if number < len(table.rows) else ()) if column.startswith("HIDE") and cell == "1"}


def outfitted(person, text, plain, ammo, old, tools):
    """-> (the person without the clothes that a thing was laid over, {file: bytes} for the hak, {blueprint: bytes}, [codes of what they wear], [what is told])"""
    work, rows, haks = armory.Work(tools), palette.rows("item", tools.own, tools.haks), tools.haks
    words = outfits.rows_of(tools.own, haks)
    said, order, plain = (text,), outfits.order_of(text or outfits.OUTFIT, words), [outfits.wanted(one, words) for one in plain]
    ours, dyed = [*order.things], [want for want in plain if THINGS[want.what].parts and (want.color or want.stuff)]
    codes, told, worn, seen, base, called = [], [], None, True, None, ""
    if order.bare and (outfits.parts_of(order) or dyed):  # one sees them only as pieces of what they wear on the body
        if seen := of_parts(person, old, tools):
            person, worn, base, called = clothes(person, old, tools, rows)
            if base:  # a suit of our own: all that comes to it is made as that suit is
                ours, plain, dyed = [*ours, *plain], [], []
                said = (*base.said, *(f"{piece}: {want.said}" for piece, want in outfits.pieces_of(order._replace(things=tuple(ours)))))
                order = armory.order_of(said, "armor")
            for want in dyed if worn is not None else ():
                worn = in_its_color(worn, want)
    if ours or not order.bare:
        pieces = [*(["armor"] if text and not order.bare and worn is None else []), *([outfits.OVER] if worn is not None and outfits.parts_of(order) else []), *(piece for piece, _ in outfits.pieces_of(order._replace(things=tuple(ours))))]
        group, there = named_for(person.title, said, pieces, work.known, worn, order)
        names = {one.title for one in work.known}
        for piece in pieces:
            if not (one := there.get(piece)):
                name, whose = outfits.titled(order, piece, group), f"{person.title}'s "
                if base and piece == outfits.OVER:  # "Bob's Spiked Black Plate"
                    name = f"{group or whose.strip()} {base.title.removeprefix(whose)}"
                name = f"{whose}{name}" if name in names else name  # somebody else has "Boots with Spurs" already: then these are "Tom's Boots with Spurs", so each can be changed by its name
                lone = next((one for one in work.known if not one.group and one.piece == piece.rstrip("0123456789") and outfits.is_small(one) and outfits.looks_of(armory.order_of(one.said, one.piece), one.piece) == outfits.looks_of(order, piece)
                             and not any(one.code.encode() in data for file, data in tools.own.items() if file.endswith((".utc", ".git")))), None)  # such boots were made alone, and nobody has them yet: these are meant
                work.one(-1, order, piece, lone.title if lone else name, said, group if len(pieces) > 1 else "", lone, worn if piece == outfits.OVER else None)
            codes.append(one.code if one else work.things[-1].code)
        under = hidden_by(worn, haks) if worn is not None else {name.lower().removeprefix("hide") for name in robes.hidden(order.look.robe)} if order.look.robe else set()
        told += told_of(order, [(piece, title_of(code, work), code) for piece, code in zip(pieces, codes)], seen, group if len(pieces) > 1 else "", under)
    if dyed and worn is not None and not outfits.parts_of(order):
        called = called.removeprefix(f"{person.title}'s ")  # "Tom's Clothes" hid that he has the blue coat on that was asked for
        codes.append(as_worn(worn, f"{person.title}'s {called if called and "'s" not in called else 'Armor' if protects(worn, haks) else 'Clothes'}", work))
    codes += (theirs := [of_the_game(want, work) for want in plain])
    told += told_of_plain(plain, theirs, dyed if worn is not None else [], seen, hidden_by(worn, haks) if worn is not None else set())
    files, prints = work.files, work.blueprints
    if ammo:
        more, new, things = tools.others([(wardrobe.titled(ammo), ammo)])
        files, prints = files | more, prints | new
        own = tools.own | prints
        spot = places(things[0].code, rows, own, haks)
        person = person._replace(wears=[things[0].code if places(phrase, rows, own, haks) == spot else phrase for phrase in person.wears])
        codes += [things[0].code] if things[0].code not in person.wears else []
        told.append(things[0].told.rstrip("."))
    return person, files, prints, codes, told


def title_of(code, work):
    return colortext.title(work.tools.opened((work.tools.own | work.blueprints)[f"{code}.uti"])["LocalizedName"], code)


def named_for(title, said, pieces, known, worn, order):
    """(what the things of this outfit go by together, {piece: the armory.Known that is there already}): the same words mean the same things again, and other words never change what somebody else wears"""
    if len(pieces) == 1:
        return "", {one.piece: one for one in known if one.said == said and one.piece == pieces[0]}
    for n in range(1, 100):
        group = f"{title}'s" + ("" if n == 1 else " " + ("Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth")[n - 2] if n < 11 else f" {n}")
        those = {one.piece: one for one in known if one.group == group}
        if not those:
            return group, {}
        if all(one.said == said for one in those.values()) and {*pieces} <= {*those} and (outfits.OVER not in pieces or outfits.is_over(those[outfits.OVER].fields, worn, order)):
            return group, those
    return group, {}


def of_parts(person, old, tools):
    """Whether one sees what they wear at all: a goblin is one whole model"""
    return wardrobe.body(old or base_of(person, tools), person.values, tools.haks)[1]


def base_of(person, tools):
    """The fields of the blueprint that somebody new begins as"""
    try:
        return load_gff(tools.own.get(f"{person.base}.utc") or found_file(f"{person.base}.utc", tools.haks)[0])[0]
    except ValueError:
        return {}


def code_of(entry):
    """The blueprint of something that somebody wears: theirs names it, and whoever stands in an area has all of the thing with them"""
    return str(entry.get("EquippedRes") or entry.get("TemplateResRef") or "").lower()


def clothes(person, old, tools, rows):
    """What they will have on the body -> (the person without the words for it, its fields or None, the armory.Known if it is of our own shape, what it is called)"""
    own, haks = tools.own, tools.haks
    phrase = next((one for one in person.wears if "chest" in places(one, rows, own, haks)), "")
    if phrase:
        plan = plans.Plan(own, haks)
        row = next(iter(plan.outfit([phrase], old or base_of(person, tools), person.values, later=True)[0].values()), None)
        if not row:
            return person, None, None, ""
        code, fields = row["resref"].lower(), opened(plan.made[row["resref"]]) if row["resref"] in plan.made else wardrobe.blueprint(row["resref"], own, haks)
    else:
        code = next((code_of(one) for one in (old or {}).get("Equip_ItemList", []) if one.struct_id == wardrobe.SLOTS["chest"][1]), "")
        if not code:
            return person, None, None, ""
        fields = wardrobe.blueprint(code, own, haks)
    base = next((one for one in armory.those_of({f"{code}.uti": own[f"{code}.uti"]} if f"{code}.uti" in own else {}, tools.opened) if one.piece in ("armor", outfits.OVER)), None)
    return person._replace(wears=[one for one in person.wears if one != phrase]), fields, base, palette.spoken(fields.get("LocalizedName"))


def in_its_color(fields, want):
    """Clothes with "black boots": the pieces of the game that show such a thing, and only they in that color"""
    hard = want.stuff == "hard" or want.stuff != "soft" and bool(want.color.endswith(armory.METALS) or re.fullmatch(outfits.IRON, want.noun))
    tone = want.color or ("steel" if hard else "brown")
    dyes = armory.chart({"Leather 1": "dark brown" if hard else tone, "Leather 2": "dark brown" if hard else tone, "Cloth 1": tone, "Cloth 2": tone, "Metal 1": tone if hard else want.trim or "steel", "Metal 2": want.trim or (tone if hard else "steel")})
    for name, number in PIECES["sash" if re.fullmatch(outfits.SASH, want.noun) else want.what][hard].items():
        for piece in (name,) if name in doll.PLACES else (f"R{name}", f"L{name}"):
            fields[f"ArmorPart_{piece}"] = gff.Byte(number)
            fields.update({f"xArmorPart_{piece}": type(fields[f"xArmorPart_{piece}"])(number)} if f"xArmorPart_{piece}" in fields else {})
            fields.update({f"APart_{doll.PLACES.index(piece)}_Col_{doll.CLOTH.index(layer)}": gff.Byte(number) for layer, number in dyes.items()})
    return fields


def as_worn(fields, title, work):
    """The code of such clothes: of those that are there already, if they look the same"""
    look = lambda some: {name: int(value) for name, value in some.items() if re.match(r"ArmorPart_|APart_|\w+Color$", name)}
    for file, data in work.tools.own.items():
        if file.endswith(".uti") and title.encode() in data and look(work.tools.opened(data)) == look(fields):
            return file[:-4]
    code = work.tools.code(armory.short(title), {*work.blueprints, *work.files})
    fields.update(TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), LocalizedName=outfits.named_so(title))
    work.blueprints[f"{code}.uti"] = work.tools.packed(fields, b"UTI ")
    return code


def of_the_game(want, work):
    """The code of a thing without a look of its own: the plainest that the game has, without magic, in the picture that is nearest to its color. If none is near, it gets one of its own"""
    said, sort, tools = f"{outfits.OUTFIT}; {want.said}", THINGS[want.what], work.tools
    if there := next((one for one in work.known if one.said == (said,)), None):
        return there.code
    number, row = next((number, row) for number, row in slots.kinds(sort.place, tools.haks).items() if row["label"] == sort.base)
    look = picture_near(want, sort, row, tools.haks)
    order = outfits.order_of(said)
    if look is None:
        work.one(-1, order, want.what, want.title, (said,), "")
        return work.things[-1].code
    code = tools.code(armory.short(want.title), {*work.blueprints, *work.files})
    fields = wardrobe.blueprint(modelbox.plain_items()[number], {}, ())
    fields.update({name: type(fields[name])(look) for name in fields if re.fullmatch(r"x?ModelPart\d", name)})
    fields.update(TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), LocalizedName=outfits.named_so(want.title), Description=outfits.named_so(""), DescIdentified=outfits.named_so(f"{want.title}."), PropertiesList=gff.List(), Cost=gff.Dword(1),
                  AddCost=gff.Dword(0), Charges=gff.Byte(0), Identified=gff.Byte(1), Comment=gff.CExoString(footprint.with_wish("", f"{want.what} | - | {said}", armory.MARK)))
    work.blueprints[f"{code}.uti"] = tools.packed(fields, b"UTI ")
    return code


def picture_near(want, sort, row, haks):
    """The number of the game's picture for such a thing that has nearly this color, or None"""
    if not want.color:
        return PLAINEST[want.what]
    from colors import lab
    seen, wish = {}, armory.shade_of(want.color)
    if not wish:
        return None
    for name in slots.looks(sort.place, row, haks, True):
        number = int(name[-3:])
        if number not in seen and not (want.what == "boots" and number in BONY):
            ending = next((one for one in ("tga", "dds") if modelbox.game().get(f"{name}.{one}")), None)
            tone = ending and wardrobe.look_of(read_picture(modelbox.game()[f"{name}.{ending}"], f".{ending}"))
            seen[number] = sum(factor * (a - b) ** 2 for factor, a, b in zip((0.4, 1, 1), lab(tone), wish)) ** 0.5 if tone else 9
    best = min(seen, key=seen.get, default=None)
    return best if best is not None and seen[best] < FAR else None


def listed(words):
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


def told_of(order, made, parts, group, under=()):
    """What the user reads about an outfit, in words for people. made: [(piece, title, code)], parts: whether one sees what they wear on the body, group: what all of it goes by, under: see hidden_by"""
    things, out = dict(outfits.pieces_of(order)), [f"own things: {listed([code for *_, code in made])}"]
    called = lambda want: f"{'an' if want.noun[0] in 'aeiou' else 'a'} {want.noun}" if want.what in ("belt", "ring", "amulet", "helmet") else want.noun
    body, hidden = ([things[piece] for piece, *_ in made if piece in things and bool(THINGS[things[piece].what].parts) == seen and things[piece].what != "helmet"] for seen in (True, False))
    if body and parts:
        bare, shown = any(piece == outfits.OVER for piece, *_ in made), [(want, words) for want in body if (words := outfits.seen(want, under))]
        if shown:
            seen = listed([f"{called(want)} only as {'its' if n else 'the'} {words}{'' if n else ' of the armor' if not bare else ' of what somebody wears on the body'}" for n, (want, words) in enumerate(shown)])
            out.append(f"others see {seen}, so I gave {'these clothes' if bare else 'the armor'} the same look there")
        out += [f"the robe of {'these clothes' if bare else 'this armor'} hides {listed([called(want) for want in body if not outfits.seen(want, under)])}"] if len(shown) < len(body) else []
    elif body:
        out.append(f"nobody sees {listed([called(want) for want in body])} on them, for they are one whole model: only what they hold is seen")
    if hidden:
        out.append(f"nobody sees {' or '.join(dict.fromkeys(called(want) for want in hidden))} on the body: {'each' if len(hidden) > 1 else 'it'} has a picture of its own in the inventory")
    one = next((title for want in (*body, *hidden, *things.values()) for piece, title, _ in made if things.get(piece) is want), "")
    out.append(f"to change one: make_thing(name={one!r}, what='black instead')" + (f", all of them: name={group + ' outfit'!r}" if group else ""))
    return out


def told_of_plain(wants, codes, dyed, seen, under=()):
    """The same for things without a look of their own"""
    if not wants:
        return []
    called = lambda want: f"{'an' if want.noun[0] in 'aeiou' else 'a'} {want.noun}" if want.what in ("belt", "ring", "amulet") else want.noun
    out, body = [f"with a picture of the game and without magic: {listed(codes)}"], [want for want in wants if THINGS[want.what].parts]
    if body and seen:
        shown = [want for want in body if outfits.seen(want, under)]
        out += [f"others see {listed([f'{called(want)} only as the {outfits.seen(want, under)}' for want in shown])} of what somebody wears on the body" + (f", so {'it is a' if [want.what for want in now] == ['belt'] else 'these are'} {listed([want.said for want in now])} now" if (now := [want for want in dyed if want in shown]) else "")] if shown else []
        out += [f"the robe of these clothes hides {listed([called(want) for want in body if want not in shown])}"] if len(shown) < len(body) else []
    elif body:
        out.append(f"nobody sees {listed([called(want) for want in body])} on them, for they are one whole model")
    return out


def known(place, item, haks=()):
    """wardrobe.TELLS: what others see of a thing that somebody wears, and from which words it was made here"""
    slot, one, out = slots.SLOTS[place], armory.known_as("", item), []
    if one:
        first, *more = one.said
        whole = first.startswith(outfits.OUTFIT)
        words = (outfits.suit_in(first) if whole else first) if one.piece == "armor" else ""
        later = [words.removeprefix(f"{one.piece}: ") for words in more if not (hit := outfits.OF_ONE.match(words)) or hit[1] == one.piece]
        out.append(("Clothes of the game with pieces of our own on them" if one.piece == outfits.OVER else "Made here") + (f" for {'' if one.group.endswith(chr(39) + 's') else 'the '}{one.group} {'outfit' if whole else 'set'}" if one.group else "") +
                   "".join(f", {'then' if n or not words else 'from'} {forge.spoken(said)!r}" for n, said in enumerate(filter(None, [words, *later]))))
    if slot.pieces:
        want = outfits.want_of(armory.order_of(one.said, one.piece), one.piece) if one and one.said[0].startswith(outfits.OUTFIT) else None
        seen = outfits.seen(want) if want else next((outfits.seen(what) for what, sort in THINGS.items() if sort.parts and sort.base == wardrobe.kind_of(item, haks)[0]), " and ".join(slot.pieces))
        out.append(f"Others see it only as the {seen} of what is worn on the body")
    elif slot.seen == slots.PICTURE and not place.startswith("creature"):
        out.append("Nobody sees it on the body")
    return ". ".join(out)


def was_said(phrase, rest):
    """Whether the user named that thing, or it only belongs to the trade"""
    noun = re.split(r" with |: ", phrase.lower().removeprefix("left hand: "))[0].split()
    return bool(noun) and re.search(rf"\b{re.escape(noun[-1])}s?\b", rest.lower()) is not None


def places(phrase, rows, own, haks):
    """The places on the body that a thing takes, given as its code or in words"""
    def of(code):
        item = wardrobe.blueprint(code, own, haks)
        return ["right hand", "left hand"] if wardrobe.both_hands(item, 3, haks) else wardrobe.kind_of(item, haks)[2][:1]
    if f"{phrase}.uti" in own:
        return of(phrase)
    try:
        wear = wardrobe.understood(phrase, rows)
    except ValueError:  # a weapon or shield with a look of its own, which isn't made yet
        if re.search(r"\bshield\b|^left hand:", phrase.lower()):
            return ["left hand"]
        words = phrase.lower().split(" with ")[0].split()
        row = next((row for n in (2, 1) if (row := wardrobe.found(" ".join(words[-n:]), rows))), None)
        return of(row["resref"]) if row else ["right hand"]
    if wear.slot or not wear.row:
        return [wear.slot]
    return of(wear.row["resref"])
