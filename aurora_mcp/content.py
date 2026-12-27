"""Custom content such as the CEP: puts files where the game looks for them, and reports what is there."""
import io
import shutil
import struct
import zipfile
from pathlib import Path

from nwn import gff
from nwn.environ import Alias, resolve_alias

import allowed
import gfftree
from module_check import read_module

FOLDERS = {".hak": Alias.HAK, ".tlk": Alias.TLK, ".bmu": Alias.MUSIC}


def installed():
    out = {}
    for kind, alias in (("hak", Alias.HAK), ("tlk", Alias.TLK)):
        folder = Path(resolve_alias(alias))
        out[kind] = sorted(p.stem for p in folder.glob(f"*.{kind}")) if folder.is_dir() else []
        out[kind + "_folder"] = str(folder)
    erfs = Path(resolve_alias(Alias.HD0)) / "erf"
    out["erf"] = sorted(p.stem for p in erfs.glob("*.erf")) if erfs.is_dir() else []
    return out


def destination(name):
    suffix = Path(name).suffix.lower()
    if Path(name).name.lower() == "dialog.tlk":
        return None  # would replace the game's own text
    if suffix == ".erf":
        return Path(resolve_alias(Alias.HD0)) / "erf"
    return Path(resolve_alias(FOLDERS[suffix])) if suffix in FOLDERS else None


def install(source):
    """Copy .hak/.tlk/.erf/.bmu from a folder, .zip or single file. Never overwrites."""
    source = allowed.opened(source)
    if source.suffix.lower() in (".7z", ".rar"):
        raise ValueError("Extract that archive to a folder first, then give me the folder")
    copied, kept, skipped = [], [], []

    def put(name, opener):
        folder = destination(name)
        if folder is None:
            skipped.append(name)
            return
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / Path(name.replace("\\", "/")).name
        if target.exists():
            kept.append(target.name)
            return
        partial = target.with_name(target.name + ".partial")
        try:
            with opener() as src, partial.open("wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
            partial.rename(target)
        finally:
            partial.unlink(missing_ok=True)
        copied.append(target.name)

    if source.is_dir():
        for path in sorted(p for p in source.rglob("*") if p.is_file()):
            put(path.name, lambda p=path: p.open("rb"))
    elif source.suffix.lower() == ".zip" and source.is_file():
        with zipfile.ZipFile(source) as archive:
            for info in archive.infolist():
                if not info.is_dir():
                    put(info.filename, lambda i=info: archive.open(i))
    elif source.is_file():
        put(source.name, lambda: source.open("rb"))
    else:
        raise ValueError(f"Nothing at {source}")
    return {"copied": copied, "already_there_left_alone": kept, "not_custom_content": skipped[:30]}


def in_module(check):
    """What the saved module says it uses, in priority order (first wins)."""
    info = check.fields("module.ifo")
    haks = [h.get("Mod_Hak", "") for h in info.get("Mod_HakList", [])]
    if not haks and info.get("Mod_Hak"):
        haks = [h for h in info["Mod_Hak"].split(";") if h]
    return haks, info.get("Mod_CustomTlk", "")


def info_written(module, change):
    """Writes the settings of a module that no program has open. change: gets their fields. Everything else in the file stays as it is, byte for byte"""
    before, data = read_module(module), bytearray(module.read_bytes())
    many, keys, places = struct.unpack_from("<I", data, 16)[0], *struct.unpack_from("<2I", data, 24)
    at = next(n for n in range(many) if data[keys + 24 * n:keys + 24 * n + 16].rstrip(b"\0").lower() == b"module" and struct.unpack_from("<H", data, keys + 24 * n + 20)[0] == 2014)
    info, kind = gff.read(io.BytesIO(before["module.ifo"]))
    change(info)
    out = io.BytesIO()
    gfftree.write(out, info, kind)
    struct.pack_into("<2I", data, places + 8 * at, len(data), len(out.getvalue()))
    data += out.getvalue()
    partial = module.with_name(module.name + ".partial")
    try:
        partial.write_bytes(data)
        after = read_module(partial)
        if after.keys() != before.keys() or any(after[n] != before[n] for n in before if n != "module.ifo") or gff.read(io.BytesIO(after["module.ifo"]))[0] != info:
            raise RuntimeError(f"{module.name} did not read back as it was written. Nothing was changed.")
        partial.replace(module)
    finally:
        partial.unlink(missing_ok=True)


def use_haks(module, haks):
    """Writes this list of haks, the highest first, into a module that no program has open"""
    info_written(module, lambda info: info.update(Mod_HakList=gff.List([gff.Struct(8, Mod_Hak=gff.CExoString(name)) for name in haks]), **({"Mod_Hak": gff.CExoString("")} if info.get("Mod_Hak") else {})))


def put_on_top(module, hak):
    """Writes a hak above all others into the list of a module that no program has open. The toolset would build every area and script anew for that,
    which takes minutes in a large module; a hak that only adds new things doesn't need it."""
    names = []

    def change(info):
        old = [str(h["Mod_Hak"]) for h in info.get("Mod_HakList", [])] or [h for h in str(info.get("Mod_Hak", "")).split(";") if h]
        names[:] = [hak, *(h for h in old if h.lower() != hak.lower())]
        info["Mod_HakList"] = gff.List([gff.Struct(8, Mod_Hak=gff.CExoString(name)) for name in names])
    info_written(module, change)
    return names


def use_tlk(module, name):
    """The same for its .tlk"""
    info_written(module, lambda info: info.update(Mod_CustomTlk=gff.CExoString(name)))


def verify(check, haks, tlk=None):
    got, got_tlk = in_module(check)
    have, problems = installed(), []
    if [h.lower() for h in got] != [h.lower() for h in haks]:
        problems.append(f"hak order in the module is {got}")
    if tlk is not None and got_tlk.lower() != tlk.lower().removesuffix(".tlk"):
        problems.append(f"custom tlk in the module is {got_tlk!r}")
    here = {h.lower() for h in have["hak"]}
    missing = [h for h in got if h.lower() not in here]
    if missing:
        problems.append(f"these haks aren't in the hak folder: {missing}")
    if got_tlk and got_tlk.lower() not in {t.lower() for t in have["tlk"]}:
        problems.append(f"{got_tlk}.tlk isn't in the tlk folder")
    return not problems, "; ".join(problems) or f"{len(got)} haks in order, tlk {got_tlk or 'none'}, all files present"
