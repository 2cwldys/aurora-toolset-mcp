"""What the File window of our own toolset shows: how a module was earlier and what has changed since, the .erf files at hand and what is in them, and what of the module could go into one.
Also a module under another name. Engine."""
import shutil
import time

import allowed
import changes
import content
import copies
import newmodule
import parcel
import worlds
from module_check import read_module

STAMP = "%Y-%m-%d %H:%M:%S"  # what open_module takes for back_to, too
CALLED = {**parcel.PARTS, "nss": "script"}
FEW = 6  # so many names of a kind are told
IN_ORDER = ("are", "utc", "uti", "utp", "utd", "utm", "dlg", "nss")


def named(file, files):
    """The kitchen: how a file of a module is called for people"""
    stem, _, kind = file.rpartition(".")
    return (parcel.title(files[file]) if kind in parcel.PARTS and kind != "dlg" or kind == "are" else "") or stem


def kinds(files):
    """The files that somebody knows as something -> [file], areas first, and each kind by its names"""
    known = [file for file in files if file not in parcel.BOUND and (kind := file.rpartition(".")[2]) in CALLED or file.endswith(".are")]
    place = {kind: n for n, kind in enumerate(IN_ORDER)}
    return sorted(known, key=lambda file: (place.get(file.rpartition(".")[2], len(place)), named(file, files).lower(), file))


def told(some, files):
    """ "2 areas: Hall, Kitchen" for each kind """
    out = {}
    for file in kinds(some):
        out.setdefault("area" if file.endswith(".are") else CALLED[file.rpartition(".")[2]], []).append(named(file, files))
    return [f"{len(names)} {kind}{'s' * (len(names) > 1)}: {', '.join(names[:FEW])}{f' and {len(names) - FEW} more' if len(names) > FEW else ''}" for kind, names in out.items()]


# ---- how it was earlier -----------------------------------------------------------------------------------------------
def earlier(copy, backups):
    """[[the moment, how long ago, MB]] of all backups, the latest first"""
    out = []
    for when, file in copies.kept_of(copy, backups):
        out.append([time.strftime(STAMP, time.localtime(when)), copies.spoken(when).partition("(")[2].rstrip(")"), round(file.stat().st_size / 1e6, 1)])
    return out


def since(moment, copy, backups, now):
    """What has changed since one of them, in lines: that is what goes if somebody returns to it"""
    file = next((file for when, file in copies.kept_of(copy, backups) if time.strftime(STAMP, time.localtime(when)) == moment), None)
    if not file:
        raise ValueError(f"There is no backup of {moment} any more")
    before, now = ({name.lower(): data for name, data in files.items()} for files in (read_module(file), now))
    out = []
    for area in [one for one in kinds(now) if one.endswith(".are")]:
        git = f"{area[:-4]}.git"
        old = (before[area], before[git]) if area in before and git in before else None
        if git not in now or old == (now[area], now[git]):
            continue
        words = [changes.between(old, (now[area], now[git])).words]
        if old and (was := named(area, before)) != named(area, now):
            words.insert(0, f"Called {was} before")
        line = ". ".join(filter(None, words)) or "Something in its settings"
        out.append(f"{named(area, now)}: {line[0].lower()}{line[1:]}")
    new, other, gone = [one for one in now if one not in before], [one for one in now if one in before and before[one] != now[one]], [one for one in before if one not in now]
    for word, those, files in (("New", new, now), ("Changed", other, now), ("Gone", gone, before)):
        out += [f"{word}, {line}" for line in told({one: files[one] for one in those if word == "Gone" or not one.endswith(".are")}, files)]  # the areas of now are told already
    if before.get("module.ifo") != now.get("module.ifo"):
        out.append("The settings of the module")
    return out


# ---- .erf files ---------------------------------------------------------------------------------------------------------
def packs():
    """The .erf files in the game's folder: [[name, MB]]"""
    folder = content.destination("x.erf")
    return {"rows": [[name, round((folder / f"{name}.erf").stat().st_size / 1e6, 2)] for name in content.installed()["erf"]], "folder": str(folder)}


def inside(name):
    """What is in one of them, in lines"""
    path = content.destination("x.erf") / f"{name}.erf"
    if name not in content.installed()["erf"]:
        raise ValueError(f"There is no {path}")
    files = {one.lower(): data for one, data in read_module(path).items()}
    return told(files, files)


def parts(files):
    """What of the module could go into one: [[file, name, kind]]"""
    return [[file, named(file, files), "area" if file.endswith(".are") else CALLED[file.rpartition(".")[2]]] for file in kinds(files)]


# ---- under another name ---------------------------------------------------------------------------------------------------
def under(name, module):
    """All of a saved module once more, as a module of that name -> its path. Never over one that is there"""
    stem = allowed.as_trial(name.strip().removesuffix(".mod").strip())
    if newmodule.KEPT.search(stem) or not stem.strip(" .'") or stem.endswith("_agent"):
        raise ValueError(f"A module can't be called {stem!r}. Letters, digits, spaces, _ and - are fine, such as {newmodule.named(stem.removesuffix('_agent'))!r}")
    if len(stem) > 32:
        raise ValueError(f"{stem!r} is too long for the game: 32 letters at most")
    path = module.with_name(f"{stem}.mod")
    if path.exists() or path.with_name(f"{path.stem}_agent.mod").exists():
        raise ValueError(f"There is a module {path.stem} already, and nothing was written over it. Take another name")
    allowed.opened(path, write=True)
    partial = path.with_name(f"{path.name}.partial")
    try:
        shutil.copyfile(module, partial)
        partial.rename(path)  # Windows refuses if somebody made one meanwhile
    finally:
        partial.unlink(missing_ok=True)
    if (kept := worlds.path_of(module.stem)).is_file() and not (its := worlds.path_of(path.stem)).exists():
        shutil.copyfile(kept, its)  # what they said of their world counts there, too
    return path
