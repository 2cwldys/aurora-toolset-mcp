"""Looks that a hak brings without a blueprint: rows of placeables.2da, appearance.2da, genericdoors.2da and doortypes.2da. No palette lists them, in Aurora neither, so nobody can put them
anywhere by hand. Here each has a name like a blueprint, "look:1234", and gets a plain blueprint in the module when somebody places it"""
import functools
import re
import struct
from typing import Callable, NamedTuple

from nwn import gff

import doorbox
import hakbox
import meant
import modelbox
import palette
import terrain
import tilebook

FOLDER = "Only a look, from your haks"
CALLED = re.compile(r"\s*look:\s*(t?)(\d{1,6})\s*", re.I)
WHOLE = re.compile(r"[SFL]", re.I)  # MODELTYPE of a creature that is one model. A body of parts needs somebody to choose them


class Table(NamedTuple):
    sign: str         # stands before the number: "look:t12"
    name: str
    texts: tuple      # the columns with a number of the game's texts, the best first
    label: str
    model: str
    fields: Callable  # fields(the number of the row, {COLUMN: cell}) of a blueprint that looks so


KINDS = {  # {kind: (the ending of its file, the blueprint of the game that is a plain one, where its name stands, its tables)}
    "placeable": ("utp", "x3_plc_alchem1", "LocName", (Table("", "placeables", ("StrRef",), "Label", "ModelName", lambda n, row: {"Appearance": gff.Dword(n), "Static": gff.Byte(1), "Useable": gff.Byte(0), "HasInventory": gff.Byte(0)}),)),
    "creature": ("utc", "nw_commale", "FirstName", (Table("", "appearance", ("STRING_REF",), "LABEL", "RACE", lambda n, row: {
        "Appearance_Type": gff.Word(n), "Equip_ItemList": gff.List([]), "ItemList": gff.List([]), **({"Race": gff.Byte(int(row["RACIALTYPE"]) % 256)} if (row.get("RACIALTYPE") or "").isdigit() else {})}),)),
    "door": ("utd", "nw_door_normal", "LocName", (Table("", "genericdoors", ("Name", "StrRef"), "Label", "ModelName", lambda n, row: doorbox.look(n)),
                                                  Table("t", "doortypes", ("StringRefGame",), "Label", "Model", lambda n, row: {**doorbox.look(0), "Appearance": gff.Dword(n)})))}


def look_in(kind, data):
    """Which look a blueprint has, as "1234" or "t12". Read without the rest of it, for there are thousands"""
    cell = lambda name: int(modelbox.field(data, name)[0] or 0)
    if kind != "door":
        return str(cell({"placeable": "Appearance", "creature": "Appearance_Type"}[kind]))
    return f"t{own}" if (own := cell("Appearance")) else str(cell("GenericType_New") or cell("GenericType"))


def looks_in(kind, files):
    """All looks that these blueprints have. files: [(name, bytes)]. One that is broken has none"""
    out = set()
    for name, data in files:
        if name.endswith(f".{KINDS[kind][0]}"):
            try:
                out.add(look_in(kind, data))
            except (struct.error, ValueError, TypeError, IndexError):
                pass
    return out


@functools.lru_cache(maxsize=8)
def games_looks(kind, sign):
    """Those of the blueprints of the game. sign: of its loose files"""
    game = terrain.game_files()
    return looks_in(kind, ((name, game[name]) for name in [*game] if name.endswith(f".{KINDS[kind][0]}")))


def in_capitals(table, n):
    """{COLUMN: cell} of a row: packs write RacialType and RACIALTYPE"""
    return dict(zip(map(str.upper, table.columns), table.rows[n]))


def called(table, row):
    """What people call it: its text, or its label in words"""
    texts = (palette.text_of(int(cell)) for column in table.texts if (cell := row.get(column.upper()) or "").isdigit())
    return next((" ".join(text.split()) for text in texts if text and text.lower() != "bad strref"), "") or " ".join((row.get(table.label.upper()) or "").replace("_", " ").split())


@functools.lru_cache(maxsize=24)
def of_haks(kind, haks, stamps, texts):
    """((look, name, hak), ...) of all rows that these haks bring, that have a model, and that no blueprint of theirs or of the game uses. stamps, texts: what it goes by, for some haks have ten thousand"""
    has, out = [(hak, {*hakbox.files_of(hakbox.hak_path(hak), missing=())}) for hak in haks], []
    try:
        game = terrain.game_files()
    except OSError:  # it isn't on this computer
        game = {}
    used = looks_in(kind, hakbox.all_files(*haks, like=rf".*\.{KINDS[kind][0]}$").items()) if has else set()
    for table in KINDS[kind][3]:
        brings = next((hak for hak, names in has if f"{table.name}.2da" in names), None)
        if not brings:
            continue
        now = hakbox.read_table(table.name, haks)[0]
        try:
            before = hakbox.read_table(table.name)[0]
            model = before.column(table.model)
            before = [(row[model] or "").lower() for row in before.rows]
        except ValueError:
            before = []
        its = now.column(table.model)
        for n, cells in enumerate(now.rows):
            model = (cells[its] or "").lower()
            if not model or n < len(before) and before[n] == model or f"{table.sign}{n}" in used or table.sign and not n:
                continue
            row = in_capitals(now, n)
            if kind == "creature" and not WHOLE.match(row.get("MODELTYPE") or ""):
                continue
            whose = next((hak for hak, names in has if f"{model}.mdl" in names), brings if f"{model}.mdl" in game else None)
            if whose and not (n < len(before) and before[n] and f"{table.sign}{n}" in games_looks(kind, terrain.loose_sign())):
                out.append((f"{table.sign}{n}", called(table, row) or model, whose))
    return tuple(sorted(out, key=lambda one: (haks.index(one[2]), palette.in_order(one[1]))))


def rows(kind, files, haks):
    """[{path, resref, tab}] as palette.rows has them, for looks of haks that nothing in the module has either. files: those of the module"""
    haks = tuple(haks)
    if kind not in KINDS or not haks:
        return []
    there = looks_in(kind, files.items())
    return [{"path": [FOLDER, hak, name], "resref": f"look:{look}", "tab": "Custom"} for look, name, hak in of_haks(kind, haks, tilebook.stamps(haks), palette.own) if look not in there]


def meant_by(kind, what, haks):
    """(its Table, the number, {COLUMN: cell}) of "look:1234". Of the game's own looks, too"""
    if not (hit := CALLED.fullmatch(what)):
        raise ValueError(f"{what!r} is no look. One is called \"look:1234\".")
    table = next((one for one in KINDS[kind][3] if one.sign == hit[1].lower()), None)
    now, n = hakbox.read_table(table.name, haks)[0] if table else None, int(hit[2])
    if now is None or n >= len(now.rows) or not (row := in_capitals(now, n)).get(table.model.upper()):
        raise ValueError(f"{(table or KINDS[kind][3][0]).name}.2da has no look {hit[1]}{n} for a {kind}. find_blueprints(\"{kind}\", \"a word\") names some.")
    return table, n, row


def fields(file, haks):
    """What a blueprint has that would look so, for whoever only draws it. file: "look:1234.utp". None: that is no look"""
    what, _, ending = file.rpartition(".")
    if not CALLED.fullmatch(what) or not (kind := next((kind for kind, (one, *_) in KINDS.items() if one == ending), None)):
        return None
    table, n, row = meant_by(kind, what, haks)
    return table.fields(n, row)


def blueprint(kind, what, files, haks):
    """-> (the name of the blueprint that has this look, its bytes, or None if the module has it already)"""
    table, n, row = meant_by(kind, what, haks)
    ending, plain, name_field, _ = KINDS[kind]
    look, k = f"{table.sign}{n}", 1
    while f"{(code := f'look_{look}' + (f'_{k}' if k > 1 else ''))}.{ending}" in files:
        if look_in(kind, files[f"{code}.{ending}"]) == look:
            return code, None
        k += 1  # somebody gave that one another look
    title = called(table, row) or code
    values = {**table.fields(n, row), "Tag": meant.file_name(title, most=32).upper()}
    begins = {"Comment": gff.CExoString(""), **({"PortraitId": gff.Word(0)} if ending == "utp" else {"LastName": gff.CExoLocString(0xFFFFFFFF, {})} if ending == "utc" else {})}
    return code, modelbox.blueprint(ending, code, title, values, plain, name_field, begins=begins)
