"""What a library lets people set with sliders in our own toolset, while they see how it looks: somebody's face. The library says which measures there are, how it looks with them, and what an agent would call for the
same, see shelf.Sliders. So whoever pulls at a slider and whoever says "jaw +70%" get the same head. Engine"""
import json

import creatures
import shelf
from module_check import load_gff

LISTS = {"creature": "Creature List"}
ENDS = {"utc": "creature"}


def meant(key, files):
    """-> (its kind, its fields, the name by which a tool finds it) of a KEY of panels.py: "blueprint:marta.utc" or "thing:inn/creature/2", or None"""
    kind, _, code = key.partition(":")
    if kind == "blueprint" and code[-3:] in ENDS and code in files:
        return ENDS[code[-3:]], load_gff(files[code])[0], code[:-4]
    if kind == "thing":
        area, its, n = code.split("/")
        rows = load_gff(files[f"{area}.git"])[0].get(LISTS.get(its), ()) if f"{area}.git" in files else ()
        if int(n) < len(rows):
            return its, dict(rows[int(n)]), str(rows[int(n)].get("TemplateResRef") or "").lower()
    return None


def named(name):
    if not (one := next((one for one in shelf.SLIDERS if one.name == name), None)):
        raise ValueError(f"No library has sliders for {name}")
    return one


def beside(kind, fields, haks):
    """[{name, title}] of what can be set like that on this one, for the form of it"""
    return [{"name": one.name, "title": one.title} for one in shelf.SLIDERS if one.kind == kind and one.fits(fields, haks)]


def its(name, key, on):
    one, found = named(name), meant(key, on.own)
    if not found or found[0] != one.kind or not one.fits(found[1], on.haks):
        raise ValueError(f"{key} has no {name} that can be set with sliders")
    return one, *found[1:]


def asked(name, key, on, start=0):
    """What the page needs: the sliders and how they stand. start: another one to begin with, such as another person. on: a scenes.Stage"""
    one, fields, _ = its(name, key, on)
    start, rows = one.rows(on, fields, start)
    return {"title": one.title, "who": creatures.called(fields), "start": start, "near": one.near,
            "rows": [dict(zip(("name", "title", "low", "high", "least", "most", "now", "part"), row)) for row in rows]}


def shown(on, code):
    """The scenes.Piece of "face/{...}": somebody with what the sliders say, before anything is made"""
    name, _, told = code.partition("/")
    told = json.loads(told)
    one, fields, _ = its(name, told["of"], on)
    fields = one.look(on, fields, told["start"], told["set"])
    return on.creature(fields, creatures.called(fields))


def call(name, key, on, start, values):
    """What an agent would call for it"""
    one, fields, code = its(name, key, on)
    tool, given = one.given(fields, start, values)
    return {"tool": tool, "given": {**given, "name": code}}
