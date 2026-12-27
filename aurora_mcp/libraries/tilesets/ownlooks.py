"""Somebody's own pictures as the floor, the walls and the roads of a tileset: painted, a photo, or one of the game's. They come into the tile maker without a seam"""
import re
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageDraw, ImageFont

import allowed
import gamepictures
import surfaces
from terrain import found_file

OF_GAME = re.compile(r"game:\s*(\w{1,16})", re.I)
KEPT = "as_it_is"  # in a texture: nothing is done to its picture


class Look(NamedTuple):
    label: str       # as a person finds it in the design: "textures.floor", "crossers.Road"
    texture: dict    # what the design says of it, a copy that may be changed
    key: str         # the end of the name of its picture
    ground: bool     # it lies on the ground, and the ground turns with its tiles


def looks(design):
    """Every texture in a design -> (a design whose textures may be changed, [Look]). A name alone, "game:tcn01_cobb03" or "walls.png", is a picture"""
    design, out = dict(design), []
    whole = lambda said: {"file": said} if isinstance(said, str) else dict(said) if isinstance(said, dict) else said
    if isinstance(design.get("textures"), dict):
        design["textures"] = {key: whole(said) for key, said in design["textures"].items()}
        out += [Look(f"textures.{key}", said, key, key == "floor") for key, said in design["textures"].items() if isinstance(said, dict)]
    for kind, short in (("crossers", "road"), ("terrains", "ground")):
        if isinstance(design.get(kind), list):
            design[kind] = [{**item, "texture": whole(item["texture"])} if isinstance(item, dict) and "texture" in item else item for item in design[kind]]
            out += [Look(f"{kind}.{item.get('name')}", item["texture"], f"{short}{n}", True) for n, item in enumerate(design[kind]) if isinstance(item, dict) and isinstance(item.get("texture"), dict)]
    return design, out


def picture_of(said, haks=()):
    """The picture that a text names: "game:NAME", or a file of theirs"""
    if game := OF_GAME.fullmatch(said.strip()):
        for ending in ("dds", "tga"):
            try:
                return gamepictures.read_picture(found_file(f"{game[1].lower()}.{ending}", haks)[0], f".{ending}").convert("RGB")
            except ValueError:
                pass
        raise ValueError(f"The game has no picture {game[1]}. find_textures finds one by words")
    path = allowed.opened(said)
    try:
        with Image.open(path) as page:
            page.load()
            return page.convert("RGBA" if page.has_transparency_data else "RGB")
    except FileNotFoundError:
        raise ValueError(f"There is no picture {said}. A name alone is a file in {allowed.WORKSPACE}, and game:NAME one of the game's (find_textures)") from None
    except OSError as err:
        raise ValueError(f"{said} can't be read as a picture: {err}") from None


def dressed(design, files, folder, haks=()):
    """Its own pictures made ready -> (design, files, what was done, [(label, picture, is it on the ground, how many meters it covers)]). They lie in the folder then, and theirs stay as they are"""
    design, every = looks(design)
    used, out, said, seen = set(), dict(files), [], []
    for look in every:
        name, as_it_is = look.texture.get("file"), look.texture.pop(KEPT, False)
        if not name or (re.match(r"art[/\\]", name, re.I) and name not in files):
            continue  # a pattern, or a picture that the tileset has already
        page = picture_of(files.get(name, name), haks)
        meters = look.texture.get("meters")
        done = surfaces.Surface(page, ["left as it is"], 0, 0, True, meters or surfaces.METERS) if as_it_is else surfaces.finished(page, look.ground, meters=meters)
        path = Path(folder) / f"{look.key}.png"
        done.picture.save(path)
        used.add(name)
        look.texture["file"] = f"art/{look.key}.png"
        if done.meters > surfaces.METERS:
            look.texture["meters"] = done.meters
        out[look.texture["file"]] = str(path)
        said.append(f"{look.label}, from {files.get(name, name)}: {told(done)}")
        seen.append((look.label, done.picture, look.ground, done.meters))
    ready = {look.texture.get("file") for look in every}
    return design, {name: source for name, source in out.items() if name not in used or name in ready}, said, seen


def told(done):
    return ", ".join(done.said) or "it goes on already, so nothing was changed"


def in_place_of(old, said, ground, haks=()):
    """A picture of theirs that takes the place of one of the game's -> (the picture, what was done). Where the game's own is no surface that goes on, but one of which each part lies somewhere else, theirs has
    the same parts: then it is taken as it is"""
    page = picture_of(said, haks)
    if not surfaces.fits(old.convert("RGB")):
        return page, "taken as it is, for the game's own doesn't repeat there either"
    done = surfaces.finished(page, ground)
    return done.picture, told(done)


def sheet(seen, side=300, across=4):
    """Each of them as it will lie there, three times three"""
    page = Image.new("RGB", (min(len(seen), across) * (side + 8), -(-len(seen) // across) * (side + 30)), "#1c1f28")
    pen, font = ImageDraw.Draw(page), ImageFont.load_default(15)
    for n, (label, picture, ground, meters) in enumerate(seen):
        x, y = n % across * (side + 8) + 4, n // across * (side + 30)
        page.paste(surfaces.shown(picture, ground, 3, side // 3, meters=meters), (x, y))
        pen.text((x + 2, y + side + 5), label, "#e8e0d0", font)
    return page
