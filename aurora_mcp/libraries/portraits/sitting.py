"""Who gets a portrait of their own, and how it comes into the module: the pictures and a row of portraits.2da into the user's hak, its number into the blueprint and into each placed copy.
Of a crowd each has the picture of their own face. The comment of the blueprint keeps how it was wished, so whoever looks different later is painted anew in the same way"""
import re

from nwn import gff

import creatures
import hakbox
import likeness
import wardrobe
from jobs import carried, names_of
from module_check import load_gff
from shelf import bench

MOST = 24  # at a time: each is half a megabyte that players load
CLOTHES = ("ArmorPart_", "xArmorPart_", "Cloth", "Leather", "Metal", "ModelPart", "xModelPart")  # of what they wear
LOOKS = ("Appearance_Type", "Appearance_Head", "BodyPart_", "xBodyPart_", "ArmorPart_", "xArmorPart_", "Color_", "Wings_New", "Tail_New", "Gender", "Phenotype")
EVERYBODY = re.compile(r"(?:each (?:and every )?one|every(?:body|one)|all(?: of them| (?:the )?(?:people|npcs|creatures|characters|persons))?|the (?:whole )?crowd|(?:the )?people|everyone there)(?:\s+(?:who (?:is|are) )?(?:in|of|from|at)\s+(?:the area\s+)?(.+))?$", re.I)


def look_of(fields, files=None, haks=()):
    """What of somebody a picture shows, as something that can be compared: of a blueprint and of its placed copy it is the same. files: those of the module, haks: its haks, where the items are
    that they wear: one of a crowd may have the clothes of all in other colors"""
    look = tuple(sorted((key, str(value)) for key, value in fields.items() if key.startswith(LOOKS))), tuple(sorted(carried(fields).items()))
    own = {}
    for entry in fields.get("Equip_ItemList", ()) if files is not None else ():
        try:
            item = wardrobe.blueprint(carried({"Equip_ItemList": [entry]})[entry.struct_id], files, haks)
        except ValueError:  # it is nowhere, so nobody knows how it looks
            continue
        if other := sorted((key, str(value)) for key, value in entry.items() if key.startswith(CLOTHES) and str(item.get(key, value)) != str(value)):
            own[entry.struct_id] = tuple(other)
    return (*look, tuple(sorted(own.items()))) if own else look


WISHED = re.compile(r"Portrait: ([^\r\n]*)(?:\r?\n)?")
OWN_PICTURE = "a picture of the user's"  # never painted over


def wished(fields):
    """How the portrait of that blueprint was wished, "" for as it comes"""
    return next(iter(WISHED.findall(str(fields.get("Comment", "")))), "").strip()


def noted(fields, words):
    """Writes down how it was wished"""
    rest = WISHED.sub("", str(fields.get("Comment", "")), count=1)
    fields["Comment"] = gff.CExoString(f"Portrait: {words}\r\n{rest}" if words else rest)


class Sitter:
    """Somebody who gets a picture: a blueprint, or a placed copy that looks different"""
    def __init__(self, name, fields, seed):
        self.name, self.fields, self.seed, self.places, self.code, self.row = name, fields, seed, [], "", None


def named(words, own):
    """The people that are meant by "King Aldric, the guards" or "everybody in Royal Hall" -> ({file name of a blueprint}, {area: None for all of its people})"""
    there, areas = creatures.of_module(own), {name[:-4]: bench.jobs().shown(name[:-4]) for name in own if name.endswith(".are")}
    if hit := EVERYBODY.fullmatch(words.strip(" .!")):
        if not hit[1]:
            return set(there), {area: None for area in areas}
        area = bench.jobs().area(re.sub(r"^the\s+", "", hit[1].strip(" '\""), flags=re.I))
        return set(), {area: None}
    out, lost = set(), []
    for part in (one.strip(" '\"") for one in re.split(r"\s*[,;\n]\s*(?:and\s+)?|\s+and\s+", words) if one.strip(" '\"")):
        wish = {part.lower(), re.sub(r"^(?:the|an?|all|all the|each of the|every)\s+", "", part.lower())}
        wish |= {re.sub(r"(?<=[^s\W])s$", "", one) for one in wish}
        found = {code for code, fields in there.items() if wish & {code, *names_of(fields)}}
        found = found or {code for code, fields in there.items() if any(one in name.split() or name.endswith(f" {one}") for one in wish for name in names_of(fields))}
        out |= found
        lost += [] if found else [part]
    if lost:
        names = sorted({creatures.called(fields) or code for code, fields in there.items()})
        raise ValueError(f"Nobody of this module is called {' or '.join(map(repr, lost))}. " + (f"There are: {', '.join(names[:30])}." if names else "Nobody has a blueprint in it yet: make_person makes somebody.") + " Nothing was changed.")
    return out, {}


def sitters(codes, own, areas=()):
    """[Sitter] for these blueprints and all their copies, one for each look. areas: those where everybody counts, also who came straight from the game's palette"""
    made, haks = {name[:-4]: load_gff(own[name])[0] for name in sorted(own) if name.endswith(".utc")}, bench.module_haks()
    looks, out = {code: look_of(fields, own, haks) for code, fields in made.items()}, {}

    def add(code, fields, file, n=None):
        look = look_of(fields, own, haks)
        if (code, look) not in out:
            one = out[code, look] = Sitter(creatures.called(fields) or code, fields, code)
            one.code = likeness.code_of(code, "" if looks.get(code) == look else repr(look))
            one.places = [(f"{code}.utc", None)] if n is not None and looks.get(code) == look else []  # who looks like their blueprint shares its picture with it
        out[code, look].places.append((file, n))
    for code in sorted(codes):
        add(code, made[code], f"{code}.utc")
    for file in sorted(own):
        if file.endswith(".git"):
            for n, entry in enumerate(load_gff(own[file])[0].get("Creature List", ())):
                code = str(entry.get("TemplateResRef", "")).lower()
                if code in codes or file[:-4] in areas:
                    add(code, entry, file, n)
    return list(out.values())


def ours(fields, code, haks):
    """Whether the portrait of a creature was painted here for that blueprint"""
    number = int(fields.get("PortraitId", 0xFFFF))
    table = hakbox.read_table("portraits", haks)[0]
    return 0 <= number < len(table.rows) and str(table.rows[number][table.column("BaseResRef")] or "").lower() == f"{likeness.code_of(code)}_"


def given(codes, hak, words="", picture="", areas=()):
    """Paints them, or takes the picture for them, and gives it to each -> ([what to say], [(name, the picture as the game shows it)]). words: how, as likeness.how_of reads it"""
    (how, unused), words = likeness.how_of(words), " ".join(words.split())
    own, on, table = bench.own_files(), bench.stage_for(), bench.table_for(hak, "portraits")
    some, files, shown = sitters(codes, own, areas), {}, []
    if picture and len({one.seed for one in some}) > 1:
        raise ValueError(f"One picture is for one of them, and these are {len(some)}: {', '.join(one.name for one in some[:8])}. Nothing was changed.")
    said = [f"Only the first {MOST} of {len(some)}: each is half a megabyte that players load. Ask again for the others by their names."] if len(some) > MOST else []
    for one in some[:MOST]:
        try:
            pages = likeness.cut(picture) if picture else likeness.painted(one.fields, on, how, one.seed)
        except ValueError as err:
            said.append(f"{one.name} got none: {err}")
            continue
        one.row = likeness.row_of(table, one.code, one.fields)
        files |= likeness.files_of(one.code, pages)
        shown.append((one.name, pages["h"]))
    done = [one for one in some if one.row is not None]
    if not done:
        return said, []
    text = bench.brought_in(hak, files | {"portraits.2da": table.data()})
    work = bench.jobs()
    plan = work.plan()
    kept, todo = plan.drv.check.kept, {}
    for one in done:
        for file, n in one.places:
            todo.setdefault(file, []).append((n, one.row))
    for file, rows in todo.items():
        root, form = load_gff(kept[file])
        for n, row in rows:
            entry = root if n is None else root["Creature List"][n]
            entry["PortraitId"] = gff.Word(row)
            if n is None:
                noted(root, OWN_PICTURE if picture else words)
        plan.kept(file, root, form)
    work.brought(plan)
    copies = sum(n is not None for one in done for _, n in one.places)
    names = list(dict.fromkeys(one.name for one in done))
    said.insert(0, f"{', '.join(names[:12])}{f' and {len(names) - 12} more' if len(names) > 12 else ''}: {'a portrait from your picture' if picture else f'{len(done)} portraits of their own look' if len(done) > 1 else 'a portrait of their own look'}"
                   + (f", also {copies} placed {'copy' if copies == 1 else 'copies'}" if copies else "") + ". Players see it when they talk to them.")
    said += [f"Not used in how: {', '.join(unused)}."] if unused else []
    return [*said, *([text] if text else [])], shown


def seen(fields, words, on):
    """shelf.Giver.seen: the preview of a sentence shows the one that they would get"""
    if words is None:
        return
    pages = likeness.painted(fields, on, likeness.how_of(words)[0], str(fields.get("TemplateResRef", "")).lower())
    code = likeness.code_of("seen", repr((look_of(fields), words)))
    on.pictures.files = on.pictures.files | {name: data for name, data in likeness.files_of(code, pages).items() if name.endswith("_h.tga")}
    fields |= {"PortraitId": gff.Word(0xFFFF), "Portrait": gff.ResRef(f"po_{code}_")}


def again(people, hak):
    """shelf.Giver.after: who asked for one gets it, and whoever had one and looks different now gets a new one"""
    haks, own, by_wish = bench.module_haks(), bench.own_files(), {}
    for code, gift, _, old in people:
        if f"{code}.utc" not in own:
            continue
        new = load_gff(own[f"{code}.utc"])[0]
        if gift is not None:
            by_wish.setdefault(gift, set()).add(code)
        elif old is not None and look_of(old) != look_of(new) and ours(new, code, haks) and (words := wished(new)) != OWN_PICTURE:
            by_wish.setdefault(words, set()).add(code)
    return [line for words, codes in by_wish.items() for line in given(codes, hak, words)[0]]
