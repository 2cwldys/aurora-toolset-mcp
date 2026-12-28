"""Finished parts of a module as an .erf: an area, somebody or a script by name, with all of the module that belongs to it. The toolset imports such a file by itself: File > Import.
Engine."""
import re
from pathlib import Path

from nwn import erf, gff
from nwn.types import FileMagic

import content
import filenames
import module_check
import palette
from module_check import load_gff, read_module

PARTS = {"utc": "creature", "uti": "item", "utp": "thing", "utd": "door", "uts": "sound", "ute": "encounter", "utm": "store", "utt": "trigger", "utw": "waypoint", "dlg": "talk", "jui": "window"}
CODE = ("nss", "ncs")
BOUND = ("module.ifo", "repute.fac", "module.jrl", "creaturepalcus.itp")  # belong to one module only


def title(data):
    """What an area or a blueprint is called, as people see it"""
    if data[4:8] != b"V3.2":  # a window of the module's own, which is text
        return filenames.of_window(data)
    fields = load_gff(data)[0]
    return " ".join(filter(None, (palette.spoken(fields.get(k)) for k in ("Name", "LocalizedName", "LocName", "FirstName", "LastName"))))


def titles(files):
    """{name in small letters: [files]}: file names, with and without their ending, and what areas and blueprints are called"""
    out = {}
    for name, data in files.items():
        stem, _, kind = name.rpartition(".")
        if name in BOUND or kind in ("itp", "fac", "ifo", "jrl"):
            continue
        said = {name, stem}
        if kind in PARTS or kind == "are":
            said.add(title(data).lower())
        for one in said - {""}:
            out.setdefault(one, []).append(name)
    return out


def named_in(value):
    """All file names that a file of the toolset speaks of"""
    if isinstance(value, dict):
        yield from (name for _, name, _ in module_check.named_in(value.get("VarTable") or ()))
        for one in value.values():
            yield from named_in(one)
    elif isinstance(value, (list, tuple)):
        for one in value:
            yield from named_in(one)
    elif isinstance(value, gff.ResRef) and str(value):
        yield str(value).lower()


def strings_in(compiled):
    """The texts in a compiled script -> {text: [where each begins]}: the script that it was written from may be gone"""
    out = {}
    for hit in re.finditer(rb"\x04\x05", compiled):  # "a text follows", then how long it is
        long, at = int.from_bytes(compiled[hit.end():hit.end() + 2], "big"), hit.end() + 2
        if 0 < long <= len(compiled) - at and (text := compiled[at:at + long].decode("cp1252", "replace")).isprintable():
            out.setdefault(text, []).append(at)
    return out


class Named:
    """What the files of a module speak of, also in scripts"""
    def __init__(self, files):
        self.files, self.known, self.stems = files, None, {}
        for name in files:
            self.stems.setdefault(name.rpartition(".")[0], []).append(name)

    def ties(self, name):
        """As filenames.ties_of, for a script that has its text"""
        if self.known is None:  # texts with a name are often written in another file than they are used in
            self.known = filenames.constants(filenames.code_of(data) for one, data in self.files.items() if one.endswith(".nss"))
        return filenames.ties_of(filenames.code_of(self.files[name]), self.known)

    def by(self, name):
        """[(name in small letters, how it is spoken of)] of all other files that this one means"""
        stem, _, kind = name.rpartition(".")
        if kind == "nss":
            return [(one.lower(), how) for _, how, sort, one, _ in self.ties(name) if sort in ("script", "blueprint", "conversation")]
        if kind == "jui":
            return [(one, how) for how, sort, one in filenames.in_window(self.files[name]) if sort != "picture"]
        if kind == "ncs":
            return [] if f"{stem}.nss" in self.files else [(one.lower(), "") for one in strings_in(self.files[name])]
        return [(one, "") for one in named_in(load_gff(self.files[name])[0])]


def chosen(names, files, open_=None):
    """-> {file: bytes} of what is named and all of the module that it speaks of. open_: a list for names in scripts that are only whole when they run: [(script, "begins...", how)]"""
    known, out, wait = titles(files), {}, []
    for name in names:
        hits = known.get(" ".join(str(name).lower().split()))
        if not hits:
            near = sorted(n for n in known if str(name).lower() in n)[:8]
            raise ValueError(f"The module has nothing called {name!r}." + (f" There is: {', '.join(near)}." if near else "") + " Nothing was written.")
        wait += hits
    speaks = Named(files)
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
        if kind in (*PARTS, *CODE, "are", "git"):
            for one, how in speaks.by(name):
                wait += [n for n in speaks.stems.get(one, ()) if n.rpartition(".")[2] in (*PARTS, *CODE)]
                if one.endswith("...") and open_ is not None:
                    open_.append((stem, one, how))
    return dict(sorted(out.items()))


def told(files):
    kinds = {}
    for name in files:
        kind = name.rpartition(".")[2]
        kinds.setdefault("area" if kind == "are" else "script" if kind == "nss" else PARTS.get(kind, ""), []).append(name.rpartition(".")[0])
    return "; ".join(f"{kind}{'s' * (len(names) > 1)}: {', '.join(names[:12])}{' ...' if len(names) > 12 else ''}" for kind, names in kinds.items() if kind)


def unsure(open_):
    """A line about the names that nobody can follow"""
    said = list(dict.fromkeys(f"{script} {how} {one}" for script, one, how in open_))
    return f" LOOK, scripts put these names together only when they run, so what they mean may be missing: {'; '.join(said[:6])}{f' and {len(said) - 6} more' if len(said) > 6 else ''}." if said else ""


def write(name, names, files, haks=(), folder=None):
    """Writes the .erf -> what to say. One that is there is never replaced"""
    path = (folder or content.destination("x.erf")) / f"{Path(name).stem.lower()}.erf"
    if path.exists():
        raise ValueError(f"{path} is there already. Give another name. Nothing was written.")
    open_ = []
    some = chosen(names, files, open_)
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
    return f"Made {path} with {len(some)} files. {told(some)}." + unsure(open_) + (f" Another module needs these haks for it, too: {', '.join(haks)}." if haks else "") + " There: install_custom_content(\"" + path.name + "\", into_module=True)."
