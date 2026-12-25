"""Finished parts of a module as an .erf: an area, somebody or a script by name, with all of the module that belongs to it. The toolset imports such a file by itself: File > Import.
Engine."""
from pathlib import Path

from nwn import erf, gff
from nwn.types import FileMagic

import content
import filenames
import footprint
from module_check import load_gff, read_module

PARTS = {"utc": "creature", "uti": "item", "utp": "thing", "utd": "door", "uts": "sound", "ute": "encounter", "utm": "store", "utt": "trigger", "utw": "waypoint", "dlg": "talk"}
CODE = ("nss", "ncs")
BOUND = ("module.ifo", "repute.fac", "module.jrl", "creaturepalcus.itp")  # belong to one module only


def titles(files):
    """{name in small letters: [files]}: file names, with and without their ending, and what areas and blueprints are called"""
    out = {}
    for name, data in files.items():
        stem, _, kind = name.rpartition(".")
        if name in BOUND or kind in ("itp", "fac", "ifo", "jrl"):
            continue
        said = {name, stem}
        if kind in PARTS or kind == "are":
            fields = load_gff(data)[0]
            whole = " ".join(next(iter(fields[k].entries.values()), "") for k in ("Name", "LocalizedName", "LocName", "FirstName", "LastName") if k in fields and hasattr(fields[k], "entries"))
            said.add(" ".join(whole.lower().split()))
        for one in said - {""}:
            out.setdefault(one, []).append(name)
    return out


def named_in(value):
    """All file names that a file of the toolset speaks of"""
    if isinstance(value, dict):
        for one in value.values():
            yield from named_in(one)
    elif isinstance(value, (list, tuple)):
        for one in value:
            yield from named_in(one)
    elif isinstance(value, gff.ResRef) and str(value):
        yield str(value).lower()


def chosen(names, files):
    """-> {file: bytes} of what is named and all of the module that it speaks of"""
    known, out, wait = titles(files), {}, []
    for name in names:
        hits = known.get(" ".join(str(name).lower().split()))
        if not hits:
            near = sorted(n for n in known if str(name).lower() in n)[:8]
            raise ValueError(f"The module has nothing called {name!r}." + (f" There is: {', '.join(near)}." if near else "") + " Nothing was written.")
        wait += hits
    stems, known = {}, None
    for name in files:
        stems.setdefault(name.rpartition(".")[0], []).append(name)
    while wait:
        name = wait.pop()
        if name in out or name in BOUND:
            continue
        out[name] = files[name]
        stem, _, kind = name.rpartition(".")
        if kind in ("are", "git", "gic"):
            wait += [f"{stem}.{k}" for k in ("are", "git", "gic") if f"{stem}.{k}" in files]
        elif kind in CODE:
            wait += [f"{stem}.{k}" for k in CODE if f"{stem}.{k}" in files]
        if kind == "nss":  # what a script includes, runs and makes
            known = filenames.constants(filenames.code_of(data) for one, data in files.items() if one.endswith(".nss")) if known is None else known
            for _, _, what, one, _ in filenames.ties_of(filenames.code_of(files[name]), known):
                if what in ("script", "blueprint", "conversation"):
                    wait += [n for n in stems.get(one.lower(), ()) if n.rpartition(".")[2] in (*PARTS, *CODE)]
        if kind in (*PARTS, "are", "git"):
            for one in named_in(load_gff(files[name])[0]):
                wait += [n for n in stems.get(one, ()) if n.rpartition(".")[2] in (*PARTS, *CODE)]
    return dict(sorted(out.items()))


def told(files):
    kinds = {}
    for name in files:
        kind = name.rpartition(".")[2]
        kinds.setdefault("area" if kind == "are" else "script" if kind == "nss" else PARTS.get(kind, ""), []).append(name.rpartition(".")[0])
    return "; ".join(f"{kind}{'s' * (len(names) > 1)}: {', '.join(names[:12])}{' ...' if len(names) > 12 else ''}" for kind, names in kinds.items() if kind)


def write(name, names, files, haks=(), folder=None):
    """Writes the .erf -> what to say. One that is there is never replaced"""
    path = (folder or content.destination("x.erf")) / f"{Path(name).stem.lower()}.erf"
    if path.exists():
        raise ValueError(f"{path} is there already. Give another name. Nothing was written.")
    some = chosen(names, files)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    try:
        with partial.open("wb") as handle, erf.Writer(handle, FileMagic(b"ERF ")) as out:
            for file, data in some.items():
                out.add_file_data(file, data)
        if read_module(partial) != some:
            raise RuntimeError(f"{path.name} did not read back as it was written. Nothing was kept.")
        partial.rename(path)
    finally:
        partial.unlink(missing_ok=True)
    return f"Made {path} with {len(some)} files. {told(some)}." + (f" Another module needs these haks for it, too: {', '.join(haks)}." if haks else "") + " There: install_custom_content(\"" + path.name + "\", into_module=True)."


def new_of(path, files):
    """-> ({file: bytes} that the module lacks, [files that it has with other content, which stay as they are])"""
    held = {name: data for name, data in read_module(path).items() if name not in BOUND and name.rpartition(".")[2] in (*PARTS, *CODE, "are", "git", "gic")}
    clash = [name for name, data in held.items() if name in files and not footprint.same(files[name], data)]
    areas = {name.rpartition(".")[0] for name in clash if name.endswith((".are", ".git", ".gic"))}  # half an area is none
    return {name: data for name, data in held.items() if name not in files and not (name.endswith((".are", ".git", ".gic")) and name.rpartition(".")[0] in areas)}, sorted(clash)
