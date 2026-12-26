"""Gives finished files to the toolset, instead of clicking them together.

While it runs, the toolset has the open module unpacked in a folder of its own, modules/temp0 or the like. It reads an area from there each time the area is opened, and saving
packs the folder into the module again. So an area that is closed can be replaced there in a moment, whatever is in it. A module that is closed is simply written."""
import io
import os
import struct
from pathlib import Path

from nwn import erf, gff
from nwn.types import FileMagic

from module_check import load_gff, packed, read_module

UNKNOWN = "APart_"  # the colors of single pieces of an armor, see doll.own_dyes. The game has this word in it, and nwtoolset.exe hasn't: it leaves these fields out of all that it writes


def there(folder):
    """{name in small letters: its path} of what lies in a folder"""
    try:
        return {one.name.lower(): one for one in Path(folder).iterdir() if one.is_file()}
    except OSError:
        return {}


def folder_of(module, files):
    """The folder in which the toolset has a module unpacked, or None. files: {name: bytes} of the module as it is saved. The newest one that belongs to it: a toolset
    that was closed leaves its folder behind"""
    known, found = load_gff(files["module.ifo"])[0].get("Mod_ID"), []
    for folder in Path(module).parent.glob("temp*"):
        inside = there(folder)
        try:
            info = load_gff(inside["module.ifo"].read_bytes())[0]
            if info.get("Mod_ID") == known and {n.lower() for n in files if n.endswith(".are")} <= inside.keys():
                state = folder.stat()
                found.append((getattr(state, "st_birthtime_ns", state.st_ctime_ns), folder))
        except (KeyError, OSError, ValueError, struct.error):  # one of a toolset that was cut off may be broken
            continue
    return max(found, default=(0, None))[1]


def loose(module, files):
    """{name: bytes} of what the toolset has in that folder, and the saved module has not, or not like that: blueprints in a module without an area, which it can't save"""
    if not (folder := folder_of(module, files)):
        return {}
    return {name: data for name, path in there(folder).items() if (data := path.read_bytes()) != files.get(name)}


def put(folder, files):
    """Writes files into it, each under the name that it has there already"""
    inside = there(folder)
    for name, data in files.items():
        file = inside.get(name.lower(), Path(folder) / name)
        if name.lower() in inside:
            os.chmod(file, 0o666)
        file.write_bytes(data)


def armors(tree):
    """All that has the pieces of an armor in the tree of an area: what people wear and carry, what shops sell, what lies in chests"""
    for value in tree.values():
        for one in value if isinstance(value, list) else ():
            if isinstance(one, dict):
                yield from (one,) if "ArmorPart_Torso" in one else ()
                yield from armors(one)


def left_out(before, after):
    """{name: bytes} of what goes back into a module that the toolset has just saved: a blueprint gets the colors of its single pieces that it had before, and a copy that somebody wears, carries or sells gets
    those of its blueprint, as far as the piece is still the same one. before, after: {name: bytes}"""
    own, word = lambda one: {key: value for key, value in one.items() if key.startswith(UNKNOWN)}, UNKNOWN.encode()
    out, prints = {}, {}
    for name, data in after.items():
        if name.endswith(".uti") and (word in data or word in before.get(name, b"")):
            fields, kind = load_gff(data)
            if not own(fields):
                fields.update(own(load_gff(before.get(name, data))[0]))
                out[name] = packed(fields, kind)
            prints[name[:-4]] = fields
    for name, data in after.items() if prints else ():
        if not name.endswith(".git") or not any(code.encode() in data for code in prints):  # most areas have none of them
            continue
        import doll  # knows which number is which piece. It is large, and hardly any module needs this
        (root, kind), touched = load_gff(data), False
        for one in armors(root):
            its = prints.get(str(one.get("TemplateResRef", "")).lower(), {})
            same = {f"{UNKNOWN}{n}_": one.get(f"ArmorPart_{piece}") == its.get(f"ArmorPart_{piece}") for n, piece in enumerate(doll.PLACES)} if its and not own(one) else {}
            if lost := {key: value for key, value in own(its).items() if same.get(key[:key.index("Col_")])}:
                one.update(lost)
                touched = True
        if touched:
            out[name] = packed(root, kind)
    return out


def into_module(module, files, start=None, gone=()):
    """Writes files into a module that no program has open: new areas are entered into its list. start: (area, x, y, z, east, north), where players begin and which way they
    look. gone: names that go out of it. Nothing else changes"""
    before = read_module(module)
    info, kind = load_gff({**before, **files}["module.ifo"])
    areas = [str(one["Area_Name"]).lower() for one in info.get("Mod_Area_list", [])]
    new = [name[:-4] for name in files if name.endswith(".are") and name[:-4].lower() not in areas]
    info["Mod_Area_list"] = gff.List([*info.get("Mod_Area_list", []), *(gff.Struct(6, Area_Name=gff.ResRef(area)) for area in new)])
    if start:
        info["Mod_Entry_Area"] = gff.ResRef(start[0])
        for name, value in zip(("X", "Y", "Z", "Dir_X", "Dir_Y"), start[1:]):
            info[f"Mod_Entry_{name}"] = gff.Float(value)
    out = io.BytesIO()
    gff.write(out, info, kind)
    after = {**{name: data for name, data in before.items() if name.lower() not in {*(n.lower() for n in files), *gone}}, **files, "module.ifo": out.getvalue()}
    partial = Path(module).with_name(f"{Path(module).name}.partial")
    try:
        with partial.open("wb") as handle, erf.Writer(handle, FileMagic(b"MOD ")) as pack:
            for name, data in after.items():
                pack.add_file_data(name, data)
        if read_module(partial) != after:
            raise RuntimeError(f"{Path(module).name} did not read back as it was written. Nothing was changed.")
        partial.replace(module)
    finally:
        partial.unlink(missing_ok=True)
