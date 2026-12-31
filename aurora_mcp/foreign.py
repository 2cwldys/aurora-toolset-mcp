"""Models in the files of other programs, .fbx and .obj, made into a .glb once, so everything that takes a .glb takes them. SMAK reads them, the Studio Model Agent Kit
(MIT, see LICENSE.md for its maker). It lies in submodules/smak if somebody has fetched it, and is only called, by foreign.mjs. It also lays a picture on a model that has no layout."""
import hashlib
import io
import json
import re
import shutil
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

import allowed
import turns
from shelf import bench

SMAK = allowed.HOME / "submodules" / "smak"
SCRIPT = Path(__file__).resolve().with_name("foreign.mjs")
ENDS = (".fbx", ".obj")
GET = "In the project's folder, the user can run 'git submodule update --init --depth 1 submodules/smak' (13 MB, MIT). Or export the model as .glb, which needs nothing."
PATIENCE = 120
PLACES = ("", "textures", "texture", "tex", "maps", "images", "materials")  # where the pictures of a model lie, beside it
PICTURES = (".png", ".tga", ".jpg", ".jpeg", ".bmp", ".dds", ".webp", ".tif", ".tiff")
OTHERS = re.compile(r"normal|rough|metal|height|bump|spec|gloss|emiss|occlusion|opacity|mask|_(?:ao|n|r|m)\b", re.I)  # pictures that say something else than the color
NAKED = "It has surfaces with neither a picture nor a layout for one, which stay plain: repair_model writes a page for them to paint on."
PAGE, MOST = 1024, 3000  # the side of a page to paint on; triangles that are laid on one: more than that takes minutes
done = {}  # {path: ({file: when it was changed}, the .glb, what to say)}


def asked(*call):
    """One call of foreign.mjs. ValueError with its reason, if it can't"""
    program = shutil.which("node")
    if not program:
        raise ValueError("Reading this file needs Node.js, and it isn't here (https://nodejs.org). Or export the model as .glb, which needs nothing.")
    if not (SMAK / "core" / "fbx.mjs").is_file():
        raise ValueError(f"Reading this file needs SMAK, which isn't here. It is optional. {GET}")
    out = turns.run([program, str(SCRIPT), call[0], str(SMAK), *map(str, call[1:])], "a model from another program", timeout=PATIENCE, kind=turns.SMALL)
    if out.returncode:
        why = re.search(r"^WHY (.+)$", out.stderr or "", re.M)
        raise ValueError((why[1] if why else (out.stderr or "Node.js says nothing").strip()[-300:]).strip())


def stem(name):
    return re.sub(r"\.\w+$", "", re.split(r"[\\/]", str(name or ""))[-1]).lower()


def beside(model):
    """[the pictures that lie with a model]: in its folder, in one called textures or the like, and in such a one beside its folder. Only where the agent may go already: a model asks for no other folder"""
    out = []
    for home in (model.parent, model.parent.parent):
        for folder in [home / name for name in PLACES if name or home == model.parent] if allowed.may(home) else ():
            if folder.is_dir():
                out += sorted(one for one in folder.iterdir() if one.suffix.lower() in PICTURES and allowed.may(one) and one.is_file() and not one.stem.lower().endswith("_layout"))
    return out


def picture_for(material, there, alone=False):
    """(the file of its color, whether that is a guess): the one that it names, one that is called like it, or the only one, if it misses one: it names one, or it is
    the only material (alone). One that is just a color stays so. (None, False) if none is"""
    colors = [one for one in there if not OTHERS.search(one.stem)]
    if material["picture"] and (hits := [one for one in there if one.stem.lower() == stem(material["picture"])]):
        return hits[0], False
    if (name := stem(material["name"])) and (hits := [one for one in colors if one.stem.lower() == name or one.stem.lower().startswith(f"{name}_")]):
        return hits[0], bool(material["picture"])
    return (colors[0], True) if len(colors) == 1 and (material["picture"] or alone) else (None, False)


def libraries(model):
    """The .mtl files that an .obj names -> ([those that lie with it], [the names of the others])"""
    found, lost, home = [], [], model.parent.resolve()
    for name in dict.fromkeys(re.findall(r"(?m)^\s*mtllib\s+(.+?)\s*$", model.read_text("utf-8", "replace"))):
        file = next((one for one in (home / name.replace("\\", "/"), home / re.split(r"[\\/]", name)[-1]) if home in one.resolve().parents and one.is_file() and allowed.may(one)), None)
        (found if file else lost).append(file or name)
    return found, lost


def opened(data, name):
    """A picture, or None if it is of no kind that can be read"""
    try:
        return Image.open(io.BytesIO(data)).convert("RGBA")
    except (OSError, ValueError, SyntaxError):
        return None


def materials(said, folder, model):
    """-> ({name: glb.Material}, {files that were used}, [what to say])"""
    import glb
    out, used, lines, there = {}, [], [], beside(model)
    laid = {group["material"] for group in said["groups"] if not group["bare"]}
    for one in said["materials"]:
        named = re.split(r"[\\/]", one["picture"] or "")[-1]
        inside = said["images"][one["image"]] if one.get("image") is not None else None
        file, guess = (None, False) if inside else picture_for(one, there, one["name"] in laid and len(said["materials"]) == 1)
        page = opened((folder / inside["file"]).read_bytes(), inside["name"]) if inside else opened(file.read_bytes(), file.name) if file else None
        used += [file] if file else []
        color = tuple(min(1.0, max(0.0, v)) ** 2.2 for v in one["colour"] or (0.6, 0.6, 0.6))  # these programs write a color as one sees it, a .glb as light counts
        out[one["name"]] = glb.Material(one["name"] or "plain", (1, 1, 1, 1) if page else (*color, 1), page, False)
        if page and guess:
            lines.append(f"LOOK: the material {one['name']!r} " + (f"names {named}, which isn't here" if named else "names no picture") + f", and got {file.name}, which lies with the model.")
        elif not page and (wants := named or inside and inside["name"]):
            lines.append(f"LOOK: the picture {wants} of the material {one['name']!r} " + ("can't be read" if file or inside else "isn't here, neither beside the model nor in a folder textures")
                         + ", so it has a plain color.")
    return out, used, lines


def passed_over(model):
    """What SMAK leaves out without a word -> [what]. The names of its blocks stand in an .fbx as they are, also in a binary one"""
    data = model.read_bytes()
    if model.suffix.lower() == ".fbx":
        return ["the colors painted on its corners"] * (b"LayerElementColor" in data) + ["its shape keys"] * (b"BlendShapeChannel" in data)
    return ["the colors painted on its corners"] * bool(re.search(rb"(?m)^\s*v(?:[ \t]+[-+.\deE]+){6,7}[ \t]*\r?$", data))


def left_out(said, more=()):
    """What of the file nobody gets"""
    names = [one["name"].split("|")[-1] for one in said["animations"]]
    out = [f"its {said['bones']} bones: it is still, as it was modeled"] if said["bones"] else []
    out += [f"its {len(names)} movement{'s' * (len(names) > 1)} ({', '.join(names[:4])}{', ...' * (len(names) > 4)})"] if names else []
    out += [f"{said['layers'] - 1} more layout{'s' * (said['layers'] > 2)} for pictures"] if said["layers"] > 1 else []
    out += more
    return [f"LEFT OUT: {'; '.join(out)}." + (" Movements come in as .glb from Blender, or with movements= in words." if names else "")] if out else []


def as_glb(model):
    """-> (the .glb of an .fbx or .obj, [what to say]). It is made once, and again when the model or one of its pictures has changed"""
    import glb
    model = Path(model).resolve()
    if (before := done.get(model)) and before[1].is_file() and all(file.is_file() and file.stat().st_mtime_ns == when for file, when in before[0].items()) and before[0].keys() >= {*beside(model)}:
        return before[1:]
    folder = bench.data / "foreign" / hashlib.sha256(str(model).encode()).hexdigest()[:12]
    folder.mkdir(parents=True, exist_ok=True)
    found, lost = libraries(model) if model.suffix.lower() == ".obj" else ([], [])
    try:
        asked("read", model, folder, *found)
    except ValueError as err:
        raise ValueError(f"{model.name}: {err}") from err
    said = json.loads((folder / "read.json").read_text("utf-8"))
    if not said["groups"]:
        raise ValueError(f"{model.name} has no surface in it: only bones, lights or movements")
    looks, used, lines = materials(said, folder, model)
    names = []
    for one in said["objects"]:
        title, n = one["name"], 1
        while title in names:
            title, n = f"{one['name']}.{n:03}", n + 1
        names.append(title)
    parts, plain = [], glb.Material("plain", (0.6, 0.6, 0.6, 1), None, False)
    for group in said["groups"]:
        corners = group["faces"]
        part = glb.Part(looks.get(group["material"], plain), [tuple(p) for p in group["spots"]], [tuple(n) for n in group["normals"]], [(u, 1 - v) for u, v in group["laid"]],
                        [tuple(corners[n:n + 3]) for n in range(0, len(corners), 3) if len({*corners[n:n + 3]}) == 3], names[group["object"]])
        part.bare = group["bare"]
        if part.faces:
            parts.append(part)
    places = {name: (None if one["above"] is None else names[one["above"]], tuple(one["origin"])) for name, one in zip(names, said["objects"])}
    path = folder / f"{model.stem}.glb"
    glb.write(path, parts, places=places)
    kind, tall = model.suffix[1:].upper(), (lambda box: box[1][2] - box[0][2])(glb.box(parts))
    size = "an .obj says neither its unit nor what is up, so 1 was taken for a meter and y for up" if kind == "OBJ" else f"one unit is {said['metres']:g} m"
    lines = [f"Read from {kind} by SMAK: {len({part.name for part in parts})} object{'s' * (len(names) > 1)}, {len({id(part.material) for part in parts})} material{'s' * (len({id(part.material) for part in parts}) > 1)}; {size}.",
             *([f"LOOK: it is {tall:.3g} m tall. If that is wrong, height= sets it."] if not 0.05 <= tall <= 12 else []), *left_out(said, passed_over(model)), *lines,
             *([NAKED] if bare(parts) else []),
             *(f"LOOK: {name}, which the file names for its materials, isn't beside it." for name in lost), *(f"LOOK: {line}." for line in said["warnings"])]
    done[model] = {file: file.stat().st_mtime_ns for file in {model, *found, *used, *beside(model)}}, path, lines
    return path, lines


def told(path):
    """What to say about a file that had to be made into a .glb, or []"""
    if not isinstance(path, (str, Path)) or Path(str(path)).suffix.lower() not in ENDS:
        return []
    page = page_of(path)
    return [line for line in as_glb(allowed.opened(path))[1] if line != NAKED or not (page.is_file() and allowed.may(page))]  # painted() says what it wears


# ---- a model without a layout --------------------------------------------------------------------------------------
def page_of(path):
    """The picture that somebody painted for a model whose file has no layout: NAME_layout.png beside it"""
    return (at := allowed.place(path)).with_name(f"{at.stem}_layout.png")


def laid_out(parts):
    """Gives each face of these parts a place of its own on one page: their .laid is new. The same model gets the same places each time. SMAK takes what is closer than a thousandth of a unit for one
    spot, so it gets centimeters: in meters the fine edge of a coin would close"""
    if (many := sum(len(part.faces) for part in parts)) > MOST:
        raise ValueError(f"It has {many} triangles, and {MOST} is the most that are laid on a page here. Unwrap it in Blender, or make it lighter first: repair_model(.., triangles={MOST}).")
    pieces = {}
    for part in parts:
        pieces.setdefault(part.name, []).append(part)
    folder = bench.data / "foreign"
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as own:  # another window may lay one out at the same time
        asks, answer = Path(own, "lay.json"), Path(own, "laid.json")
        asks.write_text(json.dumps({"side": PAGE, "pieces": [[[round(100 * v, 4) for n in face for v in part.spots[n]] for part in some for face in part.faces] for some in pieces.values()]}), "utf-8")
        asked("lay", asks, answer)
        all_rows = json.loads(answer.read_text("utf-8"))["pieces"]
    for some, rows in zip(pieces.values(), all_rows):
        rows = iter(rows)
        for part in some:
            known, spots, normals, laid, faces, links = {}, [], [], [], [], []
            for face in part.faces:
                row, new = next(rows), []
                for k, n in enumerate(face):
                    key = n, row[2 * k], row[2 * k + 1]
                    if key not in known:
                        known[key] = len(spots)
                        spots.append(part.spots[n])
                        normals.append(part.normals[n])
                        laid.append((row[2 * k], 1 - row[2 * k + 1]))
                        links.append(part.links[n] if part.links else n)
                    new.append(known[key])
                faces.append(tuple(new))
            part.spots, part.normals, part.laid, part.faces, part.bare = spots, normals, laid, faces, False
            part.links = links if part.links else None
    return parts


def bare(parts):
    """Those parts that have neither a layout nor a picture"""
    return [part for part in parts if part.bare and not part.material.picture and not part.paint and not part.material.name.lower().startswith("game:")]


def painted(path, parts):
    """The parts as they are, or with the page that somebody painted for them -> [what to say]"""
    if not isinstance(path, (str, Path)) or not (some := bare(parts)) or not (page := page_of(path)).is_file() or not allowed.may(page):
        return []
    import glb
    picture = opened(page.read_bytes(), page.name)
    if picture is None:
        return [f"LOOK: {page.name} can't be read as a picture."]
    laid_out(some)
    material = glb.Material("painted", (1, 1, 1, 1), picture, False)
    for part in some:
        part.material = material
    return [f"It has no layout for pictures of its own, so SMAK laid it out, and it wears {page.name}."]


def drawn(path, parts, folder):
    """A page to paint on, for a model without a layout -> (its file or None, [what to say])"""
    if not (some := bare(parts)):
        return None, []
    try:
        some = laid_out([part.like(part.spots, part.normals, part.laid, part.faces) for part in some])
    except ValueError as err:
        return None, [f"LOOK: the file says nothing about how a picture lies on it, so it only has plain colors. No page to paint on was made: {err}"]
    page = Image.new("RGB", (PAGE, PAGE), "#808080")
    pen = ImageDraw.Draw(page)
    rows = [([(part.laid[n][0] * PAGE, (1 - part.laid[n][1]) * PAGE) for n in face], part.material.image().getpixel((0, 0))[:3]) for part in some for face in part.faces]
    for corners, color in rows:  # a little wider than the face, so no edge shows what lies beside it
        pen.polygon(corners, fill=color, outline=color, width=3)
    for corners, color in rows:
        pen.line([*corners, corners[0]], fill=tuple(v // 2 + (0 if sum(color) > 380 else 110) for v in color))
    folder.mkdir(parents=True, exist_ok=True)
    page.save(file := folder / page_of(path).name)
    return file, [f"The file says nothing about how a picture lies on it, so it only has plain colors. A page to paint on, with the edges of its faces: {file}. Put it, painted, beside the model as {page_of(path)}, "
                  "and every tool here takes it."]
