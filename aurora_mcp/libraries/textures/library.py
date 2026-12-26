"""Textures: what this library brings along"""
import shutil
from pathlib import Path
from typing import Any, Literal

from mcp.server.mcpserver.exceptions import ToolError

import gamepictures
import hakbox
import sharper
import swatchbook
from shelf import Library, bench

here = Library(__file__, "1.0", "the game's pictures found by what they show, for new models, and larger, sharper textures for anything",
               words=r"\b(?:textures|(?:new|better|other|own|custom|change|change the|replace|replace the|find a) texture|sharpe\w*|upscal\w*|high(?:er)? res\w*)\b")


@here.tool()
def find_textures(what: str = "", tileset: str | None = None, write: list[str] | None = None):
    """Find pictures of the game for your models by what they show: "dark oak planks", "rusty iron", "church window", "ivy"; also by file name, "ttr01_wood*". The
    answer has a numbered sheet of them, best first, their names, and how many meters one covers. In Blender call the material game:NAME, such as game:tcn01_wood05,
    and lay it at that scale: the make_ tools and build_into then use the game's own picture.

    tileset: only pictures that it uses, so that something new matches its houses; without what, those it uses most. write: names to get as .png files, to see
    them in Blender, too."""
    if not (what or tileset or write):
        raise ToolError("Say what the picture shows, or name a tileset, or both")
    said, pages = [], []
    if what or tileset:
        among = swatchbook.of_tileset(bench.tileset_by(tileset)) if tileset else None
        rows = gamepictures.found(what, among) if what else among[:gamepictures.MANY]
        if not rows:
            raise ToolError(f"Nothing{f' of {tileset}' if tileset else ''} looks like {what!r}. Try a material (stone, brick, plaster, roof, wood, metal, cloth, hide, rock, "
                            "ground, glass, door, leaves, ...) with a color or a detail.")
        said, pages = [f"{n}. {row.text()}" for n, row in enumerate(rows, 1)], [bench.picture(swatchbook.sheet(rows, bench.module_haks()))]
    for name in write or ():
        path = bench.data / "for_blender" / f"{Path(name.lower().removeprefix('game:')).name}.png"
        page = gamepictures.opened(path.stem, bench.module_haks())
        path.parent.mkdir(parents=True, exist_ok=True)
        page.save(path)
        said.append(f"Written: {path}. Keep the material's name game:{path.stem}.")
    return ["\n".join(said), *pages]


@here.tool()
def sharpen_textures(what: list[str], hak: str | None = None, times: Literal[2, 4] = 4, largest: Literal[512, 1024, 2048] = 1024) -> Any:
    """Make textures 2 or 4 times as large with an AI model, on the user's graphics card, only sharper. what: a model ("c_troll", "Ogre"), a picture, "wswls_*",
    "tileset:tcn01", "hak:my_things" (all you made there), or "all faces", "all armor", "all weapons" and so on. A long job stops after a minute and says how
    long the rest takes: tell the user, and call it again. Then add_haks([hak], on_top=True).

    Colors, pattern, seams and dye colors stay the same.
    what: also "pmh0_head001", "tcn01_roof01", "all monsters", "all placeables", "all tilesets".
    They go into your hak under the same names, so everything that uses them gets sharp, and the originals stay. Without hak: as .png, to paint on or to use in
    Blender. largest: pixels of a side. Look at the picture: old, new, and both from near."""
    names, there = sharper.names_for(what, ([Path(hak).stem] if hak and hakbox.hak_path(hak).is_file() else []) + bench.module_haks())
    files, left, said, page = sharper.sharpen(names, there, times, largest, look=0 if bench.hurried() else 4, as_png=not hak)
    if left:
        answer = "\n".join(said)
    elif hak and files:
        shares = sharper.shared_out(files)
        for number, share in enumerate(shares, 1):
            name = Path(hak).stem if number == 1 else f"{Path(hak).stem[:14]}_{number}"
            answer = bench.into_hak(name, {file: path.read_bytes() for file, path in share.items()}, [])
            said.append(answer.strip())
        answer = "\n".join(said)
    else:
        folder = bench.data / "for_blender" / "textures"
        folder.mkdir(parents=True, exist_ok=True)
        for name, path in files.items():
            shutil.copyfile(path, folder / name)
        answer = "\n".join([*said, f"In {folder}: {', '.join(list(files)[:20])}" if files else "Nothing was written."])
    return [answer, bench.picture(page)] if page else answer
