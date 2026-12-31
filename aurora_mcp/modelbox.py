"""New things for the game from 3D models (.glb): models, pictures, walk maps, table rows and blueprints, all for a hak of our own."""
import difflib
import functools
import io
import math
import re
import struct
from pathlib import Path
from typing import Any, NamedTuple

from nwn import gff
from nwn.gff import CExoLocString
from nwn.types import Gender, GenderedLanguage, Language

import colors as chart
import footprint
import foreign
import gamemodels
import dyelayers
import gamesounds
import gfftree
import glb
import guests
import hakbox
import mender
import modeltext
import shelf
from module_check import load_gff
from terrain import found_file
from tilebook import base as game
from gamemodels import meshes
from gamepictures import dds, glow, is_light, read_picture, see_through, shiny

MOST = 20000  # triangles
EASY = 5000  # what a model with more than that is made of after the repair
HUGE = 400000  # that would take minutes
STEP = 1.8  # m: what hangs higher than this is no obstacle
BONES = 4  # that move one corner of a mesh: a compiled model has room for no more. Of five the last one is left out, and its share is missing


def short(name, most=13):  # its pictures get _1, _2 behind it, and 16 is the most the game takes
    if not re.fullmatch(rf"[a-z][a-z0-9_]{{1,{most - 1}}}", name):
        raise ValueError(f"code: {name!r} can't be used. 2 to {most} small letters, digits and _, beginning with a letter, such as {'my_' + 'thing'[:most - 3]!r}")
    return name


def read(path):
    """A .glb, or [Part] as they are. A material called game:NAME gets that picture of the game, which then needs no file of its own"""
    if isinstance(path, (list, tuple)):
        return list(path)
    parts = glb.read(path)
    for material in {id(p.material): p.material for p in parts}.values():
        if material.name.lower().startswith("game:"):
            name = re.sub(r"\.\d+$", "", material.name[5:].strip().lower())
            ending = next((e for e in ("dds", "tga") if f"{name}.{e}" in game()), None)
            if not ending:
                near = difflib.get_close_matches(name, [n[:-4] for n in game() if n.endswith((".dds", ".tga"))], 6, 0.6)
                raise ValueError(f"The game has no picture {name!r} for the material {material.name}." + (f" Similar: {', '.join(near)}" if near else ""))
            material.picture, material.of_game, material.color, material.trouble = read_picture(game()[f"{name}.{ending}"], f"{name}.{ending}"), name, (1, 1, 1, 1), None
    return parts


@functools.lru_cache(maxsize=512)
def repeats(name):
    """How many m it is until a picture of the game repeats, as its own tileset lays it. None if it doesn't repeat, such as a door, or no tile has it"""
    import gamepictures
    if swatch := gamepictures.swatches().get(name.lower()):
        return swatch.meters if swatch.again and swatch.kind not in gamepictures.SINGLE else None
    found = []
    for model in sorted(n for n in game() if n.startswith(name[:5]) and n.endswith(".mdl")):
        data = game()[model]
        if name.encode() in data.lower():
            found += [m for m in meshes(data) if m[0] == name]
            if len(found) > 400:
                break
    return gamemodels.measured(found).get(name, {}).get("scale")


def pieces_of(path, repair=True, skip=None, **how):
    """-> ([Part] of a .glb, each with the name of its object, what to say about it). skip: how the names of objects begin that were only a help. What is wrong
    with it is repaired; how: see mender.mended"""
    parts = [p for p in read(path) if not (skip and p.name.lower().startswith(skip))]
    if not parts:
        raise ValueError(f"There is nothing new in {path}: every object is called {' or '.join(skip)}...")
    said = foreign.told(path) + foreign.painted(path, parts)
    parts, told = mended(parts, repair, **how)
    return parts, said + told


def mended(parts, repair=True, **how):
    """-> (the parts without what was wrong with them, what to say)"""
    many = sum(len(p.faces) for p in parts)
    if many > (HUGE if repair else MOST):
        raise ValueError(f"The model has {many} triangles. The game's own have 100 to 2000; more than {HUGE if repair else MOST} are refused. Use Blender's Decimate, and paint details.")
    if not repair:
        return parts, []
    parts, done, left = mender.mended(parts, scales=repeats, **{"most": EASY if many > MOST else None, **how})
    return parts, ["Repaired: " + " ".join(done)] * bool(done) + [f"LOOK: {line}" for line in left]


def repaired(path, folder, most=None, below=False):
    """A repaired copy of a .glb -> (its path, or None if nothing was wrong, what to say, a picture of before and after)"""
    import moving
    file = glb.File(path)
    every, helps = read(file), ("place_", "base_", "bone_", "body_")
    if any(p.name.lower().startswith("place_") for p in every):  # a building for a difficult place
        helps += ("door", "cut", "walk", "block")
    for p in every:
        p.links = list(range(len(p.spots)))  # so each corner keeps its bones and other marks
    painted = foreign.painted(path, every)
    own = [p for p in every if not p.name.lower().startswith(helps)]
    if not own:
        raise ValueError(f"There is nothing to repair in {file.path.name}: every object is called {', '.join(helps)}...")
    many = sum(len(p.faces) for p in own)
    if many > HUGE:
        raise ValueError(f"The model has {many} triangles, and {HUGE} is the most here. Use Blender's Decimate first.")
    out, done, left = mender.mended(own, most=most or (EASY if many > MOST else None), below=below, moving=moving.movers(path, {}), scales=repeats)
    page = mender.compared(own, out)
    said = [f"{many} triangles in {len({p.name for p in own})} objects.", *(["Repaired:", *(f"- {line}" for line in done)] if done else ["Nothing had to be repaired."]),
            *(["Left for you:", *(f"- {line}" for line in left)] if left else [])]
    said = foreign.told(path) + painted + said + foreign.drawn(path, own, folder)[1]
    if not done and not painted:
        return None, said, page
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{file.path.stem}.glb"
    if target.resolve() == file.path.resolve():
        target = folder / f"{file.path.stem}_2.glb"
    glb.changed(file, out + [p for p in every if p.name.lower().startswith(helps)], target)
    return target, said, page


def for_tiles(path, target, repair=True, room=False):
    """Writes a .glb as the tile maker wants it: without faults, with the game's pictures and the colors of the materials in its own pictures.
    -> (whether it had to be, what to say). room: it is for a tileset indoors"""
    file = glb.File(path)
    every, change = read(file), Path(path).suffix.lower() != ".glb"
    for p in every:
        p.links = list(range(len(p.spots)))
    told = foreign.told(path) + (painted := foreign.painted(path, every))
    parts, said = mended(every, repair, room=room)
    said, change = told + said, change or bool(painted)
    for material in {id(p.material): p.material for p in parts}.values():
        if material.picture and (material.of_game or min(material.color) < 0.99):
            material.picture, material.color, material.of_game, change = material.image(), (1, 1, 1, 1), None, True
    if change := change or any(line.startswith("Repaired") for line in said):
        glb.changed(file, parts, target)
    return change, said


def opened(path, height=None, up=2, skip=None, repair=True, **how):
    """The parts of a .glb, one for each material and as tall as wanted, and what to say about it"""
    parts, said = sized(*pieces_of(path, repair, skip, **how), height, up)
    return together(parts), said


def sized(parts, said, height=None, up=2):
    """-> (the parts, as tall as wanted, what to say with their size first)"""
    low, high = glb.box(parts)
    tall = high[up] - low[up]
    if tall < 1e-4 or max(b - a for a, b in zip(low, high)) < 1e-4:
        if height:
            raise ValueError("The model is flat, so a height can't be given. Scale it in Blender.")
    if height:
        parts = [p.moved(lambda q: tuple(c * height / tall for c in q)) for p in parts]
        low, high = glb.box(parts)
    many = sum(len(p.faces) for p in parts)
    heavy = [f"It has {many} triangles, a lot for this game: use it once or twice in an area, not dozens of times."] if many > 1.2 * EASY else []
    return parts, ["Size {:.2f} x {:.2f} x {:.2f} m (wide, deep, tall), {} triangles.".format(*(b - a for a, b in zip(low, high)), many), *said, *heavy]


def together(parts):
    """One part for each material, and one more for those of its objects that give way"""
    out = {}
    for p in parts:
        key = id(p.material), bool(GIVES_WAY.search(p.name or ""))
        if (whole := out.get(key)) is None:
            whole = out[key] = glb.Part(p.material, [], [], [], [], p.name if key[1] else "")
            whole.links = [] if p.links is not None else None
        at = len(whole.spots)
        whole.spots += p.spots
        whole.normals += p.normals
        whole.laid += p.laid
        if p.links is not None:
            whole.links += p.links
        whole.faces += [tuple(n + at for n in f) for f in p.faces]
    return list(out.values())


def pictures(parts, name, held=False):
    """[the picture's name for each part], {file: bytes}. held: of something that is worn or held, where a light with clear spots needs another form"""
    from PIL import Image
    names, files, known = [], {}, {}
    for n, part in enumerate(parts):
        names.append(part.material.of_game or known.get(id(part.material)) or (name if n == 0 else f"{name}_{n}"))
        if part.material.of_game or id(part.material) in known:
            continue
        known[id(part.material)] = names[-1]
        picture = part.material.image()
        clear, mirror = picture.getchannel("A").getextrema()[0] < 250, part.material.mirror if held else None
        if mirror and not clear:
            picture = picture.copy()
            picture.putalpha(mirror.resize(picture.size, Image.Resampling.BICUBIC))
        look = glow(picture) if held and part.material.shines and clear else shiny(picture) if mirror and not clear else {"dds": dds(picture)}
        files |= {f"{names[-1]}.{ending}": data for ending, data in look.items()}
    return names, files


def smooth(part):
    """[the smoothing group of each face]: faces that share a spot and its normal are one surface; surfaces that touch get different groups"""
    root = list(range(len(part.faces)))

    def top(n):
        while root[n] != n:
            root[n] = root[root[n]]
            n = root[n]
        return n
    near = lambda v: tuple(round(c, 4) for c in v)
    first, touching = {}, {}
    for n, face in enumerate(part.faces):
        for c in face:
            key = near(part.spots[c]), tuple(round(v, 1) for v in part.normals[c])
            root[top(n)] = top(first.setdefault(key, n))
    for n, face in enumerate(part.faces):
        for c in face:
            touching.setdefault(near(part.spots[c]), set()).add(top(n))
    beside = {}
    for group in touching.values():
        for n in group:
            beside.setdefault(n, set()).update(group - {n})
    chosen = {}
    for n in sorted(beside, key=lambda n: -len(beside[n])):
        taken = {chosen.get(m) for m in beside[n]}
        chosen[n] = next((g for g in range(32) if g not in taken), 0)
    return [1 << chosen[top(n)] for n in range(len(part.faces))]


def brief(v, digits=5):
    """A number as short as it can be: a cloak or a suit has a model for each of 24 bodies"""
    return f"{v:.{digits}f}".rstrip("0").rstrip(".")


def rows(table):
    """-> its different rows, and for each old number the new one"""
    kept, at = {}, []
    for row in table:
        at.append(kept.setdefault(" ".join(brief(v) for v in row), len(kept)))
    return list(kept), at


def strongest(links, most=BONES):
    """The bones that one corner follows in the game, together 1. links: {bone: its share}"""
    if len(links) <= most:
        return links
    kept = sorted(links.items(), key=lambda one: -one[1])[:most]
    return {bone: much / sum(share for _, share in kept) for bone, much in kept}


def mesh(part, name, parent, bitmap, more=(), seen=True):
    """One node of a model as text, after bones if the part has links, swinging by itself if it is soft. seen false: only its shadow is there"""
    keys, corner, moves, swings = {}, [], {}, {}
    if part.soft is not None:
        if part.links:
            raise ValueError(f"{name} follows bones and swings by itself: the game knows only one of both for a mesh. Make two parts of it, or leave out links or soft.")
        if len(part.soft) != len(part.spots) or not all(0 <= v <= 1 for v in part.soft):
            raise ValueError(f"{name}: soft takes a number from 0 to 1 for each of its {len(part.spots)} corners.")
    for spot, normal in zip(part.spots, part.normals):  # corners stay apart where the surface has an edge
        corner.append(keys.setdefault((tuple(round(v, 5) for v in spot), tuple(round(v, 1) for v in normal)), len(keys)))
    for n, links in zip(corner, part.links or ()):
        moves.setdefault(n, " " + " ".join(f"{bone} {brief(much, 4)}" for bone, much in strongest(links).items()))
    for n, much in zip(corner, part.soft or ()):
        swings[n] = min(much, swings.get(n, 1))  # what is held in one face is held in all
    laid, picture = rows(part.laid)
    tint = " ".join(f"{v:.4g}" for v in part.material.tint or (1, 1, 1))
    light = "0 0 0" if not part.material.shines else tint if part.material.picture is None else "1 1 1"  # without a picture of its own it shines in its color
    clear = part.material.image().getchannel("A").getextrema()[0] < 250
    out = [f"node {'skin' if moves else 'danglymesh' if swings else 'trimesh'} {name}", f"  parent {parent}", "  position 0 0 0", "  orientation 0 0 0 0", f"  ambient {tint}", f"  diffuse {tint}",
           "  specular 0 0 0", "  shininess 1", f"  selfillumcolor {light}", f"  render {int(seen)}", "  shadow 1", *(["  transparencyhint 1"] if clear else []),
           f"  bitmap {bitmap}", *(f"  {word} {v:g}" for word, v in zip(("period", "tightness", "displacement"), part.sway if swings else ())), *more, f"  verts {len(keys)}", *(" " + " ".join(brief(v) for v in spot) for spot, _ in keys),
           f"  tverts {len(laid)}", *(f" {row} 0" for row in laid),
           *([f"  weights {len(moves)}", *(moves[n] for n in range(len(moves)))] if moves else []),
           *([f"  constraints {len(swings)}", *(f" {swings[n] * 255:.0f}" for n in range(len(swings)))] if swings else [])]
    faces = [(tuple(corner[c] for c in f), g, tuple(picture[c] for c in f)) for f, g in zip(part.faces, smooth(part)) if len({corner[c] for c in f}) == 3]
    return "\n".join([*out, f"  faces {len(faces)}", *(" {} {} {} {} {} {} {} 1".format(*a, g, *t) for a, g, t in faces), "endnode"])


def dummy(name, parent, spot):
    return f"node dummy {name}\n  parent {parent}\n  position " + " ".join(f"{v:.4f}" for v in spot) + "\n  orientation 0 0 0 0\nendnode"


def model(name, nodes, kind="CHARACTER", over="NULL", scale=1, moves=()):
    return "\n".join([f"newmodel {name}", f"setsupermodel {name} {over}", f"classification {kind}", f"setanimationscale {scale:.4f}", f"beginmodelgeom {name}",
                      f"node dummy {name}\n  parent NULL\nendnode", *nodes, f"endmodelgeom {name}", *moves, f"donemodel {name}", ""]).encode("ascii")


# ---- placeables ------------------------------------------------------------------
def hull(spots):
    """The polygon around some spots, against the clock"""
    spots = sorted(set((round(x, 3), round(y, 3)) for x, y in spots))
    if len(spots) < 3:
        return spots
    sides = []
    for way in (spots, spots[::-1]):
        side = []
        for p in way:
            while len(side) > 1 and (side[-1][0] - side[-2][0]) * (p[1] - side[-2][1]) - (side[-1][1] - side[-2][1]) * (p[0] - side[-2][0]) <= 1e-9:
                side.pop()
            side.append(p)
        sides += side[:-1]
    return sides


GIVES_WAY = re.compile(r"_leaf\d*$|^boughs(\W|\d|_|$)")  # the material of leaves, and the object of the boughs: one walks under a tree, up to its trunk


def feet(parts, highest=STEP):
    """The ground a thing stands on: a polygon for each part that is apart from the others below the height of a person. An arch can be walked through."""
    pieces, spot_of = [], {}
    root = []

    def top(n):
        while root[n] != n:
            root[n] = root[root[n]]
            n = root[n]
        return n
    for part in parts:
        for face in part.faces:
            corners, low = [part.spots[c] for c in face], []
            for a, b in zip(corners, corners[1:] + corners[:1]):  # only what is low
                if a[2] < highest:
                    low.append(a)
                if (a[2] < highest) != (b[2] < highest):
                    t = (highest - a[2]) / (b[2] - a[2])
                    low.append(tuple(p + t * (q - p) for p, q in zip(a, b)))
            if low:
                n = len(root)
                root.append(n)
                pieces.append([p[:2] for p in low])
                for p in low:
                    root[top(n)] = top(spot_of.setdefault(tuple(round(v, 3) for v in p), n))
    groups = {}
    for n, spots in enumerate(pieces):
        groups.setdefault(top(n), []).extend(spots)
    areas = [(hull(spots)) for spots in groups.values()]
    box = lambda s: (min(p[0] for p in s), min(p[1] for p in s), max(p[0] for p in s), max(p[1] for p in s))
    again = True
    while again:  # what overlaps or almost touches becomes one
        again = False
        for i in range(len(areas)):
            for j in range(i + 1, len(areas)):
                a, b = box(areas[i]), box(areas[j])
                if a[0] < b[2] + 0.1 and b[0] < a[2] + 0.1 and a[1] < b[3] + 0.1 and b[1] < a[3] + 0.1:
                    areas[i] = hull(areas[i] + areas.pop(j))
                    again = True
                    break
            if again:
                break
    size = lambda s: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(s, s[1:] + s[:1]))) / 2
    return [a for a in areas if len(a) > 2 and size(a) > 0.0025]


RIM = 0.12  # m: so wide is the edge of a stage that nobody can cross


def rim(low, high):
    """The ground of a stage: only its edge, so that whoever was put on it can stand there. See walk.stage"""
    (a, b), (c, d), t = low[:2], high[:2], RIM
    return [[(a, b), (c, b), (c, b + t), (a, b + t)], [(a, d - t), (c, d - t), (c, d), (a, d)], [(a, b + t), (a + t, b + t), (a + t, d - t), (a, d - t)], [(c - t, b + t), (c, b + t), (c, d - t), (c - t, d - t)]]


def walk_map(name, areas, low, high, part="wg"):
    """The .pwk: where nobody can walk, and where to stand to use it"""
    base, middle = f"{name}_pwk", (low[0] + high[0]) / 2
    spots, faces = [], []
    for area in areas:
        at = len(spots)
        spots += area
        faces += [(at, at + i, at + i + 1) for i in range(1, len(area) - 1)]
    ground = [] if not faces else ["\n".join([
        f"node trimesh {name}_{part}", f"  parent {base}", "  position 0 0 0", "  orientation 0 0 0 0", "  bitmap NULL", f"  verts {len(spots)}",
        *(f"    {x:.3f} {y:.3f} 0.0" for x, y in spots), f"  faces {len(faces)}", *(f"    {a} {b} {c}  1  0 0 0  7" for a, b, c in faces), "endnode"])]
    return "\n".join([f"node dummy {base}\n  parent NULL\nendnode", *ground, dummy(f"{name[-3:]}_pwk_use01", base, (middle, low[1] - 0.45, 0)),
                      dummy(f"{name[-3:]}_pwk_use02", base, (middle, high[1] + 0.45, 0)), ""]).encode("ascii")


def placeable(code, title, path, height=None, solid=True, use="static", haks=(), table=None, cells=None, wanted=None, sounds=None, tables=None, repair=True, comment="", was=None):
    """solid: "rim" for a stage, on which somebody can be put. wanted: movements by numbers (see moving.py), more of them may be in the file. sounds: a kind of the game, or {"open": file...}. comment: for the blueprint, was: the fields of the one that this changes
    -> ({file: bytes}, [what to say], [parts], a picture of its movements or None)"""
    import moves
    import moving
    code = short(code)
    every, told = pieces_of(path, repair, moving=moving.movers(path, wanted))
    parts, said = sized(every, told, height)
    parts = together(parts)
    low, high = glb.box(parts)
    raw, shift = glb.box(every), (0.0, 0.0, 0.0)
    scale = height / (raw[1][2] - raw[0][2]) if height else 1.0
    if not (low[0] - 0.05 <= 0 <= high[0] + 0.05 and low[1] - 0.05 <= 0 <= high[1] + 0.05):
        shift = -(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, 0.0
        parts = [p.moved(lambda q: tuple(a + b for a, b in zip(q, shift))) for p in parts]
        low, high = glb.box(parts)
        said.append("Its origin was outside of it, so it was moved to the middle.")
    if abs(low[2]) > 0.02:
        said.append(f"Its lowest spot is {abs(low[2]):.2f} m {'above' if low[2] > 0 else 'under'} the ground, as it was modeled.")
    names, files = pictures(parts, code)
    middle, tall = ((low[0] + high[0]) / 2, (low[1] + high[1]) / 2), high[2]
    moved, film, films = bool(wanted or glb.animations(path)), None, []
    if moved or use != "static":  # what can be hit or used gets states
        by_material = {id(p.material): bitmap for p, bitmap in zip(parts, names)}
        pieces = [p.moved(lambda q: tuple(v * scale + d for v, d in zip(q, shift))) for p in every]
        bones, grouped, made, by_bone, told = moving.moving(code, pieces, path, wanted, scale, shift, high[2], True)
        nodes, films = moving.written(code, bones, grouped, made, by_bone, lambda m: by_material[id(m)])
        said += told
        if moved:
            film = None if shelf.bench.hurried() else moves.film(pieces, bones, {k: made[k][0] for k in ("default", "close2open", "off2on", "on") if k in made and (made[k][0].long > 0.1 or len(made) < 5)}
                              or {"default": made["default"][0]})
            said.append(f"Its states: {', '.join(sorted(made))}. Moving objects: {', '.join(t.name for t in by_bone.values())}.")
    else:
        nodes = [mesh(p, f"{code}_g{n}", code, bitmap) for n, (p, bitmap) in enumerate(zip(parts, names))]
    nodes += [dummy(f"{code}_{what}", code, spot) for what, spot in (
        ("hand", (middle[0], low[1], tall * 0.5)), ("head", (*middle, tall)), ("head_hit", (*middle, tall * 0.8)), ("impact", (*middle, tall * 0.5)),
        ("ground", (0, 0, 0)))]
    files[f"{code}.mdl"] = model(code, nodes, moves=films)
    if films:
        moving.checked(files[f"{code}.mdl"].decode("ascii"), code)
    standing = [p for bone, some in grouped.items() for p in some if not any(k.get(bone) and len(k[bone]) > 1 for s in ("default", "on") if s in made
                                                                             for k in (made[s][0].turns, made[s][0].places))] if moved else parts
    standing = [p for p in standing if not GIVES_WAY.search(p.material.name) and not GIVES_WAY.search(p.name or "")]
    areas = feet(standing) if solid else []  # what turns all the time, such as the sails of a mill, is in nobody's way
    files[f"{code}.pwk"] = walk_map(code, rim(low, high), low, high, "rim") if solid == "rim" else walk_map(code, areas, low, high)
    said.append("People walk around it, and whom make_person puts \"on the stage\" stands on it." if solid == "rim" else f"People walk around {'it' if len(areas) == 1 else f'its {len(areas)} separate parts, and between them where there is room'}." if areas else
                "People walk through it: it has no walk map." if not solid else "Nothing of it is in the way of people.")
    table = table or hakbox.read_table("placeables", haks)[0]
    opens, switches, noise = "open" in made if films else False, "on" in made if films else False, 0
    if sounds or opens or switches:
        more, noise, told = gamesounds.of_thing(code, title, sounds or {}, tables("placeableobjsnds") if tables else hakbox.read_table("placeableobjsnds", haks)[0],
                                            "lever" if switches and not opens else "chest_large", haks)
        files |= more
        said.append(told)
    row = put_row(table, "ModelName", code, {"Label": title.replace('"', "'"), "StrRef": None, "ModelName": code, "SoundAppType": noise, "ShadowSize": 1,
                                             "BodyBag": 0, "LowGore": None, "Static": 1, **(cells or {})})
    files["placeables.2da"] = table.data()
    say = {"static": (1, 0, 0), "usable": (0, 1, 0), "container": (0, 1, 1)}[use]
    how, theirs = {"Comment": footprint.with_wish((was or {}).get("Comment", ""), comment)} if comment else {}, str((was or {}).get("OnUsed", "")).lower() not in ("", *moving.SCRIPTS.values())
    fit = (*((2, 1) if opens else ()), *((5, 4) if switches else ())) or (0,)  # the states it can begin with, see scenes.STATES
    if (moved or was) and (was or {}).get("AnimationState") not in fit:
        how["AnimationState"] = fit[0]
    if was and not theirs:  # what it could do before: a lid may be gone
        how["OnUsed"] = ""
    if moved:  # what is static stands still in the game
        say = 0, say[1], say[2]
        if use == "static":
            how["Plot"] = 1
            said.append("Its blueprint is not static, since static things don't move, and it can't be destroyed.")
        if use == "usable" and (opens or switches) and not theirs:
            how["OnUsed"] = moving.SCRIPTS["open" if opens else "on"]
            said.append(f"A click {'opens it, the next closes it' if opens else 'switches it on, the next off'} (OnUsed: {how['OnUsed']}, a script of the game).")
        elif use == "container" and opens:
            said.append("The game opens and closes it by itself when somebody looks inside.")
        elif opens or switches:
            said.append(f"A script moves it: AssignCommand(oThing, ActionPlayAnimation({'ANIMATION_PLACEABLE_OPEN' if opens else 'ANIMATION_PLACEABLE_ACTIVATE'})).")
    files[f"{code}.utp"] = blueprint("utp", code, title, {"Appearance": row, "Static": say[0], "Useable": say[1], "HasInventory": say[2], **how},
                                     "x3_plc_alchem1", "LocName", None, was, {"PortraitId": 0})
    said.append(f"placeables.2da row {row}, blueprint {code}, {use}.")
    return files, said, parts, film


# ---- what is worn: one picture for all of it, named like the model ------------------
DYES = ("skin", "hair", "metal1", "metal2", "cloth1", "cloth2", "leather1", "leather2", "tattoo1", "tattoo2")  # as a .plt numbers them
PALETTES = ("skin01", "hair01", "armor01", "armor02", "cloth01", "cloth01", "leath01", "leath01", "tattoo01", "tattoo01")


def dye(material):
    """The number of the player's color a material stands for, by its name, or None"""
    name = re.sub(r"[ _.]", "", material.name.lower())
    return next((n for n, d in enumerate(DYES) if name.startswith(d)), None)


def one_sheet(parts, size=256):
    """All materials on one picture. -> (a Part with it, for a .plt also a picture of the numbers of the dyes, else None)
    What is repeated on the model is repeated on the sheet, so that every corner of the model finds its place."""
    from PIL import Image
    if len(parts) == 1 and parts[0].material.numbers is not None:  # painted already
        return parts[0], parts[0].material.numbers
    dyes = [dye(p.material) if p.material.numbers is None else -1 for p in parts]  # -1: its picture says it for each dot
    if any(d is not None for d in dyes) and None in dyes:
        raise ValueError("Some materials have the name of a player color and some don't: " + ", ".join(p.material.name for p in parts)
                         + f". It is all or none, because the game keeps both apart. Player colors: {', '.join(DYES)}")
    spans = []
    for p in parts:
        (u0, v0), (u1, v1) = (tuple(f(c[i] for c in p.laid) for i in (0, 1)) for f in (min, max))
        u0, v0 = math.floor(u0 * 64) / 64, math.floor(v0 * 64) / 64
        spans.append((u0, v0, max(u1 - u0, 1 / 64), max(v1 - v0, 1 / 64)))
    area = lambda p: sum(math.dist(p.spots[a], p.spots[b]) * math.dist(p.spots[a], p.spots[c]) for a, b, c in p.faces) ** 0.5
    order, room = sorted(range(len(parts)), key=lambda n: -area(parts[n])), {}

    def share(which, x, y, w, h):
        if len(which) == 1:
            room[which[0]] = x, y, w, h
            return
        whole, half, first = sum(area(parts[n]) for n in which), 0, []
        for n in which[:-1]:
            if first and half + area(parts[n]) / 2 > whole / 2:
                break
            first.append(n)
            half += area(parts[n])
        cut = min(0.85, max(0.15, half / whole))
        if w >= h:
            share(first, x, y, max(4, round(w * cut)), h)
            share(which[len(first):], x + max(4, round(w * cut)), y, w - max(4, round(w * cut)), h)
        else:
            share(first, x, y, w, max(4, round(h * cut)))
            share(which[len(first):], x, y + max(4, round(h * cut)), w, h - max(4, round(h * cut)))
    share(order, 0, 0, size, size)
    page, numbers, whole = Image.new("RGBA", (size, size), (128, 128, 128, 255)), Image.new("L", (size, size)), glb.Part(None, [], [], [], [])
    for n, p in enumerate(parts):
        (x, y, w, h), (u0, v0, du, dv), image = room[n], spans[n], p.material.image(256)
        across, down = max(2, round(du * image.width)), max(2, round(dv * image.height))
        scale = min(1, 1024 / max(across, down))
        tile = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))))
        cloth = Image.new("RGBA", (max(2, round(across * scale)), max(2, round(down * scale))))
        left, top = -round(u0 % 1 * tile.width), -round((1 - (v0 + dv)) % 1 * tile.height)
        for i in range(left, cloth.width, tile.width):
            for j in range(top, cloth.height, tile.height):
                cloth.paste(tile, (i, j))
        page.paste(cloth.resize((w, h), Image.Resampling.LANCZOS), (x, y))
        if dyes[n] == -1:
            tile, cloth = p.material.numbers.resize(tile.size, Image.Resampling.NEAREST), Image.new("L", cloth.size)
            for i in range(left, cloth.width, tile.width):
                for j in range(top, cloth.height, tile.height):
                    cloth.paste(tile, (i, j))
            numbers.paste(cloth.resize((w, h), Image.Resampling.NEAREST), (x, y))
        elif dyes[n] is not None:
            numbers.paste(dyes[n], (x, y, x + w, y + h))
        at = len(whole.spots)
        whole.spots += p.spots
        whole.normals += p.normals
        whole.laid += [((x + 1 + (u - u0) / du * (w - 2)) / size, 1 - (y + h - 1 - (v - v0) / dv * (h - 2)) / size) for u, v in p.laid]
        whole.faces += [tuple(i + at for i in f) for f in p.faces]
    whole.material = glb.Material("sheet", (1, 1, 1, 1), page, False)
    if None in dyes:
        return whole, None
    gray = page.convert("L")
    for n, p in enumerate(parts):  # the color itself comes from the player: here only light and dark, around the middle of the palette
        if dyes[n] == -1:
            continue
        x, y, w, h = room[n]
        piece = gray.crop((x, y, x + w, y + h))
        mean = sum(piece.histogram()[v] * v for v in range(256)) / (w * h)
        if mean < 30:  # painted black: a slit or a hole stays dark in every color
            continue
        gray.paste(piece.point(lambda v: round(min(235, max(20, 125 + (v - mean) * 1.4)))), (x, y))
    whole.material.picture = Image.merge("RGBA", (gray, gray, gray, page.getchannel("A").point(lambda v: 255 if v > 127 else 0)))
    return whole, numbers


def plt(light, numbers, clear=None):
    """A picture that takes the player's colors, as a .plt: light and dark, and the number of the color. clear: 0 where nothing is"""
    from PIL import Image
    rows = [i.convert("L").transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes() for i in (light, numbers, clear or Image.new("L", light.size, 1))]
    out = bytearray()
    for v, n, there in zip(*rows):
        out += bytes((min(v, 254), n)) if there else b"\xff\0"
    return b"PLT V1  " + struct.pack("<4I", 10, 0, *light.size) + bytes(out)


def worn(parts, name, size=256):
    """For what is worn: -> (a Part with one picture, {the picture's file: bytes}, the numbers of the colors or None)"""
    whole, numbers = one_sheet(parts, size)
    picture = whole.material.picture
    return whole, {f"{name}.dds": dds(picture)} if numbers is None else {f"{name}.plt": plt(picture, numbers, picture.getchannel("A") if picture.mode == "RGBA" else None)}, numbers


def layers_for(parts, colors, said):
    """Gives a layer to each material that is worn and doesn't have the name of one, so that all of it can be dyed in the toolset -> the colors, with those it had for what nobody chose"""
    if all(dye(p.material) is not None or p.material.numbers is not None for p in parts):
        return colors
    own, told = dyelayers.layered(parts)
    said += told
    return own | colors


def in_colors(whole, numbers, colors):
    """The same Part as somebody with these colors wears it"""
    if numbers is None:
        return whole
    return glb.Part(glb.Material("dyed", (1, 1, 1, 1), dyed(whole.material.picture, numbers, colors), False), whole.spots, whole.normals, whole.laid, whole.faces)


@functools.lru_cache
def palette_row(number, color):
    """The 256 shades of one of the player's colors"""
    from PIL import Image
    page = Image.open(io.BytesIO(found_file(f"pal_{PALETTES[number]}.tga")[0])).convert("RGB")
    return [page.getpixel((x, min(color, page.height - 1))) for x in range(256)]


def dyed(light, numbers, colors):
    """How it looks in these colors: {dye: number of the color}"""
    from PIL import Image
    out, rows = Image.new("RGBA", light.size), {}
    dots, clear = [], light.getchannel("A").tobytes() if light.mode == "RGBA" else b"\xff" * (light.width * light.height)
    for v, n, there in zip(light.convert("L").tobytes(), numbers.tobytes(), clear):
        if n not in rows:
            rows[n] = palette_row(n, colors.get(DYES[n], 0))
        dots.append((*rows[n][v], there))
    out.putdata(dots)
    return out


# ---- items -----------------------------------------------------------------------
SLOT = 32  # pixels of one square of the inventory
UPRIGHT = lambda p: (p[1], p[2], p[0])  # in the hand: the blade along y, its flat side to x
FACING = lambda p: (-p[0], -p[1], p[2])  # on the body: people look to +y


def taken(hak, haks):
    """The names of all files the module has: the game's, those of its haks and of ours, and of what the open wish has made so far"""
    return hakbox.all_names(hak, *haks).union(game())


def made_before(hak, code, own=(), ending="uti"):
    """The fields of the blueprint that has this name already, or None: the module's, or the one that lies in our hak. own: {file: bytes} of the module, see guests.at_hand"""
    file, own = f"{code}.{ending}", guests.at_hand(hak, own)
    data = own[file] if file in own else hakbox.all_files(hak, like=rf"{re.escape(file)}$").get(file)
    return load_gff(data)[0] if data else None


def field(data, name):
    """(value, how many entries if it is a list) of one simple field of a blueprint, without reading the rest: there are thousands to look at"""
    _, _, fields, many, labels, count, _, _, _, _, lists = struct.unpack_from("<11I", data, 8)
    at = data.find(name.encode().ljust(16, b"\0"), labels, labels + 16 * count)
    if at < 0:
        return None, 0
    label = (at - labels) // 16
    for n in range(many):
        kind, which, value = struct.unpack_from("<3I", data, fields + 12 * n)
        if which == label:
            return value, struct.unpack_from("<I", data, lists + value)[0] if kind == 15 else 0
    return None, 0


@functools.lru_cache
def plain_items():
    """{number of a base item: a plain blueprint of the game with it}"""
    out = {}
    for name in sorted(n for n in game() if n.endswith(".uti") and n.startswith("nw_") and not n.startswith("nw_hen_")):
        data = game()[name]
        kind, magic = field(data, "BaseItem")[0], field(data, "PropertiesList")[1]
        if kind is not None and (kind not in out or magic < out[kind][0]):
            out[kind] = magic, name[:-4]
    return {kind: name for kind, (_, name) in out.items()}


def plain_price(table, row):
    """{"Cost": what such a thing costs without magic, as the toolset works it out}, or nothing if the table doesn't tell"""
    cells = dict(zip(table.columns, table.rows[row]))
    return {"Cost": gff.Dword(max(1, int(float(cells["BaseCost"] or 0) * float(cells.get("ItemMultiplier") or 1))))} if "BaseCost" in cells else {}


def color_icon(whole, numbers, size, view, frame=None, on=None):
    """An icon that takes the player's colors, as a .plt. on: (size, place) of a larger page for it"""
    from PIL import Image, ImageChops, ImageFilter
    inner, drawn = (size[0] - 4, size[1] - 4), []
    flat = Image.merge("RGBA", (numbers.point(lambda v: v * 25),) * 3 + (whole.material.picture.convert("RGBA").getchannel("A"),))
    for picture, shines in ((whole.material.picture, False), (flat, True)):
        part = glb.Part(glb.Material("x", (1, 1, 1, 1), picture, shines), whole.spots, whole.normals, whole.laid, whole.faces)
        page = Image.new("RGBA", size)
        page.paste(glb.draw([part], inner, glb.angle(*view), margin=0, soft=not shines, frame=frame), (2, 2))
        drawn.append(page)
    solid = drawn[0].getchannel("A").point(lambda v: 255 if v > 100 else 0)
    solid = ImageChops.multiply(solid, drawn[1].getchannel("A").point(lambda v: 255 if v else 0))
    edge = ImageChops.subtract(solid.filter(ImageFilter.MaxFilter(3)), solid)
    light, which = drawn[0].convert("L"), drawn[1].getchannel("R").point(lambda v: round(v / 25))
    light.paste(8, mask=edge)
    which.paste(2, mask=edge)
    clear = ImageChops.add(solid, edge)
    if on:
        light, which, clear = (place_on(page, *on) for page in (light, which, clear))
    return plt(light, which, clear)


def place_on(page, size, at):
    from PIL import Image
    out = Image.new(page.mode, size)
    out.paste(page, at)
    return out


def icon(parts, size, view, frame=None):
    """The picture in the inventory: the model on nothing, with a dark line around it as the game's have"""
    from PIL import Image, ImageChops, ImageFilter
    small = glb.draw(parts, (size[0] - 4, size[1] - 4), glb.angle(*view), margin=0, frame=frame)
    page = Image.new("RGBA", size)
    page.paste(small, (2, 2))
    solid = page.getchannel("A").point(lambda v: 255 if v > 100 else 0)
    edge = ImageChops.subtract(solid.filter(ImageFilter.MaxFilter(3)), solid)
    out = Image.new("RGBA", size)
    out.paste((12, 10, 14, 255), mask=edge)
    out.paste(page.convert("RGB"), mask=solid)
    return out


def tga(picture):
    out = io.BytesIO()
    picture.save(out, "TGA")
    return out.getvalue()


def checked_colors(colors, haks=()):
    """{"metal1": 3, "metal2": 3} of {"metal": "black"} or {"metal1": 3, "metal2": 3}: numbers of the toolset's chart"""
    found, others = chart.numbers(colors or {}, haks, chart.WORN)
    if others:
        raise ValueError(f"colors: {', '.join(others)} can't be used. Names: {', '.join(DYES[2:8])}, or metal, cloth, leather for two at once, and all")
    return {layer.replace(" ", "").lower(): number for layer, number in found.items()}


def color_fields(colors):
    return {f"{name[:-1].capitalize()}{name[-1]}Color": gff.Byte(colors.get(name, 0)) for name in DYES[2:8]}


def base_item(table, wanted):
    """The row of a base item by its label, such as longsword, or its number"""
    at = table.column("label")
    rows = [n for n, r in enumerate(table.rows) if str(n) == str(wanted).strip() or (r[at] or "").lower() == str(wanted).lower().replace(" ", "")]
    if not rows or not table.rows[rows[-1]][table.column("ItemClass")]:
        raise ValueError(f"There is no base item {wanted!r}. There are: " + ", ".join(sorted({r[at] for r in table.rows if r[at] and r[table.column('ItemClass')]})))
    return rows[-1]


def openings(parts):
    """From where one sees into a helmet: a head of the game is put in, and looked for from all sides. A slit for the eyes counts, too."""
    from PIL import Image
    head, much = of_game("pmh0_head001"), 0.8  # a larger one would also show through the metal of a tight helmet
    if not head:
        return []
    low, high = glb.box(head)
    middle = [(a + b) / 2 for a, b in zip(low, high)]
    chin = low[2] + 0.2 * (high[2] - low[2])  # what is under it is in the armor
    probe = [p.moved(lambda q: tuple(m + (max(v, chin) if n == 2 else v) * much - m * much for n, (v, m) in enumerate(zip(q, middle)))) for p in head]
    for p in probe:
        p.material = glb.Material("probe", (1, 0, 0, 1), None, False)
    shell = []
    for p in parts:
        clear = p.material.image(128).getchannel("A")
        white = glb.Material("shell", (1, 1, 1, 1), Image.merge("RGBA", (*[Image.new("L", clear.size, 255)] * 3, clear)), False)
        shell.append(glb.Part(white, p.spots, p.normals, p.laid, p.faces))
    out = []
    for name, view in (("the front", (0, 0)), ("the front", (0, 25)), ("one side", (50, 5)), ("one side", (90, 0)), ("the other side", (-50, 5)), ("the other side", (-90, 0)),
                       ("behind", (180, 10)), ("above", (0, 85))):
        eye = glb.angle(*view)
        page = glb.draw([*shell, *probe], (110, 110), eye, soft=False, frame=probe)
        red = sum(1 for r, g, _, a in page.get_flattened_data() if a and r > 40 and g < r / 4)
        if red > 25 and name not in out:  # of 12100
            out.append(name)
    return out


def under_a_helmet():
    """The body without its head, as triangles around the joint of the head"""
    if "pmh0.mdl" not in game():
        return ()
    joint = FACING(joints("pmh0")["head_g"])
    return [tuple(tuple(v - w for v, w in zip(p.spots[c], joint)) for c in f) for p in figure() if p.name != "body_head" for f in p.faces]


def item(code, title, path, base, hak, haks=(), height=None, view=None, about=None, colors=None, table=None, repair=True, was=None, also=()):
    """-> ({file: bytes}, [what to say], [parts], its icon). was: the blueprint of the item that this changes, also: names of files that the same step brings"""
    code = short(code)
    table = table or hakbox.read_table("baseitems", haks)[0]
    row = base_item(table, base)
    cell = lambda name: table.rows[row][table.column(name)]
    kind, made_as, slots = cell("ItemClass").lower(), int(cell("ModelType") or 0), (int(cell("InvSlotWidth")), int(cell("InvSlotHeight")))
    if made_as == 3:
        raise ValueError("Armor is made of parts of the body: use make_armor")
    if kind == "cloak":
        raise ValueError("Cloaks move with the body in a way these tools can't make yet")
    weapon, on_body = kind.startswith("w"), kind == "helm"
    parts, said = opened(path, height, repair=repair, below=True, others=under_a_helmet() if on_body and repair and not height else ())
    held = weapon or kind.startswith("ashi") or kind in ("ashsw", "ashlw", "ashto") or kind.startswith("it_torch")
    before = was or made_before(hak, code)
    before = before if before and before["BaseItem"] == row else None
    letters = ("_b", "_m", "_t") if made_as == 2 else ("",)
    looks = lambda n, names: any(f"{pre}{kind}{part}_{n:03}.{end}" in names for part in letters for pre in ("", "i") for end in ("mdl", "tga", "dds", "plt"))
    numbers, names = [shape * 10 + 1 for shape in range(1, 26)] if made_as == 2 else [*range(max(1, int(cell("MinRange") or 0)), 256)], {*taken(hak, haks), *also}  # as the toolset counts
    number = before["ModelPart1"] if before and looks(before["ModelPart1"], {*hakbox.all_names(hak), *also}) else next((n for n in numbers if not looks(n, names)), None)  # its own, not one of the game
    if not number:
        raise ValueError(f"All numbers for the look of a {base} are taken")
    colors, numbers = checked_colors(colors, haks), None
    if on_body and (holes := openings(parts)):
        raise ValueError(f"The helmet is open: one looks into it from {', '.join(holes)}. The game takes the head away under a helmet, so a helmet covers all of "
                         "it. Close it with a visor, cheeks and a neck; behind a slit for the eyes goes a dark plate. A look with an open face is a choice of head, not a helmet.")
    if on_body:
        colors = layers_for(parts, colors, said)
        whole, files, numbers = worn(parts, f"{kind}_{number:03}")
        parts, pics = [whole], [f"{kind}_{number:03}"]
    else:
        pics, files = pictures(parts, code, held)
    turned = [p.moved(change, change) for p in parts] if (change := UPRIGHT if held else FACING if on_body else None) else parts
    low, high = glb.box(parts)
    if held and not low[2] <= 0.05 <= high[2]:
        said.append(f"The hand holds it at the origin, but the model goes from {low[2]:.2f} to {high[2]:.2f} m: move the grip to 0 in Blender.")
    if weapon and made_as == 2:
        import modelbook  # which needs this file
        said += modelbook.too_long(kind, cell("label"), parts)
    if not held and not on_body and abs(low[2]) > 0.01:
        turned = [p.moved(lambda q: (q[0], q[1], q[2] - low[2])) for p in turned]  # it lies on the ground
    look = view or ((0, 0) if held else (25, 15))
    seen = [in_colors(parts[0], numbers, colors)] if on_body else parts
    shown = icon(seen, (slots[0] * SLOT, slots[1] * SLOT), look)
    from PIL import Image
    nothing = tga(Image.new("RGBA", shown.size))
    lies = weapon or made_as != 2  # potions and boots have no model of their own, only an icon
    for part in letters:
        name = f"{kind}{part}_{number:03}"
        full = part in ("", "_m")  # all of it is the middle part, the other two are empty
        if numbers is None:
            files[f"i{name}.tga"] = tga(shown) if full else nothing
        else:
            files[f"i{name}.plt"] = color_icon(parts[0], numbers, shown.size, look)
        if lies:
            files[f"{name}.mdl"] = model(name, [mesh(p, f"{name}_g{n}", name, bitmap) for n, (p, bitmap) in enumerate(zip(turned, pics))] if full else [],
                                         "ITEM" if numbers is None else "CHARACTER")
    if not lies:
        files = {n: data for n, data in files.items() if n.endswith(".tga")}
    values = {"BaseItem": gff.Int(row), "ModelPart1": gff.Byte(number)}
    if made_as == 2:
        values |= {"ModelPart2": gff.Byte(number), "ModelPart3": gff.Byte(number)}
    if made_as == 1:
        values |= color_fields(colors)
    files[f"{code}.uti"] = blueprint("uti", code, title, values, plain_items().get(row) or next(iter(plain_items().values())), "LocalizedName", about, before,
                                     {"Identified": gff.Byte(1), "AddCost": gff.Dword(0), "PropertiesList": gff.List([]), **plain_price(table, row)})
    said += [f"A {cell('label')} (base item {row}), look {number}, {slots[0]} x {slots[1]} squares in the inventory, blueprint {code}.",
             "On the ground it is the same model." if lies else f"On the ground it looks like every {cell('label')}: the game has only icons for those."]
    if numbers is not None:
        said.append("It takes the colors of the item: they are chosen in its properties in the toolset, or with colors here.")
    return files, said, seen, shown


# ---- armor -----------------------------------------------------------------------
# part of the body: (its joint, its table, its field in the item)
BODY = {"chest": ("torso_g", "chest", "Torso"), "neck": ("neck_g", "neck", "Neck"), "belt": ("belt_g", "belt", "Belt"), "pelvis": ("pelvis_g", "pelvis", "Pelvis"),
        **{f"{part}{side}": (f"{side}{joint}_g", table, f"{side.upper()}{field}") for side in "lr" for part, joint, table, field in (
            ("sho", "shoulder", "shoulder", "Shoul"), ("bicep", "bicep", "bicep", "Bicep"), ("fore", "forearm", "forearm", "FArm"), ("hand", "hand", "hand", "Hand"),
            ("leg", "thigh", "legs", "Thigh"), ("shin", "shin", "shin", "Shin"), ("foot", "foot", "foot", "Foot"))}}
BODIES = [f"p{sex}{race}{build}" for sex in "mf" for race in "hedgao" for build in (0, 2)]  # slim and heavy, of human, elf, dwarf, gnome, halfling, half-orc
BIG = ("chest", "pelvis")  # their pictures have 256 pixels, the others 128


@functools.lru_cache
def joints(body):
    """{joint: where it is on a body that stands still}"""
    text, found = game()[f"{body}.mdl"].decode("latin1").split("beginmodelgeom", 1)[1].split("endmodelgeom")[0], {}
    for name, inside in re.findall(r"(?ims)^\s*node\s+\S+\s+(\S+)[^\n]*\n(.*?)^\s*endnode", text):
        words = lambda key: m[1].split() if (m := re.search(rf"(?mi)^\s*{key}\s+(\S[^\n]*)$", inside)) else []
        above = found.get((words("parent") or ["null"])[0].lower(), (0.0, 0.0, 0.0))
        found[name.lower()] = tuple(a + float(b) for a, b in zip(above, words("position") or (0, 0, 0)))
    return found


@functools.lru_cache
def extent(file):
    """((the middle), (half the size)) of a model"""
    spots = [p for _, corners in meshes(game()[file]) for p, _ in corners]
    if not spots:
        return None
    sides = [(min(p[i] for p in spots), max(p[i] for p in spots)) for i in range(3)]
    return tuple((a + b) / 2 for a, b in sides), tuple(max(0.01, (b - a) / 2) for a, b in sides)


@functools.lru_cache
def measured(one, other, part):
    """The same part of two bodies, naked if both have that, else the first one that both have"""
    for build in dict.fromkeys((other, other[:3] + "0")):
        for number in range(1, 200):
            files = [f"{body}_{part}{number:03}.mdl" for body in (one, build)]
            if all(f in game() for f in files) and all(found := [extent(f) for f in files]):
                return found
    return [((0, 0, 0), (1, 1, 1))] * 2


def fitted(parts, body, part, model_body):
    """A part of one body on another one: moved and stretched as the naked parts differ"""
    (c0, s0), (c1, s1) = measured(model_body, body, part)
    scale = [min(2.0, max(0.45, b / a)) for a, b in zip(s0, s1)]
    return [p.moved(lambda q: tuple(m1 + (v - m0) * s for v, m0, m1, s in zip(q, c0, c1, scale))) for p in parts]


def part_of(name):
    """The part of the body an object is for, by its name, or None"""
    name = re.sub(r"[^a-z]", "", name.lower())
    return next((p for p in sorted(BODY, key=len, reverse=True) if name.startswith(p)), None)


def suit(path, repair=True):
    """-> ({part of the body: [Part] in its joint's own directions} of an armor that was modeled around the figure, what to say).
    path: a .glb, or {part of the body: (Part with a picture and its numbers, Part that shines, laid on the same picture, or None)} in just these directions"""
    if isinstance(path, dict):
        return path, []
    model_body, out = "pfh0" if "female" in str(path).lower() else "pmh0", {}
    parts = [p for p in read(path) if not p.name.lower().startswith("body")]  # without the figure itself
    if strange := {p.name for p in parts if not part_of(p.name)}:
        raise ValueError(f"Which part of the body are these objects for: {', '.join(sorted(strange)[:12])}? Their names must begin with one of {', '.join(BODY)}")
    if not parts:
        raise ValueError(f"There is no object whose name begins with a part of the body: {', '.join(BODY)}")
    within = [tuple(p.spots[c] for c in f) for p in figure(model_body) for f in p.faces] if repair else ()  # nobody looks into a sleeve
    parts, said = mended(parts, repair, others=within)
    for p in parts:
        part = part_of(p.name)
        joint = joints(model_body)[BODY[part][0]]
        out.setdefault(part, []).append(p.moved(lambda q: tuple(a - b for a, b in zip(FACING(q), joint)), FACING))
    return out, said


SKELETON = ("rootdummy", "torso_g", "lbicep_g", "lforearm_g", "rbicep_g", "rforearm_g", "pelvis_g", "lthigh_g", "lshin_g", "rthigh_g", "rshin_g")  # the bones that the robes of the game follow


def draped(name, body, whole, sheet):
    """The .mdl of a robe: a mesh around the whole body `body`, whose links name bones of SKELETON"""
    top, nodes = body.lower(), []
    row = lambda words, usual: " ".join(f"{float(v):.6g}" for v in (words or usual))
    for n in modeltext.read(game()[f"{body}.mdl"]).nodes:
        if n.name.lower() in SKELETON:
            nodes.append(f"node dummy {n.name}\n  parent {name if n.parent.lower() == top else n.parent}\n  position {row(n.values.get('position'), (0, 0, 0))}\n  orientation {row(n.values.get('orientation'), (0, 0, 0, 0))}\nendnode")
    if missing := {bone.lower() for links in whole.links for bone in links} - {*SKELETON}:
        raise ValueError(f"A robe can't follow {', '.join(sorted(missing))}. Its bones are {', '.join(SKELETON)}")
    return model(name, [*nodes, mesh(whole, "Robe_Skin", name, sheet)], over=f"{body[:3]}0")


def armor(code, title, path, hak, haks=(), ac=5, female=None, colors=None, over=None, about=None, tables=None, repair=True, was=None, also=(), robe=None):
    """-> ({file: bytes}, [what to say], [parts], its icon). robe: ({body: Part around all of it, with links to bones of SKELETON}, which parts it hides, as the columns of parts_robe.2da), was: the blueprint of the armor that this changes, also: names of files that the same step brings"""
    code, colors = short(code), checked_colors(colors, haks)
    if not 0 <= ac <= 8:
        raise ValueError("ac is 0 (clothes) to 8 (full plate): it also decides the weight, the penalties and the most dexterity that counts")
    suits, (suits["m"], told) = {}, suit(path, repair)
    suits["f"], more = suit(female, repair) if female else (suits["m"], [])
    if set(suits["m"]) != set(suits["f"]):
        raise ValueError(f"The two models have different parts: {', '.join(sorted(set(suits['m']) ^ set(suits['f'])))}")
    colors = layers_for([p for suit_ in {id(s): s for s in suits.values()}.values() for some in suit_.values() for p in some], colors, told) if not isinstance(path, dict) else colors
    names, ours = {*taken(hak, haks), *also}, {*hakbox.all_names(hak), *also}
    read = tables or (lambda name: hakbox.read_table(name, haks)[0])
    lists = {part: read(f"parts_{BODY[part][1]}") for part in suits["m"]}
    before = was or made_before(hak, code) or {}
    number = next((before[f"ArmorPart_{BODY[p][2]}"] for p in suits["m"] if before and f"pmh0_{p}{before.get('ArmorPart_' + BODY[p][2], 0):03}.mdl" in ours), None)
    number = number or next((n for n in range(180, 0, -1) if not any(f"{body}_{p}{n:03}.mdl" in names for p in suits["m"] for body in BODIES)), None)
    if not number:
        raise ValueError("No number is free for all parts of this armor")
    files, values, seen, dyes, many, sheets = {}, {}, [], False, 0, {}
    ready = isinstance(path, dict)

    def kept(name, picture):  # the same picture for left and right is there once. Not a .plt: the toolset and the game dye only one with the name of its own part, and any other looks like silver
        (file, data), = picture.items()
        return sheets.setdefault((file[-4:], data), name) if ready and not file.endswith(".plt") else name
    for part in suits["m"]:
        for sex, own in (("m", "pmh0"), ("f", "pfh0" if female else "pmh0")):
            sheet_name = f"p{sex}h0_{part}{number:03}"  # men and women each look for their own
            whole, shine = suits[sex][part] if ready else (None, None)
            whole, picture, numbers = worn([whole] if ready else together(suits[sex][part]), sheet_name, 256 if part in BIG else 128)
            sheet_name = kept(sheet_name, picture)
            files |= {f"{sheet_name}{next(iter(picture))[-4:]}": next(iter(picture.values()))}  # every race takes the human one
            dyes |= numbers is not None
            for body in (b for b in BODIES if b[1] == sex):
                name = f"{body}_{part}{number:03}"
                files[f"{name}.mdl"] = model(name, [mesh(fitted([whole], body, part, own)[0], f"{name}g", name, sheet_name),
                                                    *([mesh(fitted([shine], body, part, own)[0], f"{name}s", name, sheet_name)] if shine else [])])
            if sex == "m":
                many += len(whole.faces)
                joint = joints("pmh0")[BODY[part][0]]
                back = lambda q: FACING(tuple(a + b for a, b in zip(q, joint)))
                seen.append((part, whole.moved(back, FACING), numbers))
        table = lists[part]
        while number >= len(table.rows):
            hakbox.change_table(table, [{"row": "new", "set": {"COSTMODIFIER": 0}}])
        hakbox.change_table(table, [{"row": number, "set": {"COSTMODIFIER": 0, "ACBONUS": f"{ac if part == 'chest' else 0.01:.2f}"}}])
        files[f"parts_{BODY[part][1]}.2da"] = table.data()
        values[f"ArmorPart_{BODY[part][2]}"] = gff.Byte(number)
    if robe:
        cloths, hides = robe
        own = before.get("ArmorPart_Robe", 0) if f"pmh0_robe{before.get('ArmorPart_Robe', 0):03}.mdl" in ours else 0
        row = own or next(n for n in (number, *range(180, 0, -1)) if not any(f"{body}_robe{n:03}.mdl" in names for body in BODIES))
        for sex in "mf":
            sheet_name = f"p{sex}h0_robe{row:03}"
            whole, picture, numbers = worn([cloths[f"p{sex}h0"]], sheet_name)
            files |= picture
            dyes |= numbers is not None
            files |= {f"{body}_robe{row:03}.mdl": draped(f"{body}_robe{row:03}", body, cloths[body], sheet_name) for body in BODIES if body[1] == sex}
            if sex == "m":
                many += len(whole.faces)
                seen.append(("robe", whole.moved(FACING, FACING), numbers))
        table = read("parts_robe")
        while row >= len(table.rows):
            hakbox.change_table(table, [{"row": "new", "set": {"COSTMODIFIER": 0}}])
        hakbox.change_table(table, [{"row": row, "set": {"COSTMODIFIER": 0, "ACBONUS": "0.01", **{column: int(column in hides) for column in table.columns if column.startswith("HIDE")}}}])
        files["parts_robe.2da"] = table.data()
        values["ArmorPart_Robe"] = gff.Byte(row)
        files = with_own_bodies(files, read)
    look, icon_page = armor_icons(seen, colors, number, {"robe": values.get("ArmorPart_Robe", number)})
    files |= look
    like = over or ("nw_aarcl004" if ac > 3 else "nw_cloth022")
    kept = gff.read(io.BytesIO(original_blueprint(f"{like}.uti")))[0]
    if ac and "chest" not in suits["m"]:
        raise ValueError("The chest decides the armor class, and this model has no chest. Use ac=0, or give over: an armor to change the parts of")
    pieces = {**{k: gff.Byte(0) for k in before if k.startswith("ArmorPart_")}, **{k: v for k, v in kept.items() if k.startswith("ArmorPart_")}, **values}  # a coat that it doesn't have any more is off
    files[f"{code}.uti"] = blueprint("uti", code, title, {**pieces, **(color_fields(colors) if dyes else {})}, like, "LocalizedName", about,
                                     before if before.get("BaseItem") == kept["BaseItem"] else None, {"AddCost": gff.Dword(0), "Identified": gff.Byte(1)})
    missing = [p for p in BODY if p not in suits["m"]]
    said = [f"Armor class {ac}, {many} triangles, look {number}, fitted to {len(BODIES)} bodies: both sexes of six races, slim and heavy. Blueprint {code}.", *told, *more]
    if not ready:
        import modelbook  # which needs this file
        said += modelbook.unlike({part: whole for part, whole, _ in seen})
    if missing:
        said.append(f"Not modeled, so as on {like}: {', '.join(f"{p} {kept.get('ArmorPart_' + BODY[p][2], 0)}" for p in missing)}.")
    if dyes:
        said.append("It takes the colors of the item: they are chosen in its properties in the toolset, or with colors here.")
    return files, said, [in_colors(w, n, colors) for p, w, n in seen if not robe or f"HIDE{p.upper()}" not in robe[1]], icon_page


PIECES = {"neck": "neck", "torso": "chest", "belt": "belt", "pelvis": "pelvis", "shoulder": "shor", "bicep": "bicepr", "forearm": "forer", "hand": "handr",
          "thighs": "legr", "shins": "shinr", "feet": "footr", "robe": "robe"}  # as the toolset calls them, for the left side the same numbers


def piece_fields(wanted):
    """{"torso": 30, "shoulders": 5, "left hand": 4} -> {field of the toolset's window: its choice}"""  # the box with the armor class is called Torso, too
    return {"cbTorso" if piece == "torso" else f"{side} {piece}".strip().title(): f"Part {number:03}" for piece, side, number in pieces_meant(wanted)}


def with_pieces(fields, wanted):
    """The fields of an armor with other pieces"""
    from nwn import gff
    names = {"shoulder": "Shoul", "forearm": "FArm", "thighs": "Thigh", "shins": "Shin", "feet": "Foot"}
    for piece, side, number in pieces_meant(wanted):
        for s in [side[0].upper()] if side else "LR" if piece in ("thighs", "shins", "feet") else [""]:
            field = f"ArmorPart_{s}{names.get(piece, piece.title())}"
            fields |= {field: gff.Byte(number), f"x{field}": gff.Word(number)}
    return fields


def pieces_meant(wanted):
    """[(piece, "left", "right" or "", its number)]"""
    out = []
    for name, number in wanted.items():
        words = name.lower().replace("_", " ").split()
        side = [w for w in words if w in ("left", "right")]
        piece = " ".join(w for w in words if w not in side)
        piece = {"chest": "torso", "thigh": "thighs", "leg": "thighs", "legs": "thighs", "shin": "shins", "foot": "feet", "boots": "feet", "shoulder pads": "shoulder",
                 "shoulder pad": "shoulder", "gloves": "hand", "upper arms": "bicep", "lower arms": "forearm"}.get(piece, piece)
        piece = piece[:-1] if piece not in PIECES and piece[:-1] in PIECES else piece
        if piece not in PIECES or side and piece not in ("shoulder", "bicep", "forearm", "hand"):
            raise ValueError(f"No piece {name!r}. There are: {', '.join(PIECES)}; shoulder, bicep, forearm and hand also with left or right before it")
        if not str(number).isdigit() or not 0 <= int(number) <= 255:
            raise ValueError(f"{name}: give the number of its look, as armor_pieces shows them")
        out += [(piece, s, int(number)) for s in side or (("right", "left") if piece in ("shoulder", "bicep", "forearm", "hand") else [""])]
    return out


def pieces(piece, woman=False, haks=(), side=112, across=10):
    """A picture of every look of one piece of armor, with its number -> (picture, [number], [(number, armor class)] for the torso)"""
    from PIL import Image, ImageDraw
    if piece not in PIECES:
        raise ValueError(f"No piece {piece!r}. There are: {', '.join(PIECES)}")
    part, body = PIECES[piece], "pfh0" if woman else "pmh0"
    more = hakbox.all_files(*(hak for hak in haks if any(n.startswith(f"{body}_{part}") for n in hakbox.all_names(hak))), like="p[mf]h0_")
    numbers = sorted({int(m[1]) for n in (*game(), *more) if (m := re.fullmatch(rf"{body}_{part}(\d{{3}})\.mdl", n))})
    looks = [(n, parts) for n in numbers if (parts := of_game(f"{body}_{part}{n:03}", more))]
    page = Image.new("RGB", (side * min(across, len(looks)), (side + 14) * math.ceil(len(looks) / across)), "#20242e")
    pen, paint = ImageDraw.Draw(page), {"metal1": 0, "metal2": 8, "cloth1": 22, "cloth2": 60, "leather1": 3, "leather2": 1, "skin": 3, "hair": 5}
    for i, (n, parts) in enumerate(looks):
        for p in parts:
            if p.material.numbers is not None:
                p.material.picture = dyed(p.material.picture, p.material.numbers, paint)
        x, y = i % across * side, i // across * (side + 14)
        page.paste(glb.draw(parts, (side - 6, side - 6), glb.angle(-25, 10), back="#343a48"), (x + 3, y + 16))
        pen.text((x + 6, y + 3), f"{n:03}", fill="#ffffff")
    rows = hakbox.read_table("parts_chest", haks)[0] if piece == "torso" else None
    protects = [(n, float(rows.rows[n][rows.column("ACBONUS")] or 0)) for n, _ in looks if n < len(rows.rows)] if rows else []
    return page, [n for n, _ in looks], protects


def armor_icons(seen, colors, number, own=None):
    """The icon is put together from those of the parts, for men and women: -> ({file: bytes}, how all of it looks)"""
    from PIL import Image
    order = ("pelvis", "robe", "chest", "belt", "shol", "shor")
    shown, files, whole = sorted((s for s in seen if s[0] in order), key=lambda s: order.index(s[0])), {}, Image.new("RGBA", (64, 128))
    frame = [w for _, w, _ in shown]
    for part, w, numbers in shown:
        name = f"_{part}{(own or {}).get(part, number):03}"
        if numbers is None:
            piece = icon([w], (56, 80), (0, 0), frame)
            page = Image.new("RGBA", (64, 128))
            page.paste(piece, (4, 9))
            files |= {f"ip{sex}{name}.tga": tga(page) for sex in "mf"}
        else:
            files |= {f"ip{sex}{name}.plt": color_icon(w, numbers, (56, 80), (0, 0), frame, ((64, 128), (4, 9))) for sex in "mf"}
            piece = icon([in_colors(w, numbers, colors)], (56, 80), (0, 0), frame)
        whole.alpha_composite(piece, (4, 9))
    return files, whole


def painted(name, paint=None):
    """(its picture in gray, which color where) of a .plt, the pictures of the game that take the colors of whoever wears them"""
    from PIL import Image
    paint = paint or game()[name]
    size = struct.unpack_from("<2I", paint, 16)
    light, numbers = (Image.frombytes("L", size, paint[24 + n::2]).transpose(Image.Transpose.FLIP_TOP_BOTTOM) for n in (0, 1))
    return Image.merge("RGBA", (light, light, light, light.point(lambda v: 0 if v == 255 else 255))), numbers  # 255 is what the game leaves clear


def of_game(name, more=None):
    """A model of the game as [Part], in Blender's directions, the front to -y"""
    out, there = [], (lambda file: (more or {}).get(file) or game().get(file))  # more: files of haks that go before the game's
    for picture, faces in sorted_meshes(there(f"{name}.mdl")) if there(f"{name}.mdl") else ():
        material = glb.Material(picture, (0.8, 0.6, 0.5, 1), None, False)
        if paint := there(f"{picture}.plt"):
            material.picture, material.numbers = painted(picture, paint)
        elif paint := next((e for e in ("dds", "tga") if there(f"{picture}.{e}")), None):
            material.picture = read_picture(there(f"{picture}.{paint}"), f".{paint}")
            if is_light(there(f"{picture}.txi")):
                material.picture = see_through(material.picture)
        turned = (lambda p: p) if name.startswith("plc") else FACING  # placeables look to -y, all others to +y
        spots = [turned(p) for face in faces for p, _ in face]
        faces_now = [(n, n + 1, n + 2) for n in range(0, len(spots), 3)]
        out.append(glb.Part(material, spots, normals_of(spots, faces_now), [u for face in faces for _, u in face], faces_now, name))
    return out


def normals_of(spots, faces):
    """Round surfaces for a model that came without normals"""
    total, near = {}, lambda p: tuple(round(v, 4) for v in p)
    for a, b, c in faces:
        u, v = [q - p for p, q in zip(spots[a], spots[b])], [q - p for p, q in zip(spots[a], spots[c])]
        n = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
        for corner in (a, b, c):
            total[near(spots[corner])] = tuple(p + q for p, q in zip(total.get(near(spots[corner]), (0, 0, 0)), n))
    return [glb.unit(total.get(near(p), (0, 0, 0))) for p in spots]


def figure(body="pmh0"):
    """The naked body as [Part] for Blender, to model armor around it"""
    out = []
    for part, joint in [("head", "head_g"), *((p, j) for p, (j, _, _) in BODY.items() if not p.startswith("sho"))]:
        for p in of_game(f"{body}_{part}001"):
            if p.material.numbers is not None:
                p.material.picture = dyed(p.material.picture, p.material.numbers, {"skin": 3, "hair": 5})
            place = FACING(joints(body)[joint])
            out.append(p.moved(lambda q: tuple(a + b for a, b in zip(q, place))))
            out[-1].name = f"body_{part}"
    return out


def sorted_meshes(data):
    """[(picture, [its triangles])] of a model"""
    out = {}
    for name, corners in meshes(data):
        out.setdefault(name, []).append(corners)
    return list(out.items())


def not_there(what):
    """What to say of a name that no model of the game has, or one where nothing is to be seen"""
    near = difflib.get_close_matches(str(what).lower().strip().removesuffix(".mdl"), [n[:-4] for n in game() if n.endswith(".mdl")], 8, 0.6)
    return ValueError(f"The game has no model {what!r} with something to see." + (f" Similar: {', '.join(near)}" if near else "") + " The tables name them: RACE in appearance.2da, ModelName in placeables.2da")


def for_blender(what, folder):
    """Writes the figure of a man or a woman, or any model of the game, as a .glb. -> (its path, [Part])"""
    name = what.lower().strip().removesuffix(".mdl")
    parts = figure("pfh0" if name == "woman" else "pmh0") if name in ("man", "woman") else of_game(name)
    if not parts:
        raise not_there(what)
    for p in parts:
        if name not in ("man", "woman") and p.material.numbers is not None:
            p.material.picture = dyed(p.material.picture, p.material.numbers, {"skin": 3, "hair": 5})
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.glb"
    glb.write(path, parts)
    return path, parts


class Start(NamedTuple):
    """What somebody gets who wants to model a thing for a place that a library knows"""
    path: Path     # the .glb for Blender
    parts: list    # [glb.Part] of the thing itself, each with the name of its piece
    around: list   # and of what is there beside it, only to compare
    said: str      # how one models it, and how it comes back
    picture: Any   # of both


STARTS = shelf.Hook("modelbox.STARTS")  # of libraries that know how one models a thing for its place: starts(words, the Stage) -> a Start, or None if the words are about something else


def begun(words, on):
    """The Start for "the helmet of Sir Aldric" or "a start for new boots", None if no library knows such a thing. ValueError if it knows it and there is nothing to model"""
    return next(filter(None, (starts(words, on) for starts in STARTS)), None)


def put_row(table, key, code, cells):
    """Changes the row of an earlier version of this thing, or adds one. -> its number"""
    at = table.column(key)
    row = next((n for n in range(len(table.rows) - 1, -1, -1) if (table.rows[n][at] or "").lower() == code), "new")
    there = {c.lower() for c in table.columns}
    if row == "new":
        row = hakbox.new_row(table)
        table.rows[row] = [None] * len(table.columns)
    hakbox.change_table(table, [{"row": row, "set": {k: v for k, v in cells.items() if k.lower() in there}}])
    return row


def renamed(model, name, picture=True):
    """The same modeltext.Model under another name. picture: it has one of its own, which has that name, too"""
    old = model.nodes[0].name.lower()
    for node in model.nodes:
        node.name = name if node.name.lower() == old else node.name
        node.parent = name if (node.parent or "").lower() == old else node.parent
        if picture and node.values.get("bitmap"):
            node.values["bitmap"] = [name]
    model.name = name
    return model


OWN_BODY = "Own_"  # how the label of a phenotype begins that somebody added, with the bones of a human


def own_bodies(table):
    """The numbers of the bodies in phenotype.2da that a library added: they wear what is made for a human"""
    label = table.column("Label")
    return [n for n, row in enumerate(table.rows) if str(row[label] or "").startswith(OWN_BODY)]


def clothes_for(numbers, files):
    """Robes and cloaks among files, {file: bytes}, once more for these bodies: the game looks for them only under the name of the body itself, while it finds all other parts of an armor -> {file: bytes}"""
    out = {}
    for file in sorted(files) if numbers else ():
        if hit := re.fullmatch(r"(p[mf]h)0(_robe\d+|_cloak_\d+)\.mdl", file):
            for number in numbers:
                name = f"{hit[1]}{number}{hit[2]}"
                out[f"{name}.mdl"] = modeltext.write(renamed(modeltext.read(files[file]), name, False))
    return out


def with_own_bodies(files, read):
    """files, and its robes and cloaks for the bodies of the user's own, too. read(name) -> hakbox.Table"""
    return files | clothes_for(own_bodies(read("phenotype")), files) if any("_robe" in file or "_cloak_" in file for file in files) else files


@functools.lru_cache
def original_blueprint(file):
    return found_file(file)[0]


def blueprint(ending, code, title, values, like, name_field, about=None, was=None, begins=None):
    """A blueprint made from one of the game's, as bytes. Every value keeps the kind the game wants. was: the fields of the one that has this name already. It gets its name and these values, and all else that
    somebody gave it since stays, such as its magic, its price and its scripts. begins: what only a new one gets"""
    fields, kind = gff.read(io.BytesIO(original_blueprint(f"{like}.{ending}")))
    said = lambda text: CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.ENGLISH, Gender.MALE): text})
    values = {**({} if was else {"TemplateResRef": code, "Tag": code.upper(), "Comment": "", **(begins or {})}), name_field: said(title), **values}
    for field in ("Description", "DescIdentified") if about or not was else ():
        if field in fields:
            values[field] = said(about or "")
    values = {field: type(fields[field])(value) if field in fields and not isinstance(value, (list, CExoLocString)) else value for field, value in values.items()}
    fields = gff.Struct(fields.struct_id, **{**(was or fields), **values})
    fields |= {f"x{field}": type(fields[f"x{field}"])(value) for field, value in values.items() if f"x{field}" in fields and f"x{field}" not in values}  # once the toolset has saved it, a look stands there twice
    out = io.BytesIO()
    gfftree.write(out, fields, kind)
    return out.getvalue()


def sheet(parts, views=((30, 20), (-150, 20), (0, 0), (90, 0)), side=300, icon=None):
    """How it looks, from several sides"""
    from PIL import Image
    page = Image.new("RGB", (side * (len(views) + bool(icon)), side), "#20242e")
    if icon:  # as in the inventory, twice as large
        size = icon.width * 2, icon.height * 2
        page.paste("#4a3f33", (side * len(views) + 4, 4, side * len(views) + side - 4, side - 4))
        page.paste(icon.resize(size, Image.Resampling.NEAREST), (side * len(views) + (side - size[0]) // 2, (side - size[1]) // 2), icon.resize(size, Image.Resampling.NEAREST))
    for n, view in enumerate(views):
        page.paste(glb.draw(parts, (side - 8, side - 8), glb.angle(*view), back="#343a48"), (side * n + 4, 4))
    return page


@functools.cache
def fist():
    """How thick a shaft can be that is out of sight in every fist, in meters, or None without the game. A fist of the game is one solid piece, so this is the room between the spot where it holds something and
    its skin, and it counts for the smallest of them: what is made is for everybody"""
    rooms = []
    for body in (f"p{sex}{race}0" for sex in "mf" for race in "hedago"):
        bones, hand = (game().get(f"{name}.mdl") for name in (body, f"{body}_handr001"))
        if not bones or not hand or not (joint := modeltext.read(bones).node("rhand")):
            continue
        spot, near = joint.place[0], []
        for node in modeltext.read(hand).nodes:
            spots = [[float(value) + node.place[0][n] - spot[n] for n, value in enumerate(row[:3])] for row in node.tables.get("verts", ())]
            for face in node.tables.get("faces", ()):
                three = [spots[int(n)] for n in face[:3]]
                ends = [(a[0] - a[1] / (b[1] - a[1]) * (b[0] - a[0]), a[2] - a[1] / (b[1] - a[1]) * (b[2] - a[2])) for a, b in zip(three, three[1:] + three[:1]) if a[1] * b[1] < 0]
                if len(ends) == 2:
                    (x, y), (dx, dy) = ends[0], (ends[1][0] - ends[0][0], ends[1][1] - ends[0][1])
                    along = max(0.0, min(1.0, -(x * dx + y * dy) / (dx * dx + dy * dy or 1)))
                    near.append(math.hypot(x + along * dx, y + along * dy))
        if near:
            rooms.append(2 * min(near))
    return min(rooms) if rooms else None
