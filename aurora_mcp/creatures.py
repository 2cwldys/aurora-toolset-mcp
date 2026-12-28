"""The file of a creature (.utc), written from the settings of its window in the toolset: name, race, look, colors, picture, voice, faction, abilities, what it wears.
The toolset's own import brings it into the module together with its new things, in a third of the time that typing into its windows takes. What the toolset
knows best stays with it: the templates and the Levelup Wizard."""
import io
import re

from nwn import gff

import colors
import colortext
import gfftree
import hakbox
import levels
import palette
import reckoning
import tongues
import wardrobe
from module_check import load_gff
from palette import text_of
from terrain import found_file

TEXTS = {"firstname": "FirstName", "lastname": "LastName", "description": "Description"}
WORDS = {"tag": "Tag", "subrace": "Subrace", "deity": "Deity", "comment": "Comment", "comments": "Comment"}
SCORES = {name.lower(): key for key, name in levels.SCORES.items()}
SIDES = {f"{side}{part}": f"BodyPart_{side[0].upper()}{field}" for side in ("left", "right") for part, field in (("bicep", "Bicep"), ("forearm", "FArm"), ("hand", "Hand"), ("thigh", "Thigh"), ("shin", "Shin"), ("shoulder", "Shoul"))}
PEOPLE = range(38, 46)  # the numbers of the folders under NPCs: the seven races in the order of their table, and Other
PARTS = {"head": "Appearance_Head", "neck": "BodyPart_Neck", "torso": "BodyPart_Torso", "belt": "BodyPart_Belt", "pelvis": "BodyPart_Pelvis", **SIDES, "leftfoot": "BodyPart_LFoot", "rightfoot": "ArmorPart_RFoot"}
NAKED = {field: 0 if re.search("Belt|Shoul", field) else 1 for field in PARTS.values()}  # what the toolset writes for a body made of parts
DYES = {"Skin": "Color_Skin", "Hair": "Color_Hair", "Tattoo 1": "Color_Tattoo1", "Tattoo 2": "Color_Tattoo2"}
YES = ("true", "yes", "1")
PROTECTED = ((1, 3), (4, 4), (6, 2))  # from this armor class on, this feat is needed
SHIELDS = 32


def plain(name):
    return str(name).replace(" ", "").strip(":.").lower()


def text(words):
    from nwn.types import Gender, GenderedLanguage, Language
    return gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.ENGLISH, Gender.MALE): str(words)} if str(words) else {})


def of_module(files):
    """{file name: its fields} of the creatures of a module"""
    return {name[:-4]: load_gff(data)[0] for name, data in files.items() if name.endswith(".utc")}


def picture_row(wish, haks=()):
    """(number, row as {column: text}) of a portrait by its name, with or without "po_", or its number. "none" is the first row, which has no picture: a door has that"""
    table = hakbox.read_table("portraits", haks)[0]
    rows, name, file = table.rows, str(wish).strip().lower().removeprefix("po_"), table.columns.index("BaseResRef")
    told = lambda number: (number, dict(zip(table.columns, (str(cell or "") for cell in rows[number]))))
    number = int(name) if name.isdigit() and int(name) < len(rows) else next((n for n, row in enumerate(rows) if name and str(row[file] or "").lower().rstrip("_") == name.rstrip("_")), None)
    if name in ("", "0", "none", "no portrait") and rows and not rows[0][file]:
        return told(0)
    if number is None or not rows[number][file]:
        raise ValueError(f"There is no portrait {wish!r}. read_2da('portraits') lists them, such as hu_m_01_. Nothing was changed.")
    return told(number)


def voice_row(wish, haks=()):
    """(number, name) of a voice by its name in the toolset ("Human, Male, Guard, Gruff"), its number in soundset.2da, or words that only one has"""
    table = hakbox.read_table("soundset", haks)[0]
    names = {n: text_of(int(row[table.column("STRREF")])) or str(row[table.column("LABEL")] or "") for n, row in enumerate(table.rows) if str(row[table.column("STRREF")] or "").isdigit()}
    wish = " ".join(str(wish).split())
    if wish.isdigit() and int(wish) in names:
        return int(wish), names[int(wish)]
    if (whole := next((n for n, name in names.items() if name.lower() == wish.lower()), None)) is not None:
        return whole, names[whole]
    words = [w for w in re.split(r"[,\s]+", wish.lower()) if w]
    near = {name: n for n, name in reversed(names.items()) if words and all(re.search(rf"\b{re.escape(w)}\b", name.lower()) for w in words)}
    if len(near) != 1:
        alike = sorted(dict.fromkeys(names.values()), key=lambda name: -sum(any(part.startswith(w[:5]) for part in re.split(r"[,\s]+", name.lower())) for w in words))[:8]
        raise ValueError(f"{'Several voices fit' if near else 'There is no voice'} {wish!r}. {'They are' if near else 'Similar'}: {'; '.join(list(near)[:20] or alike)}. Nothing was changed.")
    return next((n, name) for name, n in near.items())


def called(fields):
    """The whole name of somebody or something, from its file"""
    names = [colortext.title(name) or (palette.text_of(int(name.strref)) if int(name.strref) != 0xFFFFFFFF else "")
             for name in (fields.get(k) for k in ("FirstName", "LastName", "LocName", "LocalizedName")) if name is not None]
    return " ".join(filter(None, names))


def row_of(table, column, wish, haks=(), other=None):
    """The number of the row with that name, or the number itself"""
    table, wish = hakbox.read_table(table, haks)[0], str(wish).strip().lower()
    at = table.column(column)
    name = lambda row: palette.text_of(int(row[at])) if str(row[at] or "").isdigit() and column != "LABEL" else str(row[at] or "")
    also = table.column(other) if other else at
    for n, row in enumerate(table.rows):
        if wish and wish in (name(row).lower(), str(row[also] or "").lower(), str(row[also] or "").lower().replace("_", "-"), str(row[also] or "").lower().replace("_", " ")):
            return n
    if wish.isdigit() and int(wish) < len(table.rows):
        return int(wish)
    raise ValueError(f"There is no {wish!r} in {column} of this table. Nothing was changed.")


def factions(files):
    """The names of the module's factions, in the order of their numbers"""
    return [str(one["FactionName"]) for one in load_gff(files["repute.fac"])[0]["FactionList"]] if "repute.fac" in files else ["PC", "Hostile", "Commoner", "Merchant", "Defender"]


def side_of(wish, files, somebody=False):
    """The number of a faction. somebody: for a creature. The first one, PC, is the players' own, and the game makes an enemy of whoever else is in it. A chest or a door may be theirs"""
    names = [name.lower() for name in factions(files)]
    if somebody and str(wish).strip().lower() == names[0]:
        raise ValueError(f"The faction {factions(files)[0]} is for the players alone: the game makes an enemy of them of anybody else in it. Who shall be on their side is a Commoner, a Merchant or a Defender. "
                         f"The module has: {', '.join(factions(files)[1:])}. Nothing was changed.")
    if str(wish).strip().lower() not in names:
        raise ValueError(f"The module has no faction {wish!r}. It has: {', '.join(factions(files)[1:])}. Nothing was changed.")
    return names.index(str(wish).strip().lower())


def feats_for(item, haks=()):
    """The feats of which one is needed to wear or hold it"""
    base = hakbox.read_table("baseitems", haks)[0]
    row = base.rows[int(item["BaseItem"])]
    wanted = [int(row[base.column(f"ReqFeat{n}")]) for n in range(5) if str(row[base.column(f"ReqFeat{n}")] or "").isdigit()]
    if "ArmorPart_Torso" in item:
        chest = hakbox.read_table("parts_chest", haks)[0]
        torso = int(item["ArmorPart_Torso"])
        protects = float(chest.rows[torso][chest.column("ACBONUS")] or 0) if torso < len(chest.rows) else 0
        wanted = [feat for least, feat in PROTECTED if protects >= least][-1:]
    return wanted


def feat_list(feats):
    return gff.List([gff.Struct(1, Feat=gff.Word(feat)) for feat in dict.fromkeys(feats)])


def born_with(race, rules):
    """The feats that a race has"""
    table = str(rules.rows("racialtypes")[race].get("FeatsTable") or "") if 0 <= race < len(rules.rows("racialtypes")) else ""
    return [int(row["FeatIndex"]) for row in rules.rows(table) if str(row.get("FeatIndex")).isdigit()] if table else []


def at_home(fields):
    """Puts the blueprint of somebody among their own people in the palette, and those of any other race under Other. Who isn't under NPCs stays where they are"""
    if int(fields.get("PaletteID", 0)) in PEOPLE:
        fields["PaletteID"] = gff.Byte(PEOPLE[min(int(fields["Race"]), 7)])


def of_people(name):
    """(the field that "First Name" or "Description in German" sets, the number of the language or None), or (None, None)"""
    what, number = (name, None) if plain(name) in TEXTS else tongues.asked(name)
    return (TEXTS[plain(what)], number) if plain(what) in TEXTS else (None, None)


def raised(values, haks=()):
    """{setting: value} of those that levels change, too: abilities, skills and feats"""
    named = levels.cells([name for name in values if plain(name) not in (*WORDS, *PARTS) and not of_people(name)[0]], haks)
    return {name: value for name, value in values.items() if plain(name) in SCORES or name in named}


GENDERS = "male", "female", "both", "other", "none"  # in the order of their numbers


def whole_number(name, value, high=255):
    """What the file can hold there. 18.5 would become 18 without a word"""
    text = str(value).strip().removesuffix(".0")
    if not re.fullmatch(r"\d{1,9}", text) or int(text) > high:
        raise ValueError(f"{name} = {value!r}: it takes a whole number from 0 to {high}. Nothing was changed.")
    return int(text)


def written(fields, kind, code, values, climb, puts, items, files, haks=()):
    """-> (the file, {setting: value} that only the toolset's window can do). fields: of the blueprint it begins with; climb: the plan for its levels or None;
    puts: {slot: file name of an item or None}, items: gives the fields of an item by its file name"""
    book, left, now = reckoning.Book(haks), {}, dict(fields)
    rules = book.rules
    dyes, others = colors.numbers(values, haks, colors.BODY)
    look = next((values[name] for name in values if plain(name) == "appearance"), None)
    if look is not None:
        fields["Appearance_Type"] = gff.Word(row_of("appearance", "STRING_REF", look, haks, other="LABEL"))
    whole = not wardrobe.body(now | {"Appearance_Type": int(fields.get("Appearance_Type", 0))}, {}, haks)[1]
    if not whole:
        for field, number in NAKED.items():
            if field not in fields:
                fields |= {field: gff.Byte(number), f"x{field}": gff.Word(number)}
        for field in DYES.values():
            fields.setdefault(field, gff.Byte(1))
        fields.setdefault("Wings_New", gff.Dword(0))
        fields.setdefault("Tail_New", gff.Dword(0))
    known, ranks = [int(f["Feat"]) for f in fields.get("FeatList", [])], [int(s["Rank"]) for s in fields.get("SkillList", [])]
    named = levels.cells([name for name in others if plain(name) not in (*WORDS, *PARTS) and not of_people(name)[0]], haks)
    for name in sorted(others, key=lambda name: of_people(name)[1] is not None):  # "Description in German" comes after "Description"
        key, value = plain(name), values[name]
        if key == "appearance":
            continue
        if (its := of_people(name))[0]:
            fields[its[0]] = text(value) if its[1] is None else tongues.say(fields.get(its[0]), value, its[1])
        elif key in WORDS:
            fields[WORDS[key]] = gff.CExoString(str(value))
        elif key in SCORES:
            fields[SCORES[key]] = gff.Byte(whole_number(name, value))
        elif key in PARTS and not whole:
            if not re.fullmatch(r"\s*\d+\s*", str(value)):
                raise ValueError(f"{name!r} is the shape of this part of the body, a number. What somebody holds or wears goes into wears: [\"{name}: {value}\"]")
            shape = whole_number(name, value, 65535)
            fields |= {PARTS[key]: gff.Byte(shape & 255), f"x{PARTS[key]}": gff.Word(shape)}
        elif key in ("wings", "tail"):
            fields[f"{key.title()}_New"] = gff.Dword(row_of("wingmodel" if key == "wings" else "tailmodel", "LABEL", value, haks))
        elif key == "race":
            race = levels.race_of(value, now, rules)
            if race < 0:
                raise ValueError(f"There is no race {value!r}. Nothing was changed.")
            old, new = born_with(int(now.get("Race", 6)), rules), born_with(race, rules)
            known = [f for f in known if f not in old or f in new] + [f for f in new if f not in known]
            fields["Race"] = gff.Byte(race)
            if not any(plain(other) in ("category", "palettecategory") for other in values):
                at_home(fields)
        elif key == "gender":
            if (said := {"man": "male", "woman": "female"}.get(said := str(value).strip().lower(), said)) not in GENDERS:
                raise ValueError(f"There is no gender {value!r}, only {', '.join(GENDERS)}. Nothing was changed.")
            fields["Gender"] = gff.Byte(GENDERS.index(said))
        elif key == "phenotype":
            fields["Phenotype"] = gff.Int(row_of("phenotype", "Name", value, haks, other="Label"))
        elif key == "faction":
            fields["FactionID"] = gff.Word(side_of(value, files, True))
        elif key in ("portrait", "picture"):
            fields["PortraitId"] = gff.Word(picture_row(value, haks)[0])
        elif key in ("soundset", "voice", "voiceset"):
            fields["SoundSetFile"] = gff.Word(voice_row(value, haks)[0])
        elif key == "alignment" and any(plain(other) in ("template", "applytemplate") for other in values):  # which would change it again
            left[name] = value
        elif key == "alignment":
            sides = rules.alignments([])
            law, good = next((pair for side, pair in sides.items() if side.lower() == str(value).strip().lower() or side == "True Neutral" and str(value).strip().lower() == "neutral"), (None, None))
            if law is None:
                raise ValueError(f"There is no alignment {value!r}, only {', '.join(sides)}. Nothing was changed.")
            fields |= {"LawfulChaotic": gff.Byte(law), "GoodEvil": gff.Byte(good)}
        elif key == "conversation":
            if len(str(value)) > 16:
                raise ValueError(f"The name of a conversation has 16 letters at most, and {value!r} has {len(str(value))}. Nothing was changed.")
            fields["Conversation"] = gff.ResRef(str(value))
        elif key in ("category", "palettecategory"):
            path = tuple(part.strip().lower() for part in str(value).split(">") if part.strip())
            folders = {tuple(p.lower() for p in where): number for where, number in palette.folders("creature", files, haks).items()}
            if path not in folders:
                raise ValueError(f"The palette has no folder {value!r}. Nothing was changed.")
            fields["PaletteID"] = gff.Byte(folders[path])
        elif key in ("specialabilities", "specialability"):
            has = [entry for entry in fields.get("SpecAbilityList", [])]
            for number, uses, level in levels.abilities_in(value, haks):
                has = [entry for entry in has if int(entry["Spell"]) != number]
                has += [gff.Struct(4, Spell=gff.Word(number), SpellFlags=gff.Byte(1), SpellCasterLevel=gff.Byte(level or sum(n for _, _, n in climb.levels) if climb or level else 10)) for _ in range(uses)]
            fields["SpecAbilityList"] = gff.List(has)
        elif name in named and named[name][0] == "Skills":
            ranks = ranked(ranks, rules, name, value)
        elif name in named:
            feat = next(n for n, row in enumerate(rules.rows("feat")) if str(row.get("FEAT")).isdigit() and rules.feat(n).lower() == name.strip().lower())
            known = [f for f in known if f != feat] + [feat] * (str(value).strip().lower() in YES)
        else:
            left[name] = value
    for layer, number in dyes.items():
        fields[DYES[layer]] = gff.Byte(number)
    if climb:
        for name, value in climb.scores.items():
            fields[SCORES[name.lower()]] = gff.Byte(value)
        if climb.alignment:
            law, good = rules.alignments([])[climb.alignment]
            fields |= {"LawfulChaotic": gff.Byte(law), "GoodEvil": gff.Byte(good)}
        if climb.fresh:  # level 1 of its first class. The wizard goes on from there
            first = climb.levels[0][1]
            fields["ClassList"] = gff.List([gff.Struct(2, Class=gff.Int(first), ClassLevel=gff.Short(1))])
            fields |= {"HitPoints": gff.Short(climb.points), "CurrentHitPoints": gff.Short(climb.points), "MaxHitPoints": gff.Short(climb.points), "StartingPackage": gff.Byte(first if first < 11 else 0)}
        for name, rank in climb.skills.items():
            ranks = ranked(ranks, rules, name, rank)
        by_name = {rules.feat(n).lower(): n for n, row in reversed(list(enumerate(rules.rows("feat")))) if str(row.get("FEAT")).isdigit() and row.get("LABEL")}
        known += [by_name[name.lower()] for name in climb.feats if by_name[name.lower()] not in known]
    worn = {entry.struct_id: str(entry.get("EquippedRes") or entry.get("TemplateResRef") or "") for entry in fields.get("Equip_ItemList", [])}
    for slot, resref in puts.items():
        worn[wardrobe.SLOTS[slot][1]] = resref or ""
        if resref and slot not in wardrobe.NATURAL and (wanted := feats_for(items(resref), haks)) and not set(wanted) & set(known):
            known.append(wanted[0])
    fields["Equip_ItemList"] = gff.List([gff.Struct(slot, EquippedRes=gff.ResRef(resref)) for slot, resref in sorted(worn.items()) if resref])
    fields["FeatList"] = feat_list(known)
    fields["SkillList"] = gff.List([gff.Struct(0, Rank=gff.Byte(rank)) for rank in ranks])
    fields["TemplateResRef"] = gff.ResRef(code)

    def item(file):
        try:
            return items(file.removesuffix(".uti"))
        except ValueError:
            return None
    book.finish(fields, item)  # nobody opens its window if nothing else is left to be done there, and only that would reckon out what somebody can stand and how dangerous they are
    out = io.BytesIO()
    gfftree.write(out, fields, kind)
    return out.getvalue(), left


def ranked(ranks, rules, name, value):
    skill = next(n for n, row in enumerate(rules.rows("skills")) if str(row.get("Name")).isdigit() and rules.skill(n).lower() == name.strip().lower())
    ranks = [*ranks, *[0] * (len(rules.rows("skills")) - len(ranks))]
    ranks[skill] = whole_number(name, value)
    return ranks
