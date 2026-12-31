"""Makes new tilesets with the tile maker in nwntilemaker, and puts their .hak where the game looks for it."""
import json
import re
import shutil
import tempfile
from pathlib import Path

from nwn import erf

import allowed
import content
import foreign
import modelbook
import modelbox
import outside
import ownlooks
import tilebook
import turns

HOME = Path(__file__).resolve().parents[3] / "nwntilemaker"
EXPORT = HOME / "export"
# {what a new tileset may be about: the game's own to compare it with}, the first word that fits. One more is one more entry
NEAR = {"crypt": "tdc01", "tomb": "tdc01", "grave": "tdc01", "dungeon": "tde01", "prison": "tde01", "cave": "tdm01", "cavern": "tdm01", "mine": "tdm01", "sewer": "tds01", "castle": "tic01", "palace": "tic01", "keep": "tic01",
        "drow": "tid01", "steam": "tsw01", "machine": "tsw01", "ruin": "tdr01", "house": "tin01", "inn": "tin01", "tavern": "tin01", "city": "tcn01", "town": "tcn01", "desert": "ttd01", "sand": "ttd01", "forest": "ttf01",
        "wood": "ttf01", "snow": "tts01", "winter": "tts01", "ice": "tti01", "frozen": "tti01", "underdark": "ttu01", "jungle": "ttz01", "island": "ttz01", "beach": "ttz01"}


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
    program = HOME / "tools" / "tileforge.js"
    done = turns.run_there([node, outside.name_of(program), *args], "tile maker", timeout, HOME) if of_linux(node) else turns.run([node, str(program), *args], "tile maker", timeout, HOME)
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


def renamed(value, names):
    """A design with other names of files in it"""
    if isinstance(value, dict):
        return {key: renamed(one, names) for key, one in value.items()}
    if isinstance(value, list):
        return [renamed(one, names) for one in value]
    return names.get(value, value) if isinstance(value, str) else value


def as_glb(design, sources):
    """The tile maker reads .glb, so a model from another program is called one in the design as well -> (design, sources)"""
    names = {}
    for name, source in sources.items():
        if Path(source).suffix.lower() in foreign.ENDS and not name.lower().endswith(".glb"):
            stem, new, n = name[:-len(Path(name).suffix)] if Path(name).suffix else name, "", 1
            while not new or new in sources or new in names.values():  # house.fbx and house.glb are two houses
                new, n = f"{stem}{n if n > 1 else ''}.glb", n + 1
            names[name] = new
    return renamed(design, names), {names.get(name, name): source for name, source in sources.items()}


def make(design, files, repair=True):
    """-> (folder of the tileset, its .hak, what the checks said, its own pictures: [(where, picture, is it on the ground)])"""
    sources = {name: source if ownlooks.OF_GAME.fullmatch(str(source).strip()) else str(allowed.opened(source)) for name, source in (files or {}).items()}
    for path in allowed.named_in(design):
        allowed.opened(path)
    allowed.TEMP.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tileset_", dir=allowed.TEMP) as folder:
        design, sources, said, seen = ownlooks.dressed(*as_glb(design, sources), folder)
        for n, (name, source) in enumerate(sources.items()):
            if source.lower().endswith((".glb", ".gltf", *foreign.ENDS)):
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
    return HOME / "tilesets" / saved["id"], EXPORT / f"{saved['hak']}.hak", "\n".join([*said, run("verify", saved["prefix"]), *filter(None, [compared(HOME / "tilesets" / saved["id"])])]), seen


def compared(folder):
    """How the walls and tiles of the game's nearest tileset are, beside those of a design: a line to judge the new one by, or "" without the game's files"""
    try:
        design = json.loads((folder / "tileset.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    rooms = bool(design.get("interior", True))
    words = re.findall(r"[a-z]+", f"{design.get('name', '')} {design.get('description', '')}".lower())
    for code in [*(code for word in words for name, code in NEAR.items() if word in (name, name + "s")), "tin01" if rooms else "ttr01"]:
        try:
            near = tilebook.load(code)
            if near.interior == rooms and (its := modelbook.walls(near)):
                break
        except (ValueError, OSError):
            continue
    else:
        return ""
    said, high = f"To compare, the nearest of the game, {near.title} ({code}): a usual tile has {its['triangles']} triangles", design.get("geometry", {}).get("wallHeight")
    if its["height"]:
        said += f", its walls are {its['height']:g} m high and {its['thick']:g} m thick"
        if high and not 0.6 < high / its["height"] < 1.7:
            said += f". Yours are {high:g} m high: wanted? If not, geometry wallHeight"
    return said + ". It is a measure and no rule."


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
