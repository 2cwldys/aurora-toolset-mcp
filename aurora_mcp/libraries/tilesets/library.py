"""Tilesets: what this library brings along"""
import functools
from typing import Any, NotRequired, TypedDict

from mcp.server.mcpserver import Image

import hakbox
import hardplaces
import landwords
import ownlooks
import tilebook
import tilemix
import tilesense
import tilesets
import tryout
from shelf import Library, bench

here = Library(__file__, "1.0", "a new tileset from nothing, one based on an existing one, or changes to one; buildings set into cliffs, castles, walls and shores",
               words=r"\b(?:tile ?sets?|in(?:to)? (?:a|the) (?:cliff|castle wall|city wall|mountain|hillside|water)|blend\w*)\b",
               parts=[["a tileset of its own", landwords.ASKED, "make_tileset(design=\"ALL the user's words for it\"), use_tileset(name as it says), then new_area(tileset = the code it says)", "make_tileset change_tileset"]],
               traps={"make_tileset": "design = ALL the user's words for the land, its ground, walls, roads and buildings, as one text, and nothing of your own. LEFT OUT = a new tileset can't have that: say so, go on. Then use_tileset, then new_area with its code."},
               needs=("pictures", "things"),
               tries=[("make a new tileset of a snowy town with walls of blue ice, a road of dark cobbles and stone cottages with slate roofs, and an area with it where a cottage stands", {
                   "a tileset of its own": lambda old, new: landwords.in_use(new), "an area with it": lambda old, new: bool(new.areas)})])
tilebook.ABOUT.append(tilemix.grounds_named)


def with_own(hak):
    """The haks of the module, and before them this one of ours, also while the module doesn't use it yet: one change after the other goes into it, and the toolset builds the module once for all"""
    own, haks = hakbox.hak_path(hak), bench.module_haks()
    return [own.stem, *haks] if own.is_file() and hakbox.ours(own) and own.stem not in [h.lower() for h in haks] else haks


def seen(tool, /, **values):
    """For preview: the buildings that are new in the tileset, or some of it if none is"""
    with bench.only_tried() as files:
        answer = globals()[tool](**values)
    text, on = (answer if isinstance(answer, str) else answer[0]).splitlines(), bench.stage_for(files)
    made, some = tryout.new_places(on, files, bench.tileset_by(values["base"], with_own(values["hak"])), values.get("name", ""))
    return on.buildings(made.file, made.title, made, some, state="preview", number=bench.next_preview()), made.title, text


# from: the tileset to take buildings from: one made with make_tileset (its hak name), an installed hak, or one of the game (its code).
# what: names as describe_tileset gives them, all if left out. ground: {ground there: ground here}, if the base lacks that kind.
# blend: false keeps the building's own pictures, {picture: other picture or null} decides for single ones.
Added = TypedDict("Added", {"from": str, "what": NotRequired[list[str]], "ground": NotRequired[dict[str, str]],
                          "blend": NotRequired[bool | dict[str, str | None]]})


@here.tool(sees=functools.partial(seen, "change_tileset"), in_hak=True, whole=True)
def change_tileset(base: str, hak: str, add: list[Added] | None = None, hide: list[str] | None = None, code: str | None = None,
                   title: str | None = None, pictures: dict[str, str | list[float]] | None = None):
    """A tileset based on an existing one, or changes to an existing one, in a hak of your own; read guide('tilesets') and guide('change_tileset') first. add:
    buildings from other tilesets. hide: buildings to take out of the palette. pictures: a new look for the ground. With code (3 to 8 letters and digits) and title
    it becomes a new tileset, else the base gets the change, in this module only. Then add_haks([hak], on_top=True).

    add: [{"from": "village_green", "what": ["Cottage"], "ground": {"Floor": "Grass"}}]. pictures: {"ttr01_grass02": [1.3, 0.8, 0.4]} to tint it red, green, blue, or a
    picture file. code: such as "myr01". from is a hak made with make_tileset, an installed hak, or a tileset's code; without what it adds all; ground only if the base has no such ground.
    Buildings from the tile maker get the ground around them and the base's own roofs, plaster, brick, stone and wood, so that they look like its houses;
    "blend": false keeps their own look, and "blend": {"ztf10_m5": "ttr01_roof02", "ztf10_m1": null} decides for single pictures (the answer names them).
    If the base itself gets the change, its areas stay as they are and can use the new buildings."""
    haks = with_own(hak)
    found = bench.tileset_by(base, haks)
    files, notes, code = tilemix.mix(found.file, add or [], hide or [], code, title, haks, pictures)
    if (trying := bench.trying()) is not None:
        trying.update(files)
        return "\n".join(notes)
    path, fresh = hakbox.write(hak, files, backups=bench.data / "backups")
    made = tilebook.load(code, [path.stem, *bench.module_haks()])
    new = [e for e in made.entries if e["group"] >= len(found.groups)] if len(made.groups) > len(found.groups) else []
    text = (f"{'Made' if fresh else 'Changed'} {path} with tileset {code}, {made.title}: {len(made.tiles)} tiles, {len(made.entries)} buildings.\n"
            + "\n".join(notes) + bench.after_hak(path))
    return [text, bench.picture(tilesense.building_sheet(made, new))] if new and not bench.hurried() else text


@here.tool(looks=True)
def study_places(tileset: str, place: str | None = None, wide: int = 1, front: int = 0, behind: int = 0):
    """A tileset's difficult places, for build_into: in a cliff, against a castle or city wall, at or in the water, over a road or bridge.
    Without place: every kind it has. With place, such as "cliff", "Goodcastle", "Water beside Grass" or the number of a tile: its heights, its steep face or wall,
    and a .glb of it to model the building around in Blender.

    It also names the pictures there and of the tileset's houses, and shows how it looks. wide: so many tiles side by side; front, behind: rows of open ground
    before and after it."""
    found = bench.tileset_by(tileset)
    if not place:
        every = hardplaces.places(found)
        single = {p.name: p for p in reversed(every)}
        return [f"{found.title} ({found.file}): kinds of places, with a tile of each:\n" + "; ".join(f"{p.name} ({p.tiles[0][0]})" for p in every if single[p.name] is p),
                bench.picture(tilesense.tile_sheet(found, [p.tiles[0][0] for p in every if single[p.name] is p][:36]))]
    ground = hardplaces.Ground(found, place, wide, front, behind)
    (bench.data / "for_blender").mkdir(parents=True, exist_ok=True)
    path, parts = bench.data / "for_blender" / f"{found.file}_place_{ground.tiles[0][2]}.glb", ground.parts()
    hardplaces.glb.write(path, parts)
    others = f" Other tiles of this kind: {', '.join(str(n) for n, _ in ground.place.tiles[1:9])}." if len(ground.place.tiles) > 1 else ""
    houses = ", ".join(f"game:{name}" for _, name in hardplaces.worn(found)[:14])
    return [f"{ground.place.name} in {found.title}, tile {ground.place.tiles[0][0] if not place.strip().isdigit() else place}.{others}\n{hardplaces.measured(ground)}\n"
            + (f"The houses of this tileset are made of: {houses}\n" if houses else "") +
            f"Written: {path}. In Blender: file import, then model around it, and leave its objects place_... as they are.",
            bench.picture(hardplaces.stacked([hardplaces.views(parts, ground.floor()), hardplaces.swatches(found)]))]


# x, y, z: the middle of its sill, in meters from the middle of the place. looks: front, back, left, right, or degrees
Doorway = TypedDict("Doorway", {"x": float, "y": float, "z": NotRequired[float], "looks": NotRequired[str | float]})


@here.tool(sees=functools.partial(seen, "build_into"), in_hak=True, whole=True)
def build_into(base: str, hak: str, name: str, place: str, model: str, wide: int = 1, front: int = 0, behind: int = 0, doors: list[Doorway] | None = None,
               at: tuple[float, float, float] = (0, 0, 0), turn: float = 0, foundation: bool | str = True, keep_all: bool = False, code: str | None = None,
               title: str | None = None, repair: bool = True):
    """Set a building into a difficult place of a tileset (cliff, castle wall, water) as a new building of it in your hak; first
    study_places, guide('tilesets') and guide('build_into'). model: a .glb, .fbx or .obj modeled around the place, or a model of the game; at and turn (degrees) move it.
    place, wide, front, behind as in study_places. Then add_haks([hak], on_top=True), and
    where_fits and place like any building.

    Objects of the .glb with these names are help and not seen: "door..." a thin box where the game's door stands; "cut..." a box in which the rock, wall or
    ground is taken away; "walk_wood...", "walk_stone..." a floor, ramp or steps people walk on; "block..." where nobody gets through.
    Where the ground falls away under the walls a foundation goes down to it (foundation: false, or a picture's name). Faults of the model are repaired. The
    answer checks doors and paths. The same name again renews it. code and title: a new tileset, else the base gets it in this module only.
    The picture in the answer shows green where people can walk."""
    haks = with_own(hak)
    found = bench.tileset_by(base, haks)
    files, notes, code, sheet = hardplaces.build(found.file, name, place, model, wide, front, behind, at, turn, doors, foundation, keep_all, code, title, haks, repair)
    if (trying := bench.trying()) is not None:
        trying.update(files)
        return "\n".join(notes)
    path, fresh = hakbox.write(hak, files, backups=bench.data / "backups")
    return [f"{'Made' if fresh else 'Changed'} {path}, tileset {code}.\n" + "\n".join(notes) + bench.after_hak(path), *([bench.picture(sheet)] if sheet else [])]


@here.tool(whole=True)
def make_tileset(design: dict[str, Any] | str, files: dict[str, str] | None = None, repair: bool = True):
    """A new tileset, from a sentence. It is checked and shown. Then use_tileset.

    design="a snowy town with walls of blue ice, a road of dark cobbles, stone cottages with slate roofs, and cliffs": ALL the user's words for it, and ground, walls, roads and buildings are made of them.
    Or a design of your own, its tileset.json, after guide('tilesets') and guide('make_tileset'); {"words": "a snowy town ..", "name": ..} is both. What you leave out comes from a neutral starter, or
    from the tileset with the same prefix. Example: {"name": "Red Desert", "description": "Sand and ruins", "interior": false, "floorSurface": "Sand", "textures": {"floor": "cobbles.png",
    "wall": "game:tcn01_brick03"}, "features": [{"name": "House", "size": [1, 1], "parts": [{"shape": "model", "file": "art/house.glb"}], "doors": [{"part": 0, "side": "S"}]}]}.
    files: models and pictures to use, {"art/house.glb": "house.glb"} (.fbx and .obj, too). Their faults are repaired."""
    told, ours = "", set()
    if isinstance(design, str) or design.get("words"):
        words, more = (design, {}) if isinstance(design, str) else (design["words"], {key: value for key, value in design.items() if key != "words"})
        design, its, heard, left = landwords.design_of(words, landwords.room(), tilesets.HOME / "tilesets", bench.module_haks())
        ours = its.keys() - (files or {}).keys()
        design, files = {**design, **more}, {**its, **(files or {})}
        told = "\n".join([*heard, *(f"LEFT OUT: {line}" for line in left), ""])
    folder, hak, checks, own = tilesets.make(design, files, repair)
    checks = "\n".join(line for line in checks.splitlines() if not ("Repaired:" in line and line.split(":")[0] in ours))  # of their own pieces they want to know it, not of ours
    return [f"Made {hak.stem} (tileset {folder.name[:5]}), {hak}\n{told}{checks}\n{'Then' if bench.hurried() else 'Look at the pictures, then'} use_tileset({hak.stem!r}).",
            *(() if bench.hurried() else [*([bench.picture(ownlooks.sheet(own))] if own else []), *(Image(data=path.read_bytes(), format="jpeg") for path in tilesets.pictures(folder))])]


@here.tool(whole=True, doing="Puts the tileset {name} into the module")
def use_tileset(name: str) -> str:
    """Put a finished tileset into the module: copies its .hak to the game's hak folder, adds it to the module, saves and checks. The
    toolset then builds the whole module again, which can take minutes. After that new_area can use it."""
    hak, prefix, new = tilesets.install(name)
    added = bench.jobs().add_haks([hak])
    if new and not added:
        return f"{hak}.hak was renewed, but the open module still shows the old one. close_toolset, then open_module, to see the new one."
    return f"{hak} is in the module and saved. Make an area with it: new_area(.., tileset={prefix!r}, ..)" if added else "The module uses it already"
