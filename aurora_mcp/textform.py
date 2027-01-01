"""A file of the game as text, and back: areas, people, talks, the journal and all else that is made of fields. It is the form in which other tools for git keep a module, too (neverwinter.nim and nasher, Moonglow), so
what one of them has written can be read here, and the other way round. Every field has a line of its own, and stands in the order of the file: then git shows what somebody has changed, and nothing else."""
import base64
import io
import json
import math
import re
import struct

from nwn import gff
from nwn.types import FileMagic

import gfftree
import tongues  # noqa: F401  Korean, Chinese and Japanese are read, too
from module_check import load_gff

NOTHING = 0xFFFFFFFF
BYTES = "utf-8"


def short(value):
    """A number of 32 bits with as few digits as say the same: 0.1 and not 0.10000000149011612"""
    same = struct.pack("<f", value)
    return next((few for digits in range(6, 10) if struct.pack("<f", few := float(f"{value:.{digits}g}")) == same), float(value))


def signed(number):
    return number - (1 << 32) if number >= 1 << 31 else number


def shown(value):
    """One field"""
    if isinstance(value, gff.Struct):
        return {"type": "struct", "__struct_id": signed(value.struct_id), "value": fields(value)}
    if isinstance(value, list):
        return {"type": "list", "value": [fields(one) for one in value]}
    kind = value.FIELD_KIND.name.lower()
    if isinstance(value, gff.CExoLocString):
        return {"type": kind, "value": {str(key.to_id()): words for key, words in value.entries.items()} | ({"id": int(value.strref)} if int(value.strref) != NOTHING else {})}
    if isinstance(value, bytes | bytearray):
        return {"type": "void", "value64": base64.b64encode(value).decode("ascii")}
    if isinstance(value, gff.Float):
        value = short(value)
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("a number that is none")  # text has no word for it
        return {"type": kind, "value": value}
    return {"type": kind, "value": str(value) if isinstance(value, str) else float(value) if isinstance(value, float) else int(value)}


def fields(one):
    return {"__struct_id": signed(one.struct_id)} | {name: shown(value) for name, value in one.items()}


def lined(its, deep=0):
    """The text of a struct: one line for each field. As one line for all of it git could only say that something is different, and with one for each bracket it would be five times as long"""
    room, out = "  " * (deep + 1), []
    for name, value in its.items():
        if isinstance(value, dict) and value["type"] == "list" and value["value"]:
            said = '{"type": "list", "value": [\n' + ",\n".join(f"{room}  {lined(one, deep + 2)}" for one in value["value"]) + f"\n{room}]}}"
        elif isinstance(value, dict) and value["type"] == "struct":
            said = f'{{"type": "struct", "__struct_id": {value["__struct_id"]}, "value": {lined(value["value"], deep + 1)}}}'
        else:
            said = json.dumps(value, ensure_ascii=False, allow_nan=False)
        out.append(f"{room}{json.dumps(name)}: {said}")
    return "{\n" + ",\n".join(out) + "\n" + "  " * deep + "}"


NASHERS = re.compile(r'\{\r?\n  "__data_type": "[^"]*"(?:,\r?\n  "[^"]+": \{\r?\n|\r?\n\})')  # how a text of nasher begins
LEFT_OUT = {"IFO ": "Mod_ID", "ARE ": "Version"}  # nasher leaves them out, for they are another one with each save


def sorted_through(its, digits, angle=False):
    """The fields of a struct by their names, and numbers with so many digits behind the point, in all that lies within it, too"""
    if isinstance(its, dict):
        return {name: sorted_through(its[name], digits, angle or name in ("Bearing", "Orientation")) for name in sorted(its, key=str.lower)}
    if isinstance(its, float):
        near = round(its, digits)
        return abs(near) if near == 0 or angle and near == round(-math.pi, digits) else near  # half a turn to the left is one to the right, and there is no zero below zero
    return [sorted_through(one, digits, angle) for one in its] if isinstance(its, list) else its


def of_nasher(its, there):
    """The text as nasher writes it. there: the one that lies there already, or "": what nasher leaves out is only there if somebody has put it there"""
    gone = (name := LEFT_OUT.get(its["__data_type"])) and f'\n  "{name}": ' not in there
    digits = max(4, *(len(one) for one in re.findall(r'"value": -?\d+\.(\d{5,9})\b', there)), 0)  # it can be told to keep more than four
    return json.dumps(sorted_through({field: value for field, value in its.items() if field != "__struct_id" and not (gone and field == name)}, digits), indent=2, ensure_ascii=False, allow_nan=False)


def text(data, there=None):
    """The bytes of such a file -> its text. ValueError if text can't hold all of it: then it stays as it is.
    there: the text that lies there now. If nasher wrote that, this one is in its way, too: in another one git would show every line as a new one. "" for a new file in its way"""
    root, kind = load_gff(data)[:2]
    its = {"__data_type": bytes(kind).decode("ascii")} | fields(root)
    said = lined(its) + "\n"
    if back(said) != written(root, kind):
        raise ValueError("Something in it would not come back")
    return of_nasher(its, there) + "\n" if there == "" or there and NASHERS.match(there) else said


def written(root, kind):
    out = io.BytesIO()
    gfftree.write(out, root, FileMagic(bytes(kind)))  # so a color that somebody writes into such a text, <red>Beware!</red>, is one in the game
    return out.getvalue()


def prepared(one):
    """What others write a little differently, so that the reader of the library takes it: numbers with a sign, bytes, and an empty name"""
    out = {}
    for name, its in one.items():
        if name == "__struct_id":
            out[name] = its % (1 << 32)
        elif name.startswith("__"):
            out[name] = its
        elif its["type"] == "struct":
            out[name] = {"type": "struct", "value": prepared({"__struct_id": its.get("__struct_id", 0)} | its["value"])}
        elif its["type"] == "list":
            out[name] = {"type": "list", "value": [prepared(each) for each in its["value"]]}
        elif its["type"] == "void":
            out[name] = {"type": "void", "value": base64.b64decode(its["value64"]) if "value64" in its else its["value"].encode("latin-1")}
        else:
            out[name] = its
    return out


def back(said):
    """The text -> the bytes of the file. ValueError says what is wrong with it, such as the marks that git leaves where two people have changed the same line"""
    try:
        root, kind = gff.struct_from_json(prepared(json.loads(said)))
        return written(root, kind)
    except json.JSONDecodeError as err:
        line = said.splitlines()[err.lineno - 1] if said else ""
        raise ValueError(f"line {err.lineno}: git has left both ways there (<<<<<<<), and somebody has to choose one" if line.startswith(("<<<<<<<", "=======", ">>>>>>>")) else f"line {err.lineno}: {err.msg}") from None
    except (KeyError, TypeError, AttributeError, OverflowError, struct.error, UnicodeError) as err:
        raise ValueError(f"it isn't a file of the game as text: {type(err).__name__} {err}") from None
