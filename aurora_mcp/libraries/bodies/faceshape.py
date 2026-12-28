"""Somebody's face with sliders, as in newer games: each measure of facewords.MEASURES is one. See shelf.Sliders: our own toolset shows them, and what is set there goes to make_person in words that anybody could say"""
import re
import zlib

import facewords
import growths
import heads
import shelf

PARTS = ("Head", "Eyes", "Nose", "Mouth", "Jaw and cheeks", "Ears", "Skin")


def body_of(fields):
    """"pfh0", or "" if its head can't be ours: a dragon, somebody with the body of another race"""
    letter = growths.NUMBERS.get(int(fields.get("Appearance_Type", 6)), "")
    return f"p{'f' if int(fields.get('Gender', 0) or 0) == 1 else 'm'}{letter}0" if letter and int(fields.get("Phenotype", 0) or 0) in (0, 2) else ""


def fits(fields, haks):
    return bool(body_of(fields))


def had(on, fields):
    """(the words of the face that they have from us, its number), or ("", 0)"""
    wish = growths.made_before(fields, bench(on), body_of(fields)).get("face")
    return (wish.form, int(wish.color or 1)) if wish else ("", 0)


def bench(on):
    one = growths.Shelf("", on.table, on.data_of, shelf.bench.data / "stage" / "sway")
    one.paints = False
    return one


def rows(on, fields, start=0):
    """-> (which person it is, [one row for each slider]). start: another one, 0: who they are, or somebody by their name if they have a head of the game"""
    words, number = had(on, fields)
    if start and start != number:
        words, number = "", start
    elif not number:
        number = 1 + zlib.crc32(str(fields.get("Tag") or fields.get("TemplateResRef") or "").encode()) % 996
    face = facewords.face_of(words, body_of(fields), number)
    some = [(name, title, low, high, 0 if name in facewords.ONLY_MORE else -facewords.MOST, facewords.MOST, round(100 * getattr(face, name)), part) for name, (title, low, high, part, _) in facewords.MEASURES.items()]
    return number, sorted(some, key=lambda row: PARTS.index(row[-1]))


def words_for(start, values):
    """"face number 12, jaw width +70%": what make_person understands, too"""
    first = {name: re.sub(r" \?|\?", " ", words.split("|")[0]).strip() for name, (*_, words) in facewords.MEASURES.items()}
    return ", ".join([f"face number {start}", *(f"{first[name]} {round(much):+}%" for name, much in values.items() if name in first)])


def look(on, fields, start, values):
    """The fields as they would be. Only our own paint, or what the painter has made of just this face before: it would take twenty seconds for each step of a slider. make_person asks it, once"""
    one = bench(on)
    out, _ = growths.dressed({"face": heads.heard(words_for(start, values), growths.SIZES, growths.wanted_color)["face"]}, {}, fields, (), one)
    on.pictures.files.update(one.files)
    on.files.update(one.files)
    bare = [item for item in fields.get("Equip_ItemList", ()) if getattr(item, "struct_id", 0) != 1]  # under a helmet nobody sees a face
    return dict(fields) | {"Equip_ItemList": bare} | ({"Appearance_Head": int(out["Head"]), "xAppearance_Head": int(out["Head"])} if "Head" in out else {})


def given(fields, start, values):
    return "make_person", {"who": words_for(start, values)}


SLIDERS = shelf.Sliders("face", "creature", "Shape the face", fits, rows, look, given, near=0.27)
