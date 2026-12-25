"""Makes new tilesets with the tile maker in nwntilemaker, and puts their .hak where the game looks for it."""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from nwn import erf

import allowed
import content
import outside

HOME = Path(__file__).resolve().parent.parent / "nwntilemaker"
EXPORT = HOME / "export"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def node_there():
    """Node.js. On Linux it is the one of Linux, with a Blender of Linux, although this server runs through Wine"""
    return outside.here() and outside.which("node", "nodejs") or shutil.which("node")


def of_linux(program):
    return outside.here() and str(program).startswith("/")


def run(*args, timeout=900):
    """The tile maker's answer. ValueError with its own words if it refuses."""
    node = node_there()
    if not node:
        raise ValueError("The tile maker needs Node.js 22 or later (nodejs.org), and Blender (blender.org). Ask the user to install them, "
                         f"then run {outside.script('nwntilemaker/setup')}.")
    if not (HOME / "node_modules" / "zod").is_dir():
        raise ValueError(f"The tile maker isn't set up yet. Ask the user to run {outside.script('nwntilemaker/setup')} once.")
    done = outside.run([node, outside.name_of(HOME / "tools" / "tileforge.js"), *args], timeout, HOME) if of_linux(node) else subprocess.run([node, str(HOME / "tools" / "tileforge.js"), *args], cwd=HOME, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
    said = (done.stdout + done.stderr).strip()
    if done.returncode:
        raise ValueError(said or f"The tile maker stopped with code {done.returncode}")
    return said


def indoors(design):
    """Whether a design is for rooms: as it says, else as the tileset it changes, else as the tile maker starts"""
    if "interior" in design:
        return bool(design["interior"])
    old = next((HOME / "tilesets").glob(f"{design['prefix']}_*/tileset.json"), None) if re.fullmatch(r"[a-z0-9]{5}", str(design.get("prefix"))) else None
    return json.loads(old.read_text(encoding="utf-8")).get("interior", True) if old else True


def make(design, files, repair=True):
    """-> (folder of the tileset, its .hak, what the checks said)"""
    import modelbox  # it builds on this module
    sources, said = {name: str(allowed.opened(source)) for name, source in (files or {}).items()}, []
    for path in allowed.named_in(design):
        allowed.opened(path)
    allowed.TEMP.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tileset_", dir=allowed.TEMP) as folder:
        for n, (name, source) in enumerate(sources.items()):
            if source.lower().endswith((".glb", ".gltf")):
                target = Path(folder) / f"{n}.glb"
                written, told = modelbox.for_tiles(source, target, repair, indoors(design))
                said += [f"{name}: {line}" for line in told]
                if written:
                    sources[name] = str(target)
        path = Path(folder) / "design.json"
        name = outside.name_of if of_linux(node_there()) else str
        path.write_text(json.dumps({"design": design, "files": {key: name(source) for key, source in sources.items()}}), encoding="utf-8")
        saved = json.loads(run("save", name(path)).splitlines()[-1])
    run("build", saved["prefix"], "--fast")
    return HOME / "tilesets" / saved["id"], EXPORT / f"{saved['hak']}.hak", "\n".join([*said, run("verify", saved["prefix"])])


def pictures(folder):
    """The previews worth looking at: each building from the front, then the ground."""
    found = sorted((folder / "out").glob("preview_feature*a.jpg"))
    more = [folder / "out" / f"preview_{name}.jpg" for name in ("streets", "heights", "demo_layout")]
    return (found[:4] + [p for p in more if p.is_file()])[:5]


def tileset_in(hak):
    """The names of the .set files in a hak"""
    with hak.open("rb") as file:
        return {name.lower() for name in erf.Reader(file).filenames if name.lower().endswith(".set")}


def install(name):
    """Copy a finished tileset to the game's hak folder. A file of that name is replaced only if it is the same tileset. 
    -> hak name, name of its .set, was anything copied"""
    name = name.lower().removesuffix(".hak")
    if not re.fullmatch(r"[a-z0-9_]{1,16}", name) or not (EXPORT / f"{name}.hak").is_file():
        ready = ", ".join(sorted(p.stem for p in EXPORT.glob("*.hak"))) or "none"
        raise ValueError(f"There is no finished tileset {name!r}. Finished: {ready}. Make one with make_tileset.")
    source, target = EXPORT / f"{name}.hak", content.destination("x.hak") / f"{name}.hak"
    prefix = min(tileset_in(source)).removesuffix(".set")
    try:
        there = target.read_bytes()
    except FileNotFoundError:
        there = None
    if there == source.read_bytes():
        return name, prefix, False
    if there is not None and tileset_in(target) != {f"{prefix}.set"}:
        raise ValueError(f"{target} is something else with the same name, so it was left alone. Give the tileset another \"hak\" name.")
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    try:
        shutil.copyfile(source, partial)
        partial.replace(target)
    except PermissionError:
        raise ValueError(f"{target.name} is in use. close_toolset, then use_tileset again after open_module.") from None
    finally:
        partial.unlink(missing_ok=True)
    return name, prefix, True
