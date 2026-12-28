"""A module's haks as the folder that NWSync takes them from: whoever joins the server gets them by themselves. A web server hands out the files, and the game's own server tells the address.
latest: the SHA-1 of the newest list. manifests/<sha1>: the list, NSYM. manifests/<sha1>.json: what it is. data/sha1/ab/cd/<sha1>: each file once, packed, NSYC. The names are those of the unpacked bytes"""
import json
import re
import struct
import time
from hashlib import sha1
from pathlib import Path
from typing import NamedTuple

from nwn import compressedbuf, res
from nwn.types import FileMagic

import hakbox
import hakfile
import release

LIST, FILE = b"NSYM", FileMagic("NSYC")
ENTRY, SECOND = struct.Struct("<20sI16sH"), struct.Struct("<I16sH")
LEFT_OUT = ("nss", "ndb", "gic")  # players don't need them: scripts to read, for finding mistakes, comments
MOST, OLD_MOST = 64 * 2**20, 15 * 2**20  # bytes of one file that the game takes, and that it took before version 87
TEXTS = ("2da", "txt", "ini", "set", "mtr", "shd", "gui", "jui", "tml", "sql", "xml", "json")  # what may hold words of somebody


class Made(NamedTuple):
    folder: Path
    hash: str      # of the list: what the server is told
    files: int
    size: int      # bytes, unpacked
    packed: int    # bytes on the web server, of this list only
    fresh: int     # files that weren't there before
    known: list    # good to know, in words


# ---- the list -------------------------------------------------------------------------------
def listed(files):
    """The list as bytes. files: {name: (its SHA-1, its size)}. Sorted as the usual tools do it, so that the same files make the same list"""
    rows = []
    for name, (digest, size) in files.items():
        stem, _, ending = name.lower().rpartition(".")
        if not 0 < len(stem.encode("cp1252")) <= 16:
            raise ValueError(f"{name!r} is no name that the game knows: up to 16 letters")
        rows.append((digest, stem.encode("cp1252"), res.extension_to_restype(ending), size))
    first, second, places = [], [], {}
    for digest, stem, kind, size in sorted(rows):
        if digest in places:  # the same bytes under a second name
            second.append(SECOND.pack(places[digest], stem, kind))
        else:
            places[digest] = len(first)
            first.append(ENTRY.pack(digest, size, stem, kind))
    return LIST + struct.pack("<3I", 3, len(first), len(second)) + b"".join(first) + b"".join(second)


def read_list(data):
    """{name: (its SHA-1, its size)} of such a list. ValueError: it is none, or a part of it is missing"""
    if data[:4] != LIST or len(data) < 16:
        raise ValueError("it is no list of NWSync")
    version, many, more = struct.unpack_from("<3I", data, 4)
    middle = 16 + many * ENTRY.size
    if version != 3 or len(data) != middle + more * SECOND.size:
        raise ValueError("it is damaged, or of another version")

    def called(stem, kind):
        return f"{stem.rstrip(bytes(1)).decode('cp1252')}.{res.restype_to_extension(kind)}"
    first = [*ENTRY.iter_unpack(data[16:middle])]
    out = {called(stem, kind): (digest, size) for digest, size, stem, kind in first}
    for place, stem, kind in SECOND.iter_unpack(data[middle:]):
        if place >= many:
            raise ValueError("it is damaged: a second name belongs to no file")
        out[called(stem, kind)] = first[place][:2]
    return out


def place_of(digest):
    return f"data/sha1/{digest.hex()[:2]}/{digest.hex()[2:4]}/{digest.hex()}"


def unpacked(path):
    """What a file of the folder holds, None if it is missing or damaged"""
    try:
        return compressedbuf.decompress(path.read_bytes(), FILE)
    except Exception:  # noqa: BLE001  zstd has errors of its own, and which one it is doesn't matter
        return None


# ---- what goes in ---------------------------------------------------------------------------
def haks_of(parcel):
    """[(name, path)] of the haks, the first one first. ValueError names what isn't there: whoever joins would lack it"""
    paths = [(hak.lower(), hakbox.hak_path(hak)) for hak in parcel.haks]
    gone = [f"{name}.hak" for name, path in paths if not path.is_file()]
    if parcel.tlk and not release.tlk_path(parcel.tlk).is_file():
        gone.append(f"{parcel.tlk}.tlk")
    if gone:
        raise ValueError(f"The module needs {', '.join(gone)}, and that isn't on this computer, so your friends would lack it. Get it first, or take it out of the module. Nothing was made.")
    return paths


def contents(parcel, own_only=False):
    """(name, bytes, the hak it is from) of each file, the first hak wins, and the .tlk at the end. One after the other: haks can be larger than the memory. own_only: only from haks that were made here"""
    seen = set()
    for name, path in haks_of(parcel):
        mine = not own_only or hakbox.ours(path)
        with path.open("rb") as file:
            for inside, (at, many) in hakfile.places(path, path.stat()).items():
                if inside in seen or inside.rpartition(".")[2] in LEFT_OUT:
                    continue
                seen.add(inside)  # also of a hak that isn't taken: what lies below it doesn't show in the game either
                if mine:
                    file.seek(at)
                    yield inside, file.read(many), f"{name}.hak"
    if parcel.tlk and not own_only and f"{parcel.tlk}.tlk" not in seen:  # the one for women isn't sent: the game would read this one all the same
        yield f"{parcel.tlk}.tlk", release.tlk_path(parcel.tlk).read_bytes(), "the texts"


# ---- the folder -----------------------------------------------------------------------------
def put(path, data):
    """At once or not at all: a web server may hand it out just now"""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    partial.write_bytes(data)
    partial.replace(path)


def begun(folder, notes, **more):
    """The notes about a folder, which counts as ours from now on, also if the writing stops halfway. ValueError: it holds something that isn't from here"""
    known = release.remembered(notes).get(str(folder), {})
    if not known and folder.exists() and any(folder.iterdir()):
        raise ValueError(f"{folder} is there already and wasn't made by this tool. Move it away first. Nothing was made.")
    known = {**known, "ours": True, **more}
    release.remember(notes, folder, known)
    return known


def publish(parcel, folder, notes, address=""):
    """Writes the folder and reads all of it back. Lists from before stay: a server may still name one. notes: a file that remembers what is ours, and the address"""
    haks_of(parcel)
    begun(folder, notes, **({"address": address} if address else {}))
    files, packed, fresh, about, private = {}, {}, 0, [], []
    for name, data, home in contents(parcel):
        if len(data) > MOST:
            raise ValueError(f"{name} in {home} has {len(data) / 2**20:.0f} MB, and the game takes no file over {MOST >> 20} MB this way. Make it smaller. The list was not made anew.")
        if len(data) > OLD_MOST:
            about.append(f"{name} in {home} has {len(data) / 2**20:.0f} MB. Games before version 87 take only {OLD_MOST >> 20} MB")
        if name.rpartition(".")[2] in TEXTS and (found := release.PRIVATE.search(data)):
            private.append(f"{name} in {home}: {found[0].decode('latin1')}")
        digest = sha1(data).digest()
        files[name] = digest, len(data)
        if digest not in packed:
            path = folder / place_of(digest)
            if unpacked(path) != data:
                put(path, compressedbuf.compress(data, FILE))
                fresh += 1
            packed[digest] = path.stat().st_size
    if not files:
        raise ValueError("The haks of this module are empty, so there is nothing to send. No list was made.")
    text = listed(files)
    name, size = sha1(text).hexdigest(), sum(size for _, size in files.values())
    if private:
        about.append(f"Private words that everybody could read: {'; '.join(private[:6])}{' ...' if len(private) > 6 else ''}")
    manifests = folder / "manifests"
    if not (manifests / name).is_file() or (manifests / name).read_bytes() != text or not (manifests / f"{name}.json").is_file():
        put(manifests / name, text)
        put(manifests / f"{name}.json", json.dumps({
            "version": 3, "sha1": name, "hash_tree_depth": 2, "module_name": parcel.title, "description": "", "includes_module_contents": False, "includes_client_contents": True, "total_files": len(files),
            "total_bytes": size, "on_disk_bytes": sum(packed.values()), "created": int(time.time()), "created_with": "Aurora toolset MCP"}, indent=2).encode())
    put(folder / "latest", name.encode())  # last: whoever comes meanwhile gets the list from before, with all its files
    if wrong := faults(folder):
        raise ValueError(f"The folder was written, but reading it back showed mistakes: {'; '.join(wrong[:6])}. Don't put it online.")
    return Made(folder, name, len(files), size, sum(packed.values()), fresh, about)


def newest(folder):
    try:
        return (folder / "latest").read_text("ascii").strip()
    except (OSError, ValueError):
        return ""


def faults(folder):
    """What is wrong with the newest list and its files, each read back and compared with its name. Empty: nothing"""
    name = newest(folder)
    if not re.fullmatch(r"[0-9a-f]{40}", name):
        return ["the file latest is missing, or names no list"]
    try:
        text = (folder / "manifests" / name).read_bytes()
        files = read_list(text)
    except OSError:
        return [f"the list manifests/{name} is missing"]
    except ValueError as wrong:
        return [f"the list manifests/{name}: {wrong}"]
    out, sizes = [f"the list manifests/{name} was changed"] * (sha1(text).hexdigest() != name), {}
    for one, (digest, size) in files.items():
        if digest not in sizes:
            data = unpacked(folder / place_of(digest))
            sizes[digest] = len(data) if data is not None and sha1(data).digest() == digest else None
        if sizes[digest] != size:
            out.append(f"{one} is missing or damaged ({place_of(digest)})")
    return out


def tidy(folder, notes):
    """Takes away the lists before the newest one, and the files that only those named -> ([what is gone, as it is called in the folder], bytes). Whatever else lies there stays"""
    name = newest(folder)
    if not release.remembered(notes).get(str(folder), {}).get("ours"):
        raise ValueError(f"{folder} wasn't made by this tool. Nothing was taken away.")
    if wrong := faults(folder):
        raise ValueError(f"The newest list isn't whole ({'; '.join(wrong[:3])}), so nothing was taken away. Make the folder anew first.")
    needed = {place_of(digest) for digest, _ in read_list((folder / "manifests" / name).read_bytes()).values()}
    old = [path for path in (folder / "manifests").iterdir() if re.fullmatch(r"[0-9a-f]{40}(?:\.json)?", path.name) and path.name[:40] != name]
    old += [path for path in (folder / "data" / "sha1").rglob("*") if re.fullmatch(r"[0-9a-f]{40}", path.name) and path.is_file() and path.relative_to(folder).as_posix() not in needed]
    much = sum(path.stat().st_size for path in old)
    for path in old:
        path.unlink()
    return sorted(path.relative_to(folder).as_posix() for path in old), much


def behind(parcel, folder):
    """The files that are different now: haks or texts were changed since the folder was made"""
    there, now = read_list((folder / "manifests" / newest(folder)).read_bytes()), {name: (sha1(data).digest(), len(data)) for name, data, _ in contents(parcel)}
    return sorted(name for name in {*there, *now} if there.get(name) != now.get(name))


# ---- the second way: single files for the folder development --------------------------------------
def loose(parcel, folder, notes):
    """Writes what is in the module's own haks as single files, for a program such as DeltaPatcher that brings friends each change. What we put there before and is gone goes -> their names"""
    if not any(hakbox.ours(path) for _, path in haks_of(parcel)):
        raise ValueError("None of the module's haks was made with this tool, so there is no work of yours to send in this way. Nothing was made.")
    known = begun(folder, notes)
    before, inside = {*known.get("inside", ())}, []
    for name, data, _ in contents(parcel, own_only=True):
        path = folder / name
        if not path.is_file() or path.read_bytes() != data:
            put(path, data)
        inside.append(name)
        known["inside"] = sorted({*before, *inside})
    for gone in before - {*inside}:
        (folder / gone).unlink(missing_ok=True)
    release.remember(notes, folder, {**known, "inside": sorted(inside)})
    return sorted(inside)
