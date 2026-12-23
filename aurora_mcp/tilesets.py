"""Makes new tilesets with the tile maker in nwntilemaker, and puts their .hak where the game looks for it."""
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from nwn import erf

import content

HOME = Path(__file__).resolve().parent.parent / "nwntilemaker"
EXPORT = HOME / "export"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run(*args, timeout=900):
    """The tile maker's answer. ValueError with its own words if it refuses."""
    node = shutil.which("node")
    if not node:
        raise ValueError("The tile maker needs Node.js 22 or later (nodejs.org), and Blender (blender.org). Ask the user to install them, "
                         "then run nwntilemaker\\setup.cmd.")
    if not (HOME / "node_modules" / "zod").is_dir():
        raise ValueError(f"The tile maker isn't set up yet. Ask the user to run {HOME / 'setup.cmd'} once.")
    done = subprocess.run([node, str(HOME / "tools" / "tileforge.js"), *args], cwd=HOME, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
    said = (done.stdout + done.stderr).strip()
    if done.returncode:
        raise ValueError(said or f"The tile maker stopped with code {done.returncode}")
    return said


def make(design, files):
    """-> (folder of the tileset, its .hak, what the checks said)"""
    handle, path = tempfile.mkstemp(suffix=".json", prefix="tileset_")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump({"design": design, "files": {name: str(Path(source).expanduser()) for name, source in (files or {}).items()}}, out)
        saved = json.loads(run("save", path).splitlines()[-1])
    finally:
        Path(path).unlink(missing_ok=True)
    run("build", saved["prefix"], "--fast")
    return HOME / "tilesets" / saved["id"], EXPORT / f"{saved['hak']}.hak", run("verify", saved["prefix"])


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
